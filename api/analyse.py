"""One analysis, end to end: text in, findings that passed the gates out.

This is what the demo server calls and what the evaluation runner will call. It
is deliberately separate from the server so the whole thing can be run and
tested without an HTTP layer.

The order matters and is the order the decisions require:

  1. intake        normalize the text, fingerprint it, build the section tree
  2. quote         price it before anything is spent (D82, D83)
  3. run           the eleven steps, in dependency order, resuming per unit,
                   with the plain single-prompt review beside them (M1 step 5)
  4. skeptic       set aside what the skeptic dropped, lower what it downgraded
  5. gates         decide claim by claim what may be shown (M1 step 8)
  6. merge         combine a plain review finding with the pipeline finding it
                   repeats, and keep one only the plain review made
  7. settle        charge for what was shown, nothing if nothing was (D83)

Step 2 comes before step 3 because a price nobody agreed to is not a quote. In
the demo the quote is reported rather than collected, since no processor is
connected: `api/credits.py` records what it would have cost.

What it does not do. It does not take payment, it does not write to a database,
and it does not keep anything between calls. Writing the run and its records is
`api/durable.py`'s job, through callbacks this function only passes on, and
payment arrives with the Stripe work. Leaving them out keeps this testable with
no infrastructure at all.
"""
import sys
import math
import time

import analysis_schema as schema
import credits
import current_law
import facts
import gates
import law_check
import timing
import intake
import model as model_mod
import pipeline
import recovery


def plan_for(context):
    """What each step will send, for the estimate. No model call.

    Two steps cannot be counted, only estimated. P08 runs once per critical
    finding and P10 once per absence claim, and neither exists until the run
    has happened, so `units_for` returns nothing for them before it. Quoting
    them at nothing is how a quote comes in under a run that then costs more
    (D93), and the price is flat, so the shortfall is the project's to absorb
    rather than the customer's. They are therefore quoted on an assumption,
    `credits.ASSUMED_FINDINGS_PER_CALL`, which is on the policy register as
    undecided because nothing has measured it yet. Each such row is marked
    `assumed` so the figure can be shown for what it is.
    """
    import anthropic_model
    plan = []
    find_calls = sum(len(pipeline.units_for(step, context) or [''])
                     for step in pipeline.FINDING_SOURCES)
    # Findings per finding call: measured on live runs where there are any
    # (D124), else the placeholder. The two steps that fan out over findings
    # run on a share of them, also measured, never quoted below MIN_SHARE.
    rates = credits.measured_rates()
    per_call = rates.get('findings_per_call') or credits.ASSUMED_FINDINGS_PER_CALL
    guessed_units = max(1, int(math.ceil(find_calls * per_call)))
    shares = {'P08': rates.get('critical_share'), 'P10': rates.get('past_share'),
              # Not yet measured (D127): Claude's assumption, on the high side.
              law_check.STEP: law_check.ASSUMED_SHARE}
    measure_chars = len(context.get('measure') or '')

    for step in pipeline.order():
        try:
            prefix = pipeline.stable_prefix(step)
        except pipeline.PromptMissing:
            # A step with no prompt file cannot run, so it is not quoted for.
            # Any other failure here is a bug in the prompt assembly and is
            # raised: a quote that silently leaves out a step the run will pay
            # for is worse than no quote (D96).
            continue
        units = pipeline.units_for(step, context) or ['']
        counted, tails = True, 0
        for unit in units:
            try:
                tails += max(0, len(pipeline.prompt_for(step, context, unit)) - len(prefix))
            except pipeline.ContextMissing:
                counted = False

        if not counted:
            # One rule for every step whose tail reads material an earlier step
            # has not produced yet: count the measure's own length once per
            # unit. For the skeptic and the plain language review that is the
            # right order of magnitude, since what they read is the findings and
            # a bill is longer than its findings. For the two steps that fan out
            # over findings it is also how many units there will be, which the
            # assumption above supplies.
            if pipeline.FANS_OVER.get(step):
                share = shares.get(step)
                fanned = guessed_units if share is None else \
                    int(math.ceil(guessed_units * max(share, credits.MIN_SHARE)))
                units = [''] * max(1, fanned)
            if step == 'P08':
                if pipeline.research_of(context) != 'deep':
                    # Quick research makes no inquiry on critical findings (D139).
                    units = []
                # And the batches of facts findings ask for (D127), which since
                # D139 include the facts the skeptic holds findings for.
                units = units + [''] * max(1, int(math.ceil(
                    guessed_units * facts.ASSUMED_SHARE / float(facts.FACT_BATCH))))
            if step == law_check.STEP:
                # A judge and a separate check per finding (D127).
                units = units * law_check.CALLS_PER_CLAIM
            if step == current_law.STEP and context.get('corpus') is not None:
                # With a corpus each claim is up to three calls: framing the
                # search, judging the candidates and the separate check.
                units = units * current_law.CALLS_PER_CLAIM
            if step == 'P11':
                # The findings in writing batches (D131).
                units = [''] * max(1, int(math.ceil(guessed_units /
                                                    float(pipeline.WRITING_BATCH))))
            if step == pipeline.SKEPTIC_STEP:
                # The findings in batches of SKEPTIC_BATCH, and the sample sent
                # again in batches too (substep 6.7.4).
                first = int(math.ceil(guessed_units / float(pipeline.SKEPTIC_BATCH)))
                again = int(math.ceil(math.ceil(guessed_units * pipeline.SKEPTIC_REPEAT_SHARE)
                                      / float(pipeline.SKEPTIC_BATCH)))
                units = [''] * max(2, first + again)
            tails = len(units) * measure_chars

        row = {'step': step,
               'model': anthropic_model.MODEL_IDS[pipeline.MODEL_FOR[step]],
               'prefix_tokens': len(prefix) // 4,
               'units': len(units),
               'tail_tokens': tails // 4,
               'assumed': not counted}
        # A step that searches the web pays per search (M1 substep 6.8). It is
        # quoted on a measurement when there is one and on its own per-call
        # limit when there is not, which is the most it can spend. The tokens
        # its fetched pages add are not in the prompt, so once a live run has
        # measured what one call of the step costs, the quote uses no less (D124).
        search = (pipeline.tools_for(step, context) or {}).get(model_mod.WEB_SEARCH)
        if search:
            per_unit, measured = credits.searches_for(step, search.get('max_uses'))
            row['searches_per_unit'] = per_unit
            row['searches_measured'] = measured
            measured_call = credits.measured_cost_per_call(step)
            if measured_call:
                row['measured_cost_per_unit'] = measured_call
        plan.append(row)
    return plan


def claims_from(report):
    """The findings a run produced, in the shape the gates read.

    The claim id is the finding id that `pipeline.findings_from` built, which is
    step, unit and position. There used to be a second id scheme here, counting
    claims as they were collected, so the same finding had one id inside the
    pipeline and another by the time it reached the gates, and nothing could be
    matched across the two (D94). The skeptic quotes these ids back, P08 and P10
    fan out over them, and the gates refuse by them, so there is one id.

    Only the finding steps are read. Classification, consequence tracing, the
    current law check and the writing step return other things, and a `findings`
    key in any of their replies is not a finding of this kind.
    """
    claims = []
    for finding in pipeline.findings_from(report):
        claims.append({
            'claim_id': finding['id'],
            'claim_kind': 'finding',
            'step': finding['step'],
            'unit': finding['unit'],
            'title': finding.get('title'),
            'kind': finding.get('kind'),
            'severity': finding.get('severity'),
            'confidence': finding.get('confidence'),
            'level': finding.get('level'),
            'substance': finding.get('substance') or '',
            # The reader-facing text is written by P11 and applied by
            # `apply_writing` below. Until then a claim has a title and no
            # prose, which is why `strings` holds only the title here (D102).
            'text': '',
            'strings': [('title', finding.get('title') or '', 'plain', 'title')],
            'quotes': [],          # filled by `anchor` below
            'sentences': finding.get('sentences') or [],
            'phrase': finding.get('phrase') or '',
            'raw_quote': finding.get('quote') or '',
            'records': [{'rec_id': r, 'index_version': ''} for r in
                        (finding.get('records') or [])],
            # M1 step 5. Gate 2 accepts this mark in place of an index
            # record, and only the plain review's own findings carry it.
            'from_plain_review': finding['step'] == pipeline.PLAIN_REVIEW,
            'found_by': [source_of(finding['step'])],
            'absence_scope': absence_scope(finding),
            # What gate 9 keys on: only a claim that reaches past the measure
            # needs the search of current law that does not exist yet (D95).
            'claims_absence': absence_scope(finding) == 'beyond_this_measure',
            # Adversarial review, P06, says who is in a position to use the
            # finding, by role and never by a real person's name. The reader
            # sees it as what the wording lets someone do.
            'who_gains': (finding.get('who_gains') or '').strip()
            if isinstance(finding.get('who_gains'), str) else '',
            # The whole-bill review's ranking, most serious first (D136).
            'rank': finding.get('rank') if isinstance(finding.get('rank'), int) else None,
            # Who could be harmed by what the wording allows, and how (D134).
            'harm': (finding.get('harm') or '').strip()
            if isinstance(finding.get('harm'), str) else '',
            # D143 (audit item B14): drafting mechanics only a drafter or lawyer
            # would act on are for the professional reader and left out of plain.
            'audience': 'professional' if finding.get('audience') in ('pro', 'professional')
            else 'everyone',
            # D143 (audit item C6): a tradeoff that would otherwise be critical is
            # marked important to weigh. Only a tradeoff carries the mark.
            'weigh': finding.get('weigh') is True and finding.get('kind') == 'tradeoff',
            # D147 (audit item D4): the safeguards that would close a conflict.
            'safeguards': [s.strip() for s in (finding.get('safeguards') or [])
                           if isinstance(s, str) and s.strip()],
            # D143 (audit item B7): where a missing provision would belong.
            'where': (finding.get('where') or '').strip()
            if isinstance(finding.get('where'), str) else '',
        })
    return claims


def source_of(step):
    """Which of the two reviews a finding step belongs to, as the result records it."""
    return 'plain_review' if step == pipeline.PLAIN_REVIEW else 'pipeline'


