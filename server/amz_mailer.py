#!/usr/bin/env python3
"""Inquiry mail sender for amzpublishingpro.com.

The website's inquiry form posts here. Each inquiry is first written to disk,
then emailed to the business inbox through the business's own mailbox. If the
mail server is unreachable the inquiry stays on disk and is sent again later,
so an accepted inquiry is never lost.

Standard library only: nothing to install besides Python 3.8 or newer.
Settings come from environment variables (see install.sh). The mailbox
password is read from a private file on the server and is never logged.
"""

import html
import json
import os
import re
import secrets
import smtplib
import ssl
import sys
import threading
import time
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from http.server import BaseHTTPRequestHandler, HTTPServer

try:
    from http.server import ThreadingHTTPServer
except ImportError:  # Python 3.6
    from socketserver import ThreadingMixIn

    class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
        daemon_threads = True

BUSINESS_NAME = "AMZ Publishing Pro"
MAIL_DOMAIN = "amzpublishingpro.com"

# Field label on the form -> (required, longest accepted length).
FIELDS = {
    "Name": (True, 120),
    "Email": (True, 200),
    "Phone": (False, 40),
    "Project type": (False, 80),
    "Genre": (False, 120),
    "Manuscript stage": (False, 80),
    "Services needed": (False, 300),
    "Project details": (True, 5000),
    "Page": (False, 200),
}
EMAIL_PATTERN = re.compile(r"^[^@\s<>\"',;]+@[^@\s<>\"',;]+\.[A-Za-z]{2,}$")
MAX_BODY_BYTES = 32 * 1024


def env(name, default=""):
    return os.environ.get(name, default).strip()


class Settings:
    def __init__(self):
        self.bind = env("MAILER_BIND", "127.0.0.1")
        self.port = int(env("MAILER_PORT", "8787"))
        self.origins = {o.strip().rstrip("/") for o in env(
            "ALLOWED_ORIGINS", "https://amzpublishingpro.com,https://www.amzpublishingpro.com").split(",") if o.strip()}
        self.smtp_host = env("SMTP_HOST", "smtpout.secureserver.net")
        self.smtp_port = int(env("SMTP_PORT", "465"))
        self.smtp_user = env("SMTP_USER")
        # The password is read from a private file on the server (SMTP_PASS_FILE),
        # so it never sits in a unit file, a command line, or this code.
        self.smtp_pass = os.environ.get("SMTP_PASS", "")
        password_file = env("SMTP_PASS_FILE")
        if not self.smtp_pass and password_file:
            with open(password_file, encoding="utf-8") as handle:
                self.smtp_pass = handle.read().rstrip("\r\n")
        self.mail_to = env("MAIL_TO") or self.smtp_user
        self.data_dir = env("DATA_DIR", "/var/lib/amz-mailer")
        self.keep_days = int(env("KEEP_DAYS", "365"))
        # One visitor: a few inquiries in ten minutes, a handful in a day.
        self.per_ip_10min = int(env("LIMIT_PER_IP_10MIN", "5"))
        self.per_ip_day = int(env("LIMIT_PER_IP_DAY", "20"))
        # Everyone together: stops the form being used to flood the inbox.
        self.total_day = int(env("LIMIT_TOTAL_DAY", "300"))
        self.retry_seconds = int(env("RETRY_SECONDS", "300"))

    @property
    def pending_dir(self):
        return os.path.join(self.data_dir, "pending")

    @property
    def log_path(self):
        return os.path.join(self.data_dir, "inquiries.jsonl")


def clean(value, limit):
    """One line of text: control characters removed, length capped."""
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", str(value if value is not None else ""))
    return text.strip()[:limit]


def clean_header(value, limit=200):
    """Text that is safe inside an email header: no line breaks at all."""
    return re.sub(r"\s+", " ", clean(value, limit)).strip()


def validate(payload):
    """Returns (fields, None) or (None, reason)."""
    if not isinstance(payload, dict):
        return None, "The inquiry could not be read."
    fields = {}
    for label, (required, limit) in FIELDS.items():
        raw = payload.get(label, "")
        if isinstance(raw, (dict, list)):
            return None, "The inquiry could not be read."
        # The message keeps its line breaks; every other field is one line.
        value = clean(raw, limit) if label == "Project details" else clean_header(raw, limit)
        if required and not value:
            return None, "Please fill in your name, email, and project details."
        fields[label] = value
    if not EMAIL_PATTERN.match(fields["Email"]):
        return None, "Please enter a valid email address."
    if fields["Page"] and not fields["Page"].startswith("/"):
        fields["Page"] = ""
    return fields, None


