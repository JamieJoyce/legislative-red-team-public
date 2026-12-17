"""Sending email: the sign-in links of accounts (roadmap M2 step 7, D168, D169).

Mail goes through Google Workspace's mail server as no-reply@societylibrary.com,
with that mailbox's app password, which `api/keys.py` reads at the moment of
sending and nowhere else. Nothing is purchased (D168).

`SEND` is what the rest of the code calls. Tests replace it; with
LRT_MAIL=log the message is written to the server's log instead of sent, for
working on a machine without the password. Never the default: a link written to
a log is a way into someone's account.
"""
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage

import keys

SERVER = os.environ.get('LRT_MAIL_SERVER', 'smtp.gmail.com')
PORT = int(os.environ.get('LRT_MAIL_PORT', '465'))
SENDER = os.environ.get('LRT_MAIL_FROM', 'no-reply@societylibrary.com')
NAME = 'Legislative Red Team'
TIMEOUT_SECONDS = 20


class NotSent(Exception):
    """The message could not be sent. The message says why, with no secret in it."""


def message(to, subject, body):
    m = EmailMessage()
    m['From'] = '%s <%s>' % (NAME, SENDER)
    m['To'] = to
    m['Subject'] = subject
    m.set_content(body)
    return m


def smtp_send(to, subject, body):
    m = message(to, subject, body)
    try:
        password = keys.read('mail')
    except KeyError as missing:
        raise NotSent(str(missing))
    try:
        with smtplib.SMTP_SSL(SERVER, PORT, timeout=TIMEOUT_SECONDS,
                              context=ssl.create_default_context()) as server:
            server.login(SENDER, password)
            refused = server.send_message(m)
    except smtplib.SMTPAuthenticationError:
        raise NotSent('the mail server refused the sending mailbox\'s password')
    except (smtplib.SMTPException, OSError) as failed:
        raise NotSent('the mail server could not be reached or refused the message (%s)'
                      % type(failed).__name__)
    if refused:
        raise NotSent('the mail server refused the address')


def log_send(to, subject, body):
    print('MAIL to %s: %s\n%s' % (to, subject, body), file=sys.stderr)


SEND = log_send if os.environ.get('LRT_MAIL') == 'log' else smtp_send


def send(to, subject, body):
    """Send one message, or raise NotSent."""
    SEND(to, subject, body)
