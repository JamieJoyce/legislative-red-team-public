"""A measure given by its title: the matches, for the reader to choose from (roadmap M2 step 3.2).

Roadmap M2 step 3.2: "A short or popular title: search the library first, then
the Congress.gov titles data. Show the user the matches to pick from rather than
guessing." The Congress.gov API has no search by title, so the official search
used is GovInfo's (api.govinfo.gov/search), over the BILLS collection, which
holds every published text version of every bill and resolution with its
official title. It runs on the same api.data.gov key as Congress.gov.

Nothing is chosen for the reader. Each match is one measure, named by its
canonical identifier (119-hr-9694) and its citation, with the title of its
newest text version, so the reader picks the measure and the usual route (a
bill number) takes over from there.

Standard library only, like the rest of the intake.
"""
import json
import re
import urllib.parse

import fetch_text
import identify

SEARCH = 'https://api.govinfo.gov/search'
MAX_MATCHES = 10
PAGE_SIZE = 50


def query_for(title, congress=None):
    """GovInfo's query language: every word of the title, in the BILLS collection."""
    words = re.findall(r"[A-Za-z0-9']+", title or '')
    words = [w for w in words if len(w) > 1 or w.isdigit()]
    if not words:
        raise identify.Unresolvable('Give a title with at least one word in it.', 'empty')
    parts = ['collection:BILLS'] + ['title:%s' % w for w in words]
    if congress:
        parts.append('congress:%d' % int(congress))
    return ' AND '.join(parts)


def matches_from(payload, limit=MAX_MATCHES):
    """One match per measure, newest text version's title, in GovInfo's order of relevance."""
    out, seen = [], {}
    for result in (payload or {}).get('results') or []:
        m = identify.PACKAGE.search(result.get('packageId') or '')
        if not m:
            continue
        congress, kind, number, version = int(m.group(1)), m.group(2).lower(), int(m.group(3)), \
            m.group(4).lower()
        measure_id = '%d-%s-%d' % (congress, kind, number)
        date = (result.get('dateIssued') or '')[:10]
        entry = {'measure_id': measure_id, 'congress': congress, 'type': kind,
                 'number': number, 'citation': '%s %d' % (identify.TYPES[kind][0], number),
                 'title': (result.get('title') or '').strip(), 'version': version,
                 'date': date or None}
        if measure_id in seen:
            kept = out[seen[measure_id]]
            if date and (kept['date'] or '') < date:
                kept.update(title=entry['title'] or kept['title'], version=version, date=date)
            continue
        seen[measure_id] = len(out)
        out.append(entry)
    return out[:limit]


def search(title, http=None, congress=None, limit=MAX_MATCHES, sleep=None):
    """The measures whose official title has every word given. Raises fetch_text.Unavailable.

    `limit` is MAX_MATCHES for a title the reader types (D150). Reading a page
    (api/page_link.py, D164) asks for the whole first page of results, since it
    keeps only the measures whose title is the name the page gives.
    """
    http = http or fetch_text.Http()
    sleep = sleep or fetch_text.time.sleep
    body = json.dumps({'query': query_for(title, congress), 'pageSize': PAGE_SIZE,
                       'offsetMark': '*',
                       'sorts': [{'field': 'relevancy', 'sortOrder': 'DESC'}]}).encode('utf-8')
    url = SEARCH + '?' + urllib.parse.urlencode({'api_key': fetch_text._api_key()})
    # A busy search answers 429; it is asked again after a wait (fetch_text.ATTEMPTS).
    reply = fetch_text.post_with_retry(http, url, body, {'Content-Type': 'application/json',
                                                         'Accept': 'application/json'}, sleep)
    if reply.status in (401, 403):
        raise fetch_text.Unavailable('GovInfo refused this server\'s key (%d).' % reply.status,
                                     'govinfo')
    if reply.status != 200:
        raise fetch_text.Unavailable('GovInfo\'s search answered %d.' % reply.status, 'govinfo')
    try:
        payload = json.loads(reply.body.decode('utf-8'))
    except ValueError:
        raise fetch_text.Unavailable('GovInfo sent something that is not JSON.', 'govinfo')
    return matches_from(payload, limit)