def build_message(fields, inquiry_id, settings):
    subject = clean_header("Publishing inquiry: %s from %s" % (fields["Project type"] or "Book project", fields["Name"]), 180)
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr(("%s website" % BUSINESS_NAME, settings.smtp_user))
    message["To"] = settings.mail_to
    message["Reply-To"] = formataddr((clean_header(fields["Name"], 80), fields["Email"]))
    message["Date"] = formatdate(localtime=False)
    message["Message-ID"] = make_msgid(idstring=inquiry_id, domain=MAIL_DOMAIN)
    message["X-Inquiry-Id"] = inquiry_id

    rows = [(label, fields[label]) for label in FIELDS if fields[label]]
    text = ["New inquiry from the %s website." % BUSINESS_NAME, ""]
    text += ["%s: %s" % (label, value) for label, value in rows]
    text += ["", "Reply to this email to answer %s directly." % fields["Name"], "Reference: %s" % inquiry_id]
    message.set_content("\n".join(text))

    cells = "".join(
        '<tr><th align="left" valign="top" style="padding:8px 14px 8px 0;color:#1d2a5c;white-space:nowrap">%s</th>'
        '<td style="padding:8px 0;white-space:pre-wrap">%s</td></tr>' % (html.escape(label), html.escape(value))
        for label, value in rows)
    message.add_alternative(
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#14204a">'
        "<p>New inquiry from the %s website.</p><table cellspacing=\"0\" cellpadding=\"0\">%s</table>"
        '<p style="color:#5b6477">Reply to this email to answer %s directly.<br>Reference: %s</p></div>'
        % (html.escape(BUSINESS_NAME), cells, html.escape(fields["Name"]), html.escape(inquiry_id)),
        subtype="html")
    return message


def send(message, settings):
    """Sends one message through the business mailbox. Raises on failure."""
    context = ssl.create_default_context()
    if settings.smtp_port == 465:
        server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=25, context=context)
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=25)
        server.starttls(context=context)
    try:
        server.login(settings.smtp_user, settings.smtp_pass)
        server.send_message(message)
    finally:
        try:
            server.quit()
        except Exception:
            pass


def check_login(settings):
    """Signs in to the mailbox without sending anything. Raises on failure."""
    context = ssl.create_default_context()
    if settings.smtp_port == 465:
        server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=25, context=context)
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=25)
        server.starttls(context=context)
    try:
        server.login(settings.smtp_user, settings.smtp_pass)
    finally:
        try:
            server.quit()
        except Exception:
            pass


class Store:
    """Inquiries on disk: a permanent log, plus a folder of ones still to send."""

    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.Lock()
        os.makedirs(settings.pending_dir, mode=0o700, exist_ok=True)

    def _append(self, record):
        with self.lock:
            fd = os.open(self.settings.log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as log:
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
                log.flush()
                os.fsync(log.fileno())

    def accept(self, inquiry_id, fields):
        record = {"id": inquiry_id, "received": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "fields": fields}
        self._append(record)
        path = os.path.join(self.settings.pending_dir, inquiry_id + ".json")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as pending:
            json.dump(record, pending, ensure_ascii=False)
            pending.flush()
            os.fsync(pending.fileno())

    def delivered(self, inquiry_id):
        self._append({"id": inquiry_id, "delivered": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        try:
            os.remove(os.path.join(self.settings.pending_dir, inquiry_id + ".json"))
        except FileNotFoundError:
            pass

    def pending(self):
        records = []
        for name in sorted(os.listdir(self.settings.pending_dir)):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(self.settings.pending_dir, name), encoding="utf-8") as handle:
                    records.append(json.load(handle))
            except (OSError, ValueError):
                continue
        return records

    def prune(self):
        """Drops log lines older than the keep period."""
        if self.settings.keep_days <= 0 or not os.path.exists(self.settings.log_path):
            return
        cutoff = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - self.settings.keep_days * 86400))
        with self.lock:
            with open(self.settings.log_path, encoding="utf-8") as log:
                lines = log.readlines()
            kept = []
            for line in lines:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                stamp = record.get("received") or record.get("delivered") or ""
                if stamp >= cutoff:
                    kept.append(line)
            if len(kept) != len(lines):
                temporary = self.settings.log_path + ".tmp"
                fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as log:
                    log.writelines(kept)
                os.replace(temporary, self.settings.log_path)


class Limiter:
    """Counts accepted inquiries in memory, per visitor address and in total."""

    def __init__(self, settings):
        self.settings = settings
        self.lock = threading.Lock()
        self.by_ip = {}
        self.total = []

    def allow(self, ip):
        now = time.time()
        with self.lock:
            self.total = [t for t in self.total if now - t < 86400]
            stamps = [t for t in self.by_ip.get(ip, []) if now - t < 86400]
            recent = [t for t in stamps if now - t < 600]
            if len(self.total) >= self.settings.total_day:
                return False
            if len(recent) >= self.settings.per_ip_10min or len(stamps) >= self.settings.per_ip_day:
                self.by_ip[ip] = stamps
                return False
            stamps.append(now)
            self.by_ip[ip] = stamps
            self.total.append(now)
            if len(self.by_ip) > 5000:
                self.by_ip = {key: value for key, value in self.by_ip.items() if value and now - value[-1] < 86400}
            return True


