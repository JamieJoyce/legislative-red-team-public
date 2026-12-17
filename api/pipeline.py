"""The eleven pipeline steps. M1 step 6 of docs/roadmap.md.

Every step is the same shape: read the knowledge-index records routed to it,
build a prompt, call a model, parse the reply into the schema, write it, and
checkpoint. Only the call needs a model, and `api/model.py` is that seam, so
all of this is real code that runs and is tested today against a stub.

Two stage lists, and they are not the same list
-----------------------------------------------
This caused a bug before it caused anything else, so it is the first thing
written here. The repository has two sets of eleven identifiers, both numbered
P01 to P11, and they do not correspond:

  `schema.STAGES`, from roadmap M1 step 6, are the PIPELINE STEPS: classify,
  purpose and promises, questions, section review, and so on. They are an order
  of operations.

  `knowledge-index/workflow.json` stages are KNOWLEDGE STAGES: structure,
  definitions, operative provisions, money, delegation and enforcement, and so
  on. They partition the index by subject matter, and `routing.json` assigns
  every record to them.

So P04 is "Section review" in one list and "Operative provisions" in the other.
Reading `routing['S04_operative']` for pipeline step P04 looks right and is
wrong. `READS` below is the mapping, written out, because there is no way to
derive it from the identifiers and every attempt to guess it from the numbers
produces a step reading the wrong half of the index.

Where the mapping comes from
----------------------------
Section review is fixed by the roadmap itself, substep 6.4: "with the records
routed to structure, definitions, operative provisions, money, and delegation
and enforcement". The rest follow from each knowledge stage's own purpose
statement in `workflow.json` against each step's description in the roadmap,
and each one is noted below with which of the two it is. A step may read a
stage another step also reads; nothing makes them exclusive, and purpose and
promises needs the same structure records section review does, for a different
question.
"""
import hashlib
import json
import math
import os
import random
import re

import analysis_schema as schema
import model as model_mod

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IDX = os.path.join(ROOT, 'knowledge-index')

# --------------------------------------------- the registry: what a step is
# Every table below is keyed by step id. Together they say what a step reads,
# what it needs from earlier steps, what it divides into, which model runs it
# and how far it may say something is absent.

STEP_IDS = schema.STAGE_IDS
STEP_NAMES = dict((s[0], s[2]) for s in schema.STAGES)

# M1 step 5, the plain single-prompt review. It is not one of the eleven steps
# of the analysis schema, so it is not in STEP_IDS, but it is scheduled, sent,
# checkpointed and watched exactly like one, so it has an id of its own and a
# row in every table below. It reads only the measure and nothing any step
# produced, so it depends on nothing and starts in the first wave, beside
# classification. Its findings go to the skeptic with everyone else's, so the
# skeptic waits for it too.
PLAIN_REVIEW = 'PR'
STEP_NAMES[PLAIN_REVIEW] = 'Plain review'

# Conflicts of interest (roadmap M1 substep 6.6, the conflicts half). Taken out
# of adversarial review, P06, on November 18, 2026 by the project lead's
# direction (D121), so that it can search the web: who holds each office the
# measure empowers is a fact about today, which the model's memory cannot
# supply, and every documented tie is a fact about the world that gate 3 holds
# to a page read in full. Like the plain review it is not one of the eleven
# steps of the analysis schema, so it has an id of its own and a row in every
# table below, and a stage row of its own (api/schema/008_conflicts_stage.sql).
# It reads the measure and P01's classification, so it waits for P01 and then
# runs beside the finding steps. Nothing waits for it but the finished result,
# because conflicts are sent only with the result (docs/spec-live-analysis.md).
CONFLICTS = 'PC'
STEP_NAMES[CONFLICTS] = 'Conflicts of interest'

# Statements of law (roadmap M1 step 8, gates 6 to 8; D127). Every finding that
# says something about a law outside the measure, and every research answer
# that states the law, is checked against the official text by a judge and a
# separate checker before the writing step sees it (api/law_check.py). Not one
# of the eleven steps of the analysis schema either, so it has its own id and
# stage row (api/schema/009_law_check_stage.sql). It waits for the skeptic and
# for specific inquiry, whose answers it checks, and runs beside the current
# law check; the writing step waits for both.
LAW_CHECK = 'PL'
STEP_NAMES[LAW_CHECK] = 'Statements of law'

# D136: finding is one whole-bill call. Adversarial review (P06) became the
# whole-bill review, which reads the whole measure with every finding pattern
# and ranks what it finds; section review (P04) became the close-reading net
# under it; interaction and interpretation (P05) was folded into the whole-bill
# review and no longer runs. Measured first on the Epstein Files Act: one
# whole-bill call ranked the survivors' finding first and serious, 13 findings
# for $0.65, where the split steps gave 72 for $5.03 with the same problems
# repeated and rated inconsistently.
#
# D137 reversed that: the project lead, "why did we replace adversarial review?
# Why couldn't we keep that too?" and "We NEVER want to sacrifice depth". Every
# lens runs again at full depth (section review per section, interaction,
# adversarial review), and the whole-bill review runs beside them as a step of
# its own, PW, whose ranking consolidation (PK) applies to everything.
RETIRED = ()
WHOLE_BILL = 'PW'
STEP_NAMES[WHOLE_BILL] = 'Whole-bill review'

# Everything the runner schedules: the eleven steps, the plain review, the
# conflicts step, the check of statements of law and the whole-bill review.
CONSOLIDATE = 'PK'
STEP_NAMES[CONSOLIDATE] = 'Consolidation'
RUN_STEPS = tuple(s for s in STEP_IDS if s not in RETIRED) + (
    PLAIN_REVIEW, CONFLICTS, LAW_CHECK, WHOLE_BILL, CONSOLIDATE)

# Pipeline step to knowledge stages. "stated" means the roadmap says so;
# "inferred" means it follows from the stage's purpose and the step's
# description, and is Claude's reading rather than the project lead's words.
READS = {
    # inferred: S01_intake's purpose is measure type, chamber, what law it
    # amends, committees and whether it authorizes, which is this step.
    'P01': ('S01_intake',),
    # inferred: findings, purposes and short titles live in S02_structure.
    'P02': ('S02_structure',),
    # Questions (D139): every finding pattern, as the whole-bill review reads,
    # because since D139 the answers become findings, and a finding cites the
    # records behind it. Until D139 it read none, and its answers were read by
    # nothing.
    'P03': ('S02_structure', 'S03_definitions', 'S04_operative', 'S05_money',
            'S06_delegation_enforcement', 'S07_interpretation', 'S08_interaction',
            'S09_adversarial'),
    # stated, roadmap substep 6.4.
    'P04': ('S02_structure', 'S03_definitions', 'S04_operative', 'S05_money',
            'S06_delegation_enforcement'),
    # inferred, and close to stated: the step is named for the two stages.
    'P05': ('S07_interpretation', 'S08_interaction'),
    # D144 (audit item D7): the whole library, as the demo's adversarial pass had.
    # The project lead: "get the whole library". Until D144 it read only
    # S09_adversarial (39 patterns), Claude's inference from substep 6.6.
    'P06': ('S02_structure', 'S03_definitions', 'S04_operative', 'S05_money',
            'S06_delegation_enforcement', 'S07_interpretation', 'S08_interaction',
            'S09_adversarial'),
    # The whole-bill review (D136, D137): every finding pattern, section
    # review's, interaction's and adversarial review's, as the demo's one
    # prompt had.
    WHOLE_BILL: ('S02_structure', 'S03_definitions', 'S04_operative', 'S05_money',
                 'S06_delegation_enforcement', 'S07_interpretation', 'S08_interaction',
                 'S09_adversarial'),
    # inferred: none. The skeptic challenges findings that exist; it does not
    # consult the index, and giving it the index would let it argue from
    # material the finding never rested on.
    'P07': (),
    # inferred: none. Specific inquiry is server-side web search.
    'P08': (),
    # inferred: S10_process is how the text was produced and the empirical
    # realities of drafting, which is also where cues come from (D39, D49).
    'P09': ('S10_process',),
    # inferred: none. The absence check searches the Code, not the index.
    'P10': (),
    # inferred: none. Writing works from what the earlier steps produced.
    'P11': (),
    # stated, roadmap M1 step 5: "with no knowledge index and no pipeline".
    PLAIN_REVIEW: (),
    # inferred: none. The conflict patterns in S09_adversarial ask about the
    # text's own structure (self-review, a body deciding its own records), which
    # adversarial review still reads; this step's work is research on the web,
    # and the project lead's direction of November 18, 2026 names its inputs:
    # the measure and P01's classification.
    CONFLICTS: (),
    # inferred: none. It reads the official text of the laws a finding cites,
    # from the current-law corpus, not the index.
    LAW_CHECK: (),
    # inferred: none. It reads the findings, not the index.
    CONSOLIDATE: (),
}

# S11_remedy is read by no pipeline step. It holds standard fixes and model
# language, which M1 step 7 uses when a user asks for an amendment on a
# finding, and amendments are explicitly not written during the analysis.
READ_BY_AMENDMENT_DRAFTING = ('S11_remedy',)

# The graph in docs/analysis-pipeline.md. A step runs once everything it
# depends on has finished.
DEPENDS_ON = {
    'P01': (),
    'P02': ('P01',),
    # D147 (audit item D2): every finding step reads the purpose and promises.
    'P03': ('P01', 'P02'),
    'P04': ('P01', 'P02'),
    'P05': ('P01', 'P02'),
    'P06': ('P01', 'P02'),
    # D147 (audit item D4): the conflicts step's rated findings go to the skeptic too.
    'P07': ('P02', 'P03', 'P04', 'P05', 'P06', PLAIN_REVIEW, WHOLE_BILL, CONFLICTS),
    'P08': ('P07',),
    # Stakeholders and the bigger picture read the measure and nothing a finding
    # step wrote, so they start after classification (D131) instead of waiting
    # for the skeptic: "Who is affected" fills early, and the step is off the
    # slowest path. The current law check still waits for it, for its map rows.
    'P09': ('P01',),
    'P10': ('P07', 'P08', 'P09'),
    'P11': ('P10', LAW_CHECK, CONSOLIDATE),
    PLAIN_REVIEW: (),
    CONFLICTS: ('P01', 'P02'),
    LAW_CHECK: ('P07', 'P08'),
    WHOLE_BILL: ('P01', 'P02'),
    # Merges and ranks what survived the skeptic (D137); writing waits for it
    # so it writes each problem once. Since D139 it also waits for research,
    # because a finding the skeptic held for an outside fact is decided by it,
    # and a held finding research bears out must be merged like any other.
    CONSOLIDATE: ('P07', 'P08'),
}

# D147 (audit item D3): in a professional run, adversarial review and the whole-bill
# review read the Questions step's answers and wait for it. The project lead: "only
# in professional mode, not plain". A plain run keeps the shorter path.
PROFESSIONAL_DEPENDS_ON = {'P06': ('P03',), WHOLE_BILL: ('P03',)}


def depends_on(step, context=None):
    """What a step waits for in this run: DEPENDS_ON, plus D3's waits in a professional run."""
    out = tuple(DEPENDS_ON.get(step, ()))
    if (context or {}).get('register') == 'professional':
        out += tuple(d for d in PROFESSIONAL_DEPENDS_ON.get(step, ()) if d not in out)
    return out


