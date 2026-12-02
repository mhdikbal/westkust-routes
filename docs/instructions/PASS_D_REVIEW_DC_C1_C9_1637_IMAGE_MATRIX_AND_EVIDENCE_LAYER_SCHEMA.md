# PASS D: REVIEW DC-C1–C9, 1637 IMAGE-VERIFICATION MATRIX, AND COMPATIBLE EVIDENCE-LAYER SCHEMA

```text
CANONICAL_FILE_NAME = PASS_D_REVIEW_DC_C1_C9_1637_IMAGE_MATRIX_AND_EVIDENCE_LAYER_SCHEMA.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_D_REVIEW_DC_C1_C9_1637_IMAGE_MATRIX_AND_EVIDENCE_LAYER_SCHEMA.md
PASS_ID = REVIEW_DC_C1_C9_1637_IMAGE_MATRIX_AND_EVIDENCE_LAYER_SCHEMA_PASS
VERSION = 1.0
INPUT_BASELINE = Pass C PARTIAL; graph 70/101; timeline 198; Register V4 160 rows; reviewed relations 0
EXPECTED_TERMINAL_STATUS = PASS_D_EVIDENCE_LAYER_SCHEMA_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Purpose

This pass does not repeat Pass C. It resolves the remaining researcher-decision layer and produces a technically compatible evidence layer before any production graph change.

Required outputs:

1. a cleaned decision register for DC-C1–DC-C9;
2. an exact image-verification matrix for the 1637 letters and five legacy edges;
3. a backward-compatible evidence-layer ontology and JSON Schema;
4. mapping of all 28 Pass C candidates into the evidence layer;
5. a validated, unapplied correction package for five legacy edge dates;
6. a clear Graphify readiness decision.

---

# 1. Authoritative inputs

Read, in this order:

```text
1. docs/instructions/ACTIVE_PASS.json
2. this canonical instruction file
3. outputs/daghregister-coverage-and-selective-graph-application-v1/20261201T235343WIB/23_FINAL_PASS_C_REPORT.md
4. outputs/daghregister-coverage-and-selective-graph-application-v1/20261201T235343WIB/13_RELATION_DECISION_CARDS.md
5. outputs/daghregister-coverage-and-selective-graph-application-v1/20261201T235343WIB/09_REGISTER_V3_APPROVAL.md
6. Register V4 produced by Pass C
7. Pass C artifacts 07, 08, 11, 12, 14, 16, 17, 18, 19, 20, and 21
8. graph baseline files that contain PP-000028, PP-000029, PP-000033, PP-000034, PP-000035
9. DR1637 Markdown/PDF and its processing-authority/parallel-witness files
```

Do not search for an alternative instruction file. Do not edit Pass C artifacts.

---

# 2. Baseline lock

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
REVIEWED_RELATIONS = 0
TIMELINE_ROWS = 198
REGISTER_V3_ROWS = 154
REGISTER_V4_ROWS = 160
PASS_C_CANDIDATES = 28
PASS_C_APPROVED_RELATIONS = 0
GRAPHIFY = NOT_RUN
```

No production graph write is authorized in this pass.

---

# 3. Cleaned decision register DC-C1–DC-C9

The original cards remain historical records. Create a cleaned effective-decision overlay. First copy the original wording of every DC-C1–DC-C9 card verbatim into an audit column. Then apply the effective decisions below.

## DC-C1 — Evidence-layer schema expansion

```text
DECISION = APPROVE_STAGING_EVIDENCE_LAYER
PRODUCTION_GRAPH_MIGRATION = NOT_APPROVED
RATIONALE = current person/place graph cannot safely represent title holders, collective senders, documents, passages, or reported actors
```

The expanded layer must be additive, optional, and backward-compatible.

## DC-C2 — Twenty-eight Pass C relation cards

```text
DECISION = MAP_ALL_TO_EVIDENCE_ONTOLOGY
BULK_RELATION_APPROVAL = REJECTED
```

Each card must become one of:

```text
RELATION_ASSERTION
EVENT_WITNESS_LINK
SENDER_ASSERTION
RECIPIENT_ASSERTION
TITLE_OCCURRENCE
OFFICE_OCCURRENCE
ACTOR_MENTION
PLACE_MENTION
SOURCE_WITNESS_LINK
REJECTED_AS_NON_RELATION
STILL_UNREPRESENTABLE
```

No card becomes a reviewed production relation automatically.

## DC-C3 — Register V4

```text
DECISION = APPROVE_EFFECTIVE_OVERLAY
REGISTER_V4_ROWS = 160
LEGACY_REGISTERS = READ_ONLY
```

