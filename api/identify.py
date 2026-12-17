"""The resolver: a link or a bill number becomes a canonical identifier.

Roadmap M2 step 3: "Every input becomes an identifier before anything else
happens." This module does substeps 3.1 (a bill number) and 3.4 for links on
congress.gov and govinfo.gov, and leaves the rest for later, each refused with
a message that says so rather than guessed at:

  - a short or popular title (3.2) raises TitleGiven, and api/title_search.py
    finds the matches for the reader to choose from;
  - a U.S. Code citation (3.3) raises CodeCitationGiven, and
    api/code_citation.py lists the public laws in the section's source credit
    for the reader to choose from; a public law number (3.3) is read here as a
    LawWanted, which `resolve_law` turns into the measure that enacted it;
  - a link to a page on house.gov or senate.gov (the rest of 3.4, D163)
    raises PageGiven, and api/page_link.py reads the page for the bills it
    names, for the reader to choose from; a link to any other site, such as
    a news story, is refused (D162);
  - amendments (119-samdt-1234), which have no bill text of their own.

Uploaded and pasted text (3.5 and 3.6) is the `text` route, as before.

  parse(value)            -> Wanted         reads the input, no network
                             (or LawWanted for a law number)
  resolve_law(law, api)   -> Wanted         the measure that enacted a law
  confirm(wanted, api)    -> Resolved       checks it with the Congress.gov API

Identifiers are those of docs/spec-data-schema.md: a measure is 119-hr-9694,
a text version adds the GPO version code, 119-hr-9694-ih. Lower case, stable,
readable in a link. Standard library only.
"""
import datetime
import re
import urllib.parse


class TitleGiven(Exception):
    """The input reads as a title, not a link or a number (roadmap M2 step 3.2).

    Not a refusal: the caller searches the titles and shows the matches.
    """

    def __init__(self, query):
        Exception.__init__(self, query)
        self.query = query


NUMBER_INSIDE = re.compile(
    r'(?:^|[^a-z])(?:h\.?\s*r|s|h\.?\s*j\.?\s*res|s\.?\s*j\.?\s*res|h\.?\s*con\.?\s*res'
    r'|s\.?\s*con\.?\s*res|h\.?\s*res|s\.?\s*res)\.?\s*\d{1,5}\b', re.I)


def looks_like_title(value):
    """Two or more words with letters in them, and no bill number inside.

    An input that holds a bill number but does not read as one (two congresses
    given, say) is refused with the reason, not searched as a title.
    """
    if NUMBER_INSIDE.search(value or ''):
        return False
    words = re.findall(r'[A-Za-z]{2,}', value or '')
    return len(words) >= 2


class PageGiven(Exception):
    """A link to a page on house.gov or senate.gov (roadmap M2 step 3.4, D163).

    Not a refusal: the caller reads the page for the bills it names
    (api/page_link.py) and the reader picks one.
    """

    def __init__(self, url):
        Exception.__init__(self, url)
        self.url = url


class CodeCitationGiven(Exception):
    """The input is a U.S. Code citation (roadmap M2 step 3.3).

    Not a refusal: the caller lists the public laws behind the section and the
    reader picks one. `title` and `section` are as the Code numbers them.
    """

    def __init__(self, title, section, given):
        Exception.__init__(self, given)
        self.title = title
        self.section = section
        self.given = given


# "5 U.S.C. 552", "5 USC 552(b)(3)", "5 U.S.C. § 552a", "42 U.S.C. sec. 2000e-2",
# "usc-5-552" (the data schema's identifier). A subsection is read as its section.
CODE_CITATION = re.compile(
    r'^(?P<title>\d{1,2})\s*u\.?\s*s\.?\s*c\.?\s*(?:a\.?\s*)?(?:\u00a7+|secs?\.?|sections?)?\s*'
    r'(?P<section>\d+[a-z]*(?:[-\u2013]\d+[a-z]*)*)\s*(?:\(.*|et\.?\s+seq\.?)?\s*$', re.I)
