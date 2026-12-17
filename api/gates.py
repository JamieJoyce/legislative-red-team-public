"""The nine gates of "How version 1 is checked" (docs/roadmap.md), M1 step 8.

The rule those nine sit under is one sentence, and it is the whole design:

    A result is shown only if it passes every gate below. A failing result is
    held back, not shown with a warning.

So this module answers one question, claim by claim: may this be shown? It is
not a quality score and it has no middle setting. A claim that fails any gate it
is subject to is withheld, and the reader is never offered it with a caveat.

Three properties, each of which is a thing that could have gone wrong
--------------------------------------------------------------------

**An unimplemented gate withholds.** A gate that cannot yet run is not skipped
and does not pass: it fails every claim it is subject to, and says why. The
alternative, a gate that quietly passes until someone writes it, is how a tool
ends up showing an amendment nobody applied. `UNIMPLEMENTED` is the list, and a
test holds it to exactly what is unbuilt. It is empty: gate 5 was its only
entry until decision D47 of November 16, 2026, which accepted building the
amendment executor in M1 rather than leaving it to version 2, so all nine gates
now run. The mechanism stays, and its tests inject an entry of their own, so a
gate added later cannot pass by default.

**The gates run over the finished result, not inside the stage that wrote it.**
A stage checking its own work is the thing gate 7 exists to prevent, and the
same reasoning applies to the rest. `api/schema.py` has the earlier, friendlier
check a stage runs before it writes, so it can fix a claim rather than lose the
run; this module is the one that decides what a reader sees.

**A failure names its claim.** Withholding is per claim, so one bad finding does
not cost the run (the run is then `partial`, which is why that status exists).
Only a gate failure on the run's own strings withholds everything, because there
is no claim to drop.

What a caller passes
--------------------
One dict, the finished result:

    run          the analysis run, as api/schema.check_run reads it
    text         the measure, normalized, which gate 5 applies amendments to
    sections     {section_id: text}, from api/intake.section_tree
    authorities  {sha256: full text}, the stored authority behind each citation
    coverage     {coverage_id: coverage record}, as api/schema.check_coverage
    documents    {web address: text}, every page a research step read in full,
                 with its spacing squashed (api/analyse.merged_calls)
    searched     the web addresses a research step's searches returned
    documents_by_call, searched_by_call
                 the same two, per research call ({call id: ...}), from
                 api/analyse.research_calls. A claim that names its
                 `research_call` is held to that call's pages only
    claims       the findings, inquiry answers, conflicts of interest and
                 bigger-picture rows
    run_strings  generated strings belonging to the run rather than a claim,
                 each as (name, text, level, kind) for api/style

A claim carries:

    claim_id, claim_kind      claim_kind is one of api/schema.CLAIM_KINDS
    strings                   (name, text, level, kind) for every string it shows
    quotes                    {section_id, char_start, char_end, quoted_text}
    records                   {rec_id, index_version, ...} from the knowledge index
    from_plain_review         True when the plain single-prompt review found it
    world_claims              {statement, source, date} for facts about the world
    research_call             the research call whose pages its facts must be on
    unsourced                 statements a conflict of interest makes with no
                              source at all, each of which gate 3 refuses
    law_statements            see gates 6 to 8 below
    claims_absence, coverage_id, reach, amendment

A law statement carries the citation, the sha256 of the stored authority, the
passage quoted from it, the index record it came from with that record's pass 5
status, who wrote it, who checked it, and the checker's verdict.
"""
import json

import amend
import analysis_schema as schema
import pipeline
import style

GATES = {
    1: 'every quoted passage appears in the measure text',
    2: 'every finding cites an index record or is marked as found by the plain review',
    3: 'every factual claim about the world carries a source and a date',
    4: 'every generated string passes the style check (withholds nothing, D84)',
    5: 'every amendment applies cleanly to the text it amends',
    6: 'every statement of law carries a passage found word for word in its authority',
    7: 'a separate checker confirms the passage supports the claim at the same strength',
    8: 'statements of law come only from records labeled current',
    9: 'every claim of absence carries the record of the search that checked it',
}

