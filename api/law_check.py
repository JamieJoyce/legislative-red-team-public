"""Statements of law: every claim about a law outside the measure, checked against its text.

Roadmap M1 step 8, gates 6 to 8, and the M1 bar that no result contains "a
statement of law without a supporting quoted passage". Built November 19, 2026
(D127), after the first real run showed the gap. A section review finding on the
Epstein Files Transparency Act said of 18 U.S.C. 2256, which the bill cites,
"As best known without checking the current code, that law defines 'child
pornography' and not 'child sexual abuse material.'" It was right, and nothing
had checked it: gates 6 to 8 read only the statements of law a step formally
declares, and a finding step wrote this one into its prose, so it went around
them. The current-law corpus that settles the question was loaded for the run
and was used only to search claims of absence (substep 6.10).

The step, PL ("Statements of law")
----------------------------------
It runs after the skeptic and specific inquiry, beside the current law check,
and before the writing step, so a correction lands before any reader sees the
text. It has two kinds of unit.

**A finding that says something about outside law** (`law_claims`). Found by
form, as claims of absence are (substep 6.10.2): the finding names the laws it
relies on in `outside_law`, or its title or substance cites the United States
Code or the Code of Federal Regulations, or it says it did not check
("without checking", "as best known"). For each:

1. **Look up.** Every citation is resolved to the section in the current-law
   corpus, the official text at a recorded release point. No search, no
   recollection: the section the finding names, or nothing.
2. **Judge.** One call is given the finding and those sections with numbered
   lines. It lists every statement the finding makes about outside law, writes
   each as the text actually has it (corrected where the finding was wrong,
   unhedged where it hedged, never stronger than the text), points at the lines
   that show it, and rewrites the finding's substance to carry those statements.
   A statement about a law it was not given goes in `unchecked`, and is removed
   from the finding if the finding stands without it. It never types the law's
   words: the tool takes them from its own copy, as P10 does.
3. **Check.** A separate call, given only each statement and its passage with
   the text around it, says whether the passage supports it at the same
   strength (gate 7's vocabulary). It is not told what the judge concluded.
4. **Attach.** Each statement becomes a law statement on the claim, with the
   citation, the stored authority's hash, the passage, the corpus record and its
   status, who wrote it and who checked it, so gates 6, 7 and 8 decide. A
   finding that does not stand without an unchecked statement carries that
   statement with no passage, so gate 6 withholds it. A finding the text shows
   to be wrong, confirmed by the checker, is dropped and recorded with the
   passage, as a claim of absence that current law displaced is (6.10.5).

**An executive order or presidential memorandum** (D153). A finding that cites
one ("Executive Order 14110", "E.O. 14110", "EO 14110", "Memorandum of March
13, 2023") gets that document fetched from the Federal Register at run time
(`api/federal_register.py`; never stored, D152) and checked exactly as a cited
section is: the judge sees its full text with numbered lines among the
CANDIDATES, the tool quotes from its own copy, the separate checker judges
support, and gates 6 to 8 decide. An order the Federal Register records as
revoked, superseded or rescinded, in whole or in part, is not current law, and
a memorandum's status cannot be confirmed (D155): neither is given to the
judge, so nothing can rest on it, and the finding carries a label saying why,
naming what revoked the order and when (`revoked_law`).

**A research answer that states the law** (P08, `kind: law`). Specific
inquiry already quotes the official page it read. What it never had was gate
7's separate checker, so every one was withheld. For each such answer the
check call alone runs, on the passage from the page the research fetched.
"""
import json
import re

import model as model_mod
import pipeline

STEP = 'PL'
METHOD = 'law_check'
CHECK_PART = 'check'
JUDGE_PROMPT = 'PL.txt'
CHECK_PROMPT = 'PL_check.txt'
RESTATE_PROMPT = 'PL_restate.txt'
RESTATE_PART = 'restate'

# Who the gates are told wrote and checked a statement. Different by design:
# gate 7 refuses a statement its writer checked.
WRITER = 'PL'
CHECKER = 'PL/check'