# Steps that read nothing any other step produced and that nothing needs until
# much later, so the runner sends them in the first wave and does not hold the
# next wave for them. The plain review is one strong-model call over the whole
# measure and would otherwise keep the five branches waiting on it for no
# reason; it is collected when a step that needs it, the skeptic, is next.
#
# The conflicts step is the same kind of step for the opposite reason: it may
# search and read pages for minutes, and nothing in the pipeline reads what it
# returns, so no wave waits for it. It is collected when it returns or when the
# run has nothing else left to do.
RUNS_BESIDE = (PLAIN_REVIEW, CONFLICTS)

# Steps that divide into independent units, and what the units are drawn from.
# A unit is a piece of work that checkpoints on its own, so a crash in the
# thirty-ninth section does not re-pay for the thirty-eight before it.
FANS_OVER = {
    'P04': 'sections',
    'P08': 'critical_findings',
    'P10': 'absence_claims',
    LAW_CHECK: 'law_claims',
}

# Strong models for findings, review and research; smaller ones for
# classification, extraction and style (roadmap M1 step 6).
MODEL_FOR = {
    'P01': model_mod.SMALL,
    'P02': model_mod.SMALL,
    'P03': model_mod.STRONG,
    'P04': model_mod.STRONG,
    'P05': model_mod.STRONG,
    'P06': model_mod.STRONG,
    'P07': model_mod.STRONG,
    'P08': model_mod.STRONG,
    'P09': model_mod.STRONG,
    'P10': model_mod.STRONG,
    'P11': model_mod.SMALL,
    # Roadmap M1 step 5: "one call to a strong model".
    PLAIN_REVIEW: model_mod.STRONG,
    # Research, and claims that name people: the strong model.
    CONFLICTS: model_mod.STRONG,
    WHOLE_BILL: model_mod.STRONG,
    CONSOLIDATE: model_mod.STRONG,
    # Reading statutory text closely, and the separate checker: the strong model.
    LAW_CHECK: model_mod.STRONG,
}

# The steps that reach outside the measure, and the server-side tools each is
# given, with a limit per call (roadmap M1 substep 6.8: "for every critical
# finding, server-side web search finds and names exactly what is exempt,
# overlooked or excluded, with sources"). Only these steps send any tool, so no
# other step can search, and a test holds that.
#
# Search finds a source; fetch reads it in full. Both are needed because a
# search result is a snippet, and a snippet is never authority for anything the
# tool shows (working principle 3; CLAUDE.md standing rule 3). An answer must name a page
# it fetched and quote it word for word, which `analyse.inquiries_from` and gates
# 3 and 6 check against what the fetch returned.
#
# The limits are Claude's, chosen conservatively and listed for the project
# lead: five searches and five fetches per critical finding. A search costs
# `credits.WEB_SEARCH_USD_PER_SEARCH`; a fetch costs only the tokens of the page.
#
# The conflicts step is given more, because one call covers every office the
# measure empowers (D121). Per office it needs about one search for who holds
# it now, two for that person's ties and one for whoever appoints them, and a
# page read for each fact it reports; five offices is a bill that empowers
# several. So twenty of each, which is four times specific inquiry's limit for
# one call that does four or five times its work. Claude's choice, November 18,
# 2026, listed for the project lead; quoted on the limit until a run measures it.
CONFLICT_SEARCHES_PER_CALL = 20
CONFLICT_FETCHES_PER_CALL = 20

# Stakeholders (P09) search for what named groups have actually said about the
# measure, so a documented position is shown as theirs with its source and an
# inferred one stays a suggestion (D129). Eight of each: one call covers nine to
# fourteen roles, most of which will have said nothing findable. Claude's
# choice, listed for the project lead.
STAKEHOLDER_SEARCHES_PER_CALL = 8

# Specific inquiry's limits per call were five searches and five page reads
# until D137: the first real run used 5, 5 and 6 page reads, at the limit, while
# searches stayed at 2. Page reads go to 15 and searches to 10. Every run now
# records a call that used its whole allowance (`analyse.limits_hit`), so a limit
# that binds shows up rather than quietly thinning the research.
INQUIRY_SEARCHES_PER_CALL = 10
INQUIRY_FETCHES_PER_CALL = 15

# Quick or deep research, chosen by the reader with the register (D139). The
# project lead, November 20, 2026, after the D137 run spent $18 of $27.77 on
# research that changed no finding: "Another option could be, quick research
# versus deep research", and for deep research on a new bill, "We need to
# especially lean on an understanding of the industry itself to grok the
# loopholes".
#
#   quick   research only what a finding cannot stand without: the facts the
#           finding steps named and the facts the skeptic held a finding for,
#           at the limits before D137. No questions research, no per-finding
#           inquiry on critical findings.
#   deep    everything quick does at the D137 limits, plus the Questions step
#           researching the industry or system the measure acts on before it
#           writes, and specific inquiry on every critical finding.
#
# Results stream the same way in both: only what is researched differs.
RESEARCH_DEPTHS = ('quick', 'deep')
DEFAULT_RESEARCH = 'deep'
QUICK_SEARCHES_PER_CALL = 5
QUICK_FETCHES_PER_CALL = 5
# The Questions step with deep research: one call that learns how an industry
# or system works and what happened under the closest earlier laws, so the
# same allowance as one deep inquiry. Claude's choice, listed for the project
# lead; `analyse.limits_hit` records a call that uses all of it.
QUESTIONS_SEARCHES_PER_CALL = 10
QUESTIONS_FETCHES_PER_CALL = 15

RESEARCH_TOOLS = {
    'P08': {model_mod.WEB_SEARCH: {'max_uses': INQUIRY_SEARCHES_PER_CALL},
            model_mod.WEB_FETCH: {'max_uses': INQUIRY_FETCHES_PER_CALL}},
    'P09': {model_mod.WEB_SEARCH: {'max_uses': STAKEHOLDER_SEARCHES_PER_CALL},
            model_mod.WEB_FETCH: {'max_uses': STAKEHOLDER_SEARCHES_PER_CALL}},
    CONFLICTS: {model_mod.WEB_SEARCH: {'max_uses': CONFLICT_SEARCHES_PER_CALL},
                model_mod.WEB_FETCH: {'max_uses': CONFLICT_FETCHES_PER_CALL}},
}

def research_of(context):
    """The research depth a run uses, 'quick' or 'deep'."""
    depth = (context or {}).get('research') or DEFAULT_RESEARCH
    return depth if depth in RESEARCH_DEPTHS else DEFAULT_RESEARCH


def tools_for(step, context=None):
    """The server-side tools one step is sent in this run, or None (D139).

    RESEARCH_TOOLS for every step but two: specific inquiry, whose limits are
    the pre-D137 ones under quick research, and the Questions step, which is
    sent tools only under deep research.
    """
    depth = research_of(context)
    if step == 'P03':
        if depth != 'deep':
            return None
        return {model_mod.WEB_SEARCH: {'max_uses': QUESTIONS_SEARCHES_PER_CALL},
                model_mod.WEB_FETCH: {'max_uses': QUESTIONS_FETCHES_PER_CALL}}
    if step == 'P08' and depth == 'quick':
        return {model_mod.WEB_SEARCH: {'max_uses': QUICK_SEARCHES_PER_CALL},
                model_mod.WEB_FETCH: {'max_uses': QUICK_FETCHES_PER_CALL}}
    return RESEARCH_TOOLS.get(step)


# Every step has its own prompt in api/prompts/, and `_rules.txt` is prepended to
# all of them: the house rules and the writing style guide, which sat word for
# word identical in four of the demo's prompts before it was extracted.
#
# The demo's prompts were the first drafts (roadmap M1 step 6), and they do not
# divide the way the steps do. `p1.txt` is a whole-measure first pass producing
# classification, purpose, promises, questions, stakeholders and conflicts, which
# is four of these steps rather than one, so each step's prompt is written from
# the roadmap's substep and draws on whichever part of the demo's text applies.
PROMPTS_DIR = os.path.join(HERE, 'prompts')
RULES_FILE = '_rules.txt'

# M1 step 5: one call, short fixed prompt, no index and no pipeline, run beside
# the whole thing to show what an out-of-the-box model already finds.
PLAIN_REVIEW_PROMPT = 'plain_review.txt'

# A run step whose prompt file is not named after it.
PROMPT_FILE = {PLAIN_REVIEW: PLAIN_REVIEW_PROMPT}

# Steps sent without `_rules.txt`. The plain review measures what a model finds
# with a short fixed prompt and nothing else, so it is not given the house rules
# or the style guide: they are part of the method being compared against. What
# it is given beyond the demo's one question is the shape of the answer, which
# the gates and the skeptic need to read it, and nothing about how to look.
# Its findings that survive are written for the reader by P11 like any other,
# so the style guide still reaches everything shown.
WITHOUT_HOUSE_RULES = (PLAIN_REVIEW,)
# Steps whose prompt needs what an earlier step produced, and the key it comes
# from. A step that needs context and has none does not run: an empty block
# would ask the skeptic to review nothing and call the answer a clean review.
CONTEXT_FOR = {
    'P07': 'findings',
    'P08': 'critical_findings',
    'P10': 'absence_claims',
    'P11': 'written_input',
    # P01's reply, put in the carry by `carry_forward` once P01 has finished.
    CONFLICTS: 'classification',
    LAW_CHECK: 'law_claims',
    # Every finding that survived the skeptic, from every lens (D137).
    CONSOLIDATE: 'consolidate',
}

# Steps whose context helps and is not what they work on. The conflicts step
# works on the measure, and classification only tells it what kind of measure
# it is, so when classification did not finish or said nothing it still runs,
# told so, rather than losing every conflict of interest for want of a summary.
# The skeptic, the research on findings, the current law check and the writing
# step are not here: their context is the whole of what they work on.
CONTEXT_OPTIONAL = {CONFLICTS: 'none: classification did not finish or returned nothing'}

# How a pattern is found, which decides whether it can be left out of a prompt
# without guessing. This is the library's own `detect` field, not an inference.
#
#   absence    fires on what is NOT in the text, so it must always be sent: there
#              is no trigger to look for
#   structure  fires on how the text is arranged, which a cue string cannot test,
#              so it is always sent too
#   word       fires on particular wording, and 76 of them carry the literal
#              strings in `cues`. If none of a pattern's own trigger strings is in
#              the text, that pattern cannot fire on it. That is logic, not
#              likelihood, and the exclusion can be printed with its reason.
#   external   needs facts from outside the text
#   process    is about how the measure was made or handled, not about its words
DETECT_ALWAYS = ('absence', 'structure')
DETECT_WHEN_CUED = ('word',)

# A pattern detected by outside facts or by procedure does not belong to a step
# that reads the measure's words. It belongs to the step that can act on it.
# This is a correctness fix before it is a saving: section review was being asked
# to check things its input cannot answer.
DETECT_HOME = {'external': 'P08', 'process': 'P09'}

# Steps whose unit is a piece of the measure's text, so a cue can be matched
# against that unit. Elsewhere the unit is the whole measure and there is one
# call, where filtering would save one read and cost the caching of a prefix
# that is otherwise identical for every measure.
CUE_MATCHED_STEPS = ('P04',)

