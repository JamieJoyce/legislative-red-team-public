"""Quoting a run before it costs anything, and the ledger behind it.

Project lead, November 17, 2026: a visitor is told a price, pays it, and the
project does not foot the bill for everyone. Credits can be granted so a run is
free to the person taking it, and a run can be billed to the project's own
account.

The shape, and the one decision inside it worth arguing about
-------------------------------------------------------------
A run is estimated, quoted, held, run, then settled. The quote is a **cap**: if
the run costs more than quoted, the run stops rather than the charge growing
(`api/schema/004_credits.sql` enforces that a settlement never exceeds its
quote). So an underestimate is the project's loss and never a surprise on
someone's card. That is the honest way round, and it is also the only thing that
forces the estimate to be good.

Money is integer cents everywhere. A float price loses fractions of a cent and
then a ledger stops summing to its balance.

Why the margin is as large as it is
-----------------------------------
The estimate is built from prompt sizes that are known exactly and an output
length that is not. Output costs 100 times a cached read, so the output guess
dominates the total: on the measures tested, input is a few cents and output is
most of the price. Until M1 step 11 measures real output lengths, the margin
covers being wrong about it, and `MARGIN_BASIS` says so in words that go onto
the quote itself rather than living only here.

What this module does not do
----------------------------
It takes no payments. There is no card, no payment processor and no checkout: it
records that a quote exists, that credits were granted or spent, and what a run
settled at. Connecting it to a processor is a separate decision with obligations
that are the project lead's, listed in decision D82.
"""
import json
import math
import os

# Prices per million tokens, from the model ids in api/anthropic_model.py.
PRICE = {
    'claude-opus-5-5': {'input': 4.00, 'output': 20.00, 'cached': 0.20},
    'claude-haiku-5-5': {'input': 0.10, 'output': 0.50, 'cached': 0.01},
}

# What one web search costs, on top of the tokens its results add to the call.
# Source: the provider's web search tool page, section "Usage and pricing",
# platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool, read
# November 18, 2026: "On the Claude API, web search costs **$10 USD per 1,000
# searches**, plus standard token costs for search-generated content." The same
# page: "A web search that fails with an error is not billed." Web fetch has no
# charge of its own: "The web fetch tool is available on the Claude API at **no
# additional cost**" (.../web-fetch-tool, same day). Only specific inquiry, P08,
# and the conflicts step, PC (D121), search (`pipeline.RESEARCH_TOOLS`), and each
# call records its searches in `web_search_requests` (`api/anthropic_model.py`).
WEB_SEARCH_USD_PER_SEARCH = 10.00 / 1000


def cost_of_searches(count):
    """Dollars for `count` billed web searches."""
    return max(0, int(count or 0)) * WEB_SEARCH_USD_PER_SEARCH


# What a step is assumed to write, per unit of work, until it is measured.
# This is the weakest number in the estimate and the reason for the margin.
# The fallback for a step no run has measured yet. It was a flat guess for every
# call of every step and about 79 percent of a quote, because output costs five
# times input on the strong model. The GRANITE run of November 17, 2026 measured
# nine of the eleven steps and the guess was wrong by between 410 tokens low and
# 9,566 high, so it is now only used where no measurement exists (D100).
ASSUMED_OUTPUT_TOKENS_PER_UNIT = 1200   # POLICY['assumed_output_tokens'], undecided


def measured_usage():
    """What live runs recorded, per step. Empty when nothing has run.

    Read from `api/measured_usage.json`, written by `tools/record_usage.py` from
    a run of `tools/live_run.py`. A quote uses a measurement where there is one
    and a named assumption where there is not, and says which (D100).
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'measured_usage.json')
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (IOError, OSError, ValueError):
        return {}
    out = {}
    for run in data.get('runs') or []:
        for step, row in (run.get('per_step') or {}).items():
            tokens = row.get('output_tokens_per_call')
            if tokens:
                out.setdefault(step, []).append(int(tokens))
    return dict((step, int(round(sum(v) / float(len(v))))) for step, v in out.items())


def measured_searches():
    """Web searches per call each research step made on live runs, by step.

    Read from the same file as `measured_usage`. Empty until a live run of a
    measure with a critical finding records one (`tools/record_usage.py`).
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'measured_usage.json')
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (IOError, OSError, ValueError):
        return {}
    out = {}
    for run in data.get('runs') or []:
        for step, row in (run.get('per_step') or {}).items():
            if row.get('web_searches_per_call') is not None:
                out.setdefault(step, []).append(float(row['web_searches_per_call']))
    return dict((step, sum(v) / len(v)) for step, v in out.items())


