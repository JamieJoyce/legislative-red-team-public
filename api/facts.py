"""Facts a finding needs: researched, sourced, and written into the finding.

D127, November 19, 2026. On the first real run, a section review finding on the
Epstein Files Transparency Act said "Epstein may have been held more than once"
and stopped there. He was: in 2008 and 2009 in a county jail in Florida on a
state charge, and in 2019 in federal custody in New York, where he died. The
finding could not say so, because section review reads one section of the bill
and nothing else, and the rules rightly forbid a finding to state a fact about
the world without a source. So it hedged, and the project lead asked whether it
was "a little generalized". It was.

What changes. A finding step that needs a fact the text cannot supply now names
it, as a question, in `facts_needed`, and writes the finding without guessing.
After the skeptic, specific inquiry (P08) researches those questions in batches
(`FACT_BATCH` findings to a call, units `facts-01` and on), with the same tools
and the same rule as every research answer: each fact rests on a page fetched in
that call and quotes it word for word. Then:

  * the facts that pass gate 3's test there and then (`checked`) go to the
    writing step with the finding, which uses them to make it specific and adds
    nothing else (api/prompts/P11.txt);
  * the finding carries the same facts as claims about the world, so gate 3
    checks them again on the finished result, against the pages that one call
    read (`research_call`);
  * each fact is also an answer under the finding, with its source, the way a
    critical finding's research is shown, so the reader can see where it came
    from; a fact that did not pass is listed as still open, with the reason.
"""
import json

import pipeline

STEP = 'P08'
PREFIX = 'facts-'
PROMPT = 'P08_facts.txt'
CARRY_KEY = 'fact_questions'
UNITS_KEY = 'fact_units'

# Findings per research call. Each finding asks one to three questions, and a
# call has five searches and five page reads (pipeline.RESEARCH_TOOLS), so four
# findings is about one search and one read per question. Claude's choice,
# listed for the project lead with the other research limits.
FACT_BATCH = 4

# For the quote, until a run measures it: the share of findings that name a
# fact they need. Claude's assumption, on the high side, as estimates are (D83).
ASSUMED_SHARE = 0.3

QUESTION = 'Facts this finding depends on'


def is_fact_unit(unit):
    return str(unit or '').startswith(PREFIX)


def questions_of(finding):
    asked = finding.get('facts_needed') or []
    if isinstance(asked, str):
        asked = [asked]
    return [str(q).strip() for q in asked if str(q).strip()]


