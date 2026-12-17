"""The checkouts readers open to pay for an analysis (D82, D83). Schema: 018_checkout.sql.

A checkout is made when a reader asks for an analysis that does not exist yet: it holds
their request and the price they were shown. Stripe's page takes the payment; its
webhook marks the checkout paid (`paid`), and the server then starts the analysis and
records which run it became (`started`). Each step happens once, however often Stripe
repeats its webhook, which it does by design.

Claude's engineering number: an open checkout is honoured for CHECKOUT_HOURS. Stripe's
own Checkout page expires after 24 hours, so a checkout older than that cannot be paid.
"""
import threading
import time
import uuid

CHECKOUT_HOURS = 24


def new_id():
    return str(uuid.uuid4())


class MemoryCheckouts(object):
    def __init__(self):
        self._lock = threading.Lock()
        self.rows = {}

    def create(self, request, subject_hash, estimated_cents, quoted_cents, owner=None):
        checkout_id = new_id()
        with self._lock:
            self.rows[checkout_id] = {
                'id': checkout_id, 'request': dict(request), 'subject_hash': subject_hash,
                'estimated_cents': int(estimated_cents), 'quoted_cents': int(quoted_cents),
                'state': 'open', 'stripe_session': None, 'owner': owner, 'run_id': None,
                'created': time.time(), 'paid': None}
        return checkout_id

    def get(self, checkout_id):
        with self._lock:
            row = self.rows.get(checkout_id)
            return dict(row) if row else None

    def attach_session(self, checkout_id, session_id):
        with self._lock:
            self.rows[checkout_id]['stripe_session'] = session_id

    def mark_paid(self, checkout_id):
        """True the first time only: the caller then starts the analysis."""
        with self._lock:
            row = self.rows.get(checkout_id)
            if row is None or row['state'] != 'open':
                return False
            row['state'], row['paid'] = 'paid', time.time()
            return True

    def mark_started(self, checkout_id, run_id):
        with self._lock:
            row = self.rows[checkout_id]
            row['state'], row['run_id'] = 'started', run_id


class PostgresCheckouts(object):
    def __init__(self, connect):
        self.connect = connect

    def create(self, request, subject_hash, estimated_cents, quoted_cents, owner=None):
        from psycopg.types.json import Jsonb
        checkout_id = new_id()
        with self.connect() as conn:
            conn.execute('insert into checkout (checkout_id, request, subject_hash, '
                         'estimated_cents, quoted_cents, owner_account) '
                         'values (%s, %s, %s, %s, %s, %s)',
                         (checkout_id, Jsonb(request), subject_hash, int(estimated_cents),
                          int(quoted_cents), owner))
        return checkout_id

    def get(self, checkout_id):
        try:
            uuid.UUID(str(checkout_id))
        except ValueError:
            return None
        with self.connect() as conn:
            row = conn.execute(
                'select checkout_id, request, subject_hash, estimated_cents, quoted_cents, '
                'state, stripe_session, owner_account, run_id, '
                'extract(epoch from created_at) as created, '
                'extract(epoch from paid_at) as paid from checkout where checkout_id = %s',
                (checkout_id,)).fetchone()
        if row is None:
            return None
        return {'id': str(row['checkout_id']), 'request': row['request'],
                'subject_hash': row['subject_hash'],
                'estimated_cents': row['estimated_cents'], 'quoted_cents': row['quoted_cents'],
                'state': row['state'], 'stripe_session': row['stripe_session'],
                'owner': str(row['owner_account']) if row['owner_account'] else None,
                'run_id': str(row['run_id']) if row['run_id'] else None,
                'created': float(row['created']),
                'paid': float(row['paid']) if row['paid'] is not None else None}

    def attach_session(self, checkout_id, session_id):
        with self.connect() as conn:
            conn.execute('update checkout set stripe_session = %s where checkout_id = %s',
                         (session_id, checkout_id))

    def mark_paid(self, checkout_id):
        with self.connect() as conn:
            row = conn.execute("update checkout set state = 'paid', paid_at = now() "
                               "where checkout_id = %s and state = 'open' returning checkout_id",
                               (checkout_id,)).fetchone()
        return row is not None

    def mark_started(self, checkout_id, run_id):
        with self.connect() as conn:
            conn.execute("update checkout set state = 'started', run_id = %s "
                         "where checkout_id = %s", (run_id, checkout_id))


def expired(row, now=None):
    return (row['state'] == 'open'
            and (now if now is not None else time.time()) - row['created'] > CHECKOUT_HOURS * 3600)
