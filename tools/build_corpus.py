#!/usr/bin/env python3
"""Build the searchable copy of current federal law that roadmap M1 substep 6.10 searches.

What it builds
--------------
One SQLite file, by default `var/corpus/current-law.sqlite` at the repository root
(the folder is git-ignored and never committed). It holds every section of:

  usc   the United States Code, from the official USLM XML that the Office of
        the Law Revision Counsel publishes at uscode.house.gov, at one release
        point, which is recorded (for example "119-142": current through Public
        Law 119-142).
  cfr   the Code of Federal Regulations, from the eCFR versioner API at
        ecfr.gov, each title at the date the API says it is up to date as of,
        which is recorded title by title.

Each section is stored with its citation ("5 U.S.C. 552", "40 CFR 1.1"), its
heading, its text (one structural unit per line, so a passage can be pointed at
by line number), its status (empty when current; "repealed", "omitted",
"transferred", "renumbered" or "reserved" otherwise), the version of the source
it came from, a link to the official page, the sha256 of the text, and the
sha256 of the downloaded file it was read from. A full text search index
(SQLite FTS5, porter stemming) covers citation, heading and text.

What it leaves out, said here so nobody assumes otherwise: the Statutes at
Large, the notes under each Code section (editorial notes and statutory notes,
which sometimes carry uncodified law), and the knowledge index's rule library.
`api/current_law.py` records the first and last as not searched in every
coverage record.

How to rebuild it
-----------------
    python3 tools/build_corpus.py                 everything, about 2 GB down
    python3 tools/build_corpus.py --usc-only      the Code alone, 109 MB down
    python3 tools/build_corpus.py --usc-titles 5,18 --cfr-titles 28
    python3 tools/build_corpus.py --add-credits   the Code's source credits, from the
                                                  downloaded release point (M2 step 3.3)
    python3 tools/build_corpus.py --from-fixtures tests/data/current-law --out x.sqlite

Downloads are kept in `var/corpus/downloads/` and reused when the same release
point or eCFR date is asked for again, so a rebuild after a failure does not
download twice. The new index is written beside the old one and moved into
place only when it is complete, so a failed build never leaves a half index
where the server looks for one. `LRT_CORPUS` names a different file for the
server to read.

The downloaded files are other people's data. They are parsed as XML with the
standard library, which does not fetch external entities, and nothing in them
is ever run.
"""
import argparse
import datetime
import gzip
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys  # noqa: E402
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from infra.paths import shared_var  # noqa: E402
# The main checkout's var/corpus/, shared by every worktree (D123).
DEFAULT_DIR = shared_var('corpus')
DEFAULT_OUT = os.path.join(DEFAULT_DIR, 'current-law.sqlite')

# The builder's own version. A change to how text is extracted changes what a
# quote can be checked against, so it is recorded with the index.
BUILDER_VERSION = '1'

USC_PAGES = ('https://uscode.house.gov/download/download.shtml',
             'https://uscode.house.gov/download.html')
USC_BASE = 'https://uscode.house.gov/'
ECFR_TITLES = 'https://www.ecfr.gov/api/versioner/v1/titles.json'
ECFR_FULL = 'https://www.ecfr.gov/api/versioner/v1/full/%s/title-%d.xml'
USER_AGENT = 'legislative-red-team corpus builder (research use)'

SOURCE_NAMES = {'usc': 'United States Code',
                'cfr': 'Code of Federal Regulations (eCFR)',
                'stat': 'United States Statutes at Large (as enacted)'}