# For the quote: a finding is up to two calls (judge, check), and two more when a
# statement overreaches and is restated and checked again (D134); an answer is one.
CALLS_PER_CLAIM = 2

# For the quote, until a run measures it: the share of findings that state
# outside law. Claude's assumption, on the high side, as estimates are (D83).
ASSUMED_SHARE = 0.25

# A unit for a research answer is its claim id, which carries this marker.
ANSWER_MARK = '#inq'

# Citations, by form. The section token keeps letters and hyphens (552a,
# 1320a-7b) and stops before a subsection's parenthesis.
USC = re.compile(r'\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?\s*(?:A\.?\s*)?(?:§+\s*)?'
                 r'(\d+[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)')
USC_WORDS = re.compile(r'\bsection\s+(\d+[A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)(?:\([^)]*\))*\s+'
                       r'of\s+title\s+(\d{1,2})\b', re.I)
# A public law, and a section of one: "Public Law 116-283", "Pub. L. 116\u2013283,
# sec. 6305", "section 6305 of Public Law 116-283" (D130). The Statutes at Large
# in the corpus are cited the same way.
PUBLIC_LAW = r'(?:Public\s+Law|Pub\.\s?L\.|P\.\s?L\.)\s*(\d{1,3})\s*[-\u2013\u2014]\s*(\d{1,4})'
PL_SECTION = re.compile(PUBLIC_LAW + r'(?:,?\s*(?:\u00a7+|sec\.|section)\s*(\d+[A-Za-z]*))?', re.I)
PL_WORDS = re.compile(r'\bsection\s+(\d+[A-Za-z]*)(?:\([^)]*\))*\s+of\s+' + PUBLIC_LAW, re.I)
CFR = re.compile(r'\b(\d{1,2})\s*C\.?\s?F\.?\s?R\.?\s*(?:§+\s*)?(\d+\.\d+[A-Za-z0-9]*'
                 r'(?:-[A-Za-z0-9]+)*)')

# A finding that says it did not check what it says about the law.
UNCHECKED = re.compile(r'without checking|as best (?:i |we )?know|as best known|'
                       r'as far as (?:is )?known|from memory|if memory serves|'
                       r'not checked against the current', re.I)

VERDICTS = ('supports', 'contradicts', 'does_not_address', 'more_hedged')


# ------------------------------------------------------------- citations

def citations_in(text):
    """Every U.S. Code and CFR section a piece of text cites, in the corpus's form."""
    found = []
    for title, section in USC.findall(text or ''):
        found.append('%s U.S.C. %s' % (int(title), section))
    for section, title in USC_WORDS.findall(text or ''):
        found.append('%s U.S.C. %s' % (int(title), section))
    for title, section in CFR.findall(text or ''):
        found.append('%s CFR %s' % (int(title), section))
    worded = set()
    for section, congress, number in PL_WORDS.findall(text or ''):
        worded.add((congress, number))
        found.append('Pub. L. %d-%d, sec. %s' % (int(congress), int(number), section))
    for congress, number, section in PL_SECTION.findall(text or ''):
        if section:
            found.append('Pub. L. %d-%d, sec. %s' % (int(congress), int(number), section))
        elif (congress, number) not in worded:
            found.append('Pub. L. %d-%d' % (int(congress), int(number)))
    out = []
    for citation in found:
        if citation not in out:
            out.append(citation)
    return out


def finding_citations(finding):
    """What a finding cites: its own list of outside law, then its words."""
    named = finding.get('outside_law') or []
    if isinstance(named, str):
        named = [named]
    text = ' '.join([str(n) for n in named if n] +
                    [str(finding.get(k) or '') for k in ('title', 'substance')])
    return citations_in(text)


def fr_citations(finding):
    """The executive orders and memoranda a finding names (D153), in one form."""
    import federal_register
    named = finding.get('outside_law') or []
    if isinstance(named, str):
        named = [named]
    text = ' '.join([str(n) for n in named if n] +
                    [str(finding.get(k) or '') for k in ('title', 'substance')])
    return federal_register.citations_in(text)