# What data each step is given, appended after the stable instructions. The
# order here is the order it appears.
DATA_FOR = {
    'P01': ('measure',),
    'P02': ('measure',),
    # Since D139 the Questions step writes findings, which point at sentences,
    # and is told whether it has research tools in this run.
    # D147: every finding step reads the classification (audit item D1) and the
    # purpose and promises (D2); adversarial and whole-bill review read the
    # Questions step's answers in a professional run (D3).
    'P03': ('classification', 'purpose', 'measure', 'research'),
    'P04': ('classification', 'purpose', 'section'),
    # The current text of the laws the measure cites or amends (D130).
    'P05': ('classification', 'purpose', 'measure', 'current_law'),
    'P06': ('classification', 'purpose', 'questions', 'measure'),
    # The whole-bill review reads the current law the measure cites (D136).
    WHOLE_BILL: ('classification', 'purpose', 'questions', 'measure', 'current_law'),
    'P07': ('context', 'measure'),
    'P08': ('context', 'measure'),
    'P09': ('measure',),
    'P10': ('context', 'measure'),
    'P11': ('context', 'register'),
    PLAIN_REVIEW: ('measure',),
    CONFLICTS: ('context', 'purpose', 'measure'),
    LAW_CHECK: ('context',),
    CONSOLIDATE: ('context',),
}

# Everything before this line is identical for every unit of a step, and for
# every measure. A provider's prompt cache keys on a prefix, so a forty section
# bill pays for the library once rather than forty times. A test asserts the
# prefix really is identical, because the saving is silent when it breaks: the
# prompt still works, it just costs forty times more.
# D147 (audit item D4): the conflicts step returns rated findings too.
FIND_STEPS = ('P02', 'P03', 'P04', 'P05', 'P06', WHOLE_BILL, CONFLICTS)

# Every step whose `findings` are findings: the pipeline's five and the plain
# review. Their findings share one id scheme, one skeptic and one set of gates.
FINDING_SOURCES = FIND_STEPS + (PLAIN_REVIEW,)

# A step whose findings point at sentences instead of quoting them (D92). Every
# one of these must be shown the numbered text it is pointing into, or it cannot
# comply: P06 was asked for sentence numbers and shown the raw measure for the
# whole of November 17, 2026, so all four of its text findings carried no
# pointer and gate 1 withheld every one (D100). `tests/test_anchoring.py` now
# fails if a prompt asks for sentences and its step is not here.
#
# The skeptic points too (roadmap substep 6.7.3): its evidence for a verdict is
# a set of sentence numbers in the measure, which the tool turns into the
# measure's own words, rather than a passage it retypes.
#
# The conflicts step points too: at the sentences that give an office its power,
# and at the sentences that establish a tie the measure's own words create.
POINTS_AT_SENTENCES = ('P02', 'P03', 'P04', 'P05', 'P06', 'P07', PLAIN_REVIEW, CONFLICTS,
                       WHOLE_BILL)

# The two registers the tool writes in, and the one it writes first. A reader
# chooses when they ask for the analysis, and only that one is written then:
# the finding steps used to write both and the writing step rewrote both again,
# and its version was discarded, so every finding was written three times and
# read once (D102). The second register is written when the analysis goes into
# the public library.
REGISTERS = ('plain', 'professional')
DEFAULT_REGISTER = 'plain'
REGISTER_MEANS = {
    'plain': 'A general reader. Short sentences, everyday words, about a seventh grade '
             'reading level. Say what the law does and who it affects.',
    'professional': 'A drafter or counsel. Precise about the provision, the actor and the '
                    'legal effect. No jargon that is only jargon.',
}

# The id a quote carries when it points into the whole measure rather than one
# section. A step that does not fan out has unit '', which is not a section
# path, so gate 1 would reject the span for naming a section that does not
# exist. `api/analyse.py` puts the measure under this key before gating.
MEASURE_UNIT = 'measure'

# How far each step may say something is absent, which is set by the text it is
# actually shown and nothing else. Section review is handed one section, so it
# can say that section supplies nothing and cannot say the measure does: it has
# not read the rest of it. The other finding steps are handed the whole measure.
# Any step may say current law supplies nothing, and gate 9 then asks for the
# search that checked it, which is the one case that needs a corpus. See D95.
ABSENCE_SCOPE_LIMIT = {
    'P02': 'in_this_measure',
    'P03': 'in_this_measure',
    'P04': 'in_this_section',
    'P05': 'in_this_measure',
    'P06': 'in_this_measure',
    'P08': 'in_this_measure',
    'P09': 'in_this_measure',
    PLAIN_REVIEW: 'in_this_measure',
    WHOLE_BILL: 'in_this_measure',
}


def absence_scope(finding):
    """How far a finding says something is absent, or None if it says nothing is.

    A step returns `absence` as a scope rather than `claims_absence` as a flag,
    because the flag ran two different claims together: that the measure in
    hand omits something, which is checked against text the tool holds, and
    that no law anywhere supplies it, which needs a search of the code (D95).

    A reply that still sends the old flag is read as the wider claim, which is
    the conservative reading: it keeps the behaviour that was there before and
    cannot turn an unchecked statement about current law into a statement about
    the bill. A scope nobody recognises is read the same way, so an unknown
    word cannot let an unchecked claim through.
    """
    scope = finding.get('absence')
    if scope in schema.ABSENCE_SCOPES:
        return scope
    if scope or finding.get('claims_absence'):
        return 'beyond_this_measure'
    return None


def absence_scope_allowed(step, scope):
    """Whether a step may claim an absence at this scope.

    Derived from DATA_FOR rather than written down twice: a step shown only a
    section may not speak for the measure. `beyond_this_measure` is always
    allowed to be claimed, because it is not checked by what the step read; it
    is checked by gate 9 asking for the search.
    """
    if scope == 'beyond_this_measure':
        return True
    if scope not in ('in_this_section', 'in_this_measure'):
        return False
    limit = ABSENCE_SCOPE_LIMIT.get(step)
    if limit is None:
        return False
    if limit == 'in_this_measure':
        return True
    return scope == 'in_this_section'


CACHE_BOUNDARY = '----- END OF STANDING INSTRUCTIONS -----'

MEASURE_TOKEN = '{{MEASURE}}'
UNIT_TOKEN = '{{UNIT}}'
KNOWLEDGE_TOKEN = '{{KNOWLEDGE}}'
CONTEXT_TOKEN = '{{CONTEXT}}'


# ------------------------------------------------ when a step cannot be run

class PromptMissing(Exception):
    """Raised when a step has no prompt file.

    Not a silent skip. A step that quietly produced nothing would look to every
    later step, and to the evaluation suite, like a step that found nothing.
    """


class ContextMissing(Exception):
    """Raised when a step needs an earlier step's output and does not have it.

    The skeptic with an empty finding list would return an empty verdict list,
    which reads downstream as a review that found nothing wrong.
    """


# ----------------------------------------- the prompt, and reading the reply

def strip_comments(text):
    """Drop the hash comment lines that explain a prompt file to a reader.

    They are provenance for whoever edits the file and have no business being
    sent to a model, where they would be instructions it did not need.
    """
    return '\n'.join(l for l in text.splitlines() if not l.startswith('#')).strip()


def load_prompt(step):
    path = os.path.join(PROMPTS_DIR, PROMPT_FILE.get(step, step + '.txt'))
    if not os.path.exists(path):
        raise PromptMissing(
            'step %s (%s) has no prompt at %s. Write it rather than letting the step '
            'return nothing.' % (step, STEP_NAMES.get(step, step), path))
    with open(path, encoding='utf-8') as handle:
        return strip_comments(handle.read())


# D141 (audit item A2): what a step is told about browsing depends on whether it is
# sent web tools in this run.
NO_BROWSING = 'You cannot browse.'
BROWSING = ('You can search the web and fetch pages. Every fact about the world that you '
            'state rests on a page you fetched.')


def house_rules(browses=False):
    with open(os.path.join(PROMPTS_DIR, RULES_FILE), encoding='utf-8') as handle:
        text = strip_comments(handle.read())
    return text.replace('{{BROWSING}}', BROWSING if browses else NO_BROWSING)


# The rating rules (D135): how to find a problem, how serious it is and what kind
# it is. Only the steps that find and rate problems, and the skeptic that judges
# their ratings, are sent them; every other step was being sent rules it never
# uses. The plain review is sent neither, by design (WITHOUT_HOUSE_RULES).
RATING_FILE = '_rating.txt'
# D141 (audit item A5): the Questions step (P03) writes rated findings since D139,
# so it is sent the rating rules too.
# D147: purpose and promises (D2) and conflicts (D4) now write rated findings.
RATING_STEPS = ('P02', 'P03', 'P04', 'P05', 'P06', 'P07', WHOLE_BILL, CONSOLIDATE, CONFLICTS)


def rating_rules():
    with open(os.path.join(PROMPTS_DIR, RATING_FILE), encoding='utf-8') as handle:
        return strip_comments(handle.read())


FENCE = re.compile(r'^\s*```[a-zA-Z]*\s*|\s*```\s*$')


def parse_reply(reply):
    """A step's reply as an object, tolerating a wrapper but not inventing one.

    Observed on real runs of EFTA: a reply that is valid JSON most of the time
    and occasionally arrives with something before the opening brace, failing at
    character 0. A markdown code fence is the usual culprit and the prompts ask
    for JSON and nothing else, so this strips a fence and, failing that, takes
    the outermost braces.

    It does not rescue a reply that has no JSON in it. A step that answered in
    prose still fails, because the alternative is reading a sentence as a result.
    """
    if not reply or not reply.strip():
        raise ValueError('the reply was empty')
    text = FENCE.sub('', reply.strip())
    try:
        return json.loads(text)
    except ValueError:
        pass
    start, end = text.find('{'), text.rfind('}')
    if start == -1 or end <= start:
        raise ValueError('the reply contains no JSON object')
    return json.loads(text[start:end + 1])


# ------------------------------- the knowledge: which patterns reach a step

def load_routing():
    with open(os.path.join(IDX, 'routing.json'), encoding='utf-8') as handle:
        return json.load(handle)


def records_for(step, routing=None):
    """The knowledge-index record ids one pipeline step reads, sorted.

    Provenance rather than payload. A finding cites the records behind the
    pattern that produced it; the prompt carries the patterns, not these.
    Sorted, because an order that varies between runs changes the prompt.
    """
    routing = routing or load_routing()
    by_stage = dict((s['stage_id'], s['record_ids']) for s in routing['stages'])
    out = set()
    for stage in READS.get(step, ()):
        out.update(by_stage.get(stage, []))
    return sorted(out)


def units_for(step, context):
    """The units a step divides into, in a fixed order, or [''] if it is one piece.

    The skeptic is one piece, or two once there are findings: the whole set,
    and the sample sent again to check the verdicts agree (roadmap substep
    6.7.4). `carry_forward` writes which.
    """
    if step == SKEPTIC_STEP:
        return list(context.get('skeptic_units') or [''])
    if step == 'P11' and context.get('writing_units'):
        return list(context['writing_units'])
    if step == CONSOLIDATE:
        # Nothing survived the skeptic, so there is nothing to consolidate.
        return [''] if (context.get('carry') or {}).get('consolidate') else []
    if step == 'P08':
        # Specific inquiry on critical findings, under deep research only
        # (D139), then the batches of facts that findings asked for or the
        # skeptic held a finding for (api/facts.py, D127).
        inquiry = sorted(str(u) for u in (context.get('critical_findings') or [])) \
            if research_of(context) == 'deep' else []
        return inquiry + sorted(context.get('fact_units') or [])
    source = FANS_OVER.get(step)
    if source is None:
        return ['']
    return sorted(str(u) for u in (context.get(source) or []))