CODE_ID = re.compile(r'^usc-(?P<title>\d{1,2})-(?P<section>\d+[a-z]*(?:-\d+[a-z]*)*)$', re.I)


def code_citation(value):
    """(title, section) for a U.S. Code citation, or None. No appendix titles."""
    raw = (value or '').strip()
    m = CODE_ID.match(raw) or CODE_CITATION.match(raw)
    if not m:
        return None
    return str(int(m.group('title'))), m.group('section').lower().replace('\u2013', '-')


class LawWanted(object):
    """A public or private law number, before Congress.gov names the measure that enacted it."""

    def __init__(self, congress, number, kind='pub', given=''):
        self.congress = int(congress)
        self.number = int(number)
        self.kind = kind
        self.given = given
        self.version = None

    @property
    def law_id(self):
        """The data schema's identifier: pl-119-38, or pvtl-118-1 for a private law."""
        return '%s-%d-%d' % ('pl' if self.kind == 'pub' else 'pvtl', self.congress, self.number)

    @property
    def citation(self):
        return '%s %d-%d' % ('Pub. L.' if self.kind == 'pub' else 'Private Law',
                             self.congress, self.number)

    def __repr__(self):
        return 'LawWanted(%s)' % self.law_id


# "Pub. L. 118-5", "P.L. 118-5", "Public Law 118-5", "Pub. L. No. 118-5", "PL118-5",
# "pl-118-5"; "Private Law 118-1", "Pvt. L. 118-1", "pvtl-118-1".
LAW = re.compile(
    r'^(?:(?P<pub>pl-|p\.?\s*l\.?|pub\.?\s*l\.?|public\s+law)'
    r'|(?P<priv>pvtl-|pvt\.?\s*l\.?|priv\.?\s*l\.?|private\s+law))'
    r'\s*(?:no\.?\s*)?(?P<congress>\d{1,3})\s*[-\u2013]\s*(?P<number>\d{1,4})\s*$', re.I)


def parse_law(value):
    """A LawWanted for a law number, or None when the input is not one."""
    raw = (value or '').strip()
    m = LAW.match(raw)
    if not m:
        return None
    return LawWanted(m.group('congress'), m.group('number'),
                     'pub' if m.group('pub') else 'priv', raw)


class Unresolvable(Exception):
    """The input cannot be turned into a measure. The message says why, for a reader."""

    def __init__(self, message, reason='unresolvable'):
        Exception.__init__(self, message)
        self.message = message
        self.reason = reason


# The eight kinds of measure that have text, by their Congress.gov API code.
TYPES = {
    'hr': ('H.R.', 'house-bill'),
    's': ('S.', 'senate-bill'),
    'hjres': ('H.J.Res.', 'house-joint-resolution'),
    'sjres': ('S.J.Res.', 'senate-joint-resolution'),
    'hconres': ('H.Con.Res.', 'house-concurrent-resolution'),
    'sconres': ('S.Con.Res.', 'senate-concurrent-resolution'),
    'hres': ('H.Res.', 'house-resolution'),
    'sres': ('S.Res.', 'senate-resolution'),
}
FROM_SLUG = dict((slug, code) for code, (_cite, slug) in TYPES.items())
AMENDMENT_SLUGS = ('house-amendment', 'senate-amendment')

# GPO's bill version codes, from GovInfo's list of bill versions. A version
# code outside this list is refused rather than passed on.
VERSIONS = frozenset('''
as ash ath ats cdh cds cph cps eah eas eh eph enr es fah fph fps hdh hds ih iph ips
is lth lts oph ops pap pav pch pcs pp pwah rah ras rch rcs rdh rds re reah renr res
rfh rfs rh rih ris rs rth rts sas sc
'''.split())

