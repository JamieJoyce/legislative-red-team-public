"""When an analysis was made, and whether the knowledge index has changed since (M2 step 6).

Roadmap M2 step 6: "Every analysis records its run date and the index version it
used. When the index grows, older analyses are flagged as eligible for a
re-check." Every run already stores its index version (the SHA-256 of the index
records, `durable.index_version`) and its start and finish times. This turns
them into what a read of the analysis says.

An index version is a hash, so it says whether the index changed, not how. Any
change flags the analysis; the record counts then and now are not stored for old
runs, so only the current count is given. Flagging is a label: nothing is re-run
or withheld because of it.
"""
import datetime
import json
import os

import durable


def records_now():
    """How many records the current knowledge index holds."""
    try:
        with open(os.path.join(durable.IDX, 'manifest.json'), encoding='utf-8') as handle:
            return json.load(handle).get('records')
    except (OSError, ValueError):
        return None


def iso(when):
    """A time as ISO 8601 in UTC, from seconds since 1970 or a datetime; None stays None."""
    if when is None:
        return None
    if isinstance(when, (int, float)):
        when = datetime.datetime.fromtimestamp(when, datetime.timezone.utc)
    return when.astimezone(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')


def describe(index_version, started, finished=None):
    """What a read of an analysis says about its freshness.

    `recheck` is true when the analysis used an index other than the current
    one. A run that recorded no index version is not flagged: whether the index
    changed is not known.
    """
    current = durable.index_version()
    return {
        'started_at': iso(started),
        'finished_at': iso(finished),
        'index_version': index_version or None,
        'current_index_version': current or None,
        'records_now': records_now(),
        'recheck': bool(index_version and current and index_version != current),
    }
