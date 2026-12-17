"""Executive orders and presidential memoranda, searched and read live from the Federal Register.

The project lead decided (D152) that executive orders are never downloaded into
the current-law corpus: "we would need to search for them live. New EOs get
released all the time". D153 says where they are searched and how:

  - the check of a finding that cites one (PL, `api/law_check.py`): the cited
    document is fetched at run time and checked the way a cited section of the
    United States Code is;
  - the search behind a claim of absence (P10, `api/current_law.py`): one live
    search per claim, offering the judge at most 4 documents (`PER_SOURCE`);
  - kinds: executive orders and presidential memoranda, never proclamations;
  - revoked documents are not current law: they never support a statement of
    current law or settle a claim, and are shown labeled with what revoked them
    and when. An amended order counts as current law as amended.

D155 settles what D153 left open: an order superseded or rescinded, or revoked
or superseded in part, is not current law either; an order revoked and later
reinstated is decided by the latest event; and a memorandum never carries
weight, because the Federal Register does not record whether one is still in
force. Memoranda are still searched and may be shown, labeled.

D158 settles a chain the D155 rule did not see: when the order that reinstated
an executive order (the order that decides its status under D155 item 3) has
itself been revoked, superseded or rescinded, the first order's status is
"Status unclear". It is shown, labeled with every event including the later
revocation of the reinstating order, and like a memorandum it never supports a
statement of current law or settles a claim. `settle` looks up the deciding
order's own record at run time to find this (EO 13690, reinstated by EO 14030,
which EO 14148 and EO 14154 revoked).

The service is the Federal Register's public API
(https://www.federalregister.gov/api/v1/, no key). Every document it returns is
recorded with its number (the executive order number, or the memorandum's
title and date), its signing and publication dates, its Federal Register
citation, the address its text was read from, a hash of the text read, and what
the Federal Register's own notes say revoked, superseded or amended it.

The disposition notes. The Federal Register keeps, for each executive order, a
note in this form (EO 14110, read November 27, 2026):

    See: EO 12250, November 2, 1980; ...
    Revoked by: EO 14148, January 20, 2025

`dispositions` reads every labeled line into a list of events, so nothing the
note says is lost. `status_of` decides from them whether the document is in
force.

Standard library only, like the rest of the intake. Tests replace the network
with recorded answers (`tests/data/federal-register/`).
"""
import datetime
import hashlib
import html
import json
import re
import urllib.parse

import fetch_text

API = 'https://www.federalregister.gov/api/v1'
DOCUMENTS = API + '/documents.json'
HOST = 'www.federalregister.gov'

# The two kinds D153 names, as the API names them. Proclamations are not searched.
KINDS = ('executive_order', 'memorandum')
KIND_NAMES = {'executive_order': 'Executive Order', 'memorandum': 'Presidential Memorandum'}

SOURCE = 'fr'
SOURCE_NAME = 'Federal Register search of executive orders and presidential memoranda'

FIELDS = ('document_number', 'executive_order_number', 'title', 'signing_date',
          'publication_date', 'citation', 'raw_text_url', 'body_html_url', 'html_url',
          'executive_order_notes', 'disposition_notes', 'subtype', 'president')

# How many results one search asks for. More than the 4 a claim may be offered
# (D153), so that revoked documents, which may not be offered as current law,
# do not leave the judge with fewer than 4 in force. Claude's engineering
# choice; it changes nothing the judge is shown beyond the 4.
SEARCH_PAGE = 20

MONTHS = ('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
          'september', 'october', 'november', 'december')
DATE_WORDS = r'(%s)\s+(\d{1,2}),?\s+(\d{4})' % '|'.join(m.capitalize() for m in MONTHS)

# How a finding cites an executive order: "Executive Order 14110", "Executive
# Order No. 14110", "E.O. 14110", "EO 14110". "EO" and "E.O." must be capitals.
EO_CITE = re.compile(r'\b(?:[Ee]xecutive\s+[Oo]rder|E\.\s?O\.|EO)\s*(?:[Nn]o\.?\s*)?'
                     r'(\d{4,5})\b')