PACKAGE = re.compile(r'BILLS-(\d{2,3})(hr|s|hjres|sjres|hconres|sconres|hres|sres)(\d+)([a-z]+)\b', re.I)
CANONICAL = re.compile(r'^(\d{2,3})-(hr|s|hjres|sjres|hconres|sconres|hres|sres)-(\d+)(?:-([a-z]+))?$')
HOSTS = ('congress.gov', 'www.congress.gov', 'govinfo.gov', 'www.govinfo.gov')


def current_congress(today=None):
    """The Congress sitting on `today`. A Congress begins on January 3 of an odd year."""
    today = today or datetime.date.today()
    year = today.year
    if year % 2 == 1 and (today.month, today.day) < (1, 3):
        year -= 1
    return (year - 1789) // 2 + 1


class Wanted(object):
    """What the input asks for, before anything is confirmed."""

    def __init__(self, congress, type_, number, version=None, congress_given=True, given=''):
        self.congress = int(congress)
        self.type = type_
        self.number = int(number)
        self.version = version
        self.congress_given = congress_given
        self.given = given
        # The version to take when none is named and the measure has it: 'enr'
        # for a measure given by its law number (resolve_law), whose enrolled
        # text is the one that became law.
        self.prefer = None

    @property
    def measure_id(self):
        return '%d-%s-%d' % (self.congress, self.type, self.number)

    @property
    def citation(self):
        return '%s %d' % (TYPES[self.type][0], self.number)

    def __repr__(self):
        return 'Wanted(%s%s)' % (self.measure_id, '-' + self.version if self.version else '')


def _version(code, given):
    if code is None:
        return None
    code = code.lower()
    if code not in VERSIONS:
        raise Unresolvable('"%s" is not a version code GPO uses for bill text.' % code,
                           'unknown_version')
    return code


def _from_package(m, given):
    return Wanted(m.group(1), m.group(2).lower(), m.group(3), _version(m.group(4), given),
                  given=given)


CHAMBER_SITES = ('house.gov', 'senate.gov')


def chamber_site(host):
    """True for house.gov, senate.gov and their subdomains (a member's site, clerk.house.gov)."""
    host = (host or '').lower().rstrip('.')
    return any(host == site or host.endswith('.' + site) for site in CHAMBER_SITES)


def parse_link(value, today=None):
    """A congress.gov or govinfo.gov link, read without fetching the page."""
    url = urllib.parse.urlparse(value.strip())
    host = (url.hostname or '').lower()
    if url.scheme not in ('http', 'https') or not host:
        raise Unresolvable('That is not a web link.', 'not_a_link')
    if host not in HOSTS:
        # Roadmap M2 step 3.4: a house.gov or senate.gov page is read for the
        # bills it names (D163); a link to any other site is not (D162).
        if chamber_site(host):
            raise PageGiven(value.strip())
        raise Unresolvable(
            'Only links to congress.gov, govinfo.gov, house.gov and senate.gov can be read. '
            'Give the bill number, such as "S. 5653", or its title instead.',
            'unsupported_site')
    path = urllib.parse.unquote(url.path)
    query = urllib.parse.parse_qs(url.query)

    # A GPO package name says everything, version included, wherever it appears:
    # govinfo.gov/app/details/BILLS-119s5653is, .../content/pkg/BILLS-119s5653is/...,
    # and congress.gov/119/bills/s5653/BILLS-119s5653is.xml.
    m = PACKAGE.search(path)
    if m:
        return _from_package(m, value)

    if host.endswith('congress.gov'):
        parts = [p for p in path.split('/') if p]
        if parts and parts[0] == 'amendment':
            raise Unresolvable('Amendments cannot be analyzed from a link yet; '
                               'give the bill they amend.', 'amendment')
        if len(parts) >= 4 and parts[0] == 'bill':
            cm = re.match(r'^(\d{2,3})(?:st|nd|rd|th)-congress$', parts[1])
            if parts[2] in AMENDMENT_SLUGS:
                raise Unresolvable('Amendments cannot be analyzed from a link yet; '
                                   'give the bill they amend.', 'amendment')
            if cm and parts[2] in FROM_SLUG and parts[3].isdigit():
                version = None
                if len(parts) >= 6 and parts[4] == 'text':
                    version = _version(parts[5], value)
                return Wanted(cm.group(1), FROM_SLUG[parts[2]], parts[3], version, given=value)
    else:
        # govinfo.gov/link/bills/119/s/5653?link-type=html&bill-version=is
        parts = [p for p in path.split('/') if p]
        if (len(parts) >= 5 and parts[0] == 'link' and parts[1] == 'bills'
                and parts[2].isdigit() and parts[3].lower() in TYPES and parts[4].isdigit()):
            version = (query.get('bill-version') or query.get('billversion') or [None])[0]
            return Wanted(parts[2], parts[3].lower(), parts[4], _version(version, value),
                          given=value)
    raise Unresolvable('That link does not point to one bill or resolution. Open the bill on '
                       'congress.gov or govinfo.gov and copy the address of its page.',
                       'not_a_bill_link')


