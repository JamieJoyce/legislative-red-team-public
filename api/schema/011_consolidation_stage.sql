-- Consolidation runs as its own step, PK (api/pipeline.py, RUN_STEPS), since November 19,
-- 2026 (docs/decisions.md D137): after the skeptic it groups the findings every lens made
-- that state the same problem, and ranks them on one scale. The job runner records every
-- step it runs in analysis_run_stage, whose stage_id must name a row here.
insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('PK', 16, 'Consolidation', 'M1 substep 6.7');
