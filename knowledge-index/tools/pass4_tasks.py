#!/usr/bin/env python3
"""Pass 4 of docs/m0-merge-plan.md: build one merge task per pattern.

  python3 knowledge-index/tools/pass4_tasks.py pilot [out]      the pilot's confirmed links
  python3 knowledge-index/tools/pass4_tasks.py examples [out]   the merger's worked example input
  python3 knowledge-index/tools/pass4_tasks.py tags <tags.jsonl>[,<more>...] <verdicts.jsonl> [out]
                                                                a wave's confirmed links, from its
                                                                own pass 1 tags and pass 2 verdicts

A task holds, for each pattern, the pattern entry exactly as the library has it, the full record
behind every link pass 2 confirmed, the standard links that become drafting notes (decision D39),
and the duplicate notes for the sources involved.

**The unit is one pattern.** Every record linked to a pattern must be in the same task, because a
merged entry cannot be written from a part of them: two records saying the same thing from
overlapping text have to be seen together to be marked as duplicates. Several patterns may share a
task where each has few records, and that is all grouping by family does here.

Output goes to build/merge/pass4/ by default (not committed; rebuilt at any time):
  <family>.json   one file per pattern family, matching knowledge-index/agents/merger/input.schema.json
  all.json        every family in one file, same schema
  index.json      what went where

What the agent is NOT asked for. `eval`, `origin`, `scope` and `provenance` are filled by the
build script from the records themselves, because each is mechanical: the mechanism phrases and
test ids already exist, the origin of an existing pattern is `original`, the scope follows the
state-only tags, and the provenance follows each record's own `federal_applicability`. An agent
asked for a mechanical field spends judgment where none is needed and can get it wrong. The agent
writes only what takes reading: the sources, cases, cues, checks, fixes, tradeoffs, law, findings,
drafting notes and the level.
"""
import collections
import json
import os
import sys

from idx import IDX, ROOT, records
OUT = os.path.join(ROOT, 'build', 'merge', 'pass4')
EXAMPLES = os.path.join(IDX, 'agents', 'merger', 'examples')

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




def duplicate_notes():
    """The consolidation notes, as lines, so a task can carry the ones that bear on it.

    CONSOLIDATION-NOTES.txt lists where the reading sections overlapped, which is where two
    records most often say the same thing from the same text.
    """
    path = os.path.join(IDX, 'CONSOLIDATION-NOTES.txt')
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8') as handle:
        return [l.rstrip('\n') for l in handle if l.strip()]


def links(tag_paths, verdict_path):
    """{pattern_id: {'evidence': [(record_id, adds, kind)], 'standard': [record_id]}}"""
    tagged = {}
    for t in [x for p in tag_paths for x in jsonl(p)]:
        for link in t['patterns']:
            tagged.setdefault(link['id'], []).append((t['record_id'], link['adds']))
    out = collections.defaultdict(lambda: {'evidence': [], 'standard': []})
    for pid, items in tagged.items():
        for rid, adds in items:
            if 'standard' in adds:
                out[pid]['standard'].append(rid)
    for v in jsonl(verdict_path):
        if v['verdict'] != 'confirmed':
            continue
        adds = next((a for rid, a in tagged.get(v['pattern_id'], []) if rid == v['record_id']), [])
        kind = 'cue' if adds == ['cue'] else 'evidence'
        out[v['pattern_id']]['evidence'].append((v['record_id'], adds, kind))
    return out


def example_patterns():
    """The pattern ids the merger's worked examples cover.

    A wave's task must be checked against these. The examples are built from the pilot's links,
    so they never hand an agent a record it has to judge, but each one names a pattern id and
    states that pattern's `level`. Where the wave merges the same pattern id from its own
    different links, the agent has been shown the answer to the one field pass 4 decides, and two
    runs agreeing on it measures nothing. A `Merge symbolic` agent reported this on November 16,
    2026: its task gave `title-or-heading-at-odds-with-the-text` 23 links and no standard link,
    while the example entry for that same id was built from one link and one standard link.
    """
    return set(load_json(EXAMPLES, 'patterns.json')['pattern_ids'])


def shared_with_examples(pattern_ids):
    """The pattern ids of a task that the worked examples also name. See example_patterns."""
    return sorted(set(pattern_ids) & example_patterns())


