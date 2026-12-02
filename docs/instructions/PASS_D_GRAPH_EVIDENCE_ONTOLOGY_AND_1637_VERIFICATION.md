# PASS D: GRAPH EVIDENCE ONTOLOGY, 1637 IMAGE VERIFICATION, AND SAFE CORRECTIONS

```text
CANONICAL_FILE_NAME = PASS_D_GRAPH_EVIDENCE_ONTOLOGY_AND_1637_VERIFICATION.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_D_GRAPH_EVIDENCE_ONTOLOGY_AND_1637_VERIFICATION.md
PASS_ID = GRAPH_EVIDENCE_ONTOLOGY_AND_1637_VERIFICATION_PASS
VERSION = 1.0
INPUT_BASELINE = graph 70/101; timeline 198; Register V4 160 rows; Pass C partial
EXPECTED_TERMINAL_STATUS = PASS_D_GRAPH_EVIDENCE_ONTOLOGY_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Researcher decisions

```text
DC-C1 GRAPH SCHEMA EXPANSION = APPROVED FOR STAGING DESIGN AND VALIDATION
DC-C2 28 RELATION CARDS = DEFERRED; DO NOT APPROVE EN MASSE
DC-C3 REGISTER V4 = APPROVED_EFFECTIVE_OVERLAY
DC-C4 FIVE LEGACY EDGE DATE CORRECTIONS = APPROVED AS ADDITIVE METADATA CORRECTIONS, SUBJECT TO EXACT LOCATOR RECHECK
DC-C5 PARALLEL WITNESS AUTHORITY = APPROVED_PROVISIONAL
DC-C6 1637 PDF IMAGE VERIFICATION = AUTHORIZED
GRAPHIFY = NOT_READY / DO_NOT_RUN
```

Only the five specifically identified legacy edges are in scope for correction:

```text
PP-000028
PP-000029
PP-000033
PP-000034
PP-000035
```

Proposed date correction:

```text
old date = 1636
correct entry date = 13 February 1637
source = DR1637 L2065–L2087
```

No other edge correction is approved by implication.

---

# 1. Effective baseline

```text
GRAPH_NODES = 70
GRAPH_EDGES = 101
REVIEWED_RELATIONS = 0
TIMELINE_ROWS = 198
REGISTER_V3_ROWS = 154
REGISTER_V4_ROWS = 160
PASS_C_RELATION_CANDIDATES_REVIEWED = 28
PASS_C_RELATIONS_APPROVED = 0
PASS_C_GRAPH_CHANGESET = EMPTY
GRAPHIFY_STATUS = NOT_READY
```

Pass C remains read-only. Do not edit its artifacts.

---

# 2. Why schema expansion is required

The 28 Pass C candidates failed G1–G9 structurally, not necessarily evidentially. Existing production graph assumptions overemphasize named person-to-person edges. The sources frequently contain:

```text
- title holders without safe personal identity;
- office holders;
- collective senders;
- translated local letters;
- documentary voice distinctions;
- document witnesses;
- title occurrences;
- reported rather than canonical participation;
- parallel source witnesses.
```

The schema must represent evidence without fabricating people or merging titles.

---

# 3. Ontology extension

## 3.1 Core evidence objects

Add staging ontology types:

```text
DocumentWitness
DocumentSegment
SourcePassage
SenderAssertion
RecipientAssertion
TitleLexeme
TitleOccurrence
OfficeOccurrence
CollectiveBodyAssertion
ActorMention
PlaceMention
EventWitnessLink
RelationAssertion
SourceWitnessLink
```

These are evidence-layer objects. They are not automatically production graph nodes.

## 3.2 Actor identity levels

```text
NAMED_PERSON_CANDIDATE
TITLE_HOLDER_CANDIDATE
OFFICE_HOLDER_CANDIDATE
COLLECTIVE_BODY
UNRESOLVED_ACTOR_MENTION
EDITORIAL_GLOSS_ONLY
```

A title holder may participate in a `RelationAssertion` without creating a canonical person node.

## 3.3 Title layers

Retain:

```text
L1 = Dutch exonym / administrative term
L2 = local or Malay-derived term present in source
L3 = modern editorial normalization
```

`Kayser`, `Coninck`, `Regent`, `Stadhouder`, and `Gouverneur` remain L1 unless endonym evidence exists.

## 3.4 Relation assertion versus reviewed relation

### RelationAssertion

A source-bounded assertion:

```text
assertion_id
subject_mention_or_candidate
predicate
object_mention_or_candidate
document_witness_id
source_passage_id
documentary_voice
verification_status
temporal_scope
identity_risk
place_risk
competing_interpretation
assertion_status
```

### ReviewedRelation

A graph relation approved after adjudication:

```text
reviewed_relation_id
subject_canonical_or_safe_candidate
predicate
object_canonical_or_safe_candidate
supporting_assertion_ids
researcher_decision
validity_interval
confidence/status
```

A `RelationAssertion` does not count as a reviewed graph relation.

---

# 4. Predicate vocabulary extension

Support precise evidence predicates:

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

Continue to prohibit:

```text
RELATED_TO
```

Causal predicates remain out of scope.

---

# 5. Collective letters

Model one letter with many sender assertions:

```text
DocumentWitness
  ├─ SenderAssertion A
  ├─ SenderAssertion B
  ├─ SenderAssertion C
  └─ CollectiveBodyAssertion