# A gate that cannot run yet, and why. It fails every claim it is subject to.
# Removing an entry here is how a gate is turned on, and the only way.
#
# Empty since D47 (November 16, 2026), which built the amendment executor in M1
# and so turned gate 5 on. Kept, with its tests, because the next gate added
# must withhold from the moment it is named rather than from the moment someone
# finishes it.
UNIMPLEMENTED = {}

# Gate 7's vocabulary. Only the first passes. The other three are the roadmap's
# own list of what blocks a claim: a passage that contradicts it, does not
# address it, or is more hedged than the claim is.
CHECKER_VERDICTS = ('supports', 'contradicts', 'does_not_address', 'more_hedged')

# Most gate failures are an incomplete answer, not a wrong claim, and the
# difference decides whether a finding is lost. Project lead, November 17, 2026,
# on Claude's statement that a true finding is withheld when the model forgot to
# cite its record: "Why would you allow this?"
#
# The answer is that it should not be allowed. A finding came from somewhere, so
# a missing citation is recoverable by asking the step again, exactly as roadmap
# substep 6.11 gives the writing step one correction round. What was wrong was
# treating every failure as terminal.
#
#   RECOVERABLE  the answer is incomplete. Ask again, once, naming what is
#                missing. Withhold only if it comes back missing again.
#   TERMINAL     the claim itself does not survive. No retry can fix it, and
#                retrying would only invite the model to produce a better
#                looking version of something that is not supported.
RECOVERABLE_GATES = (1, 2, 3, 5, 6, 9)
TERMINAL_GATES = (7, 8)

# Why each of the two is terminal, so nobody later decides to retry them.
TERMINAL_BECAUSE = {
    7: 'an independent checker read the passage and said it contradicts the claim, does not '
       'address it, or is more hedged than it. Asking again would be asking for a passage '
       'that says what we want, which is the thing this gate exists to prevent.',
    8: 'the record is superseded or unreviewed, so the law has moved or has never been '
       'checked. No rewording changes that, and pass 5 is what resolves it.',
}


def is_recoverable(failure):
    """Whether asking the step again could fix this, or the claim is simply out."""
    return failure['gate'] in RECOVERABLE_GATES


def to_correct(report):
    """What to ask again, grouped by claim: {claim_id: [failures]}.

    Only recoverable failures. A claim with any terminal failure is not retried
    at all, because a retry would be inviting a better looking version of
    something that is not supported.
    """
    terminal = set(f['claim_id'] for f in report['failures']
                   if f['gate'] in TERMINAL_GATES)
    out = {}
    for failure in report['failures']:
        cid = failure['claim_id']
        if cid is None or cid in terminal or not is_recoverable(failure):
            continue
        out.setdefault(cid, []).append(failure)
    return out


def correction_request(failures):
    """What to tell the step it left out, in words it can act on."""
    lines = ['Your previous answer is incomplete. Each line below says what is missing '
             'from one part of it. Supply only what is missing, and change nothing else: '
             'do not reword a finding, do not add a finding, and do not drop one.', '']
    for failure in failures:
        lines.append('gate %d: %s' % (failure['gate'], failure['problem']))
    return '\n'.join(lines)


def candidate_patterns(step, routing=None):
    """The pattern ids a step was actually given. A closed list.

    This is what makes a missing citation recoverable rather than a guess.
    Project lead, November 17, 2026: "We simply need to perform better. If the
    model forgot to cite its record, double check to make sure there is a record
    and then produce it."

    A finding from this step came from something in this list, because this list
    is everything the step was shown. So the question is not the open one, "where
    did this come from", but the closed one, "which of these". A closed question
    has a checkable answer, which the next two functions use.
    """
    import pipeline
    return [p['id'] for p in pipeline.patterns_for(step, routing)]


