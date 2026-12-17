"""Current law: the searchable copy of federal law, and the check of every claim of absence.

Roadmap M1 substep 6.10. A finding that says current law requires, forbids or
supplies nothing has no passage to quote, so gates 6 to 8 cannot hold it. Gate
9 holds it instead, until the search for the provision that would fill the gap
has run and been recorded (D25). Until November 18, 2026 there was nothing to
search: step P10 asked the model what it remembered of the law, which cannot
certify anything in either direction (D94), so every claim that reached past
the measure was withheld (D95).

This module is the corpus behind that search and the step that uses it.

The corpus
----------
`tools/build_corpus.py` builds one SQLite file holding every section of the
United States Code (official USLM XML from uscode.house.gov, at a recorded
release point) and of the Code of Federal Regulations (the eCFR versioner API,
each title at its recorded date), with a full text index. `Corpus` reads it.
The file is git-ignored; the server finds it at `var/corpus/current-law.sqlite` or
wherever `LRT_CORPUS` points. When there is no file there is no corpus, P10
runs as it did before (D94), and gate 9 goes on withholding.

What one claim goes through (`run_unit`)
----------------------------------------
1. **Frame.** One model call turns the claim into the triple roadmap M3 step
   18.1 describes, the actor not bound, the duty not imposed and the subject it
   would cover, with the words a statute or rule would use for each. Those
   words are the search terms, recorded so anyone can rerun the search.
2. **Search.** A lexical pass over the corpus, in four tiers from strictest to
   loosest: actor and duty and subject, duty and subject, actor and subject,
   then subject alone. Every query and its hit count is recorded. Repealed,
   omitted, transferred, renumbered and reserved sections are never offered.
3. **Judge.** P10 is given the claim, the measure and the candidates, each with
   numbered lines. It returns `none_found`, `partial` or `displaced`, and for a
   provision it points at lines and, if it wants, a phrase inside them. It never
   types the law's words: the tool takes them from its own copy of the official
   text, so a quote cannot be misquoted (the same structure D92 gave the
   measure). A pointer outside what it was shown is refused.
4. **Check.** For `partial` or `displaced`, a separate call is given only the
   claim and each pointed-at passage with the text around it, not P10's
   verdict or reasoning, and says whether the passage supplies the rule in
   full, covers part of it, does not address it, or cannot be told. This is
   check 2 of pass 5 of `docs/m0-merge-plan.md`, which substep 6.10.4 names.
   A provision it does not confirm is sent back. A `displaced` it confirms only
   as partial becomes `partial`, never the other way.
5. **Record.** A coverage record in the shape `api/analysis_schema.check_coverage`
   reads, with the search terms, the sources and their versions, the date, the
   queries, the candidates, every provision with the sha256 of its stored
   authority, and anything refused and why. The authority text is kept with
   it, so gate 9 can find each quoted passage word for word.

What happens to the claim (`attach`, substep 6.10.5)
----------------------------------------------------
  none_found   stands as written, with a note bounded to what was searched:
               no provision was found in the named sources as of their dates.
               Never that the law does nothing (M3 step 18.6).
  partial      stands, rewritten by P10 to what survives before the writing
               step sees it, with a note naming what covers part of it.
  displaced    is dropped, and the result says which provision displaced it.

A search that did not settle (a pointer refused, a checker that did not
confirm, a verdict that contradicts itself) is attached as not settled, and
gate 9 withholds the claim. The safe failure is the one that was already there.

The Federal Register (D152, D153). Executive orders and presidential memoranda
are never in the corpus: each claim gets one live search of the Federal
Register (`api/federal_register.py`) on the claim's subject terms, and the
judge is offered at most `PER_SOURCE['fr']` documents in force among the
CANDIDATES, each read in full at run time. A document that is not current law
(an order revoked, superseded or rescinded, in whole or in part, or any
memorandum, whose status cannot be confirmed, D155) is never offered, so it
cannot settle a claim; it is listed in the record with its label. A run with no Federal Register client, or a search the service did
not answer, says so: the record names the Federal Register as not searched.

What is not here yet, and is said in every record: the Statutes at Large, the
rule library and the semantic pass (`not_searched`). Turning a repeated
overstatement into a check question on its pattern (substep 6.10.7) is not
built.
"""
import datetime
import hashlib
import json
import os
import re
import sqlite3
import threading

import model as model_mod
import pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORPUS_ENV = 'LRT_CORPUS'
# The main checkout's var/corpus/, shared by every worktree, so the corpus is
# never inside a working folder that is later removed (D123).
import sys  # noqa: E402
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from infra.paths import shared_var  # noqa: E402
DEFAULT_PATH = shared_var('corpus', 'current-law.sqlite')

