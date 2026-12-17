"""Intake: normalize a measure's text, fingerprint it, and build its section tree.

M1 step 4 of docs/roadmap.md. Three jobs, in order:

  normalize(raw)      strip page headers, line numbers and extra spacing
  fingerprint(text)   the hash that decides whether a text has been seen before
  section_tree(text)  the bill's own structure, with stable paths like sec3/a/2/B

There is no length cap. The demo stopped at 1,200 blocks and 60,000 characters
and the roadmap removes both, so nothing here truncates.

Standard library only, because tools/check.py installs nothing.

One design decision worth reading before changing this file
-----------------------------------------------------------
Most federal bills amend existing law, and they do it by quoting the new
language. So a bill's text contains two different kinds of structure: the bill's
own sections, and the structure of the law it is quoting. They look identical,
and in the Surveillance Accountability Act they sit one inside the other, where
the bill's own section 2(a) contains a quoted new section 3119 with its own
subsection (a).

This module builds the tree of the bill's own structure only. Quoted material is
kept as the content of the unit that introduces it, not parsed as units of its
own. The test for whether a line opens quoted material is whether it begins with
a quotation mark, which is how the drafting manuals require inserted language to
be set, and which holds across all four measures in demo/texts/.

Treating quoted language as structure would be worse than useless: it would file
the amended law's subsections as if they were the bill's, so a finding anchored
at sec2/a would be reported against the wrong provision. Resolving quoted
language into the law it amends is a different job, and it belongs to the
amendment engine in M3, not here.
"""
import hashlib
import re

# Page furniture and printing artifacts from GovInfo and the Congressional
# Record. None of it is part of the measure.
PAGE_FURNITURE = (
    re.compile(r'^\s*\[\[Page[^\]]*\]\]\s*$'),
    re.compile(r'^\s*<(DOC|all)>\s*$'),
    re.compile(r'^\s*_{5,}\s*$'),
    re.compile(r'^\s*-{5,}\s*$'),
)

# A leading line number, as printed in the Congressional Record and in some
# committee prints: up to three digits followed by at least two spaces. The
# width requirement keeps it from eating a paragraph that opens with a figure.
LINE_NUMBER = re.compile(r'^\s{0,6}\d{1,3}\s{2,}')

# Inline notes GovInfo inserts into bill text.
INLINE_NOTE = re.compile(r'<<NOTE:[^>]*>>')

# Characters to fold so that two copies of one text hash alike.
QUOTE_FOLD = (
    ('\u201c', '"'), ('\u201d', '"'),      # curly double quotes
    ('\u2018', "'"), ('\u2019', "'"),      # curly single quotes
    ('``', '"'), ("''", '"'),              # the typesetting convention in bill text
    ('\u2014', '--'), ('\u2013', '-'),     # em and en dashes, as the manuals print them
    ('\u00a0', ' '),                       # non-breaking space
)


def normalize(raw):
    """Return the measure's text with printing artifacts and spacing removed.

    Line structure is kept, because the section parser reads it. Blank lines are
    dropped, so that two copies of one measure that differ only in formatting
    share a fingerprint.
    """
    if raw is None:
        return ''
    text = raw.replace('\r\n', '\n').replace('\r', '\n')
    text = INLINE_NOTE.sub('', text)
    for bad, good in QUOTE_FOLD:
        text = text.replace(bad, good)

    out = []
    for line in text.split('\n'):
        if any(p.match(line) for p in PAGE_FURNITURE):
            continue
        line = LINE_NUMBER.sub('', line)
        line = re.sub(r'[ \t]+', ' ', line).strip()
        # Blank lines mean nothing to either the fingerprint or the parser, and
        # keeping them would let a reformatted copy of one measure hash
        # differently from the original.
        if not line:
            continue
        out.append(line)
    return '\n'.join(out)


def fingerprint(text):
    """The hash of a normalized text. Two copies of one measure share it.

    This is `subject_hash` in api/schema/001_analysis.sql, one of the three
    values that decide whether an existing analysis run can be reused.
    """
    return hashlib.sha256(normalize(text).encode('utf-8')).hexdigest()


# ---------------------------------------------------------------- the structure