# The Statutes at Large, every volume GovInfo publishes in USLM XML (D130).
STAT_LIST = 'https://www.govinfo.gov/bulkdata/json/STATUTE'
STAT_FILE = 'https://www.govinfo.gov/bulkdata/STATUTE/%d/STATUTE-%d.xml'
# Public laws too recent for a published volume, one Congress at a time.
PLAW_LIST = 'https://www.govinfo.gov/bulkdata/json/PLAW'
PLAW_ZIP = 'https://www.govinfo.gov/bulkdata/PLAW/%d/public/PLAW-%d-public.zip'

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sections (
  id INTEGER PRIMARY KEY,
  source TEXT NOT NULL,
  citation TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  heading TEXT NOT NULL,
  text TEXT NOT NULL,
  status TEXT NOT NULL,
  source_version TEXT NOT NULL,
  url TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  file_sha256 TEXT NOT NULL
);
CREATE VIRTUAL TABLE sections_fts USING fts5(
  citation, heading, text,
  content='sections', content_rowid='id',
  tokenize='porter unicode61 remove_diacritics 2'
);
"""


# ------------------------------------------------------------------ text

def local(tag):
    """An element's tag without its namespace."""
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def collapse(text):
    """Runs of spaces inside one line become one space.

    The Code sets a narrow no-break space after the section sign, which a person
    typing a citation never does, so every space character is a space here.
    """
    return re.sub(r'[ \t\r\f\v\u00a0\u2002\u2003\u2009\u202f]+', ' ', text or '')


def flatten(element, blocks, skip, cells=()):
    """An element's text, one block element per line.

    `blocks` start a new line; `skip` are left out with everything inside them;
    `cells` get a space before them so table cells do not run together. Every
    other element is inline, so "section <ref>552</ref> of" stays one phrase.
    """
    out = []

    def walk(node):
        name = local(node.tag)
        if name in skip:
            return
        if name in blocks:
            out.append('\n')
        elif name in cells:
            out.append(' ')
        if node.text:
            out.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                out.append(child.tail)
        if name in blocks:
            out.append('\n')

    walk(element)
    lines = [collapse(line).strip() for line in ''.join(out).split('\n')]
    return '\n'.join(line for line in lines if line)


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# ----------------------------------------------------------- the U.S. Code

# Each structural unit starts a line, so a passage can be pointed at by line.
# Its number, heading, lead-in and content stay on that line.
USLM_BLOCKS = {'subsection', 'paragraph', 'subparagraph', 'clause', 'subclause',
               'item', 'subitem', 'subsubitem', 'continuation', 'p', 'tr',
               'quotedContent', 'proviso'}
USLM_SKIP = {'note', 'notes', 'sourceCredit', 'toc', 'footnote'}
USLM_CELLS = {'td', 'th'}
# A section inside one of these is quoted or annotated text, not a section of
# the Code: an amendment quoted in a note, for example.
USLM_NOT_A_SECTION_INSIDE = {'quotedContent', 'note', 'notes'}
USLM_STATUSES = ('repealed', 'omitted', 'transferred', 'renumbered', 'reserved')


def usc_citation(identifier):
    """'/us/usc/t5/s552' as ('5', '552', '5 U.S.C. 552'), or None."""
    match = re.match(r'^/us/usc/t(\w+?)/s([^/]+)$', identifier or '')
    if not match:
        return None
    title, section = match.group(1), match.group(2)
    # The Code numbers some sections with an en dash ("2000ee\u20132"). The
    # citation and link use a hyphen, as citations are usually written, so
    # nothing the tool writes carries an en dash (CLAUDE.md standing rule 8).
    section = section.replace('\u2013', '-').replace('\u2014', '-')
    if title.endswith('a') and title[:-1].isdigit():
        return title, section, '%s U.S.C. App. %s' % (title[:-1], section)
    return title, section, '%s U.S.C. %s' % (title, section)


def usc_url(title, section):
    return ('https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title%s-section%s'
            '&num=0&edition=prelim' % (title, section))


def usc_section_text(element):
    """The section's own words: number and heading on the first line, then its units."""
    num = element.find('{*}num')
    heading = element.find('{*}heading')
    first = collapse('%s %s' % (''.join(num.itertext()) if num is not None else '',
                                ''.join(heading.itertext()) if heading is not None else '')).strip()
    body_parts = []
    for child in element:
        if local(child.tag) in ('num', 'heading'):
            continue
        body_parts.append(flatten(child, USLM_BLOCKS, USLM_SKIP, USLM_CELLS))
    body = '\n'.join(p for p in body_parts if p)
    return '\n'.join(p for p in (first, body) if p)


def usc_status(element, heading):
    status = (element.get('status') or '').strip().lower()
    if status in USLM_STATUSES:
        return status
    if re.match(r'^\s*\[?\s*(repealed|omitted|transferred|renumbered|reserved)\b',
                heading or '', re.IGNORECASE):
        return re.match(r'^\s*\[?\s*(\w+)', heading).group(1).lower()
    return ''


