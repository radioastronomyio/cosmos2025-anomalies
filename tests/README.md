<!--
---
title: "Repository Test Suites"
description: "Discriminating tests for v1.1 provenance and ETL structural contracts"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-26"
version: "4.1"
status: "Active"
tags:
  - type: directory-readme
  - domain: testing
related_documents:
  - "[Data Manifest v1.1](../docs/reference/data-manifest-v1.1.md)"
  - "[Builder](../src/inspection/build_data_manifest.py)"
  - "[Load Dictionary](../data/dictionary/README.md)"
---
-->

# Repository Test Suites

## Offline regression checks

| Test file | What it protects |
|---|---|
| `test_final_definition.py` | The last single-line or multiline OVERDENSITY explanation and its unit locator |
| `test_check_frontmatter.py` | The exact path, bytes and legacy tag of an approved exception, using invented documents |

## Clean clone and local checks

Run these commands at the repository root in the project test environment.
Use a full Git clone because the manifest and ETL tests compare committed
blobs from previous revisions. The verified environment used Python 3.14,
pytest, PyYAML, NumPy, SciPy, pandas, Astropy, pyarrow, psycopg and psycopg2.
Do not provide admin credentials to an offline run.

```bash
python -m pytest -q -rs
python -m pytest -m local_inputs --require-local-inputs -q -ra
```

The first command works with no external holdings. The second command is
for an authorized site with the complete source installation. It fails if
required inputs are absent. The default suite also runs the four marked
checks if it detects either source root or the SED sidecar. Even a partial
installation must pass all four.

| Marked test | Required property |
|---|---|
| `test_sed_digest_sidecar_reproduces_from_full_listing` | The external listing matches the aggregate sidecar's full hash, ordered row hash, count and bytes. |
| `test_production_full_verifier` | Files in both source trees match the tracked manifest. |
| `test_default_check_reproduces_tracked_dictionary_byte_identical` | Full profiles reproduce the tracked dictionary and candidate report exactly. |
| `test_post_archive_simulation_keeps_all_four_checks_green` | Live metadata matches every semantic field against the sealed archive. |

Nine existing PostgreSQL scratch tests have a separate administrator prerequisite.
Three are in `test_specz_hazard_repairs.py` and six are in
`test_specz_science_install_scratch.py`. Their checks and prerequisites are
unchanged. Without data or credentials, expect four local skips and nine
database skips. The database tests require separate authorization.

The toy fixture reads structural labels from the tracked dictionary and
writes empty FITS tables, invented text rows and toy descriptions under
pytest's temporary directory. Only the toy sources use temporary digest pins.
The real loader still parses all twelve structures, builds the dictionary
and checks its invariants. The offline path also checks the committed schema,
conformance cases and verification report. A replay resolves repository
inputs in this clone, validates their exact digests and leaves recorded
paths and source evidence untouched. Explicit external inputs remain subject
to the same digest checks.

## Findings

| ID | Evidence and recommendation | Decision |
|---|---|---|
| CI-01 | The SED CSV sidecar is absent from the Git tree. A missing sidecar must fail a staged integrity run. Keep the listing and sidecar together at the authorized site. | Keep the sidecar as a required local input? |
| CI-02 | Synthetic headers exercise parsing and mapping. Only source-backed checks can establish the real manifest, semantic fields and profile bytes. This dispatch excluded catalogue access, so the four live checks still need an authorized run. | Require the live integrity run before scientific use? |
| CI-03 | The original replay rejected a valid clone when an obsolete checkout had different bytes. The same test now accepts the verified clone and rejects an altered clone even when the old file is correct. This is a test defect. No failure established a production defect. | Accept the verified clone as authoritative for repository inputs? |
| CI-04 | Don approved the nine pre-existing administrator skips separately for this dispatch. No administrator test was reclassified. | Keep database integration distinct from input integrity for later runs? |

## Astro Infra 01 baseline

A full clone of `9a34610` with the project environment and no access to
the original checkout, external archive, source trees or network returned
37 failures and eight setup errors. Nine additional tests skipped for their
pre-existing PostgreSQL administrator prerequisite.

- The older review reported 35 failures and eight errors. Hiding the original
  checkout also breaks both profile tests below. The older log summary gives
  no complete list of test names, so exact historical attribution is uncertain.
