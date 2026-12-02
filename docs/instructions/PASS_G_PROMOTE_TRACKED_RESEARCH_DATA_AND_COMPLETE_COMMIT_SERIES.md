# PASS G: PROMOTE TRACKED RESEARCH DATA AND COMPLETE COMMIT SERIES

```text
CANONICAL_FILE_NAME = PASS_G_PROMOTE_TRACKED_RESEARCH_DATA_AND_COMPLETE_COMMIT_SERIES.md
CANONICAL_REPOSITORY_PATH = docs/instructions/PASS_G_PROMOTE_TRACKED_RESEARCH_DATA_AND_COMPLETE_COMMIT_SERIES.md
PASS_ID = PROMOTE_TRACKED_RESEARCH_DATA_AND_COMPLETE_COMMIT_SERIES_PASS
VERSION = 1.0
INPUT_BASELINE = Pass F PARTIAL; commits 725f3fb and dea5878; graph 70/101; timeline 198
EXPECTED_TERMINAL_STATUS = PASS_G_TRACKED_DATA_AND_COMMITS_READY | PARTIAL | BLOCKED | FAILED
```

## 0. Researcher decisions DF-1–DF-8

### DF-1 — Source corpus tracking

```text
DECISION = MANIFEST_TRACKED_CORPUS_EXTERNAL
```

Do not commit the 1.9 GB `docs/DR/` corpus directly to ordinary Git.

Track instead:

```text
source manifest
relative local path
SHA-256
file size
page count / line count
source identity
coverage years
availability status
processing authority
duplicate/parallel-witness status
```

If remote archival is later required, evaluate Git LFS or an institutional object store in a separate pass. Do not initialize Git LFS in this pass.

Small derived Markdown files may be committed only if they are canonical research derivatives, licensing permits it, and total repository impact is reviewed explicitly.

### DF-2 — Graph projection source of truth

```text
DECISION = CREATE_TRACKED_CANONICAL_GRAPH_SOURCE_AND_GENERATOR
```

Do not promote a runtime copy or an `outputs/` projection as the durable source of truth.

Create tracked source data and deterministic generator:

```text
data/research/graph/person_place_graph_source.json
scripts/build_person_place_graph_projection.py
```

Generated target:

```text
data/research/graph/person_place_graph_projection.json
```

The generator must:

```text
- preserve 70 nodes and 101 edges;
- validate identifiers and references;
- apply approved metadata corrections to PP-000028, PP-000029, PP-000035;
- leave PP-000033 and PP-000034 unchanged and flag SOURCE_SUPPORT_MISMATCH;
- sort deterministically;
- emit stable JSON;
- fail on duplicate IDs or dangling references;
- record schema version and generator version.
```

If the current 70/101 projection cannot be reconstructed without ambiguity, stop with `BLOCKED_CANONICAL_GRAPH_SOURCE_RECONSTRUCTION`; do not invent missing fields.

### DF-3 — Promote Register V4 and evidence schema

```text
DECISION = APPROVE_TRACKED_PROMOTION
```

Canonical tracked locations:

```text
data/research/evidence/letter_witness_register_v4.csv
data/research/evidence/letter_witness_register_v4_corrections.csv
data/research/evidence/evidence_layer_schema_v1_0_1.json
data/research/evidence/evidence_layer_predicates.json
data/research/evidence/evidence_layer_staging.json
```

Requirements:

```text
V4 rows = 160
legacy V3 rows preserved = 154
new V4 witnesses = 6
correction overlay additive
no literal/editorial metadata conflation
schema compatibility tests = pass
```

### DF-4 — Mixed Banda/map changes

```text
DECISION = COMMIT_VALIDATED_FILE_SET_AS_ONE_MAP_RELEASE_COMMIT
```

Because hunk separation is unsafe and the complete current files passed 371 tests plus browser smoke checks, commit the coherent validated file set only if:

```text
- every diff in each file is inventoried;
- no unrelated research-data edits are present;
- full suite remains green;
- browser smoke evidence remains valid;
- staged diff is manually summarized before commit.
```

Do not rewrite files merely to manufacture smaller commits.

Commit message:

```text
fix(map): stabilize evidence UX and Banda interactions
```

### DF-5 — Source explorer code

```text
DECISION = APPROVE_TRACKED_COMMIT
```

Commit source-explorer application code, registry wiring, and tests. Do not commit generated runtime copies or access logs.

Commit message:

```text
feat(sources): expand Daghregister and Plakaatboek explorer
```

### DF-6 — .graphifyignore