# How a finding names a presidential memorandum: by its date, as the Federal
# Register's own notes do ("Memorandum of March 13, 2023", "Presidential
# Memorandum dated March 13, 2023").
MEMO_CITE = re.compile(r'\b[Mm]emorand(?:um|a)\s+(?:of|dated|signed(?:\s+on)?|issued(?:\s+on)?)'
                       r'\s+' + DATE_WORDS)


class Unavailable(fetch_text.Unavailable):
    """The Federal Register did not answer, or answered with something unreadable."""


# ------------------------------------------------------------- citations

def iso(month, day, year):
    return '%04d-%02d-%02d' % (int(year), MONTHS.index(month.lower()) + 1, int(day))


def citations_in(text):
    """Every executive order and memorandum a piece of text names, in one form.

    "Executive Order 14110" and "Memorandum of 2023-03-13". In the order found,
    each once.
    """
    out = []
    for number in EO_CITE.findall(text or ''):
        cite = 'Executive Order %d' % int(number)
        if cite not in out:
            out.append(cite)
    for month, day, year in MEMO_CITE.findall(text or ''):
        cite = 'Memorandum of %s' % iso(month, day, year)
        if cite not in out:
            out.append(cite)
    return out


# ------------------------------------------------------- disposition notes

# The passive labels: what a later document did to this one. The active ones
# ("Revokes", "Amends") describe what this document did to others.
PASSIVE = re.compile(r'\bby\b', re.I)


def _label(raw):
    """A note's label, lower case, with "(in part)" and "Partially" read as "in part"."""
    label = ' '.join(raw.lower().replace('(', ' ').replace(')', ' ').split())
    partial = ' in part' in ' %s ' % label or label.startswith('partially ')
    label = label.replace('partially ', '').replace(' in part', '')
    label = ' '.join(label.split())
    if partial:
        label = label.replace(' by', ' in part by') if ' by' in label else label + ' in part'
    return label


def _events(items):
    out = []
    for item in [i.strip() for i in re.split(r';\s*', items) if i.strip()]:
        event = {'raw': item}
        eo = re.match(r'(?:EO|E\.O\.)\s*(\d{4,5})', item)
        memo = re.match(r'Memo(?:randum)?\.?\s+of\s+', item)
        if eo:
            event['by'] = 'Executive Order %d' % int(eo.group(1))
        elif memo:
            event['by'] = 'Memorandum'
        else:
            event['by'] = item.split(',')[0].split(' (')[0].strip()
        when = re.search(DATE_WORDS, item)
        if when:
            event['date'] = iso(*when.groups())
            if memo:
                event['by'] = 'Memorandum of %s' % event['date']
        out.append(event)
    return out


def dispositions(notes):
    """Every labeled line of a document's disposition notes, as events.

    Returns [{'label': 'revoked by', 'by': 'Executive Order 14148',
    'date': '2025-01-20', 'raw': 'EO 14148, January 20, 2025'}, ...], one per
    item, in the note's order. Lines with no label are kept with label 'note'.
    """
    text = (notes or '').replace('\r', '\n')
    # Older notes run labels together on one line: " ;  Revoked by: EO 13316, ..."
    text = re.sub(r'\s*;\s*(?=(?:[A-Z][A-Za-z]*\s*)(?:[A-Za-z()]+\s*){0,4}:)', '\n', text)
    out = []
    for line in [l.strip() for l in text.split('\n') if l.strip()]:
        m = re.match(r'([A-Za-z][A-Za-z ()]{1,40}?)\s*:\s*(.*)$', line)
        if not m:
            out.append({'label': 'note', 'raw': line})
            continue
        label = _label(m.group(1))
        for event in _events(m.group(2)):
            event['label'] = label
            out.append(event)
    return out


# What ends an executive order's force, by the label the Federal Register gives
# it. D153: a revoked order is not current law. D155: "superseded by" and
# "rescinded by" are "Same as revoked", and an order revoked or superseded "in
# part" is "Not current law" too.
ENDS_FORCE = ('revoked by', 'superseded by', 'rescinded by',
              'revoked in part by', 'superseded in part by')
# D155: an order revoked and later reinstated: "Latest event decides".
RESTORES_FORCE = ('reinstated by',)


