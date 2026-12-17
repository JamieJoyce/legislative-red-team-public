"""Draft an amendment when a reader asks for one. Roadmap M1 step 7.

Amendments are not written during the analysis. When a reader asks for one on a
finding of a finished analysis, this drafts it as a machine-readable edit, runs
it through the same gates the finding passed, and either shows it or holds it
with the reason. One model call per request, never more.

Where the fix comes from, in order
----------------------------------
The roadmap's order is the source's own fix, then the reader's fix, then a
generated one. `bases_for` builds that list from what stands behind the
finding, and the model is told to use the first one that fits and to say why
for every one it passes over. The code then refuses a reply that skipped a
basis without a reason, or that named a basis it was never given, so the order
is enforced and not only requested.

  source_fix   For each pattern the finding cites, in the order it cites them:
               the pattern's own `fix`, which all 331 original patterns carry
               and the project lead vetted (D88); then each merged entry in
               `fixes` whose `whose` is `source`. For an index record cited
               directly, its `source.fix`.
  reader_fix   The reader's own fix, when the request carries one. Then each
               merged entry whose `whose` is `reader`, and an index record's
               `reader.fix`, which are the index reader's proposals rather than
               the source's words (docs/m0-merge-plan.md, pass 4: "each fix
               marked as the source's own fix or the reader's proposal").
  generated    Nothing behind it but the finding and the measure.

Three kinds of fix are never offered, and each is reported in `not_offered`
with the reason rather than dropped silently:

  - a merged fix whose record D87 withholds (`fixes_not_offered`, or `fixes`
    absent from the pattern's `usable`), and an index record's fix whose own
    `currency_flag` is set, which is the same rule applied to the same kind of
    advice;
  - the one vetted fix D88 defers to version 2, on
    `no-protection-from-later-implied-override`, whose only attached record
    reports a court declining to honour exactly the clause it advises.

The model writes instructions, never the amended text
------------------------------------------------------
Rule 5 of the amendment spec and D47: a model may classify an edit into the
catalogue in `api/amend.py`, and the executor makes it. The model also never
retypes the measure's words (D92). An instruction points at a unit, a sentence
number in that unit and a phrase inside the sentence, and the tool takes the
exact characters from its own copy. Unlike a finding's quote, a phrase that is
not found does not fall back to the whole sentence: striking a whole sentence
is a different edit from striking three words in it, so the amendment is held.

Every instruction is marked `model_classified`, which the spec's confidence
table puts at medium at best, because that is what it is.

What decides whether it is shown
--------------------------------
`api/gates.run_gates` over the analysis's own text, with the finding carrying
the amendment and its written text. That is gate 5 (every instruction applies
cleanly, an ambiguous one included as a failure) and gate 1 (the finding's
passages are still the measure's words), and every other gate the finding is
subject to, since the claim is the finding. Gate 4 withholds nothing (D84), so
style problems in the written text are returned with the amendment and never
hide it. Two more holds are this module's own: an amendment that changes
nothing, and one with no written text to show. A held amendment carries its
reasons and nothing else, so a reader is never shown an edit that failed.
"""
import json
import os

import amend
import gates
import intake
import model as model_mod
import pipeline
import style

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = os.path.join(os.path.dirname(HERE), 'knowledge-index')
PROMPT_FILE = 'amend_request.txt'

# The name a request carries. Not a pipeline step, and not in STEP_IDS: it runs
# outside the analysis, on request.
STEP = 'amend'

TIERS = ('source_fix', 'reader_fix', 'generated')
GENERATED = 'generated'

# The longest reader fix accepted, in characters. A fix is a sentence or a
# paragraph of drafting advice; anything longer is not one.
MAX_READER_FIX = 2000

# D88. The one vetted fix that waits for version 2. Its pattern stays and its
# `fix` field is untouched; this only keeps it from being drafted into a bill.
DEFERRED_FIXES = {
    'no-protection-from-later-implied-override':
        'deferred to version 2 by decision D88: the only record attached to this pattern '
        'reports a court declining to honour exactly the clause this fix advises',
}

DRAFTED, HELD = 'drafted', 'held'


class NotDraftable(Exception):
    """The request cannot be drafted at all. `code` says why, for the HTTP layer."""

    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


