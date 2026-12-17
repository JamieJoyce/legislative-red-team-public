"""What the Knowledge base page shows (roadmap M2 step 8.7; D180, D185, D186, D187, D188).

The page is the demo's Knowledge base, rebuilt in the tool, reading the tool's own material
rather than the demo's older copies. This module gathers the parts that live in files:

  patterns    the 533 weakness patterns of the tool's pattern library
              (knowledge-index/pattern-library.json), with no vetting label (D185)
  sources     the publications the knowledge index was built from (knowledge-index/sources.json)
  standards   the official drafting standards and the tensions table, as the demo shows them
              (its built page's data block, "rules.standards" and "rules.conflicts", which
              demo/build.py takes from demo/research_add.json)
  style       the writing guide every analysis is written to (demo/style/style.json; the tool's
              style check, api/style_rules.json, was lifted from it unchanged)
  method      the tool's steps, in the order they run, named as api/pipeline.STEP_NAMES names
              them, each with a short description in Claude's words drawn from that step's own
              instructions (STEP_WORDS), and the nine checks every result must pass, read from
              "How version 1 is checked" in docs/roadmap.md
  coi         the conflicts guide, now in the tool's conflicts step word for word (D186), with
              the sentence D187 adds about a tie with no source

The labels and short tables that live only in the demo page's script (groups, detection kinds,
measure types, question types, glossary) are in app/src/knowledge/demoText.ts, held to the demo
by a test. Nothing here is typed in by hand, so the page cannot drift from what the tool reads.
"""
import ast
import json
import os
import re
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'knowledge-index')
DEMO = os.path.join(ROOT, 'demo')

# D187: the demo's guide says "Report a tie only with a source." under this type; the tool still
# reports a tie with no source, carefully worded and labeled (D122). The page says so where the
# demo's sentence stands, as the conflicts step's instructions do.
UNSOURCED_TYPE = 'prior-tie'
UNSOURCED_NOTE = ('A tie with no source is still reported, carefully worded and marked as not '
                  'confirmed by a source the tool read.')

# The order the steps run in (api/pipeline.DEPENDS_ON), and what each does, in Claude's words drawn
# from the header of each step's instructions in api/prompts/. Shown under the Method tab.
STEP_ORDER = ('P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'PC', 'PW', 'PR', 'P07', 'P08', 'PK',
              'P09', 'P10', 'PL', 'P11')
STEP_WORDS = {
    'P01': 'Decides what kind of measure this is, a bill, a resolution, a law or a pledge, and '
           'whether it binds anyone. That decides which later steps run. It reads only the measure.',
    'P02': 'Finds what the measure says it is for and what it promises, so every later step can test '
           'the words against them. A gap between a promise and the text becomes a finding.',
    'P03': 'Writes the questions this measure raises, using fifteen question types, and answers them '
           'from the text.',
    'P04': 'Reads each section on its own against the weakness patterns for structure, definitions, '
           'duties, money, delegation and enforcement.',
    'P05': 'Reads the measure beside the current official text of every law it cites or amends, for '
           'how courts and agencies could read it and how it fits with existing law.',
    'P06': 'Reads the measure the way an opponent would, with the library of loophole and failure '
           'patterns.',
    'PC': 'Finds who the measure puts in charge of each decision, who holds those offices now, and '
          'their documented ties to anyone the measure affects, using the conflicts guide on this '
          'page. It searches the web, and every tie it sources rests on a page it read.',
    'PW': 'Reads the whole measure at once with every finding pattern and the current law it cites, '
          'and ranks what it finds against everything else in the measure.',
    'PR': 'Asks a strong model, with no checklist and no knowledge index, what is wrong with the '
          'measure, so a problem the checklists miss is still caught.',
    'P07': 'Argues against every finding before deciding whether it stands. It is shown each '
           "finding's claim and passage, not who wrote it or how sure they were.",
    'P08': 'For each serious finding, when the reader chose deep research, asks exactly what the '
           'weakness leaves uncovered and researches the answer on the web. What cannot be '
           'confirmed stays listed as still open.',
    'PK': 'Groups findings that state the same problem about the same words and ranks them on one '
          'scale. Where they were rated differently it keeps the highest rating, and it drops '
          'nothing.',
    'P09': 'Suggests who is affected and how, and searches for what named groups have actually said, '
           'shown only with its source.',
    'P10': 'When a finding says the law requires, forbids or supplies nothing, searches the U.S. Code, '
           'the Statutes at Large and the Code of Federal Regulations, and records the search.',
    'PL': "Checks every statement about a law outside the measure against that law's current "
          'official text. A separate check confirms the passage supports the statement at the same '
          'strength.',
    'P11': 'Writes every finding in plain language and in professional language, to the writing guide '
           'on this page, with one round of corrections.',
}
ROADMAP = os.path.join(ROOT, 'docs', 'roadmap.md')


