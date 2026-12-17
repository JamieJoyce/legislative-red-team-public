# Spec: data schema

## Principles

1. **Canonical identifiers built from official numbers.** A measure is `119-hr-9694`; a text version adds the version code, `119-hr-9694-ih`; an amendment is `119-samdt-1234`; a law is `pl-119-38`; a Code section is `usc-5-552`. Identifiers are lower case, stable, and readable in a URL. These are what deduplication and redirects key on.
2. **Official text is immutable.** A stored text version, source file or current-law record never changes. A correction or a newer source creates a new record that supersedes the old one, and everything built on the old one is marked stale rather than silently rewritten.
3. **Provenance on every outside fact.** Every record that comes from an outside source stores the source, the source's own identifier, retrieval time and a hash of what was retrieved.
4. **Store only what the tier needs.** Every measure in the Congress gets metadata; text and structure are stored when a user opens or follows a measure; full analysis only on request (the three tiers in Tracking a whole Congress).
5. **Inferred is never stored as fact.** Interest and lobby links carry a signal type (documented, context, inferred), a strength and the evidence used, and are always displayed as such.
6. **Users' material stays theirs.** Uploads, drafts and notes belong to a user or organization and are private unless shared. User-uploaded text is never merged into official records.
7. **Nothing is hard-deleted by default.** Records are retired with a reason; every change by a user or job is in the audit log.

## Entity map

&#91;embedded content: entity map · six groups of records\]

Legislative records sit at the centre: analysis runs on a text version, comparisons and relationships join two measures or texts, members and committees attach to measures through sponsorship and referral, user activity points at the measures people follow, and sync jobs feed the legislative records.

## Legislative records

**Measure**: one bill, joint or concurrent resolution, simple resolution, or amendment, in one Congress.

| Field | Type | Notes |
| --- | --- | --- |
| `measure_id` | text, primary key | `119-hr-9694`; `119-samdt-1234` for amendments |
| `congress`, `chamber`, `type`, `number` | int, enum, enum, int | From Congress.gov; unique together |
| `title_official`, `title_short`, `titles_popular` | text, text, text\[\] | All titles kept; used for search and dedup by name |
| `introduced_date`, `latest_action_date`, `latest_action_text` | date, date, text | Updated by the daily sync |
| `status` | enum | introduced, referred, reported, passed\_one, passed\_both, enrolled, law, vetoed, failed |
| `sponsor_member_id` | fk Member |  |
| `cosponsors` | list of {member\_id, date, withdrawn\_date, original} | Stored in a join table |
| `committee_referrals` | list of {committee\_id, date, activity} | Join table |
| `policy_area`, `subjects` | text, text\[\] | Congress.gov terms |
| `amends_measure_id` | fk Measure, nullable | For amendments: the measure amended |
| `amends_amendment_id` | fk Measure, nullable | For amendments to amendments |
| `became_law_id` | fk Law, nullable |  |
| `tier` | enum | metadata, text, analyzed |
| `congress_gov_update_date` | timestamp | Drives incremental sync |

**TextVersion**: one published text of a measure. Immutable.

| Field | Type | Notes |
| --- | --- | --- |
| `text_version_id` | text, primary key | `119-hr-9694-ih` |
| `measure_id` | fk Measure |  |
| `version_code` | enum | ih, is, rh, rs, eh, es, enr, pcs, and the rest of the GPO codes |
| `date` | date |  |
| `source_file_ids` | fk SourceFile\[\] | XML preferred, then PDF, then text |
| `format_parsed` | enum | bill\_dtd\_xml, uslm\_xml, text\_fallback, user\_upload |
| `content_hash` | text | Hash of normalized text; drives dedup of uploads |
| `section_count`, `word_count` | int |  |
| `supersedes_id` | fk TextVersion, nullable | Only when a source correction replaces a file |

**Section**: one structural unit of a text version or a current-law text.

| Field | Type | Notes |
| --- | --- | --- |
| `section_id` | text, primary key | Owner id + path, e.g. `119-hr-9694-ih#sec3/a/2` |
| `owner_type`, `owner_id` | enum, text | text\_version or current\_law\_text |
| `path`, `parent_path`, `ordinal` | text, text, int |  |
| `level` | enum | title, subtitle, chapter, part, section, subsection, paragraph, subparagraph, clause, subclause, item |
| `enum`, `header`, `text` | text | Text of the unit itself, not its children |
| `kind` | enum | operative, definition, amendatory, quoted\_block, findings, purpose, short\_title, effective\_date, authorization, severability, other |
| `targets` | list of {cite\_type, cite} | From `external-xref` or parsed citations |

