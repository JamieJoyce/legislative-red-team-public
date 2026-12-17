"""The job runner's logic and its SQL. M1 step 1 of docs/roadmap.md.

The tables are api/schema/002_jobs.sql. This module holds two things:

  1. The statements that are easy to get wrong, written out once as constants
     rather than assembled by whoever calls them. The claim in particular: an
     UPDATE whose subquery takes FOR UPDATE SKIP LOCKED, so several workers can
     take different jobs at the same time without blocking each other and
     without two of them taking the same job.
  2. The decisions a worker makes between statements, as plain functions with no
     database in them, so they can be tested on their own.

No database driver is imported here, because tools/check.py installs nothing.
The caller passes an open connection's cursor to the statements: that caller is
`api/store.py`, and what a worker does between them is `api/durable.py`.

What a checkpoint is for
------------------------
An analysis run makes many paid model calls across eleven stages. If stage eight
fails, restarting the run would pay for the first seven again. So each stage
writes a checkpoint in the same transaction that records its result, and a
resumed job runs only `remaining_steps`. That is the whole reason the queue lives
in the same database as the analysis records: a checkpoint and the result it
refers to have to land together or not at all.
"""

# Statuses, matching job_status in api/schema/002_jobs.sql.
STATUSES = ('queued', 'running', 'complete', 'failed', 'cancelled')
TERMINAL = ('complete', 'failed', 'cancelled')

# Backoff. Deterministic on purpose: a test that has to allow for jitter cannot
# assert anything exactly. A caller that wants jitter adds it to the value, and
# should, because synchronized retries across workers are their own problem.
BASE_DELAY_SECONDS = 2
MAX_DELAY_SECONDS = 600

# How long a job's lock may go without a heartbeat before the reaper assumes its
# worker died. A worker refreshes `locked_at` every HEARTBEAT_SECONDS while it
# holds a job (HEARTBEAT_SQL), so a live worker is never reaped however long its
# analysis takes. Before the heartbeat this had to be longer than the slowest
# whole analysis, 1800 seconds, and a sixty thousand word bill can take longer
# than that; now it only has to outlast many missed heartbeats. It is also how
# long a run interrupted by a restart waits before another attempt resumes it.
LOCK_TIMEOUT_SECONDS = 600
HEARTBEAT_SECONDS = 30


def backoff_seconds(attempt):
    """Seconds to wait before attempt number `attempt` (1 is the first retry).

    Doubles each time, capped. Attempt 0 or less means run now.
    """
    if attempt <= 0:
        return 0
    delay = BASE_DELAY_SECONDS * (2 ** (attempt - 1))
    return min(delay, MAX_DELAY_SECONDS)


def should_retry(attempts, max_attempts):
    """True when a failed job has an attempt left."""
    return attempts < max_attempts


def outcome_status(attempts, max_attempts):
    """Where a job goes after a step raised: back to the queue, or failed."""
    return 'queued' if should_retry(attempts, max_attempts) else 'failed'


def can_transition(current, nxt):
    """True when a job may move from `current` to `nxt`.

    Terminal states are terminal: a complete job is never re-run in place,
    because its checkpoints and its results would then describe two different
    runs. A new attempt at the same work is a new job.
    """
    if current not in STATUSES or nxt not in STATUSES:
        return False
    if current in TERMINAL:
        return False
    allowed = {
        'queued': ('running', 'cancelled'),
        'running': ('complete', 'failed', 'queued', 'cancelled'),
    }
    return nxt in allowed.get(current, ())


def remaining_steps(all_steps, done_steps):
    """The steps a resumed job still has to run, in order.

    `all_steps` is the pipeline's order; `done_steps` is what the checkpoints
    say. Order comes from `all_steps`, never from the checkpoints, so a step
    added to the pipeline between two attempts still runs in the right place.

    A step that divides into units is done only when every unit is done, so a
    partly finished step is still in this list; `remaining_units` says which of
    its units are left.
    """
    done = set(done_steps)
    return [s for s in all_steps if s not in done]


def remaining_units(all_units, done):
    """The units of one step a resumed job still has to run, in order.

    `all_units` is the step's own order, usually the section paths of the
    measure. `done` is the (step, unit) pairs the checkpoints hold, or just the
    units, either way. A step with no units has one unit, the empty string.

    This is the point of the `unit` column: a crash in the thirty-ninth section
    of a forty section bill must not re-pay for the thirty-eight model calls
    already made.
    """
    finished = {u[-1] if isinstance(u, (tuple, list)) else u for u in done}
    return [u for u in all_units if u not in finished]