def needs_check(finding):
    """Whether a finding makes a statement about outside law, judged by its form."""
    if finding_citations(finding) or fr_citations(finding):
        return True
    named = finding.get('outside_law')
    if named and (named if isinstance(named, list) else [named]):
        return True
    text = ' '.join(str(finding.get(k) or '') for k in ('title', 'substance'))
    return bool(UNCHECKED.search(text))


def resolve(corpus, citations):
    """Each citation as a corpus section in force, or the reason it is not one.

    Returns (sections, unresolved). A range ("2252-2252A") that is not itself a
    section is tried as its two ends.
    """
    sections, unresolved, seen = [], [], set()

    def take(citation):
        row = corpus.get(citation) if corpus is not None else None
        if not row:
            return False
        if citation in seen:
            return True
        seen.add(citation)
        if row.get('status'):
            unresolved.append({'citation': citation,
                               'why': 'the corpus has it as %s, so it is not current law'
                               % row['status']})
            return True
        sections.append(row)
        return True

    for citation in citations:
        if corpus is None:
            unresolved.append({'citation': citation, 'why': 'no current-law corpus was loaded'})
            continue
        if take(citation):
            continue
        if citation.startswith('Pub. L.') and ', sec. ' not in citation:
            unresolved.append({'citation': citation,
                               'why': 'it cites a whole public law, and the corpus holds the '
                                      'Statutes at Large section by section'})
            continue
        if citation.startswith('Pub. L.') and ', sec. ' in citation:
            # An omnibus law numbers sections within divisions; a citation that
            # names no division is the one section of that number, if only one.
            law, section = citation.split(', sec. ', 1)
            rows = corpus._db().execute(
                'SELECT citation FROM sections WHERE citation LIKE ?',
                ('%s, div. %%, sec. %s' % (law, section),)).fetchall()
            if len(rows) == 1 and take(rows[0][0]):
                continue
        head, _, section = citation.rpartition(' ')
        ends = section.split('-')
        if len(ends) == 2 and all(ends) and all(take('%s %s' % (head, e)) for e in ends):
            continue
        unresolved.append({'citation': citation,
                           'why': 'no section with this citation is in the corpus'})
    return sections, unresolved


# ------------------------------------- the law a measure cites, for P05 (D130)

# How much current law interaction and interpretation is shown: the sections the
# measure amends first, then those it cites, each cut to its first characters,
# within a total. Enough for the sections a bill turns on; a bill citing a
# hundred sections is told which were left out.
# D137: sections are given whole. Until then each was cut at 6,000 characters,
# so 5 U.S.C. 552 (50,808 characters), which the Epstein Files Act turns on,
# reached the model without its list of exemptions. A total stays, high, as a
# safety limit for a measure citing a great many long sections, and whatever it
# leaves out is named in the block and recorded as a limit hit.
CURRENT_LAW_SECTIONS = 200
CURRENT_LAW_SECTION_CHARS = None
CURRENT_LAW_TOTAL_CHARS = 400000


def measure_citations(context):
    """What the measure amends (from classification, P01) and then what it cites."""
    classification = (context.get('carry') or {}).get('classification') or {}
    amends = classification.get('amends') if isinstance(classification, dict) else []
    named = ' '.join(str(a) for a in (amends or []) if isinstance(a, str))
    out = []
    for citation in citations_in(named) + citations_in(context.get('measure') or ''):
        if citation not in out:
            out.append(citation)
    return out


def current_law_left_out(context):
    """The cited sections the CURRENT LAW block leaves out for length, for the record (D137)."""
    corpus = context.get('corpus')
    if corpus is None:
        return []
    sections, _ = resolve(corpus, measure_citations(context))
    used, left = 0, []
    for n, row in enumerate(sections):
        if n >= CURRENT_LAW_SECTIONS or used + len(row['text']) > CURRENT_LAW_TOTAL_CHARS:
            left.append(row['citation'])
            continue
        used += len(row['text'])
    return left


