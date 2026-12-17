"""Analysis schema version 1: the stage list, the vocabularies, and the gates.

This is M1 steps 2 and 3 of docs/roadmap.md in Python. The matching PostgreSQL
is api/schema/001_analysis.sql, and tests/test_analysis_schema.py holds the two
to each other so they cannot drift apart.

Why there is a Python copy at all. The database refuses a row that breaks a
gate, which is the backstop. But a pipeline stage needs to know a claim has
failed its gate before it tries to write it, so it can correct the claim instead
of losing the run to an error. These functions are that earlier check, and they
return every problem they find rather than raising on the first one.

Nothing here imports anything outside the standard library, because
tools/check.py runs with nothing installed.

The gates on this module's records
----------------------------------
Gate 9 of "How version 1 is checked" is the one that shaped these records. A
claim that the law requires, forbids or supplies nothing has no passage to
quote, so the three integrity gates for statements of law pass it untouched.
What holds it instead is a coverage record: a dated account of what was
searched and what was found. Two rules follow, and both are enforced here and
in the DDL.

  1. A finding that claims an absence is not shown without a coverage record.
  2. A bigger-picture row marked untouched or partly is not shown without one,
     because its reach label is that same claim with a boundary on it.

One further rule is enforced here only, because it spans two tables and is
clearer in code: a verdict of none_found must name at least one source that was
searched. Without that, the claim it supports cannot be worded to its bound,
and "nothing was found in these sources as of this date" becomes the thing the
tool must never say, which is "the law does nothing".
"""

# ----------------------------------------- the eleven steps of an analysis

# The eleven substeps of M1 step 6, in order. docs/spec-data-schema.md named the
# range "P01 to P11" without listing it; this is the list. Decision D25 added
# P10 on November 14, 2026, which is why the count is now exactly eleven.
STAGES = (
    ("P01", 1, "Classify", "M1 step 6.1"),
    ("P02", 2, "Purpose and promises", "M1 step 6.2"),
    ("P03", 3, "Questions", "M1 step 6.3"),
    ("P04", 4, "Section review", "M1 step 6.4"),
    ("P05", 5, "Interaction and interpretation", "M1 step 6.5"),
    ("P06", 6, "Adversarial review and conflicts", "M1 step 6.6"),
    ("P07", 7, "Skeptic review", "M1 step 6.7"),
    ("P08", 8, "Specific inquiry and research", "M1 step 6.8"),
    ("P09", 9, "Stakeholders and bigger picture", "M1 step 6.9"),
    ("P10", 10, "Check every claim of absence against the code", "M1 step 6.10"),
    ("P11", 11, "Writing", "M1 step 6.11"),
)

STAGE_IDS = tuple(s[0] for s in STAGES)

# The stage that writes coverage records in version 1. M3 step 18 takes this
# over in version 2 and writes the same shape.
COVERAGE_STAGE = "P10"


# ----------------------------------------------------------- the vocabularies
# Every closed set of values the analysis records use. The same sets are seeded
# into api/schema/001_analysis.sql, and tests/test_analysis_schema.py fails if
# the two ever disagree.
RUN_KINDS = ("pipeline", "plain_review")
RUN_STATUSES = ("queued", "running", "complete", "partial", "failed", "superseded")
FINISHED_STATUSES = ("complete", "partial", "failed", "superseded")
STAGE_STATUSES = ("pending", "running", "complete", "skipped", "failed")
# The demo's own vocabularies, from 118 findings across four measures. The
# earlier guess in docs/spec-data-schema.md listed severity as critical, high,
# medium, low, note, which conflated severity with confidence (D27).
SEVERITIES = ("critical", "significant", "minor")
CONFIDENCES = ("high", "medium", "low")
FINDING_KINDS = ("tradeoff", "risk", "defect", "notice")
FINDING_STATUSES = ("open", "accepted", "disputed", "resolved_in_later_version")
AMENDMENT_SOURCES = ("source_fix", "reader_fix", "generated")
LINK_ROLES = ("trigger", "related", "cross_reference")
REACHES = ("reached", "partly", "untouched")
VERDICTS = ("none_found", "partial", "displaced")
# "conflict" is a conflict of interest, a claim since D121: each documented tie
# it states is held by gate 3 to a page read in full. api/schema/008 adds it.
CLAIM_KINDS = ("finding", "inquiry_answer", "bigger_picture_row", "cue", "conflict")

# The pattern library's `level` field says where a failure lies. D17 gave it two
# values and D49 added the third on November 16, 2026, for a failure that is in
# how a measure is made, handled, read or analysed and not in its words.
#
# The analysis schema never had a `level` column: it says the same thing
# structurally, by which table a claim is written to. This is the bridge, and it
# is the only place the two vocabularies meet, so a change to either is caught
# here rather than three files away.
PATTERN_LEVELS = ("text", "bigger_picture", "around_the_text")

LEVEL_GOES_TO = {
    "text": "finding",
    "bigger_picture": "bigger_picture_row",
    "around_the_text": "cue",
}

