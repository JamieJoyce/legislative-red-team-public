"""Accounts: readers sign in with a link emailed to them (roadmap M2 step 7).

Decisions: D167 (reader-supplied text, which is private, is analyzed only for a
signed-in reader: "I am concerned about data privacy and so are our clients"),
D168 (links are sent from no-reply@societylibrary.com) and D169 (an emailed link,
no passwords; the screens approved as mocked up).

How it works:
  1. The reader gives an email address. A random token is made, its hash is
     stored with the address, and a link carrying the token is emailed. The
     reply is the same whether or not the address has an account, so the form
     cannot be used to learn who has one.
  2. The link works once, for LINK_MINUTES. Opening it makes the account if
     there is none and starts a session: another random token, kept in the
     browser in a cookie the page's scripts cannot read, its hash stored here.
  3. A session lasts SESSION_DAYS. Signing out deletes it.

Only hashes of tokens are stored, so a copy of the stored data signs nobody in.
Claude's engineering numbers (D169, labeled as Claude's): LINK_MINUTES and
SESSION_DAYS are common lengths for this kind of sign-in, not measurements, and
LINKS_PER_HOUR keeps the form from being used to flood someone's inbox.
ALL_LINKS_PER_HOUR caps sign-in emails to every address together, so requests
sent to many different addresses cannot use up the one mailbox's daily sending
allowance (D168) and stop every reader's sign-in. Its basis: Google Workspace
lets one mailbox send about 2,000 messages a day, and 60 an hour is at most
1,440 a day. Claude's number, not measured against real sign-in traffic.
"""
import datetime
import hashlib
import re
import secrets
import threading
import uuid

LINK_MINUTES = 15
SESSION_DAYS = 30
LINKS_PER_HOUR = 5
ALL_LINKS_PER_HOUR = 60
# Claude's engineering number, not the project lead's: links one requester (one network
# address) may ask for in an hour, to any addresses. It sits below ALL_LINKS_PER_HOUR so one
# sender cannot use up every reader's allowance, and well above LINKS_PER_HOUR so a shared
# office connection can still sign several people in.
CLIENT_LINKS_PER_HOUR = 20

# Good enough to catch a typing slip; the email itself is the real test.
EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
MAX_EMAIL = 254


class Refused(Exception):
    def __init__(self, reason, message):
        Exception.__init__(self, message)
        self.reason = reason
        self.message = message


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def normalized_email(given):
    email = (given or '').strip().lower()
    if not email or len(email) > MAX_EMAIL or not EMAIL.match(email):
        raise Refused('bad_email', 'That does not look like an email address.')
    return email


def safe_next(path):
    """Where to go after signing in: a path on this site, never another site."""
    if not path or not path.startswith('/') or path.startswith('//') or '\\' in path:
        return '/analyze'
    return path[:500]


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def new_token():
    return secrets.token_urlsafe(32)


def link_email(url):
    """The subject and body of the sign-in email, as the approved mockup has them (D169)."""
    return ('Your sign-in link',
            'Click to sign in to Legislative Red Team:\n\n%s\n\n'
            'This link works once, for %d minutes. If you did not ask for it, ignore this '
            'email; nobody can sign in without it.\n' % (url, LINK_MINUTES))


class MemoryAccounts(object):
    """Accounts in memory, lost on restart: the default, and what the tests use."""

    def __init__(self):
        self._lock = threading.Lock()
        self.accounts = {}   # account_id -> {'id', 'email'}
        self.by_email = {}   # email -> account_id
        self.links = {}      # hash -> {'email', 'client', 'next', 'created', 'expires', 'used'}
        self.sessions = {}   # hash -> {'account_id', 'expires'}

    def recent_links(self, email, since, client=None):
        """Links sent since `since`: to `email` (every address when None), asked for by
        `client` (every requester when None)."""
        with self._lock:
            return sum(1 for v in self.links.values()
                       if (email is None or v['email'] == email)
                       and (client is None or v['client'] == client) and v['created'] >= since)

    def add_link(self, digest, email, next_path, created, expires, client=None):
        with self._lock:
            self.links[digest] = {'email': email, 'client': client, 'next': next_path,
                                  'created': created, 'expires': expires, 'used': None}

    def use_link(self, digest, at):
        """(email, next) for a link that is unused and unexpired, marking it used; else None."""
        with self._lock:
            link = self.links.get(digest)
            if link is None or link['used'] is not None or link['expires'] <= at:
                return None
            link['used'] = at
            return link['email'], link['next']

    def account_for_email(self, email):
        with self._lock:
            found = self.by_email.get(email)
            if found is None:
                found = str(uuid.uuid4())
                self.by_email[email] = found
                self.accounts[found] = {'id': found, 'email': email}
            return dict(self.accounts[found])

    def add_session(self, digest, account_id, expires):
        with self._lock:
            self.sessions[digest] = {'account_id': account_id, 'expires': expires}

    def session_account(self, digest, at):
        with self._lock:
            s = self.sessions.get(digest)
            if s is None or s['expires'] <= at:
                return None
            return dict(self.accounts[s['account_id']])

    def end_session(self, digest):
        with self._lock:
            self.sessions.pop(digest, None)


