"""Which official version a pasted or uploaded text is (roadmap M2 step 5, D165).

  match(raw) -> Match

The project lead's ruling (D165, November 30, 2026): printing details are
removed, then the text is compared with official versions section by section.
It is the same version only when every section's words match. Otherwise the
reader is told the closest official version and which sections differ. There
is no similarity percentage and no cutoff.

What is compared
----------------
The measure itself: its long title ("To require the Attorney General ..."),
then everything from its enacting or resolving clause (or its first Whereas
clause) to its end. The long title is voted on and can be amended, so it is
compared like a section (D165 removes only printing details). What comes
before the long title is the printer's front matter (the GPO banner,
"119th CONGRESS 1st Session", the sponsors, the committee referral, and the
"A BILL" or "AN ACT" line), which differs between versions of one unchanged
bill. A text with no long title (a pasted body) is not told its title is
missing; a long title it gives must match.

What comes after the last section is the attestation, which GPO prints in the
plain text file and not in the XML. It is cut only where its whole printed
shape is found, never at one line that could be a wrapped line of the
measure: an engrossed measure's "Attest:" with "Clerk." or "Secretary." just
after it (and the "Passed the House ..." lines just before it), or an enrolled
measure's signature lines ("Speaker of the House of Representatives.",
"Vice President of the United States and", "President of the Senate.") when
nothing but signature lines follows them. Page headers and line numbers are
already removed by `intake.normalize`.

Inside that, a section's words are compared, not its typesetting. Measured on
November 30, 2026 on GPO's XML and plain text files of the same versions
(H.R. 4405 as introduced, as passed by the House and as enrolled; S. 5653 as
introduced; H.R. 1 as passed by the House and as enrolled), the two files of
one version differ in: capitals (a heading in the plain text is often in
capitals), quotation marks around defined terms, a word broken across a line
("rights-of- way"), the spacing of ".--", and whether "(CSAM)" opens a new
line. None of that is a word of the measure. So a section's words are its
letters and digits, in order, in lower case, with every label and heading.
After that, every section of every one of those versions matched between the
two files, except two sections of H.R. 1 where the XML holds a formula with a
Greek letter and a table whose columns GPO's plain text prints in another
order. Each official version is therefore compared both as its XML and as its
plain text, and matching either counts.

Where the official versions come from
-------------------------------------
1. The text's own header, when it has one ("119th CONGRESS" and "H. R. 4405",
   or an enrolled bill's "One Hundred Nineteenth Congress" and "H.R.4405"):
   every text version Congress.gov lists for that measure, fetched and stored
   by `fetch_text.official_text` like any other official text.
2. Every official text version already stored (roadmap M2 step 3.5: "compare it
   with every stored version"), for a text with no header or whose header names
   a measure none of whose versions match.

The section words of each official file are kept in `var/match/`, named by the
file's retrieval record or content hash, so a stored version is read once.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from infra.object_store import ObjectStore  # noqa: E402
from infra.paths import shared_var  # noqa: E402

import fetch_text  # noqa: E402
import identify  # noqa: E402
import intake  # noqa: E402

SAME = 'same'
DIFFERS = 'differs'
NONE = 'none'
UNCHECKED = 'unchecked'

# The long title's key in a section map.
TITLE = 'title'
# Which rules a kept section map was made by. Raised when what is compared
# changes, so maps kept under the old rules in `var/match/` are not reused.
RULES = 2

# Where the measure starts: its enacting clause, its resolving clause, or a
# resolution's first Whereas clause. A bill written without an enacting clause
# (a draft) starts at its first line.
MEASURE_STARTS = re.compile(r'^(?:Be it enacted|Resolved|Whereas\b)', re.I)

# The line before the long title: what kind of measure it is.
MEASURE_KIND = re.compile(r'^(?:A BILL|AN ACT|(?:JOINT |CONCURRENT )?RESOLUTION)$', re.I)
# A bracketed printer's note between the long title and the enacting clause
# ("[Strike out all after the enacting clause ...]").
PRINTER_NOTE = re.compile(r'^\[.*\]$')

# The attestation GPO prints after an engrossed measure (measured November 30,
# 2026 on H.R. 4405, H.R. 1, H. Res. 5, H. Con. Res. 14 and S. Con. Res. 7 as
# engrossed): "Passed the House of Representatives <date>." (one or two lines,
# absent on a simple resolution), "Attest:", then "Clerk." or "Secretary.".
ATTEST = re.compile(r'^Attest:$')
ATTEST_SIGNER = re.compile(r'^(?:Clerk|Secretary)\.$')
PASSED = re.compile(r'^(?:Passed|Agreed to) the (?:House of Representatives|Senate)\b')
# The signature lines GPO prints after an enrolled measure (H.R. 4405, H.R. 1,
# S. 5 and H.J. Res. 20 as enrolled), the last lines of the file.
SIGNATURE = re.compile(r'^(?:Speaker of the House of Representatives\.'
                       r'|Vice President of the United States and'
                       r'|President of the Senate\.'
                       r'|President of the Senate pro tempore\.)$')

# A word broken across a line in GPO's plain text: "rights-of- way".
BROKEN_WORD = re.compile(r'(\w)- (\w)')
WORD = re.compile(r'[a-z0-9]+')


class Match(object):
    """What the comparison found.

    `outcome` is SAME (every section matches an official version), DIFFERS
    (the closest version shares some sections), NONE (no official version
    shares a section) or UNCHECKED (the comparison could not be made; `reason`
    says why). For SAME, `fetched` is the official text to analyze instead.
    """

    def __init__(self, outcome, version=None, fetched=None, also=(), differ=(), missing=(),
                 added=(), matching=0, sections=0, reason=''):
        self.outcome = outcome
        self.version = version
        self.fetched = fetched
        self.also = list(also)
        self.differ = list(differ)
        self.missing = list(missing)
        self.added = list(added)
        self.matching = matching
        self.sections = sections
        self.reason = reason

    def describe(self):
        """What the API answers with: no text, only what was found."""
        out = {'outcome': self.outcome}
        if self.version:
            out.update(self.version)
        if self.outcome == DIFFERS:
            out.update({'differ': [label(k) for k in self.differ],
                        'missing': [label(k) for k in self.missing],
                        'added': [label(k) for k in self.added],
                        'matching': self.matching, 'sections': self.sections})
        if self.also:
            out['also'] = self.also
        if self.reason:
            out['reason'] = self.reason
        return out


# ------------------------------------------------------------ the comparison

def _measure_lines(raw):
    """(long title lines, lines from the measure's start)."""
    lines = intake.normalize(raw).split('\n')
    start = next((i for i, line in enumerate(lines) if MEASURE_STARTS.match(line)), None)
    if start is None:
        return [], lines
    kind = max((i for i in range(start) if MEASURE_KIND.match(lines[i])), default=None)
    title = [] if kind is None else [line for line in lines[kind + 1:start]
                                     if not PRINTER_NOTE.match(line)]
    return title, lines[start:]


def attestation_start(lines):
    """Where the attestation starts in the measure's lines, or len(lines).

    Only the attestation's whole printed shape counts, so a sentence of the
    measure that wraps to a line reading "Speaker of the House of
    Representatives." does not end the comparison there.
    """
    for i in range(1, len(lines)):
        if ATTEST.match(lines[i]) and any(ATTEST_SIGNER.match(line) for line in lines[i + 1:i + 3]):
            # "Passed the ... <date>." on the line before, or wrapped onto two.
            for back in (1, 2):
                if i - back > 0 and PASSED.match(lines[i - back]):
                    return i - back
            return i
        if SIGNATURE.match(lines[i]) and all(SIGNATURE.match(line) for line in lines[i:]):
            return i
    return len(lines)


def measure_only(raw):
    """The normalized text from where the measure starts to where the attestation starts."""
    _title, lines = _measure_lines(raw)
    return '\n'.join(lines[:attestation_start(lines)])


def long_title(raw):
    """The words of the measure's long title, or '' when the text has none."""
    return words(' '.join(_measure_lines(raw)[0]))


def words(text):
    return ' '.join(WORD.findall(BROKEN_WORD.sub(r'\1-\2', text).lower()))


def sections(raw):
    """{top-level unit: hash of its words}, in the measure's own order.

    The long title comes first (`TITLE`), when the text has one. A top-level unit is a section (sec3), a Whereas clause (whereas2), the
    resolving clause (resolved), or the text before the first section
    (preamble). Every unit below it, with its label and heading, is part of it.
    """
    grouped = {}
    order = []
    for unit in intake.section_tree(measure_only(raw)):
        top = unit['path'].split('/')[0]
        if top not in grouped:
            grouped[top] = []
            order.append(top)
        grouped[top].append(' '.join((unit.get('label') or '', unit.get('heading') or '',
                                      unit.get('text') or '')))
    out = {}
    title = long_title(raw)
    if title:
        out[TITLE] = hashlib.sha256(title.encode('utf-8')).hexdigest()
    for top in order:
        said = words(' '.join(grouped[top]))
        if said:
            out[top] = hashlib.sha256(said.encode('utf-8')).hexdigest()
    return out


def compare(given, official):
    """(differ, missing, added) between two section maps, each in document order.

    A given text with no long title (a pasted body) is not told the title is
    missing; one it gives is compared.
    """
    differ = [k for k in given if k in official and given[k] != official[k]]
    added = [k for k in given if k not in official]
    missing = [k for k in official if k not in given and k != TITLE]
    return differ, missing, added


def label(key):
    """How a reader is told which part: "section 3", "Whereas clause 2"."""
    m = re.match(r'^sec(.+)$', key)
    if m:
        return 'section %s' % m.group(1)
    m = re.match(r'^whereas(\d+)$', key)
    if m:
        return 'Whereas clause %s' % m.group(1)
    if key == 'resolved':
        return 'the resolving clause'
    if key == TITLE:
        return 'the long title'
    if key == 'preamble':
        return 'the text before the first section'
    return key


# ------------------------------------------------------------------ the header

ORDINAL_WORDS = {
    'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'sixth': 6, 'seventh': 7,
    'eighth': 8, 'ninth': 9, 'tenth': 10, 'eleventh': 11, 'twelfth': 12, 'thirteenth': 13,
    'fourteenth': 14, 'fifteenth': 15, 'sixteenth': 16, 'seventeenth': 17, 'eighteenth': 18,
    'nineteenth': 19, 'twentieth': 20, 'thirtieth': 30}
TENS_WORDS = {'twenty': 20, 'thirty': 30}
CONGRESS_DIGITS = re.compile(r'^(\d{2,3})(?:st|nd|rd|th) CONGRESS\b', re.I)
CONGRESS_WORDS = re.compile(r'^One Hundred(?: and)? ([A-Za-z-]+(?: [A-Za-z]+)?) Congress\b')
MEASURE_LINE = re.compile(
    r'^(H\. ?R\.|S\.|H\. ?RES\.|S\. ?RES\.|H\. ?J\. ?RES\.|S\. ?J\. ?RES\.'
    r'|H\. ?CON\. ?RES\.|S\. ?CON\. ?RES\.) ?(\d{1,5})$')
HEADER_LINES = 40


def _congress_in_words(text):
    """"Nineteenth" is 119; "Twenty-First" is 121."""
    text = text.lower().replace(' ', '-')
    if text in ORDINAL_WORDS:
        return 100 + ORDINAL_WORDS[text]
    tens, _dash, ones = text.partition('-')
    if tens in TENS_WORDS and ones in ORDINAL_WORDS and ORDINAL_WORDS[ones] < 10:
        return 100 + TENS_WORDS[tens] + ORDINAL_WORDS[ones]
    return None


def header_measure(raw, today=None):
    """The measure a text's own header names, as identify.Wanted, or None.

    Read from the first lines only, where GPO prints it: the Congress
    ("119th CONGRESS", or "One Hundred Nineteenth Congress of the United States
    of America" on an enrolled bill) and the measure ("H. R. 4405", "H.R.4405").
    Both must be there; a number alone could be any Congress's.
    """
    congress = cited = None
    for line in intake.normalize(raw).split('\n')[:HEADER_LINES]:
        line = line.strip().strip('[]').strip()
        m = CONGRESS_DIGITS.match(line)
        if m and congress is None:
            congress = int(m.group(1))
            continue
        m = CONGRESS_WORDS.match(line)
        if m and congress is None:
            congress = _congress_in_words(m.group(1))
            continue
        m = MEASURE_LINE.match(line)
        if m and cited is None:
            cited = '%s %s' % (m.group(1), m.group(2))
    if congress is None or cited is None:
        return None
    try:
        return identify.parse_number('%d %s' % (congress, cited), today)
    except identify.Unresolvable:
        return None


# --------------------------------------------------------- the official files

class Library(object):
    """The official versions to compare with, and the section words of each, kept once."""

    def __init__(self, http=None, store=None, index=None, folder=None, sleep=None,
                 today=None):
        self.http = http or fetch_text.Http()
        self.store = store or ObjectStore()
        self.index = index or fetch_text.SourceIndex()
        self.folder = folder or os.environ.get('LRT_MATCH_DIR') or shared_var('match')
        self.sleep = sleep
        self.today = today

    def _path(self, key):
        return os.path.join(self.folder, 'r%d-%s.json' % (RULES, key))

    def _kept(self, key, make):
        path = self._path(key)
        if os.path.exists(path):
            with open(path, encoding='utf-8') as handle:
                return json.load(handle)
        found = make()
        os.makedirs(self.folder, exist_ok=True)
        part = path + '.part'
        with open(part, 'w', encoding='utf-8') as handle:
            json.dump(found, handle)
        os.replace(part, path)
        return found

    def _sleep_kw(self):
        return {} if self.sleep is None else {'sleep': self.sleep}

    def official(self, text_version_id):
        """(Fetched, section map) for one official text version, fetched and stored if new.

        A version already stored whose section words are kept is not read
        again: its text is read from the store only if it is the match.
        """
        record_key = self.index.latest(text_version_id)
        if record_key and self.store.has(record_key) and os.path.exists(
                self._path(record_key)):
            return (_Stored(self.store, self.index, text_version_id, record_key),
                    self._kept(record_key, None))
        fetched = fetch_text.official_text(text_version_id, self.http, self.store, self.index,
                                           self.today, **self._sleep_kw())
        key = fetched.source.get('record') or hashlib.sha256(
            fetched.text.encode('utf-8')).hexdigest()
        return fetched, self._kept(key, lambda: sections(fetched.text))

    def plain_text(self, fetched):
        """The section map of GPO's plain text file of the same version, or None.

        Used when the XML file does not match: GPO's two files of one version
        can differ in a formula or a table's columns (see the module notes).
        """
        source = fetched.source
        if source.get('format') != 'bill_dtd_xml':
            return None
        pkg = source.get('source_id') or ''
        # Kept by GPO's package name: a published text version does not change
        # (the same assumption `fetch_text` makes about the files it stores).
        kept = self._path('plain-' + re.sub(r'[^A-Za-z0-9-]', '', pkg))
        if pkg and os.path.exists(kept):
            with open(kept, encoding='utf-8') as handle:
                return json.load(handle)
        url = '%s/content/pkg/%s/html/%s.htm' % (fetch_text.GOVINFO, pkg, pkg)
        try:
            response = fetch_text.get_with_retry(self.http, url, None, **self._sleep_kw())
        except fetch_text.Unavailable:
            return None
        if response.status != 200 or pkg.lower() not in (response.url or '').lower():
            return None
        self.store.put(response.body)
        text = fetch_text.text_from_page(response.body)
        if not text:
            return None
        return self._kept('plain-' + re.sub(r'[^A-Za-z0-9-]', '', pkg), lambda: sections(text))

    def versions_of(self, wanted):
        """The text version identifiers Congress.gov lists for a measure, newest first."""
        api = fetch_text.CongressApi(self.http, **self._sleep_kw())
        listed = identify.text_versions(api.get('/bill/%d/%s/%d/text' % (
            wanted.congress, wanted.type, wanted.number)) or {})
        return ['%d-%s-%d-%s' % (wanted.congress, wanted.type, wanted.number, v['version'])
                for v in listed]

    def stored(self):
        """Every official text version already stored, as identifiers."""
        if not os.path.isdir(self.index.folder):
            return []
        return sorted(n for n in os.listdir(self.index.folder)
                      if identify.CANONICAL.match(n) and identify.CANONICAL.match(n).group(4))


class _Stored(object):
    """A stored official version whose text is read only when it is needed."""

    def __init__(self, store, index, text_version_id, record_key):
        self._store, self._index, self._id = store, index, text_version_id
        self._fetched = None
        record = json.loads(store.get(record_key).decode('utf-8'))
        self.source = fetch_text._published(record, record_key, True)

    @property
    def text(self):
        if self._fetched is None:
            self._fetched = fetch_text._from_store(self._store, self._index, self._id)
        return self._fetched.text


def _describe_version(fetched):
    s = fetched.source
    return {'measure_id': s.get('measure_id'), 'text_version_id': s.get('text_version_id'),
            'citation': s.get('citation'), 'version': s.get('version'),
            'version_name': s.get('version_name'), 'version_date': s.get('version_date'),
            'title': s.get('title')}


def _date_key(fetched):
    """Newest first, with the enrolled text first of all: a bill that became law
    opens the text that became law (D161), and GPO's enrolled text often has no
    date in Congress.gov's list."""
    return (fetched.source.get('version') == 'enr', fetched.source.get('version_date') or '')


def match(raw, library=None, today=None):
    """Which official version `raw` is, or the closest one and how it differs."""
    library = library or Library(today=today)
    given = sections(raw)
    if not given:
        return Match(NONE, reason='The text has no words to compare.')
    wanted = header_measure(raw, today)
    tried = set()
    problems = []

    def candidates(ids):
        out = []
        for text_version_id in ids:
            if text_version_id in tried:
                continue
            tried.add(text_version_id)
            try:
                out.append(library.official(text_version_id))
            except (identify.Unresolvable, fetch_text.Unavailable, fetch_text.TooLarge) as e:
                problems.append(getattr(e, 'message', str(e)))
        return out

    def best(found):
        """SAME if any version matches in full, else the version sharing the most sections."""
        same, scored = [], []
        for fetched, official in found:
            differ, missing, added = compare(given, official)
            if not (differ or missing or added):
                same.append(fetched)
                continue
            shared = sum(1 for k in given if official.get(k) == given[k])
            # GPO's plain text file is fetched only for a version that already
            # shares a section, so a text compared with every stored version
            # does not fetch a file for each of them.
            plain = library.plain_text(fetched) if shared else None
            if plain is not None:
                d2, m2, a2 = compare(given, plain)
                if not (d2 or m2 or a2):
                    same.append(fetched)
                    continue
                if len(d2) + len(m2) + len(a2) < len(differ) + len(missing) + len(added):
                    differ, missing, added, official = d2, m2, a2, plain
            shared = sum(1 for k in given if official.get(k) == given[k])
            scored.append((shared, _date_key(fetched), fetched, differ, missing, added))
        if same:
            # Versions of one bill passed unchanged have the same words in every
            # section (H.R. 4405 as introduced, passed and enrolled). The newest
            # is opened, and the others are named.
            same.sort(key=_date_key, reverse=True)
            return Match(SAME, _describe_version(same[0]), same[0],
                         also=[_describe_version(f) for f in same[1:]])
        scored = [s for s in scored if s[0] > 0]
        if not scored:
            return None
        scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
        shared, _date, fetched, differ, missing, added = scored[0]
        return Match(DIFFERS, _describe_version(fetched), None, differ=differ, missing=missing,
                     added=added, matching=shared, sections=len(given))

    found = None
    if wanted is not None:
        try:
            ids = library.versions_of(wanted)
        except (fetch_text.Unavailable, identify.Unresolvable) as e:
            problems.append(getattr(e, 'message', str(e)))
            ids = []
        found = best(candidates(ids))
        if found is not None and found.outcome == SAME:
            return found
    others = best(candidates(library.stored()))
    if others is not None and (others.outcome == SAME or found is None
                               or others.matching > found.matching):
        found = others
    if found is not None:
        return found
    if problems and wanted is not None:
        return Match(UNCHECKED, reason=problems[0])
    return Match(NONE)
