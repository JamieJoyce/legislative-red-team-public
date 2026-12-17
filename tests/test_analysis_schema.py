"""The analysis schema version 1: its gates, and that Python and SQL agree.

Two jobs. First, that the ninth gate actually refuses what it is meant to
refuse, because a gate nobody tests is a comment. Second, that api/schema.py
and api/schema/001_analysis.sql still say the same thing, since the Python copy
exists to catch a failing claim before the database does and is worthless if the
two drift apart.

These tests need no database. They read the DDL as text.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analysis_schema as schema  # noqa: E402

def _all_ddl():
    """Every schema file, in order, as one string.

    It used to be 001 alone, which meant 002 was never compared against Python
    at all and a type extended by a later file looked unchanged. Reading the
    folder keeps the comparison honest as files are added.
    """
    folder = os.path.join(ROOT, 'api', 'schema')
    parts = []
    for name in sorted(os.listdir(folder)):
        if name.endswith('.sql'):
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                parts.append(handle.read())
    return '\n'.join(parts)


DDL = _all_ddl()


def a_run(**over):
    run = {
        'run_id': 'r1', 'kind': 'pipeline', 'subject_ref': '119-hr-8470-ih',
        'subject_hash': 'abc', 'index_version': 'ba8270ef', 'pipeline_version': 'p1',
        'status': 'queued', 'stages': [],
    }
    run.update(over)
    return run


def a_coverage(**over):
    cov = {
        'coverage_id': 'c1', 'run_id': 'r1',
        'claim_actor': 'state and local agencies',
        'claim_duty': 'obtain a warrant before accessing third-party data',
        'claim_subject': 'personal data held by companies',
        'claim_kind': 'bigger_picture_row', 'verdict': 'none_found',
        'lexical_pass': True, 'semantic_pass': True,
        'searched_at': '2026-11-14T00:00:00Z',
        'sources': [{'source': 'usc', 'source_version': '2023'}],
        'provisions': [],
        'search_terms': {'actor': ['agency'], 'duty': ['warrant'], 'subject': ['data']},
        'settled': True,
    }
    cov.update(over)
    return cov


def a_finding(**over):
    f = {
        'finding_id': 'f1', 'run_id': 'r1', 'family': 'actors', 'kind': 'tradeoff',
        'title': 'The warrant requirement applies to an undefined term.',
        'plain_summary': 'The bill never says which governments it means.',
        'professional_detail': 'Section 3119 uses "the government" without definition.',
        'severity': 'critical', 'confidence': 'high', 'status': 'open',
    }
    f.update(over)
    return f


def a_row(**over):
    r = {
        'row_id': 'b1', 'run_id': 'r1', 'ordinal': 5,
        'part': 'State and local surveillance',
        'note_plain': 'The bill does not define the words "the government".',
        'note_professional': 'Coverage depends on the undefined term "the government".',
        'reach': 'untouched',
    }
    r.update(over)
    return r


class Gate9OnFindings(unittest.TestCase):
    """A finding that says the law supplies nothing needs the search behind it."""

    def test_a_claim_of_absence_cannot_be_shown_without_a_coverage_record(self):
        problems = schema.check_finding(a_finding(claims_absence=True, shown=True))
        self.assertTrue(any('gate 9' in p for p in problems), problems)

    def test_the_same_claim_is_fine_once_it_has_one(self):
        f = a_finding(claims_absence=True, shown=True, coverage_id='c1')
        self.assertEqual(schema.check_finding(f), [])

    def test_an_unshown_claim_of_absence_is_allowed_while_the_search_is_pending(self):
        f = a_finding(claims_absence=True, shown=False)
        self.assertEqual(schema.check_finding(f), [])

    def test_a_finding_that_claims_nothing_absent_is_unaffected(self):
        self.assertEqual(schema.check_finding(a_finding(shown=True)), [])

    def test_a_coverage_record_on_a_finding_that_claims_no_absence_is_rejected(self):
        f = a_finding(coverage_id='c1', claims_absence=False)
        problems = schema.check_finding(f)
        self.assertTrue(any('belongs only to a claim about current law' in p for p in problems),
                        problems)

    def test_an_amendment_without_its_source_is_rejected(self):
        f = a_finding(proposed_amendment='Strike "the government".')
        self.assertTrue(any('together or not at all' in p for p in schema.check_finding(f)))


class TheDemosVocabularyIsAccepted(unittest.TestCase):
    """Every severity, confidence and kind the demo actually uses must validate.

    M1 step 2 says the schema starts from the demo's data shape. If a value the
    working tool uses on 118 findings would be rejected here, the schema is wrong
    rather than the demo.
    """

    def test_every_value_in_the_demo_analyses_is_in_the_vocabulary(self):
        import glob
        import json
        seen_sev, seen_conf, seen_kind = set(), set(), set()
        files = glob.glob(os.path.join(ROOT, 'demo', 'analysis', '*.json'))
        self.assertTrue(files, 'no demo analyses found to check against')
        for path in files:
            for f in json.load(open(path, encoding='utf-8'))['findings']:
                seen_sev.add(f.get('sev'))
                seen_conf.add(f.get('conf'))
                seen_kind.add(f.get('kind'))
        self.assertEqual(seen_sev - set(schema.SEVERITIES), set())
        self.assertEqual(seen_conf - set(schema.CONFIDENCES), set())
        self.assertEqual(seen_kind - set(schema.FINDING_KINDS), set())


class Gate9OnBiggerPictureRows(unittest.TestCase):
    """The reach label is a claim about law outside the measure, so it is covered too."""

    def test_untouched_cannot_be_shown_without_a_coverage_record(self):
        problems = schema.check_bigger_picture_row(a_row(reach='untouched', shown=True, about_law=True))
        self.assertTrue(any('gate 9' in p for p in problems), problems)

    def test_partly_cannot_be_shown_without_one_either(self):
        problems = schema.check_bigger_picture_row(a_row(reach='partly', shown=True, about_law=True))
        self.assertTrue(any('gate 9' in p for p in problems), problems)

    def test_reached_needs_none_because_it_claims_nothing_about_other_law(self):
        self.assertEqual(schema.check_bigger_picture_row(a_row(reach='reached', shown=True)), [])

    def test_untouched_is_fine_once_the_search_is_recorded(self):
        r = a_row(reach='untouched', shown=True, coverage_id='c1')
        self.assertEqual(schema.check_bigger_picture_row(r), [])


class CoverageRecords(unittest.TestCase):
    """A negative is only as good as the account of how it was reached."""

    def test_a_well_formed_negative_passes(self):
        self.assertEqual(schema.check_coverage(a_coverage()), [])

    def test_a_negative_that_names_a_provision_is_a_contradiction(self):
        cov = a_coverage(provisions=[{
            'citation': '18 U.S.C. 2711(4)', 'authority_sha256': 'ff',
            'quoted_passage': 'the term "governmental entity" means',
            'binds_actor': 'any State or political subdivision',
            'reach_note': 'binds them for stored communications only'}])
        self.assertTrue(any('none_found' in p for p in schema.check_coverage(cov)))

    def test_partial_must_name_what_covers_the_ground(self):
        problems = schema.check_coverage(a_coverage(verdict='partial'))
        self.assertTrue(any('no provision is named' in p for p in problems))

    def test_a_search_with_no_sources_cannot_bound_its_own_claim(self):
        problems = schema.check_coverage(a_coverage(sources=[]))
        self.assertTrue(any('cannot be worded' in p for p in problems))

    def test_a_search_that_ran_no_pass_is_not_a_search(self):
        problems = schema.check_coverage(a_coverage(lexical_pass=False, semantic_pass=False))
        self.assertTrue(any('no search happened' in p for p in problems))

    def test_the_claim_must_be_written_out_so_it_can_be_repeated(self):
        problems = schema.check_coverage(a_coverage(claim_duty='  '))
        self.assertTrue(any('claim_duty' in p for p in problems))


class Runs(unittest.TestCase):
    def test_a_queued_run_has_no_finish_time(self):
        problems = schema.check_run(a_run(status='queued', finished_at='2026-11-14T00:00:00Z'))
        self.assertTrue(any('finished_at is set' in p for p in problems))

    def test_a_complete_run_must_have_one(self):
        problems = schema.check_run(a_run(status='complete'))
        self.assertTrue(any('finished_at is missing' in p for p in problems))

    def test_an_unknown_stage_id_is_rejected(self):
        problems = schema.check_run(a_run(stages=[{'stage_id': 'S99', 'status': 'pending'}]))
        self.assertTrue(any('P01 to P11' in p for p in problems))

    def test_a_repeated_stage_is_rejected(self):
        problems = schema.check_run(a_run(stages=[
            {'stage_id': 'P01', 'status': 'complete'},
            {'stage_id': 'P01', 'status': 'complete'}]))
        self.assertTrue(any('appears twice' in p for p in problems))

    def test_a_run_cannot_supersede_itself(self):
        problems = schema.check_run(a_run(superseded_by_run_id='r1'))
        self.assertTrue(any('supersedes itself' in p for p in problems))


class ProvisionLinks(unittest.TestCase):
    def test_the_span_must_match_the_length_of_the_quote(self):
        link = {'finding_id': 'f1', 'section_id': 'sec3/a', 'char_start': 0,
                'char_end': 4, 'quoted_text': 'the government', 'role': 'trigger'}
        self.assertTrue(any('one of them is wrong' in p
                            for p in schema.check_provision_link(link)))

    def test_a_matching_span_passes(self):
        link = {'finding_id': 'f1', 'section_id': 'sec3/a', 'char_start': 10,
                'char_end': 10 + len('the government'), 'quoted_text': 'the government',
                'role': 'trigger'}
        self.assertEqual(schema.check_provision_link(link), [])


class PythonAndSqlAgree(unittest.TestCase):
    """The Python copy exists to catch a failure early. Drift makes it a liability."""

    def _sql_enum(self, name):
        """An enum's values, including any a later schema file adds to it.

        A type created in 001 and extended by `alter type ... add value` in 003
        reads as unchanged if only the create is parsed, so the Python copy
        could drift from the database while this test passed.
        """
        m = re.search(r"create type %s as enum \(([^)]*)\)" % name, DDL, re.S)
        self.assertIsNotNone(m, 'the DDL has no enum called %s' % name)
        values = list(re.findall(r"'([a-z_]+)'", m.group(1)))
        for added in re.findall(
                r"alter type %s add value(?: if not exists)? '([a-z_]+)'" % name, DDL):
            if added not in values:
                values.append(added)
        return tuple(values)

    def test_every_vocabulary_matches(self):
        for sql_name, values in (
            ('analysis_run_kind', schema.RUN_KINDS),
            ('analysis_run_status', schema.RUN_STATUSES),
            ('stage_status', schema.STAGE_STATUSES),
            ('finding_severity', schema.SEVERITIES),
            ('finding_confidence', schema.CONFIDENCES),
            ('finding_kind', schema.FINDING_KINDS),
            ('finding_status', schema.FINDING_STATUSES),
            ('amendment_source', schema.AMENDMENT_SOURCES),
            ('provision_link_role', schema.LINK_ROLES),
            ('bigger_picture_reach', schema.REACHES),
            ('coverage_verdict', schema.VERDICTS),
            ('claim_kind', schema.CLAIM_KINDS),
        ):
            self.assertEqual(self._sql_enum(sql_name), values, sql_name)

    def test_the_stage_list_matches_row_for_row(self):
        rows = re.findall(r"\('(P\d\d)',\s*(\d+),\s*'([^']*)',\s*'([^']*)'\)", DDL)
        self.assertEqual(len(rows), len(schema.STAGES))
        for (sid, ordinal, name, ref), expected in zip(rows, schema.STAGES):
            self.assertEqual((sid, int(ordinal), name, ref), expected)

    def test_there_are_eleven_stages_because_the_spec_says_s01_to_s11(self):
        self.assertEqual(schema.STAGE_IDS[0], 'P01')
        self.assertEqual(schema.STAGE_IDS[-1], 'P11')
        self.assertEqual(len(schema.STAGES), 11)

    def test_the_ddl_carries_both_halves_of_gate_nine(self):
        self.assertIn('finding_gate9_absence_is_checked', DDL)
        self.assertIn('row_gate9_absence_is_checked', DDL)

    def test_the_coverage_stage_is_one_of_the_stages(self):
        self.assertIn(schema.COVERAGE_STAGE, schema.STAGE_IDS)


if __name__ == '__main__':
    unittest.main()