```text
DECISION = AUDIT_THEN_COMMIT_IF_INTENTIONAL
```

`.graphifyignore` may be committed only if every pattern is documented and does not hide canonical tracked research data or generators.

Do not add `outputs/` merely to make Graphify results disappear unless that matches the established architecture.

### DF-7 — Changes from other sessions

```text
DECISION = DEFER_UNRELATED_CHANGES
```

Do not commit, reset, restore, or rewrite changes whose owning pass or intent cannot be established. Record them in a deferred-change register.

### DF-8 — EIC tests in tests.py

```text
DECISION = COMMIT_WITH_MAP_TEST_GROUP_IF_FILE_IS_MIXED
```

If the relevant EIC tests share `tests.py` with the validated map/provenance/Banda changes, include the full validated file in the map release commit. Do not attempt unsafe hunk surgery.

---

# 1. Existing commits

Preserve:

```text
725f3fb data(timeline): timeline CSV to 198 rows, seed allowlist, tests
dea5878 docs(research): canonical instructions and release baseline
```

Validate both commits exist and record their full hashes. Do not amend or squash them in this pass.

Confirm committer identity with the researcher before creating further commits:

```text
Muhammad Ikbal <mhdikbal@gmail.com>
```

If this identity is not explicitly accepted in the current repository context, stop before committing and use `COMMIT_BLOCKED_IDENTITY_CONFIRMATION`.

---

# 2. Canonical source-manifest model

Create:

```text
data/research/source_manifest.csv
```

Fields:

```text
source_id
source_family
year_start
year_end
local_relative_path
file_name
file_type
sha256
size_bytes
page_count
line_count
processing_authority
availability_status
coverage_status
parallel_witness_of
duplicate_of
license_or_access_note
verification_status
```

No absolute user paths in committed files.

The manifest must cover source files currently used by:

```text
Daghregister coverage
letter register V4
Plakaatboek explorer
EIC evidence
Vogel/GM extracts where local
```

Absence from Git does not mean absence from the research corpus. UI and scripts should show `LOCAL_SOURCE_REQUIRED` when the external corpus is missing.

---

# 3. Canonical graph-source reconstruction

## 3.1 Inputs

Use the effective 70/101 graph projection and all existing graph-data references only as reconstruction evidence.

Before creating the canonical source, identify:

```text
all 28 projection copies
which copy is current effective baseline
which fields differ
which copies are runtime-only
which copies are generated
which copies are historical rollback
```

## 3.2 Source schema

```text
schema_version
generator_version
nodes
edges
metadata_corrections
source_provenance
```

Each node:

```text
id
type
label
status
source_forms
place_or_actor_metadata
```

Each edge:

```text
id
source
predicate
target
status
date_or_interval
source_locator
provenance
provenance_correction
```

Do not fill missing values by guess.

## 3.3 Approved edge corrections

Apply only:

```text
PP-000028 → date 1637-02-13 + image-verified locator/provenance
PP-000029 → date 1637-02-13 + image-verified locator/provenance
PP-000035 → date 1637-02-13 + image-verified locator/provenance
```

Keep unchanged:

```text
PP-000033
PP-000034
```

Add external review status:

```text
SOURCE_SUPPORT_MISMATCH
```

without altering the production payload if the schema cannot safely carry the flag.

## 3.4 Generator tests

```text
source reconstructs 70 nodes / 101 edges
output deterministic across two runs
three approved corrections present
98 other edges byte-equivalent after canonical normalization
PP-000033/34 unchanged
no duplicate IDs
no dangling IDs
no ReviewedRelation promotion
```

---

# 4. Research-data reconciliation

## 4.1 Letter corpus

Promote V4 and corrections, then produce mapping counts:

```text
DocumentWitness
SourcePassage
SenderAssertion
RecipientAssertion
TitleOccurrence
OfficeOccurrence
EventWitnessLink
RelationAssertion
```

Every V4 row must have exactly one effective mapping status:

```text
EVIDENCE_LAYER_MAPPED
SOURCE_EXPLORER_ONLY
TIMELINE_LINKED
PENDING_BOUNDARY
NOT_ACQUIRED
```

## 4.2 Diplomacy, trade, kinship, authority, military

Maintain separate predicates. Add missing staging predicates only after defining precise semantics:

```text
RELOCATED_TRADE_TO
ENGAGED_IN_INTERPLACE_CONFLICT_WITH
REPORTED_GRANDCHILD_OF
SUBMITTED_COLLECTIVE_TRADE_COMPLAINT_TO
REQUESTED_FROM
REQUESTED_ASSISTANCE_FROM
```