- The current run reproduces failures in the manifest, seal, surface,
  dictionary, semantic and reconciliation modules. It adds the profile reader.
  Tension, hazard and spec-z regression modules have no failures in this
  environment. The hazard module still has its three administrator skips.
- The T_A replay suite passes when the old tree is hidden. A separate
  synthetic check recreates the false failure when old and current inputs both
  exist but only the current checkout matches the saved digest.

The table lists every failing or erroring node. Combine the test module
with its name to select it with pytest.

| Module | Test | Original outcome | Class | Cause |
|---|---|---|---|---|
| `test_build_data_manifest.py` | `test_production_full_verifier` | failed | integrity | Both source roots are absent. The verifier checks their exact manifest. |
| `test_build_data_manifest.py` | `test_sed_digest_sidecar_reproduces_from_full_listing` | failed | integrity | The repository lacks the SED sidecar and external listing. |
| `test_dictionary_seal.py` | `test_fast_seal_cli_accepts_the_tracked_dictionary` | failed | path | The configured seal input sits outside the new Git checkout. |
| `test_dictionary_seal.py` | `test_git_ignore_exception_remains_narrow` | failed | path | The configured seal input sits outside the new Git checkout. |
| `test_generate_verification_surface_v11.py` | `test_build_findings_covers_nine_verification_and_five_deferred_questions` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_candidate_rendering_keeps_denominator_and_future_review_wording` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[candidate_delete]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[candidate_duplicate]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[candidate_field]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[candidate_reorder]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[flag_add]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[flag_delete]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[flag_redistribute]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[flag_reorder]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[gap_delete]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[gap_duplicate]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[gap_field]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[gap_reorder]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[provenance_delete]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[provenance_duplicate]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[provenance_field]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_reject_delete_duplicate_reorder_or_mutation[provenance_reorder]` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_complete_appendices_validate_exact_order_and_counts` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_cross_artifact_conformance_and_manifest_boundaries_reject_drift` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_dictionary_evidence_has_exact_distributions_and_appendices` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_exact_evidence_paths_resolve_under_repository` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_post_archive_simulation_keeps_all_four_checks_green` | failed | integrity | Regenerating every semantic field requires live headers and source notes. |
| `test_generate_verification_surface_v11.py` | `test_renderer_has_complete_markers_sources_and_blank_decisions` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_run_generation_is_offline_and_returns_allowlisted_counts` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_generate_verification_surface_v11.py` | `test_worklog_evidence_extracts_unique_numeric_anchors` | failed | path | A configured path names the original checkout. The sealed spec also needs a clone-local read. |
| `test_load_dictionary.py` | `test_cli_writes_configured_csv_without_contextual_id_rename` | failed | logic | The loader opens missing FITS files to exercise header handling, field counts or CSV output. |
| `test_load_dictionary.py` | `test_default_check_reproduces_tracked_dictionary_byte_identical` | failed | integrity | Reproducing every profile byte requires the original catalogue and descriptions. |
| `test_load_dictionary.py` | `test_live_dictionary_uses_exact_declared_target_table_set` | failed | logic | The loader opens missing FITS files to exercise header handling, field counts or CSV output. |
| `test_load_dictionary.py` | `test_live_inventory_reconciles_every_source_field_and_metadata_row` | failed | logic | The loader opens missing FITS files to exercise header handling, field counts or CSV output. |
| `test_load_dictionary_semantics.py` | `test_csv_schema_is_fixed_and_contains_no_embedded_newlines` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_galight_expansion_is_exact_and_asymmetric` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_lss_units_cite_units_column_separately_from_descriptions` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_metadata_and_undocumented_rows_follow_frozen_precedence` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_semantic_statuses_and_provenance_are_complete` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_undocumented_and_project_derived_mutations_halt_validation` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_units_and_semantic_notes_use_independent_evidence_fields` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_load_dictionary_semantics.py` | `test_verified_descriptions_equal_independently_canonicalized_source_blocks` | error | logic | The shared semantic fixture opens missing FITS files before parsing and validation. |
| `test_profile_values.py` | `test_candidate_report_is_generated_from_every_dictionary_observation` | failed | path | The profile reader opens the dictionary in the historical checkout. |
| `test_profile_values.py` | `test_tracked_dictionary_has_complete_gate_33_profiles` | failed | path | The profile reader opens the dictionary in the historical checkout. |
| `test_reconcile_values_v11.py` | `test_settings_resolve_all_reconciliation_paths_and_positive_bounds` | failed | logic | Validating the settings expects a pre-existing task directory. |

