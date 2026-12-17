"""The three figures the front page states, counted from what the tool reads.

  index_records   records in the knowledge index (knowledge-index/records.jsonl)
  patterns        weakness patterns in the pattern library (knowledge-index/pattern-library.json)
  law_sections    sections of current U.S. federal law the law check searches: those of the
                  current-law corpus with no status, so a repealed, omitted, reserved,
                  renumbered or transferred section is not counted (current_law.Corpus._rows
                  searches only these)

Counted, never typed in, so the page cannot drift from the data (working principle 4). A figure
that cannot be counted, such as the corpus on a server where it is not built, is None, and the
page leaves it out rather than show a number with nothing behind it.
"""
import json
import os
import threading

import current_law

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'knowledge-index')

_lock = threading.Lock()
_cached = {}


def count_records(path=os.path.join(INDEX, 'records.jsonl')):
    with open(path, encoding='utf-8') as handle:
        return sum(1 for line in handle if line.strip())


def count_patterns(path=os.path.join(INDEX, 'pattern-library.json')):
    with open(path, encoding='utf-8') as handle:
        return len(json.load(handle)['patterns'])


def count_sections(corpus):
    if corpus is None:
        return None
    return corpus._db().execute("SELECT count(*) FROM sections WHERE status = ''").fetchone()[0]


def figures(corpus=None, fresh=False):
    """The figures, counted once per server; `corpus` defaults to the server's."""
    with _lock:
        if fresh or not _cached:
            _cached.clear()
            _cached.update(index_records=count_records(), patterns=count_patterns(),
                           law_sections=count_sections(corpus if corpus is not None
                                                       else current_law.server_corpus()))
        return dict(_cached)
