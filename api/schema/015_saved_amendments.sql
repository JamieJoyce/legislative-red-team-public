-- A signed-in reader's amendments, kept on their account rather than only in
-- one browser (roadmap M2 step 7: "Accepted amendments and notes are saved to
-- the user's account, not the browser"). The logic is api/saved.py.
--
-- 1. amendment_draft: each amendment the server drafted at a signed-in
--    reader's request, kept exactly as the server answered, so what is saved
--    is what the server wrote, not what a browser sent back.
-- 2. accepted_amendments: which drafted amendments the reader accepted, per
--    analysis. Private to the account, like everything here.

begin;

create table amendment_draft (
  draft_id    uuid primary key,
  account_id  uuid not null references account (account_id) on delete cascade,
  run_id      uuid not null references analysis_run (run_id),
  finding_id  text not null,
  reply       jsonb not null,
  created_at  timestamptz not null default now()
);
create index amendment_draft_by_reader on amendment_draft (account_id, run_id, created_at);

create table accepted_amendments (
  account_id  uuid not null references account (account_id) on delete cascade,
  run_id      uuid not null references analysis_run (run_id),
  accepted    jsonb not null default '{}'::jsonb
    constraint accepted_is_an_object check (jsonb_typeof(accepted) = 'object'),
  updated_at  timestamptz not null default now(),
  primary key (account_id, run_id)
);

commit;
