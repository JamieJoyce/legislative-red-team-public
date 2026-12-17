"""The fetcher: the official text of a measure, from GovInfo or Congress.gov.

Roadmap M2 steps 2 and 4, for analysing a bill from a link or a number
(docs/spec-live-analysis.md section 3).

  official_text(value) -> Fetched(text, source)

`value` is what the reader typed: a congress.gov or govinfo.gov link, or a bill
number. `api/identify.py` turns it into an identifier and confirms it; this
module gets the text, stores it, and converts it into the text the intake reads.

Where the text comes from, in order
-----------------------------------
1. GovInfo's bill XML, `content/pkg/BILLS-.../xml/BILLS-....xml`.
2. Congress.gov's copy of the same XML.
3. GovInfo's plain text (the `<pre>` page GPO publishes).
4. Congress.gov's plain text.

Bill XML first, because it marks every unit (`api/bill_xml.py`). PDF is not
tried: version 1 cannot read PDF, and both services publish the XML and the
plain text of the same version. A file is accepted only if it is the version
asked for: the address it was finally served from still names the GPO package,
and an XML file's own header names the same Congress and number.

What is stored, and that it never changes (step 2)
--------------------------------------------------
The file is stored exactly as retrieved, once, by the SHA-256 hash of its
bytes, in the content-addressed object store (`infra/object_store.py`,
decision D4). Beside it a retrieval record, also stored by its own hash, says
where it came from: the source, the source's own identifier (the GPO package
name), the address, the retrieval time, the hash, the size and the format. A
stored file and a stored record can never change, because different bytes
would have a different name. A newer version of the measure is a different text
version identifier, so it is a new record, and nothing earlier is touched.

A version already retrieved is read from the store, not fetched again: an
official text version does not change once published. A correction GPO
republishes under the same package name would not be noticed here; noticing it
is the daily sync's job (roadmap M2 step 2), which is not built.

The index of what has been retrieved is a folder of empty files,
`var/sources/<text_version_id>/<retrieved_at>-<record hash>`, written once and
never changed. LRT_SOURCE_DIR moves it, as LRT_OBJECT_DIR moves the objects.

When a service is down (decided November 18, 2026, for the project lead to
confirm; see `api/README.md`)
-------------------------------------------------------------------------
- Each request is tried twice, a second and a half apart, with a 30 second
  timeout. A 429 (rate limited), a 5xx or no answer is "not answering".
- Congress.gov not answering: the measure is confirmed through GovInfo
  instead. With a version, GovInfo's file for that package is the
  confirmation; without one, GovInfo's link service, which answers with the
  newest version's file. Either way the file's own header must name the
  measure asked for. The source record says which service confirmed it.
- A version already stored is used without asking either service.
- Neither answering: `Unavailable`, which the API answers with 503 and a
  message saying to try again or paste the text. Nothing is guessed, and no run
  is started.

When the text is large
----------------------
A fetched text has no length cap, as pasted text has none (roadmap M1 step 4).
The API's MAX_REQUEST_CHARACTERS guards the body a client sends and does not
apply to a fetched text. The only limit here is MAX_DOWNLOAD_BYTES on one file
as it is downloaded, set far above any bill (the largest omnibus bills are
around 10 MB of XML), so that a service sending something that is not a bill
cannot fill the server's memory. Over it, `TooLarge`, answered with 413, and
nothing is stored.

Standard library only. The key comes from `api/keys.py` at the moment of each
request and goes nowhere else: it is sent in a header, never in an address,
so it cannot end up in a stored record, a log line or an error message.
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bill_xml  # noqa: E402
import identify  # noqa: E402
import keys  # noqa: E402
from infra.object_store import ObjectStore  # noqa: E402
from infra.paths import shared_var  # noqa: E402  (D123)

USER_AGENT = 'legislative-red-team/1 (official bill text fetcher)'
TIMEOUT_SECONDS = 30
ATTEMPTS = 2
RETRY_WAIT_SECONDS = 1.5
MAX_DOWNLOAD_BYTES = 64 * 1024 * 1024

CONGRESS_API = 'https://api.congress.gov/v3'
GOVINFO = 'https://www.govinfo.gov'
CONGRESS_SITE = 'https://www.congress.gov'

# The public demonstration key of api.data.gov, which Congress.gov's API runs
# on. It is not a secret, and it allows only a few requests an hour, so it is a
# last resort for a machine with no key of its own; `key_in_use()` says when it
# is in use.
DEMO_KEY = 'DEMO_KEY'


class Unavailable(Exception):
    """An official service did not answer. The message is for a reader."""

    def __init__(self, message, service=''):
        Exception.__init__(self, message)
        self.message = message
        self.service = service


class TooLarge(Exception):
    def __init__(self, message):
        Exception.__init__(self, message)
        self.message = message


class Response(object):
    def __init__(self, status, url, content_type, body):
        self.status = status
        self.url = url
        self.content_type = content_type or ''
        self.body = body


class Http(object):
    """The network. Tests replace it with a stand-in that answers from fixtures."""

    def get(self, url, headers=None):
        """One GET. A status other than 200 is returned; no answer at all raises Unavailable."""
        request = urllib.request.Request(url, headers=dict({'User-Agent': USER_AGENT},
                                                           **(headers or {})))
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as reply:
                body = reply.read(MAX_DOWNLOAD_BYTES + 1)
                if len(body) > MAX_DOWNLOAD_BYTES:
                    raise TooLarge('The official file is over %d MB, which is more than any bill. '
                                   'Nothing was stored.' % (MAX_DOWNLOAD_BYTES // (1024 * 1024)))
                return Response(reply.status, reply.geturl(),
                                reply.headers.get('Content-Type'), body)
        except urllib.error.HTTPError as answered:
            return Response(answered.code, answered.geturl() if hasattr(answered, 'geturl') else url,
                            answered.headers.get('Content-Type') if answered.headers else '', b'')
        except (urllib.error.URLError, OSError) as problem:
            # The address can carry no key (the key is a header), so it is safe to name.
            raise Unavailable('no answer from %s (%s)' % (_host(url), type(problem).__name__),
                              _host(url))


    def post(self, url, body, headers=None):
        """One POST, for GovInfo's search (roadmap M2 step 3.2). Answers like `get`."""
        request = urllib.request.Request(url, data=body, method='POST',
                                         headers=dict({'User-Agent': USER_AGENT},
                                                      **(headers or {})))
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as reply:
                return Response(reply.status, _host(url), reply.headers.get('Content-Type'),
                                reply.read(MAX_DOWNLOAD_BYTES))
        except urllib.error.HTTPError as answered:
            return Response(answered.code, _host(url),
                            answered.headers.get('Content-Type') if answered.headers else '', b'')
        except (urllib.error.URLError, OSError) as problem:
            # The search address carries the key, so only the host is named.
            raise Unavailable('no answer from %s (%s)' % (_host(url), type(problem).__name__),
                              _host(url))


