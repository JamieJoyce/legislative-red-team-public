"""Bill XML into the text the intake reads.

Roadmap M2 step 4 prefers the bill XML that GovInfo and Congress.gov publish
(the bill and resolution DTDs of the House and Senate legislative counsels) over
PDF and plain text, because the XML marks every unit of the measure rather than
leaving it to be guessed from indentation. `api/intake.py` reads lines, so this
module writes the XML out as lines in the layout GPO's own plain text uses:

    SEC. 2. Definitions.
    (a) In general.--In this Act:
    (1) Agency.--The term ``agency'' means ...
    ``(c) Savings provision.--Nothing in this Act ...''.

  render(xml_bytes) -> text      the measure, one unit to a line
  parse_header(xml_bytes)        the congress, number and stage the file names

Standard library only.

What it writes, and what it leaves out
--------------------------------------
Every word inside the measure's form (congress, session, number, sponsor line,
title) and body is written, in document order. Three things are added or
dropped, and each is the rule GPO's own rendering follows:

1. The enacting clause of a bill and the resolving clause of a resolution are
   not in the XML; the stylesheet prints them. Their words are fixed by law
   (1 U.S.C. 101 and 102) or by the chamber's form for a resolution, so they
   are written from the root element's type, unless the body says not to
   display them.
2. Quoted language, the text a bill inserts into other law, has no quotation
   marks in the XML either: the stylesheet adds them. They are added here the
   same way, an opening pair on each line of the quoted block and a closing
   pair, followed by the after-quoted-block text, on its last line. This is
   what `intake._is_quoted` reads to keep quoted law out of the bill's own
   structure, so it is load bearing.
3. Elements marked display="no", the attestation and the endorsement are left
   out: they are signatures and printing furniture, not the measure.

Case is kept as the XML has it. GPO's plain text prints section headings in
capitals and some headings in title case; the XML holds the drafter's case,
which is the more faithful of the two.
"""
import re
import xml.etree.ElementTree as ET


class NotBillXml(Exception):
    """The bytes are not a bill or resolution in the legislative DTDs."""


# Levels whose heading line reads "TITLE I--Heading", in the case GPO prints.
DIVISIONS = {
    'division': 'DIVISION', 'title': 'TITLE', 'subtitle': 'Subtitle', 'part': 'PART',
    'subpart': 'Subpart', 'chapter': 'CHAPTER', 'subchapter': 'SUBCHAPTER',
}

# Units below a section. Each opens a line with its enumerator.
UNITS = {
    'subsection', 'paragraph', 'subparagraph', 'clause', 'subclause', 'item', 'subitem',
    'appropriations-major', 'appropriations-intermediate', 'appropriations-small',
}

# Elements that are never the measure.
SKIP = {'metadata', 'attestation', 'endorsement', 'distribution-code'}

# Fixed clauses (point 1 in the module note).
ENACTING = ('Be it enacted by the Senate and House of Representatives of the '
            'United States of America in Congress assembled,')
RESOLVING = {
    'joint': ('Resolved by the Senate and House of Representatives of the United '
              'States of America in Congress assembled,'),
    'house-concurrent': 'Resolved by the House of Representatives (the Senate concurring),',
    'senate-concurrent': 'Resolved by the Senate (the House of Representatives concurring),',
    'simple': 'Resolved,',
}

OPEN_QUOTE, CLOSE_QUOTE = '``', "''"
OPEN_INNER, CLOSE_INNER = '`', "'"


def _tag(el):
    tag = el.tag if isinstance(el.tag, str) else ''
    return tag.rsplit('}', 1)[-1]


def _hidden(el):
    return el.get('display') == 'no' or _tag(el) in SKIP


def _space(s):
    return re.sub(r'\s+', ' ', s or '')