def steps():
    import pipeline
    return [{'id': s, 'name': pipeline.STEP_NAMES[s], 'does': STEP_WORDS[s]} for s in STEP_ORDER]


def checks(path=ROADMAP):
    """The numbered checks under "How version 1 is checked" in the roadmap, as written there."""
    with open(path, encoding='utf-8') as handle:
        text = handle.read()
    part = text[text.index('## How version 1 is checked'):]
    part = part[:part.index('**Evaluation.**')]
    out = []
    for line in part.splitlines():
        head, dot, rest = line.partition('. ')
        if dot and head.isdigit():
            # A decision number in parentheses is for this repository, not for readers.
            out.append(re.sub(r'\s*\(D\d+[^)]*\)', '', rest).strip())
    return out


_lock = threading.Lock()
_cached = {}


def _load(path):
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def _list(value):
    """A pattern-library field that is a list, or the text of one (the library stores both)."""
    if isinstance(value, list):
        return value
    if not value:
        return []
    try:
        got = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return []
    return got if isinstance(got, list) else []


def patterns(path=os.path.join(INDEX, 'pattern-library.json')):
    out = []
    for p in _load(path)['patterns']:
        out.append({
            'id': p['id'], 'name': p['name'], 'family': p['family'], 'detect': p['detect'],
            'origin': p.get('origin') or '',
            'headings': [h for h in _list(p.get('headings')) if isinstance(h, str)],
            'plain': p.get('plain') or '', 'check': p.get('check') or '', 'fix': p.get('fix') or '',
            'records': len(_list(p.get('sources'))),
        })
    return out


def sources(path=os.path.join(INDEX, 'sources.json')):
    return [{'title': s['title'], 'category': s.get('category') or 'Other',
             'jurisdiction': s.get('jurisdiction') or '', 'url': s.get('source_url') or '',
             'records': int(s.get('record_count') or 0)} for s in _load(path)]


def demo_data(path=os.path.join(DEMO, 'legislative-red-team.html')):
    """The data block of the built demo page, which is what the demo itself shows."""
    with open(path, encoding='utf-8') as handle:
        page = handle.read()
    opening = '<script id="data" type="application/json">'
    start = page.index(opening) + len(opening)
    return json.loads(page[start:page.index('</script>', start)])


def coi(path=os.path.join(DEMO, 'coi.json')):
    guide = _load(path)
    for t in guide['types']:
        if t.get('id') == UNSOURCED_TYPE:
            t['check'] = t['check'] + ' ' + UNSOURCED_NOTE
    return guide


def content(fresh=False):
    """Everything the page reads from files, gathered once per server."""
    with _lock:
        if fresh or not _cached:
            rules = demo_data()['rules']
            style = _load(os.path.join(DEMO, 'style', 'style.json'))
            _cached.clear()
            _cached.update(
                patterns=patterns(), sources=sources(), coi=coi(),
                method={'steps': steps(), 'checks': checks()},
                standards=rules['standards'], tensions=rules['conflicts'],
                style={k: style[k] for k in ('test', 'all', 'plain', 'pro', 'examples')})
        return dict(_cached)