def ask_which_pattern(step, claim, routing=None):
    """The question to put back to a step that produced a finding with no record.

    It carries the list, so the answer can only be one of the things the step
    was shown. An answer outside the list is fabrication and `accept_citation`
    refuses it.
    """
    ids = candidate_patterns(step, routing)
    if not ids:
        return None
    lines = [
        'One of your findings cites no pattern. Below is every pattern you were given for '
        'this step. The finding came from one or more of them, because they are all you '
        'were shown.',
        '',
        'THE FINDING:',
        json.dumps({'title': claim.get('title'), 'plain': (claim.get('strings') or [None])},
                   ensure_ascii=False, default=str)[:1200],
        '',
        'Reply with the ids that produced it, as a JSON list of strings, and nothing else. '
        'Every id must be from the list below exactly as written. If none of them produced '
        'it, reply with an empty list: that is a real answer and it means the finding is '
        'dropped, which is better than naming a pattern that did not produce it.',
        '',
        'PATTERNS YOU WERE GIVEN:',
    ]
    lines.extend(ids)
    return '\n'.join(lines)


def accept_citation(step, offered_ids, routing=None):
    """Which offered ids are real, and which were not in the step's own list.

    An id the step was never given cannot have produced the finding, so it is
    refused rather than recorded. That is the check that makes asking again
    safe: without it, asking a model for a citation it did not supply the first
    time is an invitation to invent one.
    """
    allowed = set(candidate_patterns(step, routing))
    accepted, invented = [], []
    for offered in offered_ids or []:
        (accepted if offered in allowed else invented).append(offered)
    return {'accepted': accepted, 'invented': invented,
            'usable': bool(accepted) and not invented}

# Pass 5 of the merge gives every statement of law in the library one of these
# (docs/m0-merge-plan.md pass 5 item 7). Only the first may be shown as law.
LAW_RECORD_STATUSES = ('current', 'superseded', 'unreviewed')


def _fail(gate, claim_id, problem):
    return {'gate': gate, 'claim_id': claim_id, 'problem': problem}


def _claims(result):
    return result.get('claims') or []


# ------------------------------------------------------------------ the gates

def gate_1(result):
    """Every quoted passage appears in the measure's text, at the span given.

    A finding about the words of the measure must also carry a passage at all.
    Since November 17, 2026 the model points at a sentence instead of retyping
    it (D92), so a quote cannot be a paraphrase any more. What can go wrong is a
    pointer that addresses nothing, which leaves the claim with no passage, and
    an empty list would otherwise walk through a loop over passages untouched.
    """
    failures = []
    sections = result.get('sections') or {}
    for claim in _claims(result):
        cid = claim.get('claim_id')
        # The plain review's findings are held to this as well (roadmap M1
        # step 5.1: quotes must appear in the text). They used to be let off,
        # from when the plain review answered in prose; since November 18,
        # 2026 it points at sentences like the finding steps do.
        # D143 (audit item B7): a finding that something is missing may say where
        # the missing provision belongs instead of pointing at a sentence, as the
        # demo's "where" did.
        missing_with_place = bool(claim.get('absence_scope')) and \
            bool((claim.get('where') or '').strip())
        if claim.get('level') == 'text' and not (claim.get('quotes') or []) \
                and not missing_with_place:
            failures.append(_fail(1, cid, 'a finding about the text carries no passage '
                                          'from it'))
        for quote in claim.get('quotes') or []:
            section_id = quote.get('section_id')
            quoted = quote.get('quoted_text')
            start, end = quote.get('char_start'), quote.get('char_end')
            if section_id not in sections:
                failures.append(_fail(1, cid, 'section %r is not in the measure' % (section_id,)))
                continue
            if not isinstance(quoted, str) or not quoted:
                failures.append(_fail(1, cid, 'the quote in %s is empty' % section_id))
                continue
            if not isinstance(start, int) or not isinstance(end, int):
                failures.append(_fail(1, cid, 'the span in %s is not two whole numbers'
                                      % section_id))
                continue
            if end - start != len(quoted):
                failures.append(_fail(
                    1, cid, 'the span in %s covers %d characters and the quote is %d long'
                    % (section_id, end - start, len(quoted))))
                continue
            text = sections[section_id]
            if start < 0 or end > len(text) or text[start:end] != quoted:
                failures.append(_fail(
                    1, cid, 'the quote is not at %d to %d of %s: "%s"'
                    % (start, end, section_id, quoted[:60])))
    return failures


# The roadmap's gate 2 names findings. A cue is held to it as well, which is a
# widening of the check and so needs no permission. The reason is the same one
# the gate exists for: a cue with no index record behind it is the model's own
# idea of what is worth asking, which is the one thing a cue may never be
# (D39, D49). The database holds the same rule for a shown cue, in
# api/schema/003_cues.sql; this catches it before the write.
GATE_2_APPLIES_TO = ('finding', 'cue')


