-- The whole-bill review runs as its own step, PW (api/pipeline.py, RUN_STEPS), since
-- November 19, 2026 (docs/decisions.md D137): one call over the whole measure with every
-- finding pattern, ranking what it finds, beside the three finding lenses. The job runner
-- records every step it runs in analysis_run_stage, whose stage_id must name a row here.
insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('PW', 15, 'Whole-bill review', 'M1 substep 6.4 to 6.6');
