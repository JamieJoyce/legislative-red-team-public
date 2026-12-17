-- Statements of law run as their own step, PL (api/pipeline.py, RUN_STEPS), built on
-- November 19, 2026 (docs/decisions.md D127). Every finding that says something about a
-- law outside the measure, and every research answer that states the law, is checked
-- against the official text by a judge and a separate checker (api/law_check.py). The job
-- runner records every step it runs in analysis_run_stage, whose stage_id must name a row
-- here, so PL needs one, as the plain review (006) and the conflicts step (008) did.
insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('PL', 14, 'Statements of law', 'M1 step 8');
