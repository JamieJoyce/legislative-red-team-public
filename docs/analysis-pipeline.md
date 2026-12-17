# How an analysis runs: the pipeline's dependency graph

Written November 14, 2026, after the project lead asked whether the eleven pipeline steps run one
after another or side by side, and said timing would be measured later and parallelism considered
after that. This records the dependency graph so that the choice stays open, and names the one
schema change that was made now because it is cheap now and a migration later.

The steps themselves are M1 step 6 of `docs/roadmap.md`. Nothing here changes what they do.

**Updated November 17, 2026 (decision D93).** The condition the project lead set has been met: a
live run was measured, one short bill took eight minutes, and the project lead said "That's WAY too
long." `api/pipeline.py` now runs a wave of independent steps at a time, with a concurrency cap.
The sections below headed "What is built today" and "What is deliberately not being built yet"
described the position before that and are marked where they no longer hold.

## What lies past the measure, the questions, and quick or deep research (D139)

The skeptic no longer drops a finding because other laws share the limit, or because it needs a fact the measure does not give. A deliberate limit becomes a bigger-picture row (`outside_scope`); a finding that turns on an outside fact is held, and research decides it. So consolidation (PK) now waits for specific inquiry (P08) as well as the skeptic (P07). The Questions step (P03) has the demo's fifteen question types back, reads every finding pattern, and returns findings and `outside` rows; the skeptic already waited for it. Research is quick or deep, chosen with the register: deep, the default, adds research of the industry in P03 and inquiry on every critical finding (`pipeline.tools_for`).

## Finding is one whole-bill call (D136)

Since November 19, 2026 (D136) the measure's problems are found by one whole-bill review (P06,
formerly adversarial review): one call that reads the whole measure with every finding pattern
and the current law it cites, and returns at most 22 findings ranked against each other.
Interaction and interpretation (P05) is folded into it and no longer runs. Section review (P04)
is now close reading, the net under it: one call over the whole text for a measure up to
`pipeline.CLOSE_READING_WHOLE_CHARS` (60,000 characters), section by section above that. Measured
first on the Epstein Files Act: the whole-bill call gave 13 ranked findings for $0.65 with the
survivors' finding first and serious; the split steps gave 72 for $5.03, the same problems
repeated and rated inconsistently.

## What is built today: each step as soon as it can (D131), no longer a wave at a time

Since November 19, 2026 (D131) `pipeline.run` starts each step the moment every step it depends on
has finished, sends its first unit alone to fill the prompt cache, and releases its other units the
moment that first unit returns, all through one bounded thread pool. No step waits on a step it
does not depend on. From D93 until then it went a wave at a time: every ready step was submitted
together and the next wave waited for all of them, so on the second real run of the Epstein Files
Act research sat for two and a quarter minutes behind a slow stakeholder call it does not need.
The report is still assembled in `order()` and each step's results still come back in unit order,
so nothing a later step reads depends on which call finished first.

**The durable queue is wired to it (M1 steps 1 and 3, November 18, 2026).** An analysis is one job
in the PostgreSQL queue when the server runs with `LRT_STORE=postgres` (`api/store.py`, described
in `api/README.md`). The job does not run steps one after another: one attempt runs the whole wave
scheduler, and `api/durable.py` gives it two callbacks. `on_unit` writes a `job_checkpoint` row for
each unit the moment it returns, keyed `(job, step, unit)` as below, holding what the unit returned
and what it cost. A later attempt reads them all back and passes them to `pipeline.run` as `done`,
which carries each stored result forward instead of calling the model. One rule keeps that honest:
a stored result is carried only while every step its step depends on was itself carried whole. If
a section failed on the first attempt and answers on the second, the skeptic's stored verdicts are
from before that section's findings existed, so the skeptic and everything after it run again.
`tests/test_durable.py` holds this, and `api/schema/verify_store.sh` holds it against the database.
The event log of the live screen is not part of any of this and is never stored.

## What was built first: strictly sequential

**This section describes the position before November 17, 2026.** `api/jobs.py` ran a job's steps one after another. `remaining_steps` returns a flat ordered list,
and nothing in the queue or in `api/schema/002_jobs.sql` models a dependency between steps or a
step running in several pieces at once. That queue was built for durability, so that a failed run
resumes without paying again for model calls it already made, and not for latency.

So an analysis today costs the sum of eleven steps. That is the right starting point, because M1's
job is to make the analysis correct and a sequential pipeline is far easier to debug, but it is not
the shape the steps actually require.

## The graph the steps actually form

```
intake -> classify -> +-- purpose and promises --+
                      +-- questions -------------+
                      +-- section review (xN) ---+-> skeptic -> +-- inquiry (xF) --+
                      +-- interaction -----------+              +-- absence (xC) --+-> writing
                      +-- adversarial -----------+
          (the plain single-prompt review starts beside classify, holds no wave,
           and joins at the skeptic: M1 step 5)
          (the conflicts of interest step, PC, starts after classify, holds no
           wave, searches the web, and joins only the finished result: D121)
          (stakeholders and bigger picture, P09, start after classify since
           D131: they read only the measure; writing runs in batches of ten;
           inquiry also researches, in batches, the facts findings said they
           need; the check of statements of law, PL, waits for the skeptic and
           inquiry, runs beside the absence check, and writing waits for both:
           D127)
```

- **`intake` and `classify` are serial and first.** Classify decides which later steps run at all,
  so nothing can start before it.
