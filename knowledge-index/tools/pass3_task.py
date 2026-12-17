#!/usr/bin/env python3
"""Pass 3 of docs/m0-merge-plan.md: build the novel pool, and the worked example input.

  python3 knowledge-index/tools/pass3_task.py pilot [out]     the pilot's novel pool
  python3 knowledge-index/tools/pass3_task.py examples [out]   the clusterer's worked example input
  python3 knowledge-index/tools/pass3_task.py tags <tags.jsonl>[,<more>...] <verdicts.jsonl|-> [out]
                                                              a wave's novel pool, from its own
                                                              pass 1 tag files and pass 2 verdicts

The novel pool is every record that carries a mechanism phrase no pattern covers: from pass 1's
`novel_mechanism`, and from a pass 2 verdict that carries one (a rejected match, or a confirmed
match whose record holds a second failure the pattern does not reach).

Output goes to build/merge/pass3/ by default (not committed; rebuilt at any time):
  task.json   matching knowledge-index/agents/clusterer/input.schema.json

The worked example input is generated the same way, from a manifest of record ids in
knowledge-index/agents/clusterer/examples/pool.json. A committed copy would embed the sources'
own words, and source files are never edited (repository rule 6 in CLAUDE.md).
"""
import json
import os
import sys

from idx import IDX, ROOT, records
OUT = os.path.join(ROOT, 'build', 'merge', 'pass3')
EXAMPLES = os.path.join(IDX, 'agents', 'clusterer', 'examples')

PILOT_TAGS = ['knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl',
              'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl',
              'knowledge-index/merge/pilot/round4/pilot-drafting-001.jsonl']
PILOT_VERDICTS = 'knowledge-index/merge/pilot/pass2/verdicts.jsonl'


def load_json(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as handle:
        return json.load(handle)


def jsonl(path):
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    with open(full, encoding='utf-8') as handle:
        return [json.loads(l) for l in handle if l.strip()]




def pool(tag_paths, verdict_path):
    """{record_id: [(where it came from, phrase)]}, in the order the records were tagged."""
    found = {}
    for t in [x for p in tag_paths for x in jsonl(p)]:
        if t['novel_mechanism'].strip():
            found.setdefault(t['record_id'], []).append(('pass 1', t['novel_mechanism'].strip()))
    if verdict_path and os.path.exists(os.path.join(ROOT, verdict_path)):
        for v in jsonl(verdict_path):
            if v['mechanism'].strip():
                # Carry pass 2's own reason, not just its verdict. A pass 3 agent was asked to
                # say what it saw that pass 2 did not, and reported that the pool never told it
                # what pass 2 thought.
                found.setdefault(v['record_id'], []).append(
                    ('pass 2 %s (%s): %s' % (v['verdict'], v['pattern_id'], v['why']),
                     v['mechanism'].strip()))
    return found


def fully_confirmed(found):
    """Pool records to re-read, because they may hold nothing novel at all.

    A confirmed pass 2 link contributes a phrase only when the record carries a second failure the
    matched pattern does not cover. Where a record has two or more such links and no other phrase,
    one link's leftover can be the other link's match, so the pool gains a record both of whose
    halves are already in the library. A clusterer agent found one in wave 1 by reading
    (`POLLTECHRAALp1-007`), and a second turned out to have the same shape
    (`LUCELEGIPR22p18-013`); two others in the same shape do carry a third, uncovered mechanism,
    so this cannot be decided mechanically and the function reports rather than filters.
    """
    out = []
    for rid, items in found.items():
        froms = [src for src, _ in items]
        if len(froms) >= 2 and all(f.startswith('pass 2 confirmed') for f in froms):
            out.append(rid)
    return sorted(out)


def library():
    pats = load_json(IDX, 'existing_patterns.json')['patterns']
    groups = sorted({p['family'] for p in pats})
    short = [{'id': p['id'], 'name': p['name'], 'group': p['family'], 'plain': p['plain']}
             for p in pats]
    return groups, short


def already_proposed():
    """Patterns the worked examples propose, which are not in the library yet.

    Two pass 3 agents reported that a pool record falling under an example's proposal could only
    be proposed again as a near duplicate, because add_to_existing takes a library id. The task
    carries them so the agent can route to one instead.
    """
    path = os.path.join(EXAMPLES, 'expected', 'candidate-patterns.json')
    if not os.path.exists(path):
        return []
    out = load_json(EXAMPLES, 'expected', 'candidate-patterns.json')
    return [{'id': p['pattern']['id'], 'name': p['pattern']['name'],
             'group': p['pattern']['group'], 'plain': p['pattern']['plain']}
            for p in out['proposals'] if p['kind'] == 'new_pattern']


def build(found, out_dir=None, with_already_proposed=True):
    recs = records()
    groups, short = library()
    task = {'existing_groups': groups,
            'existing_patterns': short,
            'already_proposed': already_proposed() if with_already_proposed else [],
            'records': [{'record_id': rid,
                         'mechanisms': [{'from': src, 'phrase': phrase}
                                        for src, phrase in found[rid]],
                         'record': recs[rid]}
                        for rid in found]}
    out_dir = out_dir or OUT
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'task.json'), 'w', encoding='utf-8') as handle:
        json.dump(task, handle, ensure_ascii=False, indent=1)
    return task


def build_examples(out_dir=None):
    """The worked example pool, from its manifest of ids. See the module docstring.

    The examples carry no `already_proposed`: they are where those patterns come from.
    """
    man = load_json(EXAMPLES, 'pool.json')
    found = {}
    for item in man['records']:
        found[item['record_id']] = [(m['from'], m['phrase']) for m in item['mechanisms']]
    return build(found, out_dir, with_already_proposed=False)


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ('pilot', 'examples', 'tags'):
        sys.exit(__doc__)
    if args[0] == 'tags':
        if len(args) < 3:
            sys.exit(__doc__)
        out = args[3] if len(args) > 3 else None
        verdicts = None if args[2] == '-' else args[2]
        task = build(pool(args[1].split(','), verdicts), out)
    elif args[0] == 'examples':
        out = args[1] if len(args) > 1 else None
        task = build_examples(out)
    else:
        out = args[1] if len(args) > 1 else None
        task = build(pool(PILOT_TAGS, PILOT_VERDICTS), out)
    phrases = sum(len(r['mechanisms']) for r in task['records'])
    print('%d records, %d mechanism phrases, %d existing patterns in %d groups, written to %s'
          % (len(task['records']), phrases, len(task['existing_patterns']),
             len(task['existing_groups']), out or OUT))


if __name__ == '__main__':
    main()