**Law**: one enacted public or private law. Fields: `law_id` (`pl-119-38`), `congress`, `number`, `enacted_date`, `measure_id`, `statutes_cite` (volume and page), `source_file_ids`, `has_compilation` (bool, with the compilation identifier), `classified_to` (list of Code sections).

**USCodeSection**: one section of the Code at one release point. Fields: `usc_id` (`usc-5-552`), `title`, `section`, `release_point` (for example `119-43`), `positive_law_title` (bool), `heading`, `source_file_id`, `notes` (stored separately from operative text), `source_credits` (list of laws).

**CurrentLawText**: the resolved current text of a target, as specified in the current-law tab. Fields: `current_law_id`, `target_type` and `target_cite`, `base_source_type` (usc, compilation, enacted), `base_source_id` and `base_as_of`, `applied_law_ids` with a result for each, `status` (official\_current, official\_prima\_facie, compilation\_current, enacted\_unamended, reconstructed, unresolved), `built_at`, `stale` (bool), `section_ids`.

## Relationship and comparison records

**Relationship**: a typed link between two measures, or between a measure and a law.

| Field | Type | Notes |
| --- | --- | --- |
| `relationship_id` | uuid |  |
| `from_id`, `to_id` | text | Measure or Law ids |
| `type` | enum | amends\_law, amends\_measure, companion, identical, reintroduction\_of, substitute\_for, includes\_text\_of, related\_by\_congress\_gov, related\_by\_subject, competing |
| `detected_by` | enum | congress\_gov, xml\_citation, text\_similarity, title\_match, user, editor |
| `confidence` | number 0 to 1 | 1 for Congress.gov and XML citations |
| `evidence` | json | Citation element, similarity score, or matching titles |
| `confirmed_by_user_id` | fk User, nullable | Confirmation by an editor makes it shown without a hedge |
| `created_at`, `retired_at`, `retired_reason` |  |  |

**Comparison**: a saved side-by-side of any two texts.

| Field | Type | Notes |
| --- | --- | --- |
| `comparison_id` | uuid | Deduplicated by the pair of inputs and engine version |
| `left_ref`, `right_ref` | text | A TextVersion, CurrentLawText, or user upload |
| `mode` | enum | execute\_instructions, align\_sections, mixed |
| `purpose_labels` | enum\[\] | update, close\_loophole, narrow, broaden, delay, technical, substitute, other; set by the user or suggested |
| `engine_version` | text | Reruns create a new comparison |
| `confidence` | enum | high, medium, low, not\_shown |
| `owner_user_id`, `visibility` |  | private, organization, public |
| `stale` | bool | Set when either side's source changes |

**SectionPair**: one aligned pair in a comparison. Fields: `comparison_id`, `left_section_id`, `right_section_id` (either may be null), `match_type` (same\_enum\_heading, moved, rewritten, subject, only\_left, only\_right), `similarity`, `diff` (word-level operations), `user_override` (bool).

**InstructionResult**: one executed amendatory instruction. Fields: `comparison_id`, `source_section_id` (the instruction in the bill), `target_section_id`, `operation` (from the catalogue), `match_count`, `before_span`, `after_span`, `status` (applied, ambiguous, no\_match, target\_missing, unparsed), `classified_by` (rule, model), `parsed_from_text` (bool), `finding_id` (when the result is itself a finding).

## Analysis records

**AnalysisRun**: one red-team review of one text.

| Field | Type | Notes |
| --- | --- | --- |
| `run_id` | uuid |  |
| `subject_ref` | text | TextVersion id, comparison id, or upload |
| `subject_hash` | text | With `index_version` and `pipeline_version`, the dedup key: the same text through the same pipeline redirects to the existing run |
| `index_version` | text | Manifest hash of the knowledge index |
| `pipeline_version`, `models` | text, json | Which stages and models ran |
| `stages` | list of {stage\_id, status, started\_at, finished\_at, cost} | P01 to P11, the eleven substeps of M1 step 6, listed in `analysis_stage_def` in `api/schema/001_analysis.sql` and in `api/analysis_schema.py`. D25 added P10, which is why the count is exactly eleven |
| `requested_by`, `visibility` |  |  |
| `status` | enum | queued, running, complete, partial, failed, superseded |
| `superseded_by_run_id` |  | When a newer text version or index version is run |

**Finding**: one issue found.