def patterns_for(step, routing=None):
    """The library patterns routed to a step's knowledge stages, sorted by id.

    The prompt carries the patterns, not the records. A step like section review
    is routed 6,834 records, which is provenance rather than something a prompt
    can hold; what a step actually needs to do its work is the check question
    each pattern asks. The record ids stay available through `records_for`, for
    a finding to cite once it has one.
    """
    routing = routing or load_routing()
    wanted = set()
    by_stage = dict((s['stage_id'], s['pattern_ids']) for s in routing['stages'])
    for stage in READS.get(step, ()):
        wanted.update(by_stage.get(stage, []))
    with open(os.path.join(IDX, 'pattern-library.json'), encoding='utf-8') as handle:
        library = json.load(handle)['patterns']

    out = []
    for pattern in sorted(library, key=lambda p: p['id']):
        home = DETECT_HOME.get(pattern.get('detect'))
        if home:
            # It goes to the one step that can act on it, wherever its family routed it.
            if home == step:
                out.append(pattern)
            continue
        if pattern['id'] in wanted:
            out.append(pattern)
    return out


def cues_of(pattern):
    """The literal trigger strings a pattern names, or an empty list.

    Two sources. `cues` is the original pattern's own field. `cue_triggers` is
    `knowledge-index/pattern-cues.json`, written for the 37 word-detect patterns
    whose original entry recorded none, and kept separate because the 331
    originals are never edited.
    """
    out = []
    for field in ('cues', 'cue_triggers'):
        for cue in pattern.get(field) or []:
            if isinstance(cue, str) and cue.strip():
                out.append(cue.strip())
    return out


def can_fire_on(pattern, text):
    """Whether this pattern could possibly fire on this text.

    True unless the pattern says it is found by particular wording, names the
    wording, and none of it is here. Anything else is True, so a pattern is
    never left out because it looked unlikely.
    """
    if pattern.get('detect') not in DETECT_WHEN_CUED:
        return True
    if (pattern.get('not_cue_filterable') or '').strip():
        # Its trigger is a comma, or "shall", or the tense of a verb. Recorded so
        # that nobody writes triggers for it again, and sent every time.
        return True
    cues = cues_of(pattern)
    if not cues:
        return True          # it names no trigger, so it is sent every time
    lowered = (text or '').lower()
    return any(cue.lower() in lowered for cue in cues)


def split_patterns(step, text, routing=None):
    """(always sent, sent because a cue matched, left out with the reason).

    The third list is the point: every omission is explainable. Nothing here
    scores a pattern for resemblance, so there is no tail to quietly drop.
    """
    always, matched, left_out = [], [], []
    for pattern in patterns_for(step, routing):
        if step not in CUE_MATCHED_STEPS or pattern.get('detect') not in DETECT_WHEN_CUED:
            always.append(pattern)
            continue
        if not cues_of(pattern):
            always.append(pattern)
            continue
        if can_fire_on(pattern, text):
            matched.append(pattern)
        else:
            left_out.append((pattern['id'],
                             'none of its trigger words is in this text: %s'
                             % ', '.join('"%s"' % c for c in cues_of(pattern))))
    return always, matched, left_out


def _check_lines(patterns):
    lines = []
    for pattern in patterns:
        # An original check is a string; one the merge added is a dict carrying the
        # record it came from, so both shapes are read rather than assumed.
        checks = [pattern.get('check') or '']
        for added in pattern.get('added_checks') or []:
            checks.append(added.get('check', '') if isinstance(added, dict) else added)
        lines.append('%s | %s | %s' % (pattern['id'], pattern.get('name', ''),
                                       ' '.join(c.strip() for c in checks if c and c.strip())))
    return lines


def knowledge_block(step, routing=None, text=''):
    """The checks that go in the standing instructions: the always sent set."""
    always, _, _ = split_patterns(step, text, routing)
    if not always:
        return ''
    lines = ['CHECKS FROM THE PATTERN LIBRARY ROUTED TO THIS STEP.',
             'Each line is a pattern id, its name, and the question it asks of a measure.',
             'Cite the ids of the ones that produced a finding.',
             # D141 (audit item B10): the demo's sentence, restored word for word
             # (evaluation-set/runner/prompts/p2.txt line 12), leading into the list.
             'Apply every one that fits this measure whatever its subject:']
    return '\n'.join(lines + _check_lines(always))


def matched_block(step, text, routing=None):
    """The checks added for this unit because their own trigger words are in it."""
    _, matched, _ = split_patterns(step, text, routing)
    if not matched:
        return ''
    lines = ['FURTHER CHECKS, because wording they look for appears in the text below.', '']
    return '\n'.join(lines + _check_lines(matched))


def order():
    """The steps in an order where nothing runs before what it depends on.

    Deterministic: ties break on the step id, so two runs schedule identically
    whether or not anything ever runs concurrently.
    """
    done = []
    remaining = sorted(RUN_STEPS)
    while remaining:
        ready = [s for s in remaining if all(d in done for d in DEPENDS_ON.get(s, ()))]
        if not ready:
            raise ValueError('the dependency graph has a cycle among %s' % remaining)
        nxt = ready[0]
        done.append(nxt)
        remaining.remove(nxt)
    return done


def stable_prefix(step, routing=None, context=None):
    """The part of a step's prompt that is identical for every unit and every measure.

    House rules, the step's instructions, and the checks that are always sent.
    This is what a provider's prompt cache can key on, so a forty section bill
    pays for the library once rather than forty times. It ends at
    CACHE_BOUNDARY, and `tests/test_pipeline.py` asserts it really does not vary,
    because a broken prefix is silent: the prompt still works and costs forty
    times more.
    """
    browses = tools_for(step, context) is not None
    parts = [] if step in WITHOUT_HOUSE_RULES else [house_rules(browses)]
    if step in RATING_STEPS:
        parts.append(rating_rules())
    parts.append(load_prompt(step))
    checks = knowledge_block(step, routing)
    if checks:
        parts.append(checks)
    parts.append(CACHE_BOUNDARY)
    return '\n\n'.join(parts)


# ------------------------- pointing at the measure rather than quoting it
# The model never writes the measure's words, so it cannot get them wrong.
# D92 and D95.

def numbered(text):
    """A unit's text split into numbered sentences, and the sentences themselves.

    This is how a finding points at the measure instead of reproducing it.
    Project lead, November 17, 2026, on the model paraphrasing its quotes:
    "there must be something we can do structurally other than prompt and say
    'copy verbatim' which seems to fail."

    There is: if the model never writes the quote, it cannot get the quote
    wrong. It returns a sentence number and the tool takes the words from its
    own copy of the text. Gate 1 then cannot fail for a paraphrase, only for a
    number outside the range, which is arithmetic rather than judgment.

    Sentences, not lines, because `api/intake.py` joins a unit's lines into one
    string, so line numbers would address nothing. The splitter is the one in
    `api/style.py`, which knows that the period in "5 U.S.C. 552" does not end a
    sentence.

    A sentence is often coarser than the finding. Project lead, same day:
    "Won't there be some parts of the sentence that are irrelevant to the
    finding? Like it could be a single word IN the sentence, right?" So a
    finding may also send a phrase, which `locate` below narrows the span to.
    The phrase is a pointer, not the quote: if it is not found the whole
    sentence stands, and either way the words shown come from this text.
    """
    import style
    parts = [p.strip() for p in style.sentences(text or '') if p.strip()]
    shown = '\n'.join('[%d] %s' % (n, p) for n, p in enumerate(parts, 1))
    return shown, parts


def locate(text, phrase):
    """Where `phrase` sits inside `text`, as (start, end), or None.

    Forgiving on purpose. The phrase is the model's pointer at a few words
    inside a sentence it has already identified by number, so the only question
    is which words it means, not whether it typed them exactly. Case and
    spacing are ignored, and then punctuation too, because "section 552(a)"
    and "section 552 (a)" point at the same words. The span comes back as
    offsets into `text`, so the words finally shown are this text's, never the
    model's.

    Returns None when the words are not there at all. The caller then keeps the
    whole sentence rather than dropping the finding, so a bad pointer costs
    precision and never costs the user the finding.
    """
    import re
    words = [w for w in re.split(r'\s+', (phrase or '').strip()) if w]
    if not words:
        return None
    tight = re.search(r'\s+'.join(re.escape(w) for w in words), text, re.IGNORECASE)
    if tight:
        return tight.span()
    letters = re.findall(r'[A-Za-z0-9]', phrase or '')
    if not letters:
        return None
    loose = re.search(r'[^A-Za-z0-9]*'.join(re.escape(c) for c in letters),
                      text, re.IGNORECASE)
    return loose.span() if loose else None


def pointer_spans(text, numbers, phrase=''):
    """The spans of `text` a sentence pointer addresses, and how many numbers missed.

    One reading of a pointer for everything that reads one: a finding's quote
    (`analyse.anchor`), the passage the skeptic is shown, and the skeptic's own
    evidence for its verdict. Each number names a sentence of `numbered(text)`;
    a phrase, when it is found inside that sentence, narrows the span to it, and
    when it is not, the whole sentence stands (D92). A number that is not a
    whole number, or is outside the range, addresses nothing and is counted in
    the second value, so a caller can refuse a pointer that is partly wrong.
    """
    _, parts = numbered(text)
    spans, missed = [], 0
    for n in numbers or []:
        try:
            index = int(n) - 1
        except (TypeError, ValueError):
            missed += 1
            continue
        if not (0 <= index < len(parts)):
            missed += 1
            continue
        sentence = parts[index]
        at = text.find(sentence)
        if at < 0:
            missed += 1
            continue
        start, end = at, at + len(sentence)
        if phrase:
            inside = locate(sentence, phrase)
            if inside:
                start, end = at + inside[0], at + inside[1]
        spans.append((start, end))
    return spans, missed


# D147 (audit item D1): the demo's rule, word for word from
# evaluation-set/runner/prompts/p2.txt. The project lead: "Yes make D1 the demo's rule".
NO_FORCE_RULE = ('If the measure has no force of law, do not flag loopholes; return notices '
                 'explaining the gap between stated goals and legal effect, with no amendments.')
# D147 (audit item D2): the demo's sentence, word for word (p1.txt and P02.txt).
PURPOSE_RULE = 'Measure against the purpose the sponsors actually state, never one you attribute to them.'