def current_law_block(context):
    """The CURRENT LAW block P05 reads: each section's official text, or why there is none."""
    corpus = context.get('corpus')
    citations = measure_citations(context)
    if corpus is None:
        return ('CURRENT LAW: none. The current-law corpus is not loaded for this run, so '
                'do not assume what any law outside the measure says.')
    if not citations:
        return ('CURRENT LAW: none. The measure cites no section of the U.S. Code or the '
                'CFR that the tool could read.')
    sections, unresolved = resolve(corpus, citations)
    shown, used, left = [], 0, []
    for row in sections:
        text = row['text']
        if len(shown) >= CURRENT_LAW_SECTIONS or used + len(text) > CURRENT_LAW_TOTAL_CHARS:
            left.append(row['citation'])
            continue
        cut = text if CURRENT_LAW_SECTION_CHARS is None else text[:CURRENT_LAW_SECTION_CHARS]
        used += len(cut)
        shown.append('%s, %s (%s)\n%s%s' % (
            row['citation'], row.get('heading') or '', corpus.source_version(row['source']),
            cut, '\n[the rest of this section is not shown]' if len(cut) < len(text) else ''))
    parts = ['CURRENT LAW, the official text of the sections this measure cites or amends:']
    parts.extend(shown or ['(none of them is in the corpus)'])
    if left:
        parts.append('Also cited, not shown for length: %s.' % ', '.join(left))
    if unresolved:
        parts.append('Cited and not available, so do not assume what they say: %s.'
                     % ', '.join(u['citation'] for u in unresolved))
    return '\n\n'.join(parts)


# ------------------------------------------------------------- the carry

def claims_for(survived, report):
    """{unit: what PL works on}, for the findings and research answers that state law.

    Called by `pipeline.carry_forward` once the skeptic has run. Research answers
    appear once specific inquiry has, which PL waits for.
    """
    out = {}
    for finding in survived:
        if not needs_check(finding):
            continue
        out[finding['id']] = {'kind': 'finding', 'id': finding['id'],
                              'title': finding.get('title') or '',
                              'substance': finding.get('substance') or '',
                              'citations': finding_citations(finding),
                              'fr_citations': fr_citations(finding)}
    if any(e['step'] == 'P08' and e.get('results') for e in report):
        import analyse
        documents, _, _ = analyse.documents_from(report)
        answers, _ = analyse.inquiries_from(report, documents)
        for answer in answers:
            statements = []
            for law in answer.get('law_statements') or []:
                page = documents.get(analyse.same_page(law.get('url')), '')
                passage = law.get('quoted_passage') or ''
                statements.append({'statement': law.get('statement') or '',
                                   'citation': law.get('citation') or '',
                                   'passage': passage,
                                   'around': around(page, passage) if page else passage})
            if statements:
                out[answer['claim_id']] = {'kind': 'answer', 'id': answer['claim_id'],
                                           'statements': statements}
                for item in statements:
                    item['record_citations'] = citations_in(
                        '%s %s %s' % (item['citation'], item['statement'], item['passage']))
    return out


# ------------------------------------------------------------- the calls