V4 must preserve all 154 V3 rows unless a row is explicitly superseded with provenance.

## DC-C4 — Legacy edge-date corrections

```text
DECISION = APPROVE_VALIDATED_CHANGESET_PREPARATION_ONLY
TARGET_EDGES = PP-000028, PP-000029, PP-000033, PP-000034, PP-000035
OLD_DATE = 1636
PROPOSED_DATE = 1637-02-13
PRODUCTION_APPLICATION = NOT_APPROVED_IN_THIS_PASS
```

The relation payload must remain unchanged. If subject, object, predicate, or historical meaning changes, stop and reclassify as a relation-review problem.

## DC-C5 — Parallel-witness authority

```text
DECISION = APPROVE_PROVISIONAL_PROCESSING_AUTHORITY
INDEPENDENT_LINEAGE_INCREMENT = 0
```

Separate files with substantially overlapping content are parallel witnesses, not automatically independent evidence lineages.

## DC-C6 — 1637 image verification

```text
DECISION = AUTHORIZE_TARGETED_IMAGE_VERIFICATION
```

Required targets:

```text
A. Panglima Indrapura letter to Governor-General, entry dated 13 February 1637
B. collective letter of nineteen senders from Priaman, April 1637
C. exact source passage supporting each of the five legacy edge corrections
D. at least one worked example used in the ontology documentation
```

## DC-C7 — Timeline crosswalk

```text
DECISION = APPROVE_CROSSWALK_UPDATE_ONLY
TIMELINE_EVENT_INSERTION = PROHIBITED
TIMELINE_ROWS = 198
```

Evidence links may be added to existing events. New event candidates remain recommendations.

## DC-C8 — Source-explorer and evidence UI

```text
DECISION = APPROVE_UI_SPECIFICATION_ONLY
RUNTIME_DEPLOYMENT = NOT_APPROVED
```

Prepare controls for Document Witnesses, Source Passages, Title Occurrences, Relation Assertions, and Reviewed Relations. Assertions must be visually distinct from reviewed relations.

## DC-C9 — Graphify

```text
DECISION = GRAPHIFY_NOT_READY
GRAPHIFY_UPDATE = PROHIBITED
```

Graphify can only become `READY_AWAITING_RESEARCHER_EXECUTION_APPROVAL` after an exact production diff is separately approved.

## Decision-register fields

```text
decision_id
original_card_text
effective_decision
scope
authorized_actions
prohibited_actions
dependencies
application_status
researcher_follow_up
```

---

# 4. Evidence-layer design principles

## 4.1 Compatibility

The evidence layer must not break current graph consumers.

Rules:

```text
- existing 70 nodes and 101 edges remain valid without modification;
- evidence objects live in a separate namespace/package;
- existing node IDs and edge IDs are immutable;
- production graph files do not need new mandatory fields;
- evidence references may point to existing graph objects;
- legacy UI may ignore the evidence package safely;
- new UI may overlay evidence without presenting it as reviewed graph truth.
```

## 4.2 Namespaces

```text
DOC:       DocumentWitness
SEG:       DocumentSegment
PASS:      SourcePassage
SND:       SenderAssertion
RCP:       RecipientAssertion
TLEX:      TitleLexeme
TOCC:      TitleOccurrence
OOCC:      OfficeOccurrence
CBODY:     CollectiveBodyAssertion
AMENT:     ActorMention
PMENT:     PlaceMention
EWL:       EventWitnessLink
RA:        RelationAssertion
SWL:       SourceWitnessLink
RR:        ReviewedRelation
```

Do not reuse `PP-*`, `TP-*`, `FORT:*`, or event IDs for evidence objects.

## 4.3 Core object types

### DocumentWitness

```text
document_witness_id
source_volume_id
entry_date
source_type
boundary_status
translation_status
documentary_voice_summary
source_path
printed_page_range
pdf_page_range
markdown_line_range
verification_status
```

### DocumentSegment

```text
document_segment_id
document_witness_id
segment_type
start_locator
end_locator
documentary_voice
verification_status
```

`segment_type`:

```text
VOC_COVER_NOTE
LOCAL_TRANSLATED_BODY
LETTER_OPENING
LETTER_BODY
LETTER_CLOSING
ENDORSEMENT
VOC_NARRATION_RESUMED
EDITORIAL_HEADING
```

### SourcePassage

```text
source_passage_id
document_segment_id
exact_quote
clean_reading
locator
pdf_image_verified
requires_folio_check
```

### ActorMention

