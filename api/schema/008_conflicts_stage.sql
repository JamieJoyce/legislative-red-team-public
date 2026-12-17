-- Conflicts of interest run as their own step, PC (api/pipeline.py, RUN_STEPS),
-- taken out of adversarial review (P06) on November 18, 2026 by the project
-- lead's direction (docs/decisions.md D121), so that they can search the web for
-- who holds each office and what documented ties they have. The job runner
-- records every step it runs in analysis_run_stage, whose stage_id must name a
-- row here, so PC needs one, exactly as the plain review did (006).
insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('PC', 13, 'Conflicts of interest', 'M1 substep 6.6');

-- Each conflict is a claim that goes through the gates, so the vocabulary of
-- claims names it. api/analysis_schema.py CLAIM_KINDS is the Python copy, and
-- tests/test_analysis_schema.py fails if the two disagree.
alter type claim_kind add value if not exists 'conflict';
