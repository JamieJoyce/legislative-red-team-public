# How the S. 5653 example was produced

The fifth worked example on the demo site is S. 5653, the Bipartisan American Affordability and
Jobs Act of 2026, as introduced in the Senate on September 30, 2026. The project lead asked for it on
November 18, 2026 (decision D103 in `docs/decisions.md`). This folder is the record of the run. The
build does not read anything in it.

The bill is about 60,000 words, so the pipeline's steps were carried out by hand in one Claude
session, with Opus agents in parallel, following the step prompts in `api/prompts/`:

1. **Ingest.** `to_blocks.py` turned the GovInfo text (BILLS-119s5653is) into 2,820 blocks, written
   to `demo/texts/baaja.txt` and `demo/texts/baaja.json`. `units/` holds the nine review units the
   bill was cut into, one block per line.
2. **Section review, interaction, adversarial review (P04, P05, P06).** Nine agents, one per unit,
   each following `BRIEF.md`. Their output, checked by `validate.py`, is in `review/A.json` to
   `review/K.json` (100 findings).
3. **Whole measure (P01, P02, P03, P09 and the conflicts part of P06).** One agent; its output is
   `review/W.json`, including `sources_read`, every page it opened.
4. **Skeptic (P07).** Three agents following `SKEPTIC.md`; verdicts in `skeptic/`. Of 100 findings,
   76 were confirmed, 17 downgraded and 7 dropped.
5. **Revision.** Three agents applied the verdicts and corrections following `REVISE.md`; output in
   `revised/` (93 findings).
6. **Assembly.** `assemble.py` joined `revised/` and `review/W.json` into
   `demo/analysis/baaja.json`, ordering findings by their place in the bill, linking promises and
   questions to findings through `links.json`, and leaving out the one conflict entry that could not
   be confirmed from a current source.
7. **Writing (P11).** Four agents following `WRITE.md` wrote the professional and plain-language
   text, `demo/style/baaja.pro.json` and `demo/style/baaja.plain.json`, which pass `style/lint.py`
   (plain average reading grade 6.8).

P08 (specific inquiry) and P10 (current law check of absence claims) were not run as separate steps.
Where a finding states current law, the reviewer fetched and quoted the authority itself.

Paths inside the briefs and scripts point at the scratch folder the run used, not at this folder.
