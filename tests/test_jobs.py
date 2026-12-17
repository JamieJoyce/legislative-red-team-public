"""The job runner's decisions, and that its SQL matches its tables. M1 step 1.

The statements are tested against the real database by
api/schema/verify_schema.sh, which needs PostgreSQL running. These tests cover
the decisions a worker makes between statements, which need no database, and
check that the SQL and the DDL still refer to the same columns.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import jobs  # noqa: E402

with open(os.path.join(ROOT, 'api', 'schema', '002_jobs.sql'), encoding='utf-8') as handle:
    DDL = handle.read()


class Backoff(unittest.TestCase):
    def test_the_first_attempt_runs_at_once(self):
        self.assertEqual(jobs.backoff_seconds(0), 0)

    def test_it_doubles(self):
        self.assertEqual(
            [jobs.backoff_seconds(n) for n in (1, 2, 3, 4)],
            [2, 4, 8, 16])

    def test_it_is_capped(self):
        self.assertEqual(jobs.backoff_seconds(40), jobs.MAX_DELAY_SECONDS)

    def test_it_never_goes_backwards(self):
        delays = [jobs.backoff_seconds(n) for n in range(0, 30)]
        self.assertEqual(delays, sorted(delays))


class WhereAFailedJobGoes(unittest.TestCase):
    def test_back_to_the_queue_while_attempts_remain(self):
        self.assertEqual(jobs.outcome_status(attempts=2, max_attempts=5), 'queued')

    def test_failed_once_they_are_used_up(self):
        self.assertEqual(jobs.outcome_status(attempts=5, max_attempts=5), 'failed')

    def test_the_boundary_is_the_last_attempt_not_the_one_after(self):
        self.assertTrue(jobs.should_retry(4, 5))
        self.assertFalse(jobs.should_retry(5, 5))


class Transitions(unittest.TestCase):
    def test_a_queued_job_can_start_or_be_cancelled(self):
        self.assertTrue(jobs.can_transition('queued', 'running'))
        self.assertTrue(jobs.can_transition('queued', 'cancelled'))

    def test_a_running_job_can_finish_fail_or_go_back_to_the_queue(self):
        for nxt in ('complete', 'failed', 'queued', 'cancelled'):
            self.assertTrue(jobs.can_transition('running', nxt), nxt)

    def test_a_terminal_job_never_moves_again(self):
        """A completed job re-run in place would leave its checkpoints and its
        results describing two different runs. A new attempt is a new job."""
        for state in jobs.TERMINAL:
            for nxt in jobs.STATUSES:
                self.assertFalse(jobs.can_transition(state, nxt), (state, nxt))

    def test_a_queued_job_cannot_jump_straight_to_complete(self):
        self.assertFalse(jobs.can_transition('queued', 'complete'))

    def test_an_unknown_state_is_refused(self):
        self.assertFalse(jobs.can_transition('running', 'paused'))
        self.assertFalse(jobs.can_transition('paused', 'running'))


class ResumingFromCheckpoints(unittest.TestCase):
    """The reason the queue lives in the analysis database at all."""

    ALL = ['P01', 'P02', 'P03', 'P04', 'P05']

    def test_a_fresh_job_runs_everything(self):
        self.assertEqual(jobs.remaining_steps(self.ALL, []), self.ALL)

    def test_a_resumed_job_skips_what_it_already_paid_for(self):
        self.assertEqual(
            jobs.remaining_steps(self.ALL, ['P01', 'P02', 'P03']),
            ['P04', 'P05'])

    def test_order_comes_from_the_pipeline_not_the_checkpoints(self):
        """A stage added between two attempts still runs in its right place."""
        self.assertEqual(
            jobs.remaining_steps(self.ALL, ['P03', 'P01']),
            ['P02', 'P04', 'P05'])

    def test_a_checkpoint_for_a_step_no_longer_in_the_pipeline_is_ignored(self):
        self.assertEqual(
            jobs.remaining_steps(self.ALL, ['P01', 'S99']),
            ['P02', 'P03', 'P04', 'P05'])

    def test_a_fully_checkpointed_job_has_nothing_left(self):
        self.assertEqual(jobs.remaining_steps(self.ALL, self.ALL), [])


class ResumingAPartlyFinishedStep(unittest.TestCase):
    """The reason job_checkpoint gained a `unit` column.

    With a key of (job_id, step) a checkpoint could only say "section review done", so a crash in
    the thirty-ninth section of a forty section measure re-paid for the thirty-eight model calls
    already made, which defeats the reason the table exists. See docs/analysis-pipeline.md.
    """

    SECTIONS = ['sec-1', 'sec-2', 'sec-3', 'sec-4']

    def test_a_fresh_step_runs_every_unit(self):
        self.assertEqual(jobs.remaining_units(self.SECTIONS, []), self.SECTIONS)

    def test_a_resumed_step_skips_the_units_already_paid_for(self):
        self.assertEqual(jobs.remaining_units(self.SECTIONS, ['sec-1', 'sec-2']),
                         ['sec-3', 'sec-4'])

    def test_order_comes_from_the_step_not_the_checkpoints(self):
        self.assertEqual(jobs.remaining_units(self.SECTIONS, ['sec-3', 'sec-1']),
                         ['sec-2', 'sec-4'])

    def test_a_checkpoint_for_a_unit_no_longer_in_the_step_is_ignored(self):
        """A measure re-fetched with a changed section tree must not strand a checkpoint."""
        self.assertEqual(jobs.remaining_units(self.SECTIONS, ['sec-1', 'sec-99']),
                         ['sec-2', 'sec-3', 'sec-4'])

    def test_it_accepts_the_step_and_unit_pairs_the_query_returns(self):
        """DONE_STEPS_SQL selects step and unit, so the rows arrive as pairs."""
        self.assertEqual(
            jobs.remaining_units(self.SECTIONS,
                                 [('section review', 'sec-1'), ('section review', 'sec-2')]),
            ['sec-3', 'sec-4'])

    def test_a_step_is_done_only_when_every_unit_is(self):
        self.assertFalse(jobs.step_is_done(self.SECTIONS, ['sec-1', 'sec-2', 'sec-3']))
        self.assertTrue(jobs.step_is_done(self.SECTIONS, self.SECTIONS))

    def test_a_step_that_is_one_piece_of_work_has_one_empty_unit(self):
        self.assertEqual(jobs.remaining_units([''], []), [''])
        self.assertTrue(jobs.step_is_done([''], ['']))


class TheCheckpointTableKeepsUnitsApart(unittest.TestCase):
    def test_the_key_includes_the_unit(self):
        self.assertIn('primary key (job_id, step, unit)', DDL)

    def test_the_unit_defaults_to_empty_so_a_single_piece_step_needs_nothing(self):
        self.assertRegex(DDL, r"unit\s+text not null default ''")

    def test_the_insert_and_its_conflict_target_match_the_key(self):
        sql = ' '.join(jobs.CHECKPOINT_SQL.split()).lower()
        self.assertIn('insert into job_checkpoint (job_id, step, unit, result)', sql)
        self.assertIn('on conflict (job_id, step, unit)', sql)

    def test_the_query_returns_the_unit_as_well_as_the_step(self):
        sql = ' '.join(jobs.DONE_STEPS_SQL.split()).lower()
        self.assertIn('select step, unit from job_checkpoint', sql)

    def test_the_schema_says_why_the_column_is_there(self):
        """A column nobody uses yet needs its reason written beside it, or it gets removed."""
        self.assertIn('defeats the reason this table exists', DDL)


class TheReaper(unittest.TestCase):
    def test_a_lock_held_longer_than_the_timeout_is_stuck(self):
        self.assertTrue(jobs.is_stuck(jobs.LOCK_TIMEOUT_SECONDS + 1))

    def test_a_lock_inside_the_timeout_is_not(self):
        self.assertFalse(jobs.is_stuck(jobs.LOCK_TIMEOUT_SECONDS - 1))

    def test_an_unheld_job_is_not_stuck(self):
        self.assertFalse(jobs.is_stuck(None))

    def test_the_timeout_is_longer_than_a_slow_analysis(self):
        """A timeout shorter than the slowest stage would take work away from a
        worker that is still doing it, and the job would run twice. The heartbeat
        now keeps a live worker's lock fresh, and this floor stays as a second
        guard in case a heartbeat is late."""
        self.assertGreaterEqual(jobs.LOCK_TIMEOUT_SECONDS, 600)


class TheStatementsMatchTheTables(unittest.TestCase):
    def test_the_statuses_match_the_enum(self):
        m = re.search(r"create type job_status as enum \(([^)]*)\)", DDL, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(tuple(re.findall(r"'([a-z]+)'", m.group(1))), jobs.STATUSES)

    def test_every_column_the_statements_set_exists_in_the_table(self):
        columns = set(re.findall(r'^\s{2}(\w+)\s+\w', DDL, re.M))
        self.assertIn('run_after', columns)
        for sql in (jobs.CLAIM_SQL, jobs.COMPLETE_SQL, jobs.RELEASE_SQL, jobs.REAP_SQL):
            for column in re.findall(r'^\s*(\w+)\s*=', sql, re.M):
                self.assertIn(column, columns, column)

    def test_the_claim_skips_rows_another_worker_holds(self):
        """Without SKIP LOCKED two workers block on the same row, and the queue
        serializes. Without FOR UPDATE they can both take it."""
        claim = ' '.join(jobs.CLAIM_SQL.split()).lower()
        self.assertIn('for update skip locked', claim)
        self.assertIn('limit 1', claim)

    def test_the_claim_only_takes_jobs_that_are_due(self):
        claim = ' '.join(jobs.CLAIM_SQL.split()).lower()
        self.assertIn("status = 'queued'", claim)
        self.assertIn('run_after <= now()', claim)

    def test_finishing_and_releasing_require_the_job_to_be_running(self):
        """Guards against a reaped job being completed by the worker that lost
        it, which would resurrect a job another worker has already taken."""
        for sql in (jobs.COMPLETE_SQL, jobs.RELEASE_SQL):
            self.assertIn("status = 'running'", ' '.join(sql.split()).lower())

    def test_a_checkpoint_can_be_rewritten(self):
        """A retry that gets further must not be blocked by the checkpoint its
        predecessor wrote."""
        self.assertIn('on conflict', ' '.join(jobs.CHECKPOINT_SQL.split()).lower())

    def test_the_reaper_records_why_a_job_came_back(self):
        self.assertIn('stopped reporting', jobs.REAP_SQL)

    def test_only_the_worker_holding_a_job_can_finish_or_release_it(self):
        """A worker reaped while it was still going must not complete the job
        another worker has since taken, or write its result over theirs."""
        for sql in (jobs.COMPLETE_SQL, jobs.RELEASE_SQL):
            self.assertIn('locked_by = %(worker)s', ' '.join(sql.split()).lower())

    def test_the_claim_gives_its_kind_a_type(self):
        """psycopg 3 binds parameters on the server, and PostgreSQL refuses
        `$1 is null` with no type. psql never showed it, because psql pastes
        values in as text. Found by api/schema/verify_store.sh."""
        self.assertIn('%(kind)s::text is null', jobs.CLAIM_SQL)

    def test_a_heartbeat_touches_only_running_jobs_of_the_named_workers(self):
        sql = ' '.join(jobs.HEARTBEAT_SQL.split()).lower()
        self.assertIn("status = 'running'", sql)
        self.assertIn('locked_by = any(%(workers)s)', sql)
        self.assertIn('locked_at = now()', sql)

    def test_the_timeout_outlasts_many_missed_heartbeats(self):
        self.assertGreaterEqual(jobs.LOCK_TIMEOUT_SECONDS, 10 * jobs.HEARTBEAT_SECONDS)

    def test_a_resumed_attempt_reads_each_units_result_as_well_as_its_key(self):
        sql = ' '.join(jobs.CARRIED_SQL.split()).lower()
        self.assertIn('select step, unit, result from job_checkpoint', sql)


if __name__ == '__main__':
    unittest.main()
