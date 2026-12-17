"""A link to a house.gov or senate.gov page: the bills it names, for the reader to choose from.

Roadmap M2 step 3.4, as the project lead narrowed it: "No, cut a news page"
(D162), "Yes - to finding legislation from senate and house websites" (D163),
and "bill numbers and names" with Claude's recommendations accepted (D164).
`identify.parse_link` reads congress.gov and govinfo.gov links by their address
and sends a link to a page on house.gov or senate.gov (or a subdomain, such as a
member's site or clerk.house.gov) here; a link to any other site is refused.
This module fetches the page, finds the bills it names, and answers with every
one it can confirm, for the reader to choose, as a title does (D150). Nothing is
chosen for the reader, even when the page names one bill, and nothing found is
held back (D164).

What counts as a bill named on the page, in the order found:
  1. a link on the page to a bill on congress.gov or govinfo.gov, read by its
     address exactly as the bill field reads one;
  2. a bill number written in the page's words ("H.R. 9694", "S.J.Res. 12"),
     confirmed through the Congress.gov API. It is read as the current
     Congress. When the page names exactly one Congress ("118th Congress") and
     it is another, that Congress is offered too. Each choice says where its
     Congress came from (D164);
  3. a bill's name written in the page's words ("the Illegal War Refund Act"),
     looked up with the title search (api/title_search.py). Only measures whose
     title is that name are offered, ignoring case, punctuation, a leading
     "The", a closing year ("of 2026") and a lead-in before a colon ("No Veteran
     Left Behind: Housing Retention Act"). A name that finds no such measure is
     reported back, not dropped silently (D164).

The page is someone else's, chosen by whoever typed the link, so it is fetched
with care: only http and https on their usual ports, only house.gov and
senate.gov hosts whose every address is on the public internet (never this
machine or a private network), the connection made to the address that was
checked, every redirect checked the same way, at most MAX_REDIRECTS of them,
MAX_PAGE_BYTES read, the whole fetch finished within TIMEOUT_SECONDS, and
nothing in the page run or stored. Standard library only.
"""
import html
import http.client
import ipaddress
import re
import socket
import ssl
import time
import urllib.parse

from concurrent.futures import ThreadPoolExecutor

import fetch_text
import identify
import title_search

# Lookups for one page run this many at a time, so a page naming many bills is
# answered in the time of a few. Claude's engineering number: GovInfo's search
# takes seconds a call and answered 429 (too many requests) to 8 at once on
# November 30, 2026. Every lookup still runs, and a 429 is asked again after a
# wait; this changes only how long the reader waits, not what is found.
LOOKUP_WORKERS = 4
MAX_PAGE_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
# The whole fetch, every redirect and every byte of the body together, must finish
# within this many seconds, so a server that sends slowly cannot hold the request.
TIMEOUT_SECONDS = 20
READ_CHUNK = 64 * 1024
PORTS = {'http': 80, 'https': 443}


class PageRefused(identify.Unresolvable):
    """The page cannot be read. The message says why, for a reader."""


# ------------------------------------------------------------ fetching with care

def public_addresses(host, resolve=socket.getaddrinfo):
    """Every address `host` resolves to, or PageRefused if any is not on the public internet."""
    try:
        infos = resolve(host, None, 0, socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError):
        raise PageRefused('No site answers at %s. Check the link.' % host, 'no_such_site')
    addresses = []
    for info in infos:
        try:
            address = ipaddress.ip_address(info[4][0].split('%')[0])
        except ValueError:
            continue
        if not address.is_global or address.is_multicast:
            raise PageRefused('That link points to a private address, which is not read.',
                              'private_address')
        addresses.append(str(address))
    if not addresses:
        raise PageRefused('No site answers at %s. Check the link.' % host, 'no_such_site')
    return addresses


def checked(url):
    """(scheme, host, port, path) for a link that may be fetched, or PageRefused."""
    parts = urllib.parse.urlsplit(url)
    scheme = (parts.scheme or '').lower()
    if scheme not in PORTS or not parts.hostname:
        raise PageRefused('That is not a web link.', 'not_a_link')
    if parts.username or parts.password:
        raise PageRefused('A link with a user name or password in it is not read.', 'not_a_link')
    try:
        port = parts.port or PORTS[scheme]
    except ValueError:
        raise PageRefused('That is not a web link.', 'not_a_link')
    if port != PORTS[scheme]:
        raise PageRefused('Only pages on the usual web ports are read.', 'unusual_port')
    if not identify.chamber_site(parts.hostname):
        raise PageRefused('Only pages on house.gov and senate.gov are read for the bills they '
                          'name. Give the bill number or its title instead.', 'unsupported_site')
    path = parts.path or '/'
    if parts.query:
        path += '?' + parts.query
    return scheme, parts.hostname.lower(), port, path