def apply_writing(claims, report, register):
    """Put the writing step's text on the claims, and hold back what it could not write.

    P11 exists to write the reader-facing text, and nothing read its output, so
    it ran, cost about 5,900 output tokens on a short bill, and had its work
    thrown away while the finding steps' own prose was shown instead (D102).
    Now its text is the text.

    A finding P11 lists in `held` could not be written to the style guide
    without changing what it says. That is the correct outcome for such a
    finding and it is recorded on the claim, which keeps it out of what is
    shown while leaving it in the result for a person to read.

    A finding P11 did not write at all keeps its title and no prose. It is not
    dropped here: whether a claim with no written text may be shown is the
    gates' business, not this function's.
    """
    written = {}
    titles = {}
    held = {}
    for entry in report:
        if entry['step'] != 'P11':
            continue
        for result in entry['results']:
            if result.get('status') != 'complete':
                continue
            output = result.get('output') or {}
            for item in output.get('written') or []:
                if isinstance(item, dict) and item.get('id'):
                    written[str(item['id'])] = item.get('text') or ''
                    # Since D134 the writer writes the title too, for the reader.
                    if str(item.get('title') or '').strip():
                        titles[str(item['id'])] = str(item['title']).strip()
            for item in output.get('held') or []:
                if isinstance(item, dict) and item.get('id'):
                    held[str(item['id'])] = item.get('why') or ''

    for claim in claims:
        cid = claim['claim_id']
        if cid in held:
            # Shown in the finding step's own words, not hidden (D137). The
            # project lead's rule is that nothing is withheld for how it reads
            # (D84); before this a finding the writer could not fit to the
            # style guide was taken out of the result.
            claim['held_by_writing'] = held[cid]
            claim['text'] = claim.get('substance') or ''
            claim['written_from_substance'] = True
            claim['register'] = register
            claim['strings'] = [('title', claim.get('title') or '', register, 'title'),
                                ('text', claim['text'], register, 'prose')]
            continue
        text = written.get(cid)
        if text:
            if titles.get(cid):
                claim['title_as_found'] = claim.get('title')
                claim['title'] = titles[cid]
            claim['text'] = text
            claim['register'] = register
            claim['strings'] = [
                ('title', claim.get('title') or '', register, 'title'),
                ('text', text, register, 'prose')]
    return claims


def absence_scope(finding):
    """How far a finding says something is absent: `pipeline.absence_scope`.

    One reading for the claim the gates see and the claims P10 is sent, so the
    two cannot disagree about which findings reach past the measure.
    """
    return pipeline.absence_scope(finding)


def absence_searches(report):
    """What the current law check said, keyed by the finding it ran on.

    P10 runs once per claim that the law requires, forbids or supplies nothing,
    and it returns what it looked for and what it found. None of that was read
    by anything, so the step's whole output was discarded (D94).

    It is recorded here and **it is not acted on**, which is deliberate. The
    step has no corpus behind it: its own prompt says it is the stopgap for the
    coverage search that M3 builds. So what comes back is the model's own
    recollection of the law, and working principle 3 does not let the tool state
    the law from recollection. That cuts both ways, and the second way is the
    one that is easy to miss:

      a `none_found` verdict cannot certify an absence, so gate 9 goes on
      withholding the claim, which is what it already did

      a `displaced` verdict cannot be allowed to drop the claim either, because
      dropping it on an unverified recollection suppresses a finding that may
      well be true

    So each search is attached to its claim and returned for a person to read,
    marked `model_recall` and `certified: False`.

    That holds only when no corpus was searched. When one was (substep 6.10,
    `api/current_law.py`), the output is a corpus search with a coverage
    record, and it is reported here as it is, `corpus_search`, certified only
    when the search settled. What it then does to the claim is
    `current_law.attach`, and gate 9 decides from the record.
    """
    searches = {}
    for entry in report:
        if entry['step'] != 'P10':
            continue
        for result in entry['results']:
            if result['status'] != 'complete':
                continue
            output = dict(result.get('output') or {})
            output['finding_id'] = result['unit']
            if output.get('method') == current_law.METHOD:
                # The record and the authority texts are in the result's
                # `coverage` and `authorities`; this is the summary beside them.
                record = output.pop('coverage', None) or {}
                output.pop('authorities', None)
                output['coverage_id'] = record.get('coverage_id', '')
                searches[result['unit']] = output
                continue
            output['method'] = 'model_recall'
            output['certified'] = False
            output['why_not_certified'] = (
                'No corpus was searched. The step asks the model what the law '
                'provides, and the tool does not state the law from '
                'recollection, so this neither certifies the absence nor '
                'contradicts it. The coverage search that would is M3.')
            searches[result['unit']] = output
    return searches


def anchor(claims, sections, index_version, measure=''):
    """Turn each finding's pointer into exact words from the measure itself.

    The model sends a sentence number and, where only part of the sentence
    matters, a phrase inside it. It never sends the words it wants shown, so it
    cannot misquote them (D92). Project lead, November 17, 2026: "there must be
    something we can do structurally other than prompt and say 'copy verbatim'
    which seems to fail."

    Three outcomes, in order of how tight the quote is:

      sentence number + phrase found   the phrase's own span, to the word
      sentence number alone            the whole sentence
      number out of range              no quote, so gate 1 refuses the claim

    A phrase that is not in the sentence is treated as absent rather than as an
    error, because the sentence number is the claim's real anchor and the
    phrase only narrows it. Losing the narrowing costs precision; dropping the
    finding would cost the user the finding.

    A finding that still sends a `quote` string instead, from a step whose
    prompt was not changed, is anchored the old way: the words must appear in
    the section or the span is recorded as not matching and gate 1 refuses it.

    A step that does not fan out over sections has unit '' and points into the
    whole measure, so its numbers resolve against `measure` and its span is
    recorded under `pipeline.MEASURE_UNIT`. Without that, every finding from
    adversarial review resolved against an empty string and carried no passage
    at all (D100).
    """
    import pipeline
    for claim in claims:
        quote = claim.pop('raw_quote', '') or ''
        numbers = claim.pop('sentences', []) or []
        phrase = claim.pop('phrase', '') or ''
        unit = claim.get('unit') or ''
        if unit:
            text, section_id = sections.get(unit, ''), unit
        else:
            text, section_id = measure, pipeline.MEASURE_UNIT
        claim['quotes'] = []

        if numbers:
            spans, _ = pipeline.pointer_spans(text, numbers, phrase)
            for start, end in spans:
                claim['quotes'].append({'section_id': section_id,
                                        'char_start': start, 'char_end': end,
                                        'quoted_text': text[start:end]})
        elif quote:
            at = text.find(quote)
            start = at if at >= 0 else 0
            claim['quotes'] = [{'section_id': section_id, 'char_start': start,
                                'char_end': start + len(quote), 'quoted_text': quote}]

        for record in claim['records']:
            record['index_version'] = index_version
    return claims


# ------------------------------------------- specific inquiry (substep 6.8)
# P08 runs once per critical finding with server-side web search and web fetch
# (`pipeline.RESEARCH_TOOLS`). What it returns is not trusted as it stands:
# every answer becomes a claim of kind `inquiry_answer` and goes through the
# gates like a finding. Gate 3 holds a fact about the world to a page the step
# actually fetched and a passage found on it word for word, so a search result
# is never a source and a page the step never read cannot be named. Gates 6 to
# 8 hold a statement of law to an official text, a separate check and a current
# record, and gate 9 holds a claim that no law anywhere supplies something to
# the search of the code. An answer that fails is not shown as an answer and is
# not dropped either: it is listed with what is still open, with the reason.

INQUIRY_STEP = 'P08'

# Why an answer was not shown, in the reader's words, by the gate that held it.
NOT_SHOWN_BECAUSE = {
    3: 'no page read in full confirms it',
    6: 'the law it states was not found word for word in an official text',
    7: 'no separate check of that statement of law has been made',
    8: 'it does not rest on a reviewed record of current law',
    9: 'it says no law anywhere supplies this, which needs a search of the code',
}


def squash(text):
    """Text with every run of spacing made one space, for a word for word match."""
    return ' '.join((text or '').split())


def same_page(url):
    """A web address as the gates compare it: no fragment, no trailing slash."""
    url = (url or '').strip().split('#', 1)[0]
    return url[:-1] if url.endswith('/') else url


def host_of(url):
    rest = (url or '').split('://', 1)[-1]
    return rest.split('/', 1)[0].lower()


def call_id(step, unit):
    """The name of one research call: its step and unit, as gate 3 keys pages by."""
    return '%s/%s' % (step, unit or pipeline.MEASURE_UNIT)


def research_calls(report, steps=None):
    """What each research call read and searched, call by call.

    Returns {call id: {'documents': {address: text squashed}, 'about':
    {address: title and dates}, 'searched': {addresses a search returned}}}.
    A fact a call reports is held to the pages that call read (gate 3), not to
    pages another call read, because "fetched in that call" is the rule (D114)
    and a page another call read was never in front of the model that cites it.
    A fetch that failed, or a PDF whose text this tool cannot read, is not a
    document: nothing can be checked against it.
    """
    steps = tuple(steps or pipeline.RESEARCH_TOOLS)
    calls = {}
    for entry in report:
        if entry['step'] not in steps:
            continue
        for result in entry.get('results') or []:
            call = calls.setdefault(call_id(entry['step'], result.get('unit')),
                                    {'documents': {}, 'about': {}, 'searched': set()})
            research = result.get('research') or {}
            for search in research.get('searches') or []:
                for hit in search.get('results') or []:
                    if hit.get('url'):
                        call['searched'].add(same_page(hit['url']))
            for fetch in research.get('fetches') or []:
                if fetch.get('error') or not (fetch.get('text') or '').strip():
                    continue
                for url in (fetch.get('url'), fetch.get('requested_url')):
                    if url:
                        call['documents'][same_page(url)] = squash(fetch['text'])
                        call['about'][same_page(url)] = {
                            'title': fetch.get('title') or '',
                            'retrieved_at': fetch.get('retrieved_at') or ''}
    return calls


def merged_calls(calls):
    """Every call's pages, addresses and searches together: (texts, about, searched)."""
    texts, about, searched = {}, {}, set()
    for call in calls.values():
        texts.update(call['documents'])
        about.update(call['about'])
        searched.update(call['searched'])
    return texts, about, searched


def documents_from(report):
    """Every page specific inquiry read in full, and every address a search returned.

    Returns ({address: the page's text with its spacing squashed},
    {address: the page's title and dates}, {addresses a search returned}),
    over every P08 call. Gate 3 holds each answer to its own call's pages
    (`research_calls`); this union is what gate 6 stores as authorities.
    """
    return merged_calls(research_calls(report, (INQUIRY_STEP,)))


def _answers(output):
    return [a for a in (output.get('answers') or []) if isinstance(a, dict)]


def _sources(answer):
    out = []
    for source in answer.get('sources') or []:
        if isinstance(source, dict):
            out.append({'url': str(source.get('url') or '').strip(),
                        'title': str(source.get('title') or '').strip(),
                        'published': str(source.get('published') or '').strip(),
                        'passage': str(source.get('passage') or '')})
    # The prompt before November 18, 2026 sent one `source` string.
    if not out and isinstance(answer.get('source'), str) and answer['source'].strip():
        out.append({'url': '', 'title': answer['source'].strip(), 'published': '',
                    'passage': ''})
    return out