# ------------------------------------------------------------ the knowledge

_LIBRARY = {}
_RECORDS = {}


def load_library():
    """Pattern id to pattern, read once."""
    if not _LIBRARY:
        with open(os.path.join(IDX, 'pattern-library.json'), encoding='utf-8') as handle:
            for pattern in json.load(handle)['patterns']:
                _LIBRARY[pattern['id']] = pattern
    return _LIBRARY


def load_records(wanted):
    """The index records with these ids, keeping only what a fix needs.

    The index is 13,670 records and 40 megabytes, and a finding cites pattern
    ids in nearly every case, so this reads the file only when a cited id is
    not a pattern, and keeps only the fields a fix needs.
    """
    missing = [w for w in wanted if w not in _RECORDS]
    if missing:
        with open(os.path.join(IDX, 'records.jsonl'), encoding='utf-8') as handle:
            for line in handle:
                record = json.loads(line)
                _RECORDS[record['record_id']] = {
                    'source_fix': ((record.get('source') or {}).get('fix') or '').strip(),
                    'reader_fix': ((record.get('reader') or {}).get('fix') or '').strip(),
                    'currency_flag': (record.get('currency_flag') or '').strip(),
                }
    return dict((w, _RECORDS[w]) for w in wanted if w in _RECORDS)


def cited_ids(finding):
    out = []
    for record in finding.get('records') or []:
        rid = (record.get('rec_id') if isinstance(record, dict) else record) or ''
        rid = str(rid).strip()
        if rid and rid not in out:
            out.append(rid)
    return out


def bases_for(finding, reader_fix='', library=None, records=None):
    """The fixes to draft from, in order, and the ones not offered with why.

    Returns (bases, not_offered). Each basis is
    {id, tier, kind, from, fix}, with ids B1, B2 and so on in order, which is
    the closed list the model must answer from. `library` and `records` are
    parameters so tests need not read the index.
    """
    library = load_library() if library is None else library
    ids = cited_ids(finding)
    if records is None:
        not_patterns = [i for i in ids if i not in library]
        records = load_records(not_patterns) if not_patterns else {}

    source, index_reader, not_offered = [], [], []
    for cid in ids:
        pattern = library.get(cid)
        if pattern is not None:
            own = (pattern.get('fix') or '').strip()
            if own and cid in DEFERRED_FIXES:
                not_offered.append({'from': cid, 'fix': own, 'why': DEFERRED_FIXES[cid]})
            elif own:
                source.append({'kind': 'pattern_fix', 'from': cid, 'fix': own})
            withheld = dict((w.get('record_id'), w.get('why') or '')
                            for w in pattern.get('fixes_not_offered') or [])
            usable = 'fixes' in (pattern.get('usable') or [])
            for entry in pattern.get('fixes') or []:
                text = (entry.get('fix') or '').strip()
                if not text:
                    continue
                rid = entry.get('record_id') or ''
                where = '%s (record %s)' % (cid, rid) if rid else cid
                if rid in withheld or not usable:
                    not_offered.append({'from': where, 'fix': text,
                                        'why': withheld.get(rid) or
                                        'the pattern does not list its fixes as usable'})
                    continue
                kind = 'index_reader_fix' if entry.get('whose') == 'reader' else 'source_fix'
                (index_reader if kind == 'index_reader_fix' else source).append(
                    {'kind': kind, 'from': where, 'fix': text})
            continue
        record = records.get(cid)
        if record is None:
            continue
        for field, kind, bucket in (('source_fix', 'source_fix', source),
                                    ('reader_fix', 'index_reader_fix', index_reader)):
            text = record.get(field) or ''
            if not text:
                continue
            if record.get('currency_flag'):
                not_offered.append({
                    'from': cid, 'fix': text,
                    'why': 'its source carries a currency flag and no modern authority has '
                           'affirmed it; pass 5 is what would (D87)'})
                continue
            bucket.append({'kind': kind, 'from': cid, 'fix': text})

    ordered = [dict(b, tier='source_fix') for b in source]
    if reader_fix:
        ordered.append({'kind': 'reader_fix', 'from': 'reader', 'fix': reader_fix,
                        'tier': 'reader_fix'})
    ordered += [dict(b, tier='reader_fix') for b in index_reader]

    bases, seen = [], set()
    for basis in ordered:
        key = ' '.join(basis['fix'].lower().split())
        if key in seen:
            continue
        seen.add(key)
        basis['id'] = 'B%d' % (len(bases) + 1)
        bases.append(basis)
    return bases, not_offered


