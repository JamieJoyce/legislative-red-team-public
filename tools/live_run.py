#!/usr/bin/env python3
"""Run one measure through the real pipeline and record what it cost.

Usage, from any folder:

    var/venv/bin/python tools/live_run.py <measure> [output.json]

`<measure>` is a name in `demo/texts/` (granite, efta, saa, gnd) or a path to a
file of bill text. The output defaults to `work/live-runs/<measure>-<time>.json`,
which git ignores.

This is M1 step 11, "Measure cost": record model cost and minutes for every
step, by measure length. It exists because two numbers the quote rests on have
never been measured and cannot be reasoned out (D99): how many findings a
finding step returns, which sets how many units the two findings-driven steps
run, and how long a reply is, which is about four fifths of a quote. Both are
recorded per call by `api/anthropic_model.py`, so a single real run replaces
both guesses with figures.

Every call goes to the API key (D157). With LRT_MODEL_PATH=max it goes first
to a Claude Max account on this Mac (D154, `api/max_model.py`). It needs the
model key and `var/venv`, which has the SDK. It spends real money and takes minutes.
Each call's record says which path answered (`path`); `actual_cost_usd` is what
was paid, and `tools/record_usage.py` measures every call at the API's price. Nothing is capped unless `--budget` says so:
project lead, November 17, 2026, "No, let's not cap it. Just run as the
pipeline is designed."
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))


def text_for(measure):
    """A measure's text, from demo/texts/ by name or from a path."""
    if os.path.exists(measure):
        with open(measure, encoding='utf-8') as handle:
            return handle.read(), os.path.basename(measure)
    from test_intake import measure_text          # the one reconstruction helper
    return measure_text(measure), measure


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('measure')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--budget', type=int, default=None,
                    help='refuse to start if the quote is over this many cents')
    args = ap.parse_args()

    import analyse

    text, name = text_for(args.measure)
    with open(os.path.join(ROOT, 'knowledge-index', 'manifest.json'), encoding='utf-8') as h:
        index_version = json.load(h).get('records_sha256', '')

    # Max accounts first, then the API key, as the server runs (D154).
    import max_model
    the_model = max_model.default_model()
    started = datetime.datetime.now()
    print('%s: %d characters, index %s' % (name, len(text), index_version[:12]))
    print('started %s' % started.strftime('%H:%M:%S'))
    sys.stdout.flush()

    # The current-law corpus, as the server passes it (D116); None when it has
    # not been built, and the run then behaves as D94 and D95 describe.
    import current_law
    corpus = current_law.server_corpus()
    print('current-law corpus: %s' % ('loaded' if corpus is not None else 'not built'))
    # Executive orders and memoranda, searched live (D152, D153).
    import federal_register
    result = analyse.analyse(text, the_model, index_version=index_version,
                             budget_cents=args.budget, corpus=corpus,
                             federal_register=federal_register.Client())
    result['measure'] = name
    result['characters'] = len(text)
    result['started_at'] = started.isoformat(timespec='seconds')
    result['calls'] = the_model.calls

    out = args.out or os.path.join(
        ROOT, 'work', 'live-runs',
        '%s-%s.json' % (name, started.strftime('%Y%m%d-%H%M%S')))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=1, sort_keys=True,
                  default=str)

    print('state            %s' % result.get('state'))
    print('seconds          %s' % result.get('seconds'))
    print('model calls      %d' % len(the_model.calls))
    print('actual cost      $%.4f' % (result.get('actual_cost_usd') or 0))
    print('quoted           %s  (%d%% of it was a guess)'
          % (result['quote'].get('quoted_text'),
             result['quote'].get('assumed_share', 0)))
    print('findings shown   %d' % len(result.get('findings') or []))
    print('withheld         %d' % len(result.get('withheld') or {}))
    print('unfinished       %d' % len(result.get('unfinished') or []))
    print('written to       %s' % out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
