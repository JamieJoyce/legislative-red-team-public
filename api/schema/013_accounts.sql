-- Accounts: readers sign in with a link emailed to them (roadmap M2 step 7;
-- D167, D168, D169). The logic is api/accounts.py.
--
-- 1. No passwords are stored (D169). A sign-in link and a signed-in browser are
--    each a random token; only its SHA-256 hash is stored, so a copy of this
--    database signs nobody in.
-- 2. Reader-supplied text is private (D166) and is analyzed only for a
--    signed-in reader (D167). Its run records the account that ran it, and only
--    that account can open it until it is published to the library.

begin;

-- A reader's account is a row of the account table that 004_credits.sql made
-- for balances, of kind 'person', found by its email (unique, ignoring case).
alter table account add column last_sign_in_at timestamptz;

-- One emailed link. It works once, until it expires (15 minutes, D169).
create table sign_in_link (
  token_hash  text primary key,
  email       text not null,
  -- The network address that asked for it, so one requester cannot use up
  -- the sitewide hourly allowance (api/accounts.py CLIENT_LINKS_PER_HOUR).
  requested_by text,
  next_path   text not null default '/analyze',
  created_at  timestamptz not null default now(),
  expires_at  timestamptz not null,
  used_at     timestamptz
);
create index sign_in_link_by_email on sign_in_link (email, created_at);
create index sign_in_link_by_requester on sign_in_link (requested_by, created_at);

-- One signed-in browser (30 days, D169). Signing out deletes the row.
create table account_session (
  token_hash  text primary key,
  account_id  uuid not null references account (account_id) on delete cascade,
  created_at  timestamptz not null default now(),
  expires_at  timestamptz not null
);

-- Who ran a draft, and what to call it in "My drafts". Null for an official
-- bill, which is public and has no owner.
alter table analysis_run add column owner_account uuid references account (account_id);
alter table analysis_run add column title text;

-- The same text is the same analysis only for the same owner: one reader's
-- draft is never found by another reader who pastes the same words.
drop index analysis_run_dedup;
create unique index analysis_run_dedup
  on analysis_run (subject_hash, index_version, pipeline_version, kind,
                   coalesce(register, ''), research, coalesce(owner_account::text, ''))
  where status <> 'superseded';

commit;