## T_A v2 design contract

`test_ta_v2_design_contract.py` verifies the proposed T_A v2 design on
synthetic records, including P2R-06b's floor, finite-domain, explicit-assignment,
separate-fit and replay controls.

- the validator exits 0 on the complete proposed contract with all synthetic
  fixture cases within tolerance, and records stable FX- case IDs with
  expected/observed values, command, input and contract hashes, and exit
  codes in `validation-results.json`;
- each named scratch-copy mutation (representation swap, dropped censoring
  state, held-out fit admission, chi-square quotient, identity digest
  change, hidden constant shift, reversed sign, forbidden covariates) exits
  nonzero with its intended reason, and the no-op mutation control still
  passes;
- unit/sign conversion, ordered quantiles, sentinels, zero and negative
  inputs, censoring states, out-of-hull covariates, and partition-use rules
  are discriminated by fixtures FX-01 through FX-08 and fit requests FX-P1
  through FX-P4;
- the SFR state machines carry every required state and declare
  `upper_limit_supported` unreachable on this catalog.

```bash
replay_dir=$(mktemp -d staging/ta-v2-replay.XXXXXX)
PYTHONDONTWRITEBYTECODE=1 /opt/agents/venv/bin/python -m pytest \
  tests/test_ta_v2_design_contract.py -q -p no:cacheprovider --basetemp "$replay_dir/pytest"
PYTHONDONTWRITEBYTECODE=1 /opt/agents/venv/bin/python \
  src/inspection/validate_ta_v2_design.py --results "$replay_dir/validation-results.json"
```

## Load dictionary

`test_load_dictionary.py` proves the ETL v2 Gate 3.1 structural contract:

- literal FITS scalar, string, and vector mappings;
- deterministic PostgreSQL identifier generation;
- named mutation diagnostics for wrong `D` mapping, collision, and
  overlength identifiers;
- all twelve configured source tables and thirteen authorized metadata rows;
- toy `TFIELDS`, native-ID, vector-count, and Toni `ID` to `id` reconciliation,
- byte-identical regeneration of `data/dictionary/columns-v11.csv` with local inputs.

Run the focused suite and production reproducibility check:

```bash
pytest tests/test_load_dictionary.py -v
python src/etl/load_dictionary.py --check
```

`test_load_dictionary_semantics.py` proves the Gate 3.2 semantic contract:

- canonical source-description whitespace and evidence hashes;
- exact status precedence, including thirteen project-derived rows and
  upstream gaps;
- the 204-row asymmetric Yang Table 1 expansion and rejection of a 208-row
  mutation;
- independently cited units and separation of LePhare/CIGALE semantic notes;
- fixed-width CSV serialization with no embedded newlines.

Run both dictionary gates together:

```bash
pytest tests/test_load_dictionary.py tests/test_load_dictionary_semantics.py -v
```

`test_profile_values.py` proves the Gate 3.3 value-profile contract:

- FITS masks and NaNs remain independent;
- finite documented/candidate values remain finite source observations;
- vectors retain one complete profile per index;
- exact top-three tie ordering and compact JSON are deterministic;
- the frozen denominator, integer threshold comparison, pattern, per-index
  rule, documented/category exclusions, and rule version are discriminating;
- unsupported documented-sentinel evidence and incomplete candidates fail;
- all 1,403 native rows and 830 vector indices are present in the tracked
  artifact, while thirteen metadata rows use explicit not-applicable cells;
- the generated candidate report reconciles every dictionary candidate.

Run the focused profiler tests without a fresh 32-minute live pass:

```bash
pytest tests/test_profile_values.py -v
```

`python src/etl/load_dictionary.py --check` performs the full live profile and
byte-identical dictionary/report check.

`test_dictionary_seal.py` proves the Gate 3.4 frozen contract from the tracked
artifact without live profiling:

- all 32 CSV fields and every controlled vocabulary/schema are documented;
- the default artifact follows `dictionary.columns_v11` from config;
- exact native, metadata, source-family, target-table, status, and provenance
  counts remain fixed;