def carries_weight(document):
    """Whether a document may support a statement of current law or settle a claim.

    Only an executive order in force (D153, D155). A memorandum never does,
    because its status cannot be confirmed from the Federal Register (D155).
    """
    return document.get('status') == 'current'


def _ended(events, name):
    said = ' and '.join('%s %s%s' % (e['label'], e.get('by') or e['raw'],
                                     ' on %s' % long_date(e['date']) if e.get('date') else '')
                        for e in events)
    return '%s was %s' % (name, said)


def status_of(document, deciding=None):
    """'current', 'revoked', 'unconfirmed' or 'unclear', with the events that decide it and a label.

    Returns {'status', 'revoked_by': [events], 'amended_by': [events],
    'other': [events], 'decided_by': event or None, 'label'}. `decided_by` is
    the reinstatement that makes a reinstated order current (D155 item 3).
    `deciding` is the record of the order that made it, when `settle` has
    looked it up: if that order is not itself in force, the status is
    'unclear' (D158). An amended order is current law as amended
    (D153), so amendment never changes the status; it is named in the label.
    An order revoked, superseded or rescinded, in whole or in part, is not
    current law; one later reinstated is, when the reinstatement is the latest
    event (D155). A memorandum is 'unconfirmed' (D155).
    """
    events = document.get('dispositions')
    if events is None:
        events = dispositions(document.get('disposition_notes')
                              or document.get('executive_order_notes'))
    ending = [e for e in events if e['label'] in ENDS_FORCE]
    restoring = [e for e in events if e['label'] in RESTORES_FORCE]
    amended = [e for e in events if e['label'] == 'amended by']
    other = [e for e in events if PASSIVE.search(e['label']) and e not in ending
             and e not in amended and e not in restoring]
    name = document.get('citation_name') or name_of(document)
    if kind_of(document) == 'memorandum':
        return {'status': 'unconfirmed', 'revoked_by': ending, 'amended_by': amended,
                'other': other + restoring,
                'label': '%s cannot be used as current law: the Federal Register does not '
                         'record whether a memorandum is still in force, so its status '
                         'cannot be confirmed.' % name, 'decided_by': None}
    reinstated = False
    if ending and restoring:
        # The latest event decides (D155). An ending with no date cannot be
        # placed before the reinstatement, so the order stays not current.
        if all(e.get('date') for e in ending) and all(r.get('date') for r in restoring):
            reinstated = max(r['date'] for r in restoring) > max(e['date'] for e in ending)
    if ending and not reinstated:
        return {'status': 'revoked', 'revoked_by': ending, 'amended_by': amended,
                'other': other + restoring, 'decided_by': None,
                'label': '%s, so it is not current law.' % _ended(ending + restoring, name)}
    decided_by = None
    if reinstated:
        latest = max(r['date'] for r in restoring)
        decided_by = [r for r in restoring if r['date'] == latest][-1]
    if decided_by and deciding is not None and deciding.get('status') != 'current':
        # D158: the order that reinstated this one is not itself in force.
        return {'status': 'unclear', 'revoked_by': ending, 'amended_by': amended,
                'other': other + restoring, 'decided_by': decided_by,
                'label': '%s, but %s, so the status of %s is unclear and it cannot be used '
                         'as current law.' % (_ended(ending + restoring + amended + other, name),
                                              _deciding_said(deciding, decided_by), name)}
    parts = []
    if amended:
        parts.append('amended by %s' % ', '.join(_said(e) for e in amended))
    for event in other:
        parts.append('%s %s' % (event['label'], _said(event)))
    tail = ' as ' + '; '.join(parts) if parts else ''
    if reinstated:
        label = '%s, so it is in force%s.' % (_ended(ending + restoring, name), tail)
    else:
        label = '%s is in force%s.' % (name, tail)
    return {'status': 'current', 'revoked_by': ending if reinstated else [],
            'amended_by': amended, 'other': other + restoring, 'decided_by': decided_by,
            'label': label}