- **Five branches can run at once after classify.** Purpose and promises, questions, section
  review, interaction and interpretation, and adversarial review. Each reads the measure plus the
  knowledge-index records routed to it, and none reads another's output.
- **Section review divides into one unit per section**, and the sections are independent by
  construction: intake already builds a section tree with stable paths. On a long measure this is
  where the time goes, so it is the largest single win available.
- **The skeptic is a barrier and has to stay one.** It challenges each finding and then confirms,
  downgrades or drops it, and the roadmap is explicit that a model asked to review tends to agree.
  It can fan out across findings, but it cannot start before the findings exist or it reviews a
  moving target.
- **Two more fans follow it.** The specific inquiry runs per critical finding and the claim of
  absence check runs per claim, and both only have work once the skeptic has settled what survives.
- **Writing is last** and needs everything.

So the latency of a parallel pipeline is `intake + classify + max(branch) + skeptic +
max(second fan) + writing`, not the sum of eleven.

## Three constraints that make naive parallelism worse

1. **Cost and provider rate limits are the binding constraint, not processors.** Forty sections at
   once is forty concurrent model calls. Hitting a rate limit turns into retries, which is more
   latency and more spend than running them in sequence. Any fan-out needs a concurrency cap. (No
   budget stops a run for cost: the project lead ruled that out in D83 and D100.)
2. **Every join must be deterministic.** The evaluation suite scores the pipeline. If the order in
   which branches finish changes how findings are merged or deduplicated, two runs of one measure
   produce different scores and the evaluation stops measuring the prompt and starts measuring the
   scheduler. So results are sorted into a fixed order before merging, always, whether or not the
   steps that produced them ran concurrently.
3. **A partly finished step must not be re-run from the start.** This is the one that forced a
   change, below.

## The change made now: `job_checkpoint` gained a `unit` column

The checkpoint's key was `(job_id, step)`. That can record "section review done" and nothing
finer, so a crash in the thirty-ninth section of a forty section measure re-pays for the
thirty-eight model calls already made, which defeats the reason the table exists.

The key is now `(job_id, step, unit)`, with `unit` defaulting to the empty string for a step that
is one piece of work. `api/jobs.py` gained `remaining_units` and `step_is_done` beside the existing
`remaining_steps`. Nothing is deployed and no data exists, so this cost nothing today; after M1 it
would be a migration.

This does not make anything run in parallel. It makes a step that is divided into units resumable
per unit, which is the prerequisite, and it is useful on its own even while everything is
sequential. Since November 18, 2026 it is in use: every unit of every step writes one row here
(`api/durable.py`), and a step that is one piece of work writes the unit ''.

## What is deliberately not being built yet

**The parallel executor. Built on November 17, 2026, so this no longer applies.** It was held back
on the project lead's decision of November 14, 2026: measure the timing first, then consider
parallelism. That condition was met by a live run of the Granite Act, which took eight minutes with
the calls accounting for effectively all of it. The cap is `pipeline.DEFAULT_CONCURRENCY`, thirty-two
since D125 (eight before, a guess), overridable with the `LRT_CONCURRENCY` environment variable.

**A dependency field in the `job` table.** One job per analysis, running its steps in order, is
enough for a sequential pipeline and for a fan-out inside a step. A graph of jobs with dependencies
between them is only needed if the five branches become separate jobs, and that choice can be made
later without changing anything written now.

## What was done when the time came

The four steps below were the plan. Steps 2 and 4 were done together on November 17, 2026, because
the wave scheduler covers both: the fan-out inside section review and the five branches are the
same mechanism, and building one and not the other would have meant writing it twice. Step 3 was
done against the stub model rather than the evaluation suite, which does not exist yet, so what is
held is that the set of prompts sent is identical whether the pipeline runs one call at a time or
eight (`tests/test_carry_forward.py`). Step 1 is still open: per-step timing on measures of several
lengths is M1 step 11.

1. Measure a sequential run per step, on measures of several lengths, and record it where the
   evaluation set can see it. M1 step 11 is that work. **Still open.**
2. Turn on the fan-out inside section review first, with a concurrency cap, because it is the
   largest win and the most clearly independent. **Done, D93.**
3. Compare against the sequential baseline on the evaluation suite, not only on the clock. A
   speed-up that changes the findings is a regression. **Done against the stub model; the
   evaluation suite is still to come.**
4. Only then consider running the five branches concurrently. **Done, D93.**

## The step nobody noticed was not running

Found on November 17, 2026 while measuring the waves. Two steps fan out over findings rather than
over sections: P08 traces the consequences of each critical finding, and P10 checks each statement
that the law requires, forbids or supplies nothing against current law. Both read their unit list
from the run context, and nothing ever wrote to it, so `units_for` returned no units, both steps
ran zero times, and nothing raised. The pipeline's own tests passed because their fixture handed
that context in by hand, so the only path exercised was the one production never took.
`pipeline.carry_forward` now fills it from the steps that ran, and `tests/test_carry_forward.py`
runs the pipeline on a context with nothing seeded, which is what the server builds.

The same carry had a second gap, found on November 18, 2026 while building the corpus search
(`docs/current-law-corpus.md`). It chose P10's claims by the old `claims_absence` flag only, so a
finding that sent the scope D95 introduced, `absence: beyond_this_measure`, never reached P10 and
gate 9 withheld it unsearched. It now reads the scope through `pipeline.absence_scope`, the one
reading the gates use too, and `tests/test_coverage_search.py` holds it.