def inquiries_from(report, documents=None):
    """P08's answers as claims for the gates, and what each finding's inquiry was.

    Returns (claims, {finding id: inquiry}). An inquiry is
    {q, open, finished, searches, fetches}; its answers are the claims whose
    `finding_id` is that finding, and `shown_inquiry` puts the ones that pass
    back together for the reader.

    The claim says what it rests on and the gates decide. A fact cites the page
    it was read on, with the passage; a statement of law cites the official
    text, with the passage, the authority's hash and who wrote it, and no
    checker, because none has run (gate 7). An answer the step itself marked
    unverified, or that names no source, is a claim too, so the gates withhold
    it with a reason rather than it disappearing.
    """
    import hashlib
    texts = documents if documents is not None else documents_from(report)[0]
    claims, inquiries = [], {}
    for entry in report:
        if entry['step'] != INQUIRY_STEP:
            continue
        for result in entry.get('results') or []:
            fid = result.get('unit') or ''
            if not fid or facts.is_fact_unit(fid):
                # A batch of facts findings asked for is not one finding's
                # inquiry; `facts.answers_from` reads those (D127).
                continue
            output = result.get('output') if isinstance(result.get('output'), dict) else {}
            research = result.get('research') or {}
            counts = research.get('counts') or {}
            inquiries[fid] = {
                'q': str(output.get('q') or '').strip(),
                'open': [str(o).strip() for o in (output.get('open') or [])
                         if isinstance(o, str) and o.strip()],
                'finished': result.get('status') == 'complete',
                'searches': int(counts.get('web_search_requests') or 0),
                'fetches': int(counts.get('web_fetch_requests') or 0)}
            for n, answer in enumerate(_answers(output), 1):
                heading = str(answer.get('heading') or answer.get('q') or '').strip()
                detail = str(answer.get('detail') or answer.get('a') or '').strip()
                sources = _sources(answer)
                date = str(answer.get('date') or '').strip()
                law = answer.get('kind') == 'law' or any(
                    host_of(s['url']) in gates.OFFICIAL_LAW_HOSTS for s in sources)
                claim = {'claim_id': '%s#inq%d' % (fid, n),
                         'claim_kind': 'inquiry_answer', 'step': INQUIRY_STEP,
                         'unit': fid, 'finding_id': fid,
                         # Gate 3 holds it to the pages this call read.
                         'research_call': call_id(INQUIRY_STEP, fid),
                         'heading': heading, 'detail': detail, 'date': date,
                         'sources': [dict((k, s[k]) for k in ('url', 'title', 'published'))
                                     for s in sources],
                         'strings': [('heading', heading, 'plain', 'title'),
                                     ('detail', detail, 'plain', 'prose')],
                         'quotes': [], 'records': [],
                         'unverified': answer.get('unverified') is True or not sources,
                         'absence_scope': absence_scope(answer),
                         'claims_absence': absence_scope(answer) == 'beyond_this_measure',
                         'world_claims': [], 'law_statements': []}
                for source in sources:
                    if law:
                        page = texts.get(same_page(source['url']), '')
                        claim['law_statements'].append({
                            'statement': detail, 'citation': source['url'],
                            'url': source['url'],
                            'authority_sha256': hashlib.sha256(
                                page.encode('utf-8')).hexdigest() if page else '',
                            'quoted_passage': squash(source['passage']),
                            'written_by': INQUIRY_STEP, 'checked_by': '',
                            'checker_verdict': None, 'rec_id': '', 'record_status': None})
                    else:
                        claim['world_claims'].append({
                            'statement': detail,
                            'source': ', '.join(x for x in (source['title'], source['url'])
                                                if x),
                            'date': date or source['published'],
                            'url': source['url'],
                            'passage': squash(source['passage'])})
                claims.append(claim)
    return claims, inquiries


def authorities_from(documents):
    """Every page read in full, by the hash gate 6 looks it up under."""
    import hashlib
    return dict((hashlib.sha256(text.encode('utf-8')).hexdigest(), text)
                for text in documents.values())


def shown_inquiry(inquiry, answers, withheld, about=None):
    """One finding's specifics as the reader sees them.

    The answers that passed every gate, each with its sources and dates, and
    what is still open: what the step said it could not settle, then one line
    for each answer that was not shown and why, then a line if the research did
    not finish. Nothing the step returned is left out without a line saying so.
    """
    about = about or {}
    items, still_open = [], list(inquiry.get('open') or [])
    for claim in answers:
        cid = claim['claim_id']
        if cid in withheld:
            reasons = [NOT_SHOWN_BECAUSE[g] for g in sorted(withheld[cid])
                       if g in NOT_SHOWN_BECAUSE]
            if claim.get('unverified') and not reasons:
                reasons = ['it could not be confirmed']
            still_open.append('%s: not shown, because %s.'
                              % (claim.get('heading') or claim.get('detail')[:60] or cid,
                                 ' and '.join(reasons or ['it did not pass the checks'])))
            continue
        items.append({'claim_id': cid, 'heading': claim.get('heading') or '',
                      'detail': claim.get('detail') or '', 'date': claim.get('date') or '',
                      'sources': [dict(s, retrieved_at=(about.get(same_page(s['url'])) or {})
                                       .get('retrieved_at', ''))
                                  for s in claim.get('sources') or []]})
    if not inquiry.get('finished'):
        still_open.append('The research for this finding did not finish.')
    return {'q': inquiry.get('q') or '', 'items': items, 'open': still_open,
            'unverified': len(items) < len(answers) or not inquiry.get('finished'),
            'searches': inquiry.get('searches', 0), 'fetches': inquiry.get('fetches', 0)}


# ------------------------------------- conflicts of interest (substep 6.6)
# The conflicts step, PC, reads the measure and classification and searches the
# web (`pipeline.RESEARCH_TOOLS`) for who holds each office the measure
# empowers and what documented ties they have (D121). Project lead, November
# 18, 2026: "to a certain extent, suggesting that something could plausibly be
# a conflict of interest is an allegation. So we're not directly accusing
# someone of wrongdoing, but we are drawing a connection." So the connection is
# the finding, named precisely (D80), and what keeps it honest is the same
# thing that keeps a researched answer honest: every tie and every office
# holder is a fact about the world held by gate 3 to a page this call fetched,
# with its passage found there word for word. A tie the measure's own words
# establish, as at the institution level, points at the measure's sentences
# instead, and gate 1 finds them. A conflict that fails any of it is not shown
# and is recorded, with the reason, in `conflicts_withheld`.

CONFLICT_STEP = pipeline.CONFLICTS
CONFLICT_LEVELS = ('person', 'office', 'body')

# The note shown when no conflict is shown and the step's own note cannot say
# why: it did not finish, or what it found did not pass the gates. Fixed
# wording, because the step's note would describe conflicts that are not shown.
CONFLICT_NOTES = {
    'not_run': 'The conflicts of interest step did not finish, so no conflict of '
               'interest is shown.',
    'none_shown': 'Possible conflicts of interest were found, and none could be shown.',
}


def _text(value):
    return value.strip() if isinstance(value, str) else ''


def _conflict_sources(raw):
    out = []
    for source in raw if isinstance(raw, list) else []:
        if isinstance(source, dict):
            out.append({'url': _text(source.get('url')), 'title': _text(source.get('title')),
                        'published': _text(source.get('published')),
                        'passage': source.get('passage')
                        if isinstance(source.get('passage'), str) else ''})
    return out


def _numbers(raw):
    return raw if isinstance(raw, list) else []


def conflict_claims(report, measure):
    """The conflicts step's reply as claims for the gates, one per conflict.

    Returns (claims, outcome), where outcome is {'ran': whether the step
    returned a reply, 'conf_note': its note, 'research': {searches, fetches}}.

    A claim carries what each part of the conflict rests on, and the gates
    decide. The office holder and each link of the tie are world claims, one
    per source, held to this call's pages (`research_call`). A link that rests
    on the measure's own words points at its sentences, which become quotes
    gate 1 checks. Anything stated with neither, and a person named as holding
    an office with no source for it, is listed in `unsourced`, which gate 3
    refuses. The sentences that give the office its power are quoted too, so
    the reader sees the power in the measure's own words and a finding about
    the same words can be linked to it.
    """
    claims = []
    outcome = {'ran': False, 'conf_note': '', 'research': {'searches': 0, 'fetches': 0}}
    for entry in report:
        if entry['step'] != CONFLICT_STEP:
            continue
        for result in entry.get('results') or []:
            counts = (result.get('research') or {}).get('counts') or {}
            outcome['research']['searches'] += int(counts.get('web_search_requests') or 0)
            outcome['research']['fetches'] += int(counts.get('web_fetch_requests') or 0)
            if result.get('status') != 'complete':
                continue
            outcome['ran'] = True
            output = result.get('output') if isinstance(result.get('output'), dict) else {}
            outcome['conf_note'] = _text(output.get('conf_note'))
            call = call_id(CONFLICT_STEP, result.get('unit'))
            for n, raw in enumerate(output.get('conflicts') or [], 1):
                if isinstance(raw, dict):
                    claims.append(_conflict_claim(raw, n, call, measure))
    return claims, outcome


def _quotes_of(measure, numbers):
    spans, missed = pipeline.pointer_spans(measure, numbers)
    return [{'section_id': pipeline.MEASURE_UNIT, 'char_start': a, 'char_end': b,
             'quoted_text': measure[a:b]} for a, b in spans], missed


def _conflict_claim(raw, n, call, measure):
    who, said = _text(raw.get('who')), _text(raw.get('claim'))
    level = _text(raw.get('level'))
    claim = {'claim_id': '%s/%s/%d' % (CONFLICT_STEP, pipeline.MEASURE_UNIT, n),
             'claim_kind': 'conflict', 'step': CONFLICT_STEP, 'unit': '',
             'research_call': call,
             'who': who, 'conflict_level': level, 'office': _text(raw.get('office')),
             'power': _text(raw.get('power')), 'affected': _text(raw.get('affected')),
             'claim': said, 'detail': _text(raw.get('detail')),
             'strings': [('claim', said, 'plain', 'prose'),
                         ('detail', _text(raw.get('detail')), 'plain', 'prose')],
             'records': [], 'world_claims': [], 'law_statements': [], 'unsourced': [],
             'unverified': raw.get('unverified') is True,
             'holder': None, 'links': []}
    claim['quotes'], _ = _quotes_of(measure, _numbers(raw.get('sentences')))
    claim['power_quotes'] = [dict(q) for q in claim['quotes']]

    if not who or not said:
        claim['unsourced'].append(said or who or 'a conflict that names no one')
    if level not in CONFLICT_LEVELS:
        claim['unsourced'].append('%s, at a level that is not one of %s'
                                  % (who or 'a conflict', ', '.join(CONFLICT_LEVELS)))

    holder = raw.get('holder') if isinstance(raw.get('holder'), dict) else None
    if holder and _text(holder.get('name')):
        name, as_of = _text(holder.get('name')), _text(holder.get('as_of'))
        statement = '%s holds the office of %s' % (name, claim['office'] or who)
        sources = _conflict_sources(holder.get('sources'))
        claim['holder'] = {'name': name, 'as_of': as_of, 'sources': sources}
        if not sources:
            claim['unsourced'].append(statement)
        for source in sources:
            claim['world_claims'].append(_world(statement, source, as_of))
    elif level == 'person':
        # The project lead's step 2: who holds each office now, found by search
        # and dated. A person named as the holder on the model's memory is not.
        claim['unsourced'].append('%s holds the office of %s'
                                  % (who, claim['office'] or 'the office in question'))

    links = [l for l in (raw.get('links') or []) if isinstance(l, dict)]
    if not links:
        claim['unsourced'].append('%s states no tie' % (who or said or 'the conflict'))
    for link in links:
        tie = _text(link.get('tie'))
        shown = {'from': _text(link.get('from')), 'to': _text(link.get('to')), 'tie': tie,
                 'kind': _text(link.get('kind')), 'date': _text(link.get('date')),
                 'sources': _conflict_sources(link.get('sources')), 'passages': []}
        numbers = _numbers(link.get('sentences'))
        in_text, missed = _quotes_of(measure, numbers)
        if numbers and in_text and not missed:
            claim['quotes'].extend(in_text)
            shown['passages'] = [q['quoted_text'] for q in in_text]
        if not tie:
            claim['unsourced'].append('a tie from %s to %s that says nothing'
                                      % (shown['from'] or '?', shown['to'] or '?'))
        elif not shown['sources'] and not shown['passages']:
            claim['unsourced'].append(tie)
        for source in shown['sources']:
            claim['world_claims'].append(_world(tie, source, shown['date']))
        claim['links'].append(shown)
    return claim