def parse_usc(stream, release_point, file_sha256):
    """Every section of one USLM title file, as row dicts. A generator.

    Iterative, because title 42 is several hundred megabytes of XML and a whole
    tree of it would not fit comfortably in memory. Elements are cleared once
    nothing still open needs them.
    """
    inside = {name: 0 for name in USLM_NOT_A_SECTION_INSIDE}
    in_section = 0
    for event, element in ET.iterparse(stream, events=('start', 'end')):
        name = local(element.tag)
        if event == 'start':
            if name in inside:
                inside[name] += 1
            elif name == 'section' and not any(inside.values()):
                in_section += 1
            continue
        if name in inside:
            inside[name] -= 1
        if name == 'section' and not any(inside.values()):
            in_section -= 1
            cited = usc_citation(element.get('identifier'))
            if cited:
                title, section, citation = cited
                heading_el = element.find('{*}heading')
                heading = collapse(''.join(heading_el.itertext())).strip() \
                    if heading_el is not None else ''
                text = usc_section_text(element)
                yield {'source': 'usc', 'citation': citation, 'title': title,
                       'heading': heading, 'text': text,
                       'status': usc_status(element, heading),
                       'source_version': release_point,
                       'url': usc_url(title, section), 'sha256': sha(text),
                       'file_sha256': file_sha256}
            element.clear()
        elif in_section == 0:
            element.clear()


# ------------------------------------------- source credits (roadmap M2 step 3.3)
# Roadmap M2 step 3.3: "A public law number or U.S. Code citation: map it to the
# enacting measure". The public laws behind a Code section are in its source
# credit, which the search corpus leaves out of a section's text (USLM_SKIP). They
# are kept here in a table of their own, read by `api/code_citation.py`, so a
# citation given to the bill field can be answered with the laws it came from.

CREDITS_SCHEMA = """
CREATE TABLE IF NOT EXISTS usc_credits (
  citation TEXT PRIMARY KEY,
  heading TEXT NOT NULL,
  status TEXT NOT NULL,
  laws TEXT NOT NULL
);
"""
PL_REF = re.compile(r'^/us/pl/(\d+)/(\d+)')


def credit_laws(credit):
    """The public laws a sourceCredit element names, in its order, each once.

    Each is {congress, number, citation, parts, date, stat, opens}. `parts` are
    the provisions of the law the credit names ("title IX, section 906(a)(10)"),
    `opens` is true for a law that is the first thing the credit names. A law
    cited by chapter (before 1957) has no public law number and is not listed.
    """
    laws, by_key, last = [], {}, None
    # Text ahead of the first element ("R.S. section 1979;") means the credit
    # opens with something other than a public law. "Added" does not: it says
    # the law that follows added the section.
    first = not re.sub(r'[\s(]|\bAdded\b', '', credit.text or '')
    for child in credit:
        name = local(child.tag)
        text = collapse(''.join(child.itertext())).strip()
        if name == 'ref':
            match = PL_REF.match(child.get('href') or '')
            if match:
                congress, number = int(match.group(1)), int(match.group(2))
                key = (congress, number)
                part = re.sub(r'^Pub\. L\. [\d\u2013-]+,?\s*', '', text)
                part = part.replace('\u2013', '-').replace('\u2014', '-').strip()
                if key in by_key:
                    last = by_key[key]
                    if part and part not in last['parts']:
                        last['parts'].append(part)
                else:
                    last = {'congress': congress, 'number': number,
                            'citation': 'Pub. L. %d-%d' % key,
                            'parts': [part] if part else [], 'date': None, 'stat': None,
                            'opens': first}
                    by_key[key] = last
                    laws.append(last)
            elif (child.get('href') or '').startswith('/us/stat/') and last is not None:
                if not last['stat']:
                    last['stat'] = text.replace('\u2013', '-').replace('\u2014', '-')
            first = False
        elif name == 'date':
            if last is not None and not last['date']:
                last['date'] = child.get('date') or None
            first = False
        # A law cited by chapter, before public laws were numbered, puts its
        # date ahead of any ref; a date first means the credit opens elsewhere.
        else:
            first = False
    return laws


