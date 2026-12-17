-- Sharing a private draft with named people by email (D175). The logic is
-- api/shares.py. A share names an email, not an account, so a draft can be
-- shared with someone who has never signed in; it opens for whoever signs in
-- with that email. Removing the row takes the access away at once.

begin;

create table draft_share (
  run_id      uuid not null references analysis_run (run_id) on delete cascade,
  email       text not null constraint share_email_is_lower check (email = lower(email)),
  shared_by   uuid not null references account (account_id) on delete cascade,
  title       text,
  created_at  timestamptz not null default now(),
  primary key (run_id, email)
);
create index draft_share_by_email on draft_share (email, created_at);

commit;