# How well each part of a conflict is supported, shown beside it rather than
# used to hide it. Project lead, November 18, 2026, on D121's rule that a chain
# was withheld whole when one link could not be sourced: "I don't think chains
# are all or nothing. I think just share what's worthwhile to take a look at
# with language that is clear but couched." On undated ties: "it's okay if a tie
# has no date on the source page. Just add a little flag that says unknown date
# or a little parenthetical." And on unsourced links: "an unsourced link, again,
# yes, could be worth taking a look at. ... even if there is something that has
# a source, it doesn't mean it's a fact, like epistemologically. So as long as
# we're careful with the language, then it shouldn't be a problem." (D122)
SUPPORT_SOURCED = 'sourced'          # a page read in this call carries the passage
SUPPORT_MEASURE = 'in_the_measure'   # the measure's own sentences establish it
SUPPORT_UNCONFIRMED = 'unconfirmed'  # stated by the step, with no source that held up
DATE_UNKNOWN = 'date unknown'

SUPPORT_NOTES = {
    SUPPORT_SOURCED: 'reported in the source shown',
    SUPPORT_MEASURE: 'stated in the measure itself',
    SUPPORT_UNCONFIRMED: 'not confirmed by a source the tool read; worth checking',
}


def _source_holds(source, pages):
    """Whether a cited source is a page this call read with the passage on it."""
    page = gates._page(source.get('url'))
    passage = gates._squash(source.get('passage'))
    return bool(page and page in pages and passage and passage in pages[page])


def label_conflicts(conflicts, pages_by_call):
    """Label every part of each conflict by its support, and keep what fails.

    A source that does not hold up (a page this call never read, or a passage
    not on it) is taken off rather than shown, and the part it was meant to
    support is shown as unconfirmed. A tie with no date is shown with "date
    unknown". So gate 3 sees only sources that hold up and refuses nothing for
    want of one; what the reader is told is the label beside each part. A
    conflict with nothing in it at all (no one named and nothing said) is still
    refused, since there is nothing to show.
    """
    for claim in conflicts:
        pages = pages_by_call.get(claim.get('research_call')) or {}
        claim['model_marked_unverified'] = bool(claim.get('unverified'))
        claim['unverified'] = False
        claim['unsourced'] = [u for u in claim.get('unsourced') or []
                              if u in ('a conflict that names no one',)]
        claim['world_claims'] = []
        dropped = []

        holder = claim.get('holder')
        if holder:
            kept = [x for x in holder['sources'] if _source_holds(x, pages)]
            dropped += [x.get('url') for x in holder['sources'] if x not in kept]
            holder['sources'] = kept
            holder['support'] = SUPPORT_SOURCED if kept else SUPPORT_UNCONFIRMED
            holder['as_of'] = holder.get('as_of') or DATE_UNKNOWN
            for x in kept:
                claim['world_claims'].append(_world(
                    '%s holds the office of %s' % (holder['name'], claim['office'] or claim['who']),
                    x, holder['as_of']))

        supports = []
        for link in claim.get('links') or []:
            kept = [x for x in link['sources'] if _source_holds(x, pages)]
            dropped += [x.get('url') for x in link['sources'] if x not in kept]
            link['sources'] = kept
            link['support'] = (SUPPORT_SOURCED if kept else
                               SUPPORT_MEASURE if link.get('passages') else
                               SUPPORT_UNCONFIRMED)
            link['date_known'] = bool(link.get('date')) or any(x.get('published') for x in kept)
            if not link.get('date'):
                link['date'] = next((x['published'] for x in kept if x.get('published')),
                                    DATE_UNKNOWN)
            link['support_note'] = SUPPORT_NOTES[link['support']]
            supports.append(link['support'])
            for x in kept:
                claim['world_claims'].append(_world(link['tie'], x, link['date']))
        if holder:
            supports.append(holder['support'])
        confirmed = [x for x in supports if x != SUPPORT_UNCONFIRMED]
        claim['support'] = (SUPPORT_UNCONFIRMED if not confirmed else
                            SUPPORT_SOURCED if len(confirmed) == len(supports) else 'partly')
        if claim['model_marked_unverified'] and claim['support'] == SUPPORT_SOURCED:
            claim['support'] = 'partly'
        claim['dropped_sources'] = [u for u in dropped if u]
    return conflicts


# ---------------------------------- stated positions of stakeholders (D129)
# Project lead, November 19, 2026: "this tool should suggest who *may* care -
# and if people 'definitely' care and there are sources for this - then they
# should be named. This should be a general rule for the tool." What a role
# would likely want stays a suggestion (D128). What a named group actually said
# is a claim about the world, held by gate 3 to a page P09 fetched in its own
# call, with the passage on it, and shown as theirs with the source.

STAKEHOLDER_STEP = 'P09'


def stakeholder_claims(report):
    """Each stated position P09 returned, as a claim for the gates."""
    out = []
    p09 = next((e for e in report if e['step'] == STAKEHOLDER_STEP), None)
    for result in (p09 or {}).get('results') or []:
        if result.get('status') != 'complete' or not isinstance(result.get('output'), dict):
            continue
        call = call_id(STAKEHOLDER_STEP, result.get('unit'))
        for n, stake in enumerate(result['output'].get('stakeholders') or [], 1):
            if not isinstance(stake, dict):
                continue
            sid = str(stake.get('id') or n)
            for m, said in enumerate(stake.get('stated') or [], 1):
                if not isinstance(said, dict):
                    continue
                text = str(said.get('said') or '').strip()
                sources = _sources(said)
                date = str(said.get('date') or '').strip()
                out.append({'claim_id': 'P09/stake/%s#said%d' % (sid, m),
                            'claim_kind': 'inquiry_answer', 'step': STAKEHOLDER_STEP,
                            'stakeholder': sid, 'research_call': call,
                            'who': str(said.get('who') or '').strip(), 'said': text,
                            'date': date,
                            'sources': [dict((k, s[k]) for k in ('url', 'title', 'published'))
                                        for s in sources],
                            'strings': [('said', text, 'plain', 'prose')],
                            'quotes': [], 'records': [],
                            'unverified': not sources or not text,
                            'absence_scope': None, 'claims_absence': False,
                            'world_claims': [_world_from(text, s, date) for s in sources],
                            'law_statements': []})
    return out


def _world_from(statement, source, date):
    return {'statement': statement,
            'source': ', '.join(x for x in (source['title'], source['url']) if x),
            'date': date or source['published'], 'url': source['url'],
            'passage': squash(source['passage'])}


def shown_stakeholders(stakeholders, claims, withheld, about=None):
    """The stakeholders part, with each role's stated positions that passed the gates.

    Returns (stakeholders, withheld positions). A position that failed is not
    shown and is recorded with the gates it failed; the role keeps its
    suggested want either way.
    """
    about = about or {}
    by_role, held, unconfirmed = {}, [], {}
    for claim in claims:
        if claim['claim_id'] in withheld:
            held.append({'claim_id': claim['claim_id'], 'who': claim['who'],
                         'said': claim['said'], 'gates': sorted(withheld[claim['claim_id']])})
            # D143 (audit item B11): a position whose only failure is its source
            # (gate 3) is shown as a suggestion, without the source, as a weak
            # conflict link is (D122). It stays recorded as withheld too.
            if sorted(withheld[claim['claim_id']]) == [3]:
                unconfirmed.setdefault(claim['stakeholder'], []).append(
                    {'who': claim['who'], 'said': claim['said']})
            continue
        by_role.setdefault(claim['stakeholder'], []).append({
            'who': claim['who'], 'said': claim['said'], 'date': claim['date'],
            'sources': [dict(s, retrieved_at=(about.get(same_page(s['url'])) or {})
                             .get('retrieved_at', '')) for s in claim['sources']]})
    out = []
    for n, stake in enumerate(stakeholders or [], 1):
        if not isinstance(stake, dict):
            continue
        key = str(stake.get('id') or n)
        out.append(dict(stake, stated=by_role.get(key, []),
                        unconfirmed=unconfirmed.get(key, [])))
    return out, held


# ------------------------------- the bigger picture, checked row by row (D130)

def limits_hit(report, context):
    """Every limit this run reached, so a limit that binds is seen, not silent (D137).

    A research call that used its whole allowance of searches or page reads, a
    current law check that filled every candidate slot of a source, a list that
    reached the most its prompt allows, and cited law left out of the CURRENT
    LAW block for length. A limit never reached is a safety net; one reached
    again and again is a limit to raise.
    """
    out = []
    for entry in report:
        step = entry['step']
        tools = pipeline.tools_for(step, context) or {}
        for result in entry.get('results') or []:
            counts = (result.get('research') or {}).get('counts') or {}
            for tool, key in ((model_mod.WEB_SEARCH, 'web_search_requests'),
                              (model_mod.WEB_FETCH, 'web_fetch_requests')):
                limit = (tools.get(tool) or {}).get('max_uses')
                used = int(counts.get(key) or 0)
                if limit and used >= limit:
                    out.append({'limit': '%s per call' % tool, 'step': step,
                                'unit': result.get('unit') or '', 'used': used,
                                'allowed': limit})
            output = result.get('output') if isinstance(result.get('output'), dict) else {}
            if step == current_law.STEP and output.get('coverage'):
                candidates = ((output['coverage'].get('lexical_pass') or {})
                              .get('candidates') or [])
                for source, quota in current_law.PER_SOURCE.items():
                    name = current_law.SOURCE_NAMES[source]
                    got = len([c for c in candidates if c.get('source') == name])
                    if quota and got >= quota:
                        out.append({'limit': 'candidates per source', 'step': step,
                                    'unit': result.get('unit') or '', 'used': got,
                                    'allowed': quota, 'source': name})
            if step == 'P09':
                for key, most in (('stakeholders', 14),):
                    if len(output.get(key) or []) >= most:
                        out.append({'limit': '%s in the prompt' % key, 'step': step,
                                    'unit': '', 'used': len(output[key]), 'allowed': most})
                rows = (output.get('bigger') or {}).get('map') or []
                if len(rows) >= 9:
                    out.append({'limit': 'bigger-picture rows in the prompt', 'step': step,
                                'unit': '', 'used': len(rows), 'allowed': 9})
    left = law_check.current_law_left_out(context)
    if left:
        out.append({'limit': 'current law given to the finding steps', 'step': '',
                    'unit': '', 'used': len(left), 'allowed': 0, 'left_out': left})
    return out