def gate_2(result):
    """Every cited index record is well formed, and every cue cites one.

    A finding with no record passes (D141, audit item B1); a record a finding
    does cite must still name its rec_id and index version.
    """
    failures = []
    for claim in _claims(result):
        if claim.get('claim_kind') not in GATE_2_APPLIES_TO:
            continue
        cid = claim.get('claim_id')
        records = claim.get('records') or []
        if claim.get('from_plain_review'):
            continue
        if not records:
            # D141 (audit item B1): a finding that cites no pattern is shown, with no
            # pattern label, still checked by the skeptic and the other gates. The
            # project lead: "There is no need to say its not 'from the pattern library'
            # - just include it without a pattern label at all". A cue still needs one.
            if claim.get('claim_kind') == 'finding':
                continue
            failures.append(_fail(
                2, cid, 'no index record and not marked as found by the plain review'))
            continue
        for record in records:
            if not (record.get('rec_id') or '').strip():
                failures.append(_fail(2, cid, 'a cited record has no rec_id'))
            if not (record.get('index_version') or '').strip():
                failures.append(_fail(
                    2, cid, 'record %s does not say which index version it came from'
                    % record.get('rec_id')))
    return failures


# The official sources a statement of law found on the web may rest on: the
# law itself, as its publisher prints it, never a page describing it (roadmap
# substep 6.10.4: "retrieved in full from an official source"). Gate 6 refuses
# a statement whose authority was fetched from anywhere else.
OFFICIAL_LAW_HOSTS = (
    'uscode.house.gov', 'www.ecfr.gov', 'ecfr.gov', 'www.govinfo.gov', 'govinfo.gov',
    'www.congress.gov', 'congress.gov', 'www.federalregister.gov', 'federalregister.gov',
    'www.supremecourt.gov', 'supremecourt.gov',
)


def _page(url):
    url = (url or '').strip().split('#', 1)[0]
    return url[:-1] if url.endswith('/') else url


def _squash(text):
    return ' '.join((text or '').split())


def gate_3(result):
    """Every factual claim about the world carries a source and a date.

    A claim found by research (it names a web address) is held to more than a
    name and a date, because the step named the source itself and a plausible
    looking source is the easiest thing to invent. The address must be a page
    the step fetched and read in full in that call, which `documents` lists; an
    address its search only returned is a snippet, never a source; and the
    passage it rests on must be on that page word for word. A claim the step
    itself marked unverified is not shown as a fact, whatever it carries.

    "Read in that call" is literal (D114, D121). A claim that names its
    `research_call` is held to the pages that one call fetched, so a page some
    other call read, which the model citing it never saw, is not its source.
    A conflict of interest is held to more again: every tie it states and the
    office holder it names must carry a source, and one that carries none is
    refused here rather than shown on the model's word (project lead, November
    18, 2026: a tie that cannot be sourced is left out rather than guessed).
    """
    failures = []
    every_page = result.get('documents') or {}
    every_search = set(result.get('searched') or [])
    by_call = result.get('documents_by_call') or {}
    searched_by_call = result.get('searched_by_call') or {}
    for claim in _claims(result):
        cid = claim.get('claim_id')
        call = claim.get('research_call')
        if call is None:
            documents, searched = every_page, every_search
        else:
            documents = by_call.get(call) or {}
            searched = set(searched_by_call.get(call) or [])
        if claim.get('claim_kind') in ('inquiry_answer', 'conflict') and \
                claim.get('unverified'):
            failures.append(_fail(3, cid, 'the research step could not confirm it, or named '
                                          'no source for it'))
        for said in claim.get('unsourced') or []:
            failures.append(_fail(3, cid, 'no source for "%s", and a tie that cannot be '
                                          'sourced is left out' % (said or '')[:60]))
        for fact in claim.get('world_claims') or []:
            said = (fact.get('statement') or '').strip()
            if not said:
                failures.append(_fail(3, cid, 'a claim about the world has no statement'))
                continue
            if not (fact.get('source') or '').strip():
                failures.append(_fail(3, cid, 'no source for "%s"' % said[:60]))
            if not (fact.get('date') or '').strip():
                failures.append(_fail(3, cid, 'no date for "%s"' % said[:60]))
            if 'url' not in fact:
                continue
            page = _page(fact.get('url'))
            if not page:
                failures.append(_fail(3, cid, 'the source for "%s" gives no address'
                                      % said[:60]))
                continue
            if page not in documents:
                failures.append(_fail(
                    3, cid, '%s was only a search result, and a search result is never a '
                            'source' % page if page in searched else
                    '%s was read by another research call, not the one that cites it'
                    % page if page in every_page else
                    '%s was not read in this call, so it cannot be shown to say this' % page))
                continue
            passage = _squash(fact.get('passage'))
            if not passage:
                failures.append(_fail(3, cid, 'no passage from %s supports "%s"'
                                      % (page, said[:60])))
            elif passage not in documents[page]:
                failures.append(_fail(3, cid, 'the passage is not on %s word for word: "%s"'
                                      % (page, passage[:60])))
    return failures