def _deciding_said(deciding, event):
    """What the label says of the order that decided a reinstated order's status (D158)."""
    name = deciding.get('citation_name') or event.get('by') or event['raw']
    if deciding.get('status') == 'revoked' and deciding.get('revoked_by'):
        return _ended(deciding['revoked_by'], name).replace(' was ', ' was itself ', 1)
    if deciding.get('status') == 'not_an_order':
        return ('%s is not an executive order, and the tool cannot look up whether it is '
                'still in force' % name)
    if deciding.get('status') == 'unclear':
        # Its own label carries every event further down the chain (D158).
        return 'the status of %s is itself unclear (%s)' % (
            name, (deciding.get('status_label') or '').rstrip('.'))
    return 'the Federal Register record of %s could not be read (%s)' % (
        name, deciding.get('why') or 'no record found')


def settle(document, look_up, seen=()):
    """The document with its status settled against the order that decides it (D158).

    A reinstated executive order is current only while the order that
    reinstated it is in force. `look_up(number)` returns that order's record
    (from `record_of`) or None, and may raise `Unavailable`; its own status is
    settled the same way, so a chain is followed to its end. When it cannot be
    read, the status cannot be confirmed either, and is 'unclear' ("Keep
    'unclear'", D159). A reinstatement by something that is not an executive
    order cannot be looked up, and is 'unclear' too (D159).
    """
    if document.get('status') != 'current':
        return document
    decided_by = status_of(document).get('decided_by')
    if not decided_by:
        return document
    m = re.match(r'Executive Order (\d+)$', decided_by.get('by') or '')
    if not m:
        # D159: reinstated by something that is not an executive order (free
        # text, a proclamation): "Mark unclear".
        deciding = {'citation_name': decided_by.get('by') or decided_by['raw'],
                    'status': 'not_an_order'}
        return with_status(document, status_of(document, deciding), deciding)
    name = 'Executive Order %d' % int(m.group(1))
    seen = tuple(seen) + (document.get('citation_name') or name_of(document),)
    if name in seen:
        deciding = {'citation_name': name, 'status': 'unread',
                    'why': 'its record leads back to an order already looked at'}
    else:
        try:
            deciding = look_up(int(m.group(1)))
        except Unavailable as problem:
            deciding = {'citation_name': name, 'status': 'unread', 'why': problem.message}
        if deciding is None:
            deciding = {'citation_name': name, 'status': 'unread',
                        'why': 'the Federal Register has no record of it'}
        else:
            deciding = settle(deciding, look_up, seen)
    return with_status(document, status_of(document, deciding), deciding)


def with_status(document, status, deciding=None):
    """The document with a status from `status_of` written into it."""
    out = dict(document, status=status['status'], status_label=status['label'],
               revoked_by=status['revoked_by'], amended_by=status['amended_by'],
               decided_by=status.get('decided_by'))
    if deciding is not None:
        out['deciding_order'] = dict((k, deciding.get(k)) for k in
                                     ('citation_name', 'status', 'status_label', 'why',
                                      'looked_up_at') if deciding.get(k) is not None)
    return out


def _said(event):
    return '%s%s' % (event.get('by') or event['raw'],
                     ' (%s)' % long_date(event['date']) if event.get('date') else '')


def long_date(day):
    try:
        d = datetime.date(*[int(p) for p in day.split('-')])
    except (ValueError, AttributeError, TypeError):
        return day
    return '%s %d, %d' % (MONTHS[d.month - 1].capitalize(), d.day, d.year)


# --------------------------------------------------------------- documents

def name_of(document):
    """How the document is cited: "Executive Order 14110", or a memorandum by its date."""
    number = document.get('executive_order_number')
    if number:
        return 'Executive Order %d' % int(number)
    signed = document.get('signing_date') or document.get('publication_date') or ''
    return 'Memorandum of %s' % signed if signed else 'Memorandum %s' % (
        document.get('document_number') or '')


def kind_of(document):
    subtype = (document.get('subtype') or '').lower()
    if 'executive order' in subtype or document.get('executive_order_number'):
        return 'executive_order'
    if 'memorandum' in subtype:
        return 'memorandum'
    return subtype.replace(' ', '_') or 'unknown'


def record_of(raw):
    """One API result as the tool records it: identity, dates, citation, notes, status."""
    doc = dict((k, raw.get(k)) for k in FIELDS if k in raw)
    doc['kind'] = kind_of(raw)
    doc['citation_name'] = name_of(raw)
    doc['dispositions'] = dispositions(raw.get('disposition_notes')
                                       or raw.get('executive_order_notes'))
    return with_status(doc, status_of(doc))


