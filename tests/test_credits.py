"""Quoting, settling and the ledger. Money is where an error cannot be undone.

The rule these tests exist for is that the quote is a cap: whatever a run turns
out to cost, nobody is charged more than the price they agreed to. An
underestimate is the project's loss. That is enforced here and again by
`api/schema/004_credits.sql`, which `api/schema/verify_schema.sh` proves against
a real database.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import anthropic_model as am  # noqa: E402
import credits  # noqa: E402
import pipeline  # noqa: E402

PLAN = [{'model': 'claude-opus-5-5', 'prefix_tokens': 23000, 'units': 10,
         'tail_tokens': 7000},
        {'model': 'claude-haiku-5-5', 'prefix_tokens': 1900, 'units': 1,
         'tail_tokens': 400}]


class MoneyIsIntegerCents(unittest.TestCase):
    def test_rounding_is_always_up(self):
        """Rounding down gives money away a fraction of a cent at a time."""
        self.assertEqual(credits.dollars_to_cents(1.001), 101)
        self.assertEqual(credits.dollars_to_cents(0.0001), 1)

    def test_a_whole_cent_is_not_rounded_up_again(self):
        self.assertEqual(credits.dollars_to_cents(1.00), 100)
        self.assertEqual(credits.dollars_to_cents(0.65), 65)

    def test_nothing_costs_nothing(self):
        self.assertEqual(credits.dollars_to_cents(0), 0)

    def test_every_price_is_an_integer(self):
        got = credits.quote(PLAN)
        for field in ('estimated_cents', 'quoted_cents'):
            self.assertIsInstance(got[field], int, field)

    def test_it_reads_as_money(self):
        self.assertEqual(credits.cents_to_text(190), '$1.90')
        self.assertEqual(credits.cents_to_text(5), '$0.05')
        self.assertEqual(credits.cents_to_text(100), '$1.00')


class TheQuoteNeverUndercutsTheEstimate(unittest.TestCase):
    def test_the_quote_is_at_least_the_estimate(self):
        got = credits.quote(PLAN)
        self.assertGreaterEqual(got['quoted_cents'], got['estimated_cents'])

    def test_it_rounds_up_to_the_cent_and_adds_nothing_further(self):
        """Ten cent steps were Claude's pick and added margin on top of the
        margin the project lead set. The step is one cent now (D97)."""
        self.assertEqual(credits.ROUND_TO_CENTS, 1)
        self.assertEqual(credits.quote_from(65), 130)
        self.assertEqual(credits.quote_from(1), 2)
        self.assertEqual(credits.quote_from(121), 242)

    def test_the_visitor_is_told_only_what_the_project_lead_decided(self):
        """A price, a discount or a refund is a commitment to a customer.

        Claude put "if the run costs less than this, you are charged less" in
        front of visitors without being asked. visible_terms() is now assembled
        only from entries in POLICY marked as the project lead's, so a
        suggestion of Claude's cannot become a promise by sitting in a string.
        """
        said = credits.visible_terms()
        self.assertIn('flat price', said)
        self.assertNotIn('charged less', said)
        for undecided_phrase in ('not charged at all', 'free', 'refund'):
            self.assertNotIn(undecided_phrase, said,
                             'an undecided term is being promised: %s' % undecided_phrase)

    def test_every_undecided_policy_is_listed_as_a_question(self):
        names = [name for name, _ in credits.undecided()]
        for name, question in credits.undecided():
            self.assertTrue(question.strip().endswith('?'), name)

    def test_nothing_proposed_contributes_to_the_visible_text(self):
        saved = credits.POLICY['flat_price']['decided_by']
        try:
            credits.POLICY['flat_price']['decided_by'] = 'proposed'
            self.assertNotIn('flat price', credits.visible_terms())
        finally:
            credits.POLICY['flat_price']['decided_by'] = saved

    def test_every_policy_entry_says_whose_it_is(self):
        for name, spec in credits.POLICY.items():
            self.assertIn(spec['decided_by'], ('project_lead', 'proposed'), name)
            if spec['decided_by'] == 'project_lead':
                self.assertTrue((spec.get('entry') or '').startswith('D'), name)
            else:
                self.assertTrue((spec.get('question') or '').strip(), name)

    def test_a_bigger_measure_costs_more(self):
        small = credits.quote([dict(PLAN[0], units=2)])
        large = credits.quote([dict(PLAN[0], units=40)])
        self.assertGreater(large['quoted_cents'], small['quoted_cents'])

    def test_the_cached_reads_are_what_keep_it_down(self):
        """Ten units pay for the standing instructions once, not ten times."""
        got = credits.estimate([dict(PLAN[0], units=10)])
        self.assertGreater(got['cached_input_tokens'], got['fresh_input_tokens'])

    def test_the_weak_number_is_named_as_one(self):
        with open(os.path.join(ROOT, 'api', 'credits.py'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('ASSUMED_OUTPUT_TOKENS_PER_UNIT', source)
        self.assertIn('weakest number', source)

    def test_the_prices_match_the_model_client(self):
        """Two copies of a price is how a quote stops matching the bill."""
        for model_id, price in credits.PRICE.items():
            self.assertIn(model_id, am.PRICE_PER_MTOK, model_id)
            theirs = am.PRICE_PER_MTOK[model_id]
            self.assertEqual(price['input'], theirs['input'], model_id)
            self.assertEqual(price['output'], theirs['output'], model_id)
            self.assertEqual(price['cached'], theirs['cache_read'], model_id)

    def test_every_model_the_pipeline_uses_has_a_price(self):
        for role in set(pipeline.MODEL_FOR.values()):
            self.assertIn(am.MODEL_IDS[role], credits.PRICE)


class NobodyIsChargedMoreThanTheyAgreed(unittest.TestCase):
    def test_a_run_that_costs_less_is_still_charged_the_quote(self):
        """Flat price: the project keeps the difference (project lead, D83)."""
        got = credits.settle(200, 150, shown_claims=3)
        self.assertEqual(got['charge_cents'], 200)
        self.assertEqual(got['release_cents'], 0)
        self.assertEqual(got['margin_kept_cents'], 50)

    def test_a_run_that_costs_more_is_charged_the_quote(self):
        got = credits.settle(200, 260, shown_claims=3)
        self.assertEqual(got['charge_cents'], 200)
        self.assertEqual(got['release_cents'], 0)

    def test_an_overrun_is_reported_rather_than_billed(self):
        got = credits.settle(200, 260, shown_claims=3)
        self.assertTrue(got['overran'])
        self.assertEqual(got['overrun_cents'], 60)

    def test_the_charge_and_the_release_always_add_up_to_the_quote(self):
        for actual in (0, 1, 24, 25, 199, 200, 201, 5000):
            got = credits.settle(200, actual, shown_claims=3)
            self.assertEqual(got['charge_cents'] + got['release_cents'], 200, actual)

    def test_the_margin_absorbed_on_a_dear_run_is_recorded(self):
        """So the margin can be judged against real runs rather than argued about."""
        got = credits.settle(200, 260, shown_claims=3)
        self.assertEqual(got['charge_cents'], 200)
        self.assertTrue(got['overran'])
        self.assertEqual(got['overrun_cents'], 60)
        self.assertEqual(got['margin_kept_cents'], 0)

    def test_a_negative_cost_is_refused_rather_than_credited(self):
        self.assertRaises(ValueError, credits.settle, 200, -1, 3)


class NoPriceClaudeInventedIsApplied(unittest.TestCase):
    """The project lead ruled on this and Claude kept the behaviour anyway.

    "Yes, please NEVER make these kinds of decisions: 'if the run costs less
    than this, you are charged less.' This is you way overstepping." Claude's
    answer at the time was a policy register that labelled two invented price
    reductions `proposed` and left both running. D97 removed them. These tests
    hold that neither can come back without a decision behind it.
    """

    def test_a_run_that_showed_nothing_is_not_quietly_made_free(self):
        got = credits.settle(200, 500, shown_claims=0)
        self.assertNotEqual(got['charge_cents'], 0,
                            'a price reduction nobody decided is being applied')

    def test_a_small_run_is_charged_like_any_other(self):
        got = credits.settle(10, 3, shown_claims=3)
        self.assertEqual(got['charge_cents'], 10)
        self.assertEqual(got['release_cents'], 0)
        self.assertTrue(got['settled'])

    def test_there_is_no_floor_constant_to_apply(self):
        """A value in the code is a decision in the code."""
        self.assertFalse(hasattr(credits, 'FREE_BELOW_CENTS'))
        self.assertNotIn('value', credits.POLICY['free_below_cents'])

    def test_the_free_line_is_the_project_leads_and_lives_in_a_setting(self):
        """D197: free up to an amount each place the tool runs sets for itself."""
        self.assertEqual(credits.POLICY['free_below_cents'],
                         {'decided_by': 'project_lead', 'entry': 'D197'})
        self.assertNotIn('free_below_cents', [n for n, _ in credits.undecided()])

    def test_nothing_is_free_while_the_setting_is_unset_or_malformed(self):
        for env in ({}, {'LRT_FREE_UP_TO_CENTS': ''}, {'LRT_FREE_UP_TO_CENTS': '10.00'},
                    {'LRT_FREE_UP_TO_CENTS': '-5'}, {'LRT_FREE_UP_TO_CENTS': 'ten'}):
            self.assertIsNone(credits.free_up_to_cents(env), env)
            self.assertFalse(credits.is_free(1, env), env)

    def test_free_up_to_and_including_the_line(self):
        env = {'LRT_FREE_UP_TO_CENTS': '1000'}
        self.assertEqual(credits.free_up_to_cents(env), 1000)
        self.assertTrue(credits.is_free(944, env))
        self.assertTrue(credits.is_free(1000, env))
        self.assertFalse(credits.is_free(1002, env))
        self.assertTrue(credits.is_free(0, {'LRT_FREE_UP_TO_CENTS': '0'}))

    def test_a_quote_never_announces_a_free_run(self):
        got = credits.quote(PLAN)
        self.assertNotIn('free', got)

    def test_an_ordinary_run_settles(self):
        got = credits.settle(200, 150, shown_claims=1)
        self.assertEqual(got['charge_cents'], 200)
        self.assertTrue(got['settled'])
        self.assertEqual(got['waiting_on'], [])
        self.assertFalse(got['nothing_shown'])

    def test_the_quote_is_the_price_on_a_dear_run(self):
        self.assertEqual(credits.settle(200, 900, shown_claims=5)['charge_cents'], 200)

    def test_a_negative_count_is_refused(self):
        self.assertRaises(ValueError, credits.settle, 200, 100, -1)

    def test_the_overstep_and_the_correction_are_written_down(self):
        """So the next reader does not reintroduce it as a kindness."""
        with open(os.path.join(ROOT, 'api', 'credits.py'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('way overstepping', source)
        self.assertIn('D97', source)
        self.assertIn('D98', source)

    def test_a_run_that_showed_nothing_is_charged_and_settles(self):
        """Project lead, November 17, 2026: "it doesn't seem likely that the
        gates would withhold everything. and it would be charged" (D98)."""
        got = credits.settle(200, 500, shown_claims=0)
        self.assertEqual(got['charge_cents'], 200)
        self.assertTrue(got['settled'])
        self.assertEqual(got['waiting_on'], [])

    def test_no_charge_depends_on_how_the_analysis_turned_out(self):
        """Every outcome pays the quote. Nothing in this file reduces a price."""
        for shown in (0, 1, 50):
            self.assertEqual(credits.settle(200, 10, shown_claims=shown)['charge_cents'],
                             200, shown)


