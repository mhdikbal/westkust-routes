# PASS C: DAGHREGISTER COVERAGE UPDATE AND SELECTIVE GRAPH EVIDENCE APPLICATION

```text
CANONICAL_FILE_NAME = PASS_C_DAGHREGISTER_COVERAGE_AND_SELECTIVE_GRAPH_EVIDENCE_APPLICATION.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_C_DAGHREGISTER_COVERAGE_AND_SELECTIVE_GRAPH_EVIDENCE_APPLICATION.md
PASS_ID = DAGHREGISTER_COVERAGE_UPDATE_AND_SELECTIVE_GRAPH_EVIDENCE_APPLICATION_PASS
VERSION = 1.0
INPUT_BASELINE = graph 70/101; timeline 198; reviewed relations 0; letter register V3 154 rows
EXPECTED_TERMINAL_STATUS = PASS_C_SELECTIVE_GRAPH_APPLICATION_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Researcher decisions

The researcher explicitly authorizes:

```text
REGISTER_V3 = APPROVED_AS_EFFECTIVE_OVERLAY
PASS_C = AUTHORIZED
NEW_DAGHREGISTER_COVERAGE_AUDIT = AUTHORIZED
SELECTIVE_GRAPH_EVIDENCE_APPLICATION = AUTHORIZED_WITH_GATES
GRAPHIFY_UPDATE = CONDITIONAL_AFTER_APPROVED_GRAPH_CHANGES_ONLY
```

The researcher does **not** authorize:

```text
identity merge without adjudication
place merge without adjudication
event insertion without approval
new EVK2
automatic promotion of title occurrences to persons
bulk graph application
Graphify before graph changes and validation
commit / push / merge / deploy / publish
```

---

# 1. Effective baseline

## 1.1 Graph and timeline

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
EDGES_WITH_LOCATOR = 70
REVIEWED_RELATIONS = 0
GRAPH_TIMELINE_CROSSWALK = 4/198
TIMELINE_CSV_ROWS = 198
TIMELINE_DB_ROWS = 198
```

## 1.2 Letter register

Register V3 is accepted as the effective overlay:

```text
REGISTER_V3_ROWS = 154
LEGACY_REGISTER = READ_ONLY
```

V3 corrections include:

```text
DR1670-L01 start = L4048
DR1670-L01 end = L4159
DR1670-L01 boundary = IMAGE_VERIFIED
DR1670-L01 collective sender = many-to-one
DR1672 overlap = do not duplicate
1690 kruijt en loodt item = inside 1691 Padang council letter
1695 COVER item = full council letter
W19 literal title corrected
EIC postscript label = not present on folio
```

## 1.3 D4 and places

```text
D4 = DECIDED_OPTION_B / NOT_APPLIED
TP-C002 = Tiku candidate
TP-C004 = Indrapura prototype candidate
FORT:15 = Inderapura production candidate
TP-C004 ↔ FORT:15 merge = NOT AUTHORIZED
```

---

# 2. New local Daghregister sources

The researcher has added files under `docs/DR/`:

```text
DR1631-1634.md
DR1637.md
DR1644-1645.md
DR1643-1644        [extension/path must be audited]
DR1653.md          [possible duplicate or derivative of docs/DR1653.md]
```

Do not assume exact filenames, extensions, or uniqueness. Inventory first.

## 2.1 Source-file audit

For each candidate record:

```text
actual_path
file_name
extension
size
sha256
line_count
first_year
last_year
volume_label
text_layer_or_markdown_status
exact_duplicate_of
partial_overlap_with
processing_authority
```

Rules:

1. Do not delete duplicates.
2. Do not move files during this pass unless an explicit repository-path correction is required by the existing source-loader contract.
3. If `docs/DR/DR1653.md` is identical to `docs/DR1653.md`, retain the root file as processing authority and classify the new file as an exact duplicate.
4. If `DR1643-1644` has no extension, inspect file type before processing.
5. Detect year overlap between `DR1643-1644` and `DR1644-1645`; do not double-index overlapping entries.
6. Record coverage by actual entry headers, not only filenames.

