#!/usr/bin/env python3
"""Pass 2 of docs/m0-merge-plan.md: build one task per pattern group from pass 1's tags.

  python3 knowledge-index/tools/pass2_tasks.py pilot          the pilot's three batches
  python3 knowledge-index/tools/pass2_tasks.py <file.jsonl>[,<more>...]
  python3 knowledge-index/tools/pass2_tasks.py examples [out]   the resolver's worked example input

Output goes to build/merge/pass2/ (not committed; rebuilt at any time):
  build/merge/pass2/<group>.json   one group's task, matching knowledge-index/agents/resolver/input.schema.json
  build/merge/pass2/all.json       every group in one file, same schema
  build/merge/pass2/index.json     what went where, and the standard links set aside

A task holds, for each pattern in the group, the full library entry and the full record behind
every proposed match. Pass 1 worked from a short view of one batch; pass 2 reads the whole record
and sees every record proposed for the same pattern together, which is the reason the pass exists.

Standard links are left out. A standard link joins a record stating a drafting rule to the pattern
a breach of it would produce; they are stored apart and the library never reads them (decision D15
in docs/decisions.md), so a verdict on one would decide nothing. index.json counts them so the
number is never lost.
"""
import json
import os
import sys

from idx import IDX, ROOT, records
OUT = os.path.join(ROOT, 'build', 'merge', 'pass2')

PILOT = ['knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl',
         'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl',
         'knowledge-index/merge/pilot/round4/pilot-drafting-001.jsonl']


def load_json(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as handle:
        return json.load(handle)




def tags(paths):
    out = []
    for p in paths:
        full = p if os.path.isabs(p) else os.path.join(ROOT, p)
        with open(full, encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    out.append(json.loads(line))
    return out


def settled_cues():
    """(record_id, pattern_id) pairs the project lead has already settled.

    Decision D29 named which patterns' checks each of the three Seidman corruption risk factors
    sharpens. Pass 2 does not re-judge those: the pilot's blind run rejected one of them, which
    would have overturned the decision, and it had no way of knowing the decision existed.
    """
    path = os.path.join(IDX, 'merge', 'candidate-cues.json')
    if not os.path.exists(path):
        return {}
    d = load_json(IDX, 'merge', 'candidate-cues.json')
    cues = d['cues'] if isinstance(d, dict) and 'cues' in d else d
    out = {}
    for c in cues:
        for rid in c['record_ids']:
            for t in c['targets']:
                out[(rid, t['id'])] = c['id']
    return out


def build(paths, out_dir=None):
    pats = {p['id']: p for p in load_json(IDX, 'existing_patterns.json')['patterns']}
    settled = settled_cues()
    recs = records()
    groups = {}
    standard = 0
    missing = []
    for t in tags(paths):
        for link in t['patterns']:
            # Any link carrying `standard` is a standard link, not only one whose adds is
            # exactly ['standard']. Two pass 2 agents found five mixed links that had
            # reached them as evidence links because of the narrower test.
            if 'standard' in link['adds']:
                standard += 1
                continue
            pat = pats.get(link['id'])
            if pat is None:
                missing.append((t['record_id'], link['id']))
                continue
            g = groups.setdefault(pat['family'], {})
            entry = {
                'record_id': t['record_id'],
                'kind': 'cue' if link['adds'] == ['cue'] else 'evidence',
                'adds': link['adds'],
                'why': link['why'],
                'record': recs[t['record_id']]}
            key = (t['record_id'], link['id'])
            if entry['kind'] == 'cue' and key in settled:
                entry['settled'] = ('The project lead settled this cue link when the cue was '
                                    'agreed (%s). Confirm it as given and do not re-judge it.'
                                    % settled[key])
            g.setdefault(link['id'], []).append(entry)
    if missing:
        sys.exit('unknown pattern ids in the tags: %r' % missing)

    out_dir = out_dir or OUT
    os.makedirs(out_dir, exist_ok=True)
    index = {'standard_links_set_aside': standard, 'groups': {}}
    every = []
    for group in sorted(groups):
        task = {'group': group,
                'patterns': [{'pattern': pats[pid], 'links': groups[group][pid]}
                             for pid in sorted(groups[group])]}
        path = os.path.join(out_dir, '%s.json' % group)
        with open(path, 'w', encoding='utf-8') as handle:
            json.dump({'tasks': [task]}, handle, ensure_ascii=False, indent=1)
        every.append(task)
        index['groups'][group] = {'patterns': len(groups[group]),
                                  'links': sum(len(v) for v in groups[group].values())}
    with open(os.path.join(out_dir, 'all.json'), 'w', encoding='utf-8') as handle:
        json.dump({'tasks': every}, handle, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, 'index.json'), 'w', encoding='utf-8') as handle:
        json.dump(index, handle, ensure_ascii=False, indent=1)
    return index


EXAMPLES = os.path.join(IDX, 'agents', 'resolver', 'examples')


def build_examples(out_dir=None):
    """Regenerate the resolver's worked example input from examples/links.json.

    The manifest holds ids only. A committed tasks.json would embed the sources' own words, and
    source files are never edited (repository rule 6), so the file that an agent reads is built
    when its folder is built.
    """
    pats = {p['id']: p for p in load_json(IDX, 'existing_patterns.json')['patterns']}
    recs = records()
    man = load_json(EXAMPLES, 'links.json')
    tasks = []
    for g in man['groups']:
        tasks.append({'group': g['group'], 'patterns': [
            {'pattern': pats[p['id']], 'links': [
                {'record_id': l['record_id'],
                 'kind': 'cue' if l['adds'] == ['cue'] else 'evidence',
                 'adds': l['adds'], 'why': l['why'], 'record': recs[l['record_id']]}
                for l in p['links']]}
            for p in g['patterns']]})
    out = {'tasks': tasks}
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, 'tasks.json'), 'w', encoding='utf-8') as handle:
            json.dump(out, handle, ensure_ascii=False, indent=1)
    return out


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == 'examples':
        out = args[1] if len(args) > 1 else os.path.join(OUT, 'examples')
        t = build_examples(out)
        print('%d example groups, %d links, written to %s'
              % (len(t['tasks']),
                 sum(len(l['links']) for x in t['tasks'] for l in x['patterns']), out))
        return
    paths = PILOT if args[0] == 'pilot' else args[0].split(',')
    index = build(paths)
    total = sum(g['links'] for g in index['groups'].values())
    print('%d groups, %d links to review, %d standard links set aside'
          % (len(index['groups']), total, index['standard_links_set_aside']))
    for group in sorted(index['groups'], key=lambda k: -index['groups'][k]['links']):
        g = index['groups'][group]
        print('  %-18s %2d links across %2d patterns' % (group, g['links'], g['patterns']))


if __name__ == '__main__':
    main()
