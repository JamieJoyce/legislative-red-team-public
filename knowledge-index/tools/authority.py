#!/usr/bin/env python3
"""Retrieve an authority's text and store it, for pass 5 of docs/m0-merge-plan.md.

  python3 knowledge-index/tools/authority.py <url> <short-name>

Pass 5 writes a rule only against a passage read in full from an official or
primary source, and working principle 3.9 forbids attaching a citation from
memory or from a search snippet. So the text has to be fetched, stored, and
afterwards checkable: `check_law.py` verifies that every quote in a topic file
is in the stored copy, word for word.

Why the copy is stored rather than re-fetched
---------------------------------------------
Tested on November 17, 2026, and this is the reason the spec was right to say
so. The Supreme Court removes a slip opinion from its site once the bound
volume is published: `opinions/15pdf/14-916_6j37.pdf`, the Kingdomware opinion,
is a 404 today. A citation that pointed at it would rot. What survives is the
bound volume, which is a different document at a different URL. So the retrieval
is done once, the bytes are hashed, and every later check runs against the copy.

What is actually machine-readable, measured rather than assumed
---------------------------------------------------------------
    United States Reports to volume 501 (pre-1991)   govinfo, clean HTML
    United States Reports 502 and after              supremecourt.gov bound
                                                     volume PDFs only
    an opinion of the last year or two               slip opinion PDF, until
                                                     its volume is bound
    the Code, the Statutes at Large, bills           govinfo and uscode.house.gov

The gap is a case between 1991 and about two years ago. The bound volumes have a
text layer, but the opinion bodies are typeset with subset fonts whose glyph
codes need the embedded mapping table to decode, and the Library of Congress's
per-case PDFs are image scans with no text layer at all. `extract_pdf` below
gets the front matter of such a volume and not the opinions. That is recorded
here rather than worked around, because pass 5 item 4 already says what to do
with an authority that cannot be read in full: mark the topic as needing work,
with the reason, and do not guess.
"""
import hashlib
import html.parser
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STORE = os.path.join(ROOT, 'sources', 'authorities')

# Deliberately generic. An outbound request carries no project name, no repository
# name and nothing about who is running it: that is the user's information and it
# has no business on a third party's access log.
USER_AGENT = 'python-urllib research client'


class _Stripper(html.parser.HTMLParser):
    def __init__(self):
        html.parser.HTMLParser.__init__(self)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

    def text(self):
        return re.sub(r'[ \t]+', ' ', ''.join(self.parts))


def extract_html(raw):
    stripper = _Stripper()
    stripper.feed(raw.decode('utf-8', 'replace'))
    return stripper.text()


_SHOWN = re.compile(rb'\((?:\\.|[^\\()])*\)')

# A PDF string escapes a byte above 127 in octal, so the Court's curly quotation
# marks arrive as \223 and \224. Left undecoded they end up in a stored quote as
# four literal characters, and the quote then fails to match the authority it was
# copied from, which looks like a dishonest quote and is a decoding bug.
_OCTAL = re.compile(rb'\\([0-7]{1,3})')
_SIMPLE = {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f',
           b'(': b'(', b')': b')', b'\\': b'\\'}


def _unescape(piece):
    piece = _OCTAL.sub(lambda m: bytes([int(m.group(1), 8) & 0xFF]), piece)
    for marker, value in _SIMPLE.items():
        piece = piece.replace(b'\\' + marker, value)
    return piece


def extract_pdf(raw):
    """Text from a PDF's FlateDecode streams. Standard library only.

    Good enough for a modern slip opinion. Not good enough for a GPO bound
    volume, whose opinion bodies use subset fonts: see the note above. A caller
    must check that what comes back actually contains the passage it wants
    rather than assuming the extraction worked.
    """
    parts = []
    for match in re.finditer(rb'stream\r?\n', raw):
        start = match.end()
        end = raw.find(b'endstream', start)
        if end == -1:
            continue
        try:
            chunk = zlib.decompress(raw[start:end])
        except Exception:
            continue
        if b'Tj' not in chunk and b'TJ' not in chunk:
            continue
        shown = []
        for found in _SHOWN.finditer(chunk):
            shown.append(_unescape(found.group(0)[1:-1]))
        parts.append(b' '.join(shown))
    text = b'\n'.join(parts).decode('latin-1').replace('­', '')
    # Bytes 0x91 to 0x94 are PDFDocEncoding's curly quotation marks, which latin-1
    # leaves as unprintable control characters. Without this a stored quote holds
    # control bytes where the authority prints quotation marks, so the quote is not
    # what the authority says and a reader shown it would see mojibake.
    for byte, char in ((0x91, '\u2018'), (0x92, '\u2019'),
                       (0x93, '\u201c'), (0x94, '\u201d')):
        text = text.replace(chr(byte), char)
    return re.sub(r'[ \t]+', ' ', text)


