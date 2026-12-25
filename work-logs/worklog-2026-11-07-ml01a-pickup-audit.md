<!--
---
title: "ML01a Pickup Audit"
description: "Development, migration, hosting, and merge-readiness assessment after the repository moved from ML01"
author: "Codex (OpenAI)"
date: "2026-11-07"
version: "1.0"
status: "Complete"
tags:
  - type: worklog
  - domain: repository-audit
  - domain: infrastructure
related_documents:
  - "[Project State](../docs/project-state.md)"
  - "[T_A v2 Review](../docs/research/ta-v2-design/review.md)"
  - "[Open PR 7](https://github.com/radioastronomyio/cosmos2025-anomalies/pull/7)"
---
-->

# ML01a Pickup Audit

Objective: assess development status, the path back to main, migration readiness, and whether an existing Nginx site needs restoration. Don authorized this analysis and conditional site restoration in chat: "Analyze the repo, and prepare a an overview report in chat for us to discuss. Approved, execute."

Outcome: the checkout and database access are usable, but local source holdings are missing and PR #7 has confirmed numerical defects. No COSMOS Nginx deployment was found. This is a standalone assessment, not a dispatched science implementation or merge. No scientific policy, source data, database objects, credentials, or host services were changed.

## 1. Development and Git state

The starting checkout was clean on `task/p2r06a-ta-v2-design-repairs` at `c26a0cd4661cfa56d29da3253420a46e22bb2abd`. Local main and the current GitHub PR base were `156cb9eee863a9fabd14e9f828991042fbe59d4b`, the PR #6 merge. GitHub confirmed the local branch head matches PR #7. The branch is nine commits ahead and zero behind main, with 22 changed files (9,703 insertions, 817 deletions). It is the only local branch with commits not reachable from main. The last implementation commit was October 16, 2026, Eastern time.

PR #7 is open, not draft, not merged, and mechanically mergeable. All seven review threads are unresolved: four P1 numerical findings and three P2 evidence/documentation findings. The repository has no open issues in the GitHub query. No combined commit statuses or PR-triggered workflow runs were returned for this head, and no tracked GitHub Actions workflow or dependency/lock manifest was found. Mechanical mergeability does not establish readiness.

The verified v1.1 ingestion and P2R-05 spectroscopic association/eligibility work are implemented. P2R-05 scientific adoption with conditions is recorded on October 5. T_A v2 is still a proposed design with a synthetic validator; it has not been fitted or installed. `src/detection/`, `src/utils/`, and `notebooks/` contain placeholders/README files. The active science priorities remain O1 cross-code disagreement and O5 environmental context. TA2-Q01 through TA2-Q08 remain unanswered. No P2R-07 dispatch was found in the central active queue/index.

## 2. Migration and hosting checks

| Check | Observed result |
|---|---|
| Execution host | `ml01a` |
| Shared interpreter | `/opt/agents/venv/bin/python`, Python 3.14.4 |
| Analyst handoff | Configured file exists, mode 0600; expected names present; no credential values rendered |
| Fresh database session | `cosmos2025_v11`, `cosmos2025_v11_ro`, `transaction_read_only=on` |
| Database metadata | Twelve source mirrors, `source.provenance`, and four P2R-05 analysis tables exist; analyst SELECT available on all 17 |
| Catalog/supplement root | `/mnt/nvme01/cosmos-web-dr1-catalog` absent |
| Alternative source mount | `/opt/agents/data-storage-read` mounted but empty |
| Spec-z source checkout | Configured `reference-files/speczcompilation` absent; reference-files redirect exists |
| Yang reference PDF | Configured cache file absent |
| Provenance manifests | Both configured CSV manifests present; no bulk source rehash attempted |
| Python packages | Core numerical packages, pytest, PyYAML, astropy, pyarrow, and psycopg3 available; psycopg2, dotenv, and jupyter absent |
| Nginx | Active; no COSMOS host/root in current config, retained ML01 config, or inspected site inventory |

Database checks used metadata only, with no scientific row retrieval, science aggregates, administrator credentials, or writes. The restricted first connection attempt could not open a socket; the approved network-enabled retry succeeded. Current table counts, content seals, and complete database permissions were not reverified by this audit.

Historical Nginx evidence is `/opt/agents/ngnix-ml01/nginx/conf.d/donfather-site-map.conf` (23 named hosts) and its retained server configuration. The November 1 inventory is `/opt/agents/repos/work-logs/reviews/2026-11-01-nginx-sites-dashboard/site-inventory.json`. Neither contains a COSMOS site. No hosting change was needed on the evidence available.

The October 17 source inventory at `/opt/agents/repos/work-logs/evidence/2026-10-17-infra-spec-01-ml01a-drain/drain-20261017-231402/source-inventory.json` records the spec-z checkout on old ML01, including materialized unique/all FITS files of 70,223,040 and 129,343,680 bytes. This is historical evidence, not verification that the old host still holds them. Recovery must preserve the existing provenance pins. The missing historical active ETL-spec pathname is not a blocker: its archive exists and the loader explicitly supports archive resolution.