---

# 3. Annual Daghregister coverage model

Update the annual coverage shown at:

```text
http://127.0.0.1:8089/__prototype/hetpainancontract/sources/daghregister/
```

## 3.1 Coverage states

Use:

```text
FULL_TEXT_INDEXED
FULL_TEXT_AVAILABLE_NOT_INDEXED
PARTIAL_YEAR_AVAILABLE
OVERLAPPING_VOLUME_AVAILABLE
SOURCE_FILE_PRESENT_UNVERIFIED
MISSING_YEAR
DUPLICATE_SOURCE_FILE
```

## 3.2 Annual coverage fields

```text
year
source_ids
source_files
entry_header_first
entry_header_last
coverage_status
text_index_status
page_marker_quality
overlap_years
duplicate_status
searchable
verification_note
```

## 3.3 Required year treatment

Audit at minimum:

```text
1631
1632
1633
1634
1637
1643
1644
1645
1653
1670
1671
1672
1673
1674
1675
```

For combined volumes, calculate coverage from entry headings. Do not mark a whole year complete merely because the year appears in the filename.

## 3.4 Explorer update

Update the existing explorer, not a parallel page.

Required UI behavior:

```text
- annual coverage row reflects new sources;
- selector includes newly verified volumes/years;
- full-text search preserves source spelling;
- overlapping volumes are identified;
- duplicate files are not indexed twice;
- coverage status is visible;
- source drawer shows actual path, hash, and processing authority;
- existing DR1653, DR1672–1675, and Plakaatboek views regressions = 0.
```

No graph or timeline write is required for the explorer update.

---

# 4. Targeted extraction from newly added years

This is not a free entity-discovery crawl. Use the existing research vocabulary and registers.

## 4.1 Places

```text
Indrapoera / Indrapoura / Indrapura
Painan / Peynang
Padang
Tico / Ticco / Tiku
Priaman / Pariaman
Sillida / Salida / Sillida
Baros / Barus
Sillebar / Silebar / Bengcoolen
Minancabo / Manicabo
Pagger Oedjong
Atchin / Achin
```

## 4.2 Existing local actors and titles

```text
Sultan
Radja / Raja
Jang / Jan de Pertuan
Syahbandar
Datuk
Panglima
Penghulu / Ponglou / Ponghoulou
Orangkaya
Mantri
Maharadja
Coninck / Koning
Kayser / Keyser / Keijser
Regent
Stadhouder
Gouverneur
```

## 4.3 Document structures

```text
brief
missive
geschreven
saluyt
groete
ondertekent
was getekent
ontfangen
beantwoort
versoeck
contract
verbondt
placcaet
resolutie
instructie
```

## 4.4 Passage review

Every retained material passage must have:

```text
passage_id
source_id
year
entry_date
markdown_locator
printed_page_if_safe
pdf_page_if_verified
exact_source_form
documentary_voice
document_position
claim_type
actor_candidates
place_candidates
title_occurrences
event_candidate
verification_status
requires_pdf_check
```

No automatic identity merge or graph relation.

---

# 5. Register V3 approval and V4 policy

## 5.1 V3 approval

Register V3 becomes effective for Pass C:

```text
REGISTER_V3_STATUS = APPROVED_EFFECTIVE_OVERLAY
```

Do not edit V2 or older packages.

## 5.2 V4 creation rule

Create Register V4 only if this pass adds or corrects document witnesses from the new volumes.

V4 must be additive and include:

```text
all V3 rows unchanged unless superseded by explicit correction
new document witnesses
new boundary decisions
new literal metadata
new overlap/duplicate flags
previous_status
superseded_by
researcher_decision
```

Do not create a V4 merely to rename columns or restate V3.