# Gate 4 withholds nothing. Project lead, November 17, 2026, choosing it over
# keeping a narrower set of house rules. The rule, stated carefully because the
# first attempt at it overclaimed: withhold what the tool cannot show the
# grounds for, and never withhold something merely because it is badly written.
#
# Not "withhold what is untrue". No gate here can tell whether a claim is true.
# What each one checks is whether the grounds are present and hold up: that the
# quoted words are really in the bill, that the finding names the record it came
# from, that a claim about the world carries a source and a date, that a
# statement of law carries a passage an independent reader confirms at the same
# strength. Two things follow, and both are real. A true finding is withheld if
# the model forgot to cite its record, because the tool cannot show why it
# believes it. And a false finding passes if it is well grounded in a source
# that is wrong; gates 6 to 8 narrow that for statements of law and nothing
# removes it.
#
# The measurement that decided it: as a blocker, gate 4 would have suppressed
# 16 percent of the demo's own hand-written plain language, 157 of 179 cases for
# "does not end as a sentence". Text written by people to this very style guide.
# A gate calibrated so that it withholds one string in six of its own reference
# material is not protecting a reader from anything.
#
# The style check has not gone away. Roadmap substep 6.11 has the writing step
# lint both registers and run one correction round, and `style_check` below is
# what it calls. What changed is the consequence of still failing afterwards:
# the text is shown, not suppressed.
GATE_4_WITHHOLDS = False


def gate_4(result):
    """Every generated string passes the style check, and nothing is withheld if not.

    This gate is deliberately empty. It keeps its number because the roadmap's
    list of nine is the roadmap's, and a gate silently dropped from the list is
    worse than one recorded as withholding nothing.

    What withholds, after this: a quote that is not in the measure's text, a
    finding with no record behind it, a claim about the world with no source or
    date, an amendment that does not apply, a statement of law with no passage
    or no independent check or resting on an unreviewed record, and a claim of
    absence with no search. All of those are about whether a thing is true. None
    is about how it reads.
    """
    return []


def style_check(result):
    """Every style problem in a result, for the writing step's correction round.

    Not a gate. Roadmap substep 6.11 lints both registers and rewrites once;
    this is the lint. Nothing here withholds anything, and nothing calls it in
    `run_gates`.
    """
    problems = []
    for claim in _claims(result):
        for item in claim.get('strings') or []:
            name, text, level, kind = item
            for problem in style.check_string(text, level, kind):
                problems.append({'claim_id': claim.get('claim_id'), 'string': name,
                                 'problem': problem})
    for item in result.get('run_strings') or []:
        name, text, level, kind = item
        for problem in style.check_string(text, level, kind):
            problems.append({'claim_id': None, 'string': name, 'problem': problem})
    return problems