def data_section(step, context, unit=''):
    """The variable tail: what this unit is actually about."""
    parts = []
    for want in DATA_FOR.get(step, ()):
        if want == 'section':
            # No unit is the whole measure, read closely in one call (D136).
            text = (context.get('sections') or {}).get(unit, '') if unit \
                else context.get('measure') or ''
            shown, _ = numbered(text)
            parts.append('%s, one numbered sentence per line:\n%s'
                         % ('SECTION %s' % unit if unit else 'THE WHOLE MEASURE', shown))
        elif want == 'classification':
            # D147 (audit item D1): the demo's rule, word for word (p2.txt).
            carried = (context.get('carry') or {}).get('classification')
            parts.append('CLASSIFICATION: %s\n%s' % (
                json.dumps(carried, ensure_ascii=False, sort_keys=True) if carried
                else 'none: classification did not finish', NO_FORCE_RULE))
        elif want == 'purpose':
            # D147 (audit item D2): what the sponsors state, and each promise's verdict.
            carried = (context.get('carry') or {}).get('purpose')
            parts.append('PURPOSE AND PROMISES: %s\n%s' % (
                json.dumps(carried, ensure_ascii=False, sort_keys=True) if carried
                else 'none: purpose and promises did not finish', PURPOSE_RULE))
        elif want == 'questions':
            # D147 (audit item D3): the Questions step's answers, professional runs only.
            if context.get('register') == 'professional':
                carried = (context.get('carry') or {}).get('questions')
                parts.append('YOUR EARLIER QUESTIONS AND ANSWERS: %s' % (
                    json.dumps(carried, ensure_ascii=False, sort_keys=True) if carried
                    else 'none: the Questions step did not finish'))
        elif want == 'research':
            if tools_for(step, context):
                parts.append('RESEARCH: deep. You have web_search and web_fetch for this. '
                             'Learn how the industry or system this measure acts on works, '
                             'and what happened under the closest earlier laws, before you '
                             'write.')
            else:
                parts.append('RESEARCH: quick. You have no tools for this. Answer from the '
                             'text and well established general knowledge.')
        elif want == 'register':
            parts.append('WRITE IN THIS REGISTER: %s\n%s'
                         % (context.get('register') or DEFAULT_REGISTER,
                            REGISTER_MEANS.get(context.get('register')
                                               or DEFAULT_REGISTER, '')))
        elif want == 'measure':
            text = context.get('measure') or ''
            if step in POINTS_AT_SENTENCES:
                shown, _ = numbered(text)
                parts.append('MEASURE, one numbered sentence per line:\n%s' % shown)
            else:
                parts.append('MEASURE:\n%s' % text)
        elif want == 'current_law':
            # The sections the measure cites or amends, from the current-law
            # corpus (D130). Never missing: with no corpus or no citation the
            # block says so, and the step is told not to assume.
            import law_check
            parts.append(law_check.current_law_block(context))
        elif want == 'context':
            key = CONTEXT_FOR.get(step)
            carried = (context.get('carry') or {}).get(key)
            if step == SKEPTIC_STEP and unit == SKEPTIC_REPEAT:
                # The repeat is labelled exactly like the first pass, so the
                # skeptic cannot tell it is being checked. (Unbatched form.)
                carried = (context.get('carry') or {}).get(REPEAT_KEY)
            elif unit and isinstance(carried, dict):
                carried = carried.get(unit)
            if not carried and step in CONTEXT_OPTIONAL:
                parts.append('%s: %s' % (key.replace('_', ' ').upper(),
                                         CONTEXT_OPTIONAL[step]))
                continue
            if not carried:
                raise ContextMissing(
                    'step %s (%s) needs %r from an earlier step and has none. Running it '
                    'on nothing would return an empty result that reads downstream as a '
                    'step that found nothing wrong.'
                    % (step, STEP_NAMES.get(step, step), key))
            parts.append('%s:\n%s' % (key.replace('_', ' ').upper(),
                                       json.dumps(carried, ensure_ascii=False, indent=1,
                                                  sort_keys=True)))
    return '\n\n'.join(parts)


def unit_text(step, context, unit=''):
    """The text a cue is matched against for this unit."""
    if step in CUE_MATCHED_STEPS and FANS_OVER.get(step) == 'sections' and unit:
        return (context.get('sections') or {}).get(unit, '')
    return context.get('measure') or ''


def prompt_for(step, context, unit='', routing=None):
    """The exact text sent for one unit of one step.

    Stable instructions first, then the checks this unit's own wording brought
    in, then the text. The order is the whole point: everything before
    CACHE_BOUNDARY is the same for every unit, so it is paid for once.
    """
    parts = [stable_prefix(step, routing, context)]
    further = matched_block(step, unit_text(step, context, unit), routing)
    if further:
        parts.append(further)
    parts.append(data_section(step, context, unit))
    return '\n\n'.join(parts)


def omissions(step, context, unit='', routing=None):
    """Which checks were not sent for this unit, and why. Every one explainable."""
    _, _, left_out = split_patterns(step, unit_text(step, context, unit), routing)
    return left_out


# ------------------------------------------------------------- the runner
# One wave of independent steps at a time, through one bounded pool. D93.

def run_unit(step, unit, context, the_model, routing=None, done_units=()):
    """One model call: one step on one unit. Never raises.

    Pulled out of `run_step` so that `run` can hand it to a thread pool. It
    touches nothing shared except the model, so two of these may run at once
    (D93).

    Every way it can fail comes back as a result with a status and a reason,
    because the caller needs the whole picture of what is missing rather than
    the first thing that was.
    """
    if unit in done_units:
        return {'step': step, 'unit': unit, 'status': 'already_done'}
    if step == LAW_CHECK:
        # A judge and a separate checker against the official text (D127).
        import law_check
        return law_check.run_unit(unit, context, the_model, routing)
    if step == 'P10' and context.get('corpus') is not None:
        # Substep 6.10: with a corpus, the current law check searches it, and
        # one claim is a search between up to three calls (api/current_law.py).
        import current_law
        return current_law.run_unit(unit, context, the_model, routing)
    try:
        if step == 'P08' and str(unit).startswith('facts-'):
            import facts
            prompt = facts.prompt_for(context, unit)
        else:
            prompt = prompt_for(step, context, unit, routing)
    except PromptMissing as missing:
        return {'step': step, 'unit': unit, 'status': 'no_prompt', 'problem': str(missing)}
    except ContextMissing as missing:
        return {'step': step, 'unit': unit, 'status': 'no_context', 'problem': str(missing)}
    request = model_mod.Request(step, unit, MODEL_FOR[step], prompt,
                                tools=tools_for(step, context))
    try:
        reply = the_model.complete(request)
    except model_mod.ModelUnavailable as unavailable:
        return {'step': step, 'unit': unit, 'status': 'no_reply',
                'problem': str(unavailable)}
    # What the step looked up travels with its result, so the gates can check
    # every source it names against what was really returned and read. A step
    # sent no tools records nothing here, whatever its reply carries.
    research = model_mod.research_of(reply) if request.tools else None
    try:
        parsed = parse_reply(reply)
    except ValueError as problem:
        out = {'step': step, 'unit': unit, 'status': 'unparsed_reply',
               'problem': str(problem)}
        if research is not None:
            out['research'] = research
        return out
    out = {'step': step, 'unit': unit, 'status': 'complete', 'output': parsed}
    if request.tools:
        out['research'] = research or {'searches': [], 'fetches': [],
                                       'counts': {'web_search_requests': 0,
                                                  'web_fetch_requests': 0}}
    return out


def run_step(step, context, the_model, routing=None, done_units=()):
    """Run one step, unit by unit, skipping units already checkpointed.

    Returns a list of results in unit order, which is the deterministic join
    docs/analysis-pipeline.md requires: whether or not the units ever run
    concurrently, what the next step sees is sorted the same way every time.
    """
    return [run_unit(step, unit, context, the_model, routing, done_units)
            for unit in units_for(step, context)]


DEFAULT_CONCURRENCY = 32

# The steps whose first unit goes alone, to fill the prompt cache for the rest
# (D100, D131). Only section review since D132; see `run`.
WARM_FIRST = ('P04',)

# Steps that start as soon as the first step they depend on has finished, and
# take on more units as each further one finishes, instead of waiting for all
# of them (D137). The skeptic reviews each lens's findings the moment that lens
# returns: on the second real run every lens but one had finished minutes before
# the skeptic began. It finishes only when every step it depends on has finished
# and every unit it took on has returned, so nothing after it sees a partial
# review. Its batches are drawn per lens (`skeptic_plan`), so a unit means the
# same findings however many lenses have returned.
STREAMING = ('P07',)


def concurrency():
    """How many model calls may be in flight at once.

    Thirty-two by default (D125). The number is a rate limit question rather
    than a correctness one: the steps that may run together are decided by
    DEPENDS_ON, and this only decides how many of them wait. Thirty-two lets
    every call of a short bill's busiest wave go out together, and is set from
    the account's measured limits (13,000 requests, 10 million input and 2
    million output tokens a minute on November 19, 2026), with room left for
    several runs at once. Override with LRT_CONCURRENCY when a key's limits
    are tighter or looser.
    """
    try:
        want = int(os.environ.get('LRT_CONCURRENCY', '') or 0)
    except ValueError:
        want = 0
    return max(1, want or DEFAULT_CONCURRENCY)


# ------------------------ what finished steps hand to the ones that follow

def findings_from(report):
    """Every finding the finding steps produced, each with an id to address it.

    The id is step/unit/position, so it says where the finding came from and
    stays the same on a rerun. The skeptic step quotes these ids back, and the
    steps after it fan out over them.
    """
    out = []
    for entry in report:
        if entry['step'] not in FINDING_SOURCES:
            continue
        for result in entry.get('results') or []:
            if result.get('status') != 'complete':
                continue
            findings = (result.get('output') or {}).get('findings') or []
            for position, finding in enumerate(findings, 1):
                if not isinstance(finding, dict):
                    continue
                item = dict(finding)
                item['id'] = '%s/%s/%d' % (entry['step'],
                                           result.get('unit') or 'measure', position)
                item['step'] = entry['step']
                item['unit'] = result.get('unit') or ''
                out.append(item)
    return sorted(out, key=lambda f: f['id'])


# ------------------------------------------------------- the skeptic review
# Roadmap substep 6.7. A model asked to review tends to agree, so the step is
# built to resist that, in four ways the roadmap names (6.7.1 to 6.7.4; the
# fifth, the test on planted findings, belongs to the evaluation project, D106):
#
#   blind      it sees the finding's claim, the passage it rests on and the
#              measure, and nothing about who wrote it, how sure they were or
#              how they argued it. Ids are opaque labels, so even the step a
#              finding came from, or that the plain review found it, is hidden.
#   against    it must argue the strongest case that the finding is wrong
#              before it gives a verdict, and a verdict without that case is
#              not accepted.
#   evidence   a confirm must point at the sentences that make the finding
#              true; a drop or a downgrade at the sentences that make it false
#              or less serious, or name the fact it needs and the measure does
#              not supply. The pointer is checked against the tool's own copy
#              of the measure, so the words are the measure's, verbatim.
#   shuffled   the findings go in an order drawn from a seed recorded with the
#              run, and a sample goes a second time, in another order, to see
#              whether the verdicts agree.
#
# A verdict that is not accepted counts as no verdict, which is what silence
# already was: the finding is kept as written, because a reply that broke the
# rules is not evidence about the finding (see `after_the_skeptic`). A sampled
# finding whose two accepted verdicts disagree is treated the same way, for the
# same reason: a verdict the reviewer does not reproduce is not a knockdown.

SKEPTIC_STEP = 'P07'
# 'raised' since D134: the skeptic could lower a rating and not raise one, so a
# finding its step underrated stayed underrated. Project lead, November 19,
# 2026, on a protection for survivors that the Attorney General "may" give,
# rated important and labelled good to know: "this is in fact an extremely
# egregious oversight". Raising needs the same evidence as lowering.
# D139 adds two. "outside_scope": accurate, but about something the measure
# deliberately does not reach, so it goes to the bigger picture instead of
# being dropped. "held": it stands or falls on a fact about the world the
# measure does not give, so research decides it instead of the skeptic.
SKEPTIC_VERDICTS = ('confirmed', 'downgraded', 'dropped', 'raised', 'outside_scope', 'held')

# The units of the skeptic step: the whole set, then the repeated sample.
SKEPTIC_REPEAT = 'repeat'
SKEPTIC_PASSES = ('', SKEPTIC_REPEAT)
REPEAT_KEY = 'findings_repeat'

# At most this many findings in one skeptic call. On the first real run of the
# Epstein Files Transparency Act, November 19, 2026, the skeptic was sent all 93
# findings in one call, spent its whole 16,000 token budget thinking, wrote no
# verdict, and so challenged nothing: 90 findings were shown. Batches keep every
# call small enough to answer. Each batch is a unit, `pass-01`, `pass-02` and so
# on, and the repeated sample is batched the same way as `repeat-01` and on.
# Twelve until D132: the batches run together, so the skeptic takes as long as
# its slowest batch, and a call's time grows with what it writes. Six halves
# that, for the cost of sending the measure in twice as many calls.
SKEPTIC_BATCH = 6
FIRST_PASS = 'pass'


