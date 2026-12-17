-- Finished analyses, stored so they outlive the server. M1 steps 1 and 3.
--
-- Before this file, a finished analysis lived only in the memory of the web
-- process (api/live.py) and was lost on restart. api/durable.py now writes each
-- finished run here, in the same transaction that completes its job, and
-- GET /analyses/{id} reads it back.
--
-- What is not here, on purpose: the live event log. It is never written to the
-- database (docs/spec-live-analysis.md section 2, decision D104), so a finished
-- run cannot be played again by any route.

begin;

-- The register the reader chose, plain or professional (D102). Only that one is
-- written by the run. It is part of the dedup key below, because until the
-- second register is written in the background (D105, not built yet) an
-- analysis exists in one register only, and returning a plain analysis to a
-- reader who asked for a professional one would be the wrong answer. Null for a
-- run that has no register, such as the plain single-prompt review.
alter table analysis_run add column register text
  constraint run_register_is_known check (register in ('plain', 'professional'));

-- The dedup key from 001, with the register added. The same text, index,
-- pipeline and register redirects to the run that already exists rather than
-- paying for it again. Superseded runs are left out, so a failed run can be
-- replaced by a new one.
drop index analysis_run_dedup;
create unique index analysis_run_dedup
  on analysis_run (subject_hash, index_version, pipeline_version, kind,
                   coalesce(register, ''))
  where status <> 'superseded';

-- The whole result `analyse()` returned: the normalized text, the section
-- spans, the findings that passed the gates, what was withheld and why, the
-- parts, the leads and the cost. The finding, provision_link and
-- knowledge_record_ref rows written beside it are the parts of it that are
-- queried; this is what is read to show the analysis.
--
-- Where the second register goes (D105). The background writing step, once it
-- is built, writes the other register into finding.plain_summary or
-- finding.professional_detail, whichever this run left empty. How it keeps the
-- other register's text in the stored result is that work's to decide. The run
-- enters the library, by analysis_run.visibility, only when both exist.
create table analysis_result (
  run_id     uuid primary key references analysis_run (run_id) on delete cascade,
  register   text not null,
  result     jsonb not null,
  written_at timestamptz not null default now(),
  constraint result_register_is_known check (register in ('plain', 'professional')),
  -- A stored result is a finished one. A result with any other state is a
  -- failure and is recorded on the job, not here.
  constraint result_is_finished check (result ->> 'state' = 'done')
);

-- Which finding of the result a row is. The pipeline's own id, such as
-- P04/sec3/a/1, which the skeptic, the gates and the live screen all use.
alter table finding add column claim_id text;
create unique index finding_claim on finding (run_id, claim_id) where claim_id is not null;

-- Which job runs which analysis, without reading the payload.
create index job_run on job ((payload ->> 'run_id'));

commit;