```

Do not create a fictional collective person. Do not infer named members from an editorial category.

---

# 6. Parallel witness model

Pass C found composite/overlapping witnesses:

```text
DR1636 contains most of DR1637
DR1641-1642 contains most of DR1643-1644
```

Use:

```text
PROCESSING_AUTHORITY
PARALLEL_WITNESS
OVERLAP_RANGE
DUPLICATE_CHUNK
UNIQUE_CHUNK
```

Parallel witnesses do not create independent evidence lineages merely because they are separate files.

Authority remains provisional until entry/page boundaries are fully audited.

---

# 7. Register V4 approval

```text
REGISTER_V4_STATUS = APPROVED_EFFECTIVE_OVERLAY
REGISTER_V4_ROWS = 160
LEGACY_REGISTERS = READ_ONLY
```

Verify:

```text
154 V3 rows preserved without silent change
6 new document witnesses have source and locator
previous_status and superseded fields are populated where applicable
parallel-witness flags are present
```

Do not create V5 in this pass unless an image verification materially corrects V4 metadata.

---

# 8. 1637 image verification

## 8.1 Priority documents

At minimum verify the PDF pages listed in Pass C decision cards for:

```text
- letter of the Panglima of Indrapura to the Governor-General, 13 February 1637;
- collective letter of 19 senders from Priaman, April 1637;
- passages supporting PP-000028/29/33/34/35 date correction;
- any passage selected as ontology worked example.
```

## 8.2 Verification fields

```text
source_file
pdf_page
printed_page
entry_date
markdown_locator
image_reading
text_layer_reading
divergence
boundary_status
documentary_voice
requires_folio_check
```

## 8.3 Reading discipline

Separate:

```text
DIPLOMATIC_READING
CLEAN_READING
EDITORIAL_NORMALIZATION
INTERPRETATION
```

Do not silently correct names, offices, dates, or numbers.

---

# 9. Five legacy edge corrections

For each edge:

```text
edge_id
old_date
proposed_date
source_id
exact_quote
locator
entry_date_image_verified
documentary_voice
relation_payload_unchanged
correction_status
```

Gate for application:

```text
C1 edge exists in baseline
C2 exact source passage located
C3 entry date image-verified
C4 relation subject/object unchanged
C5 only date/provenance metadata changes
C6 before/after diff recorded
C7 rollback row prepared
```

If all gates pass, prepare an additive correction changeset. Do not apply it to runtime graph in this pass unless the researcher has explicitly authorized application after reviewing the diff. This instruction authorizes preparation and validation, not runtime graph write.

---

# 10. Re-evaluation of 28 relation cards

Do not bulk-approve.

Map each candidate to the expanded ontology:

```text
CAN_BE_RELATION_ASSERTION
CAN_BE_EVENT_WITNESS_LINK
CAN_BE_DOCUMENT_SENDER_ASSERTION
CAN_BE_TITLE_OCCURRENCE
STILL_UNREPRESENTABLE
REJECTED_AS_NON_RELATION
```

For candidates representable as evidence assertions, create staging records. They remain outside reviewed graph count.

Create individual decision cards only for candidates that could later become reviewed relations after identity/place adjudication.

---

# 11. Graph and UI staging

## 11.1 Production graph

Remain:

```text
70 nodes / 101 edges
reviewed relations = 0
```

## 11.2 Evidence-layer projection

Create a separate staging projection or JSON package. Do not force evidence objects into person/place graph if the production schema cannot display them safely.

## 11.3 UI concept

Prepare, but do not deploy, an evidence toggle:

```text
[ ] Document witnesses
[ ] Source passages
[ ] Title occurrences
[ ] Relation assertions
[ ] Reviewed relations
```

The UI must visually distinguish assertions from reviewed relations.

---

# 12. Graphify decision

Graphify remains prohibited because there is no approved production graph changeset.

Possible terminal values:

```text
GRAPHIFY_NOT_READY
GRAPHIFY_READY_AWAITING_RESEARCHER_EXECUTION_APPROVAL
```

Expected value in this pass:

```text
GRAPHIFY_NOT_READY
```

Unless the researcher separately approves the exact five-edge correction diff and any reviewed relations.

---

# 13. Coverage and metrics

Define:

- `C = 28` Pass C relation candidates;
- `C_o` = candidates representable in expanded ontology;
- `C_r` = candidates still potential reviewed relations;
- `I` = image-verification targets;
- `I_v` = verified targets;
- `E = 5` legacy edge corrections;
- `E_v` = corrections with all C1–C7 gates.

```text
ontology_representability = |C_o| / 28
reviewed_relation_potential = |C_r| / 28
image_verification_coverage = |I_v| / |I|
legacy_correction_readiness = |E_v| / 5
```

Do not use these as historical confidence scores.

---

# 14. Outputs

Create:

```text
outputs/graph-evidence-ontology-and-1637-verification-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_REGISTER_V4_APPROVAL.md
02_REGISTER_V4_INTEGRITY_AUDIT.csv
03_EVIDENCE_ONTOLOGY_SPEC.md
04_EVIDENCE_ONTOLOGY_SCHEMA.json
05_PREDICATE_VOCABULARY.md
06_PARALLEL_WITNESS_MODEL.md
07_1637_IMAGE_VERIFICATION_PLAN.csv
08_1637_IMAGE_VERIFICATION_RESULTS.csv
09_1637_DIPLOMATIC_READINGS.md
10_LEGACY_EDGE_DATE_CORRECTION_AUDIT.csv
11_LEGACY_EDGE_CORRECTION_CHANGESET.json
12_RELATION_CANDIDATE_ONTOLOGY_MAPPING.csv
13_RELATION_ASSERTION_STAGING.json
14_REVIEWED_RELATION_FUTURE_QUEUE.csv
15_UI_EVIDENCE_LAYER_SPEC.md
16_GRAPH_SCHEMA_COMPATIBILITY_REPORT.md
17_GRAPHIFY_READINESS_DECISION.md
18_ROLLBACK_PLAN.md
19_BASELINE_INTEGRITY_AUDIT.md
20_RESEARCHER_DECISION_CARDS.md
21_PASS_TEST_REPORT.md
22_FINAL_PASS_D_REPORT.md
```

---

# 15. Tests and gates

1. Register V4 has 160 rows.
2. All 154 V3 rows are preserved or explicitly superseded.
3. Six new witnesses have source and locator.
4. No legacy package edited.
5. All ontology object types defined.
6. RelationAssertion separated from ReviewedRelation.
7. Titles are not persons.
8. Collective sender many-to-one supported.
9. Parallel witness not treated as independent lineage automatically.
10. All priority 1637 pages inspected or explicitly blocked.
11. Diplomatic and clean readings separated.
12. Five edge IDs exist.
13. Five corrections use exact source locators.
14. Entry date 13 February 1637 image-verified for applicable edges.
15. Relation payload unchanged in date corrections.
16. Correction rollback prepared.
17. All 28 candidates mapped.
18. No candidate bulk-approved.
19. No reviewed relation created automatically.
20. Graph remains 70/101.
21. Timeline remains 198.
22. No identity merge.
23. No place merge.
24. No EVK2.
25. No event insertion.
26. Graphify not run.
27. No reseed/Redis change.
28. No commit/push/merge/deploy/publish.
29. Secret scan clean.

---

# 16. Stop conditions

Stop if:

1. required PDFs are unavailable;
2. image quality prevents safe reading;
3. edge relation payload differs, not merely date metadata;
4. ontology requires destructive migration;
5. graph write is required;
6. all outputs and tests complete.

Use `PARTIAL` if ontology is complete but image verification or all five corrections cannot be completed.

---

# 17. Direct instruction for Claude Code

> Execute `GRAPH_EVIDENCE_ONTOLOGY_AND_1637_VERIFICATION_PASS`. Approve Register V4 as the effective overlay with 160 rows while preserving all legacy registers read-only. Design and validate an evidence ontology that separates DocumentWitness, DocumentSegment, SourcePassage, SenderAssertion, RecipientAssertion, TitleLexeme, TitleOccurrence, OfficeOccurrence, CollectiveBodyAssertion, ActorMention, PlaceMention, EventWitnessLink, RelationAssertion, SourceWitnessLink, and ReviewedRelation. Do not treat titles as persons. Map all 28 Pass C relation candidates into this ontology without bulk approval. Authorize image verification of the 1637 Panglima Indrapura letter, the Priaman collective letter, and the five legacy edge date-correction passages. Separate diplomatic reading, clean reading, normalization, and interpretation. Prepare additive date/provenance corrections for PP-000028, PP-000029, PP-000033, PP-000034, and PP-000035 from 1636 to 13 February 1637 only if gates C1–C7 pass; do not change relation subject, object, or predicate. Prepare but do not apply the graph changeset. Keep production graph 70/101, reviewed relations 0, and timeline 198. Graphify remains prohibited and should end as `GRAPHIFY_NOT_READY` unless the researcher separately approves an exact production diff. Do not perform identity/place merges, EVK2, event insertion, graph write, Graphify, reseed, Redis changes, commit, push, merge, deploy, or publish. Create artifacts 00–22, run 29 gates, and stop with a terminal status.

---

# 18. Terminal status

```text
PASS_D_GRAPH_EVIDENCE_ONTOLOGY_READY
PASS_D_GRAPH_EVIDENCE_ONTOLOGY_PARTIAL
PASS_D_GRAPH_EVIDENCE_ONTOLOGY_BLOCKED
PASS_D_GRAPH_EVIDENCE_ONTOLOGY_FAILED
```

`READY` means the evidence ontology, Register V4 approval, relation-candidate mapping, and 1637 correction package are ready for researcher review. It does not mean the production graph has changed or Graphify has run.