def skeptic_units(plan):
    """The skeptic's units and what each is sent: [(unit, [finding ids])], in order.

    One run of batches per finding step (D137), named for it, so a unit means the
    same findings however many other lenses have returned: `pass-P04-01`, and
    `repeat-P04-01` for the sample sent twice. The unit name never reaches the
    model, which sees only the opaque labels.
    """
    out = []
    groups = plan.get('groups')
    if groups is None:
        groups = [('', plan['order'], plan['repeat'])]
    for step, first, again in groups:
        tag = ('%s-' % step) if step else ''
        for prefix, ids in ((FIRST_PASS, first), (SKEPTIC_REPEAT, again)):
            for n, at in enumerate(range(0, len(ids), SKEPTIC_BATCH), 1):
                out.append(('%s-%s%02d' % (prefix, tag, n), ids[at:at + SKEPTIC_BATCH]))
    return out


# At most this many findings in one writing call (D131). On the second real run
# of the Epstein Files Act, November 19, 2026, the writing step was sent all 70
# shown findings in one call, spent its whole output allowance thinking and
# wrote nothing, so no finding had any text: the failure the skeptic had on the
# first run (D124), in the next step. Batches run at the same time.
WRITING_BATCH = 10
WRITING_PREFIX = 'write-'


def consolidation(report):
    """PK's groups, each {rank, keep, merge, why}. [] when it has not run."""
    entry = next((e for e in report if e.get('step') == CONSOLIDATE), None)
    out = []
    for result in (entry or {}).get('results') or []:
        if result.get('status') != 'complete':
            continue
        for group in (result.get('output') or {}).get('groups') or []:
            if isinstance(group, dict) and group.get('keep'):
                out.append({'rank': group.get('rank') if isinstance(group.get('rank'), int)
                            else None,
                            'keep': str(group['keep']),
                            'merge': [str(m) for m in group.get('merge') or []
                                      if str(m) != str(group['keep'])],
                            'why': str(group.get('why') or '')})
    return out


def merged_away(report):
    """The ids consolidation merged into another finding."""
    return [m for g in consolidation(report) for m in g['merge']]


