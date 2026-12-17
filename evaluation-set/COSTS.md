# Costs of running and tuning on the eval suite

Written November 13, 2026. Prices from https://platform.claude.com/docs/en/about-claude/pricing (read that day): Opus 5.5 $4 per million input tokens and $20 per million output; Sonnet 5.5 $2 and $10; Haiku 5.5 $0.10 and $0.50; Fable and Mythos 5.2 $8 and $40. Batch API halves all prices. Cache reads cost 0.05 times input on Opus and Sonnet 5.5.

Plans (https://claude.com/pricing and https://support.claude.com/en/articles/17154008): Max $100 a month, includes $100 a month in API credits and 5 times Pro usage; Ultra $200 a month, includes $200 a month in API credits and 10 times Pro usage. Credits do not roll over and do not cover interactive Claude Code. The project lead has $100 a month in API credits.

## Measured unit costs

Measured from the trial's prompts and answers (characters divided by 4), per test, short bills:

| Stage | Input tokens | Output tokens |
| --- | --- | --- |
| Plain prompt | about 600 | about 2,800 |
| Pass 1 | about 4,300 | about 4,100 |
| Pass 2 | about 22,000 | about 12,000 |
| Merge plain points | about 6,000 | about 5,000 |
| Skeptic | about 8,000 | about 1,500 |
| Judge | about 15,000 | about 300 |
| Total | about 57,000 | about 26,000 |

Reasoning tokens are not included and may add 30 to 50 percent of output. One test costs about $1.00 on Opus (about $0.50 batch) and about $0.50 on Sonnet (about $0.25 batch). Running the same work as Claude Code subagents costs far more (about 620,000 tokens per test, because each subagent carries about 70,000 tokens of setup).

$100 buys about 22 million tokens on Sonnet or about 11 million on Opus: about 250 Sonnet test runs, or about 500 at batch prices.

## Workflows

Lean, about $200 to $400 a month: a 60-test suite, Sonnet pipeline, Opus judge, about 2 full runs, about 40 early-stopped candidate changes, noise checks, mostly batch, everything cached.

Thorough, about $3,000 to $5,000 a month plus about $1,000 once to build 1,000 tests: frontier models, about 2 full runs, about 100 candidates, repeated samples on held-out tests, a full re-test on every new model, research steps on.

| | 3 months | 12 months |
| --- | --- | --- |
| Lean (one Ultra seat) | about $1,000 to $1,500 | about $3,500 to $6,000 |
| Thorough (two Ultra seats) | about $11,000 to $17,000 | about $40,000 to $65,000 |

The grant draft's compute line ($4,000 a month for 4 months, $16,000) matches the thorough 3-month scenario.

## Deployment

A typical bill costs about $1 to $3 on Opus; with research steps a few dollars more; an omnibus bill of several hundred pages about $20 to $50. A 100-bill-a-month pilot: a few hundred to about $1,500. The lasting costs are expert human review of flags and re-validating on the suite whenever prompts or models change.

## How to set a budget

1. Budget in suite runs, not dollars: a monthly plan (for example 2 full runs and 75 candidates) priced from measured tokens per test and an updated price table. The runner logs actual spend.
2. Price at the frontier and treat savings as headroom; use cheaper models for mechanical stages.
3. Treat each new model as one experiment: one suite run; switch only if the gain beats the measured noise.
4. Subscriptions (Max or Ultra seats) for people and agents working in Claude Code; metered API (including plan credits) for eval runs.
5. Add 25 to 30 percent contingency.

## Grant methods text (draft given to the project lead, November 13, 2026)

The compressed three-paragraph methods text for the grant application, including these cost estimates, is in the conversation of that date. Two corrections given with it: the Epstein Files Transparency Act analysis has 23 internal-coherence findings (3 critical, 10 significant, 10 minor) and 7 external-context findings (2 critical, 2 significant, 3 minor); and "two dozen other agencies" is not supported by the analysis, which documents Treasury, Homeland Security, State, the CIA and the NSA (the last four per CBS News).
