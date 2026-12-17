-- The job queue, version 1.
--
-- M1 step 1 of docs/roadmap.md: "A durable job queue backed by PostgreSQL, with
-- a checkpoint after every step and automatic retries. An analysis takes minutes
-- and makes many model calls, so a failed step resumes rather than restarting
-- the whole run."
--
-- Why PostgreSQL and not a queue service. An analysis run already lives in this
-- database (api/schema/001_analysis.sql), and a step's checkpoint has to be
-- written in the same transaction that records the step's result, or a crash
-- between the two loses work or repeats a paid model call. One database gives
-- that for free. A separate queue would need two-phase commit or an outbox to
-- get the same guarantee.
--
-- The claim is the one piece of this that is easy to get wrong, so it is written
-- out in api/jobs.py as CLAIM_SQL rather than assembled by application code:
-- SELECT ... FOR UPDATE SKIP LOCKED inside an UPDATE, which lets several workers
-- take different jobs at once without blocking each other or taking the same one.

begin;

create type job_status as enum ('queued', 'running', 'complete', 'failed', 'cancelled');

create table job (
  job_id       uuid primary key,

  -- What to do, and what to do it to. `kind` picks the handler; `payload` holds
  -- its arguments, which for an analysis is the run_id and the text reference.
  kind         text not null,
  payload      jsonb not null default '{}'::jsonb,

  status       job_status not null default 'queued',

  -- Higher runs first. A user waiting on a page beats a nightly sweep.
  priority     smallint not null default 0,

  attempts     integer not null default 0,
  max_attempts integer not null default 5,

  -- Not before this time. Set ahead on a retry, which is how backoff is held.
  run_after    timestamptz not null default now(),

  -- Which worker holds it, and since when. A worker that dies leaves these set,
  -- and the reaper in api/jobs.py uses locked_at to find the job again.
  locked_by    text,
  locked_at    timestamptz,

  last_error   text,
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now(),

  constraint job_attempts_within_limit check (attempts <= max_attempts),
  constraint job_max_attempts_positive check (max_attempts >= 1),

  -- A running job is held by a worker, and a job that is not running is not.
  -- This is what makes a leaked lock visible rather than silent.
  constraint job_lock_matches_status check (
    (status = 'running') = (locked_by is not null and locked_at is not null)),

  -- A job that failed says why. Nothing else carries an error.
  constraint job_failed_has_reason check (
    status <> 'failed' or last_error is not null)
);

-- The claim's index: queued jobs that are due, best first. Partial, so it stays
-- small no matter how much history the table holds.
create index job_claimable on job (priority desc, created_at)
  where status = 'queued';

-- The reaper's index: running jobs, oldest lock first.
create index job_running on job (locked_at) where status = 'running';

create index job_kind on job (kind, status);

-- One row per unit of work of one job that finished. A resumed job skips every
-- unit listed here, which is what makes a retry cheap: the model calls already
-- paid for are not made again.
create table job_checkpoint (
  job_id  uuid not null references job (job_id) on delete cascade,
  step    text not null,

  -- Which part of the step, for a step that divides into independent units. A
  -- section review of a forty section bill is forty units, and the unit is the
  -- section's stable path. Empty for a step that is one piece of work.
  --
  -- Why this column exists. With a key of (job_id, step) a checkpoint can only
  -- say "section review done", so a crash in the thirty-ninth section re-pays
  -- for thirty-eight model calls, which defeats the reason this table exists.
  -- The pipeline runs its steps one after another today and several of them
  -- will later fan out (docs/roadmap.md, M1 step 6, and the dependency graph in
  -- docs/analysis-pipeline.md). Adding the column now costs nothing because
  -- nothing is deployed; adding it later is a migration.
  unit    text not null default '',

  done_at timestamptz not null default now(),

  -- What the unit produced, so a resumed job can carry it forward without
  -- recomputing it. Kept small: anything large belongs in its own table.
  result  jsonb not null default '{}'::jsonb,

  primary key (job_id, step, unit)
);

-- Keep updated_at honest without the application having to remember.
create or replace function job_touch() returns trigger
language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

create trigger job_touch_on_update
  before update on job
  for each row execute function job_touch();

commit;
