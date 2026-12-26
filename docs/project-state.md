<!--
---
title: "Project State"
description: "Current phase, database inventory, data holdings, and environment for cosmos2025-anomalies"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-26"
version: "1.2"
status: "Active"
tags:
  - type: reference
  - domain: data-engineering
  - domain: documentation
  - tech: python
  - tech: postgresql
related_documents:
  - "[Unit Conventions](reference/unit-conventions.md)"
  - "[Science Opportunities](research/science-opportunities.md)"
  - "[v1.1 Readiness Review](research/v11-readiness-review.md)"
---
-->

# Project State

Operating state of `cosmos2025-anomalies`: phase, live database inventory, data holdings, and compute environment. AGENTS.md links here for everything time-sensitive; this document is the router target for current-state narrative and table inventories.

---

## 1. Phase and Posture

The v1.1 ETL v2 mirror passed source integrity, schema, load, provenance,
conformance, and full-coverage value reconciliation through Gate 3.11. It is
built and verified in `cosmos2025_v11.source`. P2R-04 extended the mirror
with the measurement-level spec-z compilation (`specz_compilation_all`),
renamed the galaxy-level table to `specz_compilation_unique`, and produced
the linkage evidence review surface; its gates 4.1-4.6 are sealed with the
load seal declared.

The database service moved to **pgsql03** on December 22, 2026. The
December 26 preparation verified TCP connectivity from ML01 and corrected
the host in its local COSMOS analyst handoff. No PostgreSQL login or query
ran in that check. The earlier analyst test and the separate MetaMCP
connector do not establish current direct access.

The P2R-05 spectroscopic association and eligibility product (operator
approval 2026-09-22, spec v1.0 with P-01..P-09 frozen) is built, installed,
and mechanically sealed in `cosmos2025_v11.analysis` (see section 2). Don
scientifically adopted it with conditions on 2026-10-05, as recorded in
`research/specz-science-p2r05/review.md`. Downstream work follows the
S5-Q01 through S5-Q05 conditions. The sealed database rows retain the frozen
`pending_scientific_adoption` value because no database transition is
defined or authorized; that mechanical value does not prohibit work approved
under the recorded conditions.

The T_A v2 [design](research/ta-v2-design/) and TA2-Q01 through TA2-Q08
were accepted with conditions on December 26. P2R-07 remains at preparation.
A separate order is required for any development extraction. Validation
and holdout stay closed.

The retired `cosmos2025.catalog` v1 objects remain a read-only comparison
baseline. No DDL or DML runs against either database outside an approved
central-queue spec.

Open items the restart addresses, carried from the May/July diagnostic work as frozen inputs to the T_A v2 design unit (not facts to re-verify, not defects to fix in passing):

- The ~0.24 dex conditional mass offset between LePhare and CIGALE (unconditional `t_mass` mean -1.001 with `sigma_sys_mass = 0.1` dex, per the May report).
- The censoring-dominated SFR tension ranking: the analysis sample gates on `sfr_inst > 0 AND sfr_100myr > 0`, so `t_sfr_100` is **not** well calibrated as a ranking statistic despite its bulk pull statistics (mean 0.302, std 0.980) looking nominal: the top of the ranking is dominated by sources censored near the positivity floor. The phrase "well calibrated" does not apply to `t_sfr_100` without this qualification.
- The dimensionally incoherent `chi2_ratio` column in `catalog.tension_scalars` (a ratio of LePhare `chi2_best` to CIGALE `chi2_red_best_fit`, which are not commensurable quantities). It stays as recorded; its repair is a T_A v2 decision.

---

## 2. Database inventory

### Verified v1.1 source mirror

