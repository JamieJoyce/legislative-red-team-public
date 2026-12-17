-- Quick or deep research, chosen by the reader with the register, since November 21, 2026
-- (docs/decisions.md D139). A quick and a deep analysis of the same text research different
-- things, so they are different analyses: the depth joins the register in the dedup key, and
-- a request for one never finds a run of the other. Runs before D139 were deep.
alter table analysis_run add column research text not null default 'deep'
  constraint run_research_is_known check (research in ('quick', 'deep'));

drop index analysis_run_dedup;
create unique index analysis_run_dedup
  on analysis_run (subject_hash, index_version, pipeline_version, kind,
                   coalesce(register, ''), research)
  where status <> 'superseded';
