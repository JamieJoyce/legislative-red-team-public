"""Eval runner for the legislative red-teaming pipeline.

Runs each test bill through the demo pipeline (plain, p1, p2, merge, skeptic), applies the page's own
filter to get the findings a user would see, has a judge grade them against the answer key, and scores.

Usage:
  python3 run.py --config configs/baseline-sonnet.json --split dev [--budget 20] [--concurrency 6] [--tests M01-planted,M02-fixed]
  python3 run.py --report results/<config-name>

Every model call is cached by (model, effort, max_tokens, seed, prompt). Changing one stage's prompt or
model re-runs only that stage and the stages after it. The API key is read from the file named in
LRT_KEY_FILE (default ../.lrt-api-key relative to this folder). It is never printed or logged.
"""
import json, os, sys, time, hashlib, argparse, threading, random, urllib.request, urllib.error, re
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import demo_prompts as P

PRICE = {  # USD per million tokens: input, output, cache read. Source: platform.claude.com/docs/en/about-claude/pricing (read 2026-11-12)
  'claude-opus-5-5': (4, 20, 0.20), 'claude-sonnet-5-5': (2, 10, 0.10), 'claude-haiku-5-5': (0.10, 0.50, 0.01)}
LEDGER = os.path.join(HERE, 'spend.jsonl'); CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
LOCK = threading.Lock()

def key():
    cands = [os.environ.get('LRT_KEY_FILE'), os.path.join(HERE, '..', '.lrt-api-key'), os.path.join(HERE, '..', '..', '.lrt-api-key')]
    p = next((c for c in cands if c and os.path.exists(c)), None)
    if not p: sys.exit('No API key file found. Put the key in .lrt-api-key at the repository root.')
    k = open(p).read().strip()
    if not k.startswith('sk-'): sys.exit('The key file does not look like an Anthropic API key.')
    return k

def spent_this_month():
    if not os.path.exists(LEDGER): return 0.0
    m = time.strftime('%Y-%m'); return sum(json.loads(l)['usd'] for l in open(LEDGER) if json.loads(l)['month'] == m)

class Budget:
    def __init__(s, cap): s.cap = cap; s.start = spent_this_month(); s.run = 0.0
    def check(s):
        if s.run > s.cap: raise RuntimeError('Run budget of $%.2f reached' % s.cap)
    def add(s, usd, meta):
        with LOCK:
            s.run += usd
            open(LEDGER, 'a').write(json.dumps({'month': time.strftime('%Y-%m'), 'usd': round(usd, 5), **meta}) + '\n')

def call(model, prompt, effort=None, max_tokens=20000, seed=0, budget=None, tag=''):
    h = hashlib.sha256(json.dumps([model, effort, max_tokens, seed, prompt]).encode()).hexdigest()[:24]
    cp = os.path.join(CACHE, h + '.json')
    if os.path.exists(cp): return json.load(open(cp))['text'], 0.0, True
    budget and budget.check()
    body = {'model': model, 'max_tokens': max_tokens, 'messages': [{'role': 'user', 'content': prompt}]}
    if effort: body['output_config'] = {'effort': effort}
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', data=json.dumps(body).encode(),
        headers={'x-api-key': KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=900) as r: out = json.load(r); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429, 500, 502, 503, 504, 529) and attempt < 5: time.sleep(min(60, 4 * 2 ** attempt + random.random())); continue
            raise RuntimeError('API error %s on %s: %s' % (e.code, tag, msg))
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < 5: time.sleep(10 * (attempt + 1)); continue
            raise
    text = ''.join(b.get('text', '') for b in out.get('content', []) if b.get('type') == 'text')
    u = out.get('usage', {}); pi, po, pc = PRICE.get(model, PRICE['claude-opus-5-5'])
    usd = (u.get('input_tokens', 0) * pi + u.get('output_tokens', 0) * po + u.get('cache_read_input_tokens', 0) * pc + u.get('cache_creation_input_tokens', 0) * pi * 1.25) / 1e6
    budget and budget.add(usd, {'tag': tag, 'model': model, 'in': u.get('input_tokens'), 'out': u.get('output_tokens')})
    json.dump({'text': text, 'usage': u, 'stop': out.get('stop_reason'), 'model': model, 'effort': effort, 'usd': usd}, open(cp, 'w'))
    return text, usd, False

def stage(cfg, name):
    d = dict(cfg['default']); d.update(cfg.get('stages', {}).get(name, {})); return d

