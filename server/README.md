# Inquiry mail sender

A small program for the owner's own server. The website's inquiry form posts
to it, it saves the inquiry to disk, and it emails the inquiry to
`info@amzpublishingpro.com` through that mailbox. No outside form service is
involved. If the mail server cannot be reached, the inquiry stays on disk and
is sent again every five minutes until it goes through.

- `amz_mailer.py`: the program. Python standard library only.
- `install.sh`: installs it as a service, publishes it through nginx at
  `https://api.amzpublishingpro.com/inquiry`, and can report, test, and remove.
- `test_mailer.py`: checks. `python3 server/test_mailer.py`. No mail is sent.

## Secrets

The mailbox password is typed on the server, hidden, by the owner. It is kept
only in `/etc/amz-mailer/password` on that server, readable by root and the
service account. It is not in this repository, in the website, or in any log.

## On the server

    sudo bash install.sh inspect     # read-only report, changes nothing
    sudo bash install.sh install     # asks for the mailbox password
    sudo bash install.sh test        # one test email to the business inbox
    sudo bash install.sh web         # nginx site and certificate
    sudo bash install.sh status
    sudo bash install.sh uninstall   # saved inquiries are kept

Saved inquiries: `/var/lib/amz-mailer/inquiries.jsonl` (one line per inquiry,
kept for 365 days). Waiting to be sent: `/var/lib/amz-mailer/pending/`.

## Limits

One address may send 5 inquiries in ten minutes and 20 in a day. All visitors
together may send 300 in a day. Requests are accepted only from pages on
`amzpublishingpro.com`. A hidden form field catches simple bots.
