"""Reports: a reader says a finding has a problem (roadmap M2 step 10).

D167 keeps step 10's words: "a reader can report a problem with any finding,
reports go to the project lead, and a confirmed error becomes a test case and,
where it shows a gap in method, a change to the method." Nothing is held back
from readers while a report waits (D80, D119, D167).

A report is stored first and emailed second, so a mail failure loses nothing.
The addresses it is emailed to are the project lead's (D171, D173, `web.REPORTS_TO`),
or LRT_REPORTS_TO where set; with none, reports are
stored and listed for the project lead but not emailed. Claude's engineering
numbers: MAX_WHAT and MAX_CONTACT bound what one report can hold.
"""
import threading
import time
import uuid

MAX_WHAT = 4000
MAX_CONTACT = 254
# At most this many reports are emailed in any hour, across the whole site; the
# rest are kept and listed, not emailed (the project lead's choice, D172). The
# number is Claude's estimate: enough for a busy hour of real reports, and a
# small share of the sending mailbox's daily allowance (about 2,000), so a flood
# of reports cannot stop readers' sign-in emails.
EMAILS_PER_HOUR = 20


class Refused(Exception):
    def __init__(self, reason, message):
        Exception.__init__(self, message)
        self.reason = reason
        self.message = message


def clean(what, contact):
    what = (what or '').strip()
    if not what:
        raise Refused('empty', 'Say what is wrong with the finding.')
    if len(what) > MAX_WHAT:
        raise Refused('too_long', 'A report is at most %d characters.' % MAX_WHAT)
    contact = (contact or '').strip() or None
    if contact and len(contact) > MAX_CONTACT:
        raise Refused('too_long', 'A contact is at most %d characters.' % MAX_CONTACT)
    return what, contact


def email(report, run_url, title):
    """The subject and body of the email the project lead receives."""
    who = report.get('contact') or report.get('email') or 'not given'
    # The title is model-written; a line break in a subject makes the mail library raise.
    named = ' '.join(str(title or report['finding_id']).split())
    return ('Report on a finding: %s' % named,
            'A reader reported a problem with a finding.\n\n'
            'Analysis: %s\nFinding: %s\nReader\'s contact: %s\n\nWhat they said:\n%s\n'
            % (run_url, report['finding_id'], who, report['what']))


class MemoryReports(object):
    def __init__(self):
        self._lock = threading.Lock()
        self.rows = []

    def add(self, run_id, finding_id, what, account_id=None, contact=None):
        row = {'id': str(uuid.uuid4()), 'run_id': run_id, 'finding_id': finding_id,
               'what': what, 'account_id': account_id, 'contact': contact, 'status': 'new',
               'emailed': False, 'created': time.time()}
        with self._lock:
            self.rows.append(row)
        return dict(row)

    def emailed_since(self, since):
        """How many reports were emailed since `since` (seconds since 1970)."""
        with self._lock:
            return sum(1 for r in self.rows if r.get('emailed_at') and r['emailed_at'] >= since)

    def emailed(self, report_id):
        with self._lock:
            for row in self.rows:
                if row['id'] == report_id:
                    row['emailed'] = True
                    row['emailed_at'] = time.time()

    def listing(self):
        with self._lock:
            return [dict(r) for r in sorted(self.rows, key=lambda r: -r['created'])]


class PostgresReports(object):
    def __init__(self, connect):
        self.connect = connect

    def add(self, run_id, finding_id, what, account_id=None, contact=None):
        new_id = str(uuid.uuid4())
        with self.connect() as conn:
            row = conn.execute(
                'insert into finding_report (report_id, run_id, finding_id, what, account_id, '
                'contact) values (%s, %s, %s, %s, %s, %s) '
                'returning extract(epoch from created_at) as created',
                (new_id, run_id, finding_id, what, account_id, contact)).fetchone()
        return {'id': new_id, 'run_id': run_id, 'finding_id': finding_id, 'what': what,
                'account_id': account_id, 'contact': contact, 'status': 'new',
                'emailed': False, 'created': float(row['created'])}

    def emailed_since(self, since):
        with self.connect() as conn:
            return conn.execute('select count(*) as n from finding_report '
                                'where emailed_at >= to_timestamp(%s)', (since,)).fetchone()['n']

    def emailed(self, report_id):
        with self.connect() as conn:
            conn.execute('update finding_report set emailed_at = now() where report_id = %s',
                         (report_id,))

    def listing(self):
        with self.connect() as conn:
            rows = conn.execute(
                'select report_id, run_id, finding_id, what, account_id, contact, status, '
                'emailed_at is not null as emailed, extract(epoch from created_at) as created '
                'from finding_report order by created_at desc').fetchall()
        return [{'id': str(r['report_id']), 'run_id': str(r['run_id']),
                 'finding_id': r['finding_id'], 'what': r['what'],
                 'account_id': str(r['account_id']) if r['account_id'] else None,
                 'contact': r['contact'], 'status': r['status'], 'emailed': r['emailed'],
                 'created': float(r['created'])} for r in rows]