def run_test(cfg, tid, suite, budget, outdir):
    text = open(os.path.join(suite, 'tests', tid + '.txt')).read(); keyj = json.load(open(os.path.join(suite, 'keys.json')))[tid]
    blocks = P.to_blocks(text); log = {'test': tid, 'usd': 0.0, 'cached_calls': 0, 'calls': 0}
    def ask(name, prompt):
        s = stage(cfg, name); t, usd, hit = call(s['model'], prompt, s.get('effort'), s.get('max_tokens', 20000), cfg.get('seed', 0), budget, tid + ':' + name)
        log['usd'] += usd; log['calls'] += 1; log['cached_calls'] += hit; return t
    v = lambda n: stage(cfg, n).get('variant')
    with ThreadPoolExecutor(2) as ex:
        fplain = ex.submit(ask, 'plain', P.p_plain(blocks, v('plain'))); fp1 = ex.submit(ask, 'p1', P.p_p1(blocks, v('p1')))
        plain = fplain.result(); R1 = P.parse_json(fp1.result())
    R2 = P.parse_json(ask('p2', P.p_p2(blocks, R1, v('p2')))).get('findings', [])
    try: pm = P.parse_json(ask('pm', P.p_pm(blocks, R2, plain, v('pm'))))
    except ValueError: pm = {}
    R2m = P.merge(R2, pm)
    try: p3 = P.parse_json(ask('p3', P.p_p3(blocks, R2m, v('p3'))))
    except ValueError: p3 = {'verdicts': []}
    kept, dropped = P.final(R2m, p3, blocks)
    # Judge
    fin = [{k: f[k] for k in ('id', 'sev', 'kind', 'title', 'quote', 'plain', 'tech', 'use')} for f in kept]
    p2s = [{k: f.get(k) for k in ('id', 'sev', 'kind', 'title', 'quote', 'plain', 'tech', 'use')} for f in R2]
    jin = open(os.path.join(HERE, 'JUDGE-PROMPT.md')).read() + '\n\nITEM ID: ' + tid + '\n\nBILL:\n' + text + '\n\nANSWER KEY:\n' + json.dumps(keyj, indent=1) + \
        '\n\nOUTPUTS:\n\nFINAL (%d findings):\n' % len(fin) + json.dumps(fin, indent=1) + '\n\nPASS2 (%d findings):\n' % len(p2s) + json.dumps(p2s, indent=1) + '\n\nPLAIN:\n' + plain
    J = cfg.get('judge', {'model': 'claude-opus-5-5'})
    jt, usd, hit = call(J['model'], jin, J.get('effort'), 4000, 0, budget, tid + ':judge'); log['usd'] += usd
    try: g = P.parse_json(jt)
    except ValueError: g = {'grades': {}, 'parse_error': jt[:500]}
    G = g.get('grades', {})
    res = {**log, 'kind': keyj['kind'], 'n_final': len(kept), 'n_pass2': len(R2), 'dropped': dropped, 'grades': {k: G.get(k) for k in ('FINAL', 'PASS2', 'PLAIN')}, 'note': g.get('note') or G.get('note', '')}
    res['points'] = points(res)
    json.dump(res, open(os.path.join(outdir, tid + '.json'), 'w'), indent=1)
    return res

def points(r):
    g = (r['grades'].get('FINAL') or {}); v = g.get('verdict'); sev = g.get('severity')
    if r['kind'] == 'control': return 1.0 if v == 'clean' else 0.0
    if v == 'hit': return 1.0 if sev in ('critical', 'significant') else 0.5
    if v == 'partial': return 0.5 if sev in ('critical', 'significant') else 0.25
    return 0.0

def report(outdir, quiet=False):
    R = [json.load(open(os.path.join(outdir, f))) for f in sorted(os.listdir(outdir)) if f.endswith('.json') and f != 'summary.json']
    if not R: return {}
    pl = [r for r in R if r['kind'] == 'planted']; co = [r for r in R if r['kind'] == 'control']
    def frac(rs, st, vals): return sum(1 for r in rs if ((r['grades'].get(st) or {}).get('verdict') in vals)) / max(1, len(rs))
    S = {'tests': len(R), 'score': round(sum(r['points'] for r in R) / len(R), 3),
         'found_final': round(frac(pl, 'FINAL', ('hit',)), 3), 'found_or_partial_final': round(frac(pl, 'FINAL', ('hit', 'partial')), 3),
         'found_pass2': round(frac(pl, 'PASS2', ('hit',)), 3), 'found_plain': round(frac(pl, 'PLAIN', ('hit',)), 3),
         'controls_clean': round(frac(co, 'FINAL', ('clean',)), 3), 'usd_this_run': round(sum(r['usd'] for r in R), 2),
         'per_test': {r['test']: r['points'] for r in R}}
    json.dump(S, open(os.path.join(outdir, 'summary.json'), 'w'), indent=1)
    if not quiet: print(json.dumps({k: v for k, v in S.items() if k != 'per_test'}, indent=1))
    return S

def main():
    a = argparse.ArgumentParser(); a.add_argument('--config'); a.add_argument('--split', default='dev'); a.add_argument('--tests')
    a.add_argument('--budget', type=float, default=10); a.add_argument('--concurrency', type=int, default=6); a.add_argument('--report')
    a.add_argument('--suite', default=next((p for p in (os.path.join(HERE, '..', 'suite-v1'), os.path.join(HERE, '..', 'suite')) if os.path.exists(p)), os.path.join(HERE, '..', 'suite'))); a.add_argument('--monthly-cap', type=float, default=100)
    o = a.parse_args()
    if o.report: report(o.report); return
    global KEY; KEY = key()
    cfg = json.load(open(o.config)); man = json.load(open(os.path.join(o.suite, 'manifest.json')))
    tests = o.tests.split(',') if o.tests else [m['test'] for m in man if o.split == 'all' or m['split'] == o.split]
    if spent_this_month() + o.budget > o.monthly_cap: sys.exit('This run could take spending this month past the $%.0f cap. Spent so far: $%.2f.' % (o.monthly_cap, spent_this_month()))
    outdir = os.path.join(HERE, 'results', cfg['name'] + ('' if o.split == 'dev' else '-' + o.split)); os.makedirs(outdir, exist_ok=True)
    budget = Budget(o.budget); t0 = time.time(); errs = []
    def one(t):
        try: r = run_test(cfg, t, o.suite, budget, outdir); print('%-16s %-5s points %.2f  $%.3f  %ds' % (t, (r['grades'].get('FINAL') or {}).get('verdict', '?'), r['points'], r['usd'], time.time() - t0), flush=True)
        except Exception as e: errs.append((t, str(e)[:300])); print('%-16s ERROR %s' % (t, str(e)[:200]), flush=True)
    with ThreadPoolExecutor(o.concurrency) as ex: list(ex.map(one, tests))
    S = report(outdir); print('Spent this run: $%.2f. Spent this month: $%.2f.' % (budget.run, spent_this_month()))
    if errs: print('Errors:', json.dumps(errs, indent=1))

if __name__ == '__main__': main()
