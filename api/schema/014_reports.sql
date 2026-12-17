-- Reports: a reader says a finding has a problem (roadmap M2 step 10, D167).
-- The logic is api/reports.py. "A reader can report a problem with any finding,
-- and reports go to the project lead. Every confirmed error becomes a test case
-- and, where it shows a gap in method, a change to the method."
--
-- A report is kept whatever happens to the email that tells the project lead,
-- so none is lost to a mail failure. Its status is the project lead's to set.

begin;

create table finding_report (
  report_id    uuid primary key,
  run_id       uuid not null references analysis_run (run_id),
  finding_id   text not null,
  what         text not null
    constraint report_says_something check (length(btrim(what)) > 0),
  account_id   uuid references account (account_id),
  contact      text,
  status       text not null default 'new'
    constraint report_status_is_known check (status in ('new', 'confirmed', 'not_an_error')),
  emailed_at   timestamptz,
  created_at   timestamptz not null default now()
);
create index finding_report_by_run on finding_report (run_id, created_at);
create index finding_report_by_status on finding_report (status, created_at);

commit;