`REQUESTED_FROM` remains a generic documentary predicate. `REQUESTED_ASSISTANCE_FROM` is narrower and should not replace it globally.

Each predicate definition must include:

```text
domain
range
minimum source evidence
forbidden inference
example
```

Do not migrate existing assertions automatically merely because a new predicate exists.

## 4.3 Places

Create a tracked place assertion registry if not already present:

```text
data/research/evidence/place_relation_assertions.csv
```

Do not merge TP-C004 and FORT:15. Do not canonicalize source spelling silently.

---

# 5. Commit series

## Commit A — Canonical external source manifest

```text
chore(sources): add external corpus manifest
```

Paths:

```text
data/research/source_manifest.csv
related manifest validation tests/scripts
```

## Commit B — Letter and evidence data

```text
data(evidence): promote letter register and evidence schema
```

Paths:

```text
data/research/evidence/letter_witness_register_v4.csv
data/research/evidence/letter_witness_register_v4_corrections.csv
data/research/evidence/evidence_layer_schema_v1_0_1.json
data/research/evidence/evidence_layer_predicates.json
data/research/evidence/evidence_layer_staging.json
related validators/tests
```

## Commit C — Canonical graph source and generator

```text
data(graph): establish canonical projection source and 1637 corrections
```

Paths:

```text
data/research/graph/person_place_graph_source.json
scripts/build_person_place_graph_projection.py
data/research/graph/person_place_graph_projection.json
related tests
```

Only commit if reconstruction is unambiguous and all tests pass.

## Commit D — Map release changes

```text
fix(map): stabilize evidence UX and Banda interactions
```

Include the complete validated mixed files, not selected unsafe hunks.

## Commit E — Source explorer

```text
feat(sources): expand Daghregister and Plakaatboek explorer
```

Include tracked application code, registry configuration, and tests. Exclude runtime copies and logs.

## Commit F — Graphify ignore policy

```text
chore(graphify): document generated-input boundaries
```

Optional. Commit only after audit and only if needed.

## Commit G — Final release documentation

```text
docs(research): document tracked data architecture and remaining gaps
```

Do not duplicate already committed Pass F instructions. Add only final architecture and limitations documents.

---

# 6. Graphify readiness after canonical graph source

If Commit C succeeds, determine whether Graphify consumes:

```text
data/research/graph/person_place_graph_source.json
or
data/research/graph/person_place_graph_projection.json
```

Then produce a separate execution handoff.

Do not run Graphify in Pass G.

Possible statuses:

```text
GRAPHIFY_READY_AWAITING_EXECUTION_APPROVAL
GRAPHIFY_NOT_REQUIRED
GRAPHIFY_BLOCKED_INPUT_CONTRACT_UNKNOWN
```

---

# 7. Runtime 8089

Runtime remains unchanged until tracked source explorer and graph projection are committed and tested.

If Commits C and E succeed:

```text
- build staging runtime on a temporary port;
- verify graph 70/101;
- verify three corrected edges;
- verify PP-000033/34 unchanged;
- run source explorer regressions;
- prepare but do not perform swap unless this pass explicitly reaches READY_TO_SWAP.
```

No swap is required merely to complete commits.

---

# 8. Commit safety

Before each commit:

```text
show exact paths
git diff --cached --stat
git diff --cached --name-status
git diff --cached --check
run targeted tests
scan staged content for secrets and runtime logs
record commit hash
```

Never use:

```text
git add .
git reset --hard
git checkout -- <mixed user file>
git restore <mixed user file>
git clean
```

If mixed files cannot be committed safely as a coherent validated set, leave them uncommitted and mark PARTIAL.

---

# 9. Outputs

Create:

```text
outputs/promote-tracked-research-data-and-complete-commits-v1/<timestamp>/
```

Artifacts:

```text
00_PASS_MANIFEST.json
01_DF1_DF8_EFFECTIVE_DECISIONS.csv
02_EXISTING_COMMIT_AUDIT.md
03_EXTERNAL_SOURCE_MANIFEST_REPORT.md
04_GRAPH_PROJECTION_COPY_AUDIT.csv
05_CANONICAL_GRAPH_SOURCE_RECONSTRUCTION.md
06_GRAPH_GENERATOR_TEST_REPORT.md
07_LETTER_EVIDENCE_PROMOTION_REPORT.md
08_PREDICATE_GAP_DECISIONS.md
09_PLACE_ASSERTION_REGISTRY_REPORT.md
10_MAP_MIXED_FILE_AUDIT.md
11_SOURCE_EXPLORER_COMMIT_AUDIT.md
12_GRAPHIFYIGNORE_AUDIT.md
13_COMMIT_SERIES_PLAN.md
14_COMMIT_STAGED_PATHS.csv
15_COMMIT_TEST_MATRIX.csv
16_COMMIT_EXECUTION_LOG.md
17_GRAPHIFY_READINESS_DECISION.md
18_RUNTIME_8089_READINESS.md
19_REMAINING_UNCOMMITTED_CHANGES.csv
20_FINAL_PASS_G_REPORT.md
```