# A reach label that asserts something about law outside the measure. These are
# the labels gate 9 covers.
REACHES_NEEDING_COVERAGE = ("untouched", "partly")

# How far a claim of absence reaches, which decides what it takes to check it.
# Until November 17, 2026 there was one flag, `claims_absence`, described to
# every step as "the law requires, forbids or supplies nothing". The writing
# guide tells a step to say "the law" for the measure it is reading, so a
# finding that the bill in hand omits something was flagged as a claim about
# the whole United States Code, and gate 9 then demanded a corpus search for a
# claim that never reached past the bill. In the four vetted demo analyses, 73
# of the 74 absence statements are about the measure itself and one is about
# current law. Project lead, November 17, 2026: "this bill sets no consequence
# for missing the deadline, because that is inherently in the bill. The absence
# is detectable." See D95.
#
# In order, so that a step can be held to the text it was actually shown.
ABSENCE_SCOPES = ("in_this_section", "in_this_measure", "beyond_this_measure")

# The two that are checked against text the tool holds. The third is not.
ABSENCE_SCOPES_IN_THE_TEXT = ("in_this_section", "in_this_measure")


# ------------------------------------------------------- the checkers
# One function per record kind. Each returns a list of problems, never
# raises, and never stops at the first one, because the caller needs the
# whole picture of what is wrong with a record.

def _enum(problems, record, field, allowed, required=True):
    value = record.get(field)
    if value is None:
        if required:
            problems.append("%s is missing" % field)
        return
    if value not in allowed:
        problems.append("%s is %r, which is not one of %s" % (field, value, ", ".join(allowed)))


def _text(problems, record, field, required=True):
    value = record.get(field)
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            problems.append("%s is missing or blank" % field)
        return
    if not isinstance(value, str):
        problems.append("%s is %s, not text" % (field, type(value).__name__))


def check_run(run):
    """Problems with one analysis run. Empty list means it is well formed."""
    problems = []
    _text(problems, run, "run_id")
    _text(problems, run, "subject_ref")
    _text(problems, run, "subject_hash")
    _text(problems, run, "index_version")
    _text(problems, run, "pipeline_version")
    _enum(problems, run, "kind", RUN_KINDS)
    _enum(problems, run, "status", RUN_STATUSES)

    status = run.get("status")
    finished = run.get("finished_at")
    if status in FINISHED_STATUSES and not finished:
        problems.append("status is %s but finished_at is missing" % status)
    if status not in FINISHED_STATUSES and finished:
        problems.append("status is %s but finished_at is set" % status)
    if run.get("superseded_by_run_id") and run.get("superseded_by_run_id") == run.get("run_id"):
        problems.append("the run supersedes itself")

    seen = []
    for stage in run.get("stages") or []:
        sid = stage.get("stage_id")
        if sid not in STAGE_IDS:
            problems.append("stage_id %r is not one of P01 to P11" % sid)
        elif sid in seen:
            problems.append("stage_id %s appears twice" % sid)
        else:
            seen.append(sid)
        _enum(problems, stage, "status", STAGE_STATUSES)
    return problems


def check_coverage(coverage):
    """Problems with one coverage record, the ninth gate's evidence."""
    problems = []
    _text(problems, coverage, "coverage_id")
    _text(problems, coverage, "run_id")
    _text(problems, coverage, "claim_actor")
    _text(problems, coverage, "claim_duty")
    _text(problems, coverage, "claim_subject")
    _text(problems, coverage, "searched_at")
    _enum(problems, coverage, "claim_kind", CLAIM_KINDS)
    _enum(problems, coverage, "verdict", VERDICTS)

    if not (coverage.get("lexical_pass") or coverage.get("semantic_pass")):
        problems.append("neither the lexical nor the semantic pass ran, so no search happened")

    # Substep 6.10.3: the search terms are recorded with the claim, so someone
    # who did not run the search can repeat it. Added November 18, 2026.
    terms = coverage.get("search_terms")
    if not terms or (isinstance(terms, dict) and not any(terms.values())):
        problems.append("no search terms are recorded, so nobody can repeat the search")

    # A search can run and still not settle: a pointer refused, a checker that
    # did not confirm. Such a record says what happened and certifies nothing.
    if coverage.get("settled") is not True:
        problems.append("the search did not settle: %s"
                        % (coverage.get("why_not_settled") or "no reason recorded"))

    sources = coverage.get("sources") or []
    if not sources:
        problems.append("no source is recorded, so the claim cannot be worded to what was searched")
    for source in sources:
        _text(problems, source, "source")
        _text(problems, source, "source_version")

    provisions = coverage.get("provisions") or []
    verdict = coverage.get("verdict")
    if verdict == "none_found" and provisions:
        problems.append("the verdict is none_found but %d provision(s) are named" % len(provisions))
    if verdict in ("partial", "displaced") and not provisions:
        problems.append("the verdict is %s but no provision is named" % verdict)
    for provision in provisions:
        _text(problems, provision, "citation")
        _text(problems, provision, "authority_sha256")
        _text(problems, provision, "quoted_passage")
        _text(problems, provision, "binds_actor")
        _text(problems, provision, "reach_note")
    return problems


