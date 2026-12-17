-- The plain single-prompt review (M1 step 5) runs beside the eleven pipeline
-- steps as step PR (api/pipeline.py, RUN_STEPS). The job runner records every
-- step it runs in analysis_run_stage, whose stage_id must name a row here, so
-- PR needs one. Added when the plain review and the durable queue were merged on
-- November 18, 2026: without it, the first plain review recorded against the real
-- database would fail its foreign key.
insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('PR', 12, 'Plain single-prompt review', 'M1 step 5');
