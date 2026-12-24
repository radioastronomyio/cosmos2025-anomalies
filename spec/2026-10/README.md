---
title: "October 2026 spec archive"
description: "Completed local work specifications and their review state"
author: "Codex"
date: "2026-10-04"
version: "1.0"
status: "Active"
tags:
  - type: directory-readme
  - domain: agent-specs
related_documents:
  - "../README.md"
  - "../../work-logs/worklog-2026-10-04-p2r05-errata.md"
---

# October 2026 spec archive

| Spec | Result |
|---|---|
| [P2R-05 evidence errata](2026-10-04-cosmos2025-spec-01-p2r05-errata.md) | Gates 0 through 4 complete locally; Claude review pending; sealed product and adoption questions unchanged |
| [P2R-06 T_A v2 design](2026-10-05-cosmos2025-spec-p2r-06-ta-v2-design.md) | Gates 6.1 through 6.5 complete; proposed design contract published at `docs/research/ta-v2-design/`; closed issues #4/#5; merged as PR #6 (`156cb9e`) under Don's closeout instruction; repaired by P2R-06a |
| [P2R-06a T_A v2 design repairs](2026-10-05-cosmos2025-spec-p2r-06a-ta-v2-design-repairs.md) | Gates A1.1 through A1.9 on `task/p2r06a-ta-v2-design-repairs`: nine PR #6 findings repaired with discriminating fixtures/mutations, five 2026-10-16 design decisions bound as proposed material, exposure log recorded, joint candidate pair added under TA2-Q07, review surface extended to TA2-Q08 |
| [P2R-06b PR 7 review fixes](2026-10-05-cosmos2025-spec-p2r-06b-ta-v2-review-fixes.md) | Gates A2.1 through A2.10 on the existing amendment branch. Synthetic repairs and full replay evidence are ready for independent review. |

This dispatch explicitly placed the errata spec in gitignored errata staging. This
archive copy preserves those bytes for local commit review; the staged copy
is retained. It is not an active queue entry or an amendment to the frozen
September P2R-05 scientific specification. Don owns publication and disposition.

The P2R-06 row is a byte-identical archive copy of the centrally dispatched
spec; the central month archive (`/opt/agents/repos/spec/2026-10/`) is
authoritative for those bytes.