def writing_units(items):
    """{unit: [items]} for the writing step: WRITING_BATCH findings to a call, in order."""
    return dict(('%s%02d' % (WRITING_PREFIX, n // WRITING_BATCH + 1),
                 items[n:n + WRITING_BATCH]) for n in range(0, len(items), WRITING_BATCH))


def pass_of(unit):
    """Which pass a skeptic unit belongs to: '' for the first, 'repeat' for the sample."""
    unit = unit or ''
    if unit == SKEPTIC_REPEAT or unit.startswith(SKEPTIC_REPEAT + '-'):
        return SKEPTIC_REPEAT
    return ''

# The share of the findings sent a second time, rounded up, and never fewer
# than one. A fifth: enough to see whether the reviewer repeats itself on every
# run, at a fifth of the skeptic's cost again. Claude's choice, November 18,
# 2026; the roadmap names no size.
SKEPTIC_REPEAT_SHARE = 0.2

# What the skeptic is shown of a finding's own fields. The claim and how the
# writer classed it, which the skeptic may lower. Not the title, which is the
# writer's headline wording of the same claim; not the confidence, the index
# records, who gains or the absence scope, which are the writer's reasoning;
# and not a register, which was never its business (D102). The finding's id,
# section and passage are added by `for_the_skeptic`, the id as an opaque label.
FOR_THE_SKEPTIC = ('substance', 'kind', 'severity', 'level', 'harm')


def new_seed():
    """A fresh seed for the skeptic's order, recorded with the run that uses it."""
    return random.SystemRandom().randrange(1, 2 ** 31)


def skeptic_plan(findings, seed):
    """The order the findings are sent in, their labels, and the repeated sample.

    Everything is drawn from `seed`, so a run can be reproduced from its record
    and two runs with different seeds send different orders.

    Drawn per finding step since D137, so the skeptic can start on one lens's
    findings while others are still finding (`STREAMING`): a lens that returns
    later never changes the order, labels or sample already sent for one that
    returned earlier. Within a lens the order is shuffled and a share is sent
    twice, in an order of its own, as before. A label is `F` and six characters
    drawn from the seed and the finding's id, so it is stable however many
    findings arrive and still says nothing about where a finding came from.
    """
    by_step = {}
    for f in findings:
        by_step.setdefault(f.get('step') or '', []).append(f['id'])
    order, repeat, labels, groups = [], [], {}, []
    for step in sorted(by_step):
        ids = sorted(by_step[step])
        rng = random.Random('%s/%s' % (seed, step))
        mine = list(ids)
        rng.shuffle(mine)
        size = min(len(ids), max(1, int(math.ceil(len(ids) * SKEPTIC_REPEAT_SHARE))))
        again = rng.sample(ids, size)
        as_first = [fid for fid in mine if fid in set(again)]
        if len(again) > 1 and again == as_first:
            again = again[1:] + again[:1]
        order.extend(mine)
        repeat.extend(again)
        groups.append((step, mine, again))
        for fid in ids:
            labels[fid] = 'F' + hashlib.sha256(('%s/%s' % (seed, fid)).encode('utf-8')) \
                .hexdigest()[:6]
    return {'seed': seed, 'order': order, 'labels': labels, 'repeat': repeat,
            'groups': groups}


def passage_of(finding, context):
    """The words of the measure a finding rests on, from the tool's own copy."""
    unit = finding.get('unit') or ''
    if unit:
        text = (context.get('sections') or {}).get(unit, '')
    else:
        text = context.get('measure') or ''
    spans, _ = pointer_spans(text, finding.get('sentences') or [],
                             finding.get('phrase') or '')
    if spans:
        return ' ... '.join(text[a:b] for a, b in spans)
    quote = finding.get('quote') or ''
    return quote if quote and quote in text else ''


def for_the_skeptic(finding, label, context):
    """One finding as the skeptic sees it: the claim, the place, the passage."""
    item = {'id': label,
            'section': finding.get('unit') or 'the whole measure',
            'substance': finding.get('substance') or finding.get('title') or ''}
    for key in FOR_THE_SKEPTIC[1:]:
        if finding.get(key):
            item[key] = finding[key]
    passage = passage_of(finding, context)
    if passage:
        item['passage'] = passage
    return item


def _severity_rank(severity):
    try:
        return schema.SEVERITIES.index(severity)
    except ValueError:
        return None


def judge(verdict, finding, measure):
    """Whether one verdict is accepted, and what it rests on.

    Returns the verdict as the tool reads it. `accepted` is False, with the
    reason in `why_not`, when the verdict breaks a rule of substep 6.7: no case
    against the finding, no evidence, evidence that points at nothing in the
    measure, or a downgrade that does not lower anything. The passage is cut
    from `measure`, so it is the measure's words exactly.
    """
    word = verdict.get('verdict')
    out = {'verdict': word, 'severity': None, 'accepted': False, 'why_not': '',
           'passage': [], 'missing': '',
           # The skeptic's own reasons, kept for whoever reviews what it set
           # aside (D134). Not shown to a reader as fact: nothing checks them.
           'case_against': str(verdict.get('case_against') or '').strip(),
           'why': str(verdict.get('why') or '').strip()}
    if word not in SKEPTIC_VERDICTS:
        out['why_not'] = 'the verdict is not one of %s' % ', '.join(SKEPTIC_VERDICTS)
        return out
    against = verdict.get('case_against')
    if not isinstance(against, str) or not against.strip():
        out['why_not'] = 'no case against the finding was argued before the verdict'
        return out
    numbers = verdict.get('sentences')
    if not isinstance(numbers, list):
        numbers = []
    spans, missed = pointer_spans(measure, numbers, verdict.get('phrase') or '')
    pointed = bool(spans) and not missed
    missing = verdict.get('missing')
    missing = missing.strip() if isinstance(missing, str) else ''
    if numbers and not pointed:
        out['why_not'] = 'the sentences it points at are not all in the measure'
        return out
    if word in ('confirmed', 'raised') and not pointed:
        out['why_not'] = ('a %s points at no sentence that makes the finding true'
                          % ('confirm' if word == 'confirmed' else 'raise'))
        return out
    # Since D139 a drop or a downgrade rests on the measure's words only. One
    # that rested on a fact the measure does not give is now a hold, which
    # research decides: the skeptic reads the text alone, so it cannot know
    # the fact either way.
    if word in ('dropped', 'downgraded') and not pointed:
        out['why_not'] = ('a %s points at no sentence that makes the finding false or '
                          'less serious; a finding that turns on an outside fact is held'
                          % ('drop' if word == 'dropped' else 'downgrade'))
        return out
    if word == 'outside_scope' and not pointed:
        out['why_not'] = 'outside the scope points at no sentence that sets the scope'
        return out
    if word == 'held' and not missing:
        out['why_not'] = 'a hold names no fact for research to settle'
        return out
    if word == 'downgraded':
        lower = verdict.get('severity')
        now = _severity_rank(finding.get('severity'))
        then = _severity_rank(lower)
        if then is None or (now is not None and then <= now):
            out['why_not'] = 'a downgrade names no severity lower than the one it has'
            return out
        # D143 (audit item C2): one level at a time, as the demo's skeptic did.
        if now is not None and then > now + 1:
            lower = schema.SEVERITIES[now + 1]
        out['severity'] = lower
    if word == 'raised':
        higher = verdict.get('severity')
        now = _severity_rank(finding.get('severity'))
        then = _severity_rank(higher)
        if then is None or (now is not None and then >= now):
            out['why_not'] = 'a raise names no severity higher than the one it has'
            return out
        out['severity'] = higher
    out['accepted'] = True
    out['passage'] = [measure[a:b] for a, b in spans]
    out['missing'] = missing
    return out


def _same(one, two):
    return (one['verdict'] == two['verdict']
            and (one['verdict'] not in ('downgraded', 'raised')
                 or one['severity'] == two['severity']))


def skeptic_review(findings, report, context):
    """What the skeptic decided about each finding, and how far to trust it.

    Returns:

        seed, order, repeat   the plan the run used (`skeptic_plan`)
        by_finding            {finding id: outcome}, where outcome carries
                              `verdict` and `severity` (None when there is no
                              accepted verdict), `accepted`, `not_accepted` (the
                              reason, when a verdict came back and was refused),
                              `agreement` (for a sampled finding: agreed,
                              disagreed or unpaired) and `passage`
        agreement             {sampled, compared, agreed, disagreed, unpaired,
                              rate}: the repeat check, for the record
        not_accepted          {finding id: reason}
        unknown_ids           labels the skeptic returned that name no finding

    The first pass is the verdict of record. The repeat only checks it: a
    finding whose first-pass verdict was refused is not rescued by the repeat,
    and one whose two accepted verdicts differ keeps no verdict at all.
    """
    plan = context.get('skeptic_plan') or skeptic_plan(
        findings, context.get('skeptic_seed') or 0)
    by_label = dict((label, fid) for fid, label in plan['labels'].items())
    by_id = dict((f['id'], f) for f in findings)
    measure = context.get('measure') or ''

    passes = dict((unit, {}) for unit in SKEPTIC_PASSES)
    unknown = []
    for entry in report:
        if entry['step'] != SKEPTIC_STEP:
            continue
        for result in entry.get('results') or []:
            if result.get('status') != 'complete':
                continue
            seen = passes.setdefault(pass_of(result.get('unit')), {})
            for verdict in (result.get('output') or {}).get('verdicts') or []:
                if not isinstance(verdict, dict) or not verdict.get('id'):
                    continue
                fid = by_label.get(str(verdict['id']), str(verdict['id']))
                if fid not in by_id:
                    unknown.append(str(verdict['id']))
                    continue
                if fid not in seen:                 # the first answer stands
                    seen[fid] = judge(verdict, by_id[fid], measure)

    sampled = set(plan['repeat'])
    by_finding, not_accepted = {}, {}
    agreed, disagreed, unpaired = [], [], []
    for fid in sorted(by_id):
        first = passes[''].get(fid)
        outcome = {'verdict': None, 'severity': None, 'accepted': False,
                   'not_accepted': '', 'agreement': None, 'passage': [],
                   'missing': ''}
        if first is not None:
            if first['accepted']:
                outcome.update(verdict=first['verdict'], severity=first['severity'],
                               accepted=True, passage=first['passage'],
                               missing=first['missing'],
                               case_against=first['case_against'], why=first['why'])
            else:
                outcome['not_accepted'] = first['why_not']
        if fid in sampled:
            second = passes[SKEPTIC_REPEAT].get(fid)
            if first and second and first['accepted'] and second['accepted']:
                if _same(first, second):
                    outcome['agreement'] = 'agreed'
                    agreed.append(fid)
                else:
                    outcome['agreement'] = 'disagreed'
                    disagreed.append(fid)
                    outcome.update(verdict=None, severity=None, accepted=False,
                                   not_accepted='the verdict was not repeated when the '
                                                'finding was sent a second time')
            else:
                outcome['agreement'] = 'unpaired'
                unpaired.append(fid)
        if outcome['not_accepted']:
            not_accepted[fid] = outcome['not_accepted']
        by_finding[fid] = outcome

    compared = len(agreed) + len(disagreed)
    return {'seed': plan['seed'], 'order': list(plan['order']),
            'repeat': list(plan['repeat']), 'by_finding': by_finding,
            'agreement': {'sampled': len(plan['repeat']), 'compared': compared,
                          'agreed': len(agreed), 'disagreed': disagreed,
                          'unpaired': unpaired,
                          'rate': (float(len(agreed)) / compared) if compared else None},
            'not_accepted': not_accepted, 'unknown_ids': sorted(set(unknown))}


def after_the_skeptic(findings, report, context=None):
    """The findings that survived P07, with any severity it lowered.

    A finding with no accepted verdict is kept as written. The skeptic's job is
    to knock findings down on the measure's words, and silence is not a
    knockdown: dropping those would lose work for a reply that came back short
    rather than for anything about the finding. A verdict refused under substep
    6.7 (no case against, no evidence, evidence that points at nothing) and a
    verdict the skeptic did not repeat on the sampled second pass count as no
    verdict, for the same reason. `skeptic_review` records which is which.
    """
    review = skeptic_review(findings, report, context or {})
    kept = []
    for finding in findings:
        outcome = review['by_finding'].get(finding['id']) or {}
        if outcome.get('verdict') in ('dropped', 'outside_scope'):
            # Outside the scope goes to the bigger picture (`scope_rows`).
            continue
        if outcome.get('verdict') == 'held':
            # Kept until research settles the fact it turns on (D139), which
            # is asked for as one of the facts the finding needs.
            asked = list(finding.get('facts_needed') or [])
            if isinstance(finding.get('facts_needed'), str):
                asked = [finding['facts_needed']]
            if outcome['missing'] not in asked:
                asked.append(outcome['missing'])
            finding = dict(finding, facts_needed=asked, held_for=outcome['missing'])
        if outcome.get('verdict') == 'downgraded':
            finding = dict(finding, severity=outcome['severity'])
            finding['downgraded_by_skeptic'] = True
        if outcome.get('verdict') == 'raised':
            finding = dict(finding, severity=outcome['severity'])
            finding['raised_by_skeptic'] = True
        kept.append(finding)
    return kept


SCOPE_PREFIX = 'P07/scope/'


def scope_rows(findings, report, context=None):
    """[(unit, row)]: findings the skeptic put outside the measure's scope (D139).

    Each becomes a bigger-picture row marked untouched, so the reader still
    sees what the measure leaves out, and the search of current law checks
    whether any law reaches it. Until D139 such a finding was dropped.
    """
    if not findings or not any(e['step'] == SKEPTIC_STEP and e.get('results')
                               for e in report):
        return []
    review = skeptic_review(findings, report, context or {})
    out = []
    for finding in findings:
        if (review['by_finding'].get(finding['id']) or {}).get('verdict') != 'outside_scope':
            continue
        out.append(('%s%d' % (SCOPE_PREFIX, len(out) + 1),
                    {'part': str(finding.get('title') or '').strip(),
                     'note': str(finding.get('substance') or '').strip(),
                     'reach': 'untouched', 'from_finding': finding['id']}))
    return out


def held_open(survived, report):
    """Ids of held findings research did not bear out, once research has run (D139)."""
    if not any(e['step'] == 'P08' and e.get('results') for e in report):
        return set()
    import facts
    outcome = facts.held_outcomes(survived, report)
    return set(fid for fid, word in outcome.items() if word != 'supported')


def carry_forward(context, report):
    """Put what finished steps produced where the later steps read it.

    A later step does not read the report. It reads `context['carry'][key]` for
    the material it works on, named by CONTEXT_FOR, and fans out over
    `context[source]`, named by FANS_OVER. Nothing filled either, so on the
    live run of the Granite Act `units_for` returned no units for P08 and P10
    and both steps ran zero times, recording nothing and raising nothing
    (D93). Those are consequence tracing and the current law check, which is
    the step that keeps the tool's statements of law honest, so their silence
    was the most expensive silence in the pipeline.

    Only what a step is meant to see is carried. The skeptic gets each finding
    as `for_the_skeptic` builds it, in the order `skeptic_plan` draws from the
    run's seed, which is recorded in `context['skeptic_seed']` (a fresh one is
    drawn if the caller set none).

    A key is written only when there is something to write, so a caller that
    seeded the context keeps what it seeded and a run that genuinely found
    nothing leaves the key absent, which `run_unit` records as `no_context`
    rather than running a step on nothing.
    """
    carry = dict(context.get('carry') or {})
    # Classification's reply, for the conflicts step (D121) and, since D147, every
    # finding step; purpose and promises (D147, D2); the Questions step's questions
    # and answers (D147, D3).
    for entry in report:
        if entry['step'] not in ('P01', 'P02', 'P03'):
            continue
        for result in entry.get('results') or []:
            if result.get('status') == 'complete' and \
                    isinstance(result.get('output'), dict):
                output = result['output']
                if entry['step'] == 'P01':
                    carry['classification'] = output
                elif entry['step'] == 'P02':
                    carry['purpose'] = dict((k, output[k]) for k in
                                            ('stated', 'marketed', 'ladder', 'promises')
                                            if k in output)
                elif output.get('questions'):
                    carry['questions'] = output['questions']
    findings = findings_from(report)
    if findings:
        if not context.get('skeptic_seed'):
            context['skeptic_seed'] = new_seed()
        plan = skeptic_plan(findings, context['skeptic_seed'])
        context['skeptic_plan'] = plan
        by_id = dict((f['id'], f) for f in findings)
        # One batch per unit (SKEPTIC_BATCH), both passes labelled alike.
        batches = skeptic_units(plan)
        carry['findings'] = dict(
            (unit, [for_the_skeptic(by_id[fid], plan['labels'][fid], context) for fid in ids])
            for unit, ids in batches)
        context['skeptic_units'] = [unit for unit, _ in batches]

    if any(e['step'] == SKEPTIC_STEP and (e.get('results') or []) for e in report):
        survived = after_the_skeptic(findings, report, context)
        # What the skeptic put outside the scope, for the bigger picture (D139).
        context['scope_rows'] = scope_rows(findings, report, context)
        critical = dict((f['id'], f) for f in survived
                        if f.get('severity') == 'critical')
        # Every finding that says current law supplies nothing, whichever way it
        # says so. This read the old flag only, so a finding that sent the scope
        # D95 asks for, `absence: beyond_this_measure`, never reached P10 and was
        # withheld by gate 9 unsearched. Found and fixed November 18, 2026.
        absence = dict((f['id'], f) for f in survived
                       if absence_scope(f) == 'beyond_this_measure')
        if critical:
            carry['critical_findings'] = critical
            context['critical_findings'] = sorted(critical)
        # Facts the finding steps said they need and could not state from the
        # text, researched in batches by P08 (api/facts.py, D127).
        import facts
        asked = facts.batches(survived)
        if asked:
            carry[facts.CARRY_KEY] = asked
            context[facts.UNITS_KEY] = sorted(asked)
        # Statements of law, in findings and in research answers (D127).
        import law_check
        law = law_check.claims_for(survived, report)
        if law:
            carry['law_claims'] = law
            context['law_claims'] = sorted(law)
        # And the same kind of claim where specific inquiry or the bigger
        # picture makes it (substep 6.10.1, D130): an answer that says no law
        # anywhere supplies something, and a bigger-picture row whose reach is
        # partly or untouched. Both exist once P08 and P09 have run, which P10
        # waits for.
        import current_law
        absence.update(current_law.other_absence_claims(report, context.get('scope_rows')))
        if absence:
            carry['absence_claims'] = absence
            context['absence_claims'] = sorted(absence)
        # A held finding research did not bear out goes no further (D139).
        unsettled = held_open(survived, report)
        if unsettled:
            survived = [f for f in survived if f['id'] not in unsettled]
        if survived:
            # What consolidation reads (D137): every surviving finding, from
            # every lens, as the tool states it.
            carry['consolidate'] = [dict((k, f.get(k)) for k in
                                         ('id', 'step', 'title', 'substance', 'harm', 'kind',
                                          'severity', 'rank') if f.get(k) is not None)
                                    for f in survived]
            carry['written_input'] = [dict((k, f.get(k)) for k in
                                           ('id', 'title', 'substance', 'harm') if f.get(k))
                                      for f in survived]
            if any(e['step'] == 'P10' for e in report):
                # A claim the search of current law displaced is not written,
                # and one it partly covered is written from its rewrite, so
                # the correction lands before the reader sees it (6.10.1).
                import current_law
                carry['written_input'] = current_law.revise_written_input(
                    carry['written_input'], report)
            if any(e['step'] == LAW_CHECK for e in report):
                # A finding written from the checked statements of law, and
                # none the checked law shows to be wrong (D127).
                carry['written_input'] = law_check.revise_written_input(
                    carry['written_input'], report)
            if any(e['step'] == 'P08' for e in report):
                # The researched facts a finding asked for, those that pass
                # gate 3 already, for the writer to make it specific (D127).
                carry['written_input'] = facts.add_to_written_input(
                    carry['written_input'], report)
            if any(e['step'] == CONSOLIDATE for e in report):
                # Each problem written once: a finding consolidation merged
                # into another is not written (D137).
                gone = set(merged_away(report))
                carry['written_input'] = [i for i in carry['written_input']
                                          if i.get('id') not in gone]
            # In batches, each a unit of its own (D131).
            batches = writing_units(carry['written_input'])
            carry['written_input'] = batches
            context['writing_units'] = sorted(batches)
            context['survived'] = survived

    context['carry'] = carry
    return context


def run(context, the_model, routing=None, done=(), workers=None, on_event=None,
        on_unit=None):
    """Run the whole pipeline, a wave of independent steps at a time.

    A wave is every remaining step whose dependencies have all finished. Every
    unit of every step in the wave goes to one bounded thread pool, so the five
    branches after classification run together and a forty section bill's
    section review runs forty units at once rather than one after another.
    Project lead, November 17, 2026, on a live run of one short bill: "analyzing
    the Granite Act took 8 minutes? It's a very short bill. That's WAY too
    long." The calls were the whole of that time and all but six of them were
    waiting on each other for no reason (D93).

    The report is still built in `order()`, and each step's results still come
    back in unit order, so what a later step sees does not depend on which call
    finished first. `done` is a set of (step, unit) pairs already checkpointed,
    so a resumed run repeats nothing.

    The plain review (M1 step 5) is a step in RUNS_BESIDE: it is sent with the
    first wave and collected when the skeptic, which needs it, is next, or as
    soon as it has returned, so no wave in between waits for it. With one
    worker it is an ordinary step in the first wave.

    Given as a mapping from each pair to the result that unit returned when it
    ran, `done` is how the job runner resumes (M1 step 1, `api/durable.py`): the
    stored result is carried forward as if the call had just been made, so the
    steps after it read the same material and nothing is paid for twice. A
    stored result is carried only while every step its step depends on was
    itself carried whole. Once any unit upstream runs again, or fails, what
    follows it may read different material, so it runs again too. Without that
    rule a section that failed and then succeeded on a retry would reach the
    skeptic's checkpointed verdicts from before it existed, and its findings
    would never be challenged.

    `on_unit(step, unit, result)` is called for each unit that ran in this
    call, from the thread that ran it, as soon as it returns, and before its
    events are sent. It is how the job runner writes a checkpoint the moment a
    call is paid for. Unlike `on_event`, what it raises is not swallowed: a
    checkpoint that cannot be written stops the run, so the job is retried
    instead of paying for calls whose results would not be kept.

    Nothing here raises on a step that cannot run. A step with no prompt, no
    reply or an unparsable reply is recorded as such and the run goes on,
    because the caller needs the whole picture of what is missing rather than
    the first thing that was.

    `on_event`, when given, is told what is happening as it happens, for the
    live screen (D104, docs/spec-live-analysis.md section 4). It hears when a
    step and each of its units start and finish, and, for a finding step, the
    ids and sections of the possible problems a unit returned, never their
    words: those are not final until the skeptic and the gates have passed
    them. It is called from worker threads, and anything it raises is ignored,
    because watching a run must never be able to break it.
    """
    import concurrent.futures as futures

    def emit(kind, **data):
        if on_event is None:
            return
        try:
            on_event(kind, data)
        except Exception:                   # a watcher never breaks a run
            pass

    def watched(step, unit):
        if carry_ok.get(step) and (step, unit) in stored:
            carried.add((step, unit))
            return dict(stored[(step, unit)], step=step, unit=unit)
        emit('unit_started', step=step, unit=unit)
        result = run_unit(step, unit, context, the_model, routing,
                          done_by_step.get(step, set()))
        if on_unit is not None:
            on_unit(step, unit, result)
        emit('unit_finished', step=step, unit=unit, status=result.get('status'))
        leads = leads_from(step, result)
        if leads:
            emit('leads', step=step, unit=unit, leads=leads)
        if step == SKEPTIC_STEP:
            verdicts = skeptic_verdicts(result, context)
            if verdicts:
                emit('verdicts', step=step, unit=unit, verdicts=verdicts)
        return result

    routing = routing or load_routing()
    stored = done if isinstance(done, dict) else {}
    done_by_step = {}
    if not stored:
        for step, unit in done:
            done_by_step.setdefault(step, set()).add(unit)
    carried = set()          # the (step, unit) pairs taken from `stored`
    rerun = set()            # steps not carried whole: what follows them reruns
    carry_ok = {}
    workers = concurrency() if workers is None else max(1, int(workers))

    by_step = {}
    finished = []
    remaining = sorted(RUN_STEPS)
    pool = futures.ThreadPoolExecutor(max_workers=workers) if workers > 1 else None

    # Each step starts as soon as every step it depends on has finished, and no
    # sooner (D131). Until then the runner went in waves: a step waited for
    # every step of the wave before it, not only for the ones it needs. On the
    # second real run of the Epstein Files Act that held research for two and a
    # quarter minutes behind a slow stakeholder call it does not depend on.
    #
    # Within a step, the first unit still goes alone, to fill the prompt cache.
    # Every unit of a step sends the same stable prefix, which for section
    # review is 28,967 tokens; fired together, they all miss the cache and all
    # pay to write it (D100). Now each step releases its other units the moment
    # its own first unit returns, not when every step's first unit has.
    #
    # What a step reads is still decided only by what it depends on, and its
    # results are kept in unit order, so the order in which calls finish
    # changes nothing a later step sees.
    running = {}          # step: {'units': [...], 'results': {unit: result}}

    def warms(step, step_units):
        # Holding a step's other units until its first returns pays only when
        # they share a large cached prefix (D132). Section review's is about
        # 29,000 tokens and it has a unit per section; every other step's
        # prefix is the house rules and its own instructions, a few thousand
        # tokens, where the hold cost a whole call's time (30 to 60 seconds on
        # the second real run) to save a few cents of cache writes.
        return step in WARM_FIRST and len(step_units) > 1
    in_flight = {}        # future: (step, unit)

    def submit(step, unit):
        if pool is None:
            note(step, unit, watched(step, unit))
        else:
            in_flight[pool.submit(watched, step, unit)] = (step, unit)

    def all_in(step):
        return all(d in finished for d in depends_on(step, context))

    def streamable(step):
        # While some of what it depends on is still running, only units that
        # name findings already carried; the one blank unit a step with nothing
        # to work on gets waits until everything it depends on is in.
        step_units = units_for(step, context)
        return step_units if all_in(step) else [u for u in step_units if u]

    def start(step):
        carry_ok[step] = not any(d in rerun for d in depends_on(step, context))
        step_units = streamable(step) if step in STREAMING else units_for(step, context)
        emit('step_started', step=step, name=STEP_NAMES[step], units=len(step_units))
        running[step] = {'units': list(step_units), 'results': {},
                         'warm': warms(step, step_units)}
        if not step_units:
            if step not in STREAMING or all_in(step):
                finish(step)
            return
        for unit in (step_units[:1] if running[step]['warm'] else step_units):
            submit(step, unit)

    def top_up():
        # A step that streams takes on the units a newly finished step made.
        for step in [s for s in STREAMING if s in running]:
            state = running[step]
            carry_ok[step] = carry_ok.get(step, True) and not any(
                d in rerun for d in depends_on(step, context) if d in finished)
            for unit in streamable(step):
                if unit not in state['units']:
                    state['units'].append(unit)
                    submit(step, unit)
            done_ = step in running and len(state['results']) == len(state['units'])
            if step in running and all_in(step) and done_:
                finish(step)

    def note(step, unit, result):
        state = running.get(step)
        if state is None:
            return
        first = not state['results']
        state['results'][unit] = result
        if first and state['warm']:
            for other in state['units'][1:]:
                submit(step, other)
        # With one worker the units above ran inside `submit` and may have
        # finished the step already. A step that streams finishes only once
        # everything it depends on is in.
        if step in running and len(state['results']) == len(state['units']) and \
                (step not in STREAMING or all_in(step)):
            finish(step)

    def finish(step):
        state = running.pop(step)
        by_step[step] = [state['results'][u] for u in state['units']]
        if not carry_ok[step] or any((step, u) not in carried for u in state['units']):
            rerun.add(step)
        finished.append(step)
        remaining.remove(step)
        emit('step_finished', step=step, results=by_step[step])
        if step == CONSOLIDATE:
            # Which findings are one problem, for the live screen (D137).
            groups = consolidation([{'step': step, 'results': by_step[step]}])
            if groups:
                emit('merged', groups=groups)
        carry_forward(context, [{'step': s, 'results': by_step[s]} for s in order()
                                if s in by_step])
        top_up()

    try:
        while remaining:
            ready = [s for s in remaining if s not in running and s not in finished
                     and (all(d in finished for d in depends_on(s, context))
                          or (s in STREAMING and
                              any(d in finished for d in depends_on(s, context))))]
            for step in ready:
                start(step)
            if not remaining:
                break
            if pool is None or not in_flight:
                if not [s for s in remaining if s not in running and
                        all(d in finished for d in depends_on(s, context))] and not in_flight \
                        and remaining and not running:
                    raise ValueError('the dependency graph has a cycle among %s' % remaining)
                continue
            done_now, _ = futures.wait(list(in_flight), return_when=futures.FIRST_COMPLETED)
            for future in sorted(done_now, key=lambda f: in_flight[f]):
                step, unit = in_flight.pop(future)
                note(step, unit, future.result())
    finally:
        if pool is not None:
            pool.shutdown()

    return [{'step': step, 'name': STEP_NAMES[step], 'reads': READS.get(step, ()),
             'results': by_step.get(step, [])} for step in order()]


def leads_from(step, result):
    """The possible problems one unit returned, as ids and places, no words.

    The id is the one `findings_from` gives the same finding, so the live
    screen can draw a tick now and fill it at the end, when the result says
    which ids passed. The place is the unit's section path, or `measure` for a
    step that reads the whole measure.
    """
    if step not in FINDING_SOURCES or result.get('status') != 'complete':
        return []
    findings = (result.get('output') or {}).get('findings') or []
    unit = result.get('unit') or 'measure'
    # Since D137 a lead carries the finding step's own words, so the live screen
    # can show it at once, marked as still being checked: the project lead chose
    # to show findings early and update them as the checks run. Until then a
    # lead was an id and a place, and words came only with the finished result.
    out = []
    for position, finding in enumerate(findings, 1):
        if not isinstance(finding, dict):
            continue
        lead = {'id': '%s/%s/%d' % (step, unit, position), 'path': unit}
        for key in ('title', 'severity', 'kind', 'harm', 'absence'):
            value = finding.get(key)
            if isinstance(value, str) and value.strip():
                lead[key] = value.strip()
        out.append(lead)
    return out


def skeptic_verdicts(result, context):
    """The verdicts one first-pass skeptic unit gave, as ids, for the live screen (D137).

    Only verdicts substep 6.7 accepts, read through `judge` exactly as the
    finished review reads them. Provisional: a verdict the repeated sample
    contradicts, or the gates later refuse, is corrected by the finished result.
    """
    if result.get('status') != 'complete' or pass_of(result.get('unit')) != '':
        return []
    plan = context.get('skeptic_plan') or {}
    by_label = dict((label, fid) for fid, label in (plan.get('labels') or {}).items())
    carried = (context.get('carry') or {}).get('findings') or {}
    batch = carried.get(result['unit']) if isinstance(carried, dict) else carried
    sent = dict((item.get('id'), item) for item in batch or [] if isinstance(item, dict))
    out = []
    for verdict in (result.get('output') or {}).get('verdicts') or []:
        if not isinstance(verdict, dict):
            continue
        label = str(verdict.get('id') or '')
        fid = by_label.get(label)
        if not fid:
            continue
        judged = judge(verdict, {'severity': (sent.get(label) or {}).get('severity')},
                       context.get('measure') or '')
        if judged['accepted']:
            out.append({'id': fid, 'verdict': judged['verdict'],
                        'severity': judged['severity']})
    return out


def unfinished(report):
    """Every (step, unit) in a report that did not complete, with the reason."""
    out = []
    for entry in report:
        for result in entry['results']:
            if result['status'] not in ('complete', 'already_done'):
                out.append((entry['step'], result['unit'], result['status'],
                            result.get('problem', '')))
    return out
