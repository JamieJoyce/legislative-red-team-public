-- Cues: the third thing an analysis can show. Decision D49, November 16, 2026.
--
-- The pattern library's `level` field says where a failure lies. It had two
-- values, and the analysis schema expressed them structurally rather than as a
-- column: `level: text` becomes a row in `finding`, and `level: bigger_picture`
-- becomes a row in `bigger_picture_row`. D49 added a third, `around_the_text`,
-- for a failure that is in how a measure is made, handled, read or analysed and
-- not in its words. This file is where that third value lands.
--
-- Why a table of its own rather than a flag on `finding`. A cue is not a weak
-- finding. Working principle 3.17 and D39 say what it is: the procedural fact,
-- where it came from, and the question to ask, with no severity, no confidence
-- and no statement about the measure. Putting it in `finding` would mean making
-- severity and confidence nullable, which would weaken those columns for every
-- real finding in order to describe something that is not one. Here the rule is
-- enforced by the columns that do not exist: there is nowhere to put a severity,
-- so a cue cannot acquire one.
--
-- The path runs one way (D39). An analyst who follows a cue and finds something
-- becomes able to write an ordinary finding, with its own evidence. Nothing
-- promotes a cue into a finding automatically.

begin;

-- `claim_kind` already named the three things a coverage record can be about.
-- A cue is a fourth. Added rather than rewritten, so the database a previous
-- migration already built does not have to be rebuilt.
alter type claim_kind add value if not exists 'cue';

create table cue (
  cue_id       uuid primary key,
  run_id       uuid not null references analysis_run (run_id) on delete cascade,
  ordinal      smallint not null,

  -- The library pattern this cue hangs on. A cue reaches a reader only through
  -- its pattern, so one with no pattern is recorded and then never shown, which
  -- is the open point pass 2 of the merge raised and pass 7 settles.
  pattern_id   text not null,

  -- The procedural fact, in both registers. What happened, not what it means.
  fact_plain           text not null,
  fact_professional    text not null,

  -- Where the fact came from: the source that recorded it, so a reader can go
  -- and look. Not the knowledge-index record, which is in cue_record_ref.
  provenance           text not null,

  -- The question to ask. A cue ends in a question because it asserts nothing.
  question_plain          text not null,
  question_professional   text not null,

  shown        boolean not null default false,
  created_at   timestamptz not null default now(),

  unique (run_id, ordinal),

  -- Every field a cue has must actually say something, or the cue is a gap in
  -- the output dressed as a row.
  constraint cue_is_stated check (
    length(btrim(pattern_id)) > 0 and
    length(btrim(fact_plain)) > 0 and
    length(btrim(fact_professional)) > 0 and
    length(btrim(provenance)) > 0 and
    length(btrim(question_plain)) > 0 and
    length(btrim(question_professional)) > 0)
);

-- There was a constraint here requiring both questions to end in a question
-- mark, and it has been removed deliberately. What D39 and working principle
-- 3.17 require is that a cue makes no statement about the measure, and a
-- question mark does not test that: "Did the committee rush this, obviously?"
-- ends in one and asserts freely. The constraint enforced punctuation and
-- called it a principle, while blocking a legitimate phrasing such as
-- "Consider whether the committee had time to read it." with no way around it.
--
-- Working principle 9.9 covers this case: where a judgment resists statement as
-- a rule, teach it by worked examples and do not write the rule. So the rule
-- lives in the merger brief's examples, and `analysis.check_cue` still warns
-- before a write, where a warning can be weighed. This is not a check weakened
-- to let something pass; nothing was failing it.

create index cue_run on cue (run_id);

-- The index records behind a cue. Mirrors knowledge_record_ref, which is keyed
-- to a finding and so cannot carry these.
create table cue_record_ref (
  cue_id        uuid not null references cue (cue_id) on delete cascade,
  rec_id        text not null,
  source_id     text not null,
  locator       text not null,
  index_version text not null,
  primary key (cue_id, rec_id)
);

-- A shown cue rests on at least one index record. Enforced with a trigger
-- because the rule spans two tables, in the same shape as the coverage rule in
-- 001_analysis.sql. A cue with no record behind it is the model's own idea of
-- what is worth asking, which is the one thing a cue may never be.
create or replace function cue_shown_has_a_record() returns trigger
language plpgsql as $$
declare
  n integer;
  is_shown boolean;
begin
  select shown into is_shown from cue
    where cue_id = coalesce(new.cue_id, old.cue_id);
  if is_shown is null or not is_shown then
    return null;
  end if;
  select count(*) into n from cue_record_ref
    where cue_id = coalesce(new.cue_id, old.cue_id);
  if n = 0 then
    raise exception 'a shown cue must cite at least one knowledge-index record';
  end if;
  return null;
end;
$$;

create constraint trigger cue_has_a_record_when_shown
  after insert or update on cue
  deferrable initially deferred
  for each row execute function cue_shown_has_a_record();

create constraint trigger cue_record_ref_keeps_the_rule
  after delete on cue_record_ref
  deferrable initially deferred
  for each row execute function cue_shown_has_a_record();

commit;
