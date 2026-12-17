"""Runs in progress, what they have done so far, and the rule that they play once.

docs/spec-live-analysis.md is the spec and decision D104 the decision. The
live screen is a view of a run in progress, never of an analysis. So:

  - a run keeps a log of its events only while it is running;
  - anyone watching gets the log so far and then each event as it happens,
    which is how a reload or a second viewer joins the same run live;
  - when the run ends, every watcher is sent the last event, and the log is
    thrown away. Nothing can watch a finished run, and the result is all that
    is left, so the animation cannot be played a second time by any route.

Standard library only, so the tests run anywhere. `api/web.py` is the HTTP
layer over it.

Where results are kept is a store, and there are two with the same methods
(`start`, `read`, `live`, and for the library of D105 `consent`,
`library_list` and `library_read`):

  - `MemoryStore`, below: runs and results in memory, as the demo server keeps
    them, lost on restart. The tests use it, and it is the default.
  - `store.PostgresStore` in `api/store.py`: each analysis is a job in the
    PostgreSQL queue, checkpointed unit by unit, retried, and its result and
    records written to the database, so it survives a restart (M1 steps 1
    and 3). Its workers run in this same process and emit into the same `Run`
    objects, which is how the event log stays in memory and is never written
    anywhere, whichever store holds the result.
"""
import queue
import threading
import time
import uuid

RUNNING, DONE, FAILED = 'running', 'done', 'failed'

# What a watcher's queue is told when there is nothing more: the end marker.
END = object()


class Finished(Exception):
    """Raised when someone asks to watch a run that has already ended."""


class Run(object):
    def __init__(self, run_id, register, characters):
        self.id = run_id
        self.register = register
        self.characters = characters
        self.state = RUNNING
        self.started = time.time()
        self.result = None
        self.error = None
        # The account that ran a draft, and what "My drafts" calls it (M2 step
        # 7, D167). None for an official bill, which is public.
        self.owner = None
        self.title = None
        # The knowledge index the run used, and when it ended (M2 step 6).
        self.index_version = None
        self.finished = None
        self._log = []                  # the events so far; None once ended
        self._watchers = []
        self._lock = threading.Lock()

    # ---- what the run does

    def emit(self, kind, data):
        """Record one event and hand it to everyone watching."""
        with self._lock:
            if self._log is None:
                return None             # ended: nothing more is recorded
            event = {'seq': len(self._log) + 1, 'event': kind,
                     'data': dict(data, seq=len(self._log) + 1,
                                  t=round(time.time() - self.started, 2))}
            self._log.append(event)
            for watcher in self._watchers:
                watcher.put(event)
            return event

    def finish(self, result, cleared, set_aside, result_url):
        """End the run with its result. The last event goes out, then the log goes."""
        self._end(DONE, 'done', {'cleared': list(cleared),
                                 'set_aside': list(set_aside),
                                 'result': result_url},
                  result=result)

    def fail(self, error):
        self._end(FAILED, 'failed', {'error': error}, error=error)

    def _end(self, state, kind, data, result=None, error=None):
        self.emit(kind, data)
        with self._lock:
            self.state = state
            self.finished = time.time()
            self.result = result
            self.error = error
            self._log = None            # the play-once rule, as a property of the data
            watchers, self._watchers = self._watchers, []
        for watcher in watchers:
            watcher.put(END)

    # ---- watching it

    def watch(self, after=0):
        """A queue of every event after `after`, then each new one, then END.

        Raises Finished for a run that has ended: there is nothing to watch,
        only a result to read.
        """
        with self._lock:
            if self._log is None:
                raise Finished(self.state)
            q = queue.Queue()
            for event in self._log:
                if event['seq'] > after:
                    q.put(event)
            self._watchers.append(q)
            return q

    def unwatch(self, q):
        with self._lock:
            if q in self._watchers:
                self._watchers.remove(q)

    def log_length(self):
        with self._lock:
            return None if self._log is None else len(self._log)

    def summary(self):
        """What GET /analyses/{id} returns."""
        out = {'id': self.id, 'state': self.state, 'register': self.register,
               'characters': self.characters}
        if self.state == RUNNING:
            out['events'] = '/analyses/%s/events' % self.id
        elif self.state == DONE:
            out['result'] = self.result
        else:
            out['error'] = self.error
        return out


class Registry(object):
    def __init__(self):
        self._runs = {}
        self._lock = threading.Lock()
        # The second register and the library for the in-memory store (D105),
        # made by `MemoryStore` the first time it is needed.
        self.library = None

    def create(self, register, characters, run_id=None):
        run = Run(run_id or uuid.uuid4().hex, register, characters)
        with self._lock:
            self._runs[run.id] = run
        return run

    def get(self, run_id):
        with self._lock:
            return self._runs.get(run_id)


def outcome(result):
    """Which possible problems were shown and which were set aside.

    A plain review finding combined into a pipeline finding it repeats is shown,
    as part of that finding (M1 step 5.2), so its tick is cleared, not set aside.
    """
    shown = []
    for finding in result.get('findings') or []:
        shown.append(finding.get('claim_id'))
        shown.extend(finding.get('plain_review_ids') or [])
        # A finding consolidation folded into this one is shown as part of it (D137).
        shown.extend(m.get('claim_id') for m in finding.get('merged_from') or []
                     if isinstance(m, dict))
    shown_set = set(shown)
    every = [lead['id'] for lead in (result.get('leads') or [])]
    return shown, [i for i in every if i not in shown_set]


