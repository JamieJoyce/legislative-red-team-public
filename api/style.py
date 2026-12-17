"""The style check behind gate 4 of "How version 1 is checked".

Gate 4 says every generated string passes the style check. This module is that
check. It is used by `api/gates.py` and by nothing else, and it decides whether
a string the tool wrote may be shown, not how good it is.

Two levels, because the tool writes everything twice (M1 step 6.11):

  `plain`         for a reader with no familiarity with policy, at about a 7th
                  grade reading level (working principle 7.1)
  `professional`  for a drafter or counsel, where a longer sentence and the
                  vocabulary of legislation are correct rather than a failure

The rules and their thresholds are in `api/style_rules.json`, lifted unchanged
from `demo/style/style.json` on November 16, 2026. The demo's linter has the
same rules and is advisory: it prints a failure and writes the page anyway
(`demo/DEMO-INVENTORY.md` item 10). That is gate 4 as a warning, which is the
design the roadmap rules out, so this copy refuses instead. When the demo is
fed by the engine, the demo's copy goes and this one remains.

Reading grade is Flesch-Kincaid, with the syllable counter and the sentence
splitter from the demo's linter. The splitter knows legal abbreviations, so
"5 U.S.C. 552" is not read as three sentences. The grade has two thresholds:
no single plain string may exceed `grade_max`, and the average across a run's
plain strings may not exceed `grade_avg`. One hard sentence is allowed; a
document that is hard throughout is not.

What the caller must supply. A string is checked against the kind of thing it
is, because a title is not prose and a label is not a sentence. The caller
names the kind; this module never guesses it from a field name, which is what
the demo's linter does and why its rules are tied to the demo's data shape.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, 'style_rules.json')

with open(RULES_PATH, encoding='utf-8') as _handle:
    RULES = json.load(_handle)

LEVELS = ('plain', 'professional')

# Reading grade is a goal, not a gate. Project lead, November 17, 2026: "the
# reading level is a goal, not a gate to prevent any information from displaying
# if it fails."
#
# Claude had the run-level average withholding an entire analysis, which means
# refusing to show a reader a true finding because the prose around it was
# dense. Stated plainly that is indefensible: the reader loses the information
# and gains nothing. So a grade problem is advisory. It is measured, reported and
# worth acting on when the writing is revised, and it never withholds anything.
#
# Matched on the opening words of the two messages that produce them, which is
# why those strings are fixed and tested rather than reworded freely.
ADVISORY_MARKERS = ('reads at grade', 'averages grade')


def is_advisory(problem):
    """Whether a style problem is a goal missed rather than a fault to withhold on."""
    return any(problem.startswith(marker) or marker in problem
               for marker in ADVISORY_MARKERS)


def split_problems(problems):
    """(blocking, advisory). Only the first may withhold anything."""
    blocking, advisory = [], []
    for problem in problems:
        (advisory if is_advisory(problem) else blocking).append(problem)
    return blocking, advisory

# What a string is, which decides which rules reach it.
#   label     a few words naming something; not a sentence and not graded
#   title     a finding's name; bounded in length
#   question  must contain a question
#   head      a heading over prose; a sentence
#   prose     everything else
KINDS = ('label', 'title', 'question', 'head', 'prose')

# Written as code points so this file itself holds no dash, and the project's
# own dash lint keeps full coverage rather than skipping the module.
EM_DASH = chr(0x2014)
EN_DASH = chr(0x2013)

# A sentence needs a verb. Loose on purpose: a false alarm here withholds a true
# finding, which is the expensive direction to be wrong in.
#
# The demo's pattern is the starting point, with two corrections it needed. It
# matched -s and -ed words only in lower case, so a sentence opening on a
# capitalized plural lost its verb, and it carried no irregular verbs, so
# "Readers get no warning" read as verbless. Both were found by this module's
# own tests on a sentence the tool would really write.
IRREGULAR = (
    'get|gets|got|give|gives|gave|take|takes|took|make|makes|made|say|says|said'
    '|go|goes|went|let|lets|keep|keeps|kept|leave|leaves|left|find|finds|found'
    '|set|sets|put|puts|run|runs|ran|hold|holds|held|come|comes|came|know|knows'
    '|knew|show|shows|think|thinks|thought|begin|begins|began|become|becomes'
    '|became|mean|means|meant|meet|meets|met|pay|pays|paid|read|reads|write'
    '|writes|wrote|lose|loses|lost|win|wins|won|bring|brings|brought|choose'
    '|chooses|chose|fall|falls|fell|rise|rises|rose|send|sends|sent|spend|spends'
    '|spent|stand|stands|stood|tell|tells|told|cut|cuts|cost|costs|bar|bars'
    '|bind|binds|bound')
VERB = re.compile(
    r"\b(is|are|was|were|be|been|being|am|has|have|had|does|do|did|can|could"
    r"|would|will|must|may|might|should|shall|" + IRREGULAR + r"|[a-z]+s|[a-z]+ed)\b",
    re.I)

# Prose that opens with a bare predicate: "Wants the deadline moved." The tool
# writes about parties, so a sentence with no subject has lost one.
SUBJECT_START = re.compile(
    r"^(Want|Wants|Needs|Need|Prefers|Prefer|Favors|Favor|Opposes|Oppose|Permitted"
    r"|Depends|Likely|Benefits|Seeks|Seek|Supports|Support|Values|Value|Sees|See"
    r"|Fears|Fear|Gains|Gain|Loses|Lose|Keeps|Reads)\b")

# Abbreviations whose period does not end a sentence. Citations are full of them.
ABBREVIATION = re.compile(
    r"\b(U\.S\.C|U\.S|H\.R|H\. Res|S\. Res|v|Inc|Co|Corp|Jr|Sr|No|Nos|Fed|R|Evid"
    r"|Civ|Crim|P|Pub|L|Stat|Rep|Sen|Mr|Ms|Dr|St|Cir|Cl|App|Supp|F|Ct|ed|e\.g"
    r"|i\.e|cf|al)\.(?=\s)")

_DOT = '․'  # stands in for an abbreviation's period while sentences are split
_CITATION = re.compile(r"\bv\.? .*\(\d{4}\)|U\.S\.C\.|\d+ U\.S\. \d+")


def syllables(word):
    """Vowel-group count, with a silent final e removed. Good enough for a grade."""
    letters = re.sub(r'[^a-z]', '', word.lower())
    if not letters:
        return 0
    count = len(re.findall(r'[aeiouy]+', letters))
    if letters.endswith('e') and count > 1 and not letters.endswith('le'):
        count -= 1
    return max(1, count)


def sentences(text):
    """Split into sentences without breaking at an abbreviation's period."""
    masked = ABBREVIATION.sub(lambda m: m.group(0)[:-1] + _DOT, text.strip())
    parts = re.split(r'(?<=[.!?])\s+|(?<=[.!?]["”])\s+(?=[A-Z])', masked)
    return [p.replace(_DOT, '.') for p in parts if p.strip()]