STEP = 'P10'
METHOD = 'corpus_search'
FRAME_PROMPT = 'P10_frame.txt'
CHECK_PROMPT = 'P10_check.txt'

SOURCE_NAMES = {'usc': 'United States Code',
                'cfr': 'Code of Federal Regulations (eCFR)',
                # As enacted: a later law may have changed a section (D130).
                'stat': 'United States Statutes at Large (as enacted)',
                # Searched live at run time, never stored (D152, D153).
                'fr': 'Federal Register search of executive orders and presidential '
                      'memoranda'}

# What substep 6.10.3 lists and this search does not reach yet. Written into
# every record, so the bounded wording names what was searched and nothing more.
# The Statutes at Large are searched once the corpus holds them (D130,
# `tools/build_corpus.py --add-statutes`); `not_searched_for` names them only
# when it does not.
NOT_SEARCHED = ("the knowledge index's rule library",
                'a semantic pass over the same corpus')

# How many candidates each source may offer one claim. Enough that a provision
# binding a different actor is in front of the judge as well as the obvious one.
# D153: at most 4 executive orders or presidential memoranda from the live
# Federal Register search, "the same as the CFR and the Statutes at Large".
PER_SOURCE = {'usc': 6, 'cfr': 4, 'stat': 4, 'fr': 4}

# The four tiers of the lexical pass, strictest first.
TIERS = (('actor+duty+subject', ('subject', 'duty', 'actor')),
         ('duty+subject', ('subject', 'duty')),
         ('actor+subject', ('subject', 'actor')),
         ('subject', ('subject',)))

# How much of a long section the judge is shown around its best match. The
# whole of a short section is shown.
EXCERPT_CHARS = 2400

# For the quote: up to three calls per claim (frame, judge, check).
CALLS_PER_CLAIM = 3

CHECK_FINDINGS = ('supplies_in_full', 'covers_part', 'does_not_address', 'unclear')
VERDICTS = ('none_found', 'partial', 'displaced')

STOPWORDS = set('''a an and any are as at be by for from has have in into is it its
law laws no nor not of on or other shall such that the their them there these this
those to under upon was were which who whom will with without federal current
measure bill act'''.split())


# --------------------------------------------------------------- the corpus

class Corpus(object):
    """The built index, read only. Safe to share between threads."""

    def __init__(self, path):
        if not os.path.exists(path):
            raise FileNotFoundError('no current-law corpus at %s; build it with '
                                    'python3 tools/build_corpus.py' % path)
        self.path = path
        self._local = threading.local()
        self.meta = dict(self._db().execute('SELECT key, value FROM meta').fetchall())

    def _db(self):
        db = getattr(self._local, 'db', None)
        if db is None:
            db = sqlite3.connect('file:%s?mode=ro' % self.path, uri=True)
            db.row_factory = sqlite3.Row
            self._local.db = db
        return db

    def present(self):
        """The sources this index holds, in the order they are searched."""
        try:
            listed = json.loads(self.meta.get('sources') or '[]')
        except ValueError:
            listed = []
        return [s for s in ('usc', 'cfr', 'stat') if s in listed]

    def source_version(self, source):
        if source == 'stat':
            recent = self.meta.get('stat_recent')
            return 'volumes %s%s, as enacted, downloaded %s' % (
                self.meta.get('stat_volumes', '?'),
                ' and public laws of the %s not yet in a volume' % recent if recent else '',
                self.meta.get('stat_date', '?'))
        if source == 'usc':
            return 'release point %s, %s' % (self.meta.get('usc_release_point', '?'),
                                             self.meta.get('usc_label', ''))
        oldest, newest = self.meta.get('ecfr_oldest', ''), self.meta.get('ecfr_date', '')
        if oldest and oldest != newest:
            return 'titles up to date as of %s to %s' % (oldest, newest)
        return 'up to date as of %s' % newest

    def sources(self):
        """What a coverage record names as searched, with each source's version."""
        return [{'source': SOURCE_NAMES[s], 'source_version': self.source_version(s)}
                for s in self.present()]

    def versions(self):
        keep = ('built_at', 'builder_version', 'usc_release_point', 'usc_label',
                'usc_file_sha256', 'ecfr_date', 'ecfr_oldest')
        return dict((k, self.meta[k]) for k in keep if k in self.meta)

    def get(self, citation):
        row = self._db().execute('SELECT * FROM sections WHERE citation = ?',
                                 (citation,)).fetchone()
        return dict(row) if row else None

    def search(self, terms, per_source=None):
        """Candidate provisions for a claim's search terms.

        `terms` is {'actor': [...], 'duty': [...], 'subject': [...]}. Returns
        {'queries': [...], 'candidates': [...]}: every query run, with its tier,
        source, match expression and hit count, and each candidate with its
        citation, heading, source version, full text and sha256.
        """
        per_source = per_source or PER_SOURCE
        groups = dict((k, match_group(terms.get(k) or [])) for k in ('actor', 'duty', 'subject'))
        queries, candidates, seen = [], [], set()
        for source in self.present():
            quota = per_source.get(source, 0)
            taken = 0
            done_expressions = set()
            for tier, needs in TIERS:
                if taken >= quota:
                    break
                if not all(groups[g] for g in needs):
                    continue
                expression = ' AND '.join(groups[g] for g in needs)
                if expression in done_expressions:
                    continue
                done_expressions.add(expression)
                hits = self._count(expression, source)
                queries.append({'tier': tier, 'source': SOURCE_NAMES[source],
                                'match': expression, 'hits': hits})
                if not hits:
                    continue
                for row in self._rows(expression, source, quota * 3):
                    if taken >= quota:
                        break
                    if row['citation'] in seen:
                        continue
                    seen.add(row['citation'])
                    taken += 1
                    found = dict(row)
                    found['tier'] = tier
                    found['source_name'] = SOURCE_NAMES[source]
                    candidates.append(found)
        for n, candidate in enumerate(candidates, 1):
            candidate['label'] = 'C%d' % n
        return {'queries': queries, 'candidates': candidates}

    def _count(self, expression, source):
        return self._db().execute(
            'SELECT count(*) FROM sections_fts JOIN sections s ON s.id = sections_fts.rowid '
            "WHERE sections_fts MATCH ? AND s.source = ? AND s.status = ''",
            (expression, source)).fetchone()[0]

    def _rows(self, expression, source, limit):
        return self._db().execute(
            'SELECT s.*, bm25(sections_fts, 0.0, 4.0, 1.0) AS score FROM sections_fts '
            'JOIN sections s ON s.id = sections_fts.rowid '
            "WHERE sections_fts MATCH ? AND s.source = ? AND s.status = '' "
            'ORDER BY score LIMIT ?', (expression, source, limit)).fetchall()


