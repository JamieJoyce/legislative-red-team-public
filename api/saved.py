"""A signed-in reader's amendments, kept on their account (roadmap M2 step 7).

Step 7 says "Accepted amendments and notes are saved to the user's account, not
the browser." Before this both lived only in the browser that made them. Now,
for a signed-in reader:

  - each amendment the server drafts at their request is kept as the server
    answered it (api/web.py stores it when it drafts it, so a browser cannot
    put words on the account the server did not write);
  - the set of amendments they accepted is kept per analysis. None means they
    have never saved one there, which the app tells apart from an emptied set:
    only then does it send up what this browser already held.

A reader who is not signed in keeps both in the browser, as before. Notes do
not exist yet, so nothing here holds them.

Claude's engineering numbers, to bound what one request can store:
MAX_ACCEPTED keys of at most MAX_KEY characters each.
"""
import threading
import time
import uuid

MAX_ACCEPTED = 2000
MAX_KEY = 300


class Refused(Exception):
    def __init__(self, message):
        Exception.__init__(self, message)
        self.message = message


def clean_accepted(value):
    """The accepted set as {key: true}, or Refused."""
    if not isinstance(value, dict):
        raise Refused('accepted is an object of amendment keys')
    if len(value) > MAX_ACCEPTED:
        raise Refused('at most %d accepted amendments are kept per analysis' % MAX_ACCEPTED)
    out = {}
    for key, on in value.items():
        if not isinstance(key, str) or not key or len(key) > MAX_KEY:
            raise Refused('an amendment key is text of at most %d characters' % MAX_KEY)
        if on is True:
            out[key] = True
    return out


class MemorySaved(object):
    def __init__(self):
        self._lock = threading.Lock()
        self.drafted = []      # {'account_id', 'run_id', 'finding_id', 'reply', 'created'}
        self.accepted = {}     # (account_id, run_id) -> {key: True}

    def add_draft(self, account_id, run_id, finding_id, reply):
        with self._lock:
            self.drafted.append({'account_id': account_id, 'run_id': run_id,
                                 'finding_id': finding_id, 'reply': reply,
                                 'created': time.time()})

    def drafts(self, account_id, run_id):
        with self._lock:
            return [{'finding_id': d['finding_id'], 'reply': d['reply'], 'created': d['created']}
                    for d in self.drafted
                    if d['account_id'] == account_id and d['run_id'] == run_id]

    def set_accepted(self, account_id, run_id, accepted):
        with self._lock:
            self.accepted[(account_id, run_id)] = dict(accepted)

    def get_accepted(self, account_id, run_id):
        """The accepted set, or None when this reader has never saved one here."""
        with self._lock:
            got = self.accepted.get((account_id, run_id))
            return None if got is None else dict(got)


class PostgresSaved(object):
    def __init__(self, connect):
        self.connect = connect

    def add_draft(self, account_id, run_id, finding_id, reply):
        from psycopg.types.json import Jsonb
        with self.connect() as conn:
            conn.execute('insert into amendment_draft (draft_id, account_id, run_id, finding_id, '
                         'reply) values (%s, %s, %s, %s, %s)',
                         (str(uuid.uuid4()), account_id, run_id, finding_id, Jsonb(reply)))

    def drafts(self, account_id, run_id):
        with self.connect() as conn:
            rows = conn.execute('select finding_id, reply, extract(epoch from created_at) as created '
                                'from amendment_draft where account_id = %s and run_id = %s '
                                'order by created_at', (account_id, run_id)).fetchall()
        return [{'finding_id': r['finding_id'], 'reply': r['reply'],
                 'created': float(r['created'])} for r in rows]

    def set_accepted(self, account_id, run_id, accepted):
        from psycopg.types.json import Jsonb
        with self.connect() as conn:
            conn.execute('insert into accepted_amendments (account_id, run_id, accepted) '
                         'values (%s, %s, %s) on conflict (account_id, run_id) do update '
                         'set accepted = excluded.accepted, updated_at = now()',
                         (account_id, run_id, Jsonb(accepted)))

    def get_accepted(self, account_id, run_id):
        with self.connect() as conn:
            row = conn.execute('select accepted from accepted_amendments '
                               'where account_id = %s and run_id = %s',
                               (account_id, run_id)).fetchone()
        return dict(row['accepted']) if row else None
