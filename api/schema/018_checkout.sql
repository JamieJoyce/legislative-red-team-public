-- Paying for an analysis at checkout (D82, D83). The logic is api/checkout.py and the
-- Stripe calls api/payments.py. A checkout holds the request a reader made (the text,
-- its source, register and research depth) and the price they were shown, until Stripe
-- says it was paid; then the analysis starts and the checkout names its run. Card
-- details never reach this database: Stripe hosts the payment page.

begin;

create type checkout_state as enum ('open', 'paid', 'started', 'expired');

create table checkout (
  checkout_id      uuid primary key,
  -- What the reader asked for, exactly as the analysis will be started with it.
  request          jsonb not null,
  subject_hash     text not null,
  estimated_cents  bigint not null,
  quoted_cents     bigint not null,
  state            checkout_state not null default 'open',
  stripe_session   text unique,
  owner_account    uuid references account (account_id) on delete set null,
  run_id           uuid,
  created_at       timestamptz not null default now(),
  paid_at          timestamptz,
  constraint checkout_price_is_positive check (quoted_cents > 0 and estimated_cents > 0),
  constraint checkout_price_covers_estimate check (quoted_cents >= estimated_cents),
  -- A started checkout names the analysis it paid for.
  constraint checkout_started_has_run check (state <> 'started' or run_id is not null)
);
create index checkout_open on checkout (created_at) where state = 'open';

commit;