# Until enough runs have been measured, the share of findings quoted as
# critical (P08 runs once per critical finding) and as reaching past the measure
# (P10 runs once per such claim) is never quoted below this, so a quote stays
# above a run while the sample is small. Claude's choice, November 19, 2026
# (D124); two runs measured about 1 percent and 0 percent.
MIN_SHARE = 0.05


def measured_rates():
    """What live runs measured about findings, pooled across runs, or {}.

    `findings_per_call`: findings each finding step's call returned, before the
    skeptic. `critical_share` and `past_share`: of those findings, the share
    that were critical, and that claimed no law anywhere supplies something.
    Pooled by sum, so a long run weighs more than a short one.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'measured_usage.json')
    try:
        with open(path, encoding='utf-8') as handle:
            runs = json.load(handle).get('runs') or []
    except (IOError, OSError, ValueError):
        return {}
    claims = sum(int(r.get('claims_produced') or 0) for r in runs)
    calls = sum(int(r.get('finding_step_calls') or 0) for r in runs)
    if not claims or not calls:
        return {}
    return {'runs': len(runs),
            'findings_per_call': claims / float(calls),
            'critical_share': sum(int(r.get('critical_findings') or 0) for r in runs) / float(claims),
            'past_share': sum(int(r.get('claims_reaching_past_the_measure') or 0)
                              for r in runs) / float(claims)}


def measured_cost_per_call(step):
    """What one call of a step really cost on live runs, averaged, or None."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'measured_usage.json')
    try:
        with open(path, encoding='utf-8') as handle:
            runs = json.load(handle).get('runs') or []
    except (IOError, OSError, ValueError):
        return None
    seen = [float(r['per_step'][step]['cost_usd_per_call']) for r in runs
            if (r.get('per_step') or {}).get(step, {}).get('cost_usd_per_call')]
    return sum(seen) / len(seen) if seen else None


def searches_for(step, limit):
    """Searches per call to quote a step on, and whether it was measured.

    A measurement where there is one; otherwise the step's own per-call limit,
    which is the most it can spend, so an unmeasured step is quoted high rather
    than low, the same direction as `ASSUMED_FINDINGS_PER_CALL`.
    """
    measured = measured_searches().get(step)
    if measured is not None:
        return measured, True
    return int(limit or 0), False


def output_tokens_for(step):
    """Measured output tokens for one step, or the assumption, and which it is."""
    measured = measured_usage().get(step)
    if measured:
        return measured, True
    return ASSUMED_OUTPUT_TOKENS_PER_UNIT, False

# The quote is the estimate times this, rounded up to the next ten cents, and it
# is the price charged rather than a ceiling the charge is reduced to. Project
# lead, November 17, 2026: "let's charge 2 margin, not 1.5. We'll eat the cost
# if it goes over, but charge the margin regardless." So an analysis has a flat
# price, the project keeps the difference when a run is cheap and absorbs it
# when a run is dear, and nobody has to explain a variable bill.
MARGIN = 2.0          # POLICY['margin'], project lead, D83
# "Round up" is the project lead's decision (D82) and one cent is the smallest
# step that carries it out, adding nothing to the margin they set. Ten cent
# steps were Claude's pick and did add to it, which is why this is 1 (D97).
# Whether to round to a coarser step is POLICY['coarser_rounding_step'], open.
ROUND_TO_CENTS = 1    # POLICY['round_up_to_the_cent'], project lead, D82

