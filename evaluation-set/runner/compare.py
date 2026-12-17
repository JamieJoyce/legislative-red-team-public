"""Paired comparison of two result folders on the tests both ran.
Usage: python3 compare.py results/A results/B
Prints the score difference (B minus A) with a 90 percent paired bootstrap interval, resampling mechanisms
(each planted test and its fixed twin move together), and lists the tests that changed."""
import json, os, sys, random
def load(d): return {f[:-5]: json.load(open(os.path.join(d, f))) for f in os.listdir(d) if f.endswith('.json') and f != 'summary.json'}
A, B = load(sys.argv[1]), load(sys.argv[2]); common = sorted(set(A) & set(B))
mech = {}
for t in common: mech.setdefault(t.split('-')[0], []).append(t)
diffs = {m: sum(B[t]['points'] - A[t]['points'] for t in ts) for m, ts in mech.items()}
n = len(common); d = sum(diffs.values()) / n
random.seed(0); keys = list(mech); boots = []
for _ in range(10000):
    s = [random.choice(keys) for _ in keys]; boots.append(sum(diffs[m] for m in s) / sum(len(mech[m]) for m in s))
boots.sort(); lo, hi = boots[500], boots[9499]; better = sum(1 for x in boots if x > 0) / len(boots)
print('Tests compared: %d (%d mechanisms)' % (n, len(mech)))
print('Score A %.3f  B %.3f  difference %+.3f  (90%% interval %+.3f to %+.3f; B better in %.0f%% of resamples)' % (
    sum(A[t]['points'] for t in common) / n, sum(B[t]['points'] for t in common) / n, d, lo, hi, 100 * better))
for t in common:
    if A[t]['points'] != B[t]['points']:
        va = (A[t]['grades'].get('FINAL') or {}); vb = (B[t]['grades'].get('FINAL') or {})
        print('  %-16s %s/%s -> %s/%s' % (t, va.get('verdict'), va.get('severity'), vb.get('verdict'), vb.get('severity')))
