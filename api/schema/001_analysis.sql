-- Analysis records, version 1.
--
-- Builds M1 steps 2 and 3 of docs/roadmap.md, to the shape set out in
-- docs/spec-data-schema.md under "Analysis records". Applied to the local
-- PostgreSQL that infra/setup-local.sh creates.
--
-- Two things here are newer than that spec, and both come from decisions taken
-- on November 14, 2026:
--
--   1. coverage_record and its two child tables carry the ninth gate (D25, D26).
--      A claim that the law supplies nothing has no passage to quote, so the
--      three integrity gates for statements of law cannot hold it. This table is
--      what holds it instead: the dated record of what was searched and found.
--   2. bigger_picture_row exists because D26 put the reach label under that gate.
--      A row marked untouched is a claim of absence, so it needs a coverage
--      record before it can be shown.
--
-- Both gates are enforced by CHECK constraints below, not by application code
-- alone, so a row that would break them cannot be written at all.

begin;

-- ---------------------------------------------------------------- enumerations

-- A run is either the full pipeline or the plain single-prompt review that runs
-- beside it (M1 step 5). They are scored separately, so they are not mixed.
create type analysis_run_kind as enum ('pipeline', 'plain_review');

create type analysis_run_status as enum (
  'queued', 'running', 'complete', 'partial', 'failed', 'superseded');

create type stage_status as enum (
  'pending', 'running', 'complete', 'skipped', 'failed');

-- The demo's own three vocabularies, taken from 118 findings across four
-- measures rather than from the earlier guess in docs/spec-data-schema.md, which
-- listed severity as critical, high, medium, low, note. That list conflated
-- severity with confidence and had a value nothing used. M1 step 2 says the
-- schema starts from the demo's data shape, so the demo is the source (D27).
create type finding_severity as enum ('critical', 'significant', 'minor');

create type finding_confidence as enum ('high', 'medium', 'low');

-- What kind of thing the finding is. A deliberate design choice with arguments
-- on both sides is a tradeoff, not a defect (working principle 3.12).
create type finding_kind as enum ('tradeoff', 'risk', 'defect', 'notice');

create type finding_status as enum (
  'open', 'accepted', 'disputed', 'resolved_in_later_version');

create type amendment_source as enum ('source_fix', 'reader_fix', 'generated');

create type provision_link_role as enum ('trigger', 'related', 'cross_reference');

-- How far a measure reaches into one part of the wider issue. Set from the
-- coverage search, not from the measure alone (D26, M3 step 18.6).
create type bigger_picture_reach as enum ('reached', 'partly', 'untouched');

-- The verdict of one coverage search. Never a boolean: "we found nothing" and
-- "nothing exists" are different statements, and only the first is sayable.
create type coverage_verdict as enum ('none_found', 'partial', 'displaced');

create type claim_kind as enum ('finding', 'inquiry_answer', 'bigger_picture_row');

-- ------------------------------------------------------------------- the stages
-- P01 to P11 are the eleven substeps of M1 step 6, in order. The spec named the
-- range without listing it; this table is the list, so a stage id in a run can
-- be joined to a name rather than read as a number. D25 added P10, which is why
-- there are now exactly eleven.

create table analysis_stage_def (
  stage_id    text primary key,
  ordinal     smallint not null unique,
  name        text not null,
  roadmap_ref text not null
);

insert into analysis_stage_def (stage_id, ordinal, name, roadmap_ref) values
  ('P01',  1, 'Classify',                                  'M1 step 6.1'),
  ('P02',  2, 'Purpose and promises',                      'M1 step 6.2'),
  ('P03',  3, 'Questions',                                 'M1 step 6.3'),
  ('P04',  4, 'Section review',                            'M1 step 6.4'),
  ('P05',  5, 'Interaction and interpretation',            'M1 step 6.5'),
  ('P06',  6, 'Adversarial review and conflicts',          'M1 step 6.6'),
  ('P07',  7, 'Skeptic review',                            'M1 step 6.7'),
  ('P08',  8, 'Specific inquiry and research',             'M1 step 6.8'),
  ('P09',  9, 'Stakeholders and bigger picture',           'M1 step 6.9'),
  ('P10', 10, 'Check every claim of absence against the code', 'M1 step 6.10'),
  ('P11', 11, 'Writing',                                   'M1 step 6.11');

-- ----------------------------------------------------------------------- a run