def batches(survived):
    """{unit: [finding as the research sees it]} for the findings that named facts."""
    wanted = [f for f in survived if questions_of(f)]
    out = {}
    for start in range(0, len(wanted), FACT_BATCH):
        unit = '%s%02d' % (PREFIX, start // FACT_BATCH + 1)
        out[unit] = [dict({'id': f['id'], 'title': f.get('title') or '',
                           'substance': f.get('substance') or '',
                           'facts_needed': questions_of(f)},
                          # The fact the skeptic held the finding for (D139).
                          **({'held': f['held_for']} if f.get('held_for') else {}))
                     for f in wanted[start:start + FACT_BATCH]]
    return out


def prompt_for(context, unit):
    """The prompt for one batch: house rules, the instructions, the findings, the measure."""
    import os
    carried = ((context.get('carry') or {}).get(CARRY_KEY) or {}).get(unit)
    if not carried:
        raise pipeline.ContextMissing('no facts were asked for in %s' % unit)
    with open(os.path.join(pipeline.PROMPTS_DIR, PROMPT), encoding='utf-8') as handle:
        instructions = pipeline.strip_comments(handle.read())
    browses = pipeline.tools_for(STEP, context) is not None
    return '\n\n'.join([pipeline.house_rules(browses), instructions, pipeline.CACHE_BOUNDARY,
                        'FINDINGS AND THE FACTS EACH NEEDS:\n%s'
                        % json.dumps(carried, ensure_ascii=False, indent=1, sort_keys=True),
                        'MEASURE:\n%s' % (context.get('measure') or '')])


# ----------------------------------------------------- what research returned

def answers_from(report):
    """Every fact research returned, as an inquiry answer claim for the gates.

    Returns (claims, {finding id: inquiry}, research counts). A claim's id is the
    finding's id and `#fact` with a number, and it is held to the pages its own
    batch call read.
    """
    import analyse
    claims, inquiries = [], {}
    counts = {'searches': 0, 'fetches': 0, 'open': []}
    for entry in report:
        if entry['step'] != STEP:
            continue
        for result in entry.get('results') or []:
            unit = result.get('unit') or ''
            if not is_fact_unit(unit):
                continue
            output = result.get('output') if isinstance(result.get('output'), dict) else {}
            research = (result.get('research') or {}).get('counts') or {}
            counts['searches'] += int(research.get('web_search_requests') or 0)
            counts['fetches'] += int(research.get('web_fetch_requests') or 0)
            finished = result.get('status') == 'complete'
            numbered = {}
            for fact in output.get('facts') or []:
                if not isinstance(fact, dict):
                    continue
                fid = str(fact.get('finding') or '').strip()
                if not fid:
                    continue
                inquiry = inquiries.setdefault(fid, {'q': QUESTION, 'open': [],
                                                     'finished': finished,
                                                     'searches': 0, 'fetches': 0})
                numbered[fid] = numbered.get(fid, 0) + 1
                sources = analyse._sources(fact)
                answer = str(fact.get('answer') or '').strip()
                date = str(fact.get('date') or '').strip()
                claim = {'claim_id': '%s#fact%d' % (fid, numbered[fid]),
                         'claim_kind': 'inquiry_answer', 'step': STEP, 'unit': unit,
                         'finding_id': fid, 'fact_for_finding': True,
                         'research_call': analyse.call_id(STEP, unit),
                         'question': str(fact.get('question') or '').strip(),
                         'heading': str(fact.get('heading') or '').strip(),
                         'detail': answer, 'date': date,
                         'sources': [dict((k, s[k]) for k in ('url', 'title', 'published'))
                                     for s in sources],
                         'strings': [('heading', str(fact.get('heading') or ''), 'plain',
                                      'title'), ('detail', answer, 'plain', 'prose')],
                         'quotes': [], 'records': [],
                         'unverified': fact.get('unverified') is True or not sources,
                         # For a held question (D139): whether the fact bears
                         # the finding out (True), shows it wrong (False), or
                         # was not said (None).
                         'supports': fact.get('supports') if isinstance(
                             fact.get('supports'), bool) else None,
                         'absence_scope': None, 'claims_absence': False,
                         'world_claims': [{'statement': answer,
                                           'source': ', '.join(x for x in (s['title'], s['url'])
                                                               if x),
                                           'date': date or s['published'],
                                           'url': s['url'],
                                           'passage': analyse.squash(s['passage'])}
                                          for s in sources],
                         'law_statements': []}
                claims.append(claim)
            # What a batch could not settle is the batch's, not one finding's,
            # so it is kept with the counts rather than pinned to a finding.
            counts.setdefault('open', []).extend(
                still.strip() for still in output.get('open') or []
                if isinstance(still, str) and still.strip())
    return claims, inquiries, counts


def checked(report):
    """{finding id: [fact claims that pass gate 3 now]}, from the pages each call read."""
    import analyse
    import gates
    claims, _, _ = answers_from(report)
    if not claims:
        return {}
    calls = analyse.research_calls(report, (STEP,))
    every_page, _, searched = analyse.merged_calls(calls)
    failures = gates.gate_3({'claims': claims, 'documents': every_page,
                             'searched': sorted(searched),
                             'documents_by_call': dict((c, v['documents'])
                                                       for c, v in calls.items()),
                             'searched_by_call': dict((c, sorted(v['searched']))
                                                      for c, v in calls.items())})
    failed = set(f['claim_id'] for f in failures)
    out = {}
    for claim in claims:
        if claim['claim_id'] in failed:
            continue
        out.setdefault(claim['finding_id'], []).append(claim)
    return out


def _same_question(one, two):
    def norm(text):
        return ' '.join(''.join(c.lower() if c.isalnum() else ' '
                                for c in str(text or '')).split())
    return bool(norm(one)) and norm(one) == norm(two)


def held_outcomes(findings, report):
    """{finding id: 'supported' | 'contradicted' | 'unsettled'} for each held finding (D139).

    A finding the skeptic held turns on a fact the measure does not give. It is
    shown only when a fact that passes gate 3 bears it out. A checked fact that
    shows it wrong sets it aside, and so does finding nothing: a finding that
    needs a fact nobody could confirm is not shown as if it had one. Each is
    recorded with the reason (`analyse`), so what was set aside can be checked.

    The fact that answers the held question is the one research marked with
    `supports`; when it echoed the question, that is checked too.
    """
    held = dict((f['id'], f['held_for']) for f in findings if f.get('held_for'))
    if not held:
        return {}
    good = checked(report)
    out = {}
    for fid, question in held.items():
        marked = [c for c in good.get(fid) or [] if c.get('supports') is not None
                  and (not c.get('question') or _same_question(c['question'], question))]
        if any(c['supports'] is True for c in marked):
            out[fid] = 'supported'
        elif marked:
            out[fid] = 'contradicted'
        else:
            out[fid] = 'unsettled'
    return out


def for_writer(claims):
    """The facts as the writing step is given them: what is true, as of when, from where."""
    out = []
    for claim in claims:
        sources = claim.get('sources') or []
        out.append({'fact': claim['detail'], 'as_of': claim.get('date') or '',
                    'source': sources[0]['title'] if sources else ''})
    return out


def add_to_written_input(written_input, report):
    """Each item the writing step is given, with the checked facts for its finding."""
    good = checked(report)
    if not good:
        return written_input
    out = []
    for item in written_input:
        facts = good.get(item.get('id'))
        out.append(dict(item, facts=for_writer(facts)) if facts else item)
    return out


def attach(claims, report):
    """Put the checked facts on their findings, so gate 3 holds the finding to them too."""
    good = checked(report)
    out = []
    for claim in claims:
        facts = good.get(claim.get('claim_id'))
        if facts:
            claim = dict(claim, research_call=facts[0]['research_call'],
                         world_claims=list(claim.get('world_claims') or []) +
                         [w for f in facts for w in f['world_claims']],
                         facts=for_writer(facts))
        out.append(claim)
    return out