def gate_5(result):
    """Every amendment applies cleanly to the text it amends.

    Clean means every instruction came back `applied`. An ambiguous instruction
    has not applied cleanly: the measure says to strike language that appears in
    more than one place, so there is more than one amended text and the tool
    cannot say which one it is showing.

    The executor is api/amend.py, which edits the measure under analysis. The
    amended text is produced by string operations that can be replayed, never
    written by a model, which is rule 5 of the amendment spec.
    """
    failures = []
    if 5 in UNIMPLEMENTED:
        return [_fail(5, c.get('claim_id'), UNIMPLEMENTED[5])
                for c in _claims(result) if c.get('amendment')]
    text = result.get('text') or ''
    for claim in _claims(result):
        amendment = claim.get('amendment')
        if not amendment:
            continue
        cid = claim.get('claim_id')
        source = amendment.get('source')
        if source not in schema.AMENDMENT_SOURCES:
            failures.append(_fail(
                5, cid, 'the amendment gives its source as %r, which is not one of %s'
                % (source, ', '.join(schema.AMENDMENT_SOURCES))))
        instructions = amendment.get('instructions') or []
        if not instructions:
            failures.append(_fail(
                5, cid, 'the amendment carries no instruction, so there is nothing to apply'))
            continue
        if not text.strip():
            failures.append(_fail(
                5, cid, 'the result carries no measure text, so no amendment can be applied'))
            continue
        report = amend.apply_amendment(text, instructions)
        if report['applied']:
            continue
        bad = report['results'][report['stopped_at']]
        failures.append(_fail(
            5, cid, 'instruction %d (%s on %s) came back %s: %s'
            % (report['stopped_at'] + 1, bad['op'], bad['target'], bad['status'],
               bad['note'] or 'no further detail')))
    return failures


def gate_6(result):
    """Every statement of law carries a passage found word for word in its authority."""
    failures = []
    authorities = result.get('authorities') or {}
    for claim in _claims(result):
        cid = claim.get('claim_id')
        for law in claim.get('law_statements') or []:
            said = (law.get('statement') or '').strip()
            if not (law.get('citation') or '').strip():
                failures.append(_fail(6, cid, 'a statement of law cites no authority: "%s"'
                                      % said[:60]))
            if 'url' in law:
                # Found by research on the web: it must be the official text.
                host = _page(law.get('url')).split('://', 1)[-1].split('/', 1)[0].lower()
                if host not in OFFICIAL_LAW_HOSTS:
                    failures.append(_fail(
                        6, cid, 'the authority for "%s" was read on %s, which is not an '
                                'official source of the law' % (said[:60], host or 'no page')))
                    continue
            sha = (law.get('authority_sha256') or '').strip()
            passage = law.get('quoted_passage') or ''
            if not passage.strip():
                failures.append(_fail(6, cid, 'no passage quoted for "%s"' % said[:60]))
                continue
            if not sha:
                failures.append(_fail(
                    6, cid, 'the passage for "%s" names no stored authority to find it in'
                    % said[:60]))
                continue
            if sha not in authorities:
                failures.append(_fail(
                    6, cid, 'authority %s is not stored, so the passage cannot be found in it'
                    % sha[:12]))
                continue
            if passage not in authorities[sha]:
                failures.append(_fail(
                    6, cid, 'the passage is not in authority %s word for word: "%s"'
                    % (sha[:12], passage[:60])))
    return failures


def gate_7(result):
    """A separate checker confirms support at the same strength.

    Separate is the point. A checker that is the writer is not a check, so an
    equal or missing name fails rather than passing quietly.
    """
    failures = []
    for claim in _claims(result):
        cid = claim.get('claim_id')
        for law in claim.get('law_statements') or []:
            said = (law.get('statement') or '').strip()
            writer = (law.get('written_by') or '').strip()
            checker = (law.get('checked_by') or '').strip()
            verdict = law.get('checker_verdict')
            if not checker:
                failures.append(_fail(7, cid, 'nobody checked "%s"' % said[:60]))
                continue
            if not writer:
                failures.append(_fail(
                    7, cid, '"%s" does not say who wrote it, so the checker cannot be shown '
                            'to be a different one' % said[:60]))
                continue
            if checker == writer:
                failures.append(_fail(
                    7, cid, '%s checked its own statement "%s"' % (checker, said[:60])))
                continue
            if verdict not in CHECKER_VERDICTS:
                failures.append(_fail(
                    7, cid, 'the checker returned %r, which is not one of %s'
                    % (verdict, ', '.join(CHECKER_VERDICTS))))
                continue
            if verdict != 'supports':
                failures.append(_fail(
                    7, cid, 'the checker found the passage %s the claim "%s"'
                    % (verdict.replace('_', ' '), said[:60])))
    return failures