class TheBalanceCannotGoNegative(unittest.TestCase):
    def test_an_entry_within_the_balance_is_fine(self):
        self.assertEqual(credits.apply_entry(500, 'charge', -100), 400)

    def test_an_overdraft_raises_with_the_numbers_in_it(self):
        try:
            credits.apply_entry(100, 'charge', -900)
            self.fail('an overdraft was allowed')
        except ValueError as problem:
            self.assertIn('$9.00', str(problem))
            self.assertIn('$1.00', str(problem))

    def test_spending_exactly_the_balance_is_allowed(self):
        self.assertEqual(credits.apply_entry(100, 'charge', -100), 0)

    def test_affordability_is_checked_before_a_hold(self):
        self.assertTrue(credits.can_afford(200, 200))
        self.assertFalse(credits.can_afford(199, 200))


class TheSchemaHoldsTheSameRules(unittest.TestCase):
    """Read as text, because these tests run with no database."""

    def setUp(self):
        with open(os.path.join(ROOT, 'api', 'schema', '004_credits.sql'),
                  encoding='utf-8') as handle:
            self.ddl = handle.read()

    def test_no_money_column_is_a_float(self):
        for bad in ('numeric', 'real', 'double precision', 'float'):
            self.assertNotIn(bad + ',', self.ddl.lower())

    def test_the_balance_cannot_be_negative(self):
        self.assertIn('balance_after >= 0', self.ddl)

    def test_a_settlement_cannot_exceed_its_quote(self):
        self.assertIn('settled_cents <= quoted_cents', self.ddl)

    def test_a_quote_cannot_undercut_its_estimate(self):
        self.assertIn('quoted_cents >= estimated_cents', self.ddl)

    def test_the_running_total_is_proved_not_trusted(self):
        self.assertIn('ledger_balance_is_the_running_total', self.ddl)

    def test_there_can_be_only_one_house_account(self):
        self.assertIn('account_one_house', self.ddl)

    def test_the_verifier_exercises_the_money_rules(self):
        with open(os.path.join(ROOT, 'api', 'schema', 'verify_schema.sh'),
                  encoding='utf-8') as handle:
            script = handle.read()
        self.assertIn('spending more than the balance', script)
        self.assertIn('settling a quote for more than it quoted', script)


