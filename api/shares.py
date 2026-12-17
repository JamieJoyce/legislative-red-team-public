"""Sharing a private draft with named people by email (D175).

The project lead chose "Share with named people by email (recommended)": the
owner of a private draft adds a colleague's email; whoever signs in with that
email can open the draft, read it and ask for amendments, as its owner can; the
owner removes them at any time and the access stops at once. Only the owner can
share, remove, or publish the draft to the library.

A share names an email rather than an account, so a draft can be shared with
someone who has never signed in. They are told by email.

Claude's engineering number, to keep the share email from being a way to send
mail to strangers in bulk: SHARE_EMAILS_PER_HOUR from one account. Past it the
share is refused and nothing is sent. The count is of share emails, kept apart
from the shares themselves, so removing a share and adding it again does not
lower it (found in review: sixty share-and-remove rounds sent sixty emails).
"""
import threading
import time

SHARE_EMAILS_PER_HOUR = 20


class MemoryShares(object):
    def __init__(self):
        self._lock = threading.Lock()
        self.rows = {}   # (run_id, email) -> {'shared_by', 'title', 'created'}
        self.told = []   # (shared_by, when) of each share that emails someone

    def add(self, run_id, email, shared_by, title):
        """True when new, False when the draft was already shared with this email."""
        with self._lock:
            if (run_id, email) in self.rows:
                return False
            now = time.time()
            self.rows[(run_id, email)] = {'shared_by': shared_by, 'title': title,
                                          'created': now}
            self.told.append((shared_by, now))
            return True

    def remove(self, run_id, email):
        with self._lock:
            return self.rows.pop((run_id, email), None) is not None

    def emails(self, run_id):
        with self._lock:
            got = [(e, v['created']) for (r, e), v in self.rows.items() if r == run_id]
        return [{'email': e, 'added': c} for e, c in sorted(got, key=lambda x: x[1])]

    def is_shared(self, run_id, email):
        with self._lock:
            return (run_id, email) in self.rows

    def shared_with(self, email):
        with self._lock:
            got = [(r, v) for (r, e), v in self.rows.items() if e == email]
        got.sort(key=lambda x: -x[1]['created'])
        return [{'id': r, 'title': v['title'], 'added': v['created']} for r, v in got]

    def recent_by(self, account_id, since):
        with self._lock:
            return sum(1 for by, when in self.told if by == account_id and when >= since)


class PostgresShares(object):
    def __init__(self, connect):
        self.connect = connect

    def add(self, run_id, email, shared_by, title):
        with self.connect() as conn:
            row = conn.execute('insert into draft_share (run_id, email, shared_by, title) '
                               'values (%s, %s, %s, %s) on conflict do nothing returning email',
                               (run_id, email, shared_by, title)).fetchone()
            if row is not None:
                conn.execute('insert into draft_share_told (shared_by) values (%s)',
                             (shared_by,))
        return row is not None

    def remove(self, run_id, email):
        with self.connect() as conn:
            row = conn.execute('delete from draft_share where run_id = %s and email = %s '
                               'returning email', (run_id, email)).fetchone()
        return row is not None

    def emails(self, run_id):
        with self.connect() as conn:
            rows = conn.execute('select email, extract(epoch from created_at) as added '
                                'from draft_share where run_id = %s order by created_at',
                                (run_id,)).fetchall()
        return [{'email': r['email'], 'added': float(r['added'])} for r in rows]

    def is_shared(self, run_id, email):
        with self.connect() as conn:
            return conn.execute('select 1 from draft_share where run_id = %s and email = %s',
                                (run_id, email)).fetchone() is not None

    def shared_with(self, email):
        with self.connect() as conn:
            rows = conn.execute('select run_id, title, extract(epoch from created_at) as added '
                                'from draft_share where email = %s order by created_at desc',
                                (email,)).fetchall()
        return [{'id': str(r['run_id']), 'title': r['title'], 'added': float(r['added'])}
                for r in rows]

    def recent_by(self, account_id, since):
        with self.connect() as conn:
            return conn.execute('select count(*) as n from draft_share_told where shared_by = %s '
                                'and created_at >= to_timestamp(%s)',
                                (account_id, since)).fetchone()['n']


def notice(owner_email, title, url):
    """The email to someone a draft was shared with: (subject, body)."""
    subject = 'A draft analysis was shared with you'
    body = ('%s shared a private draft analysis with you on Legislative Red Team:\n\n'
            '%s\n\n'
            'To open it, sign in with this email address:\n%s\n\n'
            'There is no password. You will get a sign-in link by email.\n\n'
            'If you did not expect this, you can ignore this email.\n'
            % (owner_email, title or 'Untitled draft', url))
    return subject, body