# Every commercial parameter, and whose decision it is. A value marked
# `proposed` is Claude's suggestion and has no decision behind it, so it must
# never appear in anything a visitor reads: a price, a discount, a threshold and
# a refund are commitments to a customer, and they belong to the project lead.
#
# This register exists because Claude put the sentence "if the run costs less
# than this, you are charged less" in front of visitors without being asked.
# The project lead's ruling on that, November 17, 2026: "please NEVER make these
# kinds of decisions: 'if the run costs less than this, you are charged less.'
# This is you way overstepping." Claude's first answer was to mark two invented
# reductions `proposed` here and leave both running, so the register documented
# the overstep instead of removing it; D97 removed them and D98 closed the last
# question. The rule that survives is wider than pricing: a register records
# what is undecided, it does not license a default. No entry marked `proposed`
# may have a value the code applies, and `tests/test_credits.py` fails if one
# does, with one exception named there and justified.
# That is a pricing promise, not an implementation detail. `visible_terms()`
# below will only assemble text from entries marked `project_lead`.
POLICY = {
    'pay_per_analysis': {'decided_by': 'project_lead', 'entry': 'D82'},
    'credits_can_be_granted': {'decided_by': 'project_lead', 'entry': 'D82'},
    'house_account': {'decided_by': 'project_lead', 'entry': 'D82'},
    'margin': {'value': 2.0, 'decided_by': 'project_lead', 'entry': 'D83'},
    'flat_price': {'decided_by': 'project_lead', 'entry': 'D83'},
    'round_up': {'decided_by': 'project_lead', 'entry': 'D82'},
    # Claude's, and undecided. Live in the code because they are protective or
    # mechanical, but not stated to anyone as terms.
    # Split in two, because one half is decided and the other is not. Rounding
    # up is the project lead's (D82) and the smallest step that does it is one
    # cent, which is the identity: it adds nothing to the margin they set. A
    # coarser step would, so that is a separate question with no value (D98).
    'round_up_to_the_cent': {'value': 1, 'decided_by': 'project_lead', 'entry': 'D82'},
    'coarser_rounding_step': {'decided_by': 'proposed', 'entry': None,
                              'question': 'A price rounds up to the nearest cent today. '
                                          'Should it round to a coarser step, ten cents or '
                                          'a dollar, which would add to the margin above '
                                          'the 2 that D83 set?'},
    # Project lead, December 12, 2026 (D197): "make it so it's trivial to make
    # everything free under a certain analysis cost". Yes, there is a line. Its
    # amount is not in the code: it is the setting LRT_FREE_UP_TO_CENTS of each
    # place the tool runs, so a licensee sets its own (`free_up_to_cents`).
    'free_below_cents': {'decided_by': 'project_lead', 'entry': 'D197'},
    # A flat 1,200 output tokens for every call of every step, which is about
    # 79 percent of a quote. Unavoidable in the same way as the line below: a
    # quote cannot exist without some figure, and no run has measured one.
    'assumed_output_tokens': {
        'value': 1200, 'decided_by': 'proposed', 'entry': None,
        'question': 'Output is priced at five times input on the strong model, so the '
                    'length of a reply is most of what an analysis costs, and 1,200 '
                    'tokens for every call of every step is a flat guess. The first live '
                    'run measures it per step. Until then, should the quote use one '
                    'figure for every step, or should a cheap step such as '
                    'classification be quoted lower?'},
    'assumed_findings_per_call': {
        'value': 3, 'decided_by': 'proposed', 'entry': None,
        'question': 'Two steps run once per finding rather than once per section, so the '
                    'number of findings a step returns sets part of the price, and '
                    'nothing has measured it: the two steps that consume findings never '
                    'ran before November 17, 2026 (D93). Three per call over-quotes a '
                    'quiet bill rather than under-quoting a busy one, which is the safe '
                    'direction while the price is flat and the project absorbs an '
                    'overrun. Is three the figure to quote on until a run measures it?'},
    # Project lead, November 17, 2026: "it doesn't seem likely that the gates
    # would withhold everything. and it would be charged." So a run that showed
    # nothing is charged the quoted price like any other.
    'nothing_shown_is_charged': {'decided_by': 'project_lead', 'entry': 'D98'},
}


def undecided():
    """The commercial questions waiting on the project lead."""
    return [(name, spec['question']) for name, spec in sorted(POLICY.items())
            if spec['decided_by'] == 'proposed']


def visible_terms():
    """The only words a visitor may be shown about price.

    Assembled from decided policy alone. Nothing marked `proposed` contributes a
    sentence, so a suggestion of Claude's cannot become a promise to a customer
    by sitting in a string.
    """
    said = ['This is the price for this analysis.']
    if POLICY['round_up']['decided_by'] == 'project_lead':
        said.append('It is worked out from the length of the measure and what the analysis '
                    'has to read, then rounded up.')
    if POLICY['margin']['decided_by'] == 'project_lead':
        said.append('The figure is doubled to cover running costs and the fact that the '
                    'length of the answer cannot be known in advance.')
    if POLICY['flat_price']['decided_by'] == 'project_lead':
        said.append('It is a flat price: it does not change once you have been quoted it.')
    return ' '.join(said)


MARGIN_BASIS = visible_terms()