class WhatThisDoesNotDo(unittest.TestCase):
    def test_it_takes_no_payments(self):
        """Looks for payment code, not English words.

        The first version of this test searched for "card" and matched the
        docstring's phrase "a surprise on someone's card", which is prose
        explaining the design. A test that reads a file's prose as if it were
        its code fails on the explanation rather than the behaviour.
        """
        with open(os.path.join(ROOT, 'api', 'credits.py'), encoding='utf-8') as handle:
            code = '\n'.join(l for l in handle.read().splitlines()
                             if not l.strip().startswith('#')).lower()
        for absent in ('import stripe', 'stripe.', 'payment_intent', 'checkout.session',
                       'card_number', 'import braintree', 'paypal'):
            self.assertNotIn(absent, code, 'this module must not touch payments')

    def test_it_says_so(self):
        with open(os.path.join(ROOT, 'api', 'credits.py'), encoding='utf-8') as handle:
            self.assertIn('It takes no payments', handle.read())


class ARegisterDoesNotLicenseADefault(unittest.TestCase):
    """The rule D97 left, made enforceable instead of written down.

    Claude marked two invented price reductions `proposed` and left both
    running. Nothing failed, because nothing checked. These tests are what
    would have caught it.
    """

    # The one proposed entry the code may act on, and why. A quote has to exist
    # before a run, and a run's unit count cannot be known before it: too low a
    # figure makes the project absorb the difference and too high overcharges,
    # so there is no neutral value. It only ever raises the quote, every plan
    # row resting on it is marked `assumed`, and the first live run replaces it
    # with a measurement (D93, D97).
    MAY_HAVE_A_VALUE = {
        # A quote needs a unit count and a reply length, and a run cannot be
        # priced before it happens. Neither has a neutral value: too low makes
        # the project absorb the difference, too high overcharges. Both only
        # raise the quote, both are reported separately from the counted part
        # by `estimate`, and the first live run replaces both with a
        # measurement (D93, D97, D99).
        'assumed_findings_per_call',
        'assumed_output_tokens',
    }

    def test_no_proposed_policy_carries_a_value_the_code_can_apply(self):
        carrying = sorted(name for name, spec in credits.POLICY.items()
                          if spec['decided_by'] == 'proposed' and 'value' in spec)
        self.assertEqual([n for n in carrying if n not in self.MAY_HAVE_A_VALUE], [],
                         'a decision the project lead has not made is operating: %s. '
                         'Remove the value, or name it in MAY_HAVE_A_VALUE with the '
                         'reason it cannot be avoided.' % carrying)

    def test_the_named_exception_is_still_proposed_and_still_there(self):
        """When it becomes decided or disappears, the exception comes out."""
        for name in self.MAY_HAVE_A_VALUE:
            self.assertIn(name, credits.POLICY, name)
            self.assertEqual(credits.POLICY[name]['decided_by'], 'proposed', name)

    def test_every_decided_policy_cites_an_entry_that_exists(self):
        """A policy marked as the project lead's names where they decided it."""
        with open(os.path.join(ROOT, 'docs', 'decisions.md'), encoding='utf-8') as handle:
            log = handle.read()
        for name, spec in sorted(credits.POLICY.items()):
            if spec['decided_by'] != 'project_lead':
                continue
            entry = spec.get('entry')
            self.assertTrue(entry, '%s says the project lead decided it and cites no '
                                   'entry' % name)
            self.assertIn('### %s.' % entry, log,
                          '%s cites %s and no such entry exists' % (name, entry))

    def test_no_price_is_reduced_anywhere_in_the_module(self):
        """Every outcome pays the quote, so no code path lowers a charge."""
        for quoted, actual, shown in ((200, 500, 0), (200, 1, 1), (1, 1, 0), (9, 9, 3)):
            got = credits.settle(quoted, actual, shown_claims=shown)
            self.assertEqual(got['charge_cents'], quoted, (quoted, actual, shown))