def bigger_claims(report, more=None):
    """Each bigger-picture map row as a claim for the gates, by its unit id."""
    out = []
    for unit, row in current_law.bigger_rows(report, more):
        reach = row.get('reach') if row.get('reach') in current_law.REACHES else None
        note = str(row.get('note') or '').strip()
        out.append({'claim_id': unit, 'claim_kind': 'bigger_picture_row',
                    'step': unit.split('/', 1)[0],
                    'reach': reach, 'part': str(row.get('part') or '').strip(),
                    'note': note, 'strings': [('note', note, 'plain', 'prose')],
                    'quotes': [], 'records': [], 'world_claims': [], 'law_statements': [],
                    'absence_scope': None,
                    # D143 (audit item B4): only a row about current law is a claim
                    # of absence that waits on the search; the rest is context.
                    'about_law': row.get('about_law') is True,
                    'claims_absence': reach in current_law.NEEDS_SEARCH
                    and row.get('about_law') is True})
    return out


def shown_bigger_picture(raw, rows, displaced, withheld, coverage=None, every=None):
    """The bigger picture as the reader sees it, with each row's reach set by the search.

    Substep 6.10.6: "The reach label on a bigger-picture row is set from this
    step's result, not from the measure alone." A row the search found already
    covered by current law is shown as reached, naming the provision. A partly
    covered one is shown as partly, rewritten. One that found nothing keeps its
    reach with the bounded note saying what was searched. One that was never
    settled is not shown, and is recorded.
    """
    raw = raw or {}
    out, held = [], []
    # `rows` are the rows the search kept; a displaced row is only in `every`.
    every = every if every is not None else rows
    by_id = dict((r['claim_id'], r) for r in every)
    for gone in displaced:
        row = by_id.get(gone['claim_id'])
        if row is None:
            continue
        cited = ', '.join(p['citation'] for p in gone.get('displaced_by') or [])
        out.append({'part': row['part'], 'reach': 'reached',
                    'note': row['note'], 'covered_by': gone.get('displaced_by') or [],
                    'checked': 'Current law already covers this: %s.' % cited if cited else '',
                    '_order': row['claim_id']})
    for row in rows:
        if row['claim_id'] in withheld and sorted(withheld[row['claim_id']]) == [9] \
                and row.get('coverage_id') in (coverage or {}):
            # D143 (audit item B4): a row about current law that was searched and
            # not settled is shown with a bounded note, not withheld. A row never
            # searched is still held: the note would not be true.
            out.append({'part': row['part'], 'reach': row['reach'],
                        'note': row.get('substance') or row['note'],
                        'checked': row.get('coverage_note') or
                        'We searched current law for this and found nothing either way.',
                        'unsettled': True, '_order': row['claim_id']})
            continue
        if row['claim_id'] in withheld:
            held.append({'claim_id': row['claim_id'], 'part': row['part'],
                         'gates': sorted(withheld[row['claim_id']])})
            continue
        if row['claim_id'] not in set(g['claim_id'] for g in displaced):
            record = (coverage or {}).get(row.get('coverage_id')) or {}
            reach = 'partly' if record.get('settled') and \
                record.get('verdict') == 'partial' else row['reach']
            out.append({'part': row['part'], 'reach': reach,
                        'note': row.get('substance') or row['note'],
                        'checked': row.get('coverage_note') or '',
                        '_order': row['claim_id']})
    order = dict((r['claim_id'], n) for n, r in enumerate(every))
    out.sort(key=lambda r: order.get(r['_order'], 0))
    for row in out:
        row.pop('_order', None)
    shown = dict((k, v) for k, v in raw.items() if k != 'map')
    shown['map'] = out
    return shown, held


def _world(statement, source, date):
    return {'statement': statement,
            'source': ', '.join(x for x in (source['title'], source['url']) if x),
            'date': date or source['published'], 'url': source['url'],
            'passage': squash(source['passage'])}


def shown_conflicts(claims, verdict, outcome, about, findings, starts):
    """The conflicts part of the result, and the record of what was not shown.

    Returns (part, withheld). `part` is {'conflicts': [...], 'conf_note': ...},
    the shape the app already reads, each conflict now carrying its sources with
    their addresses and dates, the office holder, the links of the tie and, when
    there are two or more, the `chain`, and the shown findings whose quoted
    words overlap the words that give the office its power (`findings`).
    `withheld` lists each conflict that was not shown, with the gates and the
    reasons, for the record: it is never shown to a reader.
    """
    failures = {}
    for failure in verdict['failures']:
        failures.setdefault(failure['claim_id'], []).append(failure)
    shown, withheld = [], []
    for claim in claims:
        cid = claim['claim_id']
        if cid in verdict['withheld'] or cid not in set(verdict['shown']):
            withheld.append({'claim_id': cid, 'who': claim['who'],
                             'level': claim['conflict_level'],
                             'gates': list(verdict['withheld'].get(cid) or []),
                             'reasons': [f['problem'] for f in failures.get(cid, [])]})
            continue
        sources, seen = [], set()

        def note(source):
            out = dict(((k, source[k]) for k in ('url', 'title', 'published')),
                       retrieved_at=(about.get(same_page(source['url'])) or {})
                       .get('retrieved_at', ''))
            if source['url'] and same_page(source['url']) not in seen:
                seen.add(same_page(source['url']))
                sources.append(out)
            return out

        holder = None
        if claim['holder']:
            holder = dict(claim['holder'], sources=[note(s) for s in claim['holder']['sources']])
        links = [dict(link, sources=[note(s) for s in link['sources']])
                 for link in claim['links']]
        power = measure_spans({'quotes': claim['power_quotes']}, starts)
        shown.append({
            'claim_id': cid, 'who': claim['who'], 'level': claim['conflict_level'],
            'office': claim['office'], 'power': claim['power'],
            'affected': claim['affected'], 'claim': claim['claim'],
            'detail': claim['detail'], 'holder': holder, 'links': links,
            'chain': links if len(links) >= 2 else [],
            # How well the conflict is supported as a whole (D122): sourced,
            # partly, or unconfirmed. Each link and the holder carry their own.
            'support': claim.get('support', SUPPORT_SOURCED),
            'sources': sources, 'quotes': [dict(q) for q in claim['power_quotes']],
            'findings': [f['claim_id'] for f in findings
                         if power and _overlap(power, measure_spans(f, starts))],
            'unverified': False})
    order = dict((level, n) for n, level in enumerate(CONFLICT_LEVELS))
    shown.sort(key=lambda c: (order.get(c['level'], len(order)), c['claim_id']))
    if shown:
        note_text = ''
    elif not outcome['ran']:
        note_text = CONFLICT_NOTES['not_run']
    elif claims:
        note_text = CONFLICT_NOTES['none_shown']
    else:
        note_text = outcome['conf_note']
    return {'conflicts': shown, 'conf_note': note_text}, withheld


# ------------------------------------- the family, and the checks applied

def families_for(claims, lookup=None):
    """Each finding's pattern family, from the patterns or records it cites.

    A finding cites the ids of the checks that produced it, which are pattern
    ids, or index record ids in an older reply. Each id's family is read from
    the pattern library or the record, in the order cited, and the first is the
    finding's family. A finding that cites nothing, as a plain review finding
    does, has none rather than a guess.
    """
    if lookup is None:
        import durable
        lookup = durable.index_lookup
    cited = sorted(set(r.get('rec_id') for c in claims for r in (c.get('records') or [])
                       if r.get('rec_id')))
    where = lookup(cited) if cited else {}
    for claim in claims:
        families, pattern, name = [], '', ''
        for record in claim.get('records') or []:
            found = where.get(record.get('rec_id')) or {}
            if found.get('family') and found['family'] not in families:
                families.append(found['family'])
            if not pattern and found.get('name'):
                pattern, name = record['rec_id'], found['name']
        claim['families'] = families
        claim['family'] = families[0] if families else ''
        claim['pattern'] = pattern
        claim['pattern_name'] = name
    return claims


# Why a step that the graph would run had nothing to do, by the step.
NOTHING_TO_RUN_ON = {
    'P08': 'no finding was rated critical after the skeptic review',
    'P10': 'no finding said that no law anywhere supplies something',
}


def checks_applied(report):
    """Which checks ran on this measure, and what classification said about them.

    Classification, P01, returns `runs` and `skipped`: the steps it judged to
    apply and the ones it judged not to, with why. Version 1 does not act on
    that judgment yet and runs every step, so this says both what P01 said and
    what actually ran, rather than repeating P01's list as if it had been
    followed.
    """
    outs = dict((entry['step'], _output(entry.get('results'))) for entry in report)
    p01 = outs.get('P01') or {}
    known = set(pipeline.RUN_STEPS)
    named = lambda step: {'step': step, 'name': pipeline.STEP_NAMES.get(step, step)}
    ran, not_run = [], []
    for entry in report:
        step, results = entry['step'], entry.get('results') or []
        if any(r.get('status') in ('complete', 'already_done') for r in results):
            ran.append(named(step))
        elif not results:
            not_run.append(dict(named(step), why=NOTHING_TO_RUN_ON.get(
                step, 'there was nothing for it to run on')))
        else:
            not_run.append(dict(named(step), why='it did not finish'))
    runs = [s for s in (p01.get('runs') or []) if isinstance(s, str) and s in known]
    skipped = []
    for item in p01.get('skipped') or []:
        if isinstance(item, dict) and item.get('step') in known:
            skipped.append(dict(named(item['step']), why=str(item.get('why') or '').strip()))
    ran_ids = set(r['step'] for r in ran)
    return {'ran': ran, 'not_run': not_run,
            'classify_runs': [named(s) for s in runs],
            'classify_skipped': skipped,
            'ran_anyway': [s['step'] for s in skipped if s['step'] in ran_ids]}


def apply_skeptic(claims, review):
    """Set aside what the skeptic dropped and lower what it downgraded.

    Every shown finding passes the skeptic and the gates
    (docs/spec-live-analysis.md section 4), and until November 18, 2026 the
    skeptic's verdicts reached only the steps after it: a finding it dropped
    still went to the gates and could be shown. Now a dropped claim goes no
    further, and each claim records what the skeptic decided about it.

    A claim with no accepted verdict, because the skeptic said nothing about it,
    or said something substep 6.7 does not accept, or did not repeat itself on
    the sampled second pass, is kept as written, as `pipeline.after_the_skeptic`
    explains. Only the tool's own words are recorded on the claim: the verdict,
    the reason a verdict was refused, and the measure's words the verdict rests
    on. The skeptic's own prose is not, because nothing has checked it.

    Returns (kept claims, ids of dropped claims, set aside). `set aside` is each
    dropped claim with its title, substance, kind, severity and who it said could
    be harmed, and the skeptic's case, reason, the measure's words it pointed at
    and any missing fact (D134): the result kept only the ids before, so nobody
    could check whether a serious problem had been dropped wrongly.
    """
    kept, dropped, set_aside = [], [], []
    for claim in claims:
        outcome = review['by_finding'].get(claim['claim_id']) or {}
        claim['skeptic'] = {'verdict': outcome.get('verdict'),
                            'accepted': bool(outcome.get('accepted')),
                            'not_accepted': outcome.get('not_accepted') or '',
                            'agreement': outcome.get('agreement'),
                            'passage': list(outcome.get('passage') or [])}
        if outcome.get('verdict') == 'outside_scope':
            # A row of the bigger picture now (D139), not a finding; the
            # caller records it with `moved_to_bigger_picture`.
            continue
        if outcome.get('verdict') == 'held':
            # Kept until research settles it (D139): `held_for_research`.
            claim['skeptic']['held_for'] = outcome.get('missing') or ''
        if outcome.get('verdict') == 'dropped':
            dropped.append(claim['claim_id'])
            set_aside.append({
                'claim_id': claim['claim_id'], 'step': claim.get('step'),
                'unit': claim.get('unit'), 'title': claim.get('title') or '',
                'substance': claim.get('substance') or '', 'kind': claim.get('kind'),
                'severity': claim.get('severity'), 'harm': claim.get('harm') or '',
                'quotes': claim.get('quotes') or [],
                'skeptic': {'case_against': outcome.get('case_against') or '',
                            'why': outcome.get('why') or '',
                            'passage': list(outcome.get('passage') or []),
                            'missing': outcome.get('missing') or '',
                            'agreement': outcome.get('agreement')}})
            continue
        if outcome.get('verdict') in ('downgraded', 'raised'):
            claim['severity_as_found'] = claim.get('severity')
            claim['severity'] = outcome['severity']
            claim['%s_by_skeptic' % outcome['verdict']] = True
        kept.append(claim)
    return kept, dropped, set_aside