| Field | Type | Notes |
| --- | --- | --- |
| `finding_id` | uuid |  |
| `run_id` | fk |  |
| `family` | enum | From the knowledge index |
| `kind` | enum | tradeoff, risk, defect, notice. A deliberate design choice with arguments on both sides is a tradeoff, not a defect (working principle 3.12) |
| `title`, `plain_summary`, `professional_detail` | text | Two registers, as the tool shows today |
| `severity` | enum | critical, significant, minor |
| `confidence` | enum | high, medium, low |
| `knowledge_record_refs` | list | The index records applied, by `rec_id` |
| `proposed_amendment` | text | Amendatory language, if any |
| `amendment_source` | enum | source\_fix, reader\_fix, generated |
| `status` | enum | open, accepted, disputed, resolved\_in\_later\_version |
| `carried_from_finding_id` |  | When a later version keeps the same issue |

**ProvisionLink**: ties a finding to the exact text that triggers it. Fields: `finding_id`, `section_id`, `char_start`, `char_end`, `quoted_text` (string-checked against the section), `role` (trigger, related, cross\_reference).

**CoverageRecord**: one search for a rule the measure leaves out, which is what the ninth gate rests on. Added November 14, 2026 by decisions D25 and D26. A claim that the law requires, forbids or supplies nothing has no passage to quote, so the three integrity gates for statements of law pass it untouched; this record is what holds it instead. Written by stage P10 in version 1 and by M3 step 18 in version 2, in the same shape, so the handover changes who does the work and not what is stored.

| Field | Type | Notes |
| --- | --- | --- |
| `coverage_id` | uuid |  |
| `run_id` | fk |  |
| `claim_actor`, `claim_duty`, `claim_subject` | text | The claim written out, so a person who did not run the search can repeat it |
| `claim_kind` | enum | finding, inquiry\_answer, bigger\_picture\_row |
| `verdict` | enum | none\_found, partial, displaced. Never a boolean: "nothing was found" and "nothing exists" are different statements and only the first is sayable |
| `lexical_pass`, `semantic_pass` | bool | Which passes ran. A record with neither is not a search |
| `searched_at` | timestamptz | A negative is only as good as its date |
| `recheck_due` | bool | Set when a newer release point, public law or regulation issue date lands after `searched_at` |
| `superseded_by_coverage_id` |  | When a re-search replaces it |

**CoverageSource**: one row per source searched, with the version searched (`coverage_id`, `source`, `source_version`). This is what bounds the wording of a negative: the claim may say only that nothing was found in these sources as of this date. A `none_found` record with no sources is refused, because the claim it supports could then only be the thing the tool must never say.

**CoverageProvision**: what was found, for a `partial` or `displaced` verdict. Fields: `coverage_id`, `citation`, `authority_sha256` (the stored authority the passage was read in, so the script check can be rerun), `quoted_passage`, `binds_actor`, `reach_note`.

**BiggerPictureRow**: one row of the map of the wider issue. Fields: `row_id`, `run_id`, `ordinal`, `part`, `note_plain`, `note_professional`, `reach` (reached, partly, untouched), `coverage_id`, `shown`. The reach label is set from the coverage search, not from the measure alone (D26). A row marked untouched or partly is a claim about law outside the measure, so it is not shown without a coverage record.

**The ninth gate in the schema.** `Finding` carries `claims_absence` and `coverage_id`, and neither it nor a `BiggerPictureRow` can be marked `shown` while the gate is unmet. Both are CHECK constraints in `api/schema/001_analysis.sql`, not application rules, so a row that breaks them cannot be written. `api/analysis_schema.py` repeats the checks so a stage can correct a failing claim before it tries to write it, and `tests/test_analysis_schema.py` holds the two copies to each other.

**KnowledgeRecordRef**: a pointer into the knowledge index (`rec_id`, `source_id`, `locator`, index version), so a finding can always show the rule and the source passage behind it.

## People, money and interests

**Member**: Fields: `bioguide_id` (primary key), names, party, state, district, chamber, terms (list), `office_address`, `office_phone` (Congress.gov member data), `fec_candidate_ids` and `opensecrets_id` (from unitedstates/congress-legislators), `leadership_roles`.

**Committee**: Fields: `committee_id` (Thomas or system code, for example `HSIF` and subcommittee codes), name, chamber, `parent_committee_id`, `jurisdiction_text`, `phone`, `url`.

**Assignment**: a seat on a committee for a Congress. Fields: `member_id`, `committee_id`, `congress`, `role` (chair, ranking, member), `rank`, `source` (congress-legislators committee-membership file, since the Congress.gov API has no rosters), `as_of`.

**ContributionAggregate**: money to a member's campaign or leadership PAC, summarized, never itemized in the product.

