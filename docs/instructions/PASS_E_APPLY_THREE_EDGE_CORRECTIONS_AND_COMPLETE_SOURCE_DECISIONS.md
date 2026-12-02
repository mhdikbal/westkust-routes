# PASS E: APPLY THREE EDGE CORRECTIONS AND COMPLETE SOURCE DECISIONS

```text
CANONICAL_FILE_NAME = PASS_E_APPLY_THREE_EDGE_CORRECTIONS_AND_COMPLETE_SOURCE_DECISIONS.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_E_APPLY_THREE_EDGE_CORRECTIONS_AND_COMPLETE_SOURCE_DECISIONS.md
PASS_ID = APPLY_THREE_EDGE_CORRECTIONS_AND_COMPLETE_SOURCE_DECISIONS_PASS
VERSION = 1.0
INPUT_BASELINE = Pass D READY; graph 70/101; timeline 198; Register V4 160 rows; reviewed relations 0
EXPECTED_TERMINAL_STATUS = PASS_E_CORRECTIONS_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Purpose

This pass applies only corrections already supported by Pass D, records the remaining decisions, and prepares the next research backlog without reopening Pass C or Pass D.

Authorized actions:

```text
- apply date and locator metadata corrections to PP-000028, PP-000029, PP-000035;
- create a V4 correction overlay for verified metadata;
- update evidence-layer staging references affected by those corrections;
- record decisions for PP-000033 and PP-000034;
- record targeted follow-up for three Pass C topics missed by the prior numbering mismatch;
- run graph-data validation and prepare a Graphify readiness report.
```

Not authorized:

```text
- change relation subject, predicate, or object;
- apply any correction to PP-000033 or PP-000034;
- create reviewed relations;
- migrate evidence ontology into production graph;
- insert timeline events;
- merge identities or places;
- run graphify update;
- commit, push, merge, deploy, publish.
```

---

# 1. Effective decisions DC-D1–DC-D8

## DC-D1 — Three ready edge corrections

```text
DECISION = APPROVE_APPLICATION
TARGETS = PP-000028, PP-000029, PP-000035
NEW_ENTRY_DATE = 1637-02-13
NEW_SOURCE_LOCATOR = verified DR1637 passage / PDF page from Pass D matrix
RELATION_PAYLOAD = UNCHANGED
```

Apply only date and provenance/locator metadata. Preserve subject, predicate, object, relation type, and identity assignments.

## DC-D2 — PP-000033 and PP-000034

```text
DECISION = DEFER_AND_FLAG_UNSUPPORTED_PAYLOAD
```

Reason:

```text
Priaman and Sillida do not occur in the verified 13 February passage or the legacy locator.
```

Actions:

```text
- do not change date;
- do not change locator;
- do not change relation payload;
- mark SOURCE_SUPPORT_MISMATCH;
- place both edges in relation re-review queue;
- preserve current production values until a matching passage is found.
```

## DC-D3 — Register V4 correction overlay

```text
DECISION = APPROVE_ADDITIVE_V4_CORRECTION_OVERLAY
```

Include:

```text
- DR1637-L02 date corrected to 4 April 1637;
- parallel-witness status for DR1636/DR1637 L01–L04;
- PDF-to-printed-page offset = 14 where image verified;
- merged OCR tokens corrected only in clean-reading/editorial fields;
- source-form/diplomatic fields remain literal;
- original V4 remains read-only.
```

Do not create Register V5. Create a correction overlay with `supersedes_field_value`, `source`, `locator`, and `verification_status`.

## DC-D4 — Three unresolved Pass C topics

```text
DECISION = AUTHORIZE_BOUNDED_FOLLOW_UP_PLAN_ONLY
```

Topics:

```text
A. Jan–Feb 1631 and Aug–Nov 1633 coverage verification;
B. per-entry year assignment for 1643–1645;
C. DR1637 timeline-event recommendations.
```

This pass may create exact work cards and source/page targets but must not execute a new broad scan or add events.

## DC-D5 — Evidence-layer migration and UI

```text
DECISION = APPROVE_STAGING_PACKAGE_AND_UI_PROTOTYPE_SPEC_ONLY
PRODUCTION_MIGRATION = DEFERRED
```

The evidence package remains external and backward-compatible. Do not modify production graph schema or runtime 8089.

## DC-D6 — Additional image checks

```text
DECISION = AUTHORIZE_TWO_TARGETED_IMAGE_CHECKS_IF_LOCAL_PAGES_EXIST
```

Targets:

```text
- DR1637 PDF page 56;
- DR1636 PDF page 381.
```

Purpose:

```text
- confirm adjacent document continuation/boundary;
- determine whether old locators contain any passage relevant to PP-000033 or PP-000034;
- do not infer support if target place names remain absent.
```

If pages are unavailable or unreadable, mark `IMAGE_CHECK_BLOCKED`; do not expand scope.

## DC-D7 — Name policy

```text
DECISION = PRESERVE_SOURCE_FORMS_NO_MERGE
```

Rules:

```text
- image reading and OCR form remain separately recorded;
- Mahometcha is not silently normalized to Mahomelcha or other variants;
- merged OCR tokens are corrected only in clean reading;
- title holders remain mentions/candidates, not canonical persons;
- parallel witnesses do not increase lineage count.
```

## DC-D8 — DR1637 event recommendations

```text
DECISION = PREPARE_RECOMMENDATIONS_NO_INSERTION
```

Prepare recommendation cards for:

```text
- 13 February 1637 Panglima Indrapura letter;
- 4 April 1637 Priaman collective letter.
```

Each recommendation must state date precision, document witness, source passage, actors as mentions/candidates, place candidates, reason for inclusion, and identity risks.

Timeline remains 198.

---

# 2. Baseline lock and preflight

Before write:

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
TIMELINE_ROWS = 198
REVIEWED_RELATIONS = 0
REGISTER_V4_ROWS = 160
```