def moved_to_bigger_picture(claims, review):
    """What the skeptic put outside the measure's scope, with its case (D139)."""
    out = []
    for claim in claims:
        outcome = review['by_finding'].get(claim['claim_id']) or {}
        if outcome.get('verdict') != 'outside_scope':
            continue
        out.append({'claim_id': claim['claim_id'], 'step': claim.get('step'),
                    'title': claim.get('title') or '', 'substance': claim.get('substance') or '',
                    'severity': claim.get('severity'),
                    'skeptic': {'case_against': outcome.get('case_against') or '',
                                'why': outcome.get('why') or '',
                                'passage': list(outcome.get('passage') or [])}})
    return out


def settle_held(claims, report, review):
    """Set a held finding aside only when research shows it wrong (D139, D142).

    Returns (kept claims, the record of every held finding). The record gives
    each one's question and outcome, `supported`, `contradicted` or `unsettled`,
    so a finding set aside here can be checked like one the skeptic dropped.
    """
    held = [{'id': cid, 'held_for': o.get('missing') or ''}
            for cid, o in review['by_finding'].items() if o.get('verdict') == 'held']
    if not held:
        return claims, []
    outcome = facts.held_outcomes(held, report)
    record, kept = [], []
    by_id = dict((c['claim_id'], c) for c in claims)
    for item in held:
        word = outcome.get(item['id'], 'unsettled')
        claim = by_id.get(item['id']) or {}
        record.append({'claim_id': item['id'], 'question': item['held_for'],
                       'outcome': word, 'title': claim.get('title') or '',
                       'severity': claim.get('severity'),
                       'case_against': (review['by_finding'][item['id']].get('case_against')
                                        or '')})
    # D142 (audit item B2): only a finding research shows wrong is set aside. One
    # research could not settle stays shown with its rating, labeled with the
    # question it turns on: the project lead, "fine to flag as visible with a
    # rating", labeled "questions worth considering".
    gone = set(r['claim_id'] for r in record if r['outcome'] == 'contradicted')
    open_question = dict((r['claim_id'], r['question']) for r in record
                         if r['outcome'] == 'unsettled' and r['question'])
    for claim in claims:
        if claim['claim_id'] in gone:
            continue
        if claim['claim_id'] in open_question:
            claim['worth_considering'] = open_question[claim['claim_id']]
        kept.append(claim)
    return kept, record


def section_starts(measure, units):
    """Where each section's text begins in the measure, by path.

    A quote's offsets are relative to its own section's text, which begins
    after the section's label and heading (docs/spec-live-analysis.md section
    7), so the section's own span is not where its text starts.
    """
    out = {pipeline.MEASURE_UNIT: 0}
    for unit in units:
        text = unit.get('text') or ''
        if not text.strip():
            continue
        at = measure.find(text, max(0, unit.get('char_start') or 0))
        if at < 0:
            at = measure.find(text)
        if at >= 0:
            out[unit['path']] = at
    return out


def measure_spans(claim, starts):
    """A claim's quotes as spans of the whole measure."""
    out = []
    for quote in claim.get('quotes') or []:
        base = starts.get(quote.get('section_id'))
        if base is None:
            continue
        out.append((base + quote['char_start'], base + quote['char_end']))
    return out


def _overlap(ones, twos):
    return any(a < d and c < b for a, b in ones for c, d in twos)


def _overlap_size(ones, twos):
    """How many characters two sets of spans share."""
    return sum(max(0, min(b, d) - max(a, c)) for a, b in ones for c, d in twos)


def consolidate(shown, report):
    """Fold each group consolidation named into one finding. Returns (shown, merged_into).

    D137. PK groups findings that state the same problem about the same words
    and ranks the groups. It does not rate: the kept finding takes the highest
    severity any finding in its group was given, because the lenses rated the
    same problem differently (the survivors' finding on the Epstein Files Act
    was rated serious once and important twice) and the most serious reading
    of it is the one a reader must not miss. The finding PK named to keep
    stands for the group if it passed the gates, otherwise the first member
    that did. Every merged finding stays attached as `merged_from`, with its
    step, title and severity, so nothing disappears. A finding PK did not
    group is left exactly as it was.
    """
    groups = pipeline.consolidation(report)
    if not groups:
        return shown, {}
    by_id = dict((c['claim_id'], c) for c in shown)
    merged_into, taken = {}, set()
    for group in groups:
        members = [m for m in [group['keep']] + group['merge']
                   if m in by_id and m not in taken]
        if not members:
            continue
        keep = by_id[members[0]]
        others = [by_id[m] for m in members[1:]]
        taken.update(members)
        if group['rank'] is not None:
            keep['rank'] = group['rank']
        if not others:
            continue
        ranks = [schema.SEVERITIES.index(c['severity']) for c in [keep] + others
                 if c.get('severity') in schema.SEVERITIES]
        if ranks and schema.SEVERITIES[min(ranks)] != keep.get('severity'):
            keep['severity_as_found'] = keep.get('severity_as_found') or keep.get('severity')
            keep['severity'] = schema.SEVERITIES[min(ranks)]
        keep['merged_from'] = list(keep.get('merged_from') or []) + [
            {'claim_id': c['claim_id'], 'step': c.get('step'), 'title': c.get('title'),
             'severity': c.get('severity')} for c in others]
        keep['found_by'] = sorted(set(keep.get('found_by') or []) |
                                  set(s for c in others for s in c.get('found_by') or []))
        keep['consolidated_because'] = group['why']
        for c in others:
            merged_into[c['claim_id']] = [keep['claim_id']]
    kept = [c for c in shown if c['claim_id'] not in merged_into]
    kept.sort(key=lambda c: (c.get('rank') is None, c.get('rank') or 0))
    return kept, merged_into


def merge_plain_review(shown, starts):
    """Combine each plain review finding with the pipeline findings it repeats.

    Roadmap M1 step 5.2: findings that pass are merged, with duplicates
    combined, and a finding only the plain review made is kept and marked.

    A duplicate is a plain review finding whose quoted words overlap the quoted
    words of a shown pipeline finding, measured on the whole measure so that a
    whole-measure pointer and a section pointer can be compared. Overlapping
    words are in the same section by construction. It is combined into every
    one pipeline finding: the one whose quoted words it overlaps most, the
    first in reading order on a tie. On the first real run (the Epstein Files
    Transparency Act, November 19, 2026) a plain review finding quoting a whole
    sentence was combined into every section finding inside it, so 12 plain
    review findings marked 77 pipeline findings as also found by the plain
    review. That finding stays as the pipeline wrote it,
    gains `plain_review` in `found_by`, and lists the plain review's ids in
    `plain_review_ids`. A plain review finding that overlaps nothing shown, and
    one that points at no words at all, is kept on its own with `found_by`
    `['plain_review']`.

    Only shown findings are merged. A plain review finding whose pipeline twin
    was dropped by the skeptic or withheld by the gates passed both itself, so
    it is shown, on its own.

    Returns (the merged list in the order given, {plain id: [pipeline ids]}).
    """
    pipeline_shown = [c for c in shown if not c.get('from_plain_review')]
    merged_into = {}
    for claim in shown:
        if not claim.get('from_plain_review'):
            continue
        mine = measure_spans(claim, starts)
        scored = [(_overlap_size(mine, measure_spans(c, starts)), n, c)
                  for n, c in enumerate(pipeline_shown)]
        scored = [x for x in scored if x[0] > 0]
        if not scored:
            continue
        best = max(scored, key=lambda x: (x[0], -x[1]))
        twins = [best[2]]
        merged_into[claim['claim_id']] = [c['claim_id'] for c in twins]
        for twin in twins:
            if 'plain_review' not in twin['found_by']:
                twin['found_by'] = twin['found_by'] + ['plain_review']
            twin.setdefault('plain_review_ids', []).append(claim['claim_id'])
    return [c for c in shown if c['claim_id'] not in merged_into], merged_into


def by_source(claims, dropped, withheld, merged_into, displaced=(), moved=(), not_borne_out=()):
    """Every finding raised, split by which review raised it, with what became of it.

    This is what the evaluation runner will score (roadmap M1 step 12, deferred
    under D106): the plain review on its own and the pipeline on its own. Each
    entry carries the finding's id, its final severity, its quotes (the
    measure's own words and where they are), the skeptic's verdict and the
    outcome, one of:

        shown               shown as a finding of its own
        merged              a plain review finding combined into `merged_into`
        withheld            refused by the gates in `gates`
        dropped_by_skeptic  dropped by an accepted skeptic verdict
        displaced_by_current_law  dropped because the search of current law
                            found the provision it said was missing (6.10.5)
        shown_in_analysts_words  shown, in the finding step's own words, because
                            the writing step could not write it to the style
                            guide (D137; until then `held_by_writing`, not shown)
        moved_to_bigger_picture  the skeptic found it accurate but outside what
                            the measure deliberately reaches, so it is a row of
                            the bigger picture (D139)
        not_borne_out       the skeptic held it for a fact about the world, and
                            research did not bear the fact out (D139)

    No model prose is recorded here, so nothing unchecked is served with it.
    """
    out = {'pipeline': [], 'plain_review': []}
    dropped = set(dropped)
    displaced = set(displaced)
    moved, not_borne_out = set(moved), set(not_borne_out)
    for claim in claims:
        cid = claim['claim_id']
        if cid in dropped:
            outcome = 'dropped_by_skeptic'
        elif cid in moved:
            outcome = 'moved_to_bigger_picture'
        elif cid in not_borne_out:
            outcome = 'not_borne_out'
        elif cid in displaced:
            outcome = 'displaced_by_current_law'
        elif cid in withheld:
            outcome = 'withheld'
        elif claim.get('held_by_writing'):
            outcome = 'shown_in_analysts_words'
        elif cid in merged_into:
            outcome = 'merged'
        else:
            outcome = 'shown'
        entry = {'claim_id': cid, 'severity': claim.get('severity'),
                 'quotes': [dict(q) for q in claim.get('quotes') or []],
                 'skeptic': dict(claim.get('skeptic') or {}), 'outcome': outcome}
        if outcome == 'withheld':
            entry['gates'] = list(withheld[cid])
        if outcome == 'merged':
            entry['merged_into'] = list(merged_into[cid])
        source = 'plain_review' if claim.get('from_plain_review') else 'pipeline'
        out[source].append(entry)
    return out