def gate_8(result):
    """Statements of law come only from index records labeled current.

    Never from the model's memory, which is what a statement with no record is.
    """
    failures = []
    for claim in _claims(result):
        cid = claim.get('claim_id')
        for law in claim.get('law_statements') or []:
            said = (law.get('statement') or '').strip()
            rec_id = (law.get('rec_id') or '').strip()
            status = law.get('record_status')
            if not rec_id:
                failures.append(_fail(
                    8, cid, '"%s" rests on no index record, so it is the model\'s memory'
                    % said[:60]))
                continue
            if status not in LAW_RECORD_STATUSES:
                failures.append(_fail(
                    8, cid, 'record %s has status %r, which is not one of %s'
                    % (rec_id, status, ', '.join(LAW_RECORD_STATUSES))))
                continue
            if status != 'current':
                failures.append(_fail(
                    8, cid, 'record %s is %s, so it cannot be shown as law' % (rec_id, status)))
    return failures


def gate_9(result):
    """A claim of absence is checked against whatever it reaches into.

    There are two kinds and they are not the same claim. Project lead,
    November 17, 2026: "this bill sets no consequence for missing the deadline,
    because that is inherently in the bill. The absence is detectable."

      in_this_section / in_this_measure   the measure in hand omits it. The
                                          tool holds that text, so the claim is
                                          checked against it: gate 1 anchors
                                          the finding to a passage, and this
                                          gate holds the step to the text it
                                          was actually shown.

      beyond_this_measure                 no law anywhere supplies it. This
                                          needs a search of current law, and the
                                          claim is withheld until that search
                                          has run and is recorded: a coverage
                                          record that is well formed, settled,
                                          current, and whose every quoted
                                          passage is in its stored authority
                                          word for word (substep 6.10,
                                          api/current_law.py). With no corpus
                                          built there is no record, and the
                                          claim stays withheld.

    Until this gate was rewritten it demanded the second kind of evidence for
    both, so every absence finding was withheld, including the 73 of 74 in the
    vetted demo analyses that never reached past the measure (D95).

    A step is held to what it read. Section review is handed one section, so a
    claim that the whole measure supplies nothing is a claim about text it has
    not seen, whatever it is confident of. That is recoverable: the step can say
    the same thing about the section it did read.
    """
    failures = []
    coverage = result.get('coverage') or {}
    authorities = result.get('authorities') or {}
    for claim in _claims(result):
        cid = claim.get('claim_id')
        kind = claim.get('claim_kind')
        reach = claim.get('reach')
        scope = claim.get('absence_scope')
        step = claim.get('step')

        if scope is not None and scope not in schema.ABSENCE_SCOPES:
            failures.append(_fail(
                9, cid, 'says something is absent but not how far: %r is not one of %s'
                % (scope, ', '.join(schema.ABSENCE_SCOPES))))
            continue

        if scope in schema.ABSENCE_SCOPES_IN_THE_TEXT:
            if step and not pipeline.absence_scope_allowed(step, scope):
                failures.append(_fail(
                    9, cid, 'says %s supplies nothing, and %s was shown only %s, so the '
                            'claim covers text the step did not read. Say it about the '
                            'part that was read, or say nothing about the rest.'
                    % (scope.replace('in_this_', 'the '), step,
                       pipeline.ABSENCE_SCOPE_LIMIT.get(step, 'nothing').replace(
                           'in_this_', 'the '))))
            if claim.get('coverage_id'):
                failures.append(_fail(
                    9, cid, 'carries a search of current law, and the claim is about the '
                            'measure itself'))
            continue

        needs = scope == 'beyond_this_measure'
        if scope is None and bool(claim.get('claims_absence')):
            needs = True
        # D143 (audit item B4): a bigger-picture row needs a search only when it
        # says something about current law; the rest of the bigger picture is context.
        if kind == 'bigger_picture_row' and reach in schema.REACHES_NEEDING_COVERAGE \
                and claim.get('about_law'):
            needs = True
        coverage_id = claim.get('coverage_id')

        if not needs:
            if coverage_id:
                failures.append(_fail(
                    9, cid, 'carries a coverage record but claims no absence'))
            continue
        if not coverage_id:
            failures.append(_fail(
                9, cid, 'says current law requires, forbids or supplies nothing, which '
                        'reaches past the measure, and no search is recorded'))
            continue
        if coverage_id not in coverage:
            failures.append(_fail(9, cid, 'coverage record %s is missing' % coverage_id))
            continue
        record = coverage[coverage_id]
        for problem in schema.check_coverage(record):
            failures.append(_fail(9, cid, 'the coverage record is not well formed: %s' % problem))
        if record.get('recheck_due'):
            failures.append(_fail(
                9, cid, 'the search is marked for recheck, so the negative is out of date'))
        if record.get('claim_kind') != kind:
            failures.append(_fail(
                9, cid, 'the coverage record is for a %s and this is a %s'
                % (record.get('claim_kind'), kind)))
        # Substep 6.10.4, added November 18, 2026: a provision named by the
        # search is quoted from the authority it was read in, and the passage
        # is found there word for word, exactly as gate 6 does for a statement
        # of law. A record whose quote cannot be found certifies nothing.
        for provision in record.get('provisions') or []:
            sha = (provision.get('authority_sha256') or '').strip()
            passage = provision.get('quoted_passage') or ''
            if sha not in authorities:
                failures.append(_fail(
                    9, cid, 'the search names %s, and its authority %s is not stored'
                    % (provision.get('citation') or 'a provision', sha[:12] or 'none')))
            elif not passage.strip() or passage not in authorities[sha]:
                failures.append(_fail(
                    9, cid, 'the passage quoted from %s is not in its authority word for '
                            'word: "%s"' % (provision.get('citation'), passage[:60])))
        # Substep 6.10.5: a claim the search displaced is dropped before the
        # gates (`current_law.attach`). One that reaches them is not shown.
        if record.get('verdict') == 'displaced':
            failures.append(_fail(
                9, cid, 'the search found the rule this claim says is missing, in %s'
                % ', '.join(p.get('citation') or '?' for p in record.get('provisions') or [])))
    return failures