Verify the three target edges exist and record full before-state hashes.

Create rollback rows before applying changes.

If any target edge payload differs from Pass D audit, stop with `EDGE_BASELINE_DRIFT`.

---

# 3. Correction application schema

For each approved edge:

```text
edge_id
before_date
before_locator
before_provenance
before_payload_hash
after_date
after_locator
after_provenance
after_payload_hash
changed_fields
unchanged_fields
source_passage_id
image_verification_id
researcher_decision
rollback_record_id
```

Required invariants:

```text
subject unchanged
predicate unchanged
object unchanged
relation type unchanged
payload hash excluding metadata unchanged
only date/locator/provenance fields changed
```

---

# 4. Production graph write boundary

This pass authorizes a narrow graph-data metadata write for exactly three existing edges.

It does not authorize:

```text
new edge
new node
edge deletion
subject/object rewiring
relation predicate change
reviewed-status promotion
```

Graph counts after application must remain:

```text
70 nodes / 101 edges
```

Reviewed relations remain:

```text
0
```

---

# 5. Evidence-layer staging update

Update staging references so that:

```text
PP-000028, PP-000029, PP-000035 → corrected source/date metadata
PP-000033, PP-000034 → SOURCE_SUPPORT_MISMATCH
```

Do not convert any RelationAssertion into ReviewedRelation.

Evidence package schema version remains `1.0.0` unless a backward-compatible patch version is necessary. If changed, use `1.0.1`, not `2.0.0`.

---

# 6. V4 correction overlay fields

```text
overlay_id
target_register_row_id
target_field
previous_value
effective_value
correction_type
source_id
locator
image_verification_status
reason
researcher_decision
```

Correction types:

```text
DATE_CORRECTION
PARALLEL_WITNESS_FLAG
PAGE_OFFSET_CORRECTION
OCR_CLEAN_READING_CORRECTION
BOUNDARY_NOTE
```

Do not alter diplomatic source text.

---

# 7. Additional image checks

For DR1637 page 56 and DR1636 page 381 record:

```text
image_check_id
source_file
pdf_page
printed_page_if_visible
entry_date_if_visible
place_names_visible
relation_relevant_text
text_layer_match
result
requires_folio_check
```

Result values:

```text
SUPPORTS_EXISTING_PAYLOAD
DOES_NOT_SUPPORT_EXISTING_PAYLOAD
AMBIGUOUS
PAGE_UNAVAILABLE
IMAGE_UNREADABLE
```

No new source acquisition.

---

# 8. Event recommendation schema

```text
recommendation_id
proposed_event_date
proposed_title
document_witness_id
source_passage_ids
actor_mentions
place_candidates
event_type
reason_for_inclusion
provenance_status
identity_risks
place_risks
competing_interpretation
researcher_decision
```

Status:

```text
RECOMMENDED_NOT_INSERTED
```

---

# 9. Graphify readiness

After the three metadata corrections:

```text
GRAPHIFY_UPDATE = DO_NOT_RUN
```

Evaluate:

```text
production graph changed = metadata-only, three existing edges
schema validation = required
counts unchanged = required
runtime graph output = not regenerated
researcher Graphify execution approval = absent
```

Expected final status:

```text
GRAPHIFY_READY_AWAITING_RESEARCHER_EXECUTION_APPROVAL
```

only if graph data files used by Graphify actually changed and all validation passes. Otherwise:

```text
GRAPHIFY_NOT_REQUIRED_FOR_CURRENT_STORAGE_LAYER
```