def text_from(body):
    """The document's words from the Federal Register's plain text page, one paragraph a line.

    The page is GPO's text inside `<pre>`, wrapped at about 55 characters, with
    a banner above the document and page markers inside it. Paragraphs are
    rejoined so a judge pointing at a line points at a paragraph, as in the
    current-law corpus; the banner and the "[[Page N]]" markers are dropped.
    Nothing else is changed.
    """
    try:
        page = body.decode('utf-8')
    except UnicodeDecodeError:
        page = body.decode('latin-1')
    m = re.search(r'<pre[^>]*>(.*)</pre>', page, re.S | re.I)
    raw = m.group(1) if m else page
    raw = html.unescape(re.sub(r'<[^>]+>', '', raw)).replace('\x00', '')
    raw = re.sub(r'\[\[Page \d+\]\]', '', raw)
    # The banner: everything up to and including GPO's "[FR Doc No: ...]" line.
    banner = re.search(r'^\s*\[FR Doc No:[^\]]*\]\s*$', raw, re.M)
    if banner:
        raw = raw[banner.end():]
    paragraphs, current = [], []
    for line in raw.split('\n'):
        words = ' '.join(line.split())
        if not words:
            if current:
                paragraphs.append(' '.join(current))
                current = []
            continue
        current.append(words)
    if current:
        paragraphs.append(' '.join(current))
    # The running head: "Federal Register / Vol. ..." and "Presidential Documents".
    keep = [p for p in paragraphs if p != 'Presidential Documents'
            and not re.match(r'^Federal Register / Vol\. ', p)]
    return '\n'.join(keep).strip() + '\n'


def sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def now():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + 'Z'


