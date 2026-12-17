#!/usr/bin/env python3
"""Compare two pass 3 proposal sets over the same novel pool (docs/m0-merge-plan.md, pass 3).

  python3 knowledge-index/tools/compare_candidates.py <first.json> <second.json>

Two runs will not use the same pattern ids, so names cannot be compared. What can be compared is
how each run grouped the records, which is what pass 3 actually decides:

  kinds   for each record, whether the two runs agree on new pattern, addition or no pattern
  pairs   for every pair of records, whether the two runs agree about putting them together.
          This is the real measure of a grouping: it does not care what a group is called.
  adds    where both say add_to_existing, whether they name the same existing pattern

The plan sets no agreement limit for this pass, because this pass ends in a decision the project
lead makes and a disagreement is information they should have. Exit status is always 0.
"""
import itertools
import json
import sys


def load(path):
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def index(out):
    """{record_id: (kind, group key, pattern id or '')}."""
    by = {}
    for i, p in enumerate(out['proposals']):
        if p['kind'] == 'new_pattern':
            key, pid = ('new', i), p['pattern']['id']
        elif p['kind'] == 'add_to_existing':
            key, pid = ('add', p['pattern_id']), p['pattern_id']
        else:
            key, pid = ('none', i), ''
        for rid in p['record_ids']:
            by[rid] = (p['kind'], key, pid)
    return by


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    A, B = index(load(sys.argv[1])), index(load(sys.argv[2]))
    shared = sorted(set(A) & set(B))
    n = len(shared)
    if not n:
        sys.exit('the two files share no records')

    print('%d records in both' % n)
    only_a = sorted(set(A) - set(B))
    only_b = sorted(set(B) - set(A))
    if only_a or only_b:
        print('in the first only: %s' % only_a)
        print('in the second only: %s' % only_b)

    same_kind = [r for r in shared if A[r][0] == B[r][0]]
    print('kind agrees on %d of %d (%.0f%%)' % (len(same_kind), n, 100.0 * len(same_kind) / n))
    counts = {}
    for r in shared:
        counts[(A[r][0], B[r][0])] = counts.get((A[r][0], B[r][0]), 0) + 1
    for (a, b), c in sorted(counts.items()):
        if a != b:
            print('  first %s, second %s: %d' % (a, b, c))

    together_a = {frozenset(p) for p in itertools.combinations(shared, 2)
                  if A[p[0]][1] == A[p[1]][1]}
    together_b = {frozenset(p) for p in itertools.combinations(shared, 2)
                  if B[p[0]][1] == B[p[1]][1]}
    pairs = n * (n - 1) // 2
    agree = pairs - len(together_a ^ together_b)
    print('grouping agrees on %d of %d record pairs (%.1f%%)'
          % (agree, pairs, 100.0 * agree / pairs))
    print('  pairs grouped together by the first only: %d' % len(together_a - together_b))
    print('  pairs grouped together by the second only: %d' % len(together_b - together_a))
    print('  pairs grouped together by both: %d' % len(together_a & together_b))

    both_add = [r for r in shared if A[r][0] == B[r][0] == 'add_to_existing']
    if both_add:
        same = [r for r in both_add if A[r][2] == B[r][2]]
        print('both call it an addition for %d records; same existing pattern for %d'
              % (len(both_add), len(same)))
        for r in both_add:
            if A[r][2] != B[r][2]:
                print('  ADD %s | first %s | second %s' % (r, A[r][2], B[r][2]))

    for r in shared:
        if A[r][0] != B[r][0]:
            print('KIND %s | first %s %s | second %s %s'
                  % (r, A[r][0], A[r][2], B[r][0], B[r][2]))


if __name__ == '__main__':
    main()