def build(found, out_dir=None):
    pats = {p['id']: p for p in load_json(IDX, 'existing_patterns.json')['patterns']}
    recs = records()
    notes = duplicate_notes()
    families = collections.defaultdict(list)
    for pid in sorted(found):
        pat = pats[pid]
        ev = found[pid]['evidence']
        sources = sorted({recs[rid]['source_id'] for rid, _, _ in ev})
        entry = {
            'pattern': pat,
            'links': [{'record_id': rid, 'adds': adds, 'kind': kind, 'record': recs[rid]}
                      for rid, adds, kind in ev],
            'standard_links': [{'record_id': rid, 'record': recs[rid]}
                               for rid in sorted(found[pid]['standard'])],
            # Filled by this script, not by the agent. See the module docstring.
            'filled': {
                'origin': 'original',
                'scope': ('state-only' if ev and all(
                    recs[rid].get('federal_applicability', {}).get('level') == 'state_only'
                    for rid, _, _ in ev) else 'federal'),
                'provenance': sorted({recs[rid].get('federal_applicability', {}).get('level', '')
                                      for rid, _, _ in ev if rid in recs}),
                'eval': sorted({(recs[rid].get('sizing_study') or {}).get('mechanism', '')
                                for rid, _, _ in ev
                                if (recs[rid].get('sizing_study') or {}).get('mechanism')}),
            },
            'duplicate_notes': [n for n in notes if any(s[:12] in n for s in sources)],
        }
        families[pat['family']].append(entry)

    out_dir = out_dir or OUT
    os.makedirs(out_dir, exist_ok=True)
    every = []
    index = {'families': {},
             # Not a count of work: a warning. See shared_with_examples.
             'shared_with_examples': shared_with_examples(found)}
    for family in sorted(families):
        task = {'family': family, 'patterns': families[family]}
        with open(os.path.join(out_dir, '%s.json' % family), 'w', encoding='utf-8') as handle:
            json.dump({'tasks': [task]}, handle, ensure_ascii=False, indent=1)
        every.append(task)
        index['families'][family] = {
            'patterns': len(families[family]),
            'links': sum(len(p['links']) for p in families[family]),
            'standard_links': sum(len(p['standard_links']) for p in families[family])}
    with open(os.path.join(out_dir, 'all.json'), 'w', encoding='utf-8') as handle:
        json.dump({'tasks': every}, handle, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, 'index.json'), 'w', encoding='utf-8') as handle:
        json.dump(index, handle, ensure_ascii=False, indent=1)
    return index


def build_examples(out_dir=None):
    """The worked example input, from its manifest of pattern ids.

    The manifest holds ids only, because a committed copy would embed the sources' own words and
    source files are never edited (repository rule 6 in CLAUDE.md).
    """
    man = load_json(EXAMPLES, 'patterns.json')
    found = links(PILOT_TAGS, PILOT_VERDICTS)
    keep = {pid: found[pid] for pid in man['pattern_ids'] if pid in found}
    return build(keep, out_dir)


def main():
    args = sys.argv[1:]
    if not args or args[0] not in ('pilot', 'examples', 'tags'):
        sys.exit(__doc__)
    if args[0] == 'tags':
        if len(args) < 3:
            sys.exit(__doc__)
        out = args[3] if len(args) > 3 else None
        index = build(links(args[1].split(','), args[2]), out)
    elif args[0] == 'examples':
        out = args[1] if len(args) > 1 else None
        index = build_examples(out)
    else:
        out = args[1] if len(args) > 1 else None
        index = build(links(PILOT_TAGS, PILOT_VERDICTS), out)
    total = sum(f['links'] for f in index['families'].values())
    std = sum(f['standard_links'] for f in index['families'].values())
    pats = sum(f['patterns'] for f in index['families'].values())
    print('%d families, %d patterns, %d confirmed links, %d drafting notes, written to %s'
          % (len(index['families']), pats, total, std, out or OUT))
    for family in sorted(index['families'], key=lambda k: -index['families'][k]['links']):
        f = index['families'][family]
        print('  %-16s %2d patterns, %2d links, %2d drafting notes'
              % (family, f['patterns'], f['links'], f['standard_links']))
    shared = index['shared_with_examples']
    if shared:
        print('WARNING: %d of these patterns are also in the merger\'s worked examples, which'
              % len(shared))
        print('state a level for them, so an agent is shown the answer to the field pass 4')
        print('decides and two runs agreeing on it measures nothing:')
        for pid in shared:
            print('  %s' % pid)


if __name__ == '__main__':
    main()
