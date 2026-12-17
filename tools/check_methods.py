"""Check 12: no change to the method without the project lead's decision (D140).

The project lead, November 21, 2026: "the methodology and the methods decisions
should be mine." Claude had changed the method again and again without asking:
cutting the demo's question list (D52), replacing a review lens (D136), and
letting the skeptic drop what other laws share (D135 to D139), each found only
when a run lost something.

What this guards. Every step prompt in `api/prompts/`, and the named constants
and functions in `METHOD` below that decide what is read, found, rated, dropped,
researched, shown or withheld. Each has a fingerprint (sha256 of its text) in
`docs/methods-approved.json`, with the decision that approved it. The check
fails when a fingerprint differs from its approval, or something guarded has no
approval, and says what changed.

How a change is approved. Ask the project lead, write their words into a decision
entry in `docs/decisions.md` with a line beginning "**The project lead's words.**",
then run:

    python3 tools/check_methods.py --approve D140

which records the new fingerprints under that decision. It refuses a decision
that is not in the log or has no such line. It cannot tell real words from
invented ones; CLAUDE.md forbids the second, and the approval and the entry it
names are in the same commit, where the lead can read them.

The first approvals are marked `baseline`: the method as it stood when the guard
was built, not reviewed by the project lead. The audit of D140 lists what in it
Claude chose; the lead's answers replace `baseline` with a decision.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, 'docs', 'methods-approved.json')
DECISIONS = os.path.join(ROOT, 'docs', 'decisions.md')
PROMPTS = os.path.join(ROOT, 'api', 'prompts')
BASELINE = 'baseline'
LEAD_LINE = "**The project lead's words.**"

# Named constants and functions that are method, by file. A constant's
# fingerprint is the text of its value; a function's is its whole source.
METHOD = {
    'api/pipeline.py': {
        'constants': ['READS', 'DATA_FOR', 'CONTEXT_FOR', 'CONTEXT_OPTIONAL', 'FANS_OVER',
                      'MODEL_FOR', 'RATING_STEPS', 'DEPENDS_ON', 'PROFESSIONAL_DEPENDS_ON',
                      'NO_FORCE_RULE', 'PURPOSE_RULE', 'POINTS_AT_SENTENCES', 'WITHOUT_HOUSE_RULES', 'FINDING_SOURCES',
                      'FIND_STEPS', 'SKEPTIC_VERDICTS', 'SKEPTIC_BATCH', 'SKEPTIC_REPEAT_SHARE',
                      'FOR_THE_SKEPTIC', 'WRITING_BATCH', 'CONFLICT_SEARCHES_PER_CALL',
                      'CONFLICT_FETCHES_PER_CALL', 'STAKEHOLDER_SEARCHES_PER_CALL',
                      'INQUIRY_SEARCHES_PER_CALL', 'INQUIRY_FETCHES_PER_CALL',
                      'RESEARCH_TOOLS', 'RESEARCH_DEPTHS', 'DEFAULT_RESEARCH',
                      'QUICK_SEARCHES_PER_CALL', 'QUICK_FETCHES_PER_CALL',
                      'QUESTIONS_SEARCHES_PER_CALL', 'QUESTIONS_FETCHES_PER_CALL',
                      'REGISTERS', 'DEFAULT_REGISTER', 'ABSENCE_SCOPE_LIMIT',
                      'DETECT_ALWAYS', 'DETECT_WHEN_CUED', 'CUE_MATCHED_STEPS'],
        'functions': ['tools_for', 'units_for', 'judge', 'after_the_skeptic', 'skeptic_plan',
                      'scope_rows', 'held_open', 'consolidation', 'for_the_skeptic',
                      'absence_scope_allowed', 'split_patterns',
                      # D141: the text every finding step is told about the library and
                      # about browsing.
                      'knowledge_block', 'house_rules',
                      # D147: what each step waits for and is given to read.
                      'depends_on', 'data_section', 'carry_forward'],
    },
    'api/facts.py': {'constants': ['FACT_BATCH'], 'functions': ['held_outcomes', 'batches']},
    'api/analyse.py': {'constants': [],
                       'functions': ['apply_skeptic', 'settle_held', 'consolidate',
                                     'merge_plain_review', 'apply_writing',
                                     # D142: which cues are read and shown.
                                     'cue_claims', 'shown_cues',
                                     # D143: what the bigger picture and stakeholders show.
                                     'bigger_claims', 'shown_bigger_picture',
                                     'shown_stakeholders']},
    'api/current_law.py': {'constants': ['PER_SOURCE', 'NEEDS_SEARCH'],
                           'functions': ['bigger_rows', 'other_absence_claims',
                                         # D153: the live Federal Register search.
                                         'search_federal_register',
                                         # D158: the none-found wording names only
                                         # what was not searched.
                                         'bounded_note', 'unsearched_sources']},
    'api/law_check.py': {'constants': [], 'functions': ['current_law_block',
                                                        # D143: unchecked law.
                                                        'law_statements', 'unchecked_law',
                                                        # D153: cited orders, revoked ones.
                                                        'fetch_documents', 'revoked_law']},
    # D153: which presidential documents count, how a citation is read, and
    # what makes one not current law.
    'api/federal_register.py': {'constants': ['KINDS', 'SEARCH_PAGE', 'EO_CITE', 'MEMO_CITE',
                                              'ENDS_FORCE'],
                                'functions': ['citations_in', 'status_of',
                                              # D158: a reinstatement by a later-revoked order.
                                              'settle', '_deciding_said']},
    'api/gates.py': {'constants': ['GATE_2_APPLIES_TO'], 'functions': None},
    # D165: what of a pasted text is compared with the official versions, and
    # which official version is opened (D161, enrolled first).
    'api/version_match.py': {'constants': ['MEASURE_STARTS', 'MEASURE_KIND', 'PRINTER_NOTE',
                                           'ATTEST', 'ATTEST_SIGNER', 'PASSED', 'SIGNATURE',
                                           'BROKEN_WORD', 'WORD'],
                             'functions': ['_measure_lines', 'attestation_start', 'measure_only',
                                           'long_title', 'words', 'sections', 'compare',
                                           '_date_key']},
    # D146: which withheld findings are asked again, how, and what is taken back.
    'api/recovery.py': {'constants': ['RECOVER_GATES'],
                        'functions': ['queued', 'request_for', 'apply']},
}


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as handle:
        return handle.read()


def fingerprints():
    """{item: sha256} for everything guarded, as the files stand now."""
    out = {}
    for name in sorted(os.listdir(PROMPTS)):
        if name.endswith('.txt'):
            path = 'api/prompts/' + name
            out['prompt ' + path] = _sha(_read(path))
    for path, wanted in sorted(METHOD.items()):
        source = _read(path)
        tree = ast.parse(source)
        constants, functions = {}, {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        constants[target.id] = ast.get_source_segment(source, node.value)
            elif isinstance(node, ast.FunctionDef):
                functions[node.name] = ast.get_source_segment(source, node)
        for name in wanted['constants']:
            if name not in constants:
                raise SystemExit('check_methods: %s no longer defines %s. Update METHOD in '
                                 'tools/check_methods.py with the change.' % (path, name))
            out['constant %s %s' % (path, name)] = _sha(constants[name])
        names = sorted(n for n in functions if n.startswith('gate_')) \
            if wanted['functions'] is None else wanted['functions']
        for name in names:
            if name not in functions:
                raise SystemExit('check_methods: %s no longer defines %s(). Update METHOD in '
                                 'tools/check_methods.py with the change.' % (path, name))
            out['function %s %s' % (path, name)] = _sha(functions[name])
    return out


def load_manifest():
    try:
        with open(MANIFEST, encoding='utf-8') as handle:
            return json.load(handle)
    except (IOError, OSError, ValueError):
        return {'approved': {}}


def save_manifest(manifest):
    with open(MANIFEST, 'w', encoding='utf-8') as handle:
        json.dump(manifest, handle, indent=1, sort_keys=True)
        handle.write('\n')


def decision_has_lead_words(decision):
    """Whether the decision entry exists and records the project lead's words."""
    text = _read('docs/decisions.md')
    match = re.search(r'^### %s\. .*?(?=^### D\d+\. |\Z)' % re.escape(decision), text,
                      re.M | re.S)
    return bool(match) and LEAD_LINE in match.group(0)


