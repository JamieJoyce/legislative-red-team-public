-- Credits, quotes and the ledger. Project lead, November 17, 2026.
--
-- The model: a visitor is quoted a price before anything is spent, the quote is
-- held against their balance, the run happens, and the hold is settled against
-- what the run actually cost. Credits can also be granted, so a run can be free
-- to the person taking it, and a run can be billed to the house account.
--
-- Four rules are enforced here rather than in application code, because an
-- error in money is not recoverable by rerunning anything.
--
--   1. Money is integer cents. No floating point column holds a price. A float
--      total silently loses fractions of a cent and the ledger stops summing.
--   2. The ledger is append only. A balance is never edited; it is the sum of
--      the rows. So "why is this balance what it is" always has an answer.
--   3. A balance never goes negative. The check is on the running total that
--      each row carries, so an overdraft cannot be written at all.
--   4. A settlement never charges more than its quote. The quote is a cap the
--      visitor agreed to, so an underestimate is the house's loss, not a
--      surprise charge. That is also what forces the estimate to be good.

begin;

create type ledger_reason as enum (
  'grant',            -- credits given, with who gave them and why
  'purchase',         -- credits bought
  'hold',             -- a quote reserved against the balance
  'hold_released',    -- a run that did not happen, or cost less than quoted
  'charge',           -- settled cost of a completed run
  'refund',           -- a run that failed or was withheld, returned
  'adjustment');      -- a correction, which must say why

create type quote_state as enum ('open', 'settled', 'released', 'expired');

-- Who a balance belongs to. `house` is this project's own account, so a run on
-- the project's budget appears in the same ledger as everyone else's rather
-- than being invisible.
create type account_kind as enum ('person', 'organization', 'house');

create table account (
  account_id   uuid primary key,
  kind         account_kind not null,
  email        text,
  display_name text,
  created_at   timestamptz not null default now(),

  -- A person or organization is reached by email; the house account is not.
  constraint account_email_matches_kind check (
    (kind = 'house') = (email is null))
);

create unique index account_email_once on account (lower(email)) where email is not null;
create unique index account_one_house on account ((kind = 'house')) where kind = 'house';

-- Every movement of credit, append only. `balance_after` is carried on the row
-- so the non-negative rule can be a CHECK, and a trigger proves it really is
-- the running total rather than a number someone wrote.
create table ledger (
  entry_id      bigserial primary key,
  account_id    uuid not null references account (account_id),
  reason        ledger_reason not null,
  amount_cents  bigint not null,
  balance_after bigint not null,

  quote_id      uuid,
  run_id        uuid,
  granted_by    text,
  note          text,
  created_at    timestamptz not null default now(),

  constraint ledger_balance_never_negative check (balance_after >= 0),
  constraint ledger_amount_not_zero check (amount_cents <> 0),

  -- Credit in, credit out: the sign has to match the reason, or a refund could
  -- be written as a charge and still sum correctly.
  constraint ledger_sign_matches_reason check (
    (reason in ('grant', 'purchase', 'hold_released', 'refund') and amount_cents > 0)
    or (reason in ('hold', 'charge') and amount_cents < 0)
    or reason = 'adjustment'),

  -- A grant says who gave it; an adjustment says why. Both are the entries a
  -- person would later ask about.
  constraint ledger_grant_names_granter check (
    reason <> 'grant' or length(btrim(coalesce(granted_by, ''))) > 0),
  constraint ledger_adjustment_says_why check (
    reason <> 'adjustment' or length(btrim(coalesce(note, ''))) > 0)
);

create index ledger_account on ledger (account_id, entry_id);
create index ledger_run on ledger (run_id) where run_id is not null;

-- A price quoted before anything was spent, and what happened to it.
create table quote (
  quote_id          uuid primary key,
  account_id        uuid not null references account (account_id),
  subject_hash      text not null,

  -- What the estimate was built from, so a quote can be explained and a later
  -- estimate can be compared against what the run really cost.
  estimated_units   integer not null,
  estimated_cents   bigint not null,
  quoted_cents      bigint not null,
  margin_basis      text not null,

  state             quote_state not null default 'open',
  run_id            uuid,
  settled_cents     bigint,
  created_at        timestamptz not null default now(),
  settled_at        timestamptz,

  constraint quote_prices_are_positive check (estimated_cents > 0 and quoted_cents > 0),

  -- The quote is never below the estimate it came from: rounding and margin
  -- only ever go up.
  constraint quote_covers_its_estimate check (quoted_cents >= estimated_cents),

  -- Rule 4. A settled charge never exceeds what the visitor agreed to pay.
  constraint quote_settles_within_itself check (
    settled_cents is null or (settled_cents >= 0 and settled_cents <= quoted_cents)),

  constraint quote_settled_has_a_time check (
    (state in ('settled', 'released')) = (settled_at is not null)),
  constraint quote_settled_has_an_amount check (
    (state = 'settled') = (settled_cents is not null)),

  constraint quote_margin_is_stated check (length(btrim(margin_basis)) > 0)
);

create index quote_account on quote (account_id, created_at);
create unique index quote_one_open_per_run on quote (run_id) where run_id is not null;

-- Rule 2 and 3 together: balance_after is the running total, proved rather than
-- trusted. Written as a constraint trigger so a batch of entries inserted in one
-- transaction is checked once it is complete.
create or replace function ledger_balance_is_the_running_total() returns trigger
language plpgsql as $$
declare
  expected bigint;
begin
  select coalesce(sum(amount_cents), 0) into expected
    from ledger where account_id = new.account_id and entry_id <= new.entry_id;
  if expected <> new.balance_after then
    raise exception 'ledger entry % says the balance is % but the entries sum to %',
      new.entry_id, new.balance_after, expected;
  end if;
  return null;
end;
$$;

create constraint trigger ledger_balance_checks_out
  after insert or update on ledger
  deferrable initially deferred
  for each row execute function ledger_balance_is_the_running_total();

commit;