def grade(text):
    """Flesch-Kincaid grade level. 0 for a string with no sentence in it."""
    said = [s for s in sentences(text) if s.strip()]
    words = re.findall(r"[A-Za-z][A-Za-z'\-]*", text)
    if not said or not words:
        return 0.0
    return (0.39 * len(words) / len(said)
            + 11.8 * sum(syllables(w) for w in words) / len(words)
            - 15.59)


def _level_rules(level):
    return RULES['plain'] if level == 'plain' else RULES['pro']


def check_string(text, level, kind='prose'):
    """Every style problem with one generated string. Empty list means it passes.

    Returns problems rather than raising, because a stage that is about to write
    a claim needs all of them at once so it can rewrite the string, and because
    a gate reports what failed rather than stopping at the first thing.
    """
    problems = []
    if level not in LEVELS:
        return ['level is %r, which is not plain or professional' % (level,)]
    if kind not in KINDS:
        return ['kind is %r, which is not one of %s' % (kind, ', '.join(KINDS))]
    if not isinstance(text, str) or not text.strip():
        return ['the string is empty']

    rules = _level_rules(level)
    lowered = text.lower()

    if EM_DASH in text or EN_DASH in text:
        problems.append('contains a dash, which nothing the tool writes may use')
    if level == 'plain' and ';' in text:
        problems.append('contains a semicolon, which plain language does not use')
    for idiom in RULES['idioms']:
        if idiom in lowered:
            problems.append('uses the figure of speech "%s"' % idiom)
    if level == 'plain':
        hits = [w for w in RULES['plain_jargon'] if w in lowered]
        # "section " is inside "subsection", so a longer hit swallows a shorter one and
        # the reader is told about the term they actually wrote.
        for word in hits:
            if any(word != other and word.strip() in other.strip() for other in hits):
                continue
            problems.append('uses the term "%s", which plain language does not' % word)

    if kind == 'label':
        return problems

    if not re.search(r'[.?!"”)]$', text.strip()):
        problems.append('does not end as a sentence')

    if kind in ('title', 'question', 'head'):
        for vague in RULES['vague']:
            if (re.search(r'\b' + re.escape(vague) + r'\b', lowered)
                    and not re.search(re.escape(vague)
                                      + r'\s+(for|on|about|of|to|that|in|against)\b', lowered)):
                problems.append('says "%s" without saying which one' % vague)

    if kind == 'title':
        low, high = rules['title']
        count = len(text.split())
        if count < low or count > high:
            problems.append('the title is %d words, and wants %d to %d' % (count, low, high))
        if level == 'professional' and not text.strip().endswith('.'):
            problems.append('a professional title ends with a period')

    if kind == 'question' and '?' not in text:
        problems.append('is a question and has no question mark')

    for sentence in sentences(text):
        words = sentence.split()
        if len(words) > rules['sentence'] and kind != 'title':
            problems.append('a sentence of %d words, and the limit is %d: "%s"'
                            % (len(words), rules['sentence'], sentence[:60]))
        if len(words) < 4:
            problems.append('the fragment "%s"' % sentence[:60])
        elif not VERB.search(sentence) and not _CITATION.search(sentence):
            problems.append('no verb in "%s"' % sentence[:60])

    if kind in ('prose', 'head') and SUBJECT_START.match(text):
        problems.append('starts without a subject: "%s"' % text[:40])

    if level == 'plain' and len(text.split()) > 7:
        measured = grade(text)
        if measured > rules['grade_max']:
            problems.append('reads at grade %.1f, and the limit is %.1f'
                            % (measured, rules['grade_max']))
    return problems


def check_strings(items):
    """Every style problem across a run's generated strings, plus the average grade.

    `items` is a sequence of (where, text, level, kind). `where` is whatever the
    caller uses to name the string in a report, and is passed through untouched.

    The average is the second half of working principle 7.1. A single hard
    sentence is allowed by `grade_max`; a plain text that is hard throughout is
    not, and only a check across the whole run can see that.
    """
    problems = []
    grades = []
    for where, text, level, kind in items:
        for problem in check_string(text, level, kind):
            problems.append((where, problem))
        if level == 'plain' and isinstance(text, str) and len(text.split()) > 7:
            grades.append(grade(text))
    if grades:
        average = sum(grades) / len(grades)
        limit = RULES['plain']['grade_avg']
        if average > limit:
            problems.append(
                (None, 'the plain language averages grade %.1f across %d strings, '
                       'and the limit is %.1f' % (average, len(grades), limit)))
    return problems
