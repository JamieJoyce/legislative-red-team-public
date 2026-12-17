"""The second register, written after the run, and the example library (D105).

docs/spec-live-analysis.md section 10 is the spec. Two decisions of the project
lead, November 18, 2026:

1. **The second register is written after the run, out of sight.** A reader
   chooses plain or professional and only that one is written while they watch
   (D102). When the run is done, the writing step, P11, runs once more for the
   register the reader did not choose, from the same findings and their
   `substance`. The reader already has their result; the live screen neither
   waits for this nor shows it.
2. **What enters the library.** An analysis enters the example library only
   when both registers exist. A measure fetched from congress.gov or
   govinfo.gov enters automatically, because its text is already public. An
   upload or pasted text enters only with the uploader's consent; without it,
   it stays private. An entry is permanent and shows only the output.

This module is the logic of both, with no database and no HTTP, standard
library only so the plain test suite runs it:

  - `write_other` and `combine`: the one extra P11 call and what it does to a
    stored result;
  - `origin_of`, `library_reason`, `describe`: who may enter the library and
    what a read says about it;
  - `entry_view`: what the library shows of an analysis;
  - `MemoryLibrary`: the same rules for the in-memory store `api/live.py` keeps,
    which is what the tests and a server without `LRT_STORE` use.

`api/store.py` keeps the same things in PostgreSQL (api/schema/007_library.sql)
and runs the second register as a job in the queue.

How privacy is kept until accounts exist (M2 step 7)
---------------------------------------------------
There are no accounts yet, so "private to the uploader" rests on three things:

  - an analysis is reached only by its run id, a random 128 bit UUID that is
    given only to whoever started the run (or sent the very same text, who
    holds that text already);
  - nothing lists runs: the only listing is the library, and it lists only
    entries, by an id of their own that is not the run id, so a library visitor
    never learns a run id;
  - a run that is not in the library is not served by any library route.

So holding a run id is what owning a run means, and the consent route accepts
whoever holds it. When accounts arrive, a run gains an owner and consent and
reading become theirs; nothing here has to be undone for that.
"""
import threading
import uuid

import pipeline

# The two registers, named once in `pipeline`.
REGISTERS = pipeline.REGISTERS

# The writing step, which is the only step run again.
WRITING_STEP = 'P11'

# Where an official text comes from (D105): "if it is being called from
# congress.gov, it's automatically put into the example library because it's
# already publicly available information." GovInfo is the other official source
# the resolver and fetcher of roadmap M2 steps 3 and 4 read from.
OFFICIAL_SOURCES = ('congress.gov', 'govinfo.gov')

# Where a measure came from, as analysis_run.source records it.
OFFICIAL, UPLOAD = 'official', 'upload'

# Why an analysis is in the library, as library_entry.reason records it.
BECAUSE_OFFICIAL, BECAUSE_CONSENT = 'official', 'consent'

# What a read says about each register.
READY, COMING, FAILED = 'ready', 'coming', 'failed'

# What a read says about the library.
ENTERED, WAITING, PRIVATE, BLOCKED = 'entered', 'waiting', 'private', 'blocked'

# Parts of a result the public library does not show. None: conflicts of
# interest are shown with the people they name, as the published demo shows
# them, because the project lead ruled that names are in and precision is the
# requirement (D80: "We want to be precise about names"), and the hold that was
# here until the review queue exists went against that ruling (D119). The
# mechanism stays, so a part can be held later by a decision of the lead's.
HELD_FOR_REVIEW = ()
HELD_NOTE = ('Conflicts of interest name people, so they are held for review before '
             'they are shown in the public library. The review is not built yet.')

# What a reader of the library is not shown: the price of the run and what it
# cost, which are about the person who paid for it, not about the measure; and
# the record of conflicts of interest that did not pass the gates, which name
# people with ties no page read in full confirmed. Those are not shown anywhere
# (D121: a tie that cannot be sourced is left out rather than guessed), and the
# library is a place things are shown. Conflicts that passed are shown (D119).
NOT_PUBLIC = ('quote', 'settled', 'actual_cost_usd', 'budget_cents',
              'conflicts_withheld')


