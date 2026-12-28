<!--
---
title: "COSMOS Order A synthetic rehearsal"
description: "Offline tests for a shared disclosure floor and conservative recovery accounting"
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-28"
version: "1.0"
status: "Draft for independent review"
tags:
  - type: directory-readme
  - domain: testing
---
-->

# COSMOS Order A synthetic rehearsal

This package tests the state writer, controller, invented verifier and release
policy for Order A. Its adapter stub works in process, with invented rows,
placement facts, clock events and operator custody. The package has no
standalone live entry point.

## Contents

- `controller.py`, `cosmos_state.py` and `verification.py` coordinate the
  verified test snapshot, state history and terminal proof.
- `disclosure.py` produces the fixed count report from a sealed snapshot.
- `test_release.py`, `test_recovery.py` and `test_writer.py` test coordinated
  release, restart accounting and state writer failure cases.

## Run the checks

From the repository root in the project test environment:

```bash
python -m pytest -q tests/ta_v2_order_a tests/test_ta_v2_admission.py
```

## Disclosure and recovery

The fixed report considers the pooled total and twelve tile totals first. It
then considers an invented sparse dimension as one pooled count. Each family
must preserve the floor of 20 distinct eligible IDs in every nonempty
membership intersection across its proposed counts and every earlier released
count. The partition includes complements and the effective paired membership.
Unsafe families emit only suppression markers. A marker carries no exact count,
and a suppressed family cannot force an earlier safe family to disappear.

The 40-member example has three or four members per tile. Its pooled count
passes in isolation but is withheld alongside the tile profile. With 20
members per tile, even a nonempty sparse membership and complement in one tile
would fail the joint rule. A pooled slice could pass by spanning whole tiles or
by splitting larger tiles into parts of at least 20. The check conservatively
withholds some marginals even when a recipient cannot compute the exact joint
cells from the released counts. The review covers one fixed report from this
sealed synthetic population. Additional versions, statistics, prior releases
or recipient knowledge would need a new review of what the recipient can infer.

A restart requires a trusted grant and a stale heartbeat, starting at age 601
seconds. The grant's `remaining` is measured from the last durable elapsed
value. The writer records a recovery-only observation that charges 240 seconds
before any new work. The stop is at most the preceding stop, and the 240 seconds
reduce the new grant's usable budget. An order with 240 seconds or less holds
without publishing a new observation. The terminal proof and subsequent
restarts use the persisted charge. A crash during publication with missing or
conflicting acknowledgement still requires reconciliation.

## Provenance

The state writer, verifier, coordinator and their existing tests derive from
Claude's reviewed December 26 synthetic integration packet, whose manifest
SHA-256 is `f8c4818f8d631a905fab141defeede60c2e2641f3705454f8432d0d04f08a1a3`.
The v0.2 feasibility sheet's packet manifest is
`828703c58b5f1a16b820c8d5a52e0f070cc542f5364a260287a439edc7d86569`.
This package exercises the L1 and L2 repairs from ACT-20261228-1a62a8. Its
results cover simulated data and recovery under the fixture's assumptions.