| Field | Type | Notes |
| --- | --- | --- |
| `member_id`, `cycle` |  |  |
| `committee_fec_id` | text | Principal campaign committee or leadership PAC |
| `contributor_category` | text | Industry or interest code (FEC data mapped to the interest taxonomy) |
| `amount_pac`, `amount_individual`, `count` | number |  |
| `source`, `as_of` |  | OpenFEC; OpenSecrets bulk where licensing allows |

**LobbyingFiling**: one LD-2 report or LD-1 registration from the Senate LDA API. Fields: `filing_uuid`, registrant, client, `client_interest_codes`, period, amount, `issue_codes`, `specific_issues_text`, `bills_mentioned` (parsed bill numbers, linked to Measures), `lobbyists` (with covered-position history), `government_entities_contacted`.

**InterestFlag**: a suggested link between a measure (or provision) and an interest.

| Field | Type | Notes |
| --- | --- | --- |
| `flag_id` | uuid |  |
| `measure_id`, `section_id` |  | Section optional |
| `interest_code` | text | From the interest taxonomy |
| `signal_type` | enum | documented (a filing names the bill), context (sponsor funding, industry affected by the text), inferred (pattern of provisions that benefit the interest) |
| `strength` | enum | strong, moderate, weak |
| `evidence` | list | Filing ids, contribution aggregates, provision links, reasoning |
| `generated_by` | enum | rule, model, editor |
| `disclaimer_shown` | bool | Always true for context and inferred |
| `disputed_by_user_ids` | list | User challenges, reviewed by editors |

## Users and activity

| Entity | Key fields | Notes |
| --- | --- | --- |
| **User** | `user_id`, email, name, `org_id`, role (viewer, analyst, editor, admin), created\_at | Email never shown to other organizations |
| **Organization** | `org_id`, name, type (advocacy, congressional office, firm, academic, individual), plan, settings | Visibility boundary for private work |
| **Follow** | `user_id`, `measure_id` or `committee_id` or `member_id` or `interest_code`, alert settings | Drives which measures move up from the metadata tier |
| **Alert** | `alert_id`, `user_id`, trigger type (new\_version, amendment\_available, related\_measure, action, hearing, markup, analysis\_ready, current\_law\_changed, official\_print\_available, same\_provision\_amended), `ref`, created\_at, delivered\_via, read\_at | One record per notice; batched into digests by preference |
| **Draft** | `draft_id`, owner, `base_ref` (the text it amends), amendatory text, purpose labels, version history | A user's own amendment, written in the tool or pasted in |
| **Proposal** | `proposal_id`, `draft_id`, recipients (member offices, committees), status (draft, shared, sent), action-panel log | What the action panel produces; sending is always a user action |
| **AuditLog** | actor, action, object, before and after hash, time | Append only |

## Sync, caching, indexes and retention

**SyncState**: one row per feed: `feed` (congress\_gov\_bills, congress\_gov\_amendments, congress\_gov\_actions, govinfo\_bills, govinfo\_plaw, olrc\_release\_points, holc\_compilations, lda\_filings, fec\_aggregates, legislators\_yaml), `cursor` (for example the last `toDateTime` used with Congress.gov `fromDateTime`), `last_success_at`, `last_error`, `items_seen`, `requests_used` (Congress.gov allows 5,000 requests an hour per key).

**SourceFile**: one retrieved file: `source_file_id`, url, `retrieved_at`, `content_hash`, `mime_type`, size, storage location. Files are content-addressed, so the same file is stored once.

**Indexes required from day one**

1. Measure by (`congress`, `type`, `number`) and by normalized title, for dedup by name.
2. TextVersion by `content_hash`, for dedup of uploads.
3. Section by `targets.cite`, to find every pending measure that amends a given law or Code section.
4. Relationship by `to_id`, to raise the "amendment available" flag on the amended measure.
5. AnalysisRun by (`subject_hash`, `index_version`, `pipeline_version`), for redirect to existing analysis.
6. Full-text index on titles, section text and finding summaries.
7. Follow by `measure_id`, to fan out alerts.

**Caching.** Rendered as-amended views and comparisons are cached by their inputs' hashes and engine version; a change to any input invalidates the cache through the `stale` flags.

**Retention.**

| Data | Kept |
| --- | --- |
| Official text, source files, laws, current-law records | Permanently |
| Metadata for measures never followed or analyzed | Permanently (small) |
| Analysis runs and findings | Permanently; superseded runs stay viewable |
| User drafts and uploads | Until the user or organization deletes them, then 30 days in recovery |
| Contribution and lobbying data | Permanently, with `as_of` dates |
| Alerts | 2 years |
| Audit log | 7 years |
