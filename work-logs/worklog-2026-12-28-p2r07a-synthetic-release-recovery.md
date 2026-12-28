<!--
---
title: "Worklog — P2R-07a synthetic disclosure and recovery repairs"
date: "2026-12-28"
status: "Draft for Claude review"
spec: "P2R-07a Order A v0.2 synthetic rehearsal only"
authority: "ACT-20261228-1a62a8"
git:
  branch: "task/p2r07a-l1-l2-synthetic-repairs"
  base: "48de04fe3841e2bf6b45b6285493704d02ea69ee"
tags:
  - type: worklog
  - domain: testing
---
-->

# P2R-07a synthetic disclosure and recovery repairs

Don authorized the two synthetic repairs from Claude's December 26 Order A
review and a draft pull request for Claude's recheck. GitHub `main` was the
Gate 7.1 merge from PR #12. At startup there were zero open pull requests and
the repair branch name was unused. Work took place in a fresh scratch clone on
ml01a. The shared checkout was left in place.

The Order A v0.2 sheet and synthetic integration packet matched their manifest
SHA-256 values `828703c58b5f1a16b820c8d5a52e0f070cc542f5364a260287a439edc7d86569`
and `f8c4818f8d631a905fab141defeede60c2e2641f3705454f8432d0d04f08a1a3`.
The [standalone test package](../tests/ta_v2_order_a/README.md) contains the
reviewed writer, controller, verifier and disclosure code needed for this
rehearsal. It uses an in-process adapter, invented records and injected time.

- L1 gives the pooled and twelve tile counts priority. The 40-member synthetic
  slice is considered as a separate pooled family, subject to the same global
  partition of observable memberships. Its unsafe overlaps suppress the sparse
  family while retaining every profile count. The adversarial checks cover
  19/20 boundaries, paired intersections, complements and a three-family case
  that passes every pairwise check but would expose a 19-member intersection.
- L2 persists a 240-second charge when a restart is approved, before more units
  can be verified. The grant is still based on the last recorded charge and can
  only reduce the stop. A grant that cannot cover the crash interval and leave
  positive time holds. Tests cover 600/601 seconds of staleness, two crashes,
  stale grants, attempts to grow the budget and the last second at the ceiling.

The original isolated rehearsal passed 273 tests. The draft passed 230 targeted
tests and 279 tests in a disposable replay of the integration packet. The replay
updated the invented grant and recovery expectations to account for the new
charge. The two loopback integration scenarios and all 20 archived cases
matched the original reference reader. Removing the cross-family check broke
three disclosure cases. Removing the restart charge broke five recovery cases.

Return this branch to Claude for synthetic review. L3 and L4 remain outside
this dispatch. CAB's own reader qualification and any live admission require
separate decisions.
