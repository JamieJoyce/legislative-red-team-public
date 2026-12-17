#!/usr/bin/env python3
"""Compare two resolvings of the same pattern matches (pass 2 of docs/m0-merge-plan.md).

  python3 knowledge-index/tools/compare_verdicts.py <first.jsonl>[,<more>...] <second.jsonl>

The first argument is one or more verdict files from the agents that did the work. The second is
an independent agent's file over the same links. Reports, over the links both judged:

  verdicts     the share where one says confirmed and the other says rejected
  mechanisms   for links both rejected, whether the two mechanism phrases agree on the first
               three words, which is a weak check and reported without a limit
  also         patterns one run added that the other did not

The plan sets no agreement limit for this pass, because none has ever been measured. This script
reports the figure so that a limit can be set from evidence instead of invented. Exit status is
always 0; it reports and does not gate.
"""
import collections
import json
import sys


def load(paths):
    out = {}
    for p in paths.split(','):
        with open(p, encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    v = json.loads(line)
                    out[(v['record_id'], v['pattern_id'])] = v
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    A = load(sys.argv[1])
    B = load(sys.argv[2])
    keys = [k for k in A if k in B]
    n = len(keys)
    if not n:
        sys.exit('the two files share no links')

    split = [k for k in keys if A[k]['verdict'] != B[k]['verdict']]
    print('%d links compared' % n)
    print('verdicts differ: %d (%.0f%%)' % (len(split), 100.0 * len(split) / n))
    kinds = collections.Counter(
        'first confirmed only' if A[k]['verdict'] == 'confirmed' else 'second confirmed only'
        for k in split)
    for label, count in sorted(kinds.items()):
        print('  %-22s %d' % (label, count))

    conf = [k for k in keys if A[k]['verdict'] == 'confirmed' == B[k]['verdict']]
    rej = [k for k in keys if A[k]['verdict'] == 'rejected' == B[k]['verdict']]
    print('both confirmed: %d   both rejected: %d' % (len(conf), len(rej)))

    def head(phrase):
        return ' '.join(phrase.lower().split()[:3])
    far = [k for k in rej if A[k]['mechanism'] and B[k]['mechanism']
           and head(A[k]['mechanism']) != head(B[k]['mechanism'])]
    if rej:
        print('of those rejected by both, mechanism phrases that do not share their first three '
              'words: %d of %d (reported, no limit)' % (len(far), len(rej)))

    extra_a = [(k, a['id']) for k in keys for a in A[k]['also']]
    extra_b = [(k, a['id']) for k in keys for a in B[k]['also']]
    print('also added by the first: %d   by the second: %d   by both: %d'
          % (len(extra_a), len(extra_b), len(set(extra_a) & set(extra_b))))

    for k in split:
        print('VERDICT %s / %s | first %s | second %s'
              % (k[0], k[1], A[k]['verdict'], B[k]['verdict']))
    for k in far:
        print('MECHANISM %s / %s | first %r | second %r'
              % (k[0], k[1], A[k]['mechanism'], B[k]['mechanism']))
    for key, pid in sorted(set(extra_a) ^ set(extra_b)):
        who = 'first' if (key, pid) in extra_a else 'second'
        print('ALSO %s / %s | %s added %s' % (key[0], key[1], who, pid))


if __name__ == '__main__':
    main()