def parse_usc_credits(stream):
    """(citation, heading, status, laws) for every section of one USLM title file."""
    inside = {name: 0 for name in USLM_NOT_A_SECTION_INSIDE}
    for event, element in ET.iterparse(stream, events=('start', 'end')):
        name = local(element.tag)
        if event == 'start':
            if name in inside:
                inside[name] += 1
            continue
        if name in inside:
            inside[name] -= 1
        if name == 'section' and not any(inside.values()):
            cited = usc_citation(element.get('identifier'))
            if cited:
                heading_el = element.find('{*}heading')
                heading = collapse(''.join(heading_el.itertext())).strip() \
                    if heading_el is not None else ''
                credit = element.find('{*}sourceCredit')
                laws = credit_laws(credit) if credit is not None else []
                yield cited[2], heading, usc_status(element, heading), laws
            element.clear()


def add_credits(path, zip_path, log=print):
    """Write the source credits of every Code section in `zip_path` into the corpus at `path`."""
    db = sqlite3.connect(path)
    db.executescript(CREDITS_SCHEMA)
    db.execute('DELETE FROM usc_credits')
    total = 0
    with zipfile.ZipFile(zip_path) as archive:
        for name in sorted(archive.namelist()):
            if not name.lower().endswith('.xml'):
                continue
            with archive.open(name) as handle:
                for citation, heading, status, laws in parse_usc_credits(handle):
                    db.execute('INSERT OR IGNORE INTO usc_credits (citation, heading, status, laws) '
                               'VALUES (?, ?, ?, ?)',
                               (citation, heading, status, json.dumps(laws, sort_keys=True)))
                    total += 1
    db.commit()
    db.close()
    log('U.S. Code source credits: %d sections' % total)
    return total


# ------------------------------------------------- the Statutes at Large (D130)
# Each public law in a volume, section by section, as enacted. Roadmap substep
# 6.10.3 names the Statutes at Large as a source the search of current law must
# reach, because a law's provisions that were never put into the Code (a
# program, a deadline, a definition for that law alone) are only here. A section
# here is the text as Congress passed it: a later law may have changed it, so the
# source is named "as enacted" wherever it is shown.

STAT_NOT_A_SECTION_INSIDE = {'quotedContent', 'quotedText', 'note', 'notes'}


def stat_law_number(meta):
    """('118', '1', 'Pub. L. 118-1', '137 Stat. 3') from a law's meta, or None."""
    citable = [collapse(''.join(c.itertext())).strip() for c in meta.findall('{*}citableAs')]
    law = next((c for c in citable if c.lower().startswith('public law')), '')
    match = re.match(r'^public law\s+(\d+)\s*[-\u2013\u2014]\s*(\d+)', law, re.IGNORECASE)
    if not match:
        return None
    stat = next((c for c in citable if 'stat.' in c.lower()), '')
    congress, number = match.group(1), match.group(2)
    return congress, number, 'Pub. L. %s-%s' % (congress, number), stat


def stat_sections(element):
    """A law's own sections, not ones quoted inside it, each with its division.

    An omnibus law restarts its section numbers in each division, so "section
    101" is only unique with the division it is in: "div. B, sec. 101".
    """
    out = []

    def walk(node, division):
        name = local(node.tag)
        if name in STAT_NOT_A_SECTION_INSIDE:
            return
        if name == 'division':
            num = node.find('{*}num')
            value = ((num.get('value') if num is not None else '') or '').strip()
            division = value or division
        if name == 'section':
            out.append((division, node))
            return
        for child in node:
            walk(child, division)
    walk(element, '')
    return out