ALL_GATES = {1: gate_1, 2: gate_2, 3: gate_3, 4: gate_4, 5: gate_5,
             6: gate_6, 7: gate_7, 8: gate_8, 9: gate_9}


# ----------------------------------------------------------------- the verdict

def run_gates(result):
    """Run every gate over a finished result and say what may be shown.

    Returns a report:

        failures    every failure, each naming its gate and its claim
        withheld    {claim_id: [gate numbers]} for claims that may not be shown
        shown       the claim ids that passed every gate they are subject to
        run_held    True when a gate failed on the run's own strings, which
                    withholds everything, because there is no claim to drop
        status      'complete' when every claim is shown, 'partial' when some
                    are withheld, 'held' when the whole run is

    Nothing here raises. A caller that wants the run to stop reads `status`.
    """
    failures = []
    for number in sorted(ALL_GATES):
        failures.extend(ALL_GATES[number](result))

    withheld = {}
    run_held = False
    for failure in failures:
        cid = failure['claim_id']
        if cid is None:
            run_held = True
            continue
        gates = withheld.setdefault(cid, [])
        if failure['gate'] not in gates:
            gates.append(failure['gate'])

    ids = [c.get('claim_id') for c in _claims(result)]
    shown = [] if run_held else [i for i in ids if i not in withheld]
    if run_held:
        status = 'held'
    elif withheld:
        status = 'partial'
    else:
        status = 'complete'
    return {'failures': failures, 'withheld': withheld, 'shown': shown,
            'run_held': run_held, 'status': status}


def explain(report):
    """The report as lines a person can read. Used by the demo and by M1 step 10."""
    lines = []
    if report['run_held']:
        lines.append('The whole result is held back.')
    for failure in report['failures']:
        where = failure['claim_id'] or 'the run'
        lines.append('gate %d (%s), %s: %s'
                     % (failure['gate'], GATES[failure['gate']], where, failure['problem']))
    if not report['failures']:
        lines.append('Every gate passed. %d claim(s) may be shown.' % len(report['shown']))
    return lines
