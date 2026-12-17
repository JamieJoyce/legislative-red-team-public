#!/usr/bin/env python3
"""Fold a live run's recorded usage into api/measured_usage.json.

Usage, from any folder:

    python3 tools/record_usage.py <run.json> [more runs...]

`<run.json>` is what `tools/live_run.py` wrote. This reads the per-call token
counts in it and writes one summary row per run, so a quote can rest on
measurement where there is one (`api/credits.measured_usage`). Needs no model
key and no network: it only reads a file a run already produced.

This is M1 step 11 of docs/roadmap.md, "Measure cost": record model cost and
minutes for every step, by measure length. It exists because the two numbers a
quote rested on had never been measured (D99, D100).
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TARGET = os.path.join(ROOT, 'api', 'measured_usage.json')

FINDING_STEPS = ('P02', 'P03', 'P04', 'P05', 'P06')


def summarise(run, source_file):
    """One row for one run: what each step cost in output tokens, and the counts."""
    by = collections.defaultdict(lambda: {'calls': 0, 'out': 0, 'secs': 0.0, 'cost': 0.0,
                                          'searches': 0, 'fetches': 0, 'searched': False})
    for call in run.get('calls') or []:
        row = by[call['step']]
        row['calls'] += 1
        row['out'] += call.get('output_tokens') or 0
        row['secs'] += call.get('seconds') or 0
        # The API's price for the call. A call answered on a Max account
        # (D154) paid nothing, but the quote is for the API, so it is measured
        # at what the same tokens cost there. Runs from before D154 have only
        # `cost_usd`, which was the API's price.
        row['cost'] += (call['list_price_usd'] if call.get('list_price_usd') is not None
                        else call.get('cost_usd')) or 0
        # M1 substep 6.8: a research call records its web searches, which are
        # billed per search (api/credits.py WEB_SEARCH_USD_PER_SEARCH), and its
        # page reads. A call from before research existed has neither key.
        if 'web_search_requests' in call:
            row['searched'] = True
            row['searches'] += call.get('web_search_requests') or 0
            row['fetches'] += call.get('web_fetch_requests') or 0

    per_step = collections.OrderedDict()
    for step in sorted(by):
        row = by[step]
        per_step[step] = {'calls': row['calls'],
                          'output_tokens_per_call':
                              int(round(row['out'] / float(row['calls'])))}
        if row['secs']:
            per_step[step]['seconds_per_call'] = round(row['secs'] / row['calls'], 1)
        if row['cost']:
            # What a call really cost, pages read included: the estimate counts
            # only the prompt, so a research step's measured cost is what it
            # rests on once there is one (D124).
            per_step[step]['cost_usd_per_call'] = round(row['cost'] / row['calls'], 4)
        if row['searched']:
            per_step[step]['web_searches_per_call'] = round(row['searches'] / float(row['calls']), 2)
            per_step[step]['web_fetches_per_call'] = round(row['fetches'] / float(row['calls']), 2)

    findings = run.get('findings') or []
    claims = len(findings) + len(run.get('withheld') or {})
    find_calls = sum(by[s]['calls'] for s in FINDING_STEPS if s in by)
    return {
        'measure': run.get('measure'),
        'characters': run.get('characters'),
        'sections': run.get('sections'),
        'started_at': run.get('started_at'),
        'seconds': run.get('seconds'),
        'model_calls': len(run.get('calls') or []),
        'actual_cost_usd': run.get('actual_cost_usd'),
        'source_file': os.path.basename(source_file),
        'claims_produced': claims,
        'finding_step_calls': find_calls,
        'findings_per_finding_call': (round(claims / float(find_calls), 2)
                                      if find_calls else None),
        'critical_findings': sum(1 for f in findings
                                 if f.get('severity') == 'critical'),
        'claims_reaching_past_the_measure':
            sum(1 for f in findings
                if f.get('absence_scope') == 'beyond_this_measure'),
        'per_step': per_step,
    }


def main(argv):
    if not argv:
        sys.exit(__doc__.strip())
    with open(TARGET, encoding='utf-8') as handle:
        data = json.load(handle)

    existing = dict((r.get('source_file'), r) for r in data.get('runs') or [])
    for path in argv:
        with open(path, encoding='utf-8') as handle:
            run = json.load(handle)
        # A run read from the web server comes wrapped as {id, state, result}
        # (D132), and names no measure: the file name's first part does.
        if isinstance(run.get('result'), dict):
            run = dict(run['result'])
        run.setdefault('measure', os.path.basename(path).split('-')[0])
        row = summarise(run, path)
        existing[row['source_file']] = row
        print('recorded %s: %d calls, %s seconds, $%.4f'
              % (row['measure'], row['model_calls'], row['seconds'],
                 row['actual_cost_usd'] or 0))

    data['runs'] = [existing[k] for k in sorted(existing)]
    with open(TARGET, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1, sort_keys=True)
    print('%d run(s) in %s' % (len(data['runs']), os.path.relpath(TARGET, ROOT)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