_SERVER_CORPUS = {}


def server_corpus():
    """The corpus the server searches, or None when none is built.

    Read from `LRT_CORPUS`, else `var/corpus/current-law.sqlite`. Opened once. A
    server with no corpus runs P10 as before and withholds every claim that
    reaches past the measure, which is safe; it never searches nothing and
    calls the result a negative.
    """
    path = os.environ.get(CORPUS_ENV) or DEFAULT_PATH
    if path not in _SERVER_CORPUS:
        _SERVER_CORPUS[path] = Corpus(path) if os.path.exists(path) else None
    return _SERVER_CORPUS[path]


# ------------------------------------------------------------ search terms

def clean_term(term):
    term = re.sub(r'[^a-z0-9 \-]', ' ', str(term or '').lower())
    words = [w for w in re.split(r'[\s\-]+', term) if w]
    if len(words) == 1 and (words[0] in STOPWORDS or len(words[0]) < 3):
        return ''
    return ' '.join(words[:4])


def terms_from(frame):
    """The search terms, from the frame's own list or, failing that, the triple's words."""
    given = frame.get('terms') if isinstance(frame.get('terms'), dict) else {}
    out = {}
    for group, field in (('actor', 'claim_actor'), ('duty', 'claim_duty'),
                         ('subject', 'claim_subject')):
        listed = given.get(group)
        if isinstance(listed, str):
            listed = [listed]
        terms = [clean_term(t) for t in (listed or []) if isinstance(t, str)]
        if not any(terms):
            terms = [clean_term(w) for w in str(frame.get(field) or '').split()]
        unique = []
        for t in terms:
            if t and t not in unique:
                unique.append(t)
        out[group] = unique[:8]
    return out


def match_group(terms):
    """One FTS5 group: the terms as quoted phrases, any of which may match."""
    phrases = ['"%s"' % t.replace('"', '') for t in terms if t]
    if not phrases:
        return ''
    return phrases[0] if len(phrases) == 1 else '(%s)' % ' OR '.join(phrases)


# --------------------------------------------------------------- excerpts

def stems(terms):
    out = set()
    for term in terms:
        for word in term.split():
            if word not in STOPWORDS and len(word) >= 3:
                out.add(word[:6])
    return out