```text
actor_mention_id
source_passage_id
source_form
mention_type
linked_actor_candidate_id_or_null
identity_status
editorial_normalization_or_null
```

`mention_type`:

```text
NAMED_PERSON
TITLE_HOLDER
OFFICE_HOLDER
COLLECTIVE_ACTOR
PRONOMINAL_OR_UNRESOLVED
EDITORIAL_ONLY
```

### TitleLexeme

```text
title_lexeme_id
source_forms
title_layer
semantic_status
official_local_title_status
```

### TitleOccurrence

```text
title_occurrence_id
source_passage_id
title_lexeme_id
holder_mention_id_or_null
documentary_voice
translation_mediation
occurrence_status
```

### SenderAssertion / RecipientAssertion

```text
assertion_id
document_witness_id
actor_mention_id
source_passage_id
literal_status
collective_group_id_or_null
verification_status
```

### RelationAssertion

```text
relation_assertion_id
subject_ref
predicate
object_ref
source_passage_ids
document_witness_id
documentary_voice
temporal_scope
claim_directness
verification_status
identity_risk
place_risk
competing_interpretation
assertion_status
```

### ReviewedRelation

```text
reviewed_relation_id
subject_graph_id
predicate
object_graph_id
supporting_relation_assertion_ids
validity_start
validity_end
researcher_decision
review_status
```

A ReviewedRelation must never point directly to unresolved mentions.

## 4.4 Precision predicates

Allowed evidence predicates:

```text
SENT_LETTER_TO
RECEIVED_LETTER_FROM
MEMBER_OF_COLLECTIVE_SENDER
SIGNED_OR_MARKED_DOCUMENT
MENTIONED_IN
REPORTED_BY
CLAIMED_TITLE
HELD_OFFICE_REPORTEDLY
SENT_ENVOY_TO
RECEIVED_ENVOY_FROM
REQUESTED_FROM
LOCATED_AT
REFERRED_TO_PLACE
PARTICIPATED_IN_REPORTEDLY
WITNESSED_BY_SOURCE
PARALLEL_WITNESS_OF
TRANSLATES_OR_SUMMARIZES
```

Prohibited:

```text
RELATED_TO
```

Causal predicates are excluded from this pass.

---

# 5. JSON Schema compatibility requirements

Create a Draft 2020-12 JSON Schema with:

```text
$defs for every object type
oneOf for evidence object types
required IDs and provenance fields
additionalProperties = false for stable core structures
nullable candidate links where identity is unresolved
enum controls for statuses and documentary voice
pattern constraints for namespaces
```

Package structure:

```json
{
  "schema_version": "1.0.0",
  "baseline": {
    "graph_nodes": 70,
    "graph_edges": 101,
    "timeline_rows": 198
  },
  "documents": [],
  "segments": [],
  "passages": [],
  "mentions": [],
  "title_lexemes": [],
  "title_occurrences": [],
  "sender_assertions": [],
  "recipient_assertions": [],
  "relation_assertions": [],
  "event_witness_links": [],
  "source_witness_links": [],
  "reviewed_relations": []
}
```

Compatibility tests:

```text
- empty evidence package validates;
- current graph loads with no evidence package;
- evidence package can reference current graph IDs;
- unresolved mentions validate without graph IDs;
- no evidence relation is counted as a production graph edge;
- serialization is deterministic;
- duplicate IDs fail validation;
- dangling internal evidence references fail validation;
- dangling production graph references are reported, not silently accepted.
```

---

# 6. 1637 image-verification matrix

Create a matrix with one row per target page/passage. Exact PDF pages must come from Pass C decision cards and source mapping, not guesses.

## Required columns

```text
verification_id
target_document
source_file
processing_authority
parallel_witness_file
entry_date_expected
printed_page_expected
pdf_page_expected
markdown_locator
purpose
expected_source_forms
checks_required
image_quality
image_opened
entry_date_visible
document_boundary_visible
source_forms_verified
text_layer_matches_image
divergence_summary
diplomatic_reading_status
clean_reading_status
requires_folio_check
linked_edge_ids
verification_result
reviewer_note
```

## Mandatory target groups

### IMG-1637-A — Panglima Indrapura letter

Purpose:

```text
verify entry date 13 February 1637
verify letter/document boundary
verify Panglima/Indrapura source forms
verify addressee or VOC cover-note formulation
support or reject five edge-date corrections
```

Expected linked edges:

```text
PP-000028
PP-000029
PP-000033
PP-000034
PP-000035
```

### IMG-1637-B — Priaman collective letter

Purpose:

```text
verify April 1637 entry date
verify nineteen-sender structure
verify whether names/titles are literal
verify collective body and letter boundary
```

### IMG-1637-C — Ontology worked example

Choose one passage that demonstrates:

```text
DocumentWitness
SourcePassage
ActorMention
TitleOccurrence or OfficeOccurrence
RelationAssertion
```

The worked example must not require identity merge.

## Verification results

```text
IMAGE_VERIFIED
IMAGE_PARTIALLY_VERIFIED
TEXT_LAYER_ONLY
AMBIGUOUS_READING
PAGE_NOT_AVAILABLE
REQUIRES_HIGHER_RESOLUTION
```

## Diplomatic discipline

Keep separate:

```text
image reading
text-layer reading
diplomatic transcription
clean reading
normalization
interpretation
```

Do not silently expand abbreviations or normalize personal names.

---

# 7. Five-edge correction matrix

For each edge create one row:

```text
edge_id
edge_exists
old_date
proposed_date
subject_id
predicate
object_id
relation_payload_hash_before
source_passage_id
exact_quote
markdown_locator
pdf_page
entry_date_image_verified
documentary_voice
relation_payload_unchanged
correction_scope
rollback_value
C1
C2
C3
C4
C5
C6
C7
final_readiness
```

`final_readiness`:

```text
READY_FOR_RESEARCHER_APPROVAL
NOT_READY_SOURCE_MISMATCH
NOT_READY_PAYLOAD_CHANGE
NOT_READY_IMAGE_UNVERIFIED
```

Do not apply corrections in this pass.

---

# 8. Mapping the twenty-eight candidates

Every Pass C candidate must have exactly one primary mapping:

```text
RELATION_ASSERTION
EVENT_WITNESS_LINK
DOCUMENT_SENDER_ASSERTION
DOCUMENT_RECIPIENT_ASSERTION
TITLE_OCCURRENCE
OFFICE_OCCURRENCE
ACTOR_MENTION
PLACE_MENTION
SOURCE_WITNESS_LINK
REJECTED_AS_NON_RELATION
STILL_UNREPRESENTABLE
```

Required fields:

```text
candidate_id
original_subject
original_predicate
original_object
source_passage_id
primary_mapping
secondary_mapping_or_null
ontology_object_ids
identity_risk
place_risk
reviewed_relation_potential
next_decision_required
```

No bulk approval. `reviewed_relation_potential` is not approval.

---

# 9. UI evidence-layer compatibility

Prepare specification only. Do not deploy.

Filters:

```text
Document witnesses
Source passages
Actor mentions
Title occurrences
Office occurrences
Relation assertions
Reviewed relations
```

Visual contract:

```text
RelationAssertion = dotted/dashed, evidence-layer badge
ReviewedRelation = solid, reviewed badge
Unresolved ActorMention = no person avatar and no canonical-person styling
TitleOccurrence = title badge, not person node
DocumentWitness = document icon/panel
```

Evidence drawer:

```text
source form
exact quote
locator
documentary voice
verification status
identity risk
place risk
competing interpretation
review decision
```

---

# 10. Register V4 integrity

Verify:

```text
V4 rows = 160
V3 effective rows preserved = 154
new rows = 6
silent modifications = 0
new witnesses all have source_id and locator
literal metadata remains separate from editorial gloss
parallel-witness status recorded
```

If image verification changes V4 metadata materially, prepare a V4 correction overlay. Do not create V5 automatically.

---

# 11. Graphify decision

Expected result:

```text
GRAPHIFY_NOT_READY
```

Reason:

```text
production graph unchanged
reviewed relations remain 0
five corrections are not yet researcher-applied
ontology is staging only
```

Do not run Graphify. Do not prepare an execution command unless the final correction matrix has researcher-approved rows in a later pass.

---

# 12. Outputs

Create:

```text
outputs/review-dc-c1-c9-1637-image-matrix-evidence-schema-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_DC_C1_C9_ORIGINAL_AND_EFFECTIVE_MATRIX.csv
02_DC_C1_C9_DECISION_REPORT.md
03_REGISTER_V4_INTEGRITY_AUDIT.csv
04_EVIDENCE_LAYER_ONTOLOGY.md
05_EVIDENCE_LAYER_SCHEMA.json
06_EVIDENCE_LAYER_COMPATIBILITY_TESTS.md
07_1637_IMAGE_VERIFICATION_MATRIX.csv
08_1637_IMAGE_VERIFICATION_RESULTS.csv
09_1637_DIPLOMATIC_AND_CLEAN_READINGS.md
10_FIVE_EDGE_CORRECTION_MATRIX.csv
11_FIVE_EDGE_CORRECTION_CHANGESET.json
12_RELATION_CANDIDATE_ONTOLOGY_MAPPING.csv
13_EVIDENCE_LAYER_STAGING_PACKAGE.json
14_UI_EVIDENCE_LAYER_COMPATIBILITY_SPEC.md
15_GRAPHIFY_READINESS_DECISION.md
16_ROLLBACK_PLAN.md
17_BASELINE_INTEGRITY_AUDIT.md
18_RESEARCHER_DECISION_CARDS.md
19_PASS_TEST_REPORT.md
20_FINAL_PASS_D_REPORT.md
```