---

# 10. Gates

1. ACTIVE_PASS points to Pass G.
2. Existing commits 725f3fb and dea5878 verified.
3. Committer identity decision recorded before new commits.
4. No 1.9 GB corpus committed to ordinary Git.
5. External source manifest contains no absolute user paths.
6. V4 160 rows preserved.
7. Evidence schema 1.0.1 validates.
8. V3/V4 correction overlay remains additive.
9. All 28 graph projection copies inventoried.
10. Canonical graph source identified or explicit blocker.
11. Three corrections applied only to PP-000028/29/35.
12. PP-000033/34 unchanged.
13. Graph remains 70/101.
14. Timeline remains 198.
15. No reviewed relation created.
16. Predicate gaps defined without silent migration.
17. TP-C004 and FORT:15 remain unmerged.
18. Map mixed files audited fully.
19. Source explorer code separated from runtime copies.
20. `.graphifyignore` patterns documented if committed.
21. Unrelated changes deferred.
22. No blanket git add.
23. Staged diffs pass check.
24. Group tests pass.
25. No secrets/logs/cache/runtime state committed.
26. Commit hashes recorded.
27. Graphify not run.
28. No runtime swap without readiness.
29. No database/Redis change.
30. No push/merge/deploy/publish.
31. Remaining uncommitted changes inventoried.
32. Secret scan clean.

---

# 11. Stop conditions

Stop if:

```text
- committer identity is not confirmed;
- canonical graph reconstruction is ambiguous;
- mixed files contain unreviewed unrelated edits;
- source manifest would expose restricted paths or secrets;
- tests fail;
- Git baseline drifts unexpectedly;
- all outputs and safe commits complete.
```

---

# 12. Direct instruction for Claude Code

> Execute `PROMOTE_TRACKED_RESEARCH_DATA_AND_COMPLETE_COMMIT_SERIES_PASS`. Preserve commits 725f3fb and dea5878. Before new commits, confirm the intended committer identity; do not modify Git configuration silently. Do not commit the 1.9 GB `docs/DR/` corpus to ordinary Git. Create a tracked external source manifest with relative paths, hashes, sizes, coverage, processing authority, and duplicate/parallel-witness status. Promote Register V4, its additive correction overlay, evidence schema 1.0.1, predicate vocabulary, and evidence staging package into canonical tracked `data/research/evidence/` paths. Audit all 28 graph projection copies. Create a canonical tracked graph source and deterministic generator only if the 70/101 baseline can be reconstructed without guessing. Apply only the approved metadata corrections to PP-000028, PP-000029, and PP-000035; keep PP-000033 and PP-000034 unchanged and flagged `SOURCE_SUPPORT_MISMATCH`. Reconcile missing predicates for trade relocation, inter-place conflict, grandchild kinship, collective trade complaint, and distinguish generic `REQUESTED_FROM` from narrower `REQUESTED_ASSISTANCE_FROM`; do not migrate assertions automatically. Audit the mixed Banda/map files as whole validated files and commit them together only if all changes are understood and the full 371-test suite remains green. Commit source-explorer code separately from runtimes and logs. Audit `.graphifyignore` before any commit. Create local atomic commits only for groups whose exact paths, tests, and source-of-truth are safe. Do not use `git add .`, do not reset or restore user work, do not run Graphify, do not swap runtime 8089 unless separately ready, and do not push, merge, deploy, publish, reseed, or clear Redis. Create artifacts 00–20, run 32 gates, and finish with a terminal status.

---

# 13. Terminal status

```text
PASS_G_TRACKED_DATA_AND_COMMITS_READY
PASS_G_TRACKED_DATA_AND_COMMITS_PARTIAL
PASS_G_TRACKED_DATA_AND_COMMITS_BLOCKED
PASS_G_TRACKED_DATA_AND_COMMITS_FAILED
```

`READY` means remaining safe research data and application changes are committed locally with a tracked source-of-truth architecture, while unresolved mixed or research-decision items are explicitly deferred. It does not mean Graphify ran or anything was pushed/deployed.