def note(text):
    """A line in the service log. Never contains the password or inquiry text."""
    sys.stderr.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))
    sys.stderr.flush()


def deliver(record, settings, store):
    try:
        send(build_message(record["fields"], record["id"], settings), settings)
    except Exception as error:  # Any mail failure: keep the inquiry and retry later.
        note("inquiry %s not sent yet: %s" % (record["id"], type(error).__name__))
        return False
    store.delivered(record["id"])
    note("inquiry %s sent" % record["id"])
    return True


def retry_loop(settings, store, stop):
    last_prune = time.time()
    while not stop.wait(settings.retry_seconds):
        for record in store.pending():
            if stop.is_set():
                return
            deliver(record, settings, store)
        # Once a day, drop saved inquiries that are past the keep period.
        if time.time() - last_prune >= 86400:
            last_prune = time.time()
            try:
                store.prune()
            except OSError as error:
                note("old inquiries could not be removed: %s" % type(error).__name__)


def make_handler(settings, store, limiter):
    class Handler(BaseHTTPRequestHandler):
        server_version = "inquiry"
        sys_version = ""
        protocol_version = "HTTP/1.1"

        def log_message(self, *arguments):  # Quiet: the service log carries only our own notes.
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(20)

        def origin(self):
            value = (self.headers.get("Origin") or "").rstrip("/")
            return value if value in settings.origins else ""

        def reply(self, status, body, origin=""):
            data = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Vary", "Origin")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(data)
            self.close_connection = True

        def do_OPTIONS(self):
            origin = self.origin()
            self.send_response(204 if origin and self.path == "/inquiry" else 403)
            self.send_header("Vary", "Origin")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")
                self.send_header("Access-Control-Max-Age", "86400")
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True

        def do_GET(self):
            if self.path == "/health":
                self.reply(200, {"ok": True, "waiting": len(store.pending())})
            else:
                self.reply(404, {"success": False, "message": "Not found."})

        def do_POST(self):
            if self.path != "/inquiry":
                return self.reply(404, {"success": False, "message": "Not found."})
            origin = self.origin()
            if not origin:
                return self.reply(403, {"success": False, "message": "This form can only be used on the website."})
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_BODY_BYTES:
                return self.reply(413, {"success": False, "message": "The inquiry is too long."}, origin)
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, UnicodeDecodeError, OSError):
                return self.reply(400, {"success": False, "message": "The inquiry could not be read."}, origin)

            # Bots fill the hidden field. They are told it worked and nothing is sent.
            if isinstance(payload, dict) and clean(payload.get("_honey"), 50):
                return self.reply(200, {"success": True}, origin)

            fields, problem = validate(payload)
            if problem:
                return self.reply(422, {"success": False, "message": problem}, origin)

            ip = clean_header(self.headers.get("X-Real-IP") or self.client_address[0], 60)
            if not limiter.allow(ip):
                return self.reply(429, {"success": False, "message": "Too many inquiries were sent. Please call or email us."}, origin)

            inquiry_id = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4)
            try:
                store.accept(inquiry_id, fields)
            except OSError as error:
                note("inquiry could not be saved: %s" % type(error).__name__)
                return self.reply(500, {"success": False, "message": "The inquiry could not be saved."}, origin)

            # Saved: from here the inquiry cannot be lost. Try to email it now;
            # if the mail server is busy the retry loop sends it later.
            sent = deliver({"id": inquiry_id, "fields": fields}, settings, store)
            self.reply(200, {"success": True, "delivered": sent}, origin)

    return Handler


def main(arguments):
    settings = Settings()
    if not settings.smtp_user or not settings.smtp_pass:
        sys.exit("The mailbox address and its password file must be set (SMTP_USER, SMTP_PASS_FILE).")

    if arguments[:1] == ["check"]:
        check_login(settings)
        print("Mailbox sign-in works: %s through %s:%s" % (settings.smtp_user, settings.smtp_host, settings.smtp_port))
        return
    if arguments[:1] == ["test"]:
        fields, _ = validate({
            "Name": "Delivery Test", "Email": settings.smtp_user, "Project type": "Test",
            "Project details": "Test from the website mail sender on the server. If you can read this, delivery works.", "Page": "/"})
        send(build_message(fields, "test-" + secrets.token_hex(4), settings), settings)
        print("Test email sent to %s" % settings.mail_to)
        return

    store = Store(settings)
    store.prune()
    limiter = Limiter(settings)
    stop = threading.Event()
    threading.Thread(target=retry_loop, args=(settings, store, stop), daemon=True).start()
    # Anything left from before a restart is sent first.
    threading.Thread(target=lambda: [deliver(record, settings, store) for record in store.pending()], daemon=True).start()

    server = ThreadingHTTPServer((settings.bind, settings.port), make_handler(settings, store, limiter))
    server.daemon_threads = True
    note("listening on %s:%s for %s" % (settings.bind, settings.port, ", ".join(sorted(settings.origins))))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == "__main__":
    main(sys.argv[1:])