def _host(url):
    m = re.match(r'^[a-z]+://([^/]+)', url or '')
    return m.group(1) if m else url


def _answering(response):
    return response.status < 500 and response.status != 429


def get_with_retry(http, url, headers=None, sleep=time.sleep):
    """GET, tried ATTEMPTS times while the service is not answering."""
    last = None
    for attempt in range(ATTEMPTS):
        if attempt:
            sleep(RETRY_WAIT_SECONDS)
        try:
            response = http.get(url, headers)
        except Unavailable as problem:
            last = problem
            continue
        if _answering(response):
            return response
        last = Unavailable('%s answered %d' % (_host(url), response.status), _host(url))
    raise last


# GovInfo's search answers 429 to a burst of searches (measured November 30,
# 2026), so it is asked more times than a GET, waiting longer each time.
SEARCH_ATTEMPTS = 4


def post_with_retry(http, url, body, headers=None, sleep=time.sleep):
    """POST, tried SEARCH_ATTEMPTS times while the service is not answering (GovInfo's search)."""
    last = None
    for attempt in range(SEARCH_ATTEMPTS):
        if attempt:
            sleep(RETRY_WAIT_SECONDS * attempt)
        try:
            response = http.post(url, body, headers)
        except Unavailable as problem:
            last = problem
            continue
        if _answering(response):
            return response
        last = response
    if isinstance(last, Unavailable):
        raise last
    return last


# --------------------------------------------------------------- Congress.gov

def key_in_use():
    """Which key the Congress.gov API is called with: a name, never the key."""
    for name in ('congress_gov', 'api_data_gov'):
        if keys.is_present(name):
            return name
    return 'demo'


def _api_key():
    for name in ('congress_gov', 'api_data_gov'):
        if keys.is_present(name):
            return keys.read(name)
    return DEMO_KEY


class CongressApi(object):
    """The Congress.gov API, as `identify.confirm` asks it."""

    def __init__(self, http, sleep=time.sleep):
        self.http = http
        self.sleep = sleep

    def get(self, path):
        url = CONGRESS_API + path + '?format=json'
        try:
            reply = get_with_retry(self.http, url, {'X-Api-Key': _api_key(),
                                                    'Accept': 'application/json'}, self.sleep)
        except Unavailable as problem:
            raise Unavailable('Congress.gov is not answering (%s).' % problem.message,
                              'congress.gov')
        if reply.status == 404:
            return None
        if reply.status in (401, 403):
            raise Unavailable('Congress.gov refused this server\'s key (%d).' % reply.status,
                              'congress.gov')
        if reply.status != 200:
            raise Unavailable('Congress.gov answered %d.' % reply.status, 'congress.gov')
        try:
            return json.loads(reply.body.decode('utf-8'))
        except ValueError:
            raise Unavailable('Congress.gov sent something that is not JSON.', 'congress.gov')