def fetch(url, short_name, timeout=60):
    """Download, store the bytes and the extracted text, and return a record."""
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read()
        kind = (response.headers.get('Content-Type') or '').split(';')[0].strip()
    digest = hashlib.sha256(raw).hexdigest()

    if not os.path.isdir(STORE):
        os.makedirs(STORE)
    suffix = '.pdf' if 'pdf' in kind else '.html'
    raw_path = os.path.join(STORE, short_name + suffix)
    with open(raw_path, 'wb') as handle:
        handle.write(raw)

    text = extract_pdf(raw) if 'pdf' in kind else extract_html(raw)
    text_path = os.path.join(STORE, short_name + '.txt')
    with open(text_path, 'w', encoding='utf-8') as handle:
        handle.write(text)

    return {'short_name': short_name, 'url': url, 'content_type': kind,
            'bytes': len(raw), 'sha256': digest,
            'stored_raw': os.path.relpath(raw_path, ROOT),
            'stored_text': os.path.relpath(text_path, ROOT),
            'extracted_characters': len(text)}


ARCHIVE_AVAILABLE = 'https://archive.org/wayback/available?url='
ARCHIVE_CDX = 'https://web.archive.org/cdx/search/cdx?url=%s&output=json&filter=statuscode:200'


def snapshots(url, timeout=60):
    """Existing captures of a URL that the Internet Archive already holds.

    Read only, by the project lead's instruction of November 17, 2026: refer to
    captures that exist, and do not ask the archive to make new ones. Three
    reasons it is the better rule. It cannot store an archived error page, which
    is the failure the note below describes. It makes nothing about this tool an
    outward-facing write. And the archive crawls federal sites heavily enough
    that a published opinion is usually already there.

    The residual risk, stated rather than hidden: a document that is live today
    and has never been captured will not be captured by us either, so if it is
    later withdrawn there is no third-party copy. What protects the citation in
    that case is this repository's own stored copy and its sha256, which is self
    attested and therefore weaker evidence. If that ever matters for a
    particular authority, it is a decision to take then.

    Only 200 captures are returned. A capture of a 404 is not a copy of the
    document, and the archive's availability API answers with the closest
    snapshot by date regardless of its status, which is why asking it for "the
    closest" found an archived error page for the Kingdomware opinion and cost
    three attempts before the 2017 captures were found.
    """
    request = urllib.request.Request(ARCHIVE_CDX % urllib.parse.quote(url, safe=''),
                                     headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        rows = json.loads(response.read().decode('utf-8'))
    if not rows or len(rows) < 2:
        return []
    header, body = rows[0], rows[1:]
    out = []
    for row in body:
        entry = dict(zip(header, row))
        out.append({'timestamp': entry.get('timestamp'),
                    'status': entry.get('statuscode'),
                    'url': 'https://web.archive.org/web/%sid_/%s'
                           % (entry.get('timestamp'), entry.get('original'))})
    return out


def capture_before(url, before, timeout=60):
    """The newest 200 capture of `url` taken before `before` (a YYYYMMDD string).

    This is the function a topic needs. A document withdrawn later must be read
    from a capture taken while it was still served, and "the closest capture"
    is the wrong question: for a withdrawn URL the closest is usually a capture
    of its 404 page.
    """
    found = [s for s in snapshots(url, timeout) if (s['timestamp'] or '') < before]
    return found[-1] if found else None


def stored_text(short_name):
    path = os.path.join(STORE, short_name + '.txt')
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def main():
    if len(sys.argv) < 3:
        print(__doc__.strip().splitlines()[2])
        sys.exit(2)
    record = fetch(sys.argv[1], sys.argv[2])
    for key in sorted(record):
        print('%-22s %s' % (key, record[key]))


if __name__ == '__main__':
    main()