The current endpoint is pgsql03 on port 5432. Database `cosmos2025_v11`
uses the `source` and `analysis` schemas. The sealed inventories below
describe earlier verified products. Gate 7.1 must check the current
[analyst contract](../configs/README.md#analyst-access) and installed
identities before the first authorized study read.

| Table | Rows | Dictionary columns | Boundary |
|-------|-----:|-------------------:|----------|
| `source.photometry_primary` | 784,016 | 288 | Primary photometry plus `source_row` |
| `source.photometry_aper` | 784,016 | 150 | Non-PSF-homogenized aperture photometry plus relational metadata |
| `source.lephare` | 784,016 | 45 | LePhare plus relational metadata |
| `source.cigale` | 784,016 | 58 | CIGALE plus relational metadata |
| `source.ml_morpho` | 784,016 | 152 | ML morphology plus relational metadata |
| `source.bulge_disk` | 784,016 | 463 | Bulge/disk morphology plus relational metadata |
| `source.galight_morph` | 784,016 | 206 | Galight morphology plus relational metadata |
| `source.lss_overdensity` | 164,155 | 4 | Hatamnia supplement |
| `source.galaxy_groups` | 1,678 | 14 | Toni groups |
| `source.galaxy_group_memberships` | 1,745,652 | 4 | Toni memberships |
| `source.specz_compilation_unique` | 261,975 | 32 | Khostovan spec-z compilation, galaxy level |
| `source.specz_compilation_all` | 482,579 | 32 | Khostovan spec-z compilation, measurement level (P2R-04) |
| `source.provenance` | 12 | 13 | Project infrastructure; one registration per mirror |

The twelve mirrors contain 1,435 native columns plus seven `source_row` and
six injected `id` fields. Only FITS masks and NaN become SQL NULL; finite
sentinels remain source values. Complete schema and provenance evidence is in
[`reference/schema-v11.md`](reference/schema-v11.md).

Spec-z linkage state (P2R-04, disposed by P2R-05): the catalog column
`photometry_primary.id_specz_khostovan25` does not resolve against the held
DR1.1 compilation and is mirrored as shipped with a semantic note and database
comment recording the finding. The correct join path is the compilation's own
`Id_COSMOS25` crossmatch into `photometry_primary.id` (zero-separation
coordinate identity, verified). The D-01..D-07 closed questions are disposed
by the operator-approved P2R-05 policy
([`research/specz-science-dispositions.md`](research/specz-science-dispositions.md)).

### P2R-05 derived product (scientifically adopted with conditions)

Database `cosmos2025_v11`, schema `analysis`. Mechanically sealed
2026-09-22 and scientifically adopted with conditions on 2026-10-05.
Downstream work must follow the S5 conditions in
`research/specz-science-p2r05/review.md`. Every sealed row retains the
frozen `pending_scientific_adoption` value; no database transition was
defined or performed.

| Table | Rows | Content |
|---|---:|---|
| `analysis.specz_p2r05_runs` | 1 | Run identity, policy/input/implementation identities, content digests, seal evidence (run `1e604a81...`) |
| `analysis.specz_p2r05_measurements` | 482,579 | Measurement audit over `_all`: 32 native fields preserved plus association, numeric/quality predicates and reasons |
| `analysis.specz_p2r05_sources` | 784,016 | One summary per catalog source: preferred entry with tie provenance, conflict flags with witnesses, classification evidence, finalized eligibility (18,402 primary galaxy / 668 separate validation), exclusion reasons |
| `analysis.specz_p2r05_splits` | 784,016 | Frozen P-06 tile partitions (4 holdout / 4 validation / 12 development tiles; zero unassigned) |

The earlier seal recorded analyst SELECT on all four tables and no analyst write privilege. Review
surface: [`research/specz-science-p2r05/review.md`](research/specz-science-p2r05/review.md).

### Read-only v1 baseline

Database `cosmos2025`, schema `catalog`, remains
read-only historical evidence under the named `baseline_v1` configuration.

### Phase 1 tables (v1 ETL, complete)

| Table | Source | Rows | Notes |
|-------|--------|------:|-------|
| `catalog.photometry_core` | Master catalog ext 1 (Photometry) | 784,016 | 158 scalar columns. Array columns and band-repeated `flux_model` skipped. |
| `catalog.lephare` | Master catalog ext 2 (LePhare) | 784,016 | 44 columns. Values in **log10** space (see unit conventions). |
| `catalog.cigale` | Master catalog ext 4 (CIGALE) | 784,016 | 56 columns. Values in **linear** space. 24.9% NULL (unfittable). |
| `catalog.morphology` | Master catalog ext 5 (ML-Morpho) | 784,016 | 31 columns. 42.1% NULL morph_flags. |
| `catalog.lss_overdensity` | Hatamnia et al. | 164,155 | `density_excess` (1+delta). 20.9% coverage of full catalog. |
| `catalog.galaxy_groups` | Toni et al. | 1,678 | Groups to z=3.7. |
| `catalog.galaxy_group_memberships` | Toni et al. | 1,745,652 | 364,674 unique galaxies across 1,678 groups. |

Historical v1 extraction converted finite sentinels to NULL and sanitized
identifiers. That behavior is not the v1.1 source-mirror rule.

### Phase 2 products (T_A v1, superseded by pending T_A v2)

| Object | Type | Rows | Notes |
|--------|------|------:|-------|
| `catalog.v_analysis_sample` | Materialized view | 553,830 | One-column `id` filter view. Four plausibility gates: catalog security, convergence, physical plausibility, information content (`nbfilt >= 5`). No chi2 threshold. |
| `catalog.tension_scalars` | Persistent table | 553,830 | 20 columns: raw cross-code deltas, propagated uncertainties, `t_mass` / `t_sfr_inst` / `t_sfr_100`, chi2 context (including the known-defective `chi2_ratio`), `has_f770w`, `is_quiescent_lp`. |

Diagnostics of record: `docs/phase2-tension-diagnostic-report.md` (2026-05-02 run).

---

## 3. Data Holdings (v1.1)

The v1 catalog file set is retired (path retirement recorded in the P2R-01 worklog). The project now runs on the v1.1 holdings downloaded 2026-08-14/15, pinned by the SHA-256 manifest at `docs/reference/data-manifest-v1.1.md` (machine layer: `data-manifest-v1.1.csv`). Structural characterization: `docs/reference/master-catalog-profile-v1.1.md`.

| Root | Contents |
|------|----------|
| `/mnt/nvme01/cosmos-web-dr1-catalog/` | v1.1 master catalog and per-extension FITS products (photom primary/secondary, LePhare, CIGALE, bulge-disk, galight/ML morphology, AGN-DESI cross-id), LePhare PDFz pickle and SEDs HDF5, detection images, star masks, column descriptions, arXiv paper source, supplements (`hatamnia-lss/`, `toni/`). Raw and immutable. |
| `/mnt/nvme01/cosmos-web-dr1-catalog-manifest/` | Immutable manifest tree. Keep the tracked SHA-256 files unchanged as well. |
| `/mnt/nvme01/cosmos-p2r07/` | Separate Samsung work root. Only the [three mapped directories](../configs/README.md#ml01-placement) are eligible under a named order. |
| `reference-files/speczcompilation` (operator-stated) | Spec-z compilation checkout (Khostovan et al.), LFS-backed; absolute path and HEAD SHA pinned in the manifest. |
| `vps3557752:/opt/agents/repos/cosmosweb2025-data/CIGALE_SEDs_v1/` | Off-box CIGALE per-source SEDs (~175 GB). Not downloaded; deferred. Per-source lookups for candidate characterization, never bulk-loaded. |

The retired desktop holdings (`D:\...` SED archives) are no longer referenced; retirement recorded in the P2R-01 worklog.

---

## 4. Repository Layout

```
cosmos2025-anomalies/
├── assets/                       # Banner images, diagrams
├── configs/                      # data_paths.yaml: paths, DB env contract
├── docs/
│   ├── documentation-standards/  # Templates, tagging vocabulary, style guide
│   ├── reference/                # Column schemas, manifests, profiles, flags
│   └── research/                 # GDR results, ETL one-pager, reviews
├── internal-files/               # Human source materials (gitignored)
├── notebooks/                    # Exploration, EDA
├── recycle-bin/                  # Agent trash can (README tracked, contents ignored)
├── spec/                         # Repo archive/index; dispatch: /opt/agents/repos/spec/
├── src/
│   ├── etl/                      # v1 FITS → parquet → psql pipeline
│   ├── features/                 # Derived feature computation
│   ├── inspection/               # v1.1 structural inspection utilities (P2R-01)
│   ├── detection/                # Anomaly detection methods (future)
│   └── utils/                    # Config loading, DB helpers
├── tests/
├── work-logs/                    # Date-based session logs
├── AGENTS.md                     # Agent instructions and work-spec contract
├── CLAUDE.md                     # Points at AGENTS.md
└── README.md
```

---

## 5. Compute Environment

| Environment | Role | Compute |
|-------------|------|---------|
| ML01 | Execution on a reviewed checkout with the local analyst handoff | 5950X, 128 GiB, A4000. Samsung for writes, ORICO for read-mostly inputs |
| pgsql03 | PostgreSQL 19 research service | 12 vCPUs, 48 GiB RAM |
| vps3557752 (storage server) | Off-box SED archive root | Not an execution host |

---

## 6. Key Reference Files

| What | Where |
|------|-------|
| Data path configuration | `configs/data_paths.yaml` |
| Generated v1.1 schema reference | `docs/reference/schema-v11.md` |
| v1.1 pinned data manifest | `docs/reference/data-manifest-v1.1.md` |
| v1.1 structural profile | `docs/reference/master-catalog-profile-v1.1.md` |
| v1 documented profile (historical) | `docs/reference/master-catalog-profile.md` |
| v1 column schemas (historical) | `docs/reference/columns-*.txt` |
| Unit conventions (log10 vs linear) | `docs/reference/unit-conventions.md` |
| Phase 2 tension diagnostics (May run) | `docs/phase2-tension-diagnostic-report.md` |
| ETL verification report (v1) | `docs/verification-report.md` |
| Codex pre-commit review (Phase 1) | `docs/research/phase1-precommit-codex-review.md` |
| ETL pipeline specification (v1) | `docs/research/etl-pipeline-one-pager.md` |
| Quality flag definitions | `docs/reference/quality-flags.txt` |
| LSS overdensity schema | `docs/reference/large-scale-structure-in-cosmos-web-readme.txt` |
