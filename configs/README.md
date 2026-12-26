<!--
---
title: "Configuration"
description: "Configuration files for data paths, database connections, and pipeline parameters"
author: "VintageDon"
date: "2026-12-26"
version: "1.8"
status: "Active"
tags:
  - type: directory-readme
  - domain: configuration
---
-->

# Configuration

Configuration files consumed by pipeline source code. All paths and connection parameters are centralized here — source code never hardcodes data locations.

---

## Files

| File | Description |
|------|-------------|
| `data_paths.yaml` | Master config. Defines immutable inputs, generated dictionary/DDL/schema reference, named v1 baseline, bootstrap verification transport, v1.1 read-only runtime contract, scratch/persistent targets, handoff, and bounded ETL settings; the `specz_science` section resolves P2R-05 staging, evidence, snapshot, and analysis-table paths (implementation configuration only) |
| `specz_science_policy_v1.yaml` | P2R-05 frozen science policy (policy id `p2r05-specz-policy-v1`): association, quality and secure predicates, preferred-entry and conflict rules, eligibility routing, frozen split algorithm, sensitivity variants, adoption state. Validated by `src/features/specz_science/policy.py`; no default or override may change it |
| `.gitkeep` | Placeholder to preserve directory in git |

---

## ML01 placement

The Samsung enterprise drive at `/mnt/nvme01` holds separate input and work trees.
The ORICO at `/mnt/nvme02` is for read-mostly storage. Both mounts are writable.
The project protects the inputs regardless of filesystem permissions.

| Key in `data_paths.yaml` | Purpose |
|---|---|
| `data_root` and `p2r07.raw_manifest_root` | Immutable raw catalog and its separate manifest. Keep the repository SHA-256 files unchanged too. |
| `p2r07.expected_device` | The [admission checks](../src/features/ta_v2/admission/README.md) refuse the default null value. Supply a verified device only under an Order A dispatch. |
| `p2r07.work_root` | Dedicated Samsung parent `/mnt/nvme01/cosmos-p2r07`. No authorization to write its siblings. |
| `p2r07.staging_dir` | Staging under `staging/`. Preserve the preparation receipt. |
| `p2r07.snapshot_dir` | A separately ordered snapshot under `snapshot/`. Never overwrite a sealed snapshot. |
| `p2r07.temporary_dir` | Job scratch under `tmp/`. No default system temporary directory. |

Before a write, verify the Samsung mount, available space, access and the
resolved paths of every existing ancestor. Require the three distinct direct
children shown above. Reject links, nested mounts, traversal, unexpected
devices and fallback paths. Use fresh run destinations. Keep `processed`,
`specz_science` and their historical outputs unchanged. The mapping records
the placement tested during preparation. It grants no permission to start a run.

## Analyst access

Use pgsql03 for the v1.1 mirror. Read the five names in `database.runtime_v11`
from the ignored local file at `specz_science.analyst_env_handoff`. Keep the
existing `PGSQL01_HOST`, `PGSQL01_PORT`, `PGSQL01_COSMOS2025_V11_DB`,
`PGSQL01_COSMOS2025_V11_USER` and `PGSQL01_COSMOS2025_V11_PASSWORD` names.
The legacy loader prefers process variables. Start with inherited connection
and administrator settings cleared. Reject missing fields or an effective
destination that differs from the expected host and port in `p2r07`.

The December 26 check established TCP reachability and corrected the direct
ML01 handoff. A separately authorized Gate 7.1 must verify the database, both
session and current role, effective SELECT-only rights and default and current
transaction read-only settings on a fresh connection. Stop on mismatch. Do
not force a read-only session to mask a different default or issue a test write.

## Historical bootstrap and verification

Only approved bootstrap and verification tools use administrator settings.
Keep the flat `database` transport keys separate from `database.runtime_v11`.
Store no secrets in the repository. The `baseline_v1` contract keeps
`cosmos2025.catalog` read-only.

Gate 3.7 fixes the persistent target to `cosmos2025_v11`, the login role to
`cosmos2025_v11_ro`, and the ignored handoff to
`internal-files/cosmos2025-v11.env`. The config also bounds COPY frames at
2,000 rows and requires at least 50 GiB free on the PostgreSQL data volume
immediately before creation. The create/load CLI refuses any pre-existing
target and has no table-reload path. `--finalize-admin` accepts only an exact
retained seven-master load with absent role/handoff and completes administration
only after exact nullability and canonical constraint-definition checks,
without FITS reads or COPY. `--verify-only` performs post-load inspection.
The active operator-corrected credential scope is `ml01/dev`. No Doppler value
is imported, changed, or written by the repository.

Gate 3.7 tested privileges through session authorization on the previous
server. Direct analyst access there was verified in September. Those checks
cannot establish the privileges of a new session on pgsql03.

Gate 3.12 adds `dictionary.schema_v11_docs` for the generated
`docs/reference/schema-v11.md` artifact. Its generator performs one bounded
read-only live catalog/count observation and no immutable-source read.

Gate 3.13 adds the `verification_surface` block for tracked worklog/science/
index inputs and the generated `docs/research/etl-v2-verification.md` output.
That compiler is offline: it reads no source holding, handoff content, Doppler
value, or PostgreSQL state. Gate 3.14 adds its durable policy locator under
`verification_surface.central_spec_archive`; the semantic-source key retains
the historical active path sealed into the dictionary. During closeout only,
the compiler and dictionary reader accept the byte-sealed active-queue inode
when the archive target is absent; after archival they accept only the archive
inode while continuing to emit the historical dictionary locator. Duplicate,
absent, linked, or redirected lifecycle states fail.

---

## Related

| Directory | Relationship |
|-----------|--------------|
| [Repository Root](../README.md) | Parent directory |
| [src/etl/](../src/etl/) | ETL scripts that consume `data_paths.yaml` |
