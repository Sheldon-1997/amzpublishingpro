"""Checks for the inquiry mail sender. Run: python3 server/test_mailer.py

No mail leaves the machine: sending is replaced by a stand-in that records
the message, or fails on request.
"""

import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amz_mailer  # noqa: E402

SITE = "https://amzpublishingpro.com"
GOOD = {
    "Name": "Maria Lopez",
    "Email": "maria@example.com",
    "Phone": "555 010 2030",
    "Project type": "Editing",
    "Genre": "Memoir",
    "Manuscript stage": "Complete draft",
    "Services needed": "Editing and a cover",
    "Project details": "62,000 words.\nNeed editing and a cover.",
    "Page": "/contact",
    "_subject": "ignored",
    "_captcha": "false",
}


class Outbox:
    def __init__(self):
        self.sent = []
        self.fail = False

    def __call__(self, message, settings):
        if self.fail:
            raise OSError("mail server unreachable")
        self.sent.append(message)


class MailerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ.update({
            "SMTP_USER": "info@amzpublishingpro.com",
            "SMTP_PASS": "not-a-real-password-7731",
            "DATA_DIR": self.folder.name,
            "LIMIT_PER_IP_10MIN": "3",
        })
        self.settings = amz_mailer.Settings()
        self.store = amz_mailer.Store(self.settings)
        self.limiter = amz_mailer.Limiter(self.settings)
        self.outbox = Outbox()
        self.real_send = amz_mailer.send
        amz_mailer.send = self.outbox
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), amz_mailer.make_handler(self.settings, self.store, self.limiter))
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        amz_mailer.send = self.real_send
        self.server.shutdown()
        self.server.server_close()
        self.folder.cleanup()

    def request(self, method, path, body=None, origin=SITE, raw=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        send_headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if origin:
            send_headers["Origin"] = origin
        send_headers.update(headers or {})
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        connection.request(method, path, body=data, headers=send_headers)
        response = connection.getresponse()
        text = response.read().decode()
        connection.close()
        return response, (json.loads(text) if text else None)

    def log_lines(self):
        if not os.path.exists(self.settings.log_path):
            return []
        with open(self.settings.log_path, encoding="utf-8") as log:
            return [json.loads(line) for line in log]

    def test_inquiry_is_saved_then_emailed_to_the_business_inbox(self):
        response, body = self.request("POST", "/inquiry", GOOD)
        self.assertEqual(response.status, 200)
        self.assertEqual(body, {"success": True, "delivered": True})
        self.assertEqual(response.getheader("Access-Control-Allow-Origin"), SITE)

        message = self.outbox.sent[0]
        self.assertEqual(message["To"], "info@amzpublishingpro.com")
        self.assertIn("info@amzpublishingpro.com", message["From"])
        self.assertIn("maria@example.com", message["Reply-To"])
        self.assertEqual(message["Subject"], "Publishing inquiry: Editing from Maria Lopez")
        text = message.get_body(("plain",)).get_content()
        self.assertIn("Project details: 62,000 words.\nNeed editing and a cover.", text)
        self.assertNotIn("ignored", text)

        lines = self.log_lines()
        self.assertEqual(lines[0]["fields"]["Name"], "Maria Lopez")
        self.assertIn("delivered", lines[1])
        self.assertEqual(os.listdir(self.settings.pending_dir), [])

    def test_inquiry_survives_a_mail_server_failure_and_is_sent_later(self):
        self.outbox.fail = True
        response, body = self.request("POST", "/inquiry", GOOD)
        self.assertEqual(response.status, 200)
        self.assertEqual(body, {"success": True, "delivered": False})
        waiting = self.store.pending()
        self.assertEqual(len(waiting), 1)
        self.assertEqual(waiting[0]["fields"]["Email"], "maria@example.com")

        self.outbox.fail = False
        self.assertTrue(amz_mailer.deliver(waiting[0], self.settings, self.store))
        self.assertEqual(self.store.pending(), [])
        self.assertEqual(len(self.outbox.sent), 1)

    def test_only_the_website_may_use_the_form(self):
        for origin in ("https://example.com", "https://amzpublishingpro.com.evil.example", ""):
            response, body = self.request("POST", "/inquiry", GOOD, origin=origin)
            self.assertEqual(response.status, 403)
            self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
        self.assertEqual(self.outbox.sent, [])
        self.assertEqual(self.log_lines(), [])

    def test_preflight_answers_the_website_only(self):
        response, _ = self.request("OPTIONS", "/inquiry", headers={"Access-Control-Request-Method": "POST"})
        self.assertEqual(response.status, 204)
        self.assertEqual(response.getheader("Access-Control-Allow-Origin"), SITE)
        self.assertIn("POST", response.getheader("Access-Control-Allow-Methods"))
        response, _ = self.request("OPTIONS", "/inquiry", origin="https://example.com")
        self.assertEqual(response.status, 403)

    def test_bad_input_is_refused_and_nothing_is_sent(self):
        cases = [
            ({**GOOD, "Name": ""}, 422),
            ({**GOOD, "Project details": "   "}, 422),
            ({**GOOD, "Email": "not-an-email"}, 422),
            ({**GOOD, "Email": "a@b.com, other@example.com"}, 422),
            ({**GOOD, "Name": {"nested": True}}, 422),
            (["a", "list"], 422),
        ]
        for payload, status in cases:
            response, body = self.request("POST", "/inquiry", payload)
            self.assertEqual(response.status, status, payload)
            self.assertFalse(body["success"])
        response, _ = self.request("POST", "/inquiry", raw=b"{not json")
        self.assertEqual(response.status, 400)
        response, _ = self.request("POST", "/inquiry", raw=b"x" * (amz_mailer.MAX_BODY_BYTES + 1))
        self.assertEqual(response.status, 413)
        response, _ = self.request("POST", "/somewhere-else", GOOD)
        self.assertEqual(response.status, 404)
        self.assertEqual(self.outbox.sent, [])

    def test_a_visitor_cannot_add_email_headers(self):
        response, _ = self.request("POST", "/inquiry", {
            **GOOD,
            "Name": "Eve\r\nBcc: victim@example.com",
            "Project type": "Editing\nSubject: changed",
        })
        self.assertEqual(response.status, 200)
        message = self.outbox.sent[0]
        self.assertIsNone(message["Bcc"])
        for header in ("Subject", "Reply-To", "From", "To"):
            self.assertNotIn("\n", message[header])
            self.assertNotIn("\r", message[header])
        self.assertEqual(message["To"], "info@amzpublishingpro.com")
        self.assertEqual(len(message.get_all("Subject")), 1)

    def test_html_in_an_inquiry_is_shown_as_text(self):
        self.request("POST", "/inquiry", {**GOOD, "Project details": "<script>alert(1)</script> & more"})
        page = self.outbox.sent[0].get_body(("html",)).get_content()
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; more", page)
        self.assertNotIn("<script>", page)

    def test_hidden_field_stops_bots_quietly(self):
        response, body = self.request("POST", "/inquiry", {**GOOD, "_honey": "I am a bot"})
        self.assertEqual(response.status, 200)
        self.assertEqual(body, {"success": True})
        self.assertEqual(self.outbox.sent, [])
        self.assertEqual(self.log_lines(), [])

    def test_one_visitor_cannot_flood_the_inbox(self):
        statuses = [self.request("POST", "/inquiry", GOOD, headers={"X-Real-IP": "203.0.113.9"})[0].status for _ in range(5)]
        self.assertEqual(statuses, [200, 200, 200, 429, 429])
        other, _ = self.request("POST", "/inquiry", GOOD, headers={"X-Real-IP": "203.0.113.10"})
        self.assertEqual(other.status, 200)
        self.assertEqual(len(self.outbox.sent), 4)

    def test_health_shows_how_many_inquiries_are_waiting(self):
        self.outbox.fail = True
        self.request("POST", "/inquiry", GOOD)
        response, body = self.request("GET", "/health", origin="")
        self.assertEqual(response.status, 200)
        self.assertEqual(body, {"ok": True, "waiting": 1})

    def test_files_are_private_and_the_password_is_never_written(self):
        self.request("POST", "/inquiry", GOOD)
        self.assertEqual(os.stat(self.settings.log_path).st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(self.settings.pending_dir).st_mode & 0o777, 0o700)
        for root, _, names in os.walk(self.folder.name):
            for name in names:
                with open(os.path.join(root, name), encoding="utf-8") as handle:
                    self.assertNotIn("not-a-real-password-7731", handle.read())
        with open(amz_mailer.__file__, encoding="utf-8") as source:
            code = source.read()
        self.assertNotIn("not-a-real-password", code)
        self.assertNotRegex(code, r"SMTP_PASS\s*=\s*[\"'][^\"']+[\"']")

    def test_old_log_lines_are_dropped_after_the_keep_period(self):
        with open(self.settings.log_path, "w", encoding="utf-8") as log:
            log.write(json.dumps({"id": "old", "received": "2020-01-01T00:00:00Z", "fields": {}}) + "\n")
        self.request("POST", "/inquiry", GOOD)
        self.store.prune()
        self.assertNotIn("old", [line["id"] for line in self.log_lines()])
        self.assertEqual(len(self.log_lines()), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)