# ------------------------------------------------------------ where files live

def package_urls(resolved):
    """The files to try, in order: (source, format, address)."""
    pkg = resolved.package_id
    congress_dir = '%s/%d/bills/%s%d/' % (CONGRESS_SITE, resolved.congress, resolved.type,
                                          resolved.number)
    return [
        ('govinfo', 'bill_dtd_xml', '%s/content/pkg/%s/xml/%s.xml' % (GOVINFO, pkg, pkg)),
        ('congress.gov', 'bill_dtd_xml', resolved.formats.get('xml') or congress_dir + pkg + '.xml'),
        ('govinfo', 'text_fallback', '%s/content/pkg/%s/html/%s.htm' % (GOVINFO, pkg, pkg)),
        ('congress.gov', 'text_fallback', resolved.formats.get('htm') or congress_dir + pkg + '.htm'),
    ]


def _names_package(url, pkg, legacy=None):
    """Whether a file was served from an address naming its package, not an error page.

    `legacy` is the name a file from before the 103rd Congress has instead,
    which leaves the Congress out (identify.LEGACY_PACKAGE).
    """
    url = (url or '').lower()
    if pkg.lower() in url:
        return True
    return bool(legacy) and (legacy.lower() + '.') in url


def _matches(header, resolved):
    """Whether an XML file's own header names the measure asked for."""
    if header.get('congress') not in (None, resolved.congress):
        return False
    printed = re.sub(r'[^a-z0-9]', '', (header.get('legis_num') or '').lower())
    return printed == re.sub(r'[^a-z0-9]', '', identify.TYPES[resolved.type][0].lower()) + str(resolved.number)


def accept(fmt, response, resolved):
    """The file's text for the intake, or None when it is not the version asked for."""
    legacy = resolved.legacy_package_id if resolved.congress < 103 else None
    if response.status != 200 or not _names_package(response.url, resolved.package_id, legacy):
        return None
    if fmt == 'bill_dtd_xml':
        try:
            if not _matches(bill_xml.parse_header(response.body), resolved):
                return None
            return bill_xml.render(response.body)
        except bill_xml.NotBillXml:
            return None
    return text_from_page(response.body)


def text_from_page(body):
    """GPO's plain text page: the `<pre>` block, without the banner above `<DOC>`."""
    try:
        page = body.decode('utf-8')
    except UnicodeDecodeError:
        page = body.decode('latin-1')
    m = re.search(r'<pre[^>]*>(.*)</pre>', page, re.S | re.I)
    if not m:
        return None
    text = html.unescape(m.group(1))
    if '<DOC>' in text:
        text = text.split('<DOC>', 1)[1]
    text = re.sub(r'\s*<all>\s*$', '', text).strip()      # GPO's end-of-document mark
    return text + '\n' if text else None


# ------------------------------------------------------- the store and its index

class SourceIndex(object):
    """What has been retrieved for each text version. Written once per retrieval, never changed."""

    def __init__(self, folder=None):
        self.folder = folder or os.environ.get('LRT_SOURCE_DIR') or shared_var('sources')

    def add(self, text_version_id, retrieved_at, record_key):
        folder = os.path.join(self.folder, text_version_id)
        os.makedirs(folder, exist_ok=True)
        stamp = re.sub(r'[^0-9TZ]', '', retrieved_at)
        path = os.path.join(folder, '%s-%s' % (stamp, record_key))
        if not os.path.exists(path):
            with open(path, 'w'):
                pass
            os.chmod(path, 0o444)

    def latest(self, text_version_id):
        """The hash of the newest retrieval record of this version, or None."""
        folder = os.path.join(self.folder, text_version_id)
        if not os.path.isdir(folder):
            return None
        names = sorted(n for n in os.listdir(folder) if re.match(r'^[0-9TZ]+-[0-9a-f]{64}$', n))
        return names[-1].split('-', 1)[1] if names else None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class Fetched(object):
    """The text the intake reads, and where it came from."""

    def __init__(self, text, source):
        self.text = text
        self.source = source


def _record(resolved, origin, fmt, response, key, retrieved_at):
    record = resolved.describe()
    record.update({
        'kind': 'retrieval',
        'source': origin,
        'source_id': resolved.package_id,
        'url': response.url,
        'format': fmt,
        'mime_type': response.content_type.split(';')[0].strip(),
        'bytes': len(response.body),
        'sha256': key,
        'retrieved_at': retrieved_at,
    })
    return record


def _published(record, record_key, reused):
    """The source as an analysis records it (D105: an official text is public)."""
    out = dict(record)
    out.pop('kind', None)
    out['record'] = record_key
    out['public'] = True
    out['library'] = 'automatic: official public text (D105)'
    out['reused'] = reused
    return out


