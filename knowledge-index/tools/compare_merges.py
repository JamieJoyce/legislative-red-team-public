#!/usr/bin/env python3
"""Compare two merges of the same patterns (pass 4 of docs/m0-merge-plan.md).

  python3 knowledge-index/tools/compare_merges.py <first.jsonl>[,<more>...] <second.jsonl>[,...]

The plan says what this looks for and what it does not. Two mergers reading one record will
often choose different quotes from it, and both are usable, so quote choice is counted and never
called a disagreement. What matters is a judgment one made and the other did not:

  level        the pattern's own routing, which decides where a reader meets it
  duplicates   a duplicate record one found and the other missed
  cases        a real statute, case or episode one recorded and the other did not
  fixes        a repair one carried and the other left out
  rejected     a standard link one refused and the other wrote up as a drafting note

The plan sets no limit for this pass and this script proposes none. It reports, so that a limit
can be set from evidence rather than invented. Exit status is always 0.
"""
import collections
import json
import sys


def load(paths):
    out = {}
    for p in paths.split(','):
        if not p.strip():
            continue
        with open(p.strip(), encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    v = json.loads(line)
                    out[v['pattern_id']] = v
    return out


def ids(entry, field, key):
    return {x.get(key) for x in entry.get(field) or [] if isinstance(x, dict)}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    A, B = load(sys.argv[1]), load(sys.argv[2])
    shared = sorted(set(A) & set(B))
    if not shared:
        sys.exit('the two runs share no pattern')
    print('%d patterns compared (%d only in the first, %d only in the second)'
          % (len(shared), len(set(A) - set(B)), len(set(B) - set(A))))

    level = [p for p in shared if A[p]['level'] != B[p]['level']]
    print('level differs: %d of %d (%.0f%%)' % (len(level), len(shared),
                                                100.0 * len(level) / len(shared)))
    for p in level:
        print('  LEVEL %-46s first %-15s second %s' % (p, A[p]['level'], B[p]['level']))
    spread = collections.Counter()
    for run in (A, B):
        for p in shared:
            spread[run[p]['level']] += 1
    print('level values written across both runs: %s' % dict(spread))

    for field, key, label in (('duplicate_of', 'record_id', 'duplicates'),
                              ('cases', 'record_id', 'cases'),
                              ('fixes', 'record_id', 'fixes'),
                              ('rejected_standard_links', 'record_id', 'rejected standard links')):
        only_a = only_b = both = 0
        detail = []
        for p in shared:
            a, b = ids(A[p], field, key), ids(B[p], field, key)
            both += len(a & b)
            only_a += len(a - b)
            only_b += len(b - a)
            if field in ('duplicate_of', 'rejected_standard_links') and (a ^ b):
                detail.append((p, sorted(a - b), sorted(b - a)))
        print('%-24s both %4d, first only %3d, second only %3d' % (label, both, only_a, only_b))
        for p, x, y in detail:
            print('  %-10s %-44s first only %s second only %s' % (label.upper(), p, x, y))

    for field in ('sources', 'added_cues', 'added_checks', 'law', 'findings', 'drafting_notes',
                  'tradeoffs'):
        ca = sum(len(A[p].get(field) or []) for p in shared)
        cb = sum(len(B[p].get(field) or []) for p in shared)
        print('%-24s first %4d, second %4d' % (field, ca, cb))


if __name__ == '__main__':
    main()