def other_register(register):
    """The register the reader did not choose."""
    if register not in pipeline.REGISTERS:
        raise ValueError('register must be one of %s, not %r'
                         % (', '.join(pipeline.REGISTERS), register))
    return [r for r in pipeline.REGISTERS if r != register][0]


def registers_of(result):
    """The registers a stored result is written in, in the order REGISTERS names them."""
    have = set((result or {}).get('registers') or [])
    if (result or {}).get('register') in pipeline.REGISTERS:
        have.add(result['register'])
    return [r for r in pipeline.REGISTERS if r in have]


def has_both(result):
    return registers_of(result) == list(pipeline.REGISTERS)


# ------------------------------------------------------- the second register

def writing_input(result):
    """What the writing step is given: each shown finding's id, title and substance.

    The same three keys `pipeline` carries to P11 in the run itself, so the
    second register is written from exactly the material the first was.
    """
    items = []
    for finding in (result or {}).get('findings') or []:
        # The analyst's title, as the first register was written from (D134).
        item = {'id': finding.get('claim_id'),
                'title': finding.get('title_as_found') or finding.get('title'),
                'substance': finding.get('substance'),
                'harm': finding.get('harm'),
                # The checked facts the first register was written with (D127).
                'facts': finding.get('facts')}
        item = dict((k, v) for k, v in item.items() if v)
        if item.get('id'):
            items.append(item)
    return items


def write_other(result, the_model, register=None):
    """Run P11 once for the other register. Returns what it wrote.

    {'register', 'status', 'written': {id: text}, 'held': {id: why}, 'cost_usd',
     'problem'}

    `status` is the unit's own: 'complete', or 'no_reply' or 'unparsed_reply',
    which the caller may retry. A result with no shown finding needs no call
    and is complete at once.

    A finding the step neither wrote nor held is treated as held, with a reason
    that says so: the library shows every finding in both registers, and a
    finding with text in only one of them would differ between the two.
    """
    register = register or other_register(result.get('register'))
    items = writing_input(result)
    out = {'register': register, 'status': 'complete', 'written': {}, 'titles': {},
           'held': {}, 'cost_usd': 0, 'problem': ''}
    if not items:
        return out
    # In batches, as in the run itself (D131): one call for every finding wrote
    # nothing on the Epstein Files Act.
    batches = pipeline.writing_units(items)
    context = {'measure': result.get('text') or '', 'sections': {},
               'register': register, 'carry': {'written_input': batches}}
    spent = getattr(the_model, 'spent', lambda: 0)
    before = spent() or 0
    import concurrent.futures as futures
    with futures.ThreadPoolExecutor(max_workers=pipeline.concurrency()) as pool:
        units = list(pool.map(lambda u: pipeline.run_unit(WRITING_STEP, u, context, the_model),
                              sorted(batches)))
    out['cost_usd'] = round((spent() or 0) - before, 6)
    failed = [u for u in units if u.get('status') != 'complete']
    if failed:
        out['status'] = failed[0].get('status')
        out['problem'] = '; '.join(u.get('problem') or '' for u in failed)
        return out
    output = {'written': [w for u in units for w in (u.get('output') or {}).get('written') or []],
              'held': [h for u in units for h in (u.get('output') or {}).get('held') or []]}
    wanted = set(i['id'] for i in items)
    for item in output.get('held') or []:
        if isinstance(item, dict) and str(item.get('id')) in wanted:
            out['held'][str(item['id'])] = item.get('why') or 'no reason given'
    for item in output.get('written') or []:
        if isinstance(item, dict) and str(item.get('id')) in wanted:
            cid = str(item['id'])
            if cid not in out['held'] and (item.get('text') or '').strip():
                out['written'][cid] = item['text']
                if str(item.get('title') or '').strip():
                    out['titles'][cid] = str(item['title']).strip()
    for cid in sorted(wanted):
        if cid not in out['written'] and cid not in out['held']:
            out['held'][cid] = 'the writing step did not write it in the %s register' % register
    return out