def check_finding(finding):
    """Problems with one finding, including the ninth gate."""
    problems = []
    _text(problems, finding, "finding_id")
    _text(problems, finding, "run_id")
    _text(problems, finding, "family")
    _text(problems, finding, "title")
    _text(problems, finding, "plain_summary")
    _text(problems, finding, "professional_detail")
    _enum(problems, finding, "kind", FINDING_KINDS)
    _enum(problems, finding, "severity", SEVERITIES)
    _enum(problems, finding, "confidence", CONFIDENCES)
    _enum(problems, finding, "status", FINDING_STATUSES)

    has_amendment = bool(finding.get("proposed_amendment"))
    has_source = bool(finding.get("amendment_source"))
    if has_amendment != has_source:
        problems.append("an amendment and its source arrive together or not at all")
    if has_source:
        _enum(problems, finding, "amendment_source", AMENDMENT_SOURCES)

    scope = finding.get("absence_scope")
    if scope is not None:
        _enum(problems, finding, "absence_scope", ABSENCE_SCOPES)
    reaches_past_the_measure = (scope == "beyond_this_measure"
                                or (scope is None and bool(finding.get("claims_absence"))))
    coverage_id = finding.get("coverage_id")
    if finding.get("shown") and reaches_past_the_measure and not coverage_id:
        problems.append(
            "gate 9: this finding says current law supplies nothing, which reaches past the "
            "measure, and it has no coverage record, so it cannot be shown")
    if coverage_id and not reaches_past_the_measure:
        problems.append("a coverage record belongs only to a claim about current law, not to "
                        "an absence in the measure itself")
    return problems


def check_bigger_picture_row(row):
    """Problems with one row of the bigger-picture map, including the ninth gate."""
    problems = []
    _text(problems, row, "row_id")
    _text(problems, row, "run_id")
    _text(problems, row, "part")
    _text(problems, row, "note_plain")
    _text(problems, row, "note_professional")
    _enum(problems, row, "reach", REACHES)
    if not isinstance(row.get("ordinal"), int):
        problems.append("ordinal is missing or is not a whole number")

    reach = row.get("reach")
    # D143 (audit item B4): only a row about current law needs a search.
    if row.get("shown") and reach in REACHES_NEEDING_COVERAGE and row.get("about_law") \
            and not row.get("coverage_id"):
        problems.append(
            "gate 9: reach is %s, which is a claim about law outside the measure, "
            "and there is no coverage record, so this row cannot be shown" % reach)
    return problems


def check_cue(cue):
    """Problems with one cue, the third thing an analysis can show (D49).

    A cue is the procedural fact, where it came from, and the question to ask,
    with no severity, no confidence and no statement about the measure (D39,
    working principle 3.17). Most of that is enforced by api/schema/003_cues.sql
    having nowhere to put a severity. What is checked here is what a caller
    could still get wrong: asserting instead of asking, and resting the cue on
    nothing.
    """
    problems = []
    _text(problems, cue, "cue_id")
    _text(problems, cue, "run_id")
    _text(problems, cue, "pattern_id")
    _text(problems, cue, "fact_plain")
    _text(problems, cue, "fact_professional")
    _text(problems, cue, "provenance")
    _text(problems, cue, "question_plain")
    _text(problems, cue, "question_professional")
    if not isinstance(cue.get("ordinal"), int):
        problems.append("ordinal is missing or is not a whole number")

    for field in ("question_plain", "question_professional"):
        value = cue.get(field)
        if isinstance(value, str) and value.strip() and not value.strip().endswith("?"):
            problems.append("%s does not end in a question mark, and a cue asks rather "
                            "than asserts" % field)

    for field in ("severity", "confidence"):
        if cue.get(field):
            problems.append("a cue carries no %s, because it makes no claim about the "
                            "measure" % field)
    if cue.get("claims_absence"):
        problems.append("a cue claims no absence, because it claims nothing")

    if cue.get("shown") and not (cue.get("records") or []):
        problems.append("a shown cue rests on at least one index record, or it is the "
                        "model's own idea of what is worth asking")
    return problems


def check_provision_link(link):
    """Problems with one link from a finding to the characters that trigger it."""
    problems = []
    _text(problems, link, "finding_id")
    _text(problems, link, "section_id")
    _text(problems, link, "quoted_text")
    _enum(problems, link, "role", LINK_ROLES)
    start, end = link.get("char_start"), link.get("char_end")
    if not isinstance(start, int) or not isinstance(end, int):
        problems.append("char_start and char_end must both be whole numbers")
        return problems
    if start < 0:
        problems.append("char_start is negative")
    if end <= start:
        problems.append("char_end is not after char_start")
    quoted = link.get("quoted_text")
    if isinstance(quoted, str) and end - start != len(quoted):
        problems.append(
            "the span covers %d characters but the quote is %d long, so one of them is wrong"
            % (end - start, len(quoted)))
    return problems