def step_is_done(all_units, done_units):
    """True when every unit of a step has a checkpoint."""
    return not remaining_units(all_units, done_units)


def is_stuck(locked_at_age_seconds):
    """True when a running job has been held longer than a worker should hold it."""
    return locked_at_age_seconds is not None and locked_at_age_seconds > LOCK_TIMEOUT_SECONDS


# ----------------------------------------------------------------- statements

# Take the best due job and mark it running, in one statement. The subquery's
# FOR UPDATE SKIP LOCKED is what makes this safe for several workers at once:
# a row another worker has locked is skipped rather than waited for. The kind is
# cast because a driver that binds parameters on the server, as psycopg 3 does,
# sends `%(kind)s is null` with no type and PostgreSQL refuses to guess one; psql
# substitutes the value as text, which is why verify_schema.sh never saw it.
CLAIM_SQL = """
update job set
  status    = 'running',
  locked_by = %(worker)s,
  locked_at = now(),
  attempts  = attempts + 1
where job_id = (
  select job_id from job
   where status = 'queued'
     and run_after <= now()
     and (%(kind)s::text is null or kind = %(kind)s::text)
   order by priority desc, created_at
   for update skip locked
   limit 1)
returning job_id, kind, payload, attempts, max_attempts
"""

# Finish a job. The checkpoint rows stay, as the record of what ran. Only the
# worker that holds the job can finish it: one that was reaped and then came back
# finds no row, and its caller rolls back what it was about to write.
COMPLETE_SQL = """
update job set status = 'complete', locked_by = null, locked_at = null
where job_id = %(job_id)s and status = 'running' and locked_by = %(worker)s
returning job_id
"""

# A step raised. Either back to the queue with the delay already applied, or
# failed if the attempts are used up. The caller passes the status that
# outcome_status() returned, and the delay that backoff_seconds() returned.
RELEASE_SQL = """
update job set
  status     = %(status)s,
  locked_by  = null,
  locked_at  = null,
  last_error = %(error)s,
  run_after  = now() + make_interval(secs => %(delay)s)
where job_id = %(job_id)s and status = 'running' and locked_by = %(worker)s
returning job_id, status, attempts, max_attempts
"""

# Write a step's checkpoint. Called in the same transaction as the step's
# result, which is the point of it. Re-running a step overwrites its result
# rather than failing, so a retry that gets further is not blocked by the
# checkpoint its predecessor wrote.
CHECKPOINT_SQL = """
insert into job_checkpoint (job_id, step, unit, result)
values (%(job_id)s, %(step)s, %(unit)s, %(result)s)
on conflict (job_id, step, unit) do update
  set result = excluded.result, done_at = now()
"""

DONE_STEPS_SQL = """
select step, unit from job_checkpoint where job_id = %(job_id)s
"""

# What a resumed attempt carries forward: each unit's stored result as well as
# its key, because the steps after it read what it produced.
CARRIED_SQL = """
select step, unit, result from job_checkpoint where job_id = %(job_id)s
order by step, unit
"""

# Keep the locks a live worker holds fresh, so the reaper leaves them alone.
HEARTBEAT_SQL = """
update job set locked_at = now()
where status = 'running' and locked_by = any(%(workers)s)
returning job_id
"""

# Hand back every job whose worker stopped reporting. Jobs with attempts left go
# to the queue; the rest fail with a reason that says what happened, because a
# job that vanishes without one is the hardest kind to diagnose.
REAP_SQL = """
update job set
  status     = case when attempts < max_attempts then 'queued'::job_status
                    else 'failed'::job_status end,
  locked_by  = null,
  locked_at  = null,
  last_error = 'worker ' || coalesce(locked_by, 'unknown')
               || ' stopped reporting while holding this job',
  run_after  = now()
where status = 'running'
  and locked_at < now() - make_interval(secs => %(timeout)s)
returning job_id, status, attempts, max_attempts
"""

ENQUEUE_SQL = """
insert into job (job_id, kind, payload, priority, max_attempts)
values (%(job_id)s, %(kind)s, %(payload)s, %(priority)s, %(max_attempts)s)
returning job_id
"""