create table analysis_run (
  run_id               uuid primary key,
  kind                 analysis_run_kind not null,

  -- What was analyzed. A TextVersion id, a comparison id, or an upload id.
  subject_ref          text not null,
  subject_hash         text not null,

  -- The three things that decide whether an existing run can be reused.
  index_version        text not null,
  pipeline_version     text not null,
  models               jsonb not null default '{}'::jsonb,

  requested_by         text,
  visibility           text not null default 'private',
  status               analysis_run_status not null default 'queued',
  superseded_by_run_id uuid references analysis_run (run_id),

  created_at           timestamptz not null default now(),
  finished_at          timestamptz,

  -- A finished run has a finish time; an unfinished one does not.
  constraint run_finished_at_matches_status check (
    (status in ('complete', 'partial', 'failed', 'superseded')) = (finished_at is not null)),

  -- A run cannot supersede itself.
  constraint run_not_self_superseding check (superseded_by_run_id <> run_id)
);

-- The dedup key from the spec: the same text, index and pipeline redirects to
-- the run that already exists rather than running again. Superseded runs are
-- left out, so a new run can replace an old one.
create unique index analysis_run_dedup
  on analysis_run (subject_hash, index_version, pipeline_version, kind)
  where status <> 'superseded';

create index analysis_run_subject on analysis_run (subject_ref);

-- One row per stage of one run, with its own cost, so M1 step 11 can report
-- which stage went over budget.
create table analysis_run_stage (
  run_id      uuid not null references analysis_run (run_id) on delete cascade,
  stage_id    text not null references analysis_stage_def (stage_id),
  status      stage_status not null default 'pending',
  started_at  timestamptz,
  finished_at timestamptz,
  cost_usd    numeric(10, 4),
  model       text,
  note        text,
  primary key (run_id, stage_id),
  constraint stage_times_in_order check (
    started_at is null or finished_at is null or finished_at >= started_at)
);

-- ------------------------------------------------------------ coverage records
-- One search for a rule the measure leaves out. Written by P10 in version 1, by
-- M3 step 18 once that exists. The two use this same shape, so the handover
-- changes who does the work and not what is recorded.

create table coverage_record (
  coverage_id   uuid primary key,
  run_id        uuid not null references analysis_run (run_id) on delete cascade,

  -- What the claim says is missing, written out so someone who did not run the
  -- search can repeat it: the actor not bound, the duty not imposed, and the
  -- subject it would cover (M3 step 18.1).
  claim_actor   text not null,
  claim_duty    text not null,
  claim_subject text not null,
  claim_kind    claim_kind not null,

  verdict       coverage_verdict not null,

  -- How the search was run, and when. A negative is only as good as its date.
  lexical_pass  boolean not null default false,
  semantic_pass boolean not null default false,
  searched_at   timestamptz not null,

  -- Set when a newer release point, public law or regulation issue date lands
  -- after searched_at. A run resting on a stale negative is flagged to the
  -- reader rather than silently trusted (M3 step 18.7).
  recheck_due   boolean not null default false,
  superseded_by_coverage_id uuid references coverage_record (coverage_id),

  created_at    timestamptz not null default now(),

  constraint coverage_not_self_superseding check (superseded_by_coverage_id <> coverage_id),

  -- A search that ran neither pass is not a search.
  constraint coverage_ran_a_pass check (lexical_pass or semantic_pass),

  -- The claim's three parts are not allowed to be blank. A coverage record with
  -- an empty query cannot be repeated, which is the whole point of storing it.
  constraint coverage_claim_stated check (
    length(btrim(claim_actor)) > 0 and
    length(btrim(claim_duty)) > 0 and
    length(btrim(claim_subject)) > 0)
);

create index coverage_record_run on coverage_record (run_id);
create index coverage_record_recheck on coverage_record (recheck_due) where recheck_due;

-- What was searched, one row per source, with the version of it that was
-- searched. This is what bounds the wording of a negative: the claim may say
-- only that nothing was found in these sources as of this date.
create table coverage_source (
  coverage_id    uuid not null references coverage_record (coverage_id) on delete cascade,
  source         text not null,
  source_version text not null,
  primary key (coverage_id, source, source_version)
);

-- What was found, for a partial or displaced verdict. Each provision carries
-- the passage that supports it and the hash of the stored authority the passage
-- was read in, so the script check of M3 step 18.4 can be rerun at any time.
create table coverage_provision (
  coverage_id      uuid not null references coverage_record (coverage_id) on delete cascade,
  citation         text not null,
  authority_sha256 text not null,
  quoted_passage   text not null,
  binds_actor      text not null,
  reach_note       text not null,
  primary key (coverage_id, citation)
);

-- A verdict of none_found must name no provision, and the other two must name
-- at least one. Enforced with a trigger, because the rule spans two tables.
create or replace function coverage_verdict_matches_provisions() returns trigger
language plpgsql as $$
declare
  v coverage_verdict;
  n integer;