- ragged records, embedded newlines, empty origins, unauthorized fields, and
  first-23-field drift fail;
- canonical profile and sentinel JSON schemas, entry order, per-index
  cardinality, documented/candidate disjointness, and candidate rule version
  remain sealed;
- the dictionary CSV/README are tracked while arbitrary CSV, staging,
  profiler-temporary, and other data products remain ignored; a temporary Git
  fixture proves removal of the exact negation fails.

Run the fast seal suite and production validator:

```bash
pytest tests/test_dictionary_seal.py -v
python src/etl/validate_dictionary_seal.py
```

## Source integrity and FITS fidelity

`test_verify_source_fidelity.py` proves the Gate 3.5 read-only preflight and
standalone/master comparison contract:

- exact manifest header, root/count boundary, unique keys, and explicit
  rejection of undeclared, duplicate, `.git/**`, and `cigale-seds/**` rows;
- absent consumed inputs and separate declared/observed SHA-256 or byte-count
  drift halt with named diagnostics;
- the CIGALE-SED subtree/root metadata and row-block digest retain the exact
  full-listing boundary and CRLF serialization;
- the consumed-input enumeration remains the exact configured 16-name/path set;
- the shared ordinal sample is seeded, deterministic, sorted, distinct, and
  the exact requested size;
- standalone/master row, ordered name, and FITS TFORM drift fail separately;
- scalar, vector-element, FITS-mask-position, and NaN-position mismatches are
  independent exact counts;
- complete primary-ID equality, native-ID presence/absence, zero-based
  `source_row`, and injected-ID construction cover their full populations.

Run the focused mutations and the live verifier:

```bash
pytest tests/test_verify_source_fidelity.py -v
python src/etl/verify_source_fidelity.py
```

## Generated DDL and disposable PostgreSQL validation

`test_generate_schema_v11.py` proves the Gate 3.6 static contract:

- exact ordered twelve-table and 1,448-column mirror boundary;
- literal sealed `target_type` passthrough and identifier quoting;
- 166 nullable-safe, one-dimensional, exact-cardinality array checks;
- collision-resistant constraint names within PostgreSQL's 63-byte limit;
- exact master PK/UNIQUE/FK constraints, no supplement keys, and the
gate-4.1-established `Id_specz` primary key on `specz_compilation_all`;
- importable provenance contract version 1.0.1 with thirteen fields and the
  amended post-verification registration-time semantics;
- 1,448 mirror and thirteen provenance comments with safe prose escaping;
- generated byte identity and rejection of one-byte hand drift.

`test_verify_schema_v11_scratch.py` is unauthenticated. It proves narrow
scratch-name guards, config-to-environment resolution, protected maintenance
database refusal, exact bidirectional column comparison, and a removed-row
mutation. The dedicated CLI performs the authenticated disposable lifecycle.

```bash
pytest tests/test_generate_schema_v11.py \
  tests/test_verify_schema_v11_scratch.py -v
python src/etl/generate_schema_v11.py --check
doppler run --project ml01 --config dev -- \
  python src/etl/verify_schema_v11_scratch.py
```

The live command must finish with zero matching scratch databases. It never
creates or drops `cosmos2025_v11`, creates `cosmos2025_v11_ro`, or connects to
the read-only `cosmos2025` baseline.

## Persistent bootstrap and post-load verification

`test_bootstrap_v11.py` proves the Gate 3.7 contract without authenticating:

- fixed database, role, handoff, and cleanup targets;
- deterministic v1 fingerprint serialization and byte/hash comparison;
- scalar and vector FITS masks, IEEE NaNs, infinities, signed zero,
  float32/float64 round trips, finite sentinels, and exact metadata injection;
- PostgreSQL CSV escaping for tabs, newlines, backslashes, quotes, empty text,
  arrays, per-element NULL, and a collision-guarded explicit NULL marker;
- exact analyst attributes, grants, negative matrix, and default privileges;
- exclusive mode-0600 five-line handoff creation, name/public-value checks,
  Git ignore/tracking evidence, and secret-output exclusion;
- transactional table evidence, source-row bounds/gaps, injected-ID/FK
  alignment, array shape/NULL counts, and unloaded-table boundaries;
