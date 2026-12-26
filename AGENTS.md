<!--
---
title: "Agent Instructions"
description: "Repository identity, constraints, conventions, and the work-spec execution contract for cosmos2025-anomalies"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-26"
version: "2.2"
status: "Active"
tags:
  - type: policy
  - domain: documentation
related_documents:
  - "[Project State](docs/project-state.md)"
  - "[Unit Conventions](docs/reference/unit-conventions.md)"
  - "[Science Opportunities](docs/research/science-opportunities.md)"
---
-->

# Agent Instructions

## Repository Identity

Systematic anomaly detection on the COSMOS-Web DR1 photometric catalog
(Shuntov et al. 2025): catalog-level feature analysis across 37-band
photometry and two independent SED-fitting codes (LePhare, CIGALE), without
proprietary data or image-level analysis. The verified v1.1 ETL v2 mirror is
the release-driven data boundary. The v1 catalog remains a read-only baseline.
ML01 reached pgsql03 over TCP on 2026-12-26. The next approved live run must
verify the analyst role and read-only settings before reading the mirror.
P2R-07 preparation grants no science access. The
P2R-04 spec-z linkage surface (docs/research/specz-linkage-evidence.md) is
disposed by the operator-approved P2R-05 policy
(docs/research/specz-science-dispositions.md): the catalog's
`id_specz_khostovan25` column does not resolve against the held DR1.1
compilation; the correct spec-z join path is the compilation's
`Id_COSMOS25` crossmatch. The P2R-05 spectroscopic association and
eligibility product is built, installed, and mechanically sealed in
`cosmos2025_v11.analysis` (run record `analysis.specz_p2r05_runs`) and was
scientifically adopted with conditions on 2026-10-05, as recorded in
docs/research/specz-science-p2r05/review.md. Downstream work must follow those
S5-Q01..S5-Q05 conditions. The sealed database rows retain the frozen
`pending_scientific_adoption` value because no database transition is defined
or authorized by that decision record.

## Context Loading

Agents working on this repository should load context in this order:

1. This file (`AGENTS.md`), which covers repository identity, constraints, and conventions
2. `README.md` for project overview and current state
3. `docs/project-state.md` for the live database inventory, data holdings, and phase posture
4. `docs/documentation-standards/` for templates and standards to follow
5. Any domain-specific docs referenced below:
   - `docs/reference/unit-conventions.md` before any cross-code quantity is computed
   - `docs/research/science-opportunities.md` for the selected analysis targets (O1/O5)

## Architectural Constraints

- Raw data is immutable. Protect `data_root`, `p2r07.raw_manifest_root` and
  the tracked SHA-256 manifest. The raw catalog, manifest and P2R-07 work
  directories are siblings on ML01's Samsung enterprise NVMe.
- Under `/mnt/nvme01/`, P2R-07 may write only to the configured staging,
  snapshot and temporary directories inside `/mnt/nvme01/cosmos-p2r07/`
  under a specific order. Preserve existing receipts and sealed snapshots.
  Reject links, path escapes, an unexpected device or a missing mount. Stop
  instead of falling back to the boot disk or ORICO. See [placement](configs/README.md#ml01-placement).
- The `cosmos2025.catalog` v1 baseline stays read-only. Runtime mirror reads
  target `cosmos2025_v11.source` on pgsql03 through the analyst contract.
- Config-driven paths only: source code reads paths and DB environment variable names from `configs/data_paths.yaml`; no hardcoded data paths or connection strings.
- Administrator credentials arrive only through `doppler run --project ml01
  --config dev -- <cmd>` for authorized bootstrap or verification. Keep them
  outside analyst jobs. Never hardcode, log or commit secrets.
- Preserve the five `database.runtime_v11` variable names, including the
  historical `PGSQL01_` prefix. Use a clean environment and the local COSMOS
  handoff. Match the effective destination to `p2r07.expected_host` and
  `expected_port` before connecting. See [analyst checks](configs/README.md#analyst-access).
- Only FITS masks and NaN become SQL NULL in the source mirror. Every finite sentinel
  remains a source value; future cleaning belongs in `analysis`.
- Science logic changes (tension formulas, SFR censoring handling, `chi2_ratio`) require an approved spec; executors record defects, they do not fix them in passing.
- Agents never delete tracked files; retired content moves to `recycle-bin/` with worklog justification.
- Executors may push only their working branch and open or update its pull
  request. Merges occur only on Don's explicit instruction, performed by the
  instructed agent and recorded in the worklog with his words. Automated
  merges and direct changes to `main` are prohibited.

## Documentation Conventions

- All Markdown files require YAML frontmatter (see `docs/documentation-standards/tagging-strategy.md`)
  - Exempt: standard repo furniture (CONTRIBUTING.md, SECURITY.md, CODE_OF_CONDUCT.md, licenses) and source materials in `internal-files/`
- New directories require an interior README (see `docs/documentation-standards/interior-readme-template.md`)
- Script files require language-appropriate headers (see `docs/documentation-standards/script-header-*.md`)
- Follow dual-audience commenting (see `docs/documentation-standards/code-commenting-dual-audience.md`)
- Follow writing style conventions (see `docs/documentation-standards/writing-style-guide.md`)
- Agents never delete files; move unnecessary files to `recycle-bin/` with documented justification

## Commit Messages

- Present tense, imperative mood
- 72-character first line limit
- Spec-gated work: one commit per gate, first line referencing its gate number (e.g. `gate 1.5: repair executable environment`)
- Reference issues after first line

## Session Pattern

1. Load context (this file + README + project state)
2. Work within defined scope
3. Document changes appropriately
4. Update work-logs if significant work completed

## Executing a Work Spec

The central queue at `/opt/agents/repos/spec/` is the dispatch authority for
repo-mode work. This repository's `spec/` directory is an archive/index, not
an active queue. A dispatched central spec is the authorization; this section
is the procedure.

- **Branch:** `task/<n>-<slug>` off `main`, created at startup after `spec-startup` preflight. The executor notes the starting branch and base commit for the worklog.
- **Commits and remote operations:** one commit per gate, each referencing its
  gate number. At closeout, the executor may push only its working branch and
  open or update that branch's pull request. A merge requires Don's explicit
  instruction, must be performed by the instructed agent, and must be recorded
  in the worklog with his words. Never automate a merge or change `main`
  directly.
- **Worklog:** `work-logs/worklog-YYYY-MM-DD-<slug>.md`, appended per gate as checkpoints, sealed at close with per-gate commit SHAs and runtime facts.
- **Specs:** dispatch from `/opt/agents/repos/spec/`, named
  `YYYY-MM-DD-<series>-NN-<slug>.md`. Completed specs archive to the repository
  `spec/YYYY-MM/` index as part of the authorized closeout.
- **Closeout:** append one row to the central registry at `/opt/agents/repos/work-logs/work-registry.csv` following `spec-closeout` (ML01 estate: attestation trailers on the closeout commit, registry row with the same model string).
