"""One follow-up call for a finding the gates would withhold for something recoverable (D146).

Audit items A3 and B5, approved by the project lead on the methods rulings page:
"Wire the recovery in: a finding that fails only for a missing record, pointer or
scope gets one follow-up call before it is withheld" (A3), and "With A3's
recovery, ask the step to restate the claim within its scope rather than
withholding it" (B5). The project lead's rule, D86: "If the model forgot to cite
its record, double check to make sure there is a record and then produce it."

What is recovered, and what is not:

  gate 1  no passage from the measure     the step points at sentences again, or,
                                          for something missing, says where it
                                          would belong (D143)
  gate 2  a cited record is not well      the step names the pattern ids again,
          formed                          from the closed list it was given; an id
                                          it was never given is refused
                                          (`gates.accept_citation`)
  gate 9  a claim of absence wider than   the step restates the claim's scope as
          the step read                   the part it did read (B5)

A finding with any other failure, recoverable or terminal, is not asked again:
gates 3, 5 and 6 need sources or authorities a follow-up call cannot fetch, and
gates 7 and 8 are terminal by design (`gates.TERMINAL_BECAUSE`). Each finding
gets at most one call. Whatever it returns is held to every gate again, so a
recovery can only add what was missing; it cannot let anything else through.
"""
import json

import gates
import model as model_mod
import pipeline

RECOVER_GATES = (1, 2, 9)
SUFFIX = '#recover'


def queued(verdict, claims):
    """{claim id: failures} for the findings that fail only at gates 1, 2 or 9."""
    by_id = dict((c['claim_id'], c) for c in claims)
    out = {}
    for cid, failures in gates.to_correct(verdict).items():
        claim = by_id.get(cid)
        if not claim or claim.get('claim_kind') != 'finding':
            continue
        if sorted(verdict['withheld'].get(cid) or []) != sorted(set(f['gate'] for f in failures)):
            continue
        if all(f['gate'] in RECOVER_GATES for f in failures):
            out[cid] = failures
    return out


def request_for(claim, failures, context, routing=None):
    """The follow-up prompt: the step's own prompt, its finding, what is missing."""
    step = claim['step']
    unit = claim.get('unit') or ''
    base = pipeline.prompt_for(step, context, unit, routing)
    earlier = {'title': claim.get('title') or '', 'substance': claim.get('substance') or '',
               'sentences': claim.get('sentences') or [], 'phrase': claim.get('phrase') or '',
               'records': [r.get('rec_id') for r in claim.get('records') or []],
               'absence': claim.get('absence_scope'), 'where': claim.get('where') or ''}
    lines = [base, '', 'YOUR EARLIER FINDING:', json.dumps(earlier, ensure_ascii=False), '',
             gates.correction_request(failures), '']
    asked = set(f['gate'] for f in failures)
    keys = []
    if 1 in asked:
        keys.append('"sentences": the numbers of the sentences in the numbered measure above '
                    'that the finding rests on, and "phrase" if a few words inside them carry it; '
                    'or, only when the finding is that something is missing and no sentence '
                    'carries it, "where": where the missing provision would belong')
    if 2 in asked:
        ids = gates.candidate_patterns(step, routing)
        keys.append('"records": the ids of the patterns that produced the finding, each one '
                    'exactly as written in this list, or an empty list if none of them did: '
                    + ', '.join(ids))
    if 9 in asked:
        limit = pipeline.ABSENCE_SCOPE_LIMIT.get(step)
        keys.append('"absence": the scope of what you read, which is "%s", and "holds": true '
                    'only if the finding is still true said about that part alone' % limit)
    lines.append('Return JSON with only these keys: ' + '; '.join(keys) + '.')
    return model_mod.Request(step, unit + SUFFIX, pipeline.MODEL_FOR[step], '\n'.join(lines))


def apply(claim, failures, reply, routing=None):
    """Put what the follow-up supplied on the claim. Returns what changed, by gate."""
    asked = set(f['gate'] for f in failures)
    changed = []
    if 1 in asked:
        numbers = [n for n in (reply.get('sentences') or []) if isinstance(n, int)]
        if numbers:
            claim['sentences'] = numbers
            phrase = reply.get('phrase')
            claim['phrase'] = phrase.strip() if isinstance(phrase, str) else ''
            changed.append(1)
        elif isinstance(reply.get('where'), str) and reply['where'].strip() \
                and claim.get('absence_scope'):
            claim['where'] = reply['where'].strip()
            changed.append(1)
    if 2 in asked:
        offered = [r for r in (reply.get('records') or []) if isinstance(r, str)]
        verdict = gates.accept_citation(claim['step'], offered, routing)
        if verdict['usable']:
            version = next((r.get('index_version') for r in claim.get('records') or []
                            if r.get('index_version')), '')
            claim['records'] = [{'rec_id': r, 'index_version': version}
                                for r in verdict['accepted']]
            changed.append(2)
    if 9 in asked:
        limit = pipeline.ABSENCE_SCOPE_LIMIT.get(claim['step'])
        if reply.get('holds') is True and reply.get('absence') == limit:
            claim['absence_scope'] = limit
            claim['claims_absence'] = False
            changed.append(9)
    return changed


def recover(gate_input, verdict, context, the_model, sections, index_version, measure,
            anchor, routing=None):
    """Ask once for each recoverable finding, then run the gates again.

    `anchor` is `analyse.anchor`, passed in so this module does not import it.
    Returns (verdict, record). The record lists every finding asked, what was
    missing, what came back and whether it is now shown.
    """
    claims = gate_input.get('claims') or []
    todo = queued(verdict, claims)
    if not todo:
        return verdict, []
    by_id = dict((c['claim_id'], c) for c in claims)
    record = []
    for cid, failures in sorted(todo.items()):
        claim = by_id[cid]
        entry = {'claim_id': cid, 'gates': sorted(set(f['gate'] for f in failures)),
                 'supplied': [], 'problem': ''}
        try:
            request = request_for(claim, failures, context, routing)
            reply = pipeline.parse_reply(the_model.complete(request))
        except (model_mod.ModelUnavailable, ValueError, pipeline.PromptMissing,
                pipeline.ContextMissing) as problem:
            entry['problem'] = str(problem)
            record.append(entry)
            continue
        entry['supplied'] = apply(claim, failures, reply if isinstance(reply, dict) else {},
                                  routing)
        if 1 in entry['supplied'] and claim.get('sentences'):
            claim['quotes'] = []
            anchor([claim], sections, index_version, measure=measure)
        record.append(entry)
    verdict = gates.run_gates(gate_input)
    shown = set(verdict['shown'])
    for entry in record:
        entry['shown'] = entry['claim_id'] in shown
    return verdict, record