# ------------------------------------------------------------ the measure

def sections_for_gates(text):
    """The sections the gates check quotes against, built as `analyse` built them."""
    units = intake.section_tree(text)
    sections = dict((u['path'], u['text']) for u in units if u['text'].strip())
    sections[pipeline.MEASURE_UNIT] = text
    return units, sections


def units_to_show(finding, units):
    """The units of every top-level section the finding's passages are in.

    The whole measure when the finding has no passage, since there is then no
    narrower place to draft in.
    """
    tops = []
    for quote in finding.get('quotes') or []:
        section_id = quote.get('section_id') or ''
        if section_id == pipeline.MEASURE_UNIT:
            at = quote.get('char_start') or 0
            for unit in units:
                if unit['char_start'] <= at < max(unit['char_end'], unit['char_start'] + 1):
                    section_id = unit['path']
            if section_id == pipeline.MEASURE_UNIT:
                continue
        top = section_id.split('/')[0]
        if top and top not in tops:
            tops.append(top)
    if not tops:
        return list(units)
    return [u for u in units if u['path'].split('/')[0] in tops]


def measure_block(units):
    lines = []
    for unit in units:
        if not unit['text'].strip():
            continue
        shown, _ = pipeline.numbered(unit['text'])
        head = 'UNIT %s' % unit['path']
        if unit.get('heading'):
            head += ' (%s)' % unit['heading']
        lines.append('%s, one numbered sentence per line:\n%s' % (head, shown))
    return '\n\n'.join(lines)


def prompt_for(finding, bases, register, shown_units):
    """The exact text sent: house rules, the instructions, then this request's data."""
    with open(os.path.join(pipeline.PROMPTS_DIR, PROMPT_FILE), encoding='utf-8') as handle:
        instructions = pipeline.strip_comments(handle.read())
    about = {'id': finding.get('claim_id'),
             'title': finding.get('title') or '',
             'text': finding.get('text') or '',
             'substance': finding.get('substance') or '',
             'kind': finding.get('kind'),
             'severity': finding.get('severity'),
             'passages': [{'unit': q.get('section_id'), 'words': q.get('quoted_text')}
                          for q in finding.get('quotes') or []]}
    if bases:
        listed = '\n'.join('%s [%s] (from %s): %s' % (b['id'], b['tier'], b['from'], b['fix'])
                           for b in bases)
    else:
        listed = 'None. No fix stands behind this finding, so draft your own ("generated").'
    return '\n\n'.join([
        pipeline.house_rules(), instructions,
        'WRITE IN THIS REGISTER: %s\n%s' % (register, pipeline.REGISTER_MEANS.get(register, '')),
        'THE FINDING:\n%s' % json.dumps(about, ensure_ascii=False, indent=1),
        'BASES, in the order you must try them:\n%s' % listed,
        'THE MEASURE, the units this finding is in:\n%s' % measure_block(shown_units)])


def resolve(instructions, text):
    """Turn the model's pointers into instructions the executor can run.

    Returns (resolved, problems). Each pointer is resolved against the measure as
    the instructions before it leave it, because that is the text the executor
    will apply it to. The words struck or anchored on are always the measure's
    own characters, located from the unit's numbered sentence and the phrase.
    """
    resolved, problems = [], []
    current = amend.normalized(text)
    for number, given in enumerate(instructions, 1):
        if not isinstance(given, dict):
            problems.append('instruction %d is not an object' % number)
            break
        op = given.get('op')
        target = str(given.get('target') or '').strip()
        out = {'op': op, 'target': target, 'model_classified': True}
        for key in ('insert', 'relabel'):
            if given.get(key) not in (None, ''):
                out[key] = given[key]
        if given.get('lead_in_only') is True:
            out['lead_in_only'] = True
        if op in amend.NEEDS_TEXT:
            words, why = _pointed_words(current, target, given, out.get('lead_in_only'))
            if why:
                problems.append('instruction %d (%s on %s): %s' % (number, op, target, why))
                break
            out['text'] = words
        resolved.append(out)
        current, result = amend.apply_instruction(current, out)
        if result['status'] != amend.CLEAN:
            break       # the executor reports it, through gate 5
    return resolved, problems