---

# 6. Pass C relation-candidate pipeline

Pass C converts evidence candidates into a review queue, then selectively applies only researcher-safe relations.

## 6.1 Candidate source pool

Use:

```text
Register V3/V4
DR1670–1671 Pass B handoff
new-volume material passages
existing 70 locator-backed graph edges
existing source-witness matrices
existing title and identity decision cards
```

## 6.2 Relation candidate schema

```text
candidate_relation_id
subject_candidate_id
predicate
object_candidate_id
event_id_or_null
document_witness_id
passage_id
exact_quote
source_locator
documentary_voice
verification_status
identity_risk
place_risk
temporal_scope
claim_directness
competing_interpretation
proposed_graph_status
researcher_decision
```

## 6.3 Allowed predicates

Use only precise predicates already supported by the model, for example:

```text
SENT_LETTER_TO
RECEIVED_LETTER_FROM
SENT_ENVOY_TO
REPORTED_BY
MENTIONED_IN
PARTICIPATED_IN
REQUESTED_FROM
CLAIMED_TITLE
HELD_OFFICE_REPORTEDLY
LOCATED_AT
REFERRED_TO_PLACE
MEMBER_OF_COLLECTIVE_SENDER
```

Prohibited generic predicate:

```text
RELATED_TO
```

Historical or causal predicates require explicit passage-level evidence and researcher approval.

## 6.4 Candidate statuses

```text
REJECTED
DEFERRED_IDENTITY_RISK
DEFERRED_PLACE_RISK
SOURCE_WITNESS_ONLY
STAGING_RELATION
REVIEWED_RELATION_CANDIDATE
APPROVED_FOR_GRAPH
```

## 6.5 Selective application gate

A relation can become `APPROVED_FOR_GRAPH` only if:

```text
G1 exact passage quote exists
G2 stable locator exists
G3 documentary voice resolved or explicitly uncertain
G4 subject and object are existing safe candidates
G5 no prohibited identity merge required
G6 no prohibited place merge required
G7 predicate is precise
G8 temporal scope is stated
G9 competing interpretation recorded
G10 researcher decision card approves it
```

Pass C must not approve relations automatically from regex matches.

---

# 7. Graph application boundaries

## 7.1 Nodes

Default:

```text
NEW_PERSON_NODES = 0
NEW_PLACE_NODES = 0
```

New `DocumentWitness`, `TitleOccurrence`, or `SourcePassage` staging objects may be created if the graph schema supports non-person evidence nodes. If not, keep them outside the production graph and link through evidence metadata.

## 7.2 Existing 101 edges

Audit all 101 edges into:

```text
LOCATOR_BACKED_UNREVIEWED
NO_LOCATOR
REVIEWED_RETAIN
REVIEWED_REVISE
REVIEWED_REJECT
```

Do not rewrite all edges. Review only a bounded high-priority subset.

## 7.3 Bounded relation review

Caps:

```text
maximum existing edges manually reviewed = 30
maximum new relation candidates manually reviewed = 40
maximum graph relations approved in this pass = 20
```

Priority:

1. relations attached to collected letters;
2. relations connecting existing timeline events;
3. relations with image-verified passages;
4. relations involving Indrapura/Painan/Padang/Tiku/Pariaman;
5. relations needed for source-to-event navigation.

## 7.4 Counts

Before application:

```text
70 nodes / 101 edges
```

After application, every count change must be explained. No silent replacement.

---

# 8. Timeline crosswalk

Use timeline 198 as immutable baseline.

Pass C may add or correct crosswalk rows, not timeline events.

Schema:

```text
event_id
document_witness_id
passage_id
graph_object_id
mapping_type
verification_status
researcher_decision
```

Allowed mapping types:

```text
DIRECT_PARTICIPANT
REPORTED_PARTICIPANT
DOCUMENT_SENDER
DOCUMENT_RECIPIENT
PLACE_OF_EVENT
PLACE_MENTIONED
SOURCE_WITNESS
TITLE_OCCURRENCE
```

No event insertion.

---

# 9. Graphify policy

## 9.1 Readiness before graph change

Graphify remains `NOT_READY` until:

```text
approved_graph_relations > 0
all approved relations pass schema validation
before/after graph diff exists
rollback package exists
researcher application decision exists
```

## 9.2 Conditional authorization in this pass

If and only if Pass C produces actual approved graph data changes and all application gates pass, Claude Code may prepare a Graphify execution request but must **not run Graphify automatically**.

Final status options:

```text
GRAPHIFY_NOT_READY
GRAPHIFY_READY_AWAITING_RESEARCHER_EXECUTION_APPROVAL
```

The command `graphify update .` remains prohibited in this pass.

A later micro-pass may execute Graphify after explicit researcher approval of the exact diff.

---

# 10. Causality and ontology checks

## 10.1 Causality

Do not create causal edges from chronology alone.

For any causal proposal store:

```text
cause_candidate
mechanism
intermediate_steps
outcome
supporting_passages
competing_explanations
missing_link
causal_status
```

Causal edges are not approved for graph in this pass unless already explicitly approved in an existing researcher decision.

## 10.2 Titles

Maintain layers:

```text
L1 Dutch exonym/administrative term
L2 local/Malay-derived term in source
L3 modern editorial normalization
```

Do not create person nodes for:

```text
Kayser
Coninck
Jang de Pertuan
Regent
Stadhouder
Gouverneur
```

## 10.3 Collective letters

Model:

```text
one document witness
multiple sender assertions
```

Do not create a fictional collective person.

---

# 11. UI source coverage update

Update only the Daghregister source explorer coverage and source selection necessary for the new volumes.

Requirements:

```text
new coverage years visible
new files searchable if verified
no duplicate indexing
existing search unchanged
DR1653 and DR1672–1675 regressions = 0
Plakaatboek regressions = 0
HTTP 200
```

Do not apply graph UI changes until graph relation application is approved.

---

# 12. Outputs

Create:

```text
outputs/daghregister-coverage-and-selective-graph-application-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_NEW_DR_FILE_INVENTORY.csv
02_DR_DUPLICATE_AND_OVERLAP_AUDIT.csv
03_ANNUAL_DAGHREGISTER_COVERAGE.csv
04_SOURCE_EXPLORER_REGISTRY_UPDATE.json
05_SOURCE_EXPLORER_IMPLEMENTATION_LOG.md
06_SOURCE_EXPLORER_TEST_REPORT.md
07_NEW_VOLUME_QUERY_HIT_REGISTER.csv
08_NEW_VOLUME_MATERIAL_PASSAGE_LEDGER.csv
09_REGISTER_V3_APPROVAL.md
10_LETTER_REGISTER_V4.csv [only if justified]
11_RELATION_CANDIDATE_LEDGER.csv
12_EXISTING_EDGE_REVIEW_SAMPLE.csv
13_RELATION_DECISION_CARDS.md
14_APPROVED_GRAPH_CHANGESET.json
15_GRAPH_BEFORE_AFTER_DIFF.md
16_TIMELINE_CROSSWALK_UPDATE.csv
17_CAUSALITY_AND_ONTOLOGY_AUDIT.md
18_GRAPH_SCHEMA_VALIDATION.md
19_GRAPHIFY_READINESS_DECISION.md
20_ROLLBACK_PLAN.md
21_BASELINE_INTEGRITY_AUDIT.md
22_PASS_TEST_REPORT.md
23_FINAL_PASS_C_REPORT.md
24_GRAPHIFY_EXECUTION_HANDOFF.md
```

If no relation is approved, `14_APPROVED_GRAPH_CHANGESET.json` must contain an empty changeset with reason, and Graphify status must be `NOT_READY`.