# There is still no FREE_BELOW_CENTS constant, on purpose. D97 removed the two
# floors Claude had invented; D197 is the project lead's own, and its amount lives
# in the setting below, never in the code, so changing it needs no new code and
# each organization running the tool sets its own.
FREE_SETTING = 'LRT_FREE_UP_TO_CENTS'


def free_up_to_cents(environ=None):
    """The price, in cents, up to which an analysis is free (D197), or None.

    Read from the setting LRT_FREE_UP_TO_CENTS each time, so a change takes effect
    without a deploy of new code. Unset, empty or not a whole number of cents: None,
    and nothing is free, which was the rule before D197."""
    raw = ((environ if environ is not None else os.environ).get(FREE_SETTING) or '').strip()
    if not raw.isdigit():
        return None
    return int(raw)


def is_free(quoted_cents, environ=None):
    """True when this price is at or under the free line (D197)."""
    line = free_up_to_cents(environ)
    return line is not None and int(quoted_cents) <= line

# How many findings one finding step's call is assumed to return. It sets how
# many units the two findings-driven steps are quoted for, which cannot be
# counted before the run. See POLICY above: it is a placeholder awaiting a
# measurement, not a measurement.
ASSUMED_FINDINGS_PER_CALL = 3  # POLICY['assumed_findings_per_call'], undecided


def dollars_to_cents(dollars):
    """Up to the next whole cent. Never down: rounding down gives away money."""
    return int(math.ceil(round(dollars, 6) * 100 - 1e-9))