def parse_stat(stream, volume, file_sha256):
    """Every section of every public law in one volume, as row dicts."""
    root = ET.parse(stream).getroot()
    for law in root.iter():
        if local(law.tag) != 'pLaw':
            continue
        meta = law.find('{*}meta')
        if meta is None:
            continue
        kind = ' '.join(collapse(''.join(t.itertext())) for t in meta if local(t.tag) == 'type')
        if kind and 'public law' not in kind.lower():
            continue
        number = stat_law_number(meta)
        if not number:
            continue
        congress, law_number, law_cite, stat_cite = number
        title_el = next((t for t in meta if local(t.tag) == 'title'), None)
        law_title = collapse(''.join(title_el.itertext())).strip() if title_el is not None else ''
        law_title = re.sub(r'^public law\s+\S+\s*:\s*', '', law_title, flags=re.IGNORECASE)
        for n, (division, section) in enumerate(stat_sections(law), 1):
            num = section.find('{*}num')
            value = (num.get('value') if num is not None else '') or ''
            value = value.strip().replace('\u2013', '-') or str(n)
            heading_el = section.find('{*}heading')
            heading = collapse(''.join(heading_el.itertext())).strip() \
                if heading_el is not None else ''
            text = usc_section_text(section)
            if not text:
                continue
            where = ('div. %s, sec. %s' % (division, value)) if division else 'sec. %s' % value
            yield {'source': 'stat', 'citation': '%s, %s' % (law_cite, where),
                   'title': str(volume),
                   'heading': '%s (%s): %s%s' % (law_cite, stat_cite, law_title,
                                                  (' | ' + heading) if heading else ''),
                   'text': text, 'status': '',
                   'source_version': 'volume %s' % volume,
                   'url': 'https://www.govinfo.gov/link/plaw/%s/public/%s'
                          % (congress, law_number),
                   'sha256': sha(text), 'file_sha256': file_sha256}


def add_statutes(path, downloads, volumes=None, log=print):
    """Add the Statutes at Large to an existing corpus, replacing any already there.

    The Code and the CFR are left exactly as they are, at their recorded release
    point and dates, so adding a source never moves the others.
    """
    listing = json.loads(fetch(STAT_LIST, accept='application/json').decode('utf-8'))
    available = sorted(int(f['name']) for f in listing['files'] if f['name'].isdigit())
    wanted = [v for v in available if not volumes or v in volumes]
    db = sqlite3.connect(path)
    db.execute("DELETE FROM sections WHERE source = 'stat'")
    total = dupes = 0
    loaded = []
    for volume in wanted:
        target = os.path.join(downloads, 'stat', 'STATUTE-%d.xml' % volume)
        try:
            local_path = cached(target, STAT_FILE % (volume, volume))
        except Exception as problem:            # one volume never stops the build
            log('  volume %d: not downloaded (%s)' % (volume, problem))
            continue
        digest = file_sha(local_path)
        try:
            with open(local_path, 'rb') as handle:
                n, d = insert(db, parse_stat(handle, volume, digest))
        except ET.ParseError as problem:
            log('  volume %d: not readable (%s)' % (volume, problem))
            continue
        db.commit()
        total += n
        dupes += d
        if n:
            loaded.append(volume)
        log('  Statutes at Large volume %d: %d sections' % (volume, n))
    # Volumes before 70 (1956) give no sections: laws were not numbered as
    # public laws until 1957, and are cited by chapter and page instead, which
    # this parser does not read. The record names the volumes that loaded.
    # Laws newer than the last published volume come from GovInfo's public law
    # files, Congress by Congress, so this year's laws are in too.
    newest = db.execute("SELECT max(cast(substr(citation, 8, instr(substr(citation, 8), '-') - 1) "
                        "AS integer)) FROM sections WHERE source = 'stat'").fetchone()[0] or 0
    recent = []
    if not volumes:
        plaw = json.loads(fetch(PLAW_LIST, accept='application/json').decode('utf-8'))
        for congress in sorted(int(f['name']) for f in plaw['files'] if f['name'].isdigit()):
            if congress < newest:
                continue
            target = os.path.join(downloads, 'stat', 'PLAW-%d-public.zip' % congress)
            try:
                local_path = cached(target, PLAW_ZIP % (congress, congress))
            except Exception as problem:
                log('  public laws of the %dth Congress: not downloaded (%s)' % (congress, problem))
                continue
            digest = file_sha(local_path)
            n = 0
            with zipfile.ZipFile(local_path) as archive:
                for name in sorted(archive.namelist()):
                    if not name.lower().endswith('.xml'):
                        continue
                    with archive.open(name) as handle:
                        try:
                            got, d = insert(db, parse_stat(handle, 'not yet in a volume', digest))
                        except ET.ParseError:
                            continue
                    n += got
                    dupes += d
            db.commit()
            total += n
            if n:
                recent.append(congress)
            log('  public laws of the %dth Congress not yet in a volume: %d sections'
                % (congress, n))
    meta = dict(db.execute('SELECT key, value FROM meta').fetchall())
    sources = json.loads(meta.get('sources') or '[]')
    if 'stat' not in sources:
        sources.append('stat')
    stamp = datetime.datetime.utcnow().strftime('%Y-%m-%d')
    for key, value in (('sources', json.dumps(sources)),
                       ('stat_volumes', '%d to %d' % (loaded[0], loaded[-1]) if loaded else ''),
                       ('stat_recent', ', '.join('%dth Congress' % c for c in recent)),
                       ('stat_date', stamp)):
        db.execute('INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)', (key, value))
    db.execute("INSERT INTO sections_fts(sections_fts) VALUES('rebuild')")
    db.commit()
    db.execute("INSERT INTO sections_fts(sections_fts) VALUES('optimize')")
    db.commit()
    db.close()
    log('Statutes at Large: %d sections, %d duplicate citations kept once' % (total, dupes))
    return total


