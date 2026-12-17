"""The demo's six finished analyses, listed in the library (D183).

They are the demo's analyses as they stand in `demo/`, made with the demo's method, never runs of
the tool. Nothing here changes a demo file; each is read as it is. An example opens in the tool's
own result screen: the app turns the demo's files into its view the way its development fixture
does (`app/src/fixture/demoMeasure.ts`), from what `read` sends:

  analysis   demo/analysis/<id>.json
  text       demo/texts/<id>.json            the measure's text as blocks
  pro        demo/style/<id>.pro.json        the professional lines, laid over the analysis
  plain      demo/style/<id>.plain.json      the plain-language lines
  cues       the demo library's cue phrases, from the data block of the built demo page
             (demo/legislative-red-team.html), the only place that library exists whole

An example has no date in the library: the demo records none for when each was analyzed, and
none is made up (working principle 4).
"""
import json
import os
import re
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, 'demo')
PREFIX = 'demo-'


def order():
    """The demo's own order of its measures (`MEASURES` in demo/build.py)."""
    with open(os.path.join(DEMO, 'build.py'), encoding='utf-8') as handle:
        found = re.search(r'^MEASURES=\[([^\]]*)\]', handle.read(), re.M)
    return re.findall(r"'([a-z0-9]+)'", found.group(1)) if found else []


def _json(*parts):
    with open(os.path.join(DEMO, *parts), encoding='utf-8') as handle:
        return json.load(handle)


def summary(name):
    a = _json('analysis', name + '.json')
    # Counted as the plain-language view counts them, which is how an example opens: without the
    # findings written for professionals only (aud "pro", app/src/fixture/overlay.ts) and without
    # notes (sevCounts in app/src/result/vmText.ts). So the row and the page agree.
    counts = {'critical': 0, 'significant': 0, 'minor': 0}
    shown = [f for f in a.get('findings') or [] if f.get('aud') != 'pro' and f.get('note') is not True]
    for finding in shown:
        if finding.get('sev') in counts:
            counts[finding['sev']] += 1
    row = {'id': PREFIX + name, 'title': a.get('short') or name, 'source': 'demo',
           'entered_at': None, 'counts': counts, 'findings': sum(counts.values()),
           'registers': ['plain', 'professional'], 'citation': a.get('cite') or ''}
    if a.get('sourceUrl'):
        row['source_url'] = a['sourceUrl']
    return row


_lock = threading.Lock()
_cache = {}


def summaries():
    with _lock:
        if 'list' not in _cache:
            _cache['list'] = [summary(n) for n in order()
                              if os.path.exists(os.path.join(DEMO, 'analysis', n + '.json'))]
        return [dict(r) for r in _cache['list']]


def cue_patterns():
    """The demo library's patterns that are found by their words, with their cue phrases."""
    with _lock:
        if 'cues' not in _cache:
            with open(os.path.join(DEMO, 'legislative-red-team.html'), encoding='utf-8') as handle:
                page = handle.read()
            opening = '<script id="data" type="application/json">'
            start = page.index(opening) + len(opening)
            data = json.loads(page[start:page.index('</script>', start)])
            _cache['cues'] = [
                {'id': p.get('id', ''), 'name': p.get('name', ''), 'plain': p.get('plain', ''),
                 'check': p.get('check', ''), 'family': p.get('family', ''), 'detect': 'word',
                 'cues': [c for c in p.get('cues') or [] if isinstance(c, str)]}
                for p in (data.get('kb') or {}).get('patterns') or []
                if p.get('detect') == 'word' and p.get('cues')]
        return _cache['cues']


def read(entry_id):
    """One example, or None when the id names none."""
    if not entry_id.startswith(PREFIX):
        return None
    name = entry_id[len(PREFIX):]
    if name not in order():
        return None
    row = summary(name)
    row['state'] = 'done'
    row['demo'] = {'analysis': _json('analysis', name + '.json'),
                   'text': _json('texts', name + '.json'),
                   'pro': _json('style', name + '.pro.json'),
                   'plain': _json('style', name + '.plain.json'),
                   'cues': cue_patterns()}
    return row
