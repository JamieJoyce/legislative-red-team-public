-- The second register and the example library. Decision D105, November 18, 2026,
-- and docs/spec-live-analysis.md section 10. The logic is api/library.py; the
-- statements are in api/store.py.
--
-- 1. The second register. When a run is done, the writing step runs once more,
--    in the background, for the register the reader did not choose. Its state
--    is a row of analysis_register; its text goes into the stored result and
--    into the empty column of each finding row (plain_summary or
--    professional_detail, 005_results.sql).
-- 2. The library. An analysis enters it only when both registers exist: a
--    measure fetched from congress.gov or govinfo.gov automatically, an upload
--    or pasted text only with the uploader's consent. An entry is permanent.

begin;

-- Where the measure came from. 'official' is text fetched from congress.gov or
-- govinfo.gov, which is public already; 'upload' is everything else, pasted or
-- uploaded, and is the default, so a run that does not say is kept private.
alter table analysis_run add column source text not null default 'upload'
  constraint run_source_is_known check (source in ('upload', 'official'));

-- The uploader's leave to put the analysis in the library. Given when the run is
-- started or at the finish, and taken back only until the analysis has entered.
alter table analysis_run add column library_consent boolean not null default false;

-- The second register of a run. One row, for the register the reader did not
-- choose, written in the same transaction that stores the first result and
-- queues the job that writes it (job.kind 'second_register').
create table analysis_register (
  run_id     uuid not null references analysis_run (run_id) on delete cascade,
  register   text not null
    constraint analysis_register_is_known check (register in ('plain', 'professional')),
  status     text not null default 'pending'
    constraint analysis_register_status_is_known
      check (status in ('pending', 'written', 'failed')),
  -- The findings the writing step held in this register, which are therefore
  -- held in both and no longer shown (api/library.py, combine).
  held       jsonb not null default '[]'::jsonb,
  cost_usd   numeric(10, 4),
  queued_at  timestamptz not null default now(),
  written_at timestamptz,
  primary key (run_id, register),
  -- A written register says when; one that is not written does not.
  constraint analysis_register_written_has_time
    check ((status = 'written') = (written_at is not null))
);

-- One row per analysis in the example library.
--
-- `entry_id` is the address a library visitor sees, and it is not the run id.
-- Until accounts exist (roadmap M2 step 7), holding a run id is what owning a
-- run means: nothing lists runs, and a private run is reached only by the id its
-- uploader was given. Keeping the run id out of the library keeps that true for
-- the runs that are in it too.
--
-- The run is referenced without `on delete cascade`, so a run in the library
-- cannot be deleted, and the trigger below refuses to change or delete an entry.
create table library_entry (
  entry_id         uuid primary key,
  run_id           uuid not null unique references analysis_run (run_id),
  subject_hash     text not null,
  index_version    text not null,
  pipeline_version text not null,
  reason           text not null
    constraint library_entry_reason_is_known check (reason in ('official', 'consent')),
  title            text not null default '',
  entered_at       timestamptz not null default now()
);

-- One example per text, index and pipeline. The same text analysed twice, once
-- in each register before either had both, is one example, not two.
create unique index library_entry_once
  on library_entry (subject_hash, index_version, pipeline_version);

create index library_entry_newest on library_entry (entered_at desc);

-- Entries are permanent (D105: "the example will forever live in the example
-- library").
create or replace function library_entry_is_permanent() returns trigger
language plpgsql as $$
begin
  raise exception 'library entries are permanent (D105): % on library_entry refused', tg_op;
end;
$$;

create trigger library_entry_permanent
  before update or delete on library_entry
  for each row execute function library_entry_is_permanent();

-- And so is what an entry shows: the stored result of a run in the library is
-- never rewritten or removed.
create or replace function library_result_is_permanent() returns trigger
language plpgsql as $$
begin
  if exists (select 1 from library_entry e where e.run_id = old.run_id) then
    raise exception 'the result of an analysis in the library is permanent (D105): % refused',
      tg_op;
  end if;
  if tg_op = 'DELETE' then
    return old;
  end if;
  return new;
end;
$$;

create trigger library_result_permanent
  before update or delete on analysis_result
  for each row execute function library_result_is_permanent();

commit;