# When each part of an analysis is final, for the live screen: the step after
# which its `part` event is sent (docs/spec-live-analysis.md section 4).
# Conflicts of interest are not here on purpose: they name people, and are
# sent only with the finished result, after the gates (D121).
PART_AFTER = {
    'P01': ('classification',),
    'P02': ('purpose',),
    'P03': ('questions',),
    'P09': ('stakeholders',),
    # The bigger picture is not sent when a step finishes: its partly and
    # untouched rows are claims of absence, sent only after the search of
    # current law and gate 9 have decided them (`shown_bigger_picture`, D130).
}


# ------------------------------------------------ cues (D39, D49, D142 audit item A4)
CUE_FIELDS = ('pattern_id', 'fact_plain', 'fact_professional', 'provenance',
              'question_plain', 'question_professional')


def cue_claims(report, index_version=''):
    """P09's cues as claims for the gates, and the ones refused before them.

    A cue is the procedural fact, where it came from and the question to ask,
    with no severity, no confidence and no statement about the measure (D39,
    D49, working principle 3.17). Until D142 P09 was asked for cues and nothing
    read them. The project lead approved showing them under their own heading
    (audit item A4). Each is held to `analysis_schema.check_cue` here and to
    gate 2 (it must rest on an index record) with the other claims.
    """
    p09 = _output(next((e.get('results') for e in report
                        if e['step'] == STAKEHOLDER_STEP), None))
    claims, refused = [], {}
    for n, cue in enumerate(p09.get('cues') or [], 1):
        if not isinstance(cue, dict):
            continue
        cid = '%s/cue/%d' % (STAKEHOLDER_STEP, n)
        fields = dict((k, (cue.get(k) or '').strip() if isinstance(cue.get(k), str) else '')
                      for k in CUE_FIELDS)
        records = [r for r in (cue.get('records') or []) if isinstance(r, str) and r.strip()]
        problems = schema.check_cue(dict(fields, cue_id=cid, run_id='run', ordinal=n,
                                         shown=True, records=records,
                                         severity=cue.get('severity'),
                                         confidence=cue.get('confidence')))
        if problems:
            refused[cid] = problems
            continue
        claim = dict(fields, claim_id=cid, claim_kind='cue', step=STAKEHOLDER_STEP,
                     records=[{'rec_id': r, 'index_version': index_version} for r in records],
                     strings=[])
        claims.append(claim)
    return claims, refused


def shown_cues(cues, shown_ids):
    """The cues that passed the gates, as the result shows them."""
    shown = set(shown_ids)
    return [dict((k, c[k]) for k in ('claim_id',) + CUE_FIELDS)
            for c in cues if c['claim_id'] in shown]


def _output(results):
    """The one reply of a step that runs once, or an empty dict."""
    for result in results or []:
        if result.get('status') == 'complete' and isinstance(result.get('output'), dict):
            return result['output']
    return {}


def parts_from(report):
    """Everything an analysis says besides its findings, step by step.

    The tabs of the result read these: the summary from classification,
    purpose and questions, then who is affected and the bigger picture. A step
    that did not complete gives an empty part rather than a guess. Conflicts of
    interest are not here: they are claims, and `analyse` puts in the ones that
    passed the gates (`shown_conflicts`).
    """
    outs = dict((entry['step'], _output(entry.get('results')))
                for entry in report)
    return part_data(outs)


def quote_for(text, register=None, research=None):
    """The price of analysing `text`, before anything is spent (D82, D83): the same
    intake and plan the run itself makes at its step 2, so the price a reader is
    shown is the price the run would have quoted. No model is called.

    Returns credits.quote(plan) plus `estimated_seconds` and `sections`."""
    register = register or pipeline.DEFAULT_REGISTER
    research = research or pipeline.DEFAULT_RESEARCH
    if register not in pipeline.REGISTERS:
        raise ValueError('register must be one of %s, not %r'
                         % (', '.join(pipeline.REGISTERS), register))
    if research not in pipeline.RESEARCH_DEPTHS:
        raise ValueError('research must be one of %s, not %r'
                         % (', '.join(pipeline.RESEARCH_DEPTHS), research))
    got = intake.intake(text)
    sections = {u['path']: u['text'] for u in got['units'] if u['text'].strip()}
    context = {'measure': got['normalized'], 'sections': sections,
               'register': register, 'research': research, 'skeptic_seed': 0}
    plan = plan_for(context)
    quoted = credits.quote(plan)
    quoted['estimated_seconds'] = timing.estimate(plan)
    quoted['sections'] = len(sections)
    quoted['subject_hash'] = got['subject_hash']
    return quoted


def part_data(outs):
    p01, p02, p03, p09 = (outs.get(s) or {} for s in ('P01', 'P02', 'P03', 'P09'))
    return {
        'classification': p01,
        'purpose': {k: p02.get(k) for k in ('stated', 'marketed', 'ladder', 'promises')
                    if k in p02},
        'questions': p03.get('questions') or [],
        # What each role would likely want, and nothing it is said to have
        # said: a stated position is a claim about the world and is shown only
        # after gate 3, by `shown_stakeholders` (D129). The live part is sent
        # before the gates run, so it never carries one.
        'stakeholders': [dict((k, v) for k, v in s.items() if k != 'stated')
                         if isinstance(s, dict) else s
                         for s in (p09.get('stakeholders') or [])],
        'bigger_picture': p09.get('bigger') or {},
    }