- scalar NULL verification excludes array fields, joined extension-ID
  aggregates qualify the extension alias, and direct-file entry occurs only
  after every validation definition;
- redaction-safe lifecycle diagnostics expose only stage, exception class,
  safe SQLSTATE, and exact reversed-resource names;
- phase-aware pre-seal database cleanup versus post-seal database retention,
  including exact retained-role grant reversal without `DROP OWNED`;
- separate create/load, administration-finalization, and verify-only phase sets;
- guarded finalization requires an exact retained load and proves source,
  manifest, FITS-load, and COPY paths are unreachable.

```bash
pytest tests/test_bootstrap_v11.py -v
```

Database mutation rehearsals use only random
`cosmos2025_v11_scratch_<pid>_<token>` databases and must prove cleanup. The
one persistent run is invoked separately under Doppler `ml01/dev`; the final
repository suite never reruns `--create-load`.

Authenticated rehearsals use production functions in disposable databases.
The final ten-row parity executed the production-generated mirror DDL,
all seven aligned master tables, the complete admin verifier (including the
wrong-array mutation), exact role/privilege observation, the 1-positive and
11-negative session-authorization matrix, and default privileges. Direct
analyst network authentication is not a test claim; ML01 analyst HBA coverage
remains an operator infrastructure action.

The real disposable failure/resume proof injects a post-role administration
failure after a seven-table aligned load, proves the database retained with the
scratch role/handoff absent, then invokes the production `--finalize-admin`
path. The resumed run completes both matrices, default privileges, handoff,
and v1 identity with zero source reads and zero COPY operations before exact
scratch cleanup.

Independent-review regressions additionally require exact retained nullability
and canonical key/reference/CHECK definitions, reject same-named cardinality
drift and dangling handoff symlinks, remove exact-inode partial handoffs after
interrupted `fsync`, redact unexpected CLI exception text in all three modes,
and execute the immutable DDL bytes returned by identity review.

## Supplement and spec-z loading

`test_load_supplements_v11.py` proves the Gate 3.8 boundary without mutating
the persistent catalog:

- exact config/dictionary selection of 54 native fields and no metadata;
- bounded FITS/text COPY conversion with finite sentinels preserved;
- per-table source pin/count transactions and preflight-zero guards;
- complete spec-z flags, sourced definitions, `{3,4}`/`{9}` summaries, and
  reported nonmaterialized primary join;
- exact four-table SELECT grants plus four positive and twenty-four negative
  analyst operations, including deterministic ADMIN OPTION denial;
- pre-seal row cleanup versus post-seal row retention and selective grant
  reversal;
- source-free `--finalize-admin` orchestration with no COPY or TRUNCATE path;
- exact retained schema/null/sentinel/flag/join/master/provenance/v1 checks;
- fixed-path/config-bound handoff security and CLI error redaction.

```bash
pytest tests/test_load_supplements_v11.py -v
```

Authenticated proof uses only random disposable PostgreSQL databases. The
production-function failure/resume proof loads all four pinned sources,
injects a post-seal analyst failure, retains every row, revokes only four
scratch-applied grants, and completes source-free finalization before exact
scratch cleanup. Persistent loading and verify-only are separate operator
commands and are never invoked by the repository suite.

## Provenance registration

`test_load_provenance_v11.py` proves the Gate 3.9 registrar without touching
the persistent catalog:

- exact twelve-table set, configured full paths/basenames, independently
  declared and observed SHA-256 values, source/live counts, manifest reference,
  catalog version, three `v1` supplement versions, eight explicit
  `not_applicable` values, and per-table load `xmin` notes;
- one database `transaction_timestamp()` shared by all rows and the
  generated contract-1.0.1 COMMENT in the same transaction;
- rejection of hash, path, count, version, timestamp, XID, and table-set drift;
- exact old/amended pre-registration schema-comment allowance with every other
  object, column, comment, nullability, and constraint unchanged;
- stable manifest identity across the declared-pin window;
- precommit rollback, exact zero/twelve ambiguous-commit classification,
  postcommit retention, verify-only nonmutation, and redaction-safe lifecycle
  reporting;
- provenance SELECT plus six denied write/DDL/grant operations, alongside the
  inherited Gate 3.8 and master matrices in authenticated scratch proof.

```bash
pytest tests/test_load_provenance_v11.py -v
```