def _from_store(store, index, text_version_id):
    record_key = index.latest(text_version_id)
    if not record_key or not store.has(record_key):
        return None
    record = json.loads(store.get(record_key).decode('utf-8'))
    data = store.get(record['sha256'])
    if record['format'] == 'bill_dtd_xml':
        text = bill_xml.render(data)
    else:
        text = text_from_page(data)
    return Fetched(text, _published(record, record_key, True))


def _confirm_through_govinfo(wanted, http, sleep):
    """Congress.gov is down: confirm with GovInfo's own file of the measure.

    Returns (Resolved, response) with the XML already downloaded, or raises
    Unavailable. GovInfo not having the file is not proof the measure does not
    exist, so it is never reported as "no such bill".
    """
    if wanted.version:
        pkg = 'BILLS-%d%s%d%s' % (wanted.congress, wanted.type, wanted.number, wanted.version)
        url = '%s/content/pkg/%s/xml/%s.xml' % (GOVINFO, pkg, pkg)
    else:
        url = '%s/link/bills/%d/%s/%d?link-type=xml' % (GOVINFO, wanted.congress, wanted.type,
                                                       wanted.number)
    try:
        response = get_with_retry(http, url, None, sleep)
    except Unavailable:
        response = None
    version = identify.version_of_url(response.url) if response is not None else None
    if response is None or response.status != 200 or not version:
        raise Unavailable('Congress.gov is not answering, and GovInfo could not confirm %s '
                          'either, so nothing was started. Try again in a few minutes, or paste '
                          'the text.' % wanted.citation, 'congress.gov')
    resolved = identify.Resolved(wanted, version, confirmed_by='govinfo')
    try:
        header = bill_xml.parse_header(response.body)
    except bill_xml.NotBillXml:
        header = {}
    if not _matches(header, resolved):
        raise Unavailable('Congress.gov is not answering, and the file GovInfo sent for %s does '
                          'not name it, so nothing was started.' % wanted.citation, 'govinfo')
    title = ''
    try:
        root = bill_xml.parse(response.body)
        found = root.find('form/official-title')
        title = bill_xml.inline(found).strip() if found is not None else ''
    except bill_xml.NotBillXml:
        pass
    resolved.title = title
    resolved.version_name = (header.get('stage') or '').replace('-', ' ')
    return resolved, response


def official_text(value, http=None, store=None, index=None, today=None, sleep=time.sleep,
                  clock=now_utc):
    """Resolve, confirm, fetch, store and convert. Returns Fetched.

    Raises identify.Unresolvable (the input names no measure we can confirm),
    Unavailable (the services are not answering) or TooLarge.
    """
    http = http or Http()
    store = store or ObjectStore()
    index = index or SourceIndex()
    wanted = identify.parse(value, today)
    if isinstance(wanted, identify.LawWanted):
        # Roadmap M2 step 3.3: a law number becomes the measure that enacted it.
        try:
            wanted = identify.resolve_law(wanted, CongressApi(http, sleep))
        except Unavailable as down:
            raise Unavailable('%s Laws are looked up through Congress.gov, so nothing was '
                              'started. Try again in a few minutes, or give the bill number.'
                              % down.message, down.service)

    if wanted.version:
        kept = _from_store(store, index, '%s-%s' % (wanted.measure_id, wanted.version))
        if kept is not None:
            return kept

    prefetched = None
    try:
        resolved = identify.confirm(wanted, CongressApi(http, sleep))
    except Unavailable:
        resolved, prefetched = _confirm_through_govinfo(wanted, http, sleep)

    kept = _from_store(store, index, resolved.text_version_id)
    if kept is not None:
        return kept

    tried = []
    for origin, fmt, url in package_urls(resolved):
        if prefetched is not None and origin == 'govinfo' and fmt == 'bill_dtd_xml':
            response = prefetched
        else:
            try:
                response = get_with_retry(http, url, None, sleep)
            except Unavailable as problem:
                tried.append(problem.message)
                continue
        text = accept(fmt, response, resolved)
        if text is None:
            tried.append('%s %s: not the text of %s' % (origin, fmt, resolved.package_id))
            continue
        retrieved_at = clock()
        key = store.put(response.body)
        record = _record(resolved, origin, fmt, response, key, retrieved_at)
        record_key = store.put(json.dumps(record, sort_keys=True, ensure_ascii=False).encode('utf-8'))
        index.add(resolved.text_version_id, retrieved_at, record_key)
        return Fetched(text, _published(record, record_key, False))

    raise Unavailable('Neither GovInfo nor Congress.gov sent the text of %s (%s), so nothing '
                      'was started. Try again in a few minutes, or paste the text.'
                      % (resolved.citation, '; '.join(tried)), 'govinfo')
