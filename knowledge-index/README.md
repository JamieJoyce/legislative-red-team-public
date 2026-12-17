# Legislative Red-Team Knowledge Index

A structured, source-verified index of checks for reviewing United States federal legislation. Each record states one rule, technique, failure mode, interpretive rule or procedural constraint, with the exact source passage that supports it. The index is data: it has no dependency on any user interface and is built to be loaded into an analysis pipeline.

Scope: Acts, bills and resolutions of the United States Congress only.

## Contents

| File | What it is |
|---|---|
| `records.jsonl` | One check record per line. The index itself. |
| `schema/record.schema.json` | JSON Schema for a record. |
| `sources.json` | Registry of source documents: title, scope tier, original file, URL, record count. |
| `families.json` | The 19 existing families and the new families proposed by the records. |
| `workflow.json` | The analysis stages and the rule that routes each record to its stages. |
| `existing_patterns.json` | The existing 331-pattern knowledge base, unchanged. No pattern is removed by this index. |
| `manifest.json` | Build time, counts by type, family, verification status and scope, and a hash of `records.jsonl`. |
| `tools/rebuild.py` | The one command that rebuilds the index: runs the final cleanup, then the build, and either compares the result with the committed files (`--check`) or overwrites them (`--write`). |
| `tools/finalize_records.py` | The final cleanup of the corrected records in `../enrichment/fixed/`. |
| `tools/build_index.py` | Builds the index files from the cleaned records. Called by `rebuild.py`. |
| `tools/validate_index.py` | Checks structure and confirms every quote, source example and source cue appears literally in the source text. |

## Record structure

A record separates what the source says from what the extracting reader added.

- `source`: only what the document states. `statement` is the rule in full with every condition and exception. `quotes` are verbatim passages. `examples` and `cues` are verbatim. `fix` is the remedy the source itself gives. `authorities` are citations as the source gives them. `failure_mode` is what the source says goes wrong. `pdf_transcriptions` holds forms and tables transcribed from the original page where text extraction was damaged.
- `reader`: additions that are not attributable to the source. `questions` are the questions to ask of a bill. `trigger` describes the bill features that make the check relevant. `cues`, `fix` and `paraphrased_examples` are the reader's inferences and paraphrases.
- `federal_applicability`: `direct` when the source is about federal legislation or federal law, `transferable` when the source is about something else and the point applies to an Act of Congress.
- `currency_flag`: why a record may be out of date, for example a statement about judicial deference that predates 2024.
- `verification.status`: `supported_as_extracted`, `corrected` or `added_from_omission_check`.
- `stages`: the analysis stages at which the record is applied.

## How records were produced

1. Each source was read in full, in ranges, with a coverage log accounting for every section.
2. An independent checker re-read each range against the records, gave each record a verdict (supported, minor drift, unsupported content, distorted), and listed everything the reader left out or reduced.
3. Every flagged problem was corrected against the source and every omission added. Content that was the reader's inference was moved out of the `source` fields.
4. Every quote, source example and source cue was tested by exact string match against the source text.

## Using the index in a pipeline

1. Load `workflow.json` and run the stages in order.
2. At each stage, select the records whose `stages` include that stage. Narrow by `type`, `family` and `reader.trigger` against the features of the measure found at intake.
3. Apply each selected record to the measure text using `reader.questions` and the `source.cues` and `reader.cues`.
4. Report a finding only with the measure text that triggers it. Cite the record's `source_id`, `locator` and a quote.
5. Draw remedies from `source.fix` first and `reader.fix` second, and say which it is.
6. Treat records with a `currency_flag` as needing a current-law check before they are relied on.

## Rebuilding and validating

Run from any folder in the repository:

```
python3 knowledge-index/tools/rebuild.py --check
python3 knowledge-index/tools/validate_index.py
```

The first rebuilds the index in a scratch folder from `enrichment/records/`, `enrichment/fixed/`, `enrichment/verify/`, `sources/text/` and `sources/source-registry.json`, and confirms the committed files match. The second reads the source text from `sources/text/`. `python3 tools/check.py` runs both, with the tests and the dash check.

Validation exits with a non-zero status if any record fails.