The authenticated disposable proof uses the exact generated twelve-table
schema, aligned rows in all mirrors, a simulated successful commit with
an interrupted return, all seven mutation classes under rollback, and exact
scratch absence. Persistent `--load` and `--verify-only` remain separate
operator commands and are never invoked by the repository suite.

## Dictionary-driven conformance

`test_generate_conformance_v11.py` proves deterministic generation from the
sealed dictionary: 1,448 unique explicit cases, the exact
1,349/22/32/13 source split, the 1,403/7/6 origin split, 166 named array
dimension/cardinality contracts, importable tracked output, and `--check` byte
identity. Removed rows, duplicate identifiers, and hand-edited output fail.

`test_verify_conformance_v11.py` exercises the production batched snapshot and
local validator. It requires exact twelve-table, 1,429-column, 192-constraint,
twelve-row provenance, all-table SELECT-only ACL, and per-case type/comment/
origin/array coverage. Focused mutations independently fail type, comment,
object, constraint, provenance, ACL, origin, and array element-count checks.
The query-budget regression fixes catalog capture at five batched queries rather
than one query per dictionary row.

The lifecycle tests cover the read-only live orchestration, class/SQLSTATE-only
CLI diagnostics, exact random scratch-name guards, ambiguous CREATE cleanup,
separate comment/type rollback detection, exact-resource drop, and protected
identity equality. The authenticated mutation proof is an explicit CLI action;
normal pytest never changes either persistent database.

```bash
pytest tests/test_generate_conformance_v11.py \
  tests/test_verify_conformance_v11.py -v
python src/etl/generate_conformance_v11.py --check
```

## Source-fresh value reconciliation

`test_reconciliation_core_v11.py` fixes the Gate 3.11 sampling, target-cast,
IEEE, NULL, array, and protected-ledger semantics. It rejects invalid sampling
boundaries, integer overflow, wrong scalar/array shapes, non-FITS NULL
inference, unsafe ledger destinations, inode replacement, and incomplete
mismatch records.

`test_reconcile_values_v11.py` covers generated source contracts, historical
versus live key names, full source uniqueness and tuple fallback, one logical
source open per table, 500/2,000-row DB batching, exact all-column comparison,
element-indexed mismatches, runtime-derived success totals, hash-only pinning,
redacted CLI output, and before/after identity on source-open, fetch, ledger-
write, transaction-close, count-drift, cleanup, and identity failures.

The authenticated `--scratch-proof` is intentionally separate from pytest. It
builds all historical synthetic sources and the exact generated target schema,
passes the production reconciler, detects eight rollback-isolated mutations,
round-trips finite float4/float8 rounding plus masks/IEEE/sentinel/integer/
array edges through PostgreSQL, and proves exact scratch absence. Normal tests
never access the persistent target or immutable source holdings.

```bash
pytest tests/test_generate_conformance_v11.py \
  tests/test_reconciliation_core_v11.py \
  tests/test_reconcile_values_v11.py -v
python src/etl/generate_conformance_v11.py --check
```

## Generated schema reference

`test_generate_schema_docs_v11.py` proves that Gate 3.12 maps every one of the
32 dictionary fields, renders all 1,448 mirror columns and the fixed provenance
contract deterministically, validates the bounded live snapshot, and rejects
unsafe or drifted output paths. It also freezes every file under `assets/`
byte-for-byte, including the supplied icon, while checking the repository's
current operational orientation.

```bash
pytest tests/test_generate_schema_docs_v11.py -v
```

## Generated ETL v2 verification surface

`test_generate_verification_surface_v11.py` proves exact configured input
seals, full dictionary-to-conformance and manifest-to-provenance joins, all 14
findings, complete 49/793/11/17 appendices, 261,975 quality-flag rows, deferred
T_A questions, blank operator dispositions, atomic output classification, CLI
redaction, the no-source/no-database call graph, and the exact active-to-archive
central-spec transition. The transition accepts one regular sealed inode at
the active or durable archive path and rejects duplicate, absent, linked, or
redirected states.

The Gate 3.14 post-archive simulation additionally proves that archive-only
central-spec bytes reproduce all sealed dictionary semantic rows without
changing the 13 historical provenance locators, while the schema, conformance,
and verification-surface check functions remain byte-identical.