# --------------------------------------------- the Code of Federal Regulations

ECFR_BLOCKS = {'HEAD', 'P', 'FP', 'HD1', 'HD2', 'HD3', 'NOTE', 'EXTRACT', 'ROW', 'PSPACE',
               'FTNT', 'EDNOTE', 'STARS', 'GPH', 'MATH', 'DIV'}
ECFR_SKIP = {'CITA', 'SECAUTH', 'EDNOTE', 'GPH'}
ECFR_CELLS = {'ENT'}


def ecfr_section_text(element):
    return flatten(element, ECFR_BLOCKS, ECFR_SKIP, ECFR_CELLS)


def parse_ecfr(stream, title, version, file_sha256):
    """Every section (DIV8 TYPE="SECTION") of one eCFR title, as row dicts."""
    depth = 0
    for event, element in ET.iterparse(stream, events=('start', 'end')):
        is_section = element.tag == 'DIV8' and element.get('TYPE') == 'SECTION'
        if event == 'start':
            if is_section:
                depth += 1
            continue
        if is_section:
            depth -= 1
            number = (element.get('N') or '').strip()
            head_el = element.find('HEAD')
            heading = collapse(''.join(head_el.itertext())).strip() if head_el is not None else ''
            heading = re.sub(r'^§+\s*[\w.\-]+\s*', '', heading).strip()
            text = ecfr_section_text(element)
            status = 'reserved' if re.search(r'\[\s*reserved\s*\]', heading, re.IGNORECASE) \
                and len(text) < 200 else ''
            if number:
                yield {'source': 'cfr', 'citation': '%d CFR %s' % (title, number),
                       'title': str(title), 'heading': heading, 'text': text,
                       'status': status, 'source_version': version,
                       'url': 'https://www.ecfr.gov/current/title-%d/section-%s'
                              % (title, number),
                       'sha256': sha(text), 'file_sha256': file_sha256}
            element.clear()
        elif depth == 0 and element.tag in ('DIV5', 'DIV6', 'DIV7', 'DIV9'):
            element.clear()


# ------------------------------------------------------------- downloading

def fetch(url, accept_gzip=False, attempts=4, accept=None):
    """The bytes at `url`, decompressed. Retries with a pause on a failure."""
    headers = {'User-Agent': USER_AGENT}
    if accept:
        # GovInfo's bulk data listing answers with a web page unless JSON is asked for.
        headers['Accept'] = accept
    if accept_gzip:
        headers['Accept-Encoding'] = 'gzip'
    last = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=300) as reply:
                data = reply.read()
                if reply.headers.get('Content-Encoding', '').lower() == 'gzip':
                    data = gzip.decompress(data)
                return data
        except Exception as problem:            # network trouble is retried, then raised
            last = problem
            time.sleep(5 * (attempt + 1))
    raise RuntimeError('could not fetch %s: %s' % (url, last))


