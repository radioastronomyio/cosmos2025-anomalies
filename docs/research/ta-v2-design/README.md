<!--
---
title: "T_A v2 Design"
description: "Proposed scientific design contract for the T_A v2 cross-code disagreement features: input contract, feature contract, scientific design, evaluation protocol, exposure log, synthetic validation, and review surface; repaired by P2R-06a after the nine PR #6 review findings"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-10-16"
version: "2.0"
status: "Active - proposed, pending approval"
tags:
  - type: directory-readme
  - domain: astronomy
  - domain: sed-fitting
  - domain: feature-engineering
related_documents:
  - "[P2R-05 Review and S5 answers](../specz-science-p2r05/review.md)"
  - "[Unit Conventions](../../reference/unit-conventions.md)"
  - "[Project State](../../project-state.md)"
---
-->

# T_A v2 Design

Everything in this directory is a **proposed design contract** for the T_A v2
feature unit. Nothing here is adopted, fitted, installed, or released. Every
scientific choice carries `proposed_not_adopted`; the approval surface is the
open question set TA2-Q01 through TA2-Q08 in [review.md](review.md), which
only Don answers. P2R-06b resolves the synthetic findings on the PR 7
branch and adds open technical questions B2-Q01 through B2-Q04 for the
independent review. Real-data fitting, installation, scoring and release
await separate authorization.

## Contents

| Path | Content | Gate |
|---|---|---|
| [input-contract.md](input-contract.md) | S5 decision binding, interface inclusions/exclusions, inherited identities, explicit populations, and the per-field source-semantics inventory | 6.1 |
| [input-identity.json](input-identity.json) | Machine-readable identity record (pins, digests, locators, authorizing-spec manifest) for the design boundary | 6.1 / A1.6 / A1.9 / A2.10 |
| [feature-contract.yaml](feature-contract.yaml) | Machine-readable proposed outputs: grains, formulas, states, precedence, reason codes, permitted fitters, forbidden dependencies; v0.3.0-proposed after the P2R-06b repairs | 6.2 / A1.2-A1.8 / A2.1-A2.6 |
| [scientific-design.md](scientific-design.md) | Rationale, alternatives, and limits for every scientific choice in the feature contract | 6.2 / A1.3 / A1.4 / A1.8 |
| [fixtures.json](fixtures.json) | Synthetic-only fixture corpus with expected results and named mutation controls (72 cases, 34 mutations, eight floor checks, and kernel/fit/math/demo checks) | 6.3 / A1.2-A1.8 |
| [validation-results.json](validation-results.json) | Recorded validator results: case IDs, expected/observed behaviour, hashes, executable reproduction record, exit codes | 6.3 / A1.9 / A2.10 |
| [evaluation-protocol.md](evaluation-protocol.md) | Preregistered development/validation/holdout plan, split-use rules, joint-candidate criteria, sensitivity plan, uncertainty plan | 6.4 / A1.1 / A1.7 |
| [exposure-log.md](exposure-log.md) | Design-stage data-exposure record: pre-partition history, the 2026-10-16 coordinator queries verbatim, the prospective development-only query rule, the A1.5 support count | A1.1 / A1.5 |
| [review.md](review.md) | The review surface: findings TA2-F01..F17, the PR #6 response table, the P2R-06b response, and the open TA2 and B2 questions | 6.4 / A1.8 / A1.9 |

## Standing rules for this directory

- No observed T_A values are fitted, ranked, or reported; every illustrative
  number is labelled synthetic. The single authorized development-only
  support count is recorded in the exposure log.
- The three frozen inputs (the ~0.24 dex conditional mass offset, the
  censoring-dominated SFR ranking, the dimensionally incoherent historical
  `chi2_ratio`) are design inputs, never re-diagnosed or re-voted.
- A secure spectroscopic redshift is never treated as stellar-mass or SFR
  truth, and the separate labelled diagnostic population has no path into
  primary fitting.
- The sealed P2R-05 product and every source table are read-only inputs.
