"""Where the knowledge index lives, and the two ways everything reads it.

Every tool in this folder had its own copy of the same four lines working out
where the repository root is, and three of them had a byte for byte identical
`records()`. That is the kind of duplication that goes wrong quietly: a tool
written later picks up a stale copy, or one copy is fixed and the others are
not, and nothing fails. The paths and the loaders live here instead (D96).

A tool in this folder is run as a script, so its own directory is on the import
path and `import idx` finds this file with no package machinery.

This module reads and never writes. `rebuild.py` is the one thing that writes
the index, and `records_sha256` in `knowledge-index/manifest.json` is the
version every analysis records.
"""
import json
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(TOOLS))
IDX = os.path.join(ROOT, 'knowledge-index')

RECORDS_FILE = 'records.jsonl'


def path(*parts):
    """A path inside the knowledge index."""
    return os.path.join(IDX, *parts)


def load(*parts):
    """One JSON file, read from wherever the parts point."""
    with open(os.path.join(*parts), encoding='utf-8') as handle:
        return json.load(handle)


def load_index(name):
    """One JSON file from the knowledge index, by name."""
    return load(IDX, name)


def each_record(where=None):
    """Every record in order, as it was written.

    A generator, because the index is 13,670 records and a tool that only
    counts something does not need them all in memory at once.
    """
    with open(where or path(RECORDS_FILE), encoding='utf-8') as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def records(where=None):
    """Every record by its id. The shape the merge passes want."""
    return dict((r['record_id'], r) for r in each_record(where))
