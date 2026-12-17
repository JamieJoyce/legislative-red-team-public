"""How long an analysis will take, estimated from measured runs (roadmap M1 step 10).

"The wait screen reads the job's actual steps and estimates time from measured
runs of similar length, replacing the demo's fixed estimate." The live screen
has read the job's actual steps since D104; this is the estimate (D130).

How it works. The plan the quote is built from (`analyse.plan_for`) says how
many calls each step will make. Each call is given the time measured for its
step on real runs (`api/measured_usage.json`, the longest measured average, so
the figure errs long), or a stated default for a step no run has measured yet.
A step's calls run together up to the concurrency cap, so a step takes one call's
time for each round of the pool it needs; a step whose unit is several calls in
a row (the current law check, the check of statements of law) takes that many.
Steps then start when what they depend on has finished (`pipeline.DEPENDS_ON`),
and the estimate is when the last one ends, plus the checks after the pipeline.

What it does not know: how many findings a bill will produce, which sets how
many units the steps after the skeptic have. The plan's measured shares supply
that, as they do for the price.
"""
import json
import math
import os

import pipeline

HERE = os.path.dirname(os.path.abspath(__file__))
MEASURED = os.path.join(HERE, 'measured_usage.json')

# Seconds for one call of a step no run has measured yet. Research calls search
# and read pages, so they get longer. Claude's figures, on the long side, until
# a run replaces them (tools/record_usage.py).
DEFAULT_CALL_SECONDS = 60.0
DEFAULT_RESEARCH_CALL_SECONDS = 120.0

# The gates, anchoring and writing the record, after the last step.
AFTER_PIPELINE_SECONDS = 10.0


def measured_seconds():
    """{step: seconds per call}, the longest average measured for each step."""
    try:
        with open(MEASURED, encoding='utf-8') as handle:
            runs = json.load(handle).get('runs') or []
    except (OSError, ValueError):
        return {}
    out = {}
    for run in runs:
        for step, figures in (run.get('per_step') or {}).items():
            seconds = figures.get('seconds_per_call')
            if isinstance(seconds, (int, float)) and seconds > 0:
                out[step] = max(out.get(step, 0.0), float(seconds))
    return out


def call_seconds(step, measured=None):
    measured = measured_seconds() if measured is None else measured
    if step in measured:
        return measured[step]
    if step in pipeline.RESEARCH_TOOLS:
        return DEFAULT_RESEARCH_CALL_SECONDS
    return DEFAULT_CALL_SECONDS


def in_a_row(step):
    """How many calls one unit of a step makes one after another."""
    import current_law
    import law_check
    return {current_law.STEP: current_law.CALLS_PER_CLAIM,
            law_check.STEP: law_check.CALLS_PER_CLAIM}.get(step, 1)


def estimate(plan, workers=None, measured=None):
    """Seconds an analysis with this plan is expected to take. A whole number."""
    workers = max(1, int(workers or pipeline.concurrency()))
    measured = measured_seconds() if measured is None else measured
    units = dict((row['step'], max(1, int(row.get('units') or 1))) for row in plan)
    finish = {}
    for step in pipeline.order():
        if step not in units:
            continue
        row_units = units[step]
        chain = in_a_row(step)
        # The plan counts every call of a multi-call unit; the units are fewer.
        pieces = max(1, int(math.ceil(row_units / float(chain))))
        rounds = int(math.ceil(pieces / float(workers)))
        # A step that fills the cache first sends one unit, then the rest (D132).
        if step in pipeline.WARM_FIRST and pieces > 1:
            rounds = 1 + int(math.ceil((pieces - 1) / float(workers)))
        takes = rounds * chain * call_seconds(step, measured)
        start = max([finish.get(d, 0.0) for d in pipeline.DEPENDS_ON.get(step, ())] or [0.0])
        finish[step] = start + takes
    return int(math.ceil(max(finish.values() or [0.0]) + AFTER_PIPELINE_SECONDS))