def cents_to_text(cents):
    return '$%d.%02d' % (cents // 100, cents % 100)


def cost_of_tokens(model_id, fresh_input=0, cached_input=0, output=0):
    """Dollars for a given number of tokens on one model."""
    price = PRICE[model_id]
    return (fresh_input * price['input']
            + cached_input * price['cached']
            + output * price['output']) / 1000000.0


def estimate(plan):
    """Estimate one analysis from its measured prompt sizes.

    `plan` is a list of one entry per step:
        {'model': a model id,
         'prefix_tokens': the standing instructions, paid fresh once,
         'units': how many units of work,
         'tail_tokens': the per-unit text, summed across units,
         'assumed': True when the unit count is not counted but assumed,
         'searches_per_unit': web searches per unit, for a step that searches,
         'searches_measured': True when that figure is a measurement}

    **How much of the figure is counted, and how much is assumed, is returned
    separately and must stay that way.** The project lead, shown $2.60 for a
    2,548 character bill: "GRANITE is a TINY bill, it should not cost $2.60."
    They were right, and the reason was that 84 percent of the calls in that
    figure were assumed rather than counted, inside a single number presented
    as a price (D99). A total that hides its own guess invites exactly that.

    Two assumptions are in play and they multiply.

    `ASSUMED_FINDINGS_PER_CALL` sets how many units the two findings-driven
    steps run. It is an upper bound rather than an estimate, because P08 runs
    on critical findings and P10 on absence claims and the plan quotes each for
    the whole finding population, as though every finding were critical and
    every finding also claimed an absence. For an eight section bill that
    reaches 36 calls each. Narrowing it needs a measured fraction, which does
    not exist, and Claude is not inventing one.

    `ASSUMED_OUTPUT_TOKENS_PER_UNIT` is a flat 1,200 tokens for every call of
    every step on either model, from classification, which returns a small
    object, to adversarial review. Output is priced at five times input on the
    strong model, so this assumption alone is about 79 percent of the figure.

    Both are replaced by the first live run that records real usage, which
    `api/anthropic_model.py` already captures per call.
    """
    fresh = cached = output = 0
    dollars = assumed_dollars = 0.0
    units_total = 0
    for step in plan:
        model_id = step['model']
        units = max(1, int(step.get('units', 1)))
        prefix = int(step.get('prefix_tokens', 0))
        tails = int(step.get('tail_tokens', 0))
        per_call, from_measurement = output_tokens_for(step.get('step'))
        out = units * per_call

        fresh += prefix + tails
        cached += prefix * (units - 1)
        output += out
        units_total += units
        cost = cost_of_tokens(model_id, fresh_input=prefix + tails,
                              cached_input=prefix * (units - 1), output=out)
        # Web searches, for a step that sends them (M1 substep 6.8), are billed
        # per search on top of the tokens.
        per_unit = step.get('searches_per_unit') or 0
        cost += units * per_unit * WEB_SEARCH_USD_PER_SEARCH
        # A research step reads pages the prompt does not contain, so where a
        # live run measured what one of its calls cost, it is quoted at no less
        # than that (D124).
        measured_call = step.get('measured_cost_per_unit')
        if measured_call:
            cost = max(cost, units * measured_call)
        dollars += cost
        # A step is a guess when its unit count is assumed, or when nothing has
        # measured how long its replies are, or how many searches it makes.
        if step.get('assumed') or not from_measurement or \
                (per_unit and not step.get('searches_measured')):
            assumed_dollars += cost

    total = dollars_to_cents(dollars)
    assumed = dollars_to_cents(assumed_dollars)
    return {'units': units_total,
            'fresh_input_tokens': fresh,
            'cached_input_tokens': cached,
            'output_tokens': output,
            'estimated_cents': total,
            'assumed_cents': assumed,
            'counted_cents': total - assumed,
            'assumed_share': (round(100.0 * assumed / total) if total else 0),
            'assumed_units': sum(max(1, int(s.get('units', 1))) for s in plan
                                 if s.get('assumed')),
            'counted_units': sum(max(1, int(s.get('units', 1))) for s in plan
                                 if not s.get('assumed'))}


def quote_from(estimated_cents):
    """The price to show someone: the estimate plus margin, rounded up."""
    with_margin = int(math.ceil(estimated_cents * MARGIN))
    rounded = int(math.ceil(with_margin / float(ROUND_TO_CENTS)) * ROUND_TO_CENTS)
    return max(rounded, estimated_cents)


def quote(plan):
    """What to put in front of someone before anything is spent."""
    got = estimate(plan)
    quoted = quote_from(got['estimated_cents'])
    got['quoted_cents'] = quoted
    got['quoted_text'] = cents_to_text(quoted)
    got['margin_basis'] = MARGIN_BASIS
    return got


def settle(quoted_cents, actual_cents, shown_claims):
    """What to charge. The quoted price, in every case.

    **The price.** Project lead, November 17, 2026: "let's charge 2 margin, not
    1.5. We'll eat the cost if it goes over, but charge the margin regardless."
    So the project keeps the difference on a cheap run and absorbs it on a dear
    one, and `margin_kept_cents` records which way it went so the margin can be
    judged against real runs.

    **A run that showed nothing is charged too.** Project lead, November 17,
    2026, on the last question D97 left open: "it doesn't seem likely that the
    gates would withhold everything. and it would be charged" (D98). So there
    is no case left where the charge depends on how the analysis turned out,
    and no price reduction anywhere in this file.

    **How a run can show nothing, accurately.** No gate withholds a whole run.
    Gate 4, the style check, is the only one that ever could, and it was emptied
    when the project lead ruled that the reading level is a goal and not a gate
    (`GATE_4_WITHHOLDS` is False in `api/gates.py`). `run_held` is left in the
    gate report for a claim that arrives with no id at all, which is a
    malformed result rather than a judgment about content. What remains is every
    individual claim failing a gate of its own, which a run with no index
    records behind it does, and a healthy run on a real measure does not. The
    project lead's reading was right; an earlier version of this docstring said
    the opposite and was out of date.

    `settled` and `waiting_on` are kept although nothing can set them today.
    They are the guard D97 put in: where a decision belongs to the project lead
    and has not been made, settlement stops and names the question rather than
    quietly picking an answer. An ordinary run settles.
    """
    if actual_cents < 0:
        raise ValueError('a run cannot cost less than nothing')
    if shown_claims < 0:
        raise ValueError('a run cannot show fewer than no claims')

    charge = quoted_cents
    return {'charge_cents': charge,
            'settled': True,
            'waiting_on': [],
            'nothing_shown': shown_claims == 0,
            'release_cents': quoted_cents - charge,
            'overran': actual_cents > quoted_cents,
            'overrun_cents': max(0, actual_cents - quoted_cents),
            'margin_kept_cents': max(0, charge - actual_cents) if charge else 0}


def can_afford(balance_cents, quoted_cents):
    return balance_cents >= quoted_cents


def apply_entry(balance_cents, reason, amount_cents):
    """The balance after one ledger entry, refusing an overdraft.

    The database holds the same rule. This is the earlier check, so a caller
    finds out before it writes rather than from a constraint violation.
    """
    after = balance_cents + amount_cents
    if after < 0:
        raise ValueError(
            'a %s of %s would take the balance below zero (it is %s)'
            % (reason, cents_to_text(abs(amount_cents)), cents_to_text(balance_cents)))
    return after