# "H.R. 9694", "HR9694", "h r 9694", "S.J.Res. 5", "H. Con. Res. 1", with an
# optional Congress before or after ("119th Congress", "119") and an optional
# version code after ("S. 5653 IS").
NUMBER = re.compile(
    r'^(?:(?P<c1>\d{2,3})(?:st|nd|rd|th)?(?:\s*congress)?[\s,:]+)?'
    r'(?P<type>h\.?\s*r\.?|s\.?|h\.?\s*j\.?\s*res\.?|s\.?\s*j\.?\s*res\.?|h\.?\s*con\.?\s*res\.?'
    r'|s\.?\s*con\.?\s*res\.?|h\.?\s*res\.?|s\.?\s*res\.?)'
    r'\s*(?P<number>\d{1,5})'
    r'(?:\s*[-\s]\s*(?P<version>[a-z]{2,4}))?'
    r'(?:[\s,]*\(?\s*(?P<c2>\d{2,3})(?:st|nd|rd|th)?(?:\s*congress)?\s*\)?)?\s*$',
    re.I)


def parse_number(value, today=None):
    """A bill number. The current Congress unless one is given (roadmap M2 step 3.1)."""
    raw = value.strip()
    m = CANONICAL.match(raw.lower())
    if m:
        return Wanted(m.group(1), m.group(2), m.group(3), _version(m.group(4), raw), given=raw)
    m = PACKAGE.fullmatch(raw)
    if m:
        return _from_package(m, raw)
    m = NUMBER.match(raw)
    if not m and looks_like_title(raw):
        raise TitleGiven(raw)
    if not m:
        raise Unresolvable(
            'That is not a bill number this version can read. Write it like "H.R. 9694", '
            '"S. 5653" or "S.J.Res. 12", give a congress.gov or govinfo.gov link, or give its '
            'title.', 'not_a_number')
    kind = re.sub(r'[^a-z]', '', m.group('type').lower())
    if kind not in TYPES:
        raise Unresolvable('"%s" is not a kind of measure this version reads.'
                           % m.group('type'), 'not_a_number')
    if m.group('c1') and m.group('c2') and m.group('c1') != m.group('c2'):
        raise Unresolvable('That names two different Congresses.', 'not_a_number')
    congress = m.group('c1') or m.group('c2')
    return Wanted(congress or current_congress(today), kind, m.group('number'),
                  _version(m.group('version'), raw), congress_given=bool(congress), given=raw)