def _pointed_words(text, target, given, lead_in_only):
    units = intake.section_tree(text)
    unit = None
    for candidate in units:
        if candidate['path'] == target:
            unit = candidate
    if unit is None:
        return None, '%r is not a unit of this measure' % (target,)
    _, parts = pipeline.numbered(unit['text'])
    try:
        index = int(given.get('sentence')) - 1
    except (TypeError, ValueError):
        return None, 'it gives no sentence number'
    if not 0 <= index < len(parts):
        return None, 'sentence %s is not in %s, which has %d' % (
            given.get('sentence'), target, len(parts))
    sentence = parts[index]
    phrase = str(given.get('phrase') or '').strip()
    if not phrase:
        return None, 'it names no words to strike or to place the new words beside'
    inside = pipeline.locate(sentence, phrase)
    if inside is None:
        return None, 'the words "%s" are not in sentence %d of %s' % (
            phrase[:60], index + 1, target)
    words = sentence[inside[0]:inside[1]]
    span = (amend.lead_in_of(units, target) if lead_in_only
            else amend.scope_of(units, target))
    scope = text[span[0]:span[1]]
    exact = pipeline.locate(scope, words)
    if exact is None:
        return None, 'the words "%s" could not be found in %s itself' % (words[:60], target)
    return scope[exact[0]:exact[1]], None


def changes_of(text, instructions):
    """What each instruction changed, as the measure's own words before and after."""
    out = []
    current = amend.normalized(text)
    for instruction in instructions:
        before_text = current
        current, result = amend.apply_instruction(current, instruction)
        if result['status'] != amend.CLEAN:
            break
        b, a = result['before'], result['after']
        out.append({'op': instruction['op'], 'target': instruction['target'],
                    'before': before_text[b[0]:b[1]], 'after': current[a[0]:a[1]],
                    'note': result['note']})
    return out


# ------------------------------------------------------------ the request

def find_finding(result, finding_id):
    """The shown finding with this id, or NotDraftable saying why not."""
    for finding in result.get('findings') or []:
        if finding.get('claim_id') == finding_id:
            return finding
    if finding_id in (result.get('withheld') or {}):
        raise NotDraftable('withheld', 'that finding was withheld by the gates, and an '
                                       'amendment is drafted only on a finding that is shown')
    raise NotDraftable('no_finding', 'this analysis has no finding %r' % (finding_id,))


def held(finding_id, reasons, **more):
    return dict(more, state=HELD, finding_id=finding_id, reasons=list(reasons))