def parse(data):
    """The XML tree, refusing what is not a bill or resolution.

    A document that declares its own entities is refused before parsing:
    official bill XML never does, and entity expansion is how a hostile XML
    file makes a parser use unbounded memory.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError('render() takes the bytes as retrieved')
    if b'<!ENTITY' in data:
        raise NotBillXml('the document declares entities, which bill XML never does')
    try:
        root = ET.fromstring(data)
    except ET.ParseError as problem:
        raise NotBillXml('not well-formed XML: %s' % problem)
    if _tag(root) not in ('bill', 'resolution'):
        raise NotBillXml('the root element is <%s>, not <bill> or <resolution>' % _tag(root))
    return root


def inline(el, depth=0):
    """An element's words, with quotation marks where the stylesheet puts them.

    `depth` counts the quotations already open, so a quote inside quoted law
    gets single marks, as GPO prints it.
    """
    out = [el.text or '']
    for child in el:
        if not _hidden(child):
            if _tag(child) == 'quote':
                o, c = (OPEN_QUOTE, CLOSE_QUOTE) if depth % 2 == 0 else (OPEN_INNER, CLOSE_INNER)
                out.append(o + inline(child, depth + 1).strip() + c)
            elif _tag(child) == 'fraction' and re.search(r'\d$', ''.join(out)):
                # "12<fraction>1/2</fraction> percent" is twelve and a half
                # percent. Run together it read "121/2 percent" (H.R. 1 as
                # enrolled, section 50102; found November 30, 2026, D165). GPO's
                # plain text prints "12\1/2\"; a space keeps the whole number apart.
                out.append(' ' + inline(child, depth))
            else:
                out.append(inline(child, depth))
        out.append(child.tail or '')
    return _space(''.join(out))


def _enum(el, depth):
    found = el.find('enum')
    return inline(found, depth).strip() if found is not None else ''


def _header(el, depth):
    found = el.find('header')
    return inline(found, depth).strip() if found is not None else ''


def _with_heading_mark(header):
    """"Definitions" becomes "Definitions.--", the mark intake reads a heading by."""
    header = header.rstrip()
    if header.endswith('.--') or header.endswith('--'):
        return header
    if header.endswith('.'):
        return header + '--'
    return header + '.--'


class _Writer(object):
    def __init__(self, parents):
        self.lines = []
        self.parents = parents          # each element's parent, to find what follows it

    def line(self, text):
        text = _space(text).strip()
        if text:
            self.lines.append(text)

    def block(self, el, depth):
        """Write one element and everything in it, as lines."""
        if _hidden(el):
            return
        tag = _tag(el)
        if tag == 'quoted-block':
            self.quoted(el, depth)
        elif tag in DIVISIONS:
            label = DIVISIONS[tag]
            enum, header = _enum(el, depth), _header(el, depth)
            self.line('%s %s--%s' % (label, enum, header) if enum else header)
            self.children(el, depth, skip=('enum', 'header'))
        elif tag == 'section':
            self.section(el, depth)
        elif tag in UNITS:
            self.unit(el, depth)
        elif tag in ('toc', 'legis-body', 'resolution-body', 'preamble', 'engrossed-amendment-body',
                     'tgroup', 'tbody', 'thead', 'table'):
            self.children(el, depth)
        elif tag == 'row':
            self.line(' '.join(inline(entry, depth) for entry in el if not _hidden(entry)))
        elif tag == 'after-quoted-block':
            return                      # written with the quoted block it closes
        elif len([c for c in el if _tag(c) in UNITS or _tag(c) in DIVISIONS
                  or _tag(c) in ('section', 'quoted-block', 'text', 'toc')]):
            # An element of the DTD this module does not name, holding units: its
            # own words first, then its children, so nothing is dropped.
            self.line(el.text or '')
            self.children(el, depth)
        else:
            self.line(inline(el, depth))

    def children(self, el, depth, skip=()):
        for child in el:
            if _tag(child) not in skip:
                self.block(child, depth)
            if (child.tail or '').strip():
                self.line(child.tail)

    def section(self, el, depth):
        enum, header = _enum(el, depth), _header(el, depth)
        if enum and not enum.endswith('.'):
            enum += '.'                 # the intake reads a section by "SEC. 2."
        if enum:
            word = 'SECTION' if el.get('section-type') == 'section-one' else 'SEC.'
            head = '%s %s' % (word, enum)
            if header:
                head += ' ' + (header if header.endswith('.') else header + '.')
            self.line(head)
        elif header:
            self.line(header)
        self.children(el, depth, skip=('enum', 'header'))

    def unit(self, el, depth):
        """"(a) Heading.--Text" on one line, then what the unit holds."""
        enum, header = _enum(el, depth), _header(el, depth)
        kids = [c for c in el if _tag(c) not in ('enum', 'header')]
        first = ''
        if kids and _tag(kids[0]) == 'text' and not _hidden(kids[0]):
            first = inline(kids[0], depth)
            kids = kids[1:]
        head = enum
        if header:
            head += ' ' + _with_heading_mark(header)
            self.line(head + first if first else head)
        else:
            self.line((head + ' ' + first) if first else head)
        for child in kids:
            self.block(child, depth)
            if (child.tail or '').strip():
                self.line(child.tail)

    def quoted(self, el, depth):
        """Quoted law: an opening mark on each line, the closing one on the last."""
        inner = _Writer(self.parents)
        inner.children(el, depth + 1)
        if not inner.lines:
            return
        # The text after the closing mark, such as "; and", is the quoted
        # block's last child in the DTD, and in some files its next sibling.
        after = ''
        closing = [c for c in el if _tag(c) == 'after-quoted-block']
        sibling = _next_sibling(el, self.parents)
        if closing:
            after = inline(closing[-1], depth)
        elif sibling is not None and _tag(sibling) == 'after-quoted-block':
            after = inline(sibling, depth)
        o, c = (OPEN_QUOTE, CLOSE_QUOTE) if depth % 2 == 0 else (OPEN_INNER, CLOSE_INNER)
        lines = [o + text for text in inner.lines]
        lines[-1] = lines[-1] + c + after.strip()
        self.lines.extend(lines)


def _next_sibling(el, parents):
    parent = parents.get(id(el))
    if parent is None:
        return None
    kids = list(parent)
    for i, kid in enumerate(kids):
        if kid is el:
            return kids[i + 1] if i + 1 < len(kids) else None
    return None


def _clause(root):
    """The enacting or resolving clause, or '' when the body says not to show it."""
    if _tag(root) == 'bill':
        body = root.find('legis-body')
        if body is not None and body.get('display-enacting-clause') == 'no-display-enacting-clause':
            return ''
        return ENACTING
    body = root.find('resolution-body')
    if body is not None and body.get('display-resolving-clause') == 'no-display-resolving-clause':
        return ''
    kind = (root.get('resolution-type') or '').lower()
    if 'joint' in kind:
        return RESOLVING['joint']
    if kind == 'house-concurrent' or kind == 'senate-concurrent':
        return RESOLVING[kind]
    if 'concurrent' in kind:
        return ''                      # a concurrent resolution of no stated chamber: not guessed
    return RESOLVING['simple']


def render(data):
    """The measure as lines of text, in the layout `api/intake.py` reads."""
    root = parse(data)
    parents = {}
    for parent in root.iter():
        for child in parent:
            parents[id(child)] = parent
    out = _Writer(parents)
    form = root.find('form')
    if form is not None:
        for child in form:
            if _hidden(child):
                continue
            if _tag(child) == 'action':
                for part in child:
                    if not _hidden(part):
                        out.line(inline(part))
            else:
                out.line(inline(child))
    preamble = root.find('preamble')
    if preamble is not None:
        out.children(preamble, 0)
    clause = _clause(root)
    body = root.find('legis-body')
    if body is None:
        body = root.find('resolution-body')
    if body is None:
        body = root.find('engrossed-amendment-body')
    if body is None:
        raise NotBillXml('the document has no body')
    before = len(out.lines)
    out.children(body, 0)
    if clause:
        # A resolution's undesignated first section reads "Resolved, That ..."
        # on one line, as printed; otherwise the clause is a line of its own.
        first = out.lines[before] if len(out.lines) > before else ''
        if _tag(root) == 'resolution' and first.startswith('That '):
            out.lines[before] = clause + ' ' + first
        else:
            out.lines.insert(before, clause)
    return '\n'.join(out.lines) + '\n'


# What a file names about itself, for checking it is the measure that was asked for.
LEGIS_NUM = re.compile(r'^(H|S)\.?\s*(J\.?\s*|CON\.?\s*)?(R\.?|RES\.?)?\s*(\d+)$', re.I)


def parse_header(data):
    """The congress, the measure number as printed, and the stage, from the form.

    Returns {'congress': 119, 'legis_num': 'S. 5653', 'stage': 'Introduced-in-Senate'}
    with None for anything the file does not carry.
    """
    root = parse(data)
    form = root.find('form')
    congress = legis = None
    if form is not None:
        found = form.find('congress')
        if found is not None:
            m = re.match(r'\s*(\d+)', inline(found))
            congress = int(m.group(1)) if m else None
        found = form.find('legis-num')
        if found is not None:
            legis = inline(found).strip() or None
    stage = root.get('bill-stage') or root.get('resolution-stage')
    return {'congress': congress, 'legis_num': legis, 'stage': stage}