Do not guess. Determine whether the corrected file is an input to Graphify.

---

# 10. Outputs

Create:

```text
outputs/apply-three-edge-corrections-and-complete-source-decisions-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_DC_D1_D8_EFFECTIVE_DECISIONS.csv
02_PREWRITE_BASELINE_AUDIT.md
03_THREE_EDGE_BEFORE_STATE.csv
04_THREE_EDGE_APPLIED_CHANGESET.json
05_THREE_EDGE_AFTER_VALIDATION.csv
06_TWO_DEFERRED_EDGE_REVIEW.md
07_REGISTER_V4_CORRECTION_OVERLAY.csv
08_ADDITIONAL_IMAGE_CHECKS.csv
09_EVIDENCE_LAYER_STAGING_UPDATE.json
10_EVENT_RECOMMENDATION_CARDS.md
11_FOLLOW_UP_COVERAGE_WORK_CARDS.md
12_GRAPH_SCHEMA_VALIDATION.md
13_GRAPHIFY_READINESS_DECISION.md
14_ROLLBACK_PACKAGE.json
15_BASELINE_INTEGRITY_AUDIT.md
16_RESEARCHER_DECISION_CARDS.md
17_PASS_TEST_REPORT.md
18_FINAL_PASS_E_REPORT.md
```

---

# 11. Gates

1. ACTIVE_PASS points to this Pass E instruction.
2. Target edges PP-000028/29/35 exist.
3. Deferred edges PP-000033/34 exist.
4. Before-state recorded.
5. Rollback rows prepared before write.
6. Three approved edges use 13 February 1637.
7. Exact corrected locator recorded.
8. Subject unchanged for all three.
9. Predicate unchanged for all three.
10. Object unchanged for all three.
11. No new edges.
12. No deleted edges.
13. Graph remains 70/101.
14. Reviewed relations remain 0.
15. PP-000033/34 unchanged.
16. PP-000033/34 flagged SOURCE_SUPPORT_MISMATCH.
17. V4 remains 160 rows.
18. V4 overlay is additive.
19. DR1637-L02 effective date = 4 April 1637.
20. Parallel witnesses add zero lineage.
21. Source forms remain literal.
22. Additional image checks bounded to two pages.
23. Timeline remains 198.
24. Event recommendations not inserted.
25. Evidence assertions not promoted.
26. Graph schema validation passes.
27. Graphify not run.
28. No identity/place merge.
29. No EVK2.
30. No reseed/Redis change.
31. No commit/push/merge/deploy/publish.
32. Secret scan clean.

---

# 12. Stop conditions

Stop if:

```text
- target graph baseline drift is detected;
- exact locator cannot be resolved;
- metadata-only invariant fails;
- PP-000033/34 would require payload change;
- runtime or Graphify execution becomes necessary;
- all outputs and gates complete.
```

---

# 13. Direct instruction for Claude Code

> Execute `APPLY_THREE_EDGE_CORRECTIONS_AND_COMPLETE_SOURCE_DECISIONS_PASS`. Apply only metadata date/locator/provenance corrections to PP-000028, PP-000029, and PP-000035, changing the effective entry date to 13 February 1637 using the Pass D image-verified passage. Preserve subject, predicate, object, relation type, and relation payload. Do not modify PP-000033 or PP-000034; flag both as `SOURCE_SUPPORT_MISMATCH` because Priaman and Sillida are absent from the verified passage and legacy locator. Approve an additive Register V4 correction overlay for DR1637-L02 date 4 April 1637, parallel-witness flags, page offset 14 where verified, and clean-reading OCR corrections without changing diplomatic source text. Preserve source-name variants without merge. Perform only the two targeted additional image checks for DR1637 page 56 and DR1636 page 381 if locally available. Prepare, but do not insert, event recommendations for the 13 February Panglima Indrapura letter and 4 April Priaman collective letter. Update the external evidence-layer staging references without creating ReviewedRelations. Keep graph counts 70/101, reviewed relations 0, and timeline 198. Determine whether corrected graph input files make Graphify ready for a later explicit execution approval, but do not run Graphify. Do not perform identity/place merges, EVK2, event insertion, reseed, Redis changes, commit, push, merge, deploy, or publish. Create artifacts 00–18, run 32 gates, and stop with a terminal status.

---

# 14. Terminal status

```text
PASS_E_CORRECTIONS_READY
PASS_E_CORRECTIONS_PARTIAL
PASS_E_CORRECTIONS_BLOCKED
PASS_E_CORRECTIONS_FAILED
```

`READY` means the three approved metadata corrections have been safely applied and validated, the two unsupported edges are deferred, and the next coverage/event work cards are ready. It does not mean Graphify has run or reviewed relations have been created.
