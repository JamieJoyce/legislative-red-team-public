"""A U.S. Code citation: the public laws behind the section, for the reader to choose from.

Roadmap M2 step 3.3: "A public law number or U.S. Code citation: map it to the
enacting measure through Congress.gov or GovInfo." A Code section is usually the
work of several laws: the one that added it and each that amended it. They are
listed in the section's source credit, which the current-law corpus keeps in its
`usc_credits` table (`tools/build_corpus.py --add-credits`). This module reads
that table and answers with every public law the credit names, newest first, so
the reader picks the law and the law number route (`identify.resolve_law`) takes
over from there. Nothing is chosen for the reader, as with a title (D150).

The law listed first in the credit is marked as such. That is what the credit
says, not a judgment about which law matters most: a credit can open with a
codification act (5 U.S.C. 552 opens with Pub. L. 89-554, which recodified title
5) or with a law cited by chapter before laws were numbered, which has no number
to list.

Standard library only.
"""
import json
import os
import sqlite3

import current_law
import identify


def corpus_path():
    return os.environ.get(current_law.CORPUS_ENV) or current_law.DEFAULT_PATH


def citation_text(title, section):
    return '%s U.S.C. %s' % (title, section)


def _describe(law):
    parts = [p for p in law.get('parts') or [] if p]
    bits = []
    if parts:
        bits.append(', '.join(parts))
    if law.get('stat'):
        bits.append(law['stat'])
    return '; '.join(bits)


def matches_from(laws):
    """Choices in the shape of a title match (api/title_search.py), newest law first."""
    out = []
    for law in sorted(laws, key=lambda l: (l.get('date') or '', l['congress'], l['number']),
                      reverse=True):
        entry = {'measure_id': 'pl-%d-%d' % (law['congress'], law['number']),
                 'congress': law['congress'], 'citation': law['citation'],
                 'title': _describe(law), 'date': law.get('date')}
        if law.get('opens'):
            entry['note'] = "Listed first in the section's source credit."
        out.append(entry)
    return out


def lookup(title, section, path=None):
    """The choices for one Code section. Raises identify.Unresolvable with the reason."""
    cited = citation_text(title, section)
    path = path or corpus_path()
    if not os.path.exists(path):
        raise identify.Unresolvable(
            'U.S. Code citations cannot be looked up on this server, because it has no copy '
            'of the Code. Give the bill or public law number instead.', 'no_corpus')
    db = sqlite3.connect('file:%s?mode=ro' % path, uri=True)
    try:
        try:
            # The parser lowercases the section ("1028A" is read as "1028a"); the
            # Code writes some with a capital letter (18 U.S.C. 1028A). No two
            # citations in the table differ only by case, so the match ignores case.
            row = db.execute('SELECT heading, status, laws, citation FROM usc_credits '
                             'WHERE citation = ? COLLATE NOCASE', (cited,)).fetchone()
            point = db.execute("SELECT value FROM meta WHERE key = 'usc_label'").fetchone()
        except sqlite3.OperationalError:
            raise identify.Unresolvable(
                'U.S. Code citations cannot be looked up on this server yet, because its copy '
                'of the Code has no source credits. Give the bill or public law number instead.',
                'no_corpus')
    finally:
        db.close()
    if row is None:
        raise identify.Unresolvable(
            'The U.S. Code (%s) has no section %s. Check the title and section number.'
            % (point[0] if point else 'the copy on this server', cited), 'not_found')
    heading, status, laws, cited = row[0], row[1], json.loads(row[2]), row[3]
    if not laws:
        raise identify.Unresolvable(
            "The source credit of %s names no public law by number, so there is no bill to "
            'open from it. Paste the text instead.' % cited, 'no_law')
    return {'citation': cited, 'heading': heading, 'status': status,
            'matches': matches_from(laws)}