```bash
pytest tests/test_generate_verification_surface_v11.py -v
python src/etl/generate_verification_surface_v11.py --check
```

## Manifest validator

`test_build_data_manifest.py` proves the manifest machine contract in two layers.

## Isolated fixture tests

A passing temporary control (small root + its exact manifest) is mutated one
property at a time; each test asserts a nonzero exit and the named diagnostic:

| Mutation | Diagnostic |
|----------|------------|
| Missing header | `Header mismatch` |
| Renamed header field | `Header mismatch` |
| Reordered header | `Header mismatch` |
| Duplicate key | `Duplicate key` |
| Added `.git/config` row | `Git-internal path` |
| Manifest-only row missing on disk | `Manifest row missing on disk` |
| Disk-only file | `Disk file missing from manifest` |
| Hash-only drift | `Hash mismatch` (only) |
| Size-only drift | `Size mismatch` (only) |
| Mtime-only drift | `Mtime mismatch` (only) |

## Production tests

- The committed CSV is byte-for-byte the serialized `0f3e31d` baseline minus
  its 29 `.git/**` records (CRLF convention, order, and final newline included).
- Structure: exact ordered header, 155 data rows, 103 root-1 / 52 root-2,
  unique `(root, relative_path)` keys, zero `.git/**` paths.
- Full read-only production verify over both configured roots (integration;
  hashes ~131 GB, allow several minutes).

## Running

```bash
pytest tests/test_build_data_manifest.py -v              # full suite
python src/inspection/build_data_manifest.py --verify    # production verify
python src/inspection/build_data_manifest.py --verify \
  --csv <csv> --root <dir> [--root <dir>:git]            # isolated target
```

## P2R-04a and P2R-04b amendment regressions

`test_specz_linkage_evidence_regressions.py` runs the two evidence generators
against small in-memory source-mirror fixtures. It covers three defect
families, and every family carries a negative control that requires the
assertion to be capable of failing.

| Family | What it protects | Negative control |
|---|---|---|
| D1, identifier-space conflation (gate A1.1, repaired at A2.4) | Each stored `id_specz_khostovan25` value is paired with the catalog source that *carries* it, asserted as an association against a fixture reduction that shares no code with `pair_catalog_link_carriers`. No D1 assertion is written against a separation. | Index-arithmetic and position-dependent pairings are run through the same assertion and required to be rejected, naming the link value and both candidate sources. |
| D2, silent category loss (gate A1.1, repaired at A2.4) | Every observed `Confidence_level` and `Flag` category appears in the rendered distribution, and every stated total equals a population counted independently from the fixture. No assertion compares two generator fields. | A dropped category and a perturbed total are run through the same check and required to be rejected. |
| A1.2 identifier lookup (repaired at A2.5) | `Id_COSMOS25` is resolved to a catalog row rather than used as a row position, proved on a fixture whose identifiers are a permutation of their positions. An identifier the catalog does not carry halts. | Substituting an identifier-as-position lookup is required to make the namespace separation non-zero. |

The fixtures are deliberately hostile: catalog identifiers are unordered and
non-contiguous, one link value collides with a catalog identifier, and
another matches none.

```bash
pytest tests/test_specz_linkage_evidence_regressions.py -v
```

The two live evidence commands the suite exercises in fixture form are
read-only and run through the one approved transport:

```bash
doppler run --project ml01 --config dev -- \
  python src/etl/verify_specz_linkage_v11.py
doppler run --project ml01 --config dev -- \
  python src/etl/characterize_specz_linkage_v11.py
```

## P2R-04 spec-z linkage tests

`test_dictionary_seal.py` gains the gate 4.2 mutation proof: duplicating one
`specz_compilation_all` target identifier must fail the dictionary validator
with `Identifier collision`. The renamed galaxy-level table and the
twelve-table/twelve-row boundaries flow through every existing suite; the
Gate 3.11 reconciler suite pins its historical eleven-table case filter; the
Gate 3.13 verification-surface suite installs a seal-checked historical-bytes
provider from the local git object store (ref `e65242a`) so the frozen
operator document regenerates while the compiler stays offline. The slow
`test_default_check_reproduces_tracked_dictionary_byte_identical` re-profiles
every source (~34 minutes on ML01) and asserts the 1,448-row byte-identical
reproduction.