def start(registry, text, register, make_model, analyse_fn=None, before=None, after=None,
          **options):
    """Begin a run in a thread and return it at once.

    `make_model` is called inside the thread, so a missing credential is a
    failed run rather than a failed request. `analyse_fn` defaults to
    `analyse.analyse` and is a parameter so tests can run without a model.

    `after(run)`, when given, is called in the same thread once the run has
    finished and every watcher has been sent `done`: work the reader does not
    wait for, which is where the second register is written (D105).
    `before(run)`, when given, is called once the run exists and before its
    thread starts, so what the library is told about the run (its origin and
    consent) is in place before the run can finish.
    """
    if analyse_fn is None:
        import analyse
        analyse_fn = analyse.analyse
    source = options.pop('source', None)
    run = registry.create(register, len(text))
    announce_source(run, source)
    if before is not None:
        before(run)

    def work():
        try:
            result = analyse_fn(text, make_model(), register=register,
                                on_event=run.emit, **options)
        except Exception as problem:            # a failed analysis is a result too
            run.fail('%s: %s' % (type(problem).__name__, problem))
            return
        if result.get('state', 'done') != 'done':
            run.fail('the analysis ended as %s' % result.get('state'))
            run.result = result
            return
        if source:
            result = dict(result, source=source)
        cleared, set_aside = outcome(result)
        run.finish(result, cleared, set_aside, '/analyses/%s' % run.id)
        if after is not None:
            try:
                after(run)
            except Exception:               # background work never changes the run
                pass

    threading.Thread(target=work, daemon=True).start()
    return run


def announce_source(run, source):
    """The first event of a run on fetched text: what official text it is and where it came from.

    `source` is what `api/fetch_text.py` returns for a link or a bill number
    (docs/spec-live-analysis.md section 3). It comes before `intake`, which is
    the phase "Getting the official text" ending. Nothing for pasted text.
    """
    if source:
        run.emit('source', dict(source))


class MemoryStore(object):
    """Runs and their results in memory, lost on restart: `api/web.py`'s default.

    One per request is fine: it holds nothing but the registry it was given.
    `make_model` and `analyse_fn` are passed through to `start`.
    """

    def __init__(self, registry, make_model, analyse_fn=None):
        self.registry = registry
        self.make_model = make_model
        self.analyse_fn = analyse_fn

    def library(self):
        import library
        with self.registry._lock:
            if self.registry.library is None:
                self.registry.library = library.MemoryLibrary()
            return self.registry.library

    def existing(self, text, register, **options):
        """The in-memory store never finds an earlier run for new text (each start is
        its own run), so checkout always prices it. See PostgresStore.existing."""
        return None

    def start(self, text, register, consent=False, source=None, public=None, **options):
        """Begin a run. Returns the reply `POST /analyses` sends.

        `source` is the official text's provenance when the measure was given
        as a link or a bill number (`api/fetch_text.py`); the run announces it
        and the result carries it. `consent` is the uploader's leave for the
        library; `source` and `public` say where the text came from (D105,
        `library.origin_of`), so a fetched text, whose source says
        `public: true`, enters the library without consent.
        """
        import library
        shelf = self.library()
        origin = library.origin_of(source, public)
        # Only the fetcher's record is provenance the run keeps; a bare name or
        # link says where the text came from and nothing more.
        record = source if isinstance(source, dict) else None
        owner, title = options.pop('owner', None), options.pop('title', None)

        def before(r):
            r.owner, r.title = owner, title
            r.index_version = options.get('index_version')
            shelf.note(r.id, origin, consent)
        run = start(self.registry, text, register, self.make_model,
                    analyse_fn=self.analyse_fn, source=record,
                    before=before,
                    after=lambda r: shelf.after_run(r, self.make_model), **options)
        return {'id': run.id, 'state': run.state, 'register': register,
                'events': '/analyses/%s/events' % run.id,
                'result': '/analyses/%s' % run.id, 'existing': False}

    def read(self, run_id):
        """What `GET /analyses/{id}` returns, or None for an unknown id."""
        run = self.registry.get(run_id)
        if run is None:
            return None
        import freshness
        summary, described = self.library().read_run(run)
        return dict(summary, owner=run.owner,
                    freshness=freshness.describe(run.index_version, run.started, run.finished),
                    **described)

    def drafts(self, account_id):
        """The account's own analyses, newest first, for "My drafts" (D169)."""
        with self.registry._lock:
            runs = [r for r in self.registry._runs.values() if r.owner == account_id]
        runs.sort(key=lambda r: -r.started)
        return [dict(id=r.id, title=r.title or 'Untitled draft', state=r.state,
                     started=r.started, finished=r.finished,
                     **self.library().describe_run(r)) for r in runs]

    def consent(self, run_id, consent):
        """Give or take back leave for the library. (summary, refusal) or None."""
        run = self.registry.get(run_id)
        if run is None:
            return None
        ok, why = self.library().consent(run, consent)
        return self.read(run_id), (None if ok else why)

    def library_list(self):
        return self.library().listing(self.registry)

    def library_read(self, entry_id):
        return self.library().read(self.registry, entry_id)

    def live(self, run_id):
        """The run itself, which can be watched while it runs, or None."""
        return self.registry.get(run_id)