# The word opens with a capital. In GPO's plain text a sentence that wraps so
# its next line begins "section 3809.5 of title 43" or "section 6." is not a
# heading, and read case-blind it opened a section of its own (S. 5653: three
# false sections, sec6, sec3809 and sec3830, each taking the rest of the real
# section with it; found November 30, 2026 when comparing GPO's XML and plain
# text copies of one version, D165).
SECTION = re.compile(r'^(?:SECTION|Section|SEC\.|Sec\.)\s*(\d+[A-Za-z]?)\s*\.')

# A table of contents lists each section as "Sec. 1101. Purposes." in mixed
# case, and the section itself opens with "SEC. 1101. PURPOSES." in capitals,
# or "SEC. 1101." from bill XML. Read case-blind, every entry of the table
# opened a section of its own, so a bill with a table of contents had every
# section twice (S. 5653: 85 paths, found when the fetcher was built). A
# mixed-case line is therefore a table entry when the same number also opens
# with capitals; a draft that only ever writes "Sec. 2." still has sections.
SECTION_IN_CAPITALS = re.compile(r'^(?:SECTION|SEC\.)\s*(\d+[A-Za-z]?)\s*\.')

# A resolution has no sections. Each Whereas clause is a top-level unit and
# restarts its own numbering, so each needs its own container or the paths of
# the second clause would collide with the first. The resolving clause is the
# one that carries any operative text.
WHEREAS = re.compile(r'^Whereas\b', re.I)
RESOLVING = re.compile(r'^(?:Resolved|Be it resolved)\b', re.I)

# A unit label in parentheses at the start of a line. Which level it belongs to
# depends on what it looks like and on what is already open, which _level works
# out below.
# A label alone on its line, as bill XML gives "(2)" whose first words are its
# subparagraph's, opens its unit too: without it the "(A)" that follows was
# filed under the paragraph before, and its path collided with that one's (A).
LABEL = re.compile(r'^\((?P<label>[A-Za-z]+|\d+)\)(?:\s|$)')

LOWER_ROMAN = ('i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x',
               'xi', 'xii', 'xiii', 'xiv', 'xv', 'xvi', 'xvii', 'xviii', 'xix', 'xx')
UPPER_ROMAN = tuple(r.upper() for r in LOWER_ROMAN)

# The nesting order the House and Senate drafting manuals use below a section:
# subsection (a), paragraph (1), subparagraph (A), clause (i), subclause (I).
LEVEL_LOWER_LETTER = 0
LEVEL_NUMBER = 1
LEVEL_UPPER_LETTER = 2
LEVEL_LOWER_ROMAN = 3
LEVEL_UPPER_ROMAN = 4


def _next_label(label, level):
    """The label that would follow this one at this level, or None.

    Level-aware on purpose. Asked in the abstract, the label after "i" is either
    "j" or "ii", and guessing is what makes a clause list look like a subsection
    list. At a known level there is only one answer.
    """
    if level == LEVEL_NUMBER:
        return str(int(label) + 1) if label.isdigit() else None
    if level in (LEVEL_LOWER_ROMAN, LEVEL_UPPER_ROMAN):
        table = LOWER_ROMAN if level == LEVEL_LOWER_ROMAN else UPPER_ROMAN
        if label in table and label != table[-1]:
            return table[table.index(label) + 1]
        return None
    if len(label) == 1 and label.isalpha():
        if label in ('z', 'Z'):
            return None
        return chr(ord(label) + 1)
    return None


def _level(label, open_labels):
    """Which nesting level a label belongs to, given the levels already open.

    The hard case is (i), which is both the ninth letter and the first lower
    roman numeral. A bill that has just closed (h) means the next (i) is a
    letter; one that has just opened a subparagraph means it is a clause. So the
    label that would come next at each open level decides it, and the shape of
    the label decides only when nothing is open to compare against.
    """
    # A label that continues a level already open belongs to that level. Deepest
    # first, because (ii) after (i) continues the clause list rather than
    # starting anything.
    for level, open_label in sorted(open_labels.items(), reverse=True):
        if open_label is not None and _next_label(open_label, level) == label:
            return level

    if label.isdigit():
        return LEVEL_NUMBER

    if label.islower():
        # More than one letter can only be a numeral.
        if len(label) > 1:
            return LEVEL_LOWER_ROMAN
        # A single lower letter that is also a numeral, such as (i) or (v), is a
        # clause when a subparagraph is open above it, and a subsection when
        # nothing is.
        if label in LOWER_ROMAN and LEVEL_UPPER_LETTER in open_labels:
            return LEVEL_LOWER_ROMAN
        return LEVEL_LOWER_LETTER

    if len(label) > 1:
        return LEVEL_UPPER_ROMAN
    if label in UPPER_ROMAN and LEVEL_LOWER_ROMAN in open_labels:
        return LEVEL_UPPER_ROMAN
    return LEVEL_UPPER_LETTER