def around(text, passage, chars=1200):
    at = (text or '').find(passage or '')
    if at < 0 or not passage:
        return passage or ''
    start = max(0, at - chars // 2)
    end = min(len(text), at + len(passage) + chars // 2)
    return text[start:end]


def load(name):
    import os
    with open(os.path.join(pipeline.PROMPTS_DIR, name), encoding='utf-8') as handle:
        return pipeline.strip_comments(handle.read())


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


def judge_prompt(claim, candidates):
    import current_law
    finding = {'title': claim.get('title') or '', 'substance': claim.get('substance') or ''}
    if candidates:
        words = {'subject': [w for w in re.findall(r'[a-z]{4,}',
                                                    finding['substance'].lower())][:40]}
        block = current_law.candidates_block(candidates, words)
    else:
        block = ('CANDIDATES: none. No law this finding cites was found in the current-law '
                 'corpus, so every statement it makes about outside law is unchecked.')
    return '%s\n\n%s\n\nFINDING:\n%s\n\n%s' % (
        pipeline.house_rules(), load(JUDGE_PROMPT),
        json.dumps(finding, ensure_ascii=False, indent=1, sort_keys=True), block)


def check_prompt(statements):
    shown = []
    for n, item in enumerate(statements, 1):
        shown.append('S%d  %s\nSTATEMENT: %s\nPASSAGE:\n%s\nTEXT AROUND IT:\n%s'
                     % (n, item.get('citation') or '', item.get('statement') or '',
                        item.get('passage') or '', item.get('around') or ''))
    return '%s\n\nSTATEMENTS:\n%s' % (load(CHECK_PROMPT), '\n\n'.join(shown))


def restate_prompt(statements, substance):
    shown = []
    for n, item in enumerate(statements, 1):
        shown.append('S%d  %s\nSTATEMENT: %s\nREVIEWER: %s\nPASSAGE:\n%s\nTEXT AROUND IT:\n%s'
                     % (n, item.get('citation') or '', item.get('statement') or '',
                        item.get('checker_why') or '', item.get('quoted_passage') or '',
                        item.get('around') or ''))
    return '%s\n\n%s\n\nFINDING:\n%s\n\nSTATEMENTS:\n%s' % (
        pipeline.house_rules(), load(RESTATE_PROMPT), substance, '\n\n'.join(shown))


def verdicts_from(check, count):
    """[(verdict or None, why)] for S1..Sn, from the checker's reply."""
    by_label = {}
    for item in (check or {}).get('checks') or []:
        if isinstance(item, dict):
            by_label[str(item.get('statement') or '').strip()] = item
    out = []
    for n in range(1, count + 1):
        item = by_label.get('S%d' % n) or {}
        verdict = item.get('verdict')
        out.append((verdict if verdict in VERDICTS else None, str(item.get('why') or '')))
    return out


def run_unit(unit, context, the_model, routing=None):
    """PL on one unit. Never raises; returns a unit result."""
    carried = ((context.get('carry') or {}).get(pipeline.CONTEXT_FOR[STEP]) or {}).get(unit)
    if not carried:
        return {'step': STEP, 'unit': unit, 'status': 'no_context',
                'problem': 'no statement of law carried for %s' % unit}
    if carried.get('kind') == 'answer':
        return run_answer(unit, carried, the_model, context.get('corpus'))
    return run_finding(unit, carried, context, the_model)


def corpus_record(corpus, citations, passage):
    """The corpus section in force whose text holds the passage, as gate 8 names it, or None.

    A research answer read the law on an official page, and gate 6 finds its
    passage there. Gate 8 also asks that it rest on a record labelled current:
    the same passage found in the corpus's copy of a section in force is that.
    """
    if corpus is None:
        return None
    wanted = ' '.join((passage or '').split())
    if not wanted:
        return None
    sections, _ = resolve(corpus, citations or [])
    for row in sections:
        if wanted in ' '.join((row.get('text') or '').split()):
            return {'rec_id': 'corpus:%s' % row['citation'], 'record_status': 'current',
                    'source_version': corpus.source_version(row['source'])}
    return None


def run_answer(unit, carried, the_model, corpus=None):
    statements = carried.get('statements') or []
    check, failed = call(the_model, unit, CHECK_PART, check_prompt(statements))
    if failed:
        return failed
    checks = []
    for item, (verdict, why) in zip(statements, verdicts_from(check, len(statements))):
        record = corpus_record(corpus, item.get('record_citations'), item.get('passage'))
        checks.append(dict({'statement': item['statement'], 'citation': item['citation'],
                            'checker_verdict': verdict, 'checker_why': why},
                           **(record or {})))
    return {'step': STEP, 'unit': unit, 'status': 'complete',
            'output': {'method': METHOD, 'kind': 'answer', 'checks': checks, 'check': check}}


def fetch_documents(client, citations):
    """Each cited executive order or memorandum read now, or the reason it is not one (D153).

    Returns (documents read in full and in force, unresolved, not current,
    looked up). A document that is not current law (an order revoked,
    superseded or rescinded, in whole or in part, or any memorandum, D153 and
    D155) is never read for the judge: it cannot support a statement of current
    law. Each lookup is recorded, found or not.
    """
    import federal_register
    read, unresolved, not_current, looked = [], [], [], []
    for citation in citations or []:
        if client is None:
            unresolved.append({'citation': citation,
                               'why': 'the Federal Register was not searched in this run'})
            continue
        try:
            found = client.lookup(citation)
        except federal_register.Unavailable as problem:
            unresolved.append({'citation': citation, 'why': problem.message})
            continue
        if not found:
            unresolved.append({'citation': citation,
                               'why': 'the Federal Register has no %s'
                                      % ('executive order of this number'
                                         if citation.startswith('Executive Order')
                                         else 'presidential memorandum signed on this date')})
            continue
        for document in found:
            if not federal_register.carries_weight(document):
                summary = federal_register.summary(document)
                looked.append(summary)
                not_current.append(summary)
                unresolved.append({'citation': document['citation_name'],
                                   'why': document['status_label'], 'not_current': True})
                continue
            try:
                document = client.read(document)
            except federal_register.Unavailable as problem:
                looked.append(federal_register.summary(document))
                unresolved.append({'citation': document['citation_name'], 'why': problem.message})
                continue
            looked.append(federal_register.summary(document))
            read.append(document)
    return read, unresolved, not_current, looked


def run_finding(unit, carried, context, the_model):
    import current_law
    import federal_register
    corpus = context.get('corpus')
    sections, unresolved = resolve(corpus, carried.get('citations') or [])
    candidates = []
    for n, row in enumerate(sections, 1):
        candidates.append(dict(row, label='C%d' % n,
                               source_name=current_law.SOURCE_NAMES.get(row['source'],
                                                                        row['source']),
                               source_version=corpus.source_version(row['source']),
                               rec_id='corpus:%s' % row['citation']))
    documents, fr_unresolved, not_current, fr_looked = fetch_documents(
        context.get('federal_register'), carried.get('fr_citations') or [])
    unresolved = unresolved + fr_unresolved
    for document in documents:
        candidate = federal_register.as_candidate(document, 'C%d' % (len(candidates) + 1))
        candidate['rec_id'] = 'federal-register:%s (FR Doc. %s)' % (
            candidate['citation'], candidate.get('document_number') or '')
        candidates.append(candidate)
    judge, failed = call(the_model, unit, '', judge_prompt(carried, candidates))
    if failed:
        return failed
    by_label = dict((c['label'], c) for c in candidates)

    statements, refused = [], []
    for item in judge.get('statements') or []:
        if not isinstance(item, dict) or not str(item.get('statement') or '').strip():
            continue
        label = str(item.get('candidate') or '').strip()
        said = str(item.get('statement') or '').strip()
        if label not in by_label:
            refused.append({'statement': said, 'why': 'names %r, which is not a section the '
                            'tool looked up, so it rests on recollection' % (label or None)})
            continue
        candidate = by_label[label]
        passage, why = current_law.quote_from(candidate, item.get('lines'),
                                              item.get('phrase') or '')
        if passage is None:
            refused.append({'statement': said, 'why': why})
            continue
        statements.append({'statement': said, 'citation': candidate['citation'],
                           'candidate': label,
                           'authority_sha256': candidate['sha256'],
                           'quoted_passage': passage,
                           'around': current_law.around(candidate['text'], passage),
                           'rec_id': candidate['rec_id'],
                           'record_status': 'current',
                           'url': candidate['url'],
                           'source_version': candidate['source_version'],
                           'undermines': item.get('undermines') is True})

    check = None
    if statements:
        check, failed = call(the_model, unit, CHECK_PART, check_prompt(
            [dict(s, passage=s['quoted_passage']) for s in statements]))
        if failed:
            return failed
        for statement, (verdict, why) in zip(statements, verdicts_from(check, len(statements))):
            statement['checker_verdict'] = verdict
            statement['checker_why'] = why

    # A statement the law supports only more weakly is restated at the law's own
    # strength and checked again, once (D134). Before, the whole finding was
    # withheld for it. One the law contradicts or does not address is not
    # restated: that is the finding being wrong, and the gates hold it.
    rewritten = str(judge.get('rewritten') or '').strip()
    restate = None
    over = [s for s in statements if s.get('checker_verdict') == 'more_hedged']
    if over:
        restate, failed = call(the_model, unit, RESTATE_PART, restate_prompt(
            over, rewritten or carried.get('substance') or ''))
        if failed:
            return failed
        restated = dict((str(item.get('label') or ''), str(item.get('statement') or '').strip())
                        for item in (restate or {}).get('statements') or []
                        if isinstance(item, dict))
        redone = []
        for n, statement in enumerate(over, 1):
            if restated.get('S%d' % n):
                statement['statement_as_written'] = statement['statement']
                statement['statement'] = restated['S%d' % n]
                redone.append(statement)
        if redone:
            check2, failed = call(the_model, unit, CHECK_PART + '2', check_prompt(
                [dict(s, passage=s['quoted_passage']) for s in redone]))
            if failed:
                return failed
            for statement, (verdict, why) in zip(redone, verdicts_from(check2, len(redone))):
                statement['checker_verdict'] = verdict
                statement['checker_why'] = why
                statement['restated'] = True
            if str((restate or {}).get('rewritten') or '').strip():
                rewritten = str(restate['rewritten']).strip()
        if (restate or {}).get('finding_still_holds') is False:
            for statement in over:
                statement['undermines'] = True

    unchecked = [str(u).strip() for u in (judge.get('unchecked') or [])
                 if str(u).strip()] + [r['statement'] for r in refused]
    authorities = dict((s['authority_sha256'], by_label[s['candidate']]['text'])
                       for s in statements)
    output = {'method': METHOD, 'kind': 'finding',
              'citations': carried.get('citations') or [],
              'looked_up': [c['citation'] for c in candidates],
              'unresolved': unresolved,
              'fr_citations': carried.get('fr_citations') or [],
              'federal_register': fr_looked, 'not_current': not_current,
              'statements': [dict((k, v) for k, v in s.items() if k != 'around')
                             for s in statements],
              'unchecked': unchecked, 'refused': refused,
              'depends_on_unchecked': judge.get('depends_on_unchecked') is True,
              'rewritten': rewritten,
              'authorities': authorities, 'judge': judge, 'check': check,
              'restate': restate}
    return {'step': STEP, 'unit': unit, 'status': 'complete', 'output': output}


# ------------------------------------------------------ what the claim becomes

def outputs_from(report):
    """{unit: PL output} for every unit that completed."""
    out = {}
    for entry in report:
        if entry.get('step') != STEP:
            continue
        for result in entry.get('results') or []:
            output = result.get('output') or {}
            if result.get('status') == 'complete' and output.get('method') == METHOD:
                out[result['unit']] = output
    return out


def undermined(output):
    """Whether the law, as the checker confirmed it, shows the finding is wrong."""
    return any(s.get('undermines') and s.get('checker_verdict') == 'supports'
               for s in output.get('statements') or [])


def revise_written_input(written_input, report):
    """What the writing step is given, after the check: the rewrite, and no undermined finding."""
    outputs = outputs_from(report)
    if not outputs:
        return written_input
    revised = []
    for item in written_input:
        output = outputs.get(item.get('id'))
        if output and output.get('kind') == 'finding':
            if undermined(output):
                continue
            if output.get('rewritten'):
                item = dict(item, substance=output['rewritten'])
        revised.append(item)
    return revised


def law_statements(output):
    """A finding's PL output as the law statements gates 6 to 8 read."""
    out = []
    for s in output.get('statements') or []:
        out.append({'statement': s['statement'], 'citation': s['citation'],
                    'authority_sha256': s['authority_sha256'],
                    'quoted_passage': s['quoted_passage'],
                    'rec_id': s['rec_id'], 'record_status': s['record_status'],
                    'written_by': WRITER, 'checked_by': CHECKER,
                    'checker_verdict': s.get('checker_verdict'),
                    'checker_why': s.get('checker_why') or '',
                    'source_version': s.get('source_version') or '',
                    'law_url': s.get('url') or ''})
    # D143 (audit item B3): a finding that rests on a statement of law the tool
    # could not check is no longer withheld through gate 6. It is shown, labeled
    # as resting on an unchecked reading of law (`unchecked_law`, set by `attach`).
    # The project lead: "Yes, show the finding".
    return out


def unchecked_law(output):
    """The statements of law a finding rests on that the tool could not check (D143)."""
    if not output.get('depends_on_unchecked'):
        return []
    return [str(s) for s in (output.get('unchecked') or [])
            if str(s).strip()] or ['a statement of law the tool could not check']


def revoked_law(output):
    """The labels of the documents a finding cites that are not current law (D153, D155).

    Each names what revoked, superseded or rescinded the order and when, or
    says a memorandum's status cannot be confirmed.
    """
    return [str(r.get('status_label')) for r in output.get('not_current') or []
            if r.get('status_label')]


def attach(claims, answers, report):
    """Put PL's results on the claims. Returns (claims kept, undermined, authorities, summary).

    A finding PL rewrote carries the rewrite as its substance; one the checked
    law shows to be wrong leaves the list and is returned with the passage. A
    research answer's statements of law carry the checker's verdict.
    """
    outputs = outputs_from(report)
    kept, gone, authorities = [], [], {}
    summary = {'findings_checked': 0, 'statements': 0, 'confirmed': 0,
               'rewritten': 0, 'unresolved': 0, 'answers_checked': 0}
    for claim in claims:
        output = outputs.get(claim.get('claim_id'))
        if not output or output.get('kind') != 'finding':
            kept.append(claim)
            continue
        summary['findings_checked'] += 1
        summary['statements'] += len(output.get('statements') or [])
        summary['confirmed'] += len([s for s in output.get('statements') or []
                                     if s.get('checker_verdict') == 'supports'])
        summary['unresolved'] += len(output.get('unresolved') or [])
        authorities.update(output.get('authorities') or {})
        if undermined(output):
            gone.append({'claim_id': claim['claim_id'], 'title': claim.get('title'),
                         'shown_wrong_by': [{'citation': s['citation'],
                                             'statement': s['statement'],
                                             'quoted_passage': s['quoted_passage'],
                                             'source_version': s.get('source_version'),
                                             'url': s.get('url')}
                                            for s in output['statements']
                                            if s.get('undermines')]})
            continue
        claim = dict(claim, law_statements=list(claim.get('law_statements') or []) +
                     law_statements(output))
        if output.get('rewritten'):
            claim['substance'] = output['rewritten']
            summary['rewritten'] += 1
        # D153, D155: an order or memorandum the finding cites that is not
        # current law is shown, named with the reason: what revoked it and
        # when, or that a memorandum's status cannot be confirmed. The label
        # goes where the reader is shown law the tool could not check, beside
        # any unchecked statement, whether or not the finding rests on it.
        revoked = revoked_law(output)
        if revoked:
            claim['revoked_law'] = revoked
        if unchecked_law(output) or revoked:
            claim['unchecked_law'] = unchecked_law(output) + revoked
        claim['law_check'] = {'looked_up': output.get('looked_up') or [],
                              'unresolved': output.get('unresolved') or [],
                              'federal_register': output.get('federal_register') or []}
        kept.append(claim)
    for answer in answers:
        output = outputs.get(answer.get('claim_id'))
        if not output or output.get('kind') != 'answer':
            continue
        summary['answers_checked'] += 1
        checks = output.get('checks') or []
        for law, check in zip(answer.get('law_statements') or [], checks):
            law['checked_by'] = CHECKER
            law['checker_verdict'] = check.get('checker_verdict')
            law['checker_why'] = check.get('checker_why') or ''
            if check.get('rec_id'):
                law['rec_id'] = check['rec_id']
                law['record_status'] = check.get('record_status')
    return kept, gone, authorities, summary