class AQuoteSaysHowMuchOfItselfIsGuessed(unittest.TestCase):
    """Project lead, November 17, 2026, shown $2.60 for a 2,548 character bill:
    "GRANITE is a TINY bill, it should not cost $2.60." Four fifths of that
    figure was assumed rather than counted, inside one number presented as a
    price (D99). A total that hides its own guess invites that."""

    def plan(self):
        """Two steps whose reply lengths are measured, one counted and one not.

        Measured matters: a step with no measured reply length counts as a
        guess whatever its unit count, which the class below holds.
        """
        return [{'step': 'P04', 'model': 'claude-opus-5-5', 'prefix_tokens': 2000,
                 'units': 8, 'tail_tokens': 4000, 'assumed': False},
                {'step': 'P06', 'model': 'claude-opus-5-5', 'prefix_tokens': 2000,
                 'units': 36, 'tail_tokens': 9000, 'assumed': True}]

    def test_counted_and_assumed_are_reported_apart(self):
        got = credits.estimate(self.plan())
        self.assertEqual(got['counted_cents'] + got['assumed_cents'],
                         got['estimated_cents'])
        self.assertGreater(got['assumed_cents'], 0)
        self.assertGreater(got['counted_cents'], 0)

    def test_the_share_that_is_a_guess_is_reported(self):
        got = credits.estimate(self.plan())
        self.assertGreater(got['assumed_share'], 50)
        self.assertEqual(got['assumed_units'], 36)
        self.assertEqual(got['counted_units'], 8)

    def test_a_plan_with_nothing_assumed_says_so(self):
        counted = [dict(self.plan()[0])]
        got = credits.estimate(counted)
        self.assertEqual(got['assumed_cents'], 0)
        self.assertEqual(got['assumed_share'], 0)
        self.assertEqual(got['assumed_units'], 0)

    def test_a_real_quote_carries_the_split(self):
        got = credits.quote(PLAN)
        for field in ('counted_cents', 'assumed_cents', 'assumed_share',
                      'assumed_units', 'counted_units'):
            self.assertIn(field, got)