def combine(result, second):
    """The stored result with both registers. A finding held in one is held in both.

    Each shown finding gains `texts`, {register: text} for both registers, and
    keeps `text` in the register the reader chose, so everything that read a
    one-register result reads this one unchanged. A finding the second pass
    held is taken out of `findings` and recorded in `held_by_writing` with the
    reason and the register it could not be written in, exactly as a finding
    held in the first register already is (D102): the two registers never
    differ in what they say.
    """
    first = result.get('register')
    register = second['register']
    held = dict(result.get('held_by_writing') or {})
    findings = []
    newly_held = []
    for finding in result.get('findings') or []:
        cid = finding.get('claim_id')
        texts = dict(finding.get('texts') or {})
        texts[first] = finding.get('text') or ''
        if cid in second['held']:
            # Shown in the analyst's words in this register, not taken out
            # (D137): nothing is withheld for how it reads (D84).
            held[cid] = 'In the %s register: %s' % (register, second['held'][cid])
            newly_held.append(cid)
            texts[register] = finding.get('substance') or finding.get('text') or ''
        else:
            texts[register] = second['written'].get(cid, '')
        # Each register's own title (D134); the analyst's where none was written.
        titles = dict(finding.get('titles') or {})
        titles[first] = finding.get('title') or ''
        titles[register] = (second.get('titles') or {}).get(cid) or \
            finding.get('title_as_found') or finding.get('title') or ''
        findings.append(dict(finding, texts=texts, titles=titles))
    out = dict(result, findings=findings, held_by_writing=held,
               registers=list(pipeline.REGISTERS))
    out['second_register'] = {'register': register, 'held': newly_held,
                              'cost_usd': second.get('cost_usd') or 0}
    return out


# ------------------------------------------------------------- the library

def _host(value):
    value = (value or '').strip().lower()
    for prefix in ('https://', 'http://'):
        if value.startswith(prefix):
            value = value[len(prefix):]
    return value.split('/')[0].split(':')[0]


def origin_of(source=None, public=None):
    """Where a measure came from: OFFICIAL or UPLOAD.

    Read from the run's input. `source` is either a name or link, or the
    record `api/fetch_text.py` returns for a measure given as a link or a bill
    number, which says `public: true` and names the file it read in `url`.
    `public` True, a source record saying `public: true`, or a source naming
    congress.gov or govinfo.gov (as a name or a link) is official. Anything
    else, and nothing at all, is an upload: when the input does not say, the
    analysis is kept private rather than published.
    """
    if public is True:
        return OFFICIAL
    if isinstance(source, dict):
        if source.get('public') is True:
            return OFFICIAL
        names = [source.get('url'), source.get('source')]
    else:
        names = [source]
    for name in names:
        host = _host(name if isinstance(name, str) else '')
        for official in OFFICIAL_SOURCES:
            if host == official or host.endswith('.' + official):
                return OFFICIAL
    return UPLOAD


def library_reason(origin, consent):
    """Why an analysis may enter the library, or None if it may not."""
    if origin == OFFICIAL:
        return BECAUSE_OFFICIAL
    if consent is True:
        return BECAUSE_CONSENT
    return None


def describe(origin, consent, second_state, entry_id=None):
    """What a read of a run says about the library.

    {'state', 'source', 'consent', 'entry'}. `state` is one of:
      entered   in the library; `entry` is its address there
      waiting   it will enter once the second register is written
      blocked   it may enter, but the second register could not be written
      private   an upload without consent: it stays with whoever started it
    """
    out = {'source': origin, 'consent': bool(consent)}
    if entry_id:
        out['state'] = ENTERED
        out['entry'] = '/library/%s' % entry_id
    elif library_reason(origin, consent) is None:
        out['state'] = PRIVATE
    elif second_state == FAILED:
        out['state'] = BLOCKED
    else:
        out['state'] = WAITING
    return out