def excerpt_lines(text, terms, budget=EXCERPT_CHARS):
    """Which lines of a section the judge is shown: all of a short one, else the
    first line and a window around the line that matches the most terms."""
    lines = text.split('\n')
    if len(text) <= budget:
        return list(range(1, len(lines) + 1))
    wanted = stems(terms)

    def score(line):
        low = line.lower()
        return sum(1 for s in wanted if s in low)
    best = max(range(len(lines)), key=lambda i: (score(lines[i]), -i))
    chosen = {0, best}
    used = len(lines[0]) + len(lines[best])
    low, high = best - 1, best + 1
    while used < budget and (low > 0 or high < len(lines)):
        for index in (high, low):
            if 0 < index < len(lines) and index not in chosen and used < budget:
                chosen.add(index)
                used += len(lines[index])
        low, high = low - 1, high + 1
    return sorted(i + 1 for i in chosen)


def candidates_block(candidates, terms):
    """The CANDIDATES block P10 reads, each line numbered as in the stored text."""
    words = [t for group in terms.values() for t in group]
    parts = ['CANDIDATES, found by searching %s. Each line is numbered as it is in '
             'the stored official text; "..." marks lines left out.'
             % ', '.join(sorted(set(c['source_name'] for c in candidates)))]
    for candidate in candidates:
        lines = candidate['text'].split('\n')
        shown = excerpt_lines(candidate['text'], words)
        candidate['lines_shown'] = shown
        body, last = [], 0
        for n in shown:
            if last and n != last + 1:
                body.append('...')
            body.append('[%d] %s' % (n, lines[n - 1]))
            last = n
        if shown and shown[-1] < len(lines):
            body.append('...')
        parts.append('%s  %s, %s (%s, %s)\n%s'
                     % (candidate['label'], candidate['citation'], candidate['heading'],
                        candidate['source_name'], candidate['source_version'],
                        '\n'.join(body)))
    return '\n\n'.join(parts)


# ---------------------------------------------------------------- the calls

def load(name):
    with open(os.path.join(pipeline.PROMPTS_DIR, name), encoding='utf-8') as handle:
        return pipeline.strip_comments(handle.read())


def claim_of(context, unit):
    carried = (context.get('carry') or {}).get(pipeline.CONTEXT_FOR[STEP]) or {}
    return carried.get(unit) if isinstance(carried, dict) else None


def call(the_model, unit, part, prompt):
    """One model call; returns (parsed, None) or (None, failed result)."""
    request = model_mod.Request(STEP, '%s#%s' % (unit, part) if part else unit,
                                pipeline.MODEL_FOR[STEP], prompt)
    try:
        reply = the_model.complete(request)
    except model_mod.ModelUnavailable as unavailable:
        return None, {'step': STEP, 'unit': unit, 'status': 'no_reply',
                      'problem': '%s call: %s' % (part or 'judge', unavailable)}
    try:
        return pipeline.parse_reply(reply), None
    except ValueError as problem:
        return None, {'step': STEP, 'unit': unit, 'status': 'unparsed_reply',
                      'problem': '%s call: %s' % (part or 'judge', problem)}


def frame_prompt(claim):
    return '%s\n\nCLAIM:\n%s' % (load(FRAME_PROMPT),
                                 json.dumps(claim, ensure_ascii=False, indent=1, sort_keys=True))


def check_prompt(claim, frame, provisions, by_label):
    shown = []
    for n, provision in enumerate(provisions, 1):
        candidate = by_label[provision['candidate']]
        shown.append('P%d  %s (%s, %s)\nPASSAGE:\n%s\nTEXT AROUND IT:\n%s'
                     % (n, provision['citation'], candidate['source_name'],
                        candidate['source_version'], provision['quoted_passage'],
                        around(candidate['text'], provision['quoted_passage'])))
    said = {'actor not bound': frame.get('claim_actor'),
            'duty not imposed': frame.get('claim_duty'),
            'subject it would cover': frame.get('claim_subject'),
            'the claim': (claim or {}).get('substance') or (claim or {}).get('title') or ''}
    return '%s\n\nCLAIM:\n%s\n\nPROVISIONS:\n%s' % (
        load(CHECK_PROMPT), json.dumps(said, ensure_ascii=False, indent=1, sort_keys=True),
        '\n\n'.join(shown))