def analyse(text, the_model, index_version='', budget_cents=None,
            register=pipeline.DEFAULT_REGISTER, on_event=None, skeptic_seed=None,
            done=(), on_unit=None, corpus=None, research=pipeline.DEFAULT_RESEARCH,
            federal_register=None):
    """Analyse one measure. Returns everything needed to show or to bill.

    `done` and `on_unit` are passed to `pipeline.run` unchanged: the units
    already paid for in an earlier attempt, and the call that checkpoints each
    unit as it returns. The job runner in `api/durable.py` supplies both (M1
    step 1); a caller without a database leaves them out.

    `on_event(kind, data)`, when given, hears the run as it happens, for the
    live screen (D104): the measure's text and sections before any model call,
    the pipeline's progress, each part of the analysis when it becomes final,
    and the phases after the pipeline. It never hears a finding's words: those
    are in the result, after the gates.

    `skeptic_seed` fixes the order the skeptic is sent the findings in and the
    sample it is sent twice (roadmap substep 6.7.4). Left out, a fresh one is
    drawn, and either way it is recorded in the result under `skeptic`.

    `research` is how deep the research goes, 'quick' or 'deep' (D139,
    `pipeline.RESEARCH_DEPTHS`): what is researched differs, nothing else.

    `corpus` is the current-law corpus P10 searches (`current_law.Corpus`,
    substep 6.10). Left out, nothing is searched: P10 records the model's
    recollection, which decides nothing (D94), and gate 9 withholds every claim
    that reaches past the measure. The server passes `current_law.server_corpus()`.

    `federal_register` is the live Federal Register client
    (`federal_register.Client`, D152, D153): the check of statements of law
    fetches the executive orders and memoranda a finding cites through it, and
    the absence search runs one search per claim. Left out, neither happens,
    and every record that would have used it says the Federal Register was not
    searched. The server and `tools/live_run.py` pass one.
    """
    started = time.time()
    got = intake.intake(text)
    sections = {u['path']: u['text'] for u in got['units'] if u['text'].strip()}

    def emit(kind, **data):
        if on_event is None:
            return
        try:
            on_event(kind, data)
        except Exception:                   # a watcher never breaks a run
            pass

    outs = {}

    def from_pipeline(kind, data):
        if kind == 'step_finished':
            outs[data['step']] = _output(data.get('results'))
            done_parts = part_data(outs)
            emit('step_finished', step=data['step'])
            for part in PART_AFTER.get(data['step'], ()):
                emit('part', part=part, data=done_parts[part])
            return
        emit(kind, **data)
    if register not in pipeline.REGISTERS:
        raise ValueError('register must be one of %s, not %r'
                         % (', '.join(pipeline.REGISTERS), register))
    research = research or pipeline.DEFAULT_RESEARCH
    if research not in pipeline.RESEARCH_DEPTHS:
        raise ValueError('research must be one of %s, not %r'
                         % (', '.join(pipeline.RESEARCH_DEPTHS), research))
    context = {'measure': got['normalized'], 'sections': sections,
               'register': register, 'research': research,
               'skeptic_seed': skeptic_seed or pipeline.new_seed()}
    if corpus is not None:
        context['corpus'] = corpus
    if federal_register is not None:
        context['federal_register'] = federal_register
    plan = plan_for(context)
    quote = credits.quote(plan)
    # How long it is expected to take, from measured runs (M1 step 10, D130).
    # Sent with the text, so the live screen can say it from the start.
    estimated_seconds = timing.estimate(plan)
    emit('intake', characters=got['characters'], text=got['normalized'],
         sections=[{'path': u['path'], 'heading': u.get('heading') or '',
                    'char_start': u['char_start'], 'char_end': u['char_end']}
                   for u in got['units']],
         estimated_seconds=estimated_seconds)

    if budget_cents is not None and quote['quoted_cents'] > budget_cents:
        return {'state': 'over_budget', 'quote': quote,
                'budget_cents': budget_cents, 'sections': len(sections)}

    report = pipeline.run(context, the_model, on_event=from_pipeline, done=done,
                          on_unit=on_unit)
    emit('phase', phase='checks')
    claims = anchor(claims_from(report), sections, index_version,
                    measure=got['normalized'])
    claims = apply_writing(claims, report, register)
    searches = absence_searches(report)
    for claim in claims:
        if claim['claim_id'] in searches:
            claim['coverage_search'] = searches[claim['claim_id']]
    raised = list(claims)
    review = pipeline.skeptic_review(pipeline.findings_from(report), report, context)
    moved = moved_to_bigger_picture(claims, review)
    claims, dropped, set_aside = apply_skeptic(claims, review)
    # Substep 6.10.5: a claim the search displaced is dropped and recorded with
    # what displaced it; the rest carry their coverage record into gate 9.
    claims, displaced, coverage, authorities = current_law.attach(
        claims, report, got['subject_hash'], register)
    # The whole measure is a section as far as the gates are concerned, so a
    # quote from a step that does not fan out can be checked like any other.
    for_gates = dict(sections)
    for_gates[pipeline.MEASURE_UNIT] = got['normalized']
    # Specific inquiry's answers are claims too, held to the pages the step
    # actually read (substep 6.8), and so is every conflict of interest (D121).
    # Each is held to the pages its own call read.
    calls = research_calls(report)
    every_page, about, searched = merged_calls(calls)
    documents, _, _ = documents_from(report)
    answers, inquiries = inquiries_from(report, documents)
    # Facts findings asked for (D127): shown as answers under the finding, and
    # carried by the finding itself so gate 3 holds it to them.
    fact_answers, fact_inquiries, fact_counts = facts.answers_from(report)
    claims = facts.attach(claims, report)
    # A finding the skeptic held for an outside fact, kept only if research
    # bore the fact out (D139).
    claims, held_record = settle_held(claims, report, review)
    # Statements of law, checked against the official text (D127). A finding
    # the checked law shows to be wrong is dropped and recorded, like one
    # current law displaced; research answers get gate 7's separate check.
    claims, shown_wrong, law_authorities, law_summary = law_check.attach(
        claims, answers, report)
    # Research answers that say no law anywhere supplies something were searched
    # by P10 too (D130): attach what it found, as for findings.
    answers, answers_displaced, more_coverage, more_authorities = current_law.attach(
        answers, report, got['subject_hash'], register)
    for answer in answers:
        if answer.get('substance') and answer['substance'] != answer.get('detail'):
            answer['detail'] = answer['substance']
            answer['strings'] = [s if s[0] != 'detail' else ('detail', answer['detail'],
                                                               s[2], s[3])
                                 for s in answer['strings']]
    for gone in answers_displaced:
        fid = gone['claim_id'].split('#', 1)[0]
        if fid in inquiries:
            inquiries[fid]['open'].append(
                '%s: not shown, because current law already covers it (%s).'
                % (gone.get('title') or 'An answer',
                   ', '.join(p['citation'] for p in gone.get('displaced_by') or [])))
    # Each bigger-picture row is a claim too; a partly or untouched one waits
    # on the same search (substep 6.10.6).
    every_row = bigger_claims(report, pipeline.scope_rows(
        pipeline.findings_from(report), report, context))
    rows, rows_displaced, row_coverage, row_authorities = current_law.attach(
        every_row, report, got['subject_hash'], register)
    coverage = dict(coverage, **more_coverage)
    coverage.update(row_coverage)
    authorities = dict(authorities, **more_authorities)
    authorities.update(row_authorities)
    answers = answers + fact_answers
    for fid, inquiry in fact_inquiries.items():
        inquiries.setdefault(fid, inquiry)
    authorities = dict(authorities, **law_authorities)
    stated = stakeholder_claims(report)
    cues, cues_refused = cue_claims(report, index_version)
    conflicts, conflict_outcome = conflict_claims(report, got['normalized'])
    label_conflicts(conflicts, dict((c, v['documents']) for c, v in calls.items()))
    gate_input = {'text': got['normalized'], 'sections': for_gates,
                               # Two kinds of stored authority, both {sha256: text}: pages
                               # the research read in full (6.8) and the current-law
                               # provisions the absence search quoted (6.10).
                               'authorities': dict(authorities_from(documents), **authorities),
                               'documents': every_page, 'searched': sorted(searched),
                               'documents_by_call': dict(
                                   (c, v['documents']) for c, v in calls.items()),
                               'searched_by_call': dict(
                                   (c, sorted(v['searched'])) for c, v in calls.items()),
                               'coverage': coverage,
                               'claims': claims + answers + conflicts + stated + rows + cues,
                               'run_strings': []}
    verdict = gates.run_gates(gate_input)
    # D146 (audit items A3 and B5): one follow-up call for a finding withheld
    # only for a missing passage, record or scope, then every gate again.
    verdict, recovered = recovery.recover(gate_input, verdict, context, the_model, sections,
                                          index_version, got['normalized'], anchor)
    conflict_ids = set(c['claim_id'] for c in conflicts) | set(
        c['claim_id'] for c in stated) | set(r['claim_id'] for r in rows) | set(
        c['claim_id'] for c in cues)

    # A finding the writing step held is not shown (D102; P11's prompt: "Anything
    # in held is not shown to a reader"). It was marked and then shown anyway,
    # with a title and no prose, until D105's background writing needed "held
    # in one register is held in both" to mean something.
    held = dict((c['claim_id'], c['held_by_writing']) for c in claims
                if c.get('held_by_writing'))
    # A finding the writer held is shown in the analyst's words (D137), and the
    # reason stays on record in `held_by_writing`.
    shown = [c for c in claims if c['claim_id'] in set(verdict['shown'])]
    # Duplicates across the lenses folded into one, ranked on one scale (D137).
    shown, consolidated = consolidate(shown, report)
    shown, merged_into = merge_plain_review(
        shown, section_starts(got['normalized'], got['units']))
    merged_into = dict(merged_into, **consolidated)
    families_for(shown)
    for claim in shown:
        if claim['claim_id'] in inquiries:
            claim['inquiry'] = shown_inquiry(
                inquiries[claim['claim_id']],
                [a for a in answers if a['finding_id'] == claim['claim_id']],
                verdict['withheld'], about)
    conflicts_part, conflicts_withheld = shown_conflicts(
        conflicts, verdict, conflict_outcome, about, shown,
        section_starts(got['normalized'], got['units']))
    parts = parts_from(report)
    parts['conflicts'] = conflicts_part
    p09 = _output(next((e.get('results') for e in report
                        if e['step'] == STAKEHOLDER_STEP), None))
    parts['stakeholders'], stated_withheld = shown_stakeholders(
        p09.get('stakeholders') or [], stated, verdict['withheld'], about)
    parts['bigger_picture'], rows_withheld = shown_bigger_picture(
        p09.get('bigger') or {}, rows, rows_displaced, verdict['withheld'], coverage, every_row)
    emit('part', part='bigger_picture', data=parts['bigger_picture'])
    # D142 (audit item A4): cues, under their own heading, with no severity.
    parts['cues'] = shown_cues(cues, verdict['shown'])
    cues_withheld = dict((c['claim_id'], verdict['withheld'][c['claim_id']]) for c in cues
                         if c['claim_id'] in verdict['withheld'])
    cues_withheld.update(cues_refused)
    spent = getattr(the_model, 'spent', lambda: 0)()
    settled = credits.settle(quote['quoted_cents'],
                             credits.dollars_to_cents(spent),
                             shown_claims=len(shown))
    return {'state': 'done',
            'register': register,
            'subject_hash': got['subject_hash'],
            'sections': len(sections),
            # The measure itself, so a finished analysis can be read with its
            # text around the findings without the live stream (D104).
            'text': got['normalized'],
            'section_spans': [{'path': u['path'], 'heading': u.get('heading') or '',
                               'char_start': u['char_start'], 'char_end': u['char_end']}
                              for u in got['units']],
            'quote': quote,
            'estimated_seconds': estimated_seconds,
            'findings': shown,
            'withheld': dict((k, v) for k, v in verdict['withheld'].items()
                             if k not in conflict_ids),
            # {claim id: why} for findings the writing step could not write to
            # the style guide; D105 adds those it could not write in the other
            # register (api/library.py).
            'held_by_writing': held,
            'dropped_by_skeptic': dropped,
            # D134: what the skeptic set aside, with its case, so it can be checked.
            'set_aside_by_skeptic': set_aside,
            # What the skeptic was sent, in what order, from which seed, and
            # whether it gave the same verdicts on the sample sent twice.
            'skeptic': {'seed': review['seed'], 'order': review['order'],
                        'repeat': review['repeat'],
                        'agreement': review['agreement'],
                        'not_accepted': review['not_accepted'],
                        'unknown_ids': review['unknown_ids']},
            # The plain review and the pipeline, each on its own (M1 step 5.3).
            'by_source': by_source(raised, dropped, verdict['withheld'],
                                   merged_into,
                                   [d['claim_id'] for d in displaced + shown_wrong],
                                   [m['claim_id'] for m in moved],
                                   [h['claim_id'] for h in held_record
                                    if h['outcome'] == 'contradicted']),
            # D139: quick or deep research, as the reader chose.
            'research_depth': research,
            # D139: what the skeptic found accurate but outside the measure's
            # deliberate reach, shown as bigger-picture rows instead of dropped.
            'moved_to_bigger_picture': moved,
            # D139: each finding the skeptic held for a fact about the world,
            # the question research was given, and what research decided.
            'held_for_research': held_record,
            'gate_failures': [f for f in verdict['failures']
                              if f['claim_id'] not in conflict_ids],
            # Each conflict of interest that did not pass the gates, with the
            # gates and the reasons. A record, never shown: a tie that cannot be
            # sourced is left out (D121), so the library leaves this out too.
            'conflicts_withheld': conflicts_withheld,
            'absence_searches': searches,
            # Which checks ran, and what classification judged about them.
            'checks_applied': checks_applied(report),
            # How many web searches and page reads the research made, in all.
            'research': {'searches': sum(i['searches'] for i in inquiries.values()) +
                         fact_counts['searches'],
                         'fetches': sum(i['fetches'] for i in inquiries.values()) +
                         fact_counts['fetches'],
                         'facts_open': fact_counts['open'],
                         'answers': len(answers),
                         'answers_shown': len([a for a in answers if a['claim_id']
                                               in set(verdict['shown'])])},
            # The same for the conflicts step: what it searched and read, how
            # many conflicts it raised and how many passed (D121).
            'conflicts_research': dict(conflict_outcome['research'],
                                       raised=len(conflicts),
                                       shown=len(conflicts_part['conflicts'])),
            # Substep 6.10: each search of current law, the authority text each
            # quoted passage was found in, and the claims a provision displaced.
            'coverage': coverage,
            'authorities': authorities,
            'displaced_by_current_law': displaced,
            # D127: what the check of statements of law did, and each finding
            # the official text showed to be wrong, with the passage.
            'law_check': law_summary,
            # D137: every limit the run reached.
            'limits_hit': limits_hit(report, context),
            # D129: stated positions of stakeholders that did not pass the gates.
            'stakeholder_positions_withheld': stated_withheld,
            # D130: bigger-picture rows whose claim of absence was not settled.
            'bigger_picture_withheld': rows_withheld,
            # D146: findings asked once again for a missing passage, record or
            # scope, what each supplied, and whether it is now shown.
            'recovered': recovered,
            # D142: cues refused by the cue rules or the gates, with the reason.
            'cues_withheld': cues_withheld,
            'shown_wrong_by_law': shown_wrong,
            'parts': parts,
            # Every possible problem the finding steps raised, shown or not, so
            # the live screen can tell which of its ticks were set aside.
            'leads': [{'id': f['id'], 'path': f['unit'] or 'measure'}
                      for f in pipeline.findings_from(report)],
            'unfinished': pipeline.unfinished(report),
            'actual_cost_usd': spent,
            # Every model call, with its step, unit, seconds, cost, tokens and
            # `at`, seconds from the start of the run, so where the time went
            # can be read from any run, not only one made by tools/live_run.py
            # (D132). Empty for a stand-in model that records nothing.
            'calls': [dict(c, at=round(c['began'] - started, 1)) if 'began' in c else dict(c)
                      for c in (getattr(the_model, 'calls', None)
                                if isinstance(getattr(the_model, 'calls', None), list) else [])
                      if isinstance(c, dict)],
            'settled': settled,
            'seconds': round(time.time() - started, 1)}