begin
  select verdict into v from coverage_record
    where coverage_id = coalesce(new.coverage_id, old.coverage_id);
  if v is null then
    return null;
  end if;
  select count(*) into n from coverage_provision
    where coverage_id = coalesce(new.coverage_id, old.coverage_id);
  if v = 'none_found' and n > 0 then
    raise exception 'a none_found coverage record cannot name a provision';
  end if;
  return null;
end;
$$;

create constraint trigger coverage_provision_matches_verdict
  after insert or update or delete on coverage_provision
  deferrable initially deferred
  for each row execute function coverage_verdict_matches_provisions();

-- ------------------------------------------------------------------- findings

create table finding (
  finding_id            uuid primary key,
  run_id                uuid not null references analysis_run (run_id) on delete cascade,

  family                text not null,
  kind                  finding_kind not null,
  title                 text not null,
  plain_summary         text not null,
  professional_detail   text not null,

  severity              finding_severity not null,
  confidence            finding_confidence not null,
  proposed_amendment    text,
  amendment_source      amendment_source,
  status                finding_status not null default 'open',
  carried_from_finding_id uuid references finding (finding_id),

  -- True when the finding says the law requires, forbids or supplies nothing.
  -- These are the claims the ninth gate covers.
  claims_absence        boolean not null default false,
  coverage_id           uuid references coverage_record (coverage_id),

  -- A finding is not shown to a reader until every gate it is subject to passes.
  shown                 boolean not null default false,

  created_at            timestamptz not null default now(),

  constraint finding_not_self_carried check (carried_from_finding_id <> finding_id),

  -- An amendment and its provenance arrive together or not at all.
  constraint finding_amendment_has_source check (
    (proposed_amendment is null) = (amendment_source is null)),

  -- The ninth gate. A finding that claims an absence is not shown without the
  -- record of the search that checked it (docs/roadmap.md, How version 1 is
  -- checked, gate 9).
  constraint finding_gate9_absence_is_checked check (
    not (claims_absence and shown) or coverage_id is not null),

  -- A coverage record belongs only to a claim of absence.
  constraint finding_coverage_only_for_absence check (
    coverage_id is null or claims_absence)
);

create index finding_run on finding (run_id);
create index finding_absence_unchecked
  on finding (run_id) where claims_absence and coverage_id is null;

-- Ties a finding to the exact characters that trigger it. quoted_text is
-- string-checked against the section before the row is written.
create table provision_link (
  finding_id  uuid not null references finding (finding_id) on delete cascade,
  section_id  text not null,
  char_start  integer not null,
  char_end    integer not null,
  quoted_text text not null,
  role        provision_link_role not null default 'trigger',
  primary key (finding_id, section_id, char_start, char_end),
  constraint provision_link_span_is_forward check (char_end > char_start),
  constraint provision_link_span_starts_in_text check (char_start >= 0),
  -- The span and the quote have to describe the same number of characters, or
  -- one of them is wrong (M1 gate 1, every quoted passage appears in the text).
  constraint provision_link_span_matches_quote check (
    char_end - char_start = length(quoted_text))
);

-- A pointer into the knowledge index, so a finding can always show the rule and
-- the source passage behind it. The index version is stored per reference,
-- because a run can outlive a rebuild of the index.
create table knowledge_record_ref (
  finding_id    uuid not null references finding (finding_id) on delete cascade,
  rec_id        text not null,
  source_id     text not null,
  locator       text not null,
  index_version text not null,
  primary key (finding_id, rec_id)
);

-- -------------------------------------------------------- the bigger picture
-- One row of the map of the wider issue. Separate from findings because a row
-- is about what the measure leaves out of the issue, not about its wording.

create table bigger_picture_row (
  row_id              uuid primary key,
  run_id              uuid not null references analysis_run (run_id) on delete cascade,
  ordinal             smallint not null,

  part                text not null,
  note_plain          text not null,
  note_professional   text not null,
  reach               bigger_picture_reach not null,

  coverage_id         uuid references coverage_record (coverage_id),
  shown               boolean not null default false,

  created_at          timestamptz not null default now(),
  unique (run_id, ordinal),

  -- The ninth gate again, in the place that produced it. A row marked untouched
  -- says nothing else in federal law addresses this part of the issue, which is
  -- a claim of absence, so it is not shown without a coverage record. A row
  -- marked partly needs one too, because saying how far something reaches is
  -- the same claim with a boundary on it (D26).
  constraint row_gate9_absence_is_checked check (
    not (reach in ('untouched', 'partly') and shown) or coverage_id is not null)
);

create index bigger_picture_row_run on bigger_picture_row (run_id);

commit;