def parse(value, today=None):
    """A link or a bill number, read without any network call."""
    value = (value or '').strip()
    if not value:
        raise Unresolvable('Give a link or a bill number.', 'empty')
    if re.match(r'^[a-z]+://', value, re.I) or re.match(r'^(www\.)?(congress|govinfo)\.gov/', value, re.I):
        if not re.match(r'^[a-z]+://', value, re.I):
            value = 'https://' + value
        return parse_link(value, today)
    law = parse_law(value)
    if law is not None:
        return law
    cited = code_citation(value)
    if cited is not None:
        raise CodeCitationGiven(cited[0], cited[1], value)
    if re.match(r'^(p\.?\s*l\.?|pub\.?\s*l\.?|public\s+law|private\s+law)\s*(no\.?\s*)?\d', value, re.I):
        raise Unresolvable('That is not a law number this version can read. Write it like '
                           '"Pub. L. 118-5": the Congress, a hyphen, then the law\'s number.',
                           'not_a_law')
    if re.search(r'\bu\.?\s*s\.?\s*c\b', value, re.I):
        raise Unresolvable('That is not a U.S. Code citation this version can read. Write it '
                           'like "5 U.S.C. 552": the title, then the section. Appendix titles '
                           'cannot be looked up.', 'not_a_citation')
    return parse_number(value, today)


def resolve_law(law, api):
    """The measure that enacted a law, through the Congress.gov law endpoint (M2 step 3.3).

    Congress.gov answers `/law/{congress}/{pub|priv}/{number}` with the bill that
    became the law. Returns a Wanted for that bill that prefers its enrolled text,
    the version that became law. Congress.gov often lists the enrolled version
    with no date, so "the newest dated version" would pass over it.
    Raises Unresolvable, or fetch_text.Unavailable through `api`.
    """
    bill = (api.get('/law/%d/%s/%d' % (law.congress, law.kind, law.number)) or {}).get('bill')
    if not bill:
        raise Unresolvable('Congress.gov has no %s.' % law.citation, 'not_found')
    kind = (bill.get('type') or '').lower()
    number = str(bill.get('number') or '')
    if kind not in TYPES or not number.isdigit():
        raise Unresolvable('Congress.gov names no bill or resolution that became %s.'
                           % law.citation, 'not_found')
    wanted = Wanted(law.congress, kind, number, None, congress_given=True, given=law.given)
    wanted.prefer = 'enr'
    return wanted


# ------------------------------------------------------------ the confirmed answer

class Resolved(object):
    """A measure and one of its text versions, confirmed by an official source."""

    def __init__(self, wanted, version, version_name='', version_date=None, title='',
                 confirmed_by='', versions=(), formats=None):
        self.congress = wanted.congress
        self.type = wanted.type
        self.number = wanted.number
        self.version = version
        self.version_name = version_name
        self.version_date = version_date
        self.title = title
        self.confirmed_by = confirmed_by
        self.versions = list(versions)
        self.formats = dict(formats or {})
        self.given = wanted.given

    @property
    def measure_id(self):
        return '%d-%s-%d' % (self.congress, self.type, self.number)

    @property
    def text_version_id(self):
        return '%s-%s' % (self.measure_id, self.version)

    @property
    def package_id(self):
        """GPO's own identifier for this text version, as GovInfo names it."""
        return 'BILLS-%d%s%d%s' % (self.congress, self.type, self.number, self.version)

    @property
    def legacy_package_id(self):
        """The name of a file from before the 103rd Congress, which leaves the Congress out."""
        return 'BILLS-%s%d%s' % (self.type, self.number, self.version)

    @property
    def citation(self):
        return '%s %d' % (TYPES[self.type][0], self.number)

    def describe(self):
        return {
            'measure_id': self.measure_id, 'text_version_id': self.text_version_id,
            'congress': self.congress, 'type': self.type, 'number': self.number,
            'citation': self.citation, 'version': self.version,
            'version_name': self.version_name, 'version_date': self.version_date,
            'title': self.title, 'confirmed_by': self.confirmed_by,
            'versions_available': self.versions, 'input': self.given,
        }


# Files from before the 103rd Congress (1993) are named without the Congress:
# congress.gov/102/bills/HR5006/BILLS-hr5006eas.htm.
LEGACY_PACKAGE = re.compile(r'BILLS-(hr|s|hjres|sjres|hconres|sconres|hres|sres)(\d+)([a-z]+)\.',
                            re.I)