class AQuoteUsesAMeasurementWhereThereIsOne(unittest.TestCase):
    """The first live run measured nine of the eleven steps (D100).

    Before it, every step was quoted at a flat 1,200 output tokens. The run
    found the true figures between 410 tokens below that and 9,566 above it, so
    a quote that used one number for all of them could not have been close.
    """

    def test_the_measurements_are_committed_and_readable(self):
        measured = credits.measured_usage()
        self.assertTrue(measured, 'no run has been recorded')
        for step, tokens in measured.items():
            self.assertTrue(step.startswith('P'), step)
            self.assertGreater(tokens, 0, step)

    def test_a_measured_step_uses_the_measurement(self):
        measured = credits.measured_usage()
        step = sorted(measured)[0]
        tokens, from_measurement = credits.output_tokens_for(step)
        self.assertTrue(from_measurement)
        self.assertEqual(tokens, measured[step])

    def test_an_unmeasured_step_falls_back_and_says_so(self):
        tokens, from_measurement = credits.output_tokens_for('P99_not_a_step')
        self.assertFalse(from_measurement)
        self.assertEqual(tokens, credits.ASSUMED_OUTPUT_TOKENS_PER_UNIT)

    def test_a_step_with_no_measurement_counts_as_a_guess(self):
        """Even when its unit count is counted, an unmeasured reply length is not."""
        plan = [{'step': 'P99_not_a_step', 'model': 'claude-opus-5-5',
                 'prefix_tokens': 1000, 'units': 1, 'tail_tokens': 500,
                 'assumed': False}]
        got = credits.estimate(plan)
        self.assertEqual(got['counted_cents'], 0)
        self.assertGreater(got['assumed_cents'], 0)

    def test_the_run_that_produced_them_is_kept_as_evidence(self):
        path = os.path.join(ROOT, 'api', 'measured_usage.json')
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
        self.assertTrue(data['runs'])
        for run in data['runs']:
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, 'evaluation-set', 'live-runs', run['source_file'])),
                '%s is referenced and not kept' % run['source_file'])
            self.assertGreater(run['model_calls'], 0)
            self.assertGreater(run['actual_cost_usd'], 0)

    def test_the_n_equals_one_caveat_is_written_down(self):
        with open(os.path.join(ROOT, 'api', 'measured_usage.json'),
                  encoding='utf-8') as handle:
            self.assertIn('n=1', json.load(handle)['caveat'])


if __name__ == '__main__':
    unittest.main()


class TheEstimateRestsOnMeasuredRuns(unittest.TestCase):
    """D124: findings per call, the critical and past-the-measure shares, and what
    a research call really costs come from api/measured_usage.json once runs exist."""

    def test_the_rates_are_pooled_across_runs(self):
        rates = credits.measured_rates()
        if not rates:
            self.skipTest('no live run recorded')
        self.assertGreater(rates['findings_per_call'], 0)
        self.assertGreaterEqual(rates['critical_share'], 0)
        self.assertLessEqual(rates['critical_share'], 1)

    def test_a_research_step_is_quoted_at_no_less_than_its_measured_call(self):
        row = {'step': 'P08', 'model': next(iter(credits.PRICE)),
               'prefix_tokens': 10, 'units': 3, 'tail_tokens': 10,
               'measured_cost_per_unit': 0.5}
        self.assertGreaterEqual(credits.estimate([row])['estimated_cents'], 150)

    def test_a_small_measured_share_is_never_quoted_below_the_floor(self):
        self.assertGreater(credits.MIN_SHARE, 0)