def _is_quoted(line):
    """True when the line opens quoted language to be inserted into other law.

    The drafting manuals set inserted language in quotation marks, which is what
    separates the law a bill is writing from the bill's own structure. See the
    design note at the top of this file.
    """
    return line.startswith('"')


def section_tree(text):
    """Return a flat list of units, each with a stable path.

    Each unit is a dict: `path` (sec3/a/2/B), `label`, `heading`, `text` and
    `char_start` and `char_end` into the normalized text. The list is in document
    order, so it can be walked as a tree by comparing paths, and a path is stable
    across runs because it is built from the measure's own numbering.

    Text before the first section gets the path `preamble`. A resolution has no
    sections, so each of its Whereas clauses is a top-level unit (`whereas1`,
    `whereas2`) and the resolving clause is `resolved`. Each restarts its own
    numbering, which is why they need separate containers: without them the
    second clause's paragraph (1) would collide with the first clause's.
    """
    norm = normalize(text)
    in_capitals = set()
    for line in norm.split('\n'):
        m = SECTION_IN_CAPITALS.match(line)
        if m:
            in_capitals.add(m.group(1).lower())
    units = []
    open_labels = {}
    section = None
    cur = None
    offset = 0
    whereas_count = 0

    def start(path, label, heading, char_start):
        unit = {'path': path, 'label': label, 'heading': heading,
                'text': '', 'char_start': char_start, 'char_end': char_start}
        units.append(unit)
        return unit

    def add(unit, kept, end_at):
        """Add text to a unit and move its end to `end_at`.

        `end_at` is where the consumed line really ends in the normalized text,
        which is not where the kept text ends: a labeled line has its label and
        heading stripped before it is kept, so deriving the end from the kept
        text leaves char_end short by the length of what was stripped. That made
        every span on a lettered subsection end mid word, which is wrong for
        gate 1 and for anything that slices a unit out of the measure.
        """
        if unit is None:
            return
        unit['text'] = (unit['text'] + ' ' + kept).strip() if unit['text'] else kept
        unit['char_end'] = end_at

    for line in norm.split('\n'):
        line_start = offset
        offset += len(line) + 1
        if not line:
            continue

        m = SECTION.match(line)
        if m and not SECTION_IN_CAPITALS.match(line) and m.group(1).lower() in in_capitals:
            m = None                    # an entry in the table of contents
        if m and not _is_quoted(line):
            section = 'sec' + m.group(1).lower()
            open_labels = {}
            heading = line[m.end():].strip()
            cur = start(section, m.group(1), heading, line_start)
            continue

        if not _is_quoted(line) and WHEREAS.match(line):
            whereas_count += 1
            section = 'whereas%d' % whereas_count
            open_labels = {}
            cur = start(section, 'Whereas', '', line_start)
            add(cur, line, line_start + len(line))
            continue

        if not _is_quoted(line) and RESOLVING.match(line):
            section = 'resolved'
            open_labels = {}
            cur = start(section, 'Resolved', '', line_start)
            add(cur, line, line_start + len(line))
            continue

        lm = LABEL.match(line) if not _is_quoted(line) else None
        if lm:
            label = lm.group('label')
            level = _level(label, open_labels)
            open_labels[level] = label
            for deeper in [k for k in open_labels if k > level]:
                del open_labels[deeper]
            parts = [open_labels[k] for k in sorted(open_labels)]
            path = '/'.join(([section] if section else ['preamble']) + parts)
            rest = line[lm.end():].strip()
            heading = ''
            hm = re.match(r'^([A-Z][^.]{0,60}?)\.--', rest)
            if hm:
                heading = hm.group(1)
                rest = rest[hm.end():].strip()
            cur = start(path, label, heading, line_start)
            add(cur, rest, line_start + len(line))
            continue

        if cur is None:
            cur = start('preamble', '', '', line_start)
        add(cur, line, line_start + len(line))

    return units


def intake(raw):
    """Everything the pipeline needs from a pasted or uploaded text."""
    norm = normalize(raw)
    return {
        'normalized': norm,
        'subject_hash': fingerprint(raw),
        'units': section_tree(raw),
        'characters': len(norm),
    }