def version_of_url(url):
    m = PACKAGE.search(url or '')
    if m:
        return m.group(4).lower()
    m = LEGACY_PACKAGE.search(url or '')
    return m.group(3).lower() if m else None


def text_versions(payload):
    """The text versions in a Congress.gov `/text` reply, newest first.

    Each is {version, name, date, formats: {xml, htm, pdf: url}}. A version's
    code is read from its files' names, which are GPO package names.
    """
    out = []
    for entry in (payload or {}).get('textVersions') or []:
        formats, code = {}, None
        for f in entry.get('formats') or []:
            url = f.get('url') or ''
            code = code or version_of_url(url)
            kind = (f.get('type') or '').lower()
            if url.endswith('.xml') or 'xml' in kind:
                formats['xml'] = url
            elif url.endswith('.htm') or 'text' in kind:
                formats['htm'] = url
            elif url.endswith('.pdf') or 'pdf' in kind:
                formats['pdf'] = url
        if code:
            out.append({'version': code, 'name': entry.get('type') or '',
                        'date': (entry.get('date') or '')[:10] or None, 'formats': formats})
    # Newest first by date. The API's own order breaks ties and places an
    # undated version, which is kept rather than guessed into a date.
    indexed = list(enumerate(out))
    indexed.sort(key=lambda pair: (pair[1]['date'] is not None, pair[1]['date'] or '', -pair[0]),
                 reverse=True)
    return [v for _i, v in indexed]


def confirm(wanted, api):
    """Check the measure and pick its text version through the Congress.gov API.

    `api.get(path)` returns the decoded JSON of a Congress.gov API path, None
    for a 404, and raises `Unavailable` when the service cannot answer. The
    version is the one asked for; else, for a bill that became law, its enrolled
    text (D161); else the newest dated text version.
    """
    bill = api.get('/bill/%d/%s/%d' % (wanted.congress, wanted.type, wanted.number))
    if bill is None:
        where = 'the %s Congress' % _ordinal(wanted.congress)
        hint = '' if wanted.congress_given else (
            ' A number without a Congress is read as the current one; add the Congress, '
            'such as "%s (118th Congress)", for an earlier one.' % wanted.citation)
        raise Unresolvable('Congress.gov has no %s in %s.%s' % (wanted.citation, where, hint),
                           'not_found')
    title = ((bill.get('bill') or {}).get('title') or '').strip()
    # D161: "If a bill has become law, then what should be analyzed is the bill
    # text that became law." Congress.gov lists the laws a bill became; such a
    # bill opens its enrolled text unless the reader named a version.
    became_law = bool((bill.get('bill') or {}).get('laws'))
    prefer = 'enr' if became_law else wanted.prefer
    listed = text_versions(api.get('/bill/%d/%s/%d/text' % (wanted.congress, wanted.type,
                                                            wanted.number)) or {})
    if not listed:
        raise Unresolvable('%s exists, but no text of it has been published yet. '
                           'Congress.gov usually has the text a few days after it is introduced.'
                           % wanted.citation, 'no_text_yet')
    summary = [{'version': v['version'], 'name': v['name'], 'date': v['date']} for v in listed]
    if wanted.version:
        chosen = [v for v in listed if v['version'] == wanted.version]
        if not chosen:
            raise Unresolvable('%s has no text version "%s". It has: %s.' % (
                wanted.citation, wanted.version,
                ', '.join('%s (%s)' % (v['version'], v['name']) for v in listed)),
                'no_such_version')
        chosen = chosen[0]
    else:
        preferred = [v for v in listed if prefer and v['version'] == prefer]
        chosen = preferred[0] if preferred else listed[0]
    return Resolved(wanted, chosen['version'], chosen['name'], chosen['date'], title,
                    'congress.gov api', summary, chosen['formats'])


def _ordinal(n):
    if 10 <= n % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return '%d%s' % (n, suffix)