## 3. Fresh verification and defects

| Verification | Result |
|---|---|
| `python -m pytest tests/test_ta_v2_design_contract.py -q -p no:cacheprovider` | 88 passed in 52.08 seconds |
| Broader bounded test selection | 552 passed, 1 failed, 7 skipped, 1 deselected in 16.04 seconds |
| Broader failure | `test_post_archive_simulation_keeps_all_four_checks_green`: missing configured primary-photometry FITS file |
| Root-level collection | psycopg2 import failures in three suites; also discovers an old test copy under ignored staging, causing a duplicate-module collision |
| Documentation checker | 21 existing frontmatter/tag violations |
| Custom-input replay probe | Both valid runs exit 0, but recorded replay drops `--fixtures` and reads a different fixture hash |

The broader run explicitly targeted `tests/`, excluded the already-run T_A suite, the two live dictionary suites, and the three suites blocked by psycopg2 (`test_compute_tension_scalars.py`, `test_specz_hazard_repairs.py`, `test_specz_linkage_evidence_regressions.py`). It deselected `test_production_full_verifier` to avoid bulk hashing and removed administrator credential variables from its environment. These results are not a full-suite pass. Full output was retained at `/tmp/cosmos2025-pickup-offline-tests-20261107.log`; temporary files are not durable provenance.

Independent synthetic probes confirmed all four P1 findings at the reviewed head:

1. `winsorized_covariance` normalizes residuals by MAD but does not restore those scales in C. Scaling both fit coordinates by ten leaves C unchanged and multiplies the reported distance by ten. This violates the archived spec's covariance units of dex squared.
2. `fit_joint_model` reuses correlation from raw residuals for the standardized joint score. The archived A1.7 spec requires a separate eligible standardized fit population. A 200-row synthetic example produces raw correlation clamped to +0.95 but standardized correlation clamped to -0.95; for z=(1,1), the two scores are 1.012739 and 6.324555.
3. `solve_sigma_sys` rejects a case with g(0)<1 despite positive roots. Residuals `[0.1, 1.001, 2.97]` and scales `[0.01, 0.1, 0.3]` produce g(0)=0.014826 and g(0.1)=3.430478, with roots near 0.0454198 and 1.3316599. A corrected policy must address multiple roots; a monotonicity assumption is insufficient.
4. A valid zero mass residual with positive LePhare interval widths, zero CIGALE error, and zero systematic floor causes a `ZeroDivisionError` in joint evaluation. The marginal path instead incorrectly drops the score.

These defects are in the synthetic design implementation; catalog prevalence was not measured. The frozen archived spec should not be rewritten to accommodate defects. The first, second, and fourth findings have explicit existing requirements; the solver requires a scientific policy decision in an authorized repair unit.

The three P2 findings are also supported: the replay argument vector omits selected input paths; its test compares only part of two fresh result payloads rather than replaying the committed evidence fully; and the CONTAM description says correlation remains near zero although the expected value is approximately 0.926. The valid replay probe changed only trailing whitespace in a scratch fixture, proving loss of the selected file without changing its scientific content. Scratch evidence: `/tmp/cosmos2025-valid-replay-audit-8cr0kyh8/`.

Documentation needs reconciliation. Project-state still points to six approval questions while the repaired review has eight. AGENTS/config comments contradict later direct-access verification, and ML01/MetaMCP operating assumptions need an ml01a-specific decision. `src/features/README.md` advertises the old tension writer, which drops/recreates v1 baseline objects; it is not a permitted restart command under current repository constraints. ROADMAP describes historical v1 completion. Treat those instructions as historical until repaired.

## 4. Files changed and handoff

This work adds this audit log and its work-log index entry only, left uncommitted on the existing working branch for discussion. There was no commit, push, merge, branch switch, database mutation, or Nginx change.

Recommended sequence:

1. Qualify ml01a paths and dependencies, recover immutable holdings from verified sources or document a deliberate remote-source arrangement, and reconcile the operating instructions. Preserve existing manifest identities; do not silently regenerate them to fit missing sources.
2. Author a bounded PR #7 correction unit covering the seven review findings, including an explicit systematic-floor root policy, independent numerical checks, and complete evidence replay. Resolve the review threads with evidence and obtain independent review.
3. Merge the repaired branch only on Don's explicit merge instruction, then return the checkout to verified main. Other retained local branches are already contained in main.
4. Record TA2-Q01 through TA2-Q08 dispositions on the corrected review surface, then dispatch the named P2R-07 development-only implementation/fitting unit. Scientific adoption, production installation, holdout evaluation, and publication remain distinct decisions.

The main recommendation is to complete migration qualification and the design repair before starting fresh catalog analysis. Database connectivity is already available; missing raw holdings chiefly block source reproduction and validation, while scientific approval and numerical correctness block the next analysis unit.