class PostgresAccounts(object):
    """Accounts in PostgreSQL (api/schema/013_accounts.sql), through the store's connections."""

    def __init__(self, connect):
        self.connect = connect

    def recent_links(self, email, since, client=None):
        where, args = ['created_at >= %s'], [since]
        if email is not None:
            where.append('email = %s')
            args.append(email)
        if client is not None:
            where.append('requested_by = %s')
            args.append(client)
        with self.connect() as conn:
            return conn.execute('select count(*) as n from sign_in_link where ' + ' and '.join(where),
                                tuple(args)).fetchone()['n']

    def add_link(self, digest, email, next_path, created, expires, client=None):
        with self.connect() as conn:
            conn.execute('insert into sign_in_link (token_hash, email, requested_by, next_path, '
                         'created_at, expires_at) values (%s, %s, %s, %s, %s, %s)',
                         (digest, email, client, next_path, created, expires))

    def use_link(self, digest, at):
        with self.connect() as conn:
            row = conn.execute('update sign_in_link set used_at = %s '
                               'where token_hash = %s and used_at is null and expires_at > %s '
                               'returning email, next_path', (at, digest, at)).fetchone()
            return (row['email'], row['next_path']) if row else None

    def account_for_email(self, email):
        with self.connect() as conn:
            # The account table is 004_credits.sql's; a reader is kind 'person'.
            conn.execute("insert into account (account_id, kind, email) values (%s, 'person', %s) "
                         'on conflict (lower(email)) where email is not null do nothing',
                         (str(uuid.uuid4()), email))
            row = conn.execute('update account set last_sign_in_at = now() '
                               'where lower(email) = %s returning account_id, email',
                               (email,)).fetchone()
            return {'id': str(row['account_id']), 'email': row['email']}

    def add_session(self, digest, account_id, expires):
        with self.connect() as conn:
            conn.execute('insert into account_session (token_hash, account_id, expires_at) '
                         'values (%s, %s, %s)', (digest, account_id, expires))

    def session_account(self, digest, at):
        with self.connect() as conn:
            row = conn.execute('select a.account_id, a.email from account_session s '
                               'join account a on a.account_id = s.account_id '
                               'where s.token_hash = %s and s.expires_at > %s',
                               (digest, at)).fetchone()
            return {'id': str(row['account_id']), 'email': row['email']} if row else None

    def end_session(self, digest):
        with self.connect() as conn:
            conn.execute('delete from account_session where token_hash = %s', (digest,))


def request_link(store, given_email, next_path, app_url, send, client=None):
    """Email a sign-in link. Raises Refused for a bad address or too many links.

    `client` is who asked (the requester's network address), so one sender cannot use up
    the sitewide allowance; None when it is not known.

    `send(to, subject, body)` sends the email (api/mailer.py); a failure to send
    is raised to the caller, which says so.
    """
    email = normalized_email(given_email)
    at = now()
    hour_ago = at - datetime.timedelta(hours=1)
    if store.recent_links(email, hour_ago) >= LINKS_PER_HOUR:
        raise Refused('too_many_links', 'Too many sign-in links have been sent to that address '
                                        'in the last hour. Use the newest one, or try again later.')
    if client and store.recent_links(None, hour_ago, client) >= CLIENT_LINKS_PER_HOUR:
        raise Refused('too_many_links', 'Too many sign-in links have been asked for from this '
                                        'connection in the last hour. Try again later.')
    if store.recent_links(None, hour_ago) >= ALL_LINKS_PER_HOUR:
        raise Refused('too_many_links', 'Too many sign-in links have been sent in the last hour. '
                                        'Try again later.')
    token = new_token()
    store.add_link(token_hash(token), email, safe_next(next_path), at,
                   at + datetime.timedelta(minutes=LINK_MINUTES), client)
    subject, body = link_email(app_url.rstrip('/') + '/sign-in?token=' + token)
    send(email, subject, body)
    return email


def redeem(store, token):
    """Open a link: (account, session token, next path). Raises Refused for a used or old link."""
    at = now()
    used = store.use_link(token_hash(token or ''), at) if token else None
    if used is None:
        raise Refused('link_not_valid', 'That sign-in link has been used or is more than %d '
                                        'minutes old. Ask for a new one.' % LINK_MINUTES)
    email, next_path = used
    account = store.account_for_email(email)
    session = new_token()
    store.add_session(token_hash(session), account['id'],
                      at + datetime.timedelta(days=SESSION_DAYS))
    return account, session, next_path


def signed_in(store, session):
    """The account a session token belongs to, or None."""
    if not session:
        return None
    return store.session_account(token_hash(session), now())


def sign_out(store, session):
    if session:
        store.end_session(token_hash(session))


def draft_title(text):
    """What "My drafts" calls a draft: its short title if it gives one, else its first line."""
    m = re.search(r'may be cited as the\s+["“]?([^".”\n]{3,120})', text or '')
    if m:
        return m.group(1).strip()
    for line in (text or '').splitlines():
        line = line.strip()
        if line and line.upper() not in ('A BILL', 'AN ACT', 'RESOLUTION', 'JOINT RESOLUTION',
                                         'CONCURRENT RESOLUTION'):
            return line[:80] + ('...' if len(line) > 80 else '')
    return 'Untitled draft'