def differences(manifest=None, now=None):
    manifest = manifest or load_manifest()
    now = now if now is not None else fingerprints()
    approved = manifest.get('approved') or {}
    changed = [k for k in sorted(now) if k in approved and approved[k]['sha256'] != now[k]]
    new = [k for k in sorted(now) if k not in approved]
    gone = [k for k in sorted(approved) if k not in now]
    return changed, new, gone


def approve(decision, baseline=False):
    if not baseline and not re.match(r'^D\d+$', decision or ''):
        raise SystemExit('give a decision number, for example --approve D140')
    if not baseline and not decision_has_lead_words(decision):
        raise SystemExit("%s is not in docs/decisions.md with a \"%s\" line. Ask the project "
                         "lead, record their words in the entry, then approve." % (decision, LEAD_LINE))
    manifest = load_manifest()
    if baseline and manifest.get('approved'):
        # The baseline was recorded once, when the guard was built (D140). Run
        # again, it would approve whatever changed since with no decision.
        raise SystemExit('the baseline exists already; a change needs --approve D<number> '
                         'with the project lead\'s words')
    now = fingerprints()
    changed, new, gone = differences(manifest, now)
    approved = manifest.setdefault('approved', {})
    for key in changed + new:
        approved[key] = {'sha256': now[key], 'by': BASELINE if baseline else decision}
    for key in gone:
        approved.pop(key, None)
    save_manifest(manifest)
    return changed, new, gone


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--approve', metavar='DECISION',
                        help='record the current method under this decision entry')
    parser.add_argument('--baseline', action='store_true',
                        help='record the current method as the unreviewed baseline (D140 only)')
    args = parser.parse_args(argv)
    if args.baseline:
        changed, new, gone = approve(None, baseline=True)
        print('baseline recorded: %d items' % len(load_manifest()['approved']))
        return 0
    if args.approve:
        changed, new, gone = approve(args.approve)
        print('approved under %s: %d changed, %d new, %d removed'
              % (args.approve, len(changed), len(new), len(gone)))
        return 0
    changed, new, gone = differences()
    if not (changed or new or gone):
        approved = load_manifest()['approved']
        unreviewed = len([v for v in approved.values() if v['by'] == BASELINE])
        print('the method matches its approvals (%d items, %d still the unreviewed baseline)'
              % (len(approved), unreviewed))
        return 0
    print('The method changed without the project lead\'s decision (CLAUDE.md, "The project lead decides", item 1):')
    for label, keys in (('changed', changed), ('new', new), ('removed', gone)):
        for key in keys:
            print('  %-8s %s' % (label, key))
    print('Ask the project lead. Record their words in docs/decisions.md under "%s", then run '
          'python3 tools/check_methods.py --approve D<number>. If the change was not meant to '
          'touch the method, undo it.' % LEAD_LINE)
    return 1


if __name__ == '__main__':
    sys.exit(main())