---

# 13. Tests and gates

1. All new DR files inventoried.
2. File type of extensionless DR1643-1644 identified.
3. Exact duplicates flagged, not deleted.
4. Overlap 1644 audited.
5. DR1653 duplicate status resolved.
6. Annual coverage based on entry headers.
7. Coverage page updated without parallel explorer.
8. Existing source-explorer regressions = 0.
9. Register V3 marked approved effective overlay.
10. V4 created only if justified.
11. Every retained material passage manually reviewed.
12. Every relation candidate has quote and locator.
13. No `RELATED_TO` predicate.
14. No title/person merge.
15. No identity merge.
16. No place merge.
17. Collective senders modeled many-to-one.
18. Timeline remains 198.
19. Graph starts 70/101.
20. Maximum 30 existing edges reviewed.
21. Maximum 40 new candidates reviewed.
22. Maximum 20 relations approved.
23. Every approved relation passes G1–G10.
24. Causal proposals not promoted automatically.
25. Graph schema validation passes.
26. Before/after diff complete.
27. Rollback plan complete.
28. Graphify not run.
29. No EVK2.
30. No event insertion.
31. No Redis/reseed.
32. No commit/push/merge/deploy/publish.
33. Secret scan clean.

---

# 14. Stop conditions

Stop if:

1. file conflict or ambiguous processing authority;
2. annual coverage cannot be established from entry headers;
3. source explorer regression occurs;
4. relation requires identity/place merge;
5. candidate lacks exact quote or locator;
6. caps are reached;
7. graph schema validation fails;
8. researcher decision is required for relation application;
9. all outputs and tests complete.

Use `PARTIAL` when coverage update succeeds but graph application cannot proceed safely.

---

# 15. Direct instruction for Claude Code

> Execute `DAGHREGISTER_COVERAGE_UPDATE_AND_SELECTIVE_GRAPH_EVIDENCE_APPLICATION_PASS` from this canonical instruction. First inventory `docs/DR/DR1631-1634.md`, `DR1637.md`, `DR1644-1645.md`, the extensionless or ambiguously named `DR1643-1644`, and `DR1653.md`. Resolve file types, SHA-256, exact duplicates, year overlap, and processing authority without deleting or moving files. Update the annual coverage model and the existing Daghregister explorer at port 8089 using actual entry headers, not filenames alone. Do not double-index overlapping 1644 content or a duplicate DR1653. Preserve existing source-explorer behavior. Mark Register V3 as `APPROVED_EFFECTIVE_OVERLAY`. Create V4 only when new or corrected document witnesses justify it. Perform bounded, register-driven extraction from the new years. Build precise relation candidates with exact quotes, locators, documentary voice, identity/place risk, and competing interpretations. Review at most 30 existing edges and 40 new candidates; approve at most 20 relations only when gates G1–G10 and explicit decision cards pass. Do not create person nodes from titles, do not merge identities or places, and do not insert timeline events. Timeline remains 198. Graph begins at 70/101. Build a changeset, schema validation, diff, and rollback plan. Do not run `graphify update .`. Graphify may only end as `NOT_READY` or `READY_AWAITING_RESEARCHER_EXECUTION_APPROVAL`. Do not run Graphify, EVK2, reseed, Redis clear, commit, push, merge, deploy, or publish. Create artifacts 00–24, run 33 gates, and stop with a terminal status.

---

# 16. Terminal status

```text
PASS_C_SELECTIVE_GRAPH_APPLICATION_READY
PASS_C_SELECTIVE_GRAPH_APPLICATION_PARTIAL
PASS_C_SELECTIVE_GRAPH_APPLICATION_BLOCKED
PASS_C_SELECTIVE_GRAPH_APPLICATION_FAILED
```

`READY` means annual Daghregister coverage is updated and a selective, validated graph changeset is ready for researcher review. It does not mean Graphify has been executed.