class Client(object):
    """The live Federal Register. Tests pass an `http` that answers from recorded files."""

    def __init__(self, http=None, sleep=None):
        self.http = http or fetch_text.Http()
        self.sleep = sleep
        self.requests = []
        self.orders = {}

    # -- the network
    def _get_json(self, params):
        url = DOCUMENTS + '?' + urllib.parse.urlencode(params, doseq=True)
        self.requests.append(url)
        kwargs = {'sleep': self.sleep} if self.sleep else {}
        try:
            reply = fetch_text.get_with_retry(self.http, url, {'Accept': 'application/json'},
                                              **kwargs)
        except fetch_text.Unavailable as problem:
            raise Unavailable('The Federal Register did not answer: %s' % problem.message,
                              HOST)
        if reply.status != 200:
            raise Unavailable('The Federal Register answered %d.' % reply.status, HOST)
        try:
            return url, json.loads(reply.body.decode('utf-8'))
        except ValueError:
            raise Unavailable('The Federal Register sent something that is not JSON.', HOST)

    def _base(self, kinds=KINDS):
        params = [('conditions[type][]', 'PRESDOCU')]
        params += [('conditions[presidential_document_type][]', k) for k in kinds]
        params += [('fields[]', f) for f in FIELDS]
        return params

    # -- lookups
    def executive_order(self, number):
        """The executive order of this number, as recorded and settled (D158), or None when the Federal Register has none."""
        found = self._order(number)
        return settle(found, self._order) if found else None

    def _order(self, number):
        """The order's own record, unsettled, asked for once per client."""
        number = int(number)
        if number not in self.orders:
            self.orders[number] = self._fetch_order(number)
        return self.orders[number]

    def _fetch_order(self, number):
        url, payload = self._get_json(self._base(('executive_order',)) + [
            ('conditions[executive_order_numbers][]', str(int(number))), ('per_page', '5')])
        for raw in payload.get('results') or []:
            if str(raw.get('executive_order_number') or '') == str(int(number)):
                return dict(record_of(raw), looked_up_at=url)
        return None

    def memoranda_of(self, day):
        """Every presidential memorandum signed on this date (YYYY-MM-DD)."""
        url, payload = self._get_json(self._base(('memorandum',)) + [
            ('conditions[signing_date][is]', day), ('per_page', '20')])
        return [dict(record_of(raw), looked_up_at=url)
                for raw in payload.get('results') or [] if kind_of(raw) == 'memorandum']

    def lookup(self, citation):
        """The documents a citation from `citations_in` names: [] when none."""
        m = re.match(r'Executive Order (\d+)$', citation)
        if m:
            found = self.executive_order(m.group(1))
            return [found] if found else []
        m = re.match(r'Memorandum of (\d{4}-\d{2}-\d{2})$', citation)
        if m:
            return self.memoranda_of(m.group(1))
        return []

    def search(self, terms, page=SEARCH_PAGE):
        """One search: executive orders and memoranda matching any of the terms, by relevance.

        Returns {'query', 'url', 'count', 'searched_at', 'documents': [records]}.
        """
        # Each term is a quoted phrase, with the search's operator characters
        # taken out, so no term can turn into an exclusion or a group.
        words = []
        for term in terms or []:
            clean = ' '.join(re.sub(r'[^A-Za-z0-9\' .,]', ' ', term or '').split())
            if clean:
                words.append('"%s"' % clean)
        query = ' | '.join(words)
        searched_at = now()
        url, payload = self._get_json(self._base() + [
            ('conditions[term]', query), ('order', 'relevance'), ('per_page', str(page))])
        documents = [settle(record_of(raw), self._order) for raw in payload.get('results') or []
                     if kind_of(raw) in KINDS]
        return {'query': query, 'url': url, 'count': payload.get('count') or 0,
                'searched_at': searched_at, 'documents': documents}

    def read(self, document):
        """The document with its full text, read now: `text`, `sha256`, `text_url`, `read_at`."""
        address = document.get('raw_text_url') or ''
        if not address:
            raise Unavailable('The Federal Register gives no text for %s.'
                              % document.get('citation_name'), HOST)
        self.requests.append(address)
        kwargs = {'sleep': self.sleep} if self.sleep else {}
        try:
            reply = fetch_text.get_with_retry(self.http, address, {}, **kwargs)
        except fetch_text.Unavailable as problem:
            raise Unavailable('The Federal Register did not answer: %s' % problem.message,
                              HOST)
        if reply.status != 200:
            raise Unavailable('The Federal Register answered %d for the text of %s.'
                              % (reply.status, document.get('citation_name')), HOST)
        text = text_from(reply.body)
        return dict(document, text=text, sha256=sha256(text), text_url=address,
                    file_sha256=hashlib.sha256(reply.body).hexdigest(), read_at=now())


def source_version(document):
    """What a reader is told about the copy read: dates, citation, and when it was read."""
    parts = []
    if document.get('signing_date'):
        parts.append('signed %s' % document['signing_date'])
    if document.get('publication_date'):
        parts.append('published %s' % document['publication_date'])
    if document.get('citation'):
        parts.append(document['citation'])
    if document.get('read_at'):
        parts.append('read from the Federal Register %s' % document['read_at'][:10])
    return ', '.join(parts)


def as_candidate(document, label=''):
    """A document read in full, in the shape the judges' CANDIDATES blocks read."""
    return {'label': label, 'citation': document['citation_name'],
            'heading': document.get('title') or '', 'source': SOURCE,
            'source_name': SOURCE_NAME, 'source_version': source_version(document),
            'text': document['text'], 'sha256': document['sha256'],
            'url': document.get('text_url') or document.get('html_url') or '',
            'file_sha256': document.get('file_sha256') or '',
            'status': document.get('status'), 'status_label': document.get('status_label'),
            'document_number': document.get('document_number'),
            'fr_citation': document.get('citation'),
            'signing_date': document.get('signing_date'),
            'publication_date': document.get('publication_date')}


def summary(document):
    """What a record keeps of a document: identity, dates, address, hash, status."""
    keep = ('citation_name', 'kind', 'title', 'document_number', 'executive_order_number',
            'signing_date', 'publication_date', 'citation', 'html_url', 'text_url',
            'sha256', 'read_at', 'status', 'status_label', 'deciding_order')
    out = dict((k, document.get(k)) for k in keep if document.get(k) is not None)
    out['revoked_by'] = [dict(e) for e in document.get('revoked_by') or []]
    out['amended_by'] = [dict(e) for e in document.get('amended_by') or []]
    return out