def cached(path, url, accept_gzip=False):
    """Download once into `path`, and reuse it on the next build."""
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = fetch(url, accept_gzip=accept_gzip)
        with open(path + '.part', 'wb') as handle:
            handle.write(data)
        os.replace(path + '.part', path)
    return path


def file_sha(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def usc_release_point():
    """The current release point, as ('119-142', 'Public Law 119-142 (November 10, 2026)', zip url).

    Read from the download page, which names it. Two addresses are tried: the
    long-standing page and the one the site serves while it runs in its
    temporary format (seen November 18, 2026).
    """
    for page in USC_PAGES:
        try:
            html = fetch(page).decode('utf-8', 'replace')
        except RuntimeError:
            continue
        link = re.search(r'(?:download/)?releasepoints/us/pl/(\d+)/(\w+)/xml_uscAll@\1-\2\.zip',
                         html)
        if not link:
            continue
        point = '%s-%s' % (link.group(1), link.group(2))
        label = re.search(r'current through (Public Law [\d\-]+ \([^)]*\))', html)
        href = link.group(0)
        if not href.startswith('download/'):
            href = 'download/' + href
        return point, label.group(1) if label else 'Public Law %s' % point, USC_BASE + href
    raise RuntimeError('no release point found on the uscode.house.gov download pages')


# ---------------------------------------------------------------- the index

def open_new(path):
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db


def insert(db, rows, wanted=None):
    """Insert rows; returns (inserted, duplicates). A duplicate citation keeps the first."""
    done = dupes = 0
    for row in rows:
        if wanted is not None and row['title'] not in wanted:
            continue
        try:
            db.execute('INSERT INTO sections (source, citation, title, heading, text, status, '
                       'source_version, url, sha256, file_sha256) VALUES (?,?,?,?,?,?,?,?,?,?)',
                       (row['source'], row['citation'], row['title'], row['heading'],
                        row['text'], row['status'], row['source_version'], row['url'],
                        row['sha256'], row['file_sha256']))
            done += 1
        except sqlite3.IntegrityError:
            dupes += 1
    return done, dupes


def finish(db, meta):
    db.execute("INSERT INTO sections_fts(sections_fts) VALUES('rebuild')")
    for key, value in meta.items():
        db.execute('INSERT INTO meta (key, value) VALUES (?, ?)',
                   (key, value if isinstance(value, str) else json.dumps(value, sort_keys=True)))
    db.commit()
    db.execute("INSERT INTO sections_fts(sections_fts) VALUES('optimize')")
    db.commit()
    db.close()


def counts(path):
    db = sqlite3.connect(path)
    out = dict(db.execute('SELECT source, count(*) FROM sections GROUP BY source').fetchall())
    db.close()
    return out


def build_from_fixtures(folder, out):
    """A small index from saved official files, for tests.

    `folder/manifest.json` names each file, its source, and the version to
    record for it, exactly as a real build would have recorded it.
    """
    with open(os.path.join(folder, 'manifest.json'), encoding='utf-8') as handle:
        manifest = json.load(handle)
    db = open_new(out)
    for entry in manifest['files']:
        path = os.path.join(folder, entry['file'])
        digest = file_sha(path)
        with open(path, 'rb') as handle:
            if entry['source'] == 'usc':
                insert(db, parse_usc(handle, entry['source_version'], digest))
            elif entry['source'] == 'stat':
                insert(db, parse_stat(handle, entry['volume'], digest))
            else:
                insert(db, parse_ecfr(handle, int(entry['title']), entry['source_version'],
                                      digest))
    finish(db, manifest['meta'])
    return out


def build(out, downloads, usc=True, cfr=True, usc_titles=None, cfr_titles=None, log=print):
    started = time.time()
    tmp = out + '.building'
    db = open_new(tmp)
    meta = {'built_at': datetime.datetime.utcnow().replace(microsecond=0).isoformat() + 'Z',
            'builder_version': BUILDER_VERSION, 'sources': []}

    if usc:
        point, label, url = usc_release_point()
        log('U.S. Code release point %s, %s' % (point, label))
        path = cached(os.path.join(downloads, 'usc', os.path.basename(url)), url)
        digest = file_sha(path)
        total = dupes = 0
        with zipfile.ZipFile(path) as archive:
            for name in sorted(archive.namelist()):
                if not name.lower().endswith('.xml'):
                    continue
                number = re.sub(r'^usc0*', '', os.path.basename(name).lower()[:-4])
                if usc_titles and number not in usc_titles:
                    continue
                with archive.open(name) as handle:
                    n, d = insert(db, parse_usc(handle, point, digest))
                total += n
                dupes += d
                log('  %s: %d sections' % (name, n))
        db.commit()
        meta['usc_release_point'] = point
        meta['usc_label'] = 'current through ' + label
        meta['usc_url'] = url
        meta['usc_file_sha256'] = digest
        meta['sources'].append('usc')
        usc_zip = path
        log('U.S. Code: %d sections, %d duplicate citations kept once' % (total, dupes))

    if cfr:
        titles = json.loads(fetch(ECFR_TITLES).decode('utf-8'))
        dates = {}
        total = 0
        for entry in titles['titles']:
            number = entry['number']
            if entry.get('reserved') or (cfr_titles and str(number) not in cfr_titles):
                continue
            date = entry.get('up_to_date_as_of') or titles['meta']['date']
            path = cached(os.path.join(downloads, 'ecfr', date, 'title-%d.xml' % number),
                          ECFR_FULL % (date, number), accept_gzip=True)
            digest = file_sha(path)
            with open(path, 'rb') as handle:
                n, _ = insert(db, parse_ecfr(handle, number, date, digest))
            db.commit()
            dates[str(number)] = date
            total += n
            log('  CFR title %d as of %s: %d sections' % (number, date, n))
        meta['ecfr_dates'] = dates
        meta['ecfr_date'] = max(dates.values()) if dates else ''
        meta['ecfr_oldest'] = min(dates.values()) if dates else ''
        meta['sources'].append('cfr')
        log('CFR: %d sections' % total)

    meta['build_seconds'] = str(round(time.time() - started))
    finish(db, meta)
    if usc and not usc_titles:
        add_credits(tmp, usc_zip, log)
    os.replace(tmp, out)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--out', default=os.environ.get('LRT_CORPUS') or DEFAULT_OUT)
    parser.add_argument('--downloads', default=os.path.join(DEFAULT_DIR, 'downloads'))
    parser.add_argument('--usc-only', action='store_true')
    parser.add_argument('--cfr-only', action='store_true')
    parser.add_argument('--usc-titles', default='', help='comma separated, e.g. 5,18')
    parser.add_argument('--cfr-titles', default='', help='comma separated, e.g. 28,45')
    parser.add_argument('--from-fixtures', default='', help='build from saved files instead')
    parser.add_argument('--add-statutes', action='store_true',
                        help='add the Statutes at Large to the existing corpus (D130)')
    parser.add_argument('--add-credits', action='store_true',
                        help="add the Code's source credits from the downloaded release point "
                             '(roadmap M2 step 3.3)')
    parser.add_argument('--stat-volumes', default='', help='comma separated, e.g. 136,137')
    args = parser.parse_args(argv)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    started = time.time()
    if args.add_credits:
        point = dict(sqlite3.connect(args.out).execute(
            "SELECT key, value FROM meta WHERE key = 'usc_url'").fetchall()).get('usc_url', '')
        if not point:
            parser.error('%s records no U.S. Code download (no usc_url in its meta table), so '
                         'there is no release point to read source credits from. Build the '
                         'corpus with the Code first.' % args.out)
        add_credits(args.out, os.path.join(args.downloads, 'usc', os.path.basename(point)))
    elif args.add_statutes:
        add_statutes(args.out, args.downloads,
                     volumes=set(int(v) for v in args.stat_volumes.split(',') if v) or None)
    elif args.from_fixtures:
        build_from_fixtures(args.from_fixtures, args.out)
    else:
        build(args.out, args.downloads, usc=not args.cfr_only, cfr=not args.usc_only,
              usc_titles=set(t for t in args.usc_titles.split(',') if t) or None,
              cfr_titles=set(t for t in args.cfr_titles.split(',') if t) or None)
    size = os.path.getsize(args.out)
    print('built %s in %d seconds: %.1f MB, sections %s'
          % (args.out, time.time() - started, size / 1e6, counts(args.out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
