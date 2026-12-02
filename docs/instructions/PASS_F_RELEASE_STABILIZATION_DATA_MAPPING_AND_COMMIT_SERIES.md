# PASS F: RELEASE STABILIZATION, DATA MAPPING, AND COMMIT SERIES

```text
CANONICAL_FILE_NAME = PASS_F_RELEASE_STABILIZATION_DATA_MAPPING_AND_COMMIT_SERIES.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_F_RELEASE_STABILIZATION_DATA_MAPPING_AND_COMMIT_SERIES.md
PASS_ID = RELEASE_STABILIZATION_DATA_MAPPING_AND_COMMIT_SERIES_PASS
VERSION = 1.0
INPUT_BASELINE = Pass E READY; graph 70/101; timeline 198; Register V4 160 rows; evidence schema 1.0.1
EXPECTED_TERMINAL_STATUS = PASS_F_RELEASE_STABILIZATION_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Purpose

This pass answers four operational questions before committing:

1. Is the research pipeline still on track?
2. Are letters, diplomacy, trade, kinship, titles, offices, places, and events mapped at the correct ontology layer?
3. Which Pass E corrections should become effective in tracked source-of-truth files and the local explorer?
4. How should the accumulated work be split into reviewable commits without mixing research data, UI, tests, generated output, and runtime state?

This is a release-stabilization pass. It must not hide incomplete evidence behind a clean Git history.

---

# 1. Research-status diagnosis

## 1.1 On-track components

```text
SOURCE_EXPLORER = operational
DAGHREGISTER_COVERAGE = expanded
LETTER_REGISTER = V4 effective overlay, 160 rows
EVIDENCE_LAYER = schema 1.0.1, backward-compatible
TIMELINE = 198 CSV/DB
MAP_APP_TESTS = 371 tests, 0 failures, 4 skipped
BANDA_INTERACTION = browser-verified
GRAPH_BASELINE = 70 nodes / 101 edges
```

## 1.2 Research bottleneck

The project is not blocked by source scarcity alone. The main bottleneck is the gap between:

```text
rich source/document evidence
and
production graph relation model
```

Current graph status:

```text
locator-backed edges = 70/101
reviewed relations = 0/101
graph-timeline crosswalk = at least Pass C verified rows, far below 198
relation assertions = staging evidence, not production relations
```

Therefore the project remains on track only if commits preserve this distinction. Do not market the graph as complete or reviewed.

---

# 2. Researcher decisions for Pass E outputs

## F-D1 — Apply three corrections to source-of-truth graph data

```text
DECISION = APPROVE
EDGES = PP-000028, PP-000029, PP-000035
DATE = 1637-02-13
LOCATOR = Pass D image-verified locator
PAYLOAD = unchanged
```

The new Pass E projection is not enough. Determine the actual tracked source-of-truth file that generates or feeds the explorer projection. Apply the corrections there only if identified unambiguously.

If no tracked upstream generator/source exists:

```text
STATUS = BLOCKED_BY_MISSING_UPSTREAM_GENERATOR
```

Do not treat a copied runtime projection as the sole authoritative source.

## F-D2 — PP-000033 and PP-000034

```text
DECISION = KEEP_UNCHANGED
STATUS = SOURCE_SUPPORT_MISMATCH
```

Do not correct, delete, or redirect these edges in this pass. Add them to a relation re-review queue.

## F-D3 — Runtime 8089

```text
DECISION = UPDATE_ONLY_AFTER_TRACKED_SOURCE_AND_TESTS
```

A runtime swap is permitted only after:

```text
- tracked source-of-truth correction exists;
- generated projection matches the tracked correction;
- graph count remains 70/101;
- source explorer and graph regression tests pass;
- rollback package exists.
```

If runtime data is not generated from tracked source, report the architecture defect and do not swap.

## F-D4 — Event recommendations

```text
13 February 1637 Panglima Indrapura letter = RECOMMENDED_NOT_INSERTED
4 April 1637 Priaman collective letter = RECOMMENDED_NOT_INSERTED
```

Timeline remains 198 in this pass.

## F-D5 — Graphify

```text
DEFAULT = DO_NOT_RUN
```

Graphify may be run only if all conditions in Section 10 pass. A metadata correction in a projection file that Graphify does not consume is not a reason to run Graphify.

---

# 3. Mandatory worktree audit before any commit

Record:

```text
git status --short
git diff --stat
git diff --name-status
git diff --check
git ls-files --others --exclude-standard
```

Classify every changed/untracked file into exactly one bucket:

```text
A_SOURCE_RESEARCH_DATA
B_SOURCE_DOCUMENTS
C_APPLICATION_CODE
D_TESTS
E_UI_TEMPLATE_STYLE
F_INSTRUCTIONS_AND_DECISION_OVERLAYS
G_GENERATED_OUTPUT_TRACKED
H_GENERATED_OUTPUT_UNTRACKED
I_RUNTIME_COPY
J_LOG_CACHE_TEMP_SECRET
K_UNRELATED_OR_PREEXISTING
```

No file may be committed without a bucket, provenance, owning pass, and commit target.

Fields:

```text
path
bucket
owning_pass
why_changed
source_of_truth
tracked_before
should_commit
commit_group
risk
validation
```

---

# 4. Data-mapping audit

Map the research data at the correct entity level.

## 4.1 Document and source layer

```text
SourceVolume
SourceFile
DocumentWitness
DocumentSegment
SourcePassage
TranslationLayer
DocumentaryVoice
```

Every collected/located letter must map to a `DocumentWitness`, not directly to a person-person edge.

## 4.2 Actor and office layer

```text
NamedPersonCandidate
ActorMention
TitleLexeme
TitleOccurrence
OfficeOccurrence
CollectiveBodyAssertion
SenderAssertion
RecipientAssertion
```

Rules:

```text
- title is not person;
- office holder is not canonical identity without evidence;
- collective sender is not one fictional actor;
- name variants remain source forms until adjudicated;
- L1/L2/L3 title layers remain explicit.
```

## 4.3 Place layer

```text
PlaceCandidate
PlaceMention
PlaceRole
PlaceRelationAssertion
```

Place relation types must be precise:

```text
ROUTE_TO
VOYAGE_STOP_AT
LETTER_SENT_FROM
LETTER_SENT_TO
TRADE_WITH
CLAIMED_AUTHORITY_OVER
REPORTED_SUBORDINATION_TO
MILITARY_ACTION_AT
KINSHIP_LINKED_COURT_AT
NEAR_OR_ADJACENT_TO
```

Do not use a generic place-to-place `RELATED_TO`.

TP-C002 remains Tiku candidate. TP-C004 and FORT:15 remain unmerged Indrapura candidates.

## 4.4 Diplomacy, trade, kinship, and political relations

Use distinct assertion classes:

```text
DiplomaticAssertion
CommercialAssertion
KinshipAssertion
AuthorityAssertion
MilitaryAssertion
DocumentTransmissionAssertion
```

Recommended predicates:

### Diplomacy

```text
SENT_LETTER_TO
RECEIVED_LETTER_FROM
SENT_ENVOY_TO
RECEIVED_ENVOY_FROM
REQUESTED_ASSISTANCE_FROM
NEGOTIATED_WITH
ACKNOWLEDGED_BY
REFUSED_RECOGNITION_OF
```

### Trade

```text
TRADED_WITH
REQUESTED_TRADE_ACCESS_FROM
GRANTED_TRADE_ACCESS_TO
CLAIMED_MONOPOLY_OVER
SUPPLIED_COMMODITY_TO
PURCHASED_COMMODITY_FROM
```

### Kinship

```text
REPORTED_CHILD_OF
REPORTED_SIBLING_OF
REPORTED_SPOUSE_OF
CLAIMED_DYNASTIC_DESCENT_FROM
```

Kinship predicates remain `RelationAssertion` until identity and passage gates pass.

### Authority and office

```text
CLAIMED_TITLE
HELD_OFFICE_REPORTEDLY
APPOINTED_AS_REPORTEDLY
ACTED_ON_BEHALF_OF
MEMBER_OF_COUNCIL
MEMBER_OF_COLLECTIVE_SENDER
```

### Military

```text
REQUESTED_MILITARY_AID_FROM
SENT_TROOPS_TO
ATTACKED_AT
DEFENDED_PLACE
REPORTED_KILLED_BY
```

Chronological succession alone does not establish causality.

## 4.5 Evidence status per assertion

```text
SOURCE_ASSERTION_ONLY
IMAGE_VERIFIED_ASSERTION
IDENTITY_UNRESOLVED
PLACE_UNRESOLVED
STAGING_ASSERTION
REVIEWED_RELATION_CANDIDATE
REVIEWED_RELATION
REJECTED
```

---

# 5. Letter-corpus reconciliation

Use Register V4 plus correction overlay as authority.

Required summary:

```text
register rows
COLLECTED
LOCATED
PARTIAL_WITNESS
NOT_ACQUIRED
letters with safe boundaries
letters with literal sender
letters with literal recipient
letters with translation status
letters linked to timeline events
letters represented in graph evidence layer
```

Audit at minimum:

```text
- 19 March 1668 Raja Minangkabau letter;
- 19 March 1668 collective coastal letter;
- DR1670-L01;
- context/letters 1671;
- 3 November 1672 collective Indrapura letter;
- three letters of 20 June 1673;
- 13 February 1637 Panglima Indrapura letter;
- 4 April 1637 Priaman collective letter;
- Indrapura/Raja Parampoean 1691–1695 witnesses;
- EIC 1686 letters;
- Potts “29th” and item 11256 gaps.
```

Each witness must have one of:

```text
MAPPED_TO_EVIDENCE_LAYER
MAPPED_TO_TIMELINE_ONLY
MAPPED_TO_SOURCE_EXPLORER_ONLY
PENDING_BOUNDARY
NOT_ACQUIRED
```

---

# 6. Place and route reconciliation

Create a place-relation matrix with:

```text
subject_place
predicate
object_place
document_witness
source_passage
voice
verification_status
temporal_scope
commercial_or_diplomatic_or_military
identity/place risk
production_graph_status
```

Audit named places already central to the project:

```text
Painan
Padang
Tiku
Pariaman
Indrapura
Sillida/Salida
Barus
Silebar/Bengkulu
Aceh
Minangkabau/Manincabo
Pagger Oedjong
Pulau Cingkuk/Cingkuak
York Fort
```

No place merge based on spelling or geographic intuition alone.

---

# 7. Commit policy

## 7.1 General rules

```text
- no blanket `git add .`;
- no commit containing runtime logs, caches, secrets, database dumps, screenshots unless intentionally versioned;
- no commit combining source data, UI, tests, and generated output without necessity;
- no commit until required tests for that group pass;
- preserve pre-existing unrelated changes outside this work.
```

## 7.2 Proposed commit series

Commit only groups that actually have tracked changes.

### Commit 1 — Source corpus and coverage

```text
chore(sources): add Daghregister volumes and coverage metadata
```

May include:

```text
docs/DR source Markdown/PDF additions intentionally tracked
source registry/coverage metadata
source-explorer data configuration
```

Must exclude runtime logs and generated output packages.

### Commit 2 — Letter register and evidence decisions

```text
data(evidence): approve letter register V4 and correction overlays
```

May include:

```text
Register V4
V4 correction overlay
letter/document witness records
parallel-witness flags
source-boundary corrections
```

### Commit 3 — Timeline EIC layer

```text
data(timeline): apply sourced EIC events to research timeline
```

Only if the 198-row CSV changes are still uncommitted. Include tests proving 198 rows and source provenance. Database state is never committed.

### Commit 4 — Evidence ontology

```text
feat(evidence): add backward-compatible evidence-layer schema
```

Include:

```text
ontology spec
JSON Schema
evidence package model
validators/tests
```

Do not include production graph relation changes.

### Commit 5 — Three graph metadata corrections

```text
data(graph): correct three 1637 edge dates and provenance
```

Include only source-of-truth corrections for PP-000028, PP-000029, PP-000035 plus tests/rollback metadata if tracked.

### Commit 6 — Banda interaction UX

```text
fix(map): add collision-aware Banda Sapuluah interactions
```

Include application code and directly related tests only.

### Commit 7 — Map test and provenance cleanup

```text
fix(map): resolve host paths and preserve timeline provenance warning
```

Include enclave path fix, tooltip policy, provenance warning, and relevant tests. If already included in another atomic commit, do not duplicate.

### Commit 8 — Source explorer UI

```text
feat(sources): expand Daghregister and Plakaatboek explorer
```

Include source UI code, registry wiring, and tests. Do not include source files if Commit 1 already contains them.

### Commit 9 — Documentation and handoff

```text
docs(research): record release baseline and research limitations
```

Include canonical documentation required by the repository. Do not commit all `outputs/` automatically.

## 7.3 Commit dependency order

```text
1 source corpus
2 evidence register
3 timeline data
4 evidence ontology
5 graph metadata corrections
6 map UX
7 map/provenance fixes
8 source explorer UI
9 documentation
```

Reorder only when Git dependencies require it, and record the reason.

---

# 8. Commit execution gates

Before each commit:

```text
- list exact paths;
- show staged diff stat;
- show staged name-status;
- run `git diff --cached --check`;
- run group-specific tests;
- ensure no secret/log/cache/runtime artifacts;
- ensure commit message matches content;
- record pre-commit HEAD and resulting commit hash.
```

Before first commit create:

```text
outputs/release-stabilization-and-commit-series-v1/<timestamp>/precommit_worktree.patch
outputs/release-stabilization-and-commit-series-v1/<timestamp>/untracked_inventory.txt
```

The patch is a safety artifact, not necessarily committed.

---

# 9. Handling pre-existing and unrelated changes

Do not discard or rewrite unrelated user work.

For files containing mixed changes:

```text
- use path-specific or hunk-specific staging;
- if hunk staging is unsafe in automation, mark COMMIT_BLOCKED_MIXED_FILE;
- do not reset the file;
- do not use checkout/restore on user changes.
```

If a clean atomic series cannot be produced without altering unrelated work, stop at a commit plan and researcher decision cards.

---

# 10. Graphify decision

Graphify is not automatically required by Pass E.

Determine:

```text
G1 Which tracked source file is the true Graphify input?
G2 Did this pass change that input?
G3 Does graph.json derive from that input?
G4 Is graph.json tracked and expected to be regenerated?
G5 Are schema and counts validated before generation?
G6 Is the exact generated diff bounded and reviewable?
```

Outcomes:

### A. Source-of-truth changed and Graphify consumes it

```text
GRAPHIFY_READY_FOR_SEPARATE_EXECUTION_APPROVAL
```

Do not run in this pass. Produce exact command, expected outputs, tests, and rollback.

### B. Corrected projection is not consumed by Graphify

```text
GRAPHIFY_NOT_REQUIRED_FOR_CURRENT_CORRECTION
```

Do not run.

### C. Generator/source-of-truth missing

```text
GRAPH_PIPELINE_BLOCKED_MISSING_UPSTREAM_GENERATOR
```

Do not commit a runtime-only correction as durable architecture without decision.

---

# 11. Runtime 8089 and generated projections

A runtime swap is separate from commits.

Do not treat `outputs/.../runtime` as source-of-truth.

If tracked application data is corrected:

1. build a new runtime copy;
2. run regression tests on a staging port;
3. verify graph 70/101 and source explorer;
4. perform one swap;
5. preserve rollback runtime;
6. record runtime hash and PID;
7. do not commit runtime logs.

---

# 12. Release readiness matrix

Create statuses:

```text
READY_TO_COMMIT
READY_TO_COMMIT_WITH_LIMITATION
BLOCKED_MIXED_CHANGES
BLOCKED_MISSING_SOURCE_OF_TRUTH
BLOCKED_TEST_FAILURE
DEFERRED_RESEARCH_DECISION
NOT_APPLICABLE
```

Evaluate:

```text
source corpus
letter register
timeline data
evidence ontology
graph corrections
map UX
source explorer
runtime swap
Graphify
documentation
```

---

# 13. Outputs

Create:

```text
outputs/release-stabilization-and-commit-series-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_WORKTREE_CHANGE_INVENTORY.csv
02_PREEXISTING_AND_UNRELATED_CHANGES.csv
03_SOURCE_OF_TRUTH_MAP.md
04_RESEARCH_DATA_LAYER_MATRIX.csv
05_LETTER_CORPUS_RECONCILIATION.csv
06_PLACE_RELATION_MATRIX.csv
07_DIPLOMACY_TRADE_KINSHIP_ASSERTION_MATRIX.csv
08_GRAPH_MAPPING_PROGRESS.md
09_PASS_E_CORRECTION_APPLICATION_AUDIT.md
10_GRAPH_PIPELINE_AND_GRAPHIFY_DECISION.md
11_RUNTIME_8089_APPLICATION_DECISION.md
12_COMMIT_SERIES_PLAN.md
13_COMMIT_PATH_MANIFEST.csv
14_COMMIT_VALIDATION_MATRIX.csv
15_RELEASE_READINESS_MATRIX.csv
16_RESEARCHER_DECISION_CARDS.md
17_PRECOMMIT_BASELINE_AND_PATCH.md
18_PASS_TEST_REPORT.md
19_FINAL_STABILIZATION_REPORT.md
20_COMMIT_EXECUTION_LOG.md
```

If commits are authorized and safe, `20_COMMIT_EXECUTION_LOG.md` records each commit. If not, it records `NOT_EXECUTED` and the blocker.

---

# 14. Tests and gates

1. ACTIVE_PASS points to this Pass F instruction.
2. Worktree inventory covers every changed/untracked file.
3. Every file has one bucket and owning pass.
4. Pre-existing unrelated changes identified.
5. No blanket git add.
6. Source-of-truth for graph projection identified or blocker stated.
7. Pass E three-edge projection reconciled.
8. PP-000033/34 remain unchanged.
9. Graph remains 70/101 before any authorized metadata application.
10. Timeline remains 198.
11. Letter Register V4 remains 160 plus additive overlay.
12. All letter statuses reconciled.
13. Diplomacy/trade/kinship predicates are distinct.
14. Place relations use precise predicates.
15. No title/person merge.
16. No identity/place merge.
17. No new event insertion.
18. Evidence assertions are not reviewed relations.
19. Commit groups are atomic and path-explicit.
20. Each proposed commit has required tests.
21. Secrets/logs/caches excluded.
22. Runtime copies identified as non-authoritative.
23. Graphify outcome is A, B, or C from Section 10.
24. Graphify not run in this pass.
25. No force reset/restore of user changes.
26. `git diff --check` or staged equivalent passes for committed groups.
27. Existing 371-test map suite status preserved where relevant.
28. Source explorer regressions tested where relevant.
29. No database reseed or Redis change.
30. Commit execution occurs only for groups marked READY_TO_COMMIT.
31. No push/merge/deploy/publish.
32. Secret scan clean.

---

# 15. Stop conditions

Stop before commits if:

```text
- source-of-truth cannot be identified;
- files contain inseparable unrelated changes;
- tests fail;
- commit path set includes secrets/logs/runtime state;
- Git baseline drift occurs during the pass;
- research decision is required.
```

If commits are safe and no blocker exists, execute the atomic commit series locally. Do not push.

---

# 16. Direct instruction for Claude Code

> Execute `RELEASE_STABILIZATION_DATA_MAPPING_AND_COMMIT_SERIES_PASS`. Treat Pass E as ready but not yet live in the explorer. First inventory every changed and untracked file and classify it by research data, source documents, application code, tests, UI, canonical instructions/decisions, generated output, runtime copy, temporary/log/secret, or unrelated pre-existing work. Do not use `git add .` and do not discard user changes. Reconcile all source documents and letters through Register V4 and its correction overlay. Produce explicit matrices for documents, actor mentions, titles/offices, places, diplomacy, commerce, kinship, authority, military assertions, timeline links, and graph status. Preserve the distinction between RelationAssertion and ReviewedRelation. Approve applying the Pass E metadata corrections only to PP-000028, PP-000029, and PP-000035 in the real tracked source-of-truth if it can be identified unambiguously; keep PP-000033 and PP-000034 unchanged and flagged `SOURCE_SUPPORT_MISMATCH`. Do not treat a runtime projection as durable source-of-truth. Determine whether Graphify consumes the corrected source. Do not run Graphify; classify it as ready for a separate approval, not required, or blocked by a missing upstream generator. Build a reviewable commit series separating source corpus, evidence register, timeline data, evidence ontology, graph metadata corrections, Banda UX, map/provenance fixes, source explorer UI, and documentation. Run group-specific tests and commit only groups marked `READY_TO_COMMIT`, using path-specific staging. Record every commit hash. Do not push, merge, deploy, publish, reseed, clear Redis, create identity/place merges, insert events, create EVK2, or promote evidence assertions to reviewed relations. Create artifacts 00–20, run 32 gates, and finish with a terminal status.

---

# 17. Terminal status

```text
PASS_F_RELEASE_STABILIZATION_READY
PASS_F_RELEASE_STABILIZATION_PARTIAL
PASS_F_RELEASE_STABILIZATION_BLOCKED
PASS_F_RELEASE_STABILIZATION_FAILED
```

`READY` means the data model and source mappings are reconciled, safe commits have been created locally, and unresolved research/Graphify/runtime items are explicitly separated. It does not mean anything has been pushed or deployed.