---

# 13. Gates

1. ACTIVE_PASS hash matches this instruction.
2. Original DC-C1–DC-C9 text copied verbatim from Pass C cards.
3. Effective DC-C1–DC-C9 matrix complete.
4. V4 contains 160 rows.
5. V3 154 rows preserved or explicitly superseded.
6. Six new witnesses have source and locator.
7. Evidence ontology object types complete.
8. RelationAssertion separated from ReviewedRelation.
9. Titles not modeled as persons.
10. Collective senders supported many-to-one.
11. JSON Schema Draft 2020-12 validates.
12. Empty evidence package validates.
13. Duplicate and dangling evidence references fail tests.
14. Current graph remains loadable without evidence package.
15. Exact PDF pages sourced from Pass C cards, not guessed.
16. Priority 1637 pages inspected or explicitly blocked.
17. Diplomatic and clean readings separated.
18. All five edge IDs found.
19. Five-edge payload hashes recorded.
20. Relation payload unchanged for date-only correction candidates.
21. All 28 candidates mapped exactly once.
22. No candidate bulk-approved.
23. Reviewed relations remain 0.
24. Graph remains 70/101.
25. Timeline remains 198.
26. No identity/place merge.
27. No event insertion or EVK2.
28. Graphify not run.
29. No reseed/Redis change.
30. No commit/push/merge/deploy/publish.
31. Secret scan clean.

---

# 14. Stop conditions

Stop if:

```text
- Pass C decision-card text cannot be located;
- required PDFs/pages are unavailable;
- image quality prevents safe reading;
- edge payload differs beyond date/provenance metadata;
- schema change would require destructive production migration;
- graph write becomes necessary;
- all outputs and gates complete.
```

Use `PARTIAL` if ontology and decisions are complete but image verification remains blocked.

---

# 15. Direct instruction for Claude Code

> Execute `REVIEW_DC_C1_C9_1637_IMAGE_MATRIX_AND_EVIDENCE_LAYER_SCHEMA_PASS`. Do not repeat Pass C. Read the original DC-C1–DC-C9 cards and copy their original wording verbatim into an audit matrix, then apply the effective decisions in this canonical instruction. Approve Register V4 as a 160-row effective overlay while preserving legacy registers read-only. Design a backward-compatible evidence layer that separates documents, segments, passages, mentions, title/office occurrences, sender/recipient assertions, relation assertions, event/source witness links, and reviewed relations. Produce a Draft 2020-12 JSON Schema and compatibility tests proving that the existing 70/101 graph works unchanged without the evidence package. Build the 1637 image-verification matrix using exact PDF pages from Pass C artifacts, not guessed pages. Verify the Panglima Indrapura letter, Priaman collective letter, and five edge-correction passages; keep image reading, text-layer reading, diplomatic transcription, clean reading, normalization, and interpretation separate. Prepare, but do not apply, date/provenance corrections for PP-000028, PP-000029, PP-000033, PP-000034, and PP-000035. Map all 28 candidates exactly once into the evidence ontology without bulk approval. Keep graph 70/101, reviewed relations 0, and timeline 198. Graphify must remain `NOT_READY` and must not run. Do not perform graph write, identity/place merge, event insertion, EVK2, reseed, Redis changes, commit, push, merge, deploy, or publish. Create artifacts 00–20, run 31 gates, and stop with a terminal status.

---

# 16. Terminal status

```text
PASS_D_EVIDENCE_LAYER_SCHEMA_READY
PASS_D_EVIDENCE_LAYER_SCHEMA_PARTIAL
PASS_D_EVIDENCE_LAYER_SCHEMA_BLOCKED
PASS_D_EVIDENCE_LAYER_SCHEMA_FAILED
```

`READY` means the decisions, image-verification package, ontology, schema, compatibility tests, and unapplied corrections are ready for researcher review. It does not mean the production graph changed or Graphify ran.