def entry_for(origin, consent, own, same_text):
    """The library entry a run's read points to: its own, or, for a run that may
    enter, the entry of the same text, index and pipeline that entered first.

    The library holds one example per text (api/schema/007_library.sql), so a
    second run of the same text that may enter is in the library as that entry.
    A run that may not enter is not, whoever else published the same text.
    """
    if own:
        return own
    if same_text and library_reason(origin, consent) is not None:
        return same_text
    return None


def register_states(result, second_state):
    """{register: ready | coming | failed} for a finished run."""
    first = (result or {}).get('register')
    out = {}
    for register in pipeline.REGISTERS:
        if register in registers_of(result):
            out[register] = READY
        elif first in pipeline.REGISTERS:
            out[register] = FAILED if second_state == FAILED else COMING
    return out


def title_of(result):
    """The measure's short name, from classification, else the official title a
    fetched text carries, or '' when it has neither."""
    classification = ((result or {}).get('parts') or {}).get('classification') or {}
    short = (classification.get('short') or '').strip() if isinstance(classification, dict) else ''
    source = (result or {}).get('source')
    if not short and isinstance(source, dict):
        short = (source.get('title') or '').strip()
    return short


def counts_of(result):
    counts = dict((s, 0) for s in ('critical', 'significant', 'minor'))
    for finding in (result or {}).get('findings') or []:
        if finding.get('severity') in counts:
            counts[finding['severity']] += 1
    return counts


def public_result(result):
    """What the library shows of a stored result: the output, and only the output.

    The result is never a log, so there is nothing to replay (the play-once
    rule, spec section 2). Taken out: the price and cost of the run, and the
    parts held for review (HELD_FOR_REVIEW), each replaced by an empty part and
    a note saying why.
    """
    out = dict((k, v) for k, v in (result or {}).items() if k not in NOT_PUBLIC)
    parts = dict(out.get('parts') or {})
    for part in HELD_FOR_REVIEW:
        if part == 'conflicts':
            parts[part] = {'conflicts': [], 'conf_note': HELD_NOTE}
        else:
            parts[part] = {}
    out['parts'] = parts
    out['held_for_review'] = list(HELD_FOR_REVIEW)
    return out


def citation_of(result):
    """The official text an entry is of, from the result's `source`, or {}.

    A measure given as a link or a bill number carries the record
    `api/fetch_text.py` made of it: the citation (S. 5653), the text version's
    identifier and name, and the address of the official file it was read from.
    Pasted or uploaded text has none.
    """
    source = (result or {}).get('source')
    if not isinstance(source, dict):
        return {}
    out = {'citation': source.get('citation'),
           'text_version_id': source.get('text_version_id'),
           'version_name': source.get('version_name'),
           'source_url': source.get('url')}
    return dict((k, v) for k, v in out.items() if v)


def entry_summary(entry_id, title, reason, entered_at, result):
    """One row of `GET /library`, with the citation and file link of an official text."""
    out = {'id': str(entry_id), 'title': title or 'Untitled measure',
           'source': OFFICIAL if reason == BECAUSE_OFFICIAL else UPLOAD,
           'entered_at': entered_at, 'counts': counts_of(result),
           'findings': len((result or {}).get('findings') or []),
           'registers': registers_of(result),
           'address': '/library/%s' % entry_id}
    out.update(citation_of(result))
    return out


def entry_view(entry_id, title, reason, entered_at, result):
    """`GET /library/{id}`: the entry and its output, never a live view."""
    out = entry_summary(entry_id, title, reason, entered_at, result)
    out.update({'state': 'done', 'result': public_result(result),
                'register': (result or {}).get('register'),
                'register_states': register_states(result, None)})
    return out


# ------------------------------------------------------- the in-memory store

