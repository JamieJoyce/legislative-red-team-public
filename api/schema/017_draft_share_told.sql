-- One row for each share of a private draft that emails someone (D175). The
-- hourly limit on share emails (SHARE_EMAILS_PER_HOUR in api/shares.py) counts
-- these rows, not the shares in draft_share, so removing a share and adding it
-- again does not lower the count. Found in review: sixty share-and-remove
-- rounds sent sixty emails to one address.

begin;

create table draft_share_told (
  shared_by   uuid not null references account (account_id) on delete cascade,
  created_at  timestamptz not null default now()
);
create index draft_share_told_by on draft_share_told (shared_by, created_at);

commit;