class _PinnedHttps(http.client.HTTPSConnection):
    """HTTPS to an address already checked, with the certificate checked for the host's name."""

    def __init__(self, host, address, **kw):
        http.client.HTTPSConnection.__init__(self, host, context=ssl.create_default_context(), **kw)
        self._address = address

    def connect(self):
        sock = socket.create_connection((self._address, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


class _PinnedHttp(http.client.HTTPConnection):
    def __init__(self, host, address, **kw):
        http.client.HTTPConnection.__init__(self, host, **kw)
        self._address = address

    def connect(self):
        self.sock = socket.create_connection((self._address, self.port), self.timeout)


class PageHttp(object):
    """GET a page someone else chose. Tests replace `resolve` and `open`."""

    def __init__(self, resolve=socket.getaddrinfo, clock=time.monotonic):
        self.resolve = resolve
        self.clock = clock
        self.deadline = None

    def remaining(self):
        """Seconds left before the whole fetch's deadline; socket.timeout once it has passed."""
        if self.deadline is None:
            return TIMEOUT_SECONDS
        left = self.deadline - self.clock()
        if left <= 0:
            raise socket.timeout('the page took longer than %d seconds' % TIMEOUT_SECONDS)
        return left

    def open(self, scheme, host, address, port, path):
        """(status, headers dict lowercased, body) from one request, no redirect followed."""
        kind = _PinnedHttps if scheme == 'https' else _PinnedHttp
        conn = kind(host, address, port=port, timeout=self.remaining())
        try:
            conn.request('GET', path, headers={'User-Agent': fetch_text.USER_AGENT,
                                               'Accept': 'text/html, text/plain;q=0.9'})
            reply = conn.getresponse()
            headers = dict((k.lower(), v) for k, v in reply.getheaders())
            chunks, size = [], 0
            while size <= MAX_PAGE_BYTES:
                conn.sock.settimeout(self.remaining())
                chunk = reply.read1(min(READ_CHUNK, MAX_PAGE_BYTES + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            return reply.status, headers, b''.join(chunks)
        finally:
            conn.close()

    def get(self, url):
        """The page's (final url, content type, body). Raises PageRefused or fetch_text.Unavailable."""
        self.deadline = self.clock() + TIMEOUT_SECONDS
        for _hop in range(MAX_REDIRECTS + 1):
            scheme, host, port, path = checked(url)
            address = public_addresses(host, self.resolve)[0]
            try:
                status, headers, body = self.open(scheme, host, address, port, path)
            except (OSError, http.client.HTTPException, ssl.SSLError) as problem:
                raise fetch_text.Unavailable('no answer from %s (%s)'
                                             % (host, type(problem).__name__), host)
            if status in (301, 302, 303, 307, 308) and headers.get('location'):
                url = urllib.parse.urljoin(url, headers['location'])
                continue
            if status != 200:
                raise PageRefused('That page answered %d, so it could not be read for a bill '
                                  'number.' % status, 'page_not_read')
            if len(body) > MAX_PAGE_BYTES:
                raise PageRefused('That page is too large to read for a bill number.',
                                  'page_not_read')
            return url, headers.get('content-type', ''), body
        raise PageRefused('That link redirects too many times to be read.', 'page_not_read')


# ---------------------------------------------------------- reading the page

def page_text(body, content_type=''):
    """The words of an HTML or plain text page, and the links on it. PageRefused for anything else."""
    kind = (content_type or '').split(';')[0].strip().lower()
    if kind and kind not in ('text/html', 'application/xhtml+xml', 'text/plain'):
        raise PageRefused('That link is not a web page, so it could not be read for a bill '
                          'number. Give the bill number, or paste the text.', 'page_not_read')
    charset = re.search(r'charset=([\w-]+)', content_type or '', re.I)
    try:
        page = body.decode(charset.group(1) if charset else 'utf-8', errors='replace')
    except LookupError:
        page = body.decode('utf-8', errors='replace')
    if kind == 'text/plain':
        return page, []
    links = [html.unescape(h) for h in re.findall(r'''<a\b[^>]*?\bhref\s*=\s*["']([^"']+)["']''',
                                                   page, re.I)]
    page = re.sub(r'(?is)<(script|style|noscript|template)\b.*?</\1\s*>', ' ', page)
    page = re.sub(r'(?s)<!--.*?-->', ' ', page)
    page = re.sub(r'<[^>]+>', ' ', page)
    return re.sub(r'\s+', ' ', html.unescape(page)), links


# A bill number in running text. Not after a letter or a period, so "U.S. 456"
# (a Supreme Court reporter) is not read as "S. 456". A hyphen may join the
# two, as press releases write it ("HR-4405", "H.R.-4405").
WRITTEN = re.compile(
    r'(?<![A-Za-z.])(?P<type>H\.\s?R\.?|S\.|H\.\s?J\.\s?Res\.?|S\.\s?J\.\s?Res\.?|'
    r'H\.\s?Con\.\s?Res\.?|S\.\s?Con\.\s?Res\.?|H\.\s?Res\.?|S\.\s?Res\.?|HR|HJRES|SJRES|'
    r'HCONRES|SCONRES|HRES|SRES)[\s-]?(?P<number>\d{1,5})\b')
CONGRESS_NAMED = re.compile(r'\b(\d{2,3})(?:st|nd|rd|th)\s+Congress\b', re.I)


def candidates(text, links, today=None):
    """Wanted measures in the order the page gives them, each once, and how each was found."""
    out, seen = [], set()

    def add(wanted, how):
        if wanted.measure_id not in seen:
            seen.add(wanted.measure_id)
            out.append((wanted, how))

    for link in links:
        if not re.match(r'^https?://(www\.)?(congress|govinfo)\.gov/', link, re.I):
            continue
        try:
            add(identify.parse_link(link, today), 'Linked from the page.')
        except (identify.Unresolvable, identify.PageGiven):
            continue
    current = identify.current_congress(today)
    named = set(int(c) for c in CONGRESS_NAMED.findall(text or ''))
    page_congress = named.pop() if len(named) == 1 else None
    for m in WRITTEN.finditer(text or ''):
        kind = re.sub(r'[^a-z]', '', m.group('type').lower())
        if kind not in identify.TYPES:
            continue
        number = m.group('number')
        if page_congress == current:
            add(identify.Wanted(current, kind, number, congress_given=True, given=m.group(0)),
                'Named on the page, which says the %s Congress.' % _ordinal(current))
            continue
        if page_congress:
            add(identify.Wanted(page_congress, kind, number, congress_given=True,
                                given=m.group(0)),
                'Named on the page, which says the %s Congress.' % _ordinal(page_congress))
        add(identify.Wanted(current, kind, number, congress_given=False, given=m.group(0)),
            'Named on the page without a Congress; read as the current one, the %s.'
            % _ordinal(current))
    return out


def _ordinal(n):
    n = int(n)
    suffix = 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return '%d%s' % (n, suffix)


# ------------------------------------------------------------ bill names

ACT = re.compile(r'\bAct\b(?:\s+of\s+(?:19|20)\d\d)?')
# Small words a bill's name may hold between its capitalized words.
JOINING = frozenset('of and for the to in on a an with from by at or against'.split())
NAME_WORD = re.compile(r"^(?:[A-Z][\w'\u2019&-]*|[A-Z](?:\.[A-Z])+\.?|\d[\w-]*)$")
BEFORE = 200


def bill_names(text):
    """The bills' names a page writes ("the Illegal War Refund Act"), in order, each once.

    A name is a run of capitalized words, with small joining words between
    them, that ends in "Act" and perhaps a year. "The" begins it but is not
    part of it. Each name comes with its shorter forms, dropping words from the
    front, since the run can take in words before the name itself
    ("Senator Cornyn's FOIA Clarification Act").
    """
    out, seen = [], set()
    for m in ACT.finditer(text or ''):
        words = text[max(0, m.start() - BEFORE):m.start()].rstrip().split(' ')
        if m.start() - BEFORE > 0:
            words = words[1:]
        chain = []
        for word in reversed(words):
            if word in ('The', 'Act') or not (NAME_WORD.match(word) or (chain and word in JOINING)):
                break
            chain.insert(0, word)
        while chain and (chain[0].lower() in JOINING or chain[0].isdigit()):
            chain.pop(0)
        if not chain:
            continue
        name = ' '.join(chain + [m.group(0)])
        key = same_title_key(name)
        if key in seen:
            continue
        seen.add(key)
        forms = [' '.join(chain[i:] + [m.group(0)]) for i in range(len(chain))
                 if chain[i].lower() not in JOINING and not chain[i].isdigit()]
        out.append((name, forms))
    return out


def same_title_key(title):
    """A title as compared with a name: lower case, no punctuation, no leading "the" or year."""
    t = (title or '').lower().replace('\u2019', "'")
    t = re.sub(r"[^a-z0-9' ]+", ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'^the ', '', t)
    t = re.sub(r' of (19|20)\d\d$', '', t)
    return t


def has_title(match_title, name):
    """True when a measure's title is the name, whole or after a lead-in ending in a colon."""
    want = same_title_key(name)
    title = match_title or ''
    return want in (same_title_key(title), same_title_key(title.split(':')[-1]))


def measures_named(name, forms, search):
    """(the form that matched, its measures), trying the name's shorter forms in turn.

    With no match, (the name as said back to the reader, []): the part after the
    last lower-case "the" in it, since the run can take in the sentence before
    the name ("Khanna Introduces the Illegal War Refund Act").
    """
    for form in forms:
        found = [m for m in search(form) if has_title(m['title'], form)]
        if found:
            return form, found
    return said(name), []


def said(name):
    """The name from its last "the" that follows a capitalized word, not a small joining word.

    "Khanna Introduces the Illegal War Refund Act" is said as "Illegal War Refund
    Act"; "Department of the Interior Act" is kept whole.
    """
    words = name.split(' ')
    for i in range(len(words) - 2, 0, -1):
        if words[i] == 'the' and words[i - 1].lower() not in JOINING and len(words) - i - 1 >= 2:
            return ' '.join(words[i + 1:])
    return name


# ------------------------------------------------------------ the answer

def matches(url, http=None, api=None, today=None, search=None):
    """The bills a page names, confirmed: {'matches': [...], 'unmatched': [names]}.

    Matches are in the shape of a title match (api/title_search.py), each with a
    note saying how it was found. `unmatched` lists the bills' names the page
    gives that no measure has as its title. Raises PageRefused (the page cannot
    be read, or names no bill that can be found) or fetch_text.Unavailable (the
    page, Congress.gov or GovInfo does not answer).
    """
    http = http or PageHttp()
    api = api or fetch_text.CongressApi(fetch_text.Http())
    search = search or (lambda title: title_search.search(title, limit=title_search.PAGE_SIZE))
    _final, content_type, body = http.get(url)
    text, links = page_text(body, content_type)
    found = candidates(text, links, today)
    names = bill_names(text)
    if not found and not names:
        raise PageRefused('That page names no bill or resolution by its number or its name. '
                          'Give the bill number or its title instead.', 'no_bill_on_page')

    def confirm(item):
        wanted, how = item
        bill = (api.get('/bill/%d/%s/%d' % (wanted.congress, wanted.type, wanted.number))
                or {}).get('bill')
        if not bill:
            return None
        return {'measure_id': wanted.measure_id, 'congress': wanted.congress,
                'citation': wanted.citation, 'title': (bill.get('title') or '').strip(),
                'date': None, 'note': how}

    with ThreadPoolExecutor(max_workers=LOOKUP_WORKERS) as pool:
        numbered = list(pool.map(confirm, found))
        by_name = list(pool.map(lambda n: measures_named(n[0], n[1], search), names))
    out, seen = [], set()
    for entry in numbered:
        if entry and entry['measure_id'] not in seen:
            seen.add(entry['measure_id'])
            out.append(entry)
    unmatched = []
    for name, measures in by_name:
        if not measures:
            unmatched.append(name)
        for m in measures:
            if m['measure_id'] in seen:
                continue
            seen.add(m['measure_id'])
            out.append({'measure_id': m['measure_id'], 'congress': m['congress'],
                        'citation': m['citation'], 'title': m['title'], 'date': m['date'],
                        'note': 'Named on the page as the %s.' % name})
    if not out:
        if unmatched:
            raise PageRefused('That page names %s, but no bill with that title was found. Give '
                              'the bill number instead.' % listed(unmatched), 'no_bill_on_page')
        raise PageRefused('The bill numbers on that page are not ones Congress.gov has. Give '
                          'the bill number with its Congress, such as "S. 5653 (119th '
                          'Congress)".', 'no_bill_on_page')
    return {'matches': out, 'unmatched': unmatched}


def listed(names):
    names = ['the ' + n for n in names]
    if len(names) == 1:
        return names[0]
    return ', '.join(names[:-1]) + ' and ' + names[-1]