def around(text, passage, chars=1200):
    at = text.find(passage)
    if at < 0:
        return passage
    start = max(0, at - chars // 2)
    end = min(len(text), at + len(passage) + chars // 2)
    return text[start:end]


# ------------------------------------------------------- pointers to quotes

def quote_from(candidate, lines, phrase=''):
    """The passage a pointer addresses, taken from the stored text. Or (None, why)."""
    text_lines = candidate['text'].split('\n')
    try:
        numbers = sorted(set(int(n) for n in lines or []))
    except (TypeError, ValueError):
        return None, 'a line number is not a whole number: %r' % (lines,)
    if not numbers:
        return None, 'no line was pointed at'
    shown = set(candidate.get('lines_shown') or [])
    outside = [n for n in numbers if n not in shown]
    if outside:
        return None, 'lines %s were not shown to the step, so it cannot have read them' % outside
    first, last = numbers[0], numbers[-1]
    passage = '\n'.join(text_lines[first - 1:last])
    if phrase:
        inside = pipeline.locate(passage, phrase)
        if inside:
            passage = passage[inside[0]:inside[1]]
    return passage, ''


def pointed(judge, by_label):
    """P10's provisions as quotes from the stored text, and what was refused."""
    kept, refused = [], []
    for item in judge.get('provisions') or []:
        if not isinstance(item, dict):
            continue
        label = str(item.get('candidate') or '').strip()
        if label not in by_label:
            refused.append({'pointer': item, 'why': 'names %r, which is not one of the '
                            'candidates the search found, so it rests on recollection'
                            % (label or item.get('citation'))})
            continue
        candidate = by_label[label]
        passage, why = quote_from(candidate, item.get('lines'), item.get('phrase') or '')
        if passage is None:
            refused.append({'pointer': item, 'why': why})
            continue
        if passage not in candidate['text']:          # cannot happen; checked anyway
            refused.append({'pointer': item, 'why': 'the passage is not in the stored text'})
            continue
        kept.append({'candidate': label, 'citation': candidate['citation'],
                     'authority_sha256': candidate['sha256'],
                     'quoted_passage': passage,
                     'binds_actor': str(item.get('binds_actor') or '').strip(),
                     'reach_note': str(item.get('reach_note') or '').strip(),
                     'source': candidate['source_name'],
                     'source_version': candidate['source_version'],
                     'url': candidate['url'],
                     'file_sha256': candidate['file_sha256']})
    return kept, refused


def settle(verdict, provisions, check):
    """The verdict the record carries once the checker has read the passages.

    Returns (verdict, provisions kept, settled, why not settled). Only a
    provision the checker confirms counts. A displacement it confirms only in
    part is recorded as partial. Anything it does not confirm is sent back,
    and if nothing is left the claim is not settled rather than turned into a
    negative, because a candidate the step thought covered the claim is not
    evidence that nothing does.
    """
    findings = {}
    for item in (check or {}).get('checks') or []:
        if isinstance(item, dict):
            findings[str(item.get('provision') or '').strip()] = item
    kept = []
    for n, provision in enumerate(provisions, 1):
        item = findings.get('P%d' % n) or {}
        finding = item.get('finding')
        provision = dict(provision, checker_finding=finding if finding in CHECK_FINDINGS
                         else None, checker_why=str(item.get('why') or ''))
        if finding in ('supplies_in_full', 'covers_part'):
            kept.append(provision)
    if not kept:
        return verdict, provisions, False, (
            'the separate checker did not confirm that any named provision supplies or '
            'covers the rule, so the candidates go back and the claim is not settled')
    if verdict == 'displaced' and not any(p['checker_finding'] == 'supplies_in_full'
                                          for p in kept):
        verdict = 'partial'
    return verdict, kept, True, ''


# ------------------------------------------------------------- the record

def now():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + 'Z'


def bounded_note(verdict, sources, provisions, searched_at, unsearched=()):
    """The fixed wording a reader sees. A template, so it cannot drift past its bound.

    `unsearched` names the sources this run did not search (`unsearched_sources`).
    D158: the note names only those, so it never says a source went unsearched
    when it was searched.
    """
    day = searched_at[:10]
    named = ' and the '.join('%s (%s)' % (s['source'], s['source_version']) for s in sources)
    if verdict == 'none_found':
        missed = list(unsearched) + ['rules outside these sources']
        said = missed[0] if len(missed) == 1 else '%s or %s' % (', '.join(missed[:-1]),
                                                                missed[-1])
        return ('No provision that supplies this was found in the %s. The search ran on %s (UTC). '
                'It did not cover %s.' % (named, day, said))
    cites = ', '.join(sorted(set(p['citation'] for p in provisions)))
    if verdict == 'partial':
        return ('Part of this is covered by %s. The search ran on %s over the %s.'
                % (cites, day, named))
    return ('This is supplied by %s, so the claim was dropped. The search ran on %s over the %s.'
            % (cites, day, named))


FR_NOT_SEARCHED = 'the Federal Register (executive orders and presidential memoranda)'


def not_searched_for(corpus, fr_part=None):
    """What substep 6.10.3 lists and this search did not reach, for this corpus."""
    missing = [] if 'stat' in corpus.present() else ['United States Statutes at Large']
    if not (fr_part or {}).get('searched'):
        missing.append(FR_NOT_SEARCHED)
    return missing + list(NOT_SEARCHED)


def unsearched_sources(corpus, fr_part=None):
    """The sources of current law this run did not search, as the none-found note names them (D158)."""
    missing = [] if 'stat' in corpus.present() else ['the Statutes at Large']
    if not (fr_part or {}).get('searched'):
        missing.append(FR_NOT_SEARCHED)
    return missing


def fr_source(fr_part):
    """The Federal Register as a coverage record names a searched source: its name and the day."""
    return {'source': SOURCE_NAMES['fr'],
            'source_version': 'run live on %s' % fr_part['searched_at'][:10]}


def search_federal_register(client, terms, first_label):
    """The live Federal Register search for one claim (D153).

    One search on the claim's subject terms. The first `PER_SOURCE['fr']`
    documents in force, by the Federal Register's relevance order, are read in
    full and become candidates. Documents that are not current law (D153,
    D155: orders revoked, superseded or rescinded, in whole or in part, and
    every memorandum) are never offered and are kept with their label. Returns (candidates, part for the record).
    """
    import federal_register
    if client is None:
        return [], {'searched': False, 'why': 'no Federal Register client in this run'}
    try:
        found = client.search(terms.get('subject') or [])
    except federal_register.Unavailable as problem:
        return [], {'searched': False, 'why': problem.message}
    quota = PER_SOURCE.get('fr', 0)
    candidates, not_current, unread, not_offered = [], [], [], []
    for document in found['documents']:
        if not federal_register.carries_weight(document):
            not_current.append(federal_register.summary(document))
            continue
        if len(candidates) >= quota:
            not_offered.append(federal_register.summary(document))
            continue
        try:
            document = client.read(document)
        except federal_register.Unavailable as problem:
            unread.append(dict(federal_register.summary(document), why=problem.message))
            continue
        candidate = federal_register.as_candidate(
            document, 'C%d' % (first_label + len(candidates)))
        candidate['tier'] = 'subject (live search)'
        candidate['document'] = federal_register.summary(document)
        candidates.append(candidate)
    part = {'searched': True, 'query': found['query'], 'url': found['url'],
            'hits': found['count'], 'searched_at': found['searched_at'],
            'offered': [c['document'] for c in candidates],
            'not_current': not_current, 'unread': unread,
            # In force and matched, past the 4 the judge may be offered (D153).
            'not_offered': not_offered}
    return candidates, part


def record_for(unit, frame, terms, search, corpus, verdict, provisions, refused, check,
               settled, why, searched_at, fr_part=None):
    triple = '|'.join(str(frame.get(k) or '') for k in
                      ('claim_actor', 'claim_duty', 'claim_subject'))
    cid = 'cov-' + hashlib.sha256(('%s|%s|%s' % (unit, triple, searched_at))
                                  .encode('utf-8')).hexdigest()[:16]
    sources = corpus.sources()
    if (fr_part or {}).get('searched'):
        sources = sources + [fr_source(fr_part)]
    return {
        'coverage_id': cid,
        'run_id': '',
        'claim_id': unit,
        'claim_kind': 'finding',
        'claim_actor': str(frame.get('claim_actor') or '').strip(),
        'claim_duty': str(frame.get('claim_duty') or '').strip(),
        'claim_subject': str(frame.get('claim_subject') or '').strip(),
        'search_terms': terms,
        'verdict': verdict,
        'settled': settled,
        'why_not_settled': why,
        'searched_at': searched_at,
        'sources': sources,
        'not_searched': not_searched_for(corpus, fr_part),
        'federal_register': fr_part,
        'corpus': corpus.versions(),
        'method': METHOD,
        'lexical_pass': {
            'queries': search['queries'],
            'candidates': [{'label': c['label'], 'citation': c['citation'],
                            'heading': c['heading'], 'source': c['source_name'],
                            'source_version': c['source_version'], 'tier': c['tier'],
                            'authority_sha256': c['sha256'],
                            'lines_shown': c.get('lines_shown') or []}
                           for c in search['candidates']]},
        'semantic_pass': None,
        'provisions': provisions,
        'refused': refused,
        'checker': check,
        'bounded_note': bounded_note(verdict, sources, provisions, searched_at,
                                     unsearched_sources(corpus, fr_part))
        if settled else '',
        'recheck_due': False,
    }


def run_unit(unit, context, the_model, routing=None):
    """P10 on one claim, against the corpus. Never raises; returns a unit result."""
    corpus = context['corpus']
    claim = claim_of(context, unit)
    if not claim:
        return {'step': STEP, 'unit': unit, 'status': 'no_context',
                'problem': 'no claim of absence carried for %s' % unit}

    frame, failed = call(the_model, unit, 'frame', frame_prompt(claim))
    if failed:
        return failed
    terms = terms_from(frame)
    searched_at = now()
    if not terms['subject']:
        output = {'method': METHOD, 'certified': False, 'frame': frame,
                  'why_not_certified': 'the claim could not be framed as a search: no '
                                       'subject was given, so nothing was searched'}
        return {'step': STEP, 'unit': unit, 'status': 'complete', 'output': output}

    search = corpus.search(terms)
    fr_candidates, fr_part = search_federal_register(
        context.get('federal_register'), terms, len(search['candidates']) + 1)
    if fr_part.get('searched'):
        search['queries'].append({'tier': 'subject (live search)', 'source': SOURCE_NAMES['fr'],
                                  'match': fr_part['query'], 'hits': fr_part['hits'],
                                  'url': fr_part['url']})
    search['candidates'].extend(fr_candidates)
    by_label = dict((c['label'], c) for c in search['candidates'])
    judge, check, refused = {}, None, []
    if not search['candidates']:
        verdict, provisions, settled, why = 'none_found', [], True, ''
    else:
        try:
            prompt = '%s\n\n%s' % (pipeline.prompt_for(STEP, context, unit, routing),
                                   candidates_block(search['candidates'], terms))
        except (pipeline.PromptMissing, pipeline.ContextMissing) as missing:
            return {'step': STEP, 'unit': unit, 'status': 'no_context', 'problem': str(missing)}
        judge, failed = call(the_model, unit, '', prompt)
        if failed:
            return failed
        verdict = judge.get('verdict')
        provisions, refused = pointed(judge, by_label)
        settled, why = True, ''
        if verdict not in VERDICTS:
            settled, why = False, 'the step returned %r, which is not a verdict' % (verdict,)
        elif verdict == 'none_found' and (provisions or refused):
            settled, why = False, ('the verdict is none_found and the step also pointed at a '
                                   'provision, so the answer contradicts itself')
            provisions = provisions or []
        elif verdict in ('partial', 'displaced'):
            if not provisions:
                settled, why = False, ('the verdict is %s and every provision it named was '
                                       'refused: %s' % (verdict, '; '.join(
                                           r['why'] for r in refused) or 'none named'))
            else:
                check, failed = call(the_model, unit, 'check',
                                     check_prompt(claim, frame, provisions, by_label))
                if failed:
                    return failed
                verdict, provisions, settled, why = settle(verdict, provisions, check)

    record = record_for(unit, frame, terms, search, corpus, verdict, provisions, refused,
                        check, settled, why, searched_at, fr_part)
    # The coverage record names the kind of claim it checked: a finding, a
    # research answer or a bigger-picture row (D130).
    record['claim_kind'] = str((claim or {}).get('claim_kind') or 'finding')
    authorities = dict((p['authority_sha256'], by_label[p['candidate']]['text'])
                       for p in provisions)
    output = {'method': METHOD,
              'claim_actor': record['claim_actor'], 'claim_duty': record['claim_duty'],
              'claim_subject': record['claim_subject'],
              'verdict': verdict, 'sources': record['sources'],
              'provisions': provisions,
              'rewritten': str(judge.get('rewritten') or '').strip(),
              'certified': settled, 'why_not_certified': why,
              'coverage': record, 'authorities': authorities,
              'frame': frame, 'judge': judge, 'check': check}
    return {'step': STEP, 'unit': unit, 'status': 'complete', 'output': output}


# ------------------------------------------------------ what the claim becomes

BIGGER_PREFIX = 'P09/bigger/'
REACHES = ('reached', 'partly', 'untouched')
NEEDS_SEARCH = ('partly', 'untouched')


OUTSIDE_PREFIX = 'P03/outside/'


def _step_output(report, step):
    entry = next((e for e in report if e.get('step') == step), None)
    for result in (entry or {}).get('results') or []:
        output = result.get('output') if result.get('status') == 'complete' else None
        if isinstance(output, dict):
            return output
    return {}


def bigger_rows(report, more=None):
    """Every bigger-picture map row, each with its unit id, in order.

    P09's map first, then since D139 what the Questions step found lies past the
    measure's reach (its `outside` list, marked untouched), then `more`: the
    findings the skeptic put outside the measure's scope (`pipeline.scope_rows`),
    which until D139 were dropped and seen by no one.
    """
    rows = [('%s%d' % (BIGGER_PREFIX, n), row) for n, row in enumerate(
        (_step_output(report, 'P09').get('bigger') or {}).get('map') or [], 1)
        if isinstance(row, dict)]
    outside = [r for r in _step_output(report, 'P03').get('outside') or []
               if isinstance(r, dict) and str(r.get('part') or '').strip()]
    rows += [('%s%d' % (OUTSIDE_PREFIX, n), dict(row, reach='untouched'))
             for n, row in enumerate(outside, 1)]
    return rows + list(more or [])


def other_absence_claims(report, more=None):
    """{unit: claim} for research answers and bigger-picture rows that claim absence (D130).

    Substep 6.10.1: the search runs "on every claim of absence the run produced,
    in the findings, the inquiry answers and the bigger-picture map". Until
    November 19, 2026 it ran on findings only, so an answer saying no law
    supplies something was withheld by gate 9 unsearched, and a map row marked
    untouched was shown unchecked.
    """
    out = {}
    if any(e.get('step') == 'P08' and e.get('results') for e in report):
        import analyse
        answers, _ = analyse.inquiries_from(report)
        for answer in answers:
            if answer.get('claims_absence'):
                out[answer['claim_id']] = {'claim_kind': 'inquiry_answer',
                                           'title': answer.get('heading') or '',
                                           'substance': answer.get('detail') or ''}
    for unit, row in bigger_rows(report, more):
        # D143 (audit item B4): only a row about current law is searched.
        if row.get('about_law') is True and (row.get('reach') in NEEDS_SEARCH
                                             or row.get('claims_absence') is True):
            out[unit] = {'claim_kind': 'bigger_picture_row',
                         'title': str(row.get('part') or ''),
                         'substance': '%s. %s' % (
                             str(row.get('part') or '').rstrip('.'),
                             str(row.get('note') or '')),
                         'reach': row.get('reach')}
    return out


def outputs_from(report):
    """{finding id: P10 output} for every claim the corpus search ran on."""
    out = {}
    for entry in report:
        if entry.get('step') != STEP:
            continue
        for result in entry.get('results') or []:
            output = result.get('output') or {}
            if result.get('status') == 'complete' and output.get('method') == METHOD:
                out[result['unit']] = output
    return out


def revise_written_input(written_input, report):
    """What the writing step is given, after the search (substep 6.10.1 and 6.10.5).

    The search runs before the writing step so a correction lands before any
    reader sees the text. A displaced claim is not written at all; a partly
    covered one is written from P10's rewrite. Nothing changes for a search
    that did not settle: gate 9 withholds that claim whatever is written.
    """
    outputs = outputs_from(report)
    if not outputs:
        return written_input
    revised = []
    for item in written_input:
        output = outputs.get(item.get('id'))
        if output and output.get('certified'):
            if output.get('verdict') == 'displaced':
                continue
            if output.get('verdict') == 'partial' and output.get('rewritten'):
                item = dict(item, substance=output['rewritten'])
        revised.append(item)
    return revised


def attach(claims, report, run_id, register=None):
    """Bind each claim to its coverage record, and apply what the search found.

    Returns (claims kept, claims displaced, coverage records, authorities), the
    last two in the shapes `api/gates.py` reads. A displaced claim leaves the
    list and is returned with the provision that displaced it.
    """
    outputs = outputs_from(report)
    coverage, authorities, kept, displaced = {}, {}, [], []
    for claim in claims:
        output = outputs.get(claim.get('claim_id'))
        if not output or 'coverage' not in output:
            kept.append(claim)
            continue
        record = dict(output['coverage'], run_id=run_id)
        coverage[record['coverage_id']] = record
        authorities.update(output.get('authorities') or {})
        claim = dict(claim, coverage_id=record['coverage_id'])
        if record.get('settled') and record['verdict'] == 'displaced':
            displaced.append({'claim_id': claim['claim_id'], 'title': claim.get('title'),
                              'coverage_id': record['coverage_id'],
                              'displaced_by': [{'citation': p['citation'],
                                                'quoted_passage': p['quoted_passage'],
                                                'source_version': p['source_version'],
                                                'url': p['url']}
                                               for p in record['provisions']]})
            continue
        if record.get('settled'):
            claim['coverage_note'] = record['bounded_note']
            if record['verdict'] == 'partial' and output.get('rewritten'):
                claim['substance'] = output['rewritten']
            level = claim.get('register') or register or pipeline.DEFAULT_REGISTER
            claim['strings'] = list(claim.get('strings') or []) + [
                ('coverage_note', record['bounded_note'], level, 'prose')]
        kept.append(claim)
    return kept, displaced, coverage, authorities