def draft(result, finding_id, the_model, reader_fix='', library=None, records=None):
    """Draft one amendment on one finding of a finished analysis.

    Returns {'state': 'drafted', ...} or {'state': 'held', 'reasons': [...]}.
    Raises NotDraftable when there is nothing to draft on. Makes one model
    call, or none when the request is refused before it.
    """
    if (result or {}).get('state', 'done') != 'done':
        raise NotDraftable('unfinished', 'amendments are drafted on a finished analysis')
    text = result.get('text') or ''
    if not text.strip():
        raise NotDraftable('no_text', 'this analysis does not carry its measure text')
    finding = find_finding(result, finding_id)
    reader_fix = (reader_fix or '').strip()
    if len(reader_fix) > MAX_READER_FIX:
        raise NotDraftable('too_long', 'a fix is at most %d characters' % MAX_READER_FIX)
    register = result.get('register') or pipeline.DEFAULT_REGISTER

    bases, not_offered = bases_for(finding, reader_fix, library, records)
    units, sections = sections_for_gates(text)
    prompt = prompt_for(finding, bases, register, units_to_show(finding, units))
    request = model_mod.Request(STEP, finding_id, model_mod.STRONG, prompt)
    common = {'register': register, 'not_offered': not_offered}
    try:
        answer = the_model.complete(request)
    except Exception as problem:            # a failed call is a held draft, not a crash
        return held(finding_id, ['the model gave no reply: %s: %s'
                                 % (type(problem).__name__, problem)], **common)
    try:
        reply = pipeline.parse_reply(answer)
    except ValueError as problem:
        return held(finding_id, ['the model reply could not be read: %s' % problem], **common)
    if not isinstance(reply, dict):
        return held(finding_id, ['the model reply was not an object'], **common)

    why_not = reply.get('held')
    if isinstance(why_not, str) and why_not.strip() and not reply.get('instructions'):
        return held(finding_id, ['no edit to this measure can answer the finding: %s'
                                 % why_not.strip()], **common)

    chosen, problems = choose(reply, bases)
    if problems:
        return held(finding_id, problems, **common)
    tier = chosen['tier'] if chosen else GENERATED
    common['source'] = tier

    instructions, problems = resolve(reply.get('instructions') or [], text)
    if problems:
        return held(finding_id, problems, **common)
    if not instructions:
        return held(finding_id, ['the reply carries no instruction'], **common)

    written = (reply.get('text') or '').strip() if isinstance(reply.get('text'), str) else ''
    amendment = {'source': tier, 'instructions': instructions}
    claim = dict(finding)
    claim['amendment'] = amendment
    claim['strings'] = list(finding.get('strings') or []) + [
        ('amendment', written, register, 'prose')]
    verdict = gates.run_gates({'text': text, 'sections': sections, 'authorities': {},
                               'coverage': {}, 'claims': [claim], 'run_strings': []})
    reasons = ['gate %d (%s): %s' % (f['gate'], gates.GATES[f['gate']], f['problem'])
               for f in verdict['failures']]
    report = amend.apply_amendment(text, instructions)
    if not reasons and report['text'] == amend.normalized(text):
        reasons.append('the amendment changes nothing in the measure')
    if not written:
        reasons.append('the amendment has no written text to show with it')
    if reasons:
        return held(finding_id, reasons, **common)

    blocking, advisory = style.split_problems(style.check_string(written, register, 'prose'))
    return dict(common, state=DRAFTED, finding_id=finding_id,
                basis=_public_basis(chosen),
                passed_over=_passed_over(reply),
                text=written,
                instructions=instructions,
                results=report['results'],
                confidence=report['confidence'],
                changes=changes_of(text, instructions),
                style={'problems': blocking, 'advisory': advisory})


def choose(reply, bases):
    """The basis the reply used, checked against the closed list and the order.

    Returns (basis or None for generated, problems). A reply that used a later
    basis, or generated its own, without a reason for every earlier basis is
    refused: the order is the roadmap's, and a skipped source fix with no reason
    is exactly the failure the order exists to prevent.
    """
    named = str(reply.get('basis') or '').strip()
    by_id = dict((b['id'], b) for b in bases)
    if named != GENERATED and named not in by_id:
        return None, ['the reply drafts from %r, which is not one of the bases it was given '
                      '(%s)' % (named, ', '.join(list(by_id) + [GENERATED]))]
    reasons = {}
    for entry in reply.get('passed_over') or []:
        if isinstance(entry, dict) and str(entry.get('why') or '').strip():
            reasons[str(entry.get('basis') or '').strip()] = entry['why'].strip()
    earlier = bases if named == GENERATED else bases[:bases.index(by_id[named])]
    skipped = [b['id'] for b in earlier if b['id'] not in reasons]
    if skipped:
        return None, ['the reply passed over %s without saying why, and the fixes are tried '
                      'in order: the source\'s own fix, then the reader\'s, then a generated '
                      'one' % ', '.join(skipped)]
    return (None if named == GENERATED else by_id[named]), []


def _public_basis(basis):
    if basis is None:
        return {'id': GENERATED, 'tier': GENERATED, 'kind': GENERATED, 'from': '', 'fix': ''}
    return dict((k, basis[k]) for k in ('id', 'tier', 'kind', 'from', 'fix'))


def _passed_over(reply):
    out = []
    for entry in reply.get('passed_over') or []:
        if isinstance(entry, dict):
            out.append({'basis': str(entry.get('basis') or ''),
                        'why': str(entry.get('why') or '')})
    return out