class MemoryLibrary(object):
    """The second register and the library for `live.MemoryStore`, in memory.

    Lost on restart, like every in-memory run. One per `live.Registry`. Its
    clock is a counter rather than the time, so the order of entries is exact
    in tests.
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.runs = {}          # run id -> {origin, consent, second, entry}
        self.entries = {}       # entry id -> {run_id, title, reason, entered_at}
        self.order = 0

    def note(self, run_id, origin, consent):
        with self.lock:
            self.runs[run_id] = {'origin': origin, 'consent': bool(consent),
                                 'second': None, 'entry': None}

    def info(self, run_id):
        with self.lock:
            return dict(self.runs.get(run_id) or {})

    def after_run(self, run, make_model):
        """Write the second register for a finished run, then enter it if it may.

        Called from the run's own thread after `Run.finish`, so the reader has
        already been sent `done` and their result: this is the background.
        """
        if run.state != 'done' or not run.result:
            return
        with self.lock:
            if run.id not in self.runs:
                self.runs[run.id] = {'origin': UPLOAD, 'consent': False,
                                     'second': None, 'entry': None}
            self.runs[run.id]['second'] = COMING
        try:
            second = write_other(run.result, make_model())
        except Exception:                       # a failed second register is recorded
            second = {'status': 'error'}
        with self.lock:
            if second.get('status') != 'complete':
                self.runs[run.id]['second'] = FAILED
                return
            run.result = combine(run.result, second)
            self.runs[run.id]['second'] = READY
        self.enter_if_due(run)

    def enter_if_due(self, run):
        with self.lock:
            info = self.runs.get(run.id)
            if not info or info['entry'] or not has_both(run.result):
                return info and info['entry']
            reason = library_reason(info['origin'], info['consent'])
            if reason is None:
                return None
            # One entry per text: the same text analysed twice is one example.
            subject = run.result.get('subject_hash')
            for entry_id, entry in self.entries.items():
                if subject and entry['subject_hash'] == subject:
                    info['same_text'] = entry_id
                    return None
            self.order += 1
            entry_id = str(uuid.uuid4())
            self.entries[entry_id] = {'run_id': run.id, 'title': title_of(run.result),
                                      'reason': reason, 'entered_at': self.order,
                                      'subject_hash': subject}
            info['entry'] = entry_id
            return entry_id

    def consent(self, run, consent):
        """Give or take back consent. Returns (ok, why) and enters the run when due."""
        with self.lock:
            info = self.runs.setdefault(run.id, {'origin': UPLOAD, 'consent': False,
                                                 'second': None, 'entry': None})
            if info['entry'] and not consent:
                return False, 'an analysis in the library stays there: entries are permanent'
            info['consent'] = bool(consent)
        if run.state == 'done':
            self.enter_if_due(run)
        return True, ''

    def describe_run(self, run):
        return self.read_run(run)[1]

    def read_run(self, run):
        """The run's summary and its library state, taken together.

        `after_run` replaces `run.result` and marks the second register ready
        under this lock, so reading both under it never pairs a register said
        to be ready with a result that does not yet carry it.
        """
        with self.lock:
            summary = run.summary()
            info = dict(self.runs.get(run.id) or {})
        origin, consent = info.get('origin', UPLOAD), info.get('consent')
        entry = entry_for(origin, consent, info.get('entry'), info.get('same_text'))
        out = {'library': describe(origin, consent, info.get('second'), entry)}
        if summary.get('result'):
            out['register_states'] = register_states(summary['result'], info.get('second'))
        return summary, out

    def listing(self, registry):
        with self.lock:
            rows = sorted(self.entries.items(), key=lambda kv: -kv[1]['entered_at'])
        out = []
        for entry_id, entry in rows:
            run = registry.get(entry['run_id'])
            out.append(entry_summary(entry_id, entry['title'], entry['reason'],
                                     entry['entered_at'], run.result if run else {}))
        return out

    def read(self, registry, entry_id):
        with self.lock:
            entry = self.entries.get(entry_id)
        if entry is None:
            return None
        run = registry.get(entry['run_id'])
        return entry_view(entry_id, entry['title'], entry['reason'], entry['entered_at'],
                          run.result if run else {})
