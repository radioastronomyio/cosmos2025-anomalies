<!--
---
title: "Worklog — P2R-06b T_A v2 review fixes"
date: "2026-10-05"
spec: "spec/2026-10/2026-10-05-cosmos2025-spec-p2r-06b-ta-v2-review-fixes.md"
run_id: "20261224T090423Z-c2f838"
status: "completed"
started: "2026-12-24T09:04:23Z"
finished: "2026-12-24T09:37:12Z"
executor:
  model: "gpt-6.2-sol"
  runtime: "codex-cli 0.179.0"
  duration: "32m 49s to local seal"
git:
  repo: "/opt/agents/repos/cosmos2025-anomalies"
  branch: "task/p2r06a-ta-v2-design-repairs"
  base: "5dd8d0ddda3e277ad85c849e7a74451d777350d1"
  commit: "Final A2.10 head in PR 7 and the central registry"
publication:
  status: "see verified PR 7 and central registry"
  ref: "https://github.com/radioastronomyio/cosmos2025-anomalies/pull/7"
tags:
  - type: worklog
  - domain: testing
---
-->

# Worklog — P2R-06b T_A v2 review fixes

## Objective

Execute the bounded synthetic and documentary repairs authorized under
ACT-20261224-0a751c, using the frozen v0.2 specification with SHA-256
`268c6bc15c5fb8b9d656066e29d7ff3bc27ab7fb42939fc442ee4bda29a06fbb`.
The launch receipt reports GPT-6.2 Sol (`gpt-6.2-sol`), high effort.
Execution is on ml01a as crainbramp, with Python 3.14.4, NumPy 2.5.4,
PyYAML 6.0.3 and pytest 9.1.1 in the shared environment.

## Gate checkpoints

### Startup

The clean amendment branch started at
`5dd8d0ddda3e277ad85c849e7a74451d777350d1`, exactly one pickup-audit
commit beyond the open PR 7 head `c26a0cd4661cfa56d29da3253420a46e22bb2abd`.
That commit changes only the audit worklog and its index. The live PR base
was `156cb9eee863a9fabd14e9f828991042fbe59d4b`. The central P2R-06a
archive matched SHA-256 `77c612032c0e251c2ddbd45fb0b4746c323a5ae0d0aac60d4e9ef7378f466871`.
The six tracked evidence pins matched the protected manifest. Copies and
hashes are retained under `staging/2026-10-16-p2r06b-execution/`
(ml01a-local, gitignored). Host checks confirmed crainbramp:agents on shared
roots with mode 2775, inherited group-write ACLs and umask 0002.

### A2.1 — floor isolation (G3)

The same solver probe on the copied baseline and repaired source rejected
both heterogeneous examples on the baseline as `no_admissible_systematic_solution`.
The repaired output returns NULL with `ambiguous_systematic_solution`
and two brackets containing the independent roots 0.04541981380197144 and
1.3316599157384856 dex, and 0.03321779363173602 and 0.17559908862466383 dex,
respectively. The equal-initial-ratios control changed from
`zero_residual_spread` to ambiguity with roots near 0.0416785944075
and 1.3301722104908 dex. The analytic unequal-scale controls returned
2.9499849219953944 dex (oracle 2.949984921995365), 0 dex, and no root
in [0, 10] dex. A zero boundary root alongside a root near
0.0369066081536 dex is ambiguous. The near-tangent control returns
`systematic_solution_unresolved`. All-zero and invalid arrays remain
separate dispositions.

Interval propagation bounds each ratio, the two median order statistics
and the piecewise derivative in squared sigma. Only monotonic intervals
with bracketed crossings are bisected. A scratch mutant restoring the
initial-negative shortcut returned no solution on the two-root control
and failed its oracle. The targeted pytest selection
`-k 'test_floor or test_sigma_sys_solve_policy_checks'` passed 17 tests
with 87 deselected. This evidence is synthetic. TA2-Q02 remains open.

### A2.2 — finite point and scale domains (N1)

A2.1 commit `50f872bf0ff84c1c2de5f36accd3571a958798ad`.
Each FX-J4 positive-infinity probe on the baseline reached a valid point
state and emitted delta, residual and score of negative infinity.
The repaired mass, instantaneous SFR and 100-Myr SFR paths each
report `invalid_or_unsupported` and NULL for all three values.
A scratch mutant disabling the declarative finiteness checks failed
all three behavioral assertions. Uncertainty tests cover absent and
non-finite values, preserve otherwise eligible raw deltas, and retain
the two independent SFR populations. Invalid systematic terms produce
NULL and an explicit reason. The native sSFR guard preserves the component
view. The focused suite passed 82 tests (90 deselected), including the
existing invalid-scale/raw-distance and relative-error boundary controls.

### A2.3 — exact zero residual (G4)

A2.2 commit `1dcd76e15f414d7ed445a4b0dce1d89b8497067e`.
With widths 0.05/0.30 dex and zero error and systematics, the baseline
returned NULL with `zero_combined_scale` in the marginal path and raised
`ZeroDivisionError` in the joint path. The repair uses the lower positive
width and a stable norm, returns marginal 0, and returns
2.065591117977289 for both joint timescales with the test correlation
of 0.25 and standardized components (0, 2). This matches the independent
quadratic-form result. A scratch zero-width mutant fails the marginal
oracle. Focused checks passed 23 tests (159 deselected), including sign,
invalid widths and a valid 1e-200 scale.

### A2.4 — explicit assignments at fit entry (N2)

A2.3 commit `4d5b024881bb7ca80cdcafa344d7ba4ab7d9491e`.
The baseline center and joint fitters synthesized development maps when
none were supplied. They also returned model parameters with explicit
holdout requests, alongside 13,820 and 200 guard diagnostics respectively.
The repaired fitters reject those requests before any estimator invocation
and return no fitted parameters. The baseline outer validator already
rejected the explicit validation injection M27 with exit 1. No real
holdout exposure is inferred. The scale checks now call an
assignment-guarded wrapper before the pure solver. Forty direct boundary
checks covered nine rejection classes and an explicit-development control
at the center, scale and each joint timescale entry. The focused suite
passed 50 tests (172 deselected).

### A2.5 — residual-unit covariance (G1)

A2.4 commit `580babea284ebf382491dbc3db41f401e9f6dc82`.
For CORE and probe (2, 1), the baseline yielded 2.8710425545435574
and 28.71042554543557 under common 10x rescaling. The repair gives
1.9364916731037083 and 1.936491673103708 with diagonal covariance
1.0666666666666669 and 106.6666666666667 dex squared. Independent
NumPy covariance and matrix solving agree under common 10x and unequal
0.3x/7x transformations, including a clamp-active fit. The six independent
oracles reject a scratch mutant omitting both MAD factors.
JOINT-1 fixture distances from independently computed residual-unit
covariance are 1.4131205618142526 (instantaneous) and 1.896560643455823
(100 Myr) for their specified probes. The focused suite passed 20 tests
(206 deselected), including substitution of R for C and fallback controls.

### A2.6 — independent joint populations (G2)

A2.5 commit `82cb07b8da2bc78a3aba29df810aee68cb6c4618`.
Two hundred explicit synthetic development rows reproduce the raw
correlation of 0. The baseline fed 0 to the standardized scorer.
The repaired fit returns standardized correlation 0.8, versus the
independent NumPy result 0.7999999999999949, using valid directional
widths of 1 and 3 specified on the training rows. Both actual scoring
paths agree with the independent matrix solve. A scratch mutant reusing
raw R fails FX-JHET on correlation and the instantaneous score.

The fallback control has 220 raw pairs in the selected cell, 20
scale-valid pairs there, and 200 at the selected redshift. Its score
uses redshift fallback while its distance uses the cell. A second
model has 200 raw pairs and zero scale-valid pairs and emits only
the distance. Both directions of timescale independence passed.
Deterministic model IDs bind the eligible input digest, bin edges,
policy, support and fitted matrices. Scoring used frozen matrices with
the estimator disabled. The 78 focused tests (170 deselected) include
all ten assignment controls at each C/R timescale boundary and the
existing marginal controls.

### A2.7 — selected inputs in replay argv (G5)

A2.6 commit `1406f0636d95c5a31ad0e7b1479c5820c8cbd01c`.
A fresh baseline custom-input run and its recorded replay both exited 0
but the replay substituted defaults on all three inputs and lost the
fixture description discriminator. The selected vs replayed SHA-256
prefixes were contract 6dc1eb79 vs 2f0f4368, fixtures 0a894467 vs
6aa27143, and identity 2459f762 vs 6b788ce9. On repair, all three
custom input hashes match their replay and the selected bytes
(contract 07c1618d, fixtures 5434afb2, identity 2459f762).
The fixture description persists. Removing each recorded selector
changes its corresponding digest. Tests passed paths containing spaces,
dollar signs, parentheses, semicolons and quotes as argv from a non-root
directory, and reproduced the explicit NONE mutation selection. Original
and committed output bytes remained unchanged. Six replay tests passed,
with 246 deselected.

### A2.8 — complete replay comparison (G6)

A2.7 commit `ee9f5d8c3e3c9f2b64231912236948f66f630ce4`.
Fresh replay of the reviewed producer and frozen inputs returned 71/71
cases, 5/5 fit requests, 3/3 solve checks and 34/34 caught mutations.
Every saved field matched after removing only generation time. The
old test's assertions individually passed a replay with mutation
`caught=false`, floor value 999, and correlation -0.75. The repaired
full-payload comparison rejects all three individually, plus fit
disposition, kernel, covariance, model support, case description and a
new semantic category. All nine controls leave summary counts untouched.

Fresh default and full custom-input results reproduced with redirected
output, including 34 caught mutations. The adapter also rejected changed
input bytes, missing or conflicting relocated inputs and a missing local
interpreter. Original and executed argv are retained in scratch. Tests
passed 14 cases (250 deselected) in this checkpoint. The committed-record
replay test runs against the final identity and evidence at A2.10.

### A2.9 — interpretation and audit qualifiers (G7)

A2.8 commit `73e015d620714792b2397997ad7ffa68ceb0fe57`.
Independent calculation on the 16 CORE and 17 CONTAM rows gives
winsorized correlations 0.4999999999999998 and 0.9260373689896783
and unclipped CONTAM Pearson 0.9999915001444976. The validator's
0.9260373689896785 agrees with the corrected description and its
generated scratch copy. TA2-Q07 evidence records substantial remaining
sensitivity. The review records all nine dispositions and their
synthetic limits. Ten SQL/result fenced blocks, the role/session
paragraph, and the eight TA2 question rows are byte-identical to
startup. The audit labels now match the first-bin predicates, and a
dated note qualifies the historical `transaction_read_only=off`
evidence. No audit was repeated.

### A2.10 — evidence, identity and closeout

All ten gate checkpoints are complete. The first nine attested commits
are recorded below. GitHub PR 7 and the central registry index the tenth
commit and verified publication state.

| Gate | Commit |
|---|---|
| A2.1 | `50f872bf0ff84c1c2de5f36accd3571a958798ad` |
| A2.2 | `1dcd76e15f414d7ed445a4b0dce1d89b8497067e` |
| A2.3 | `4d5b024881bb7ca80cdcafa344d7ba4ab7d9491e` |
| A2.4 | `580babea284ebf382491dbc3db41f401e9f6dc82` |
| A2.5 | `82cb07b8da2bc78a3aba29df810aee68cb6c4618` |
| A2.6 | `1406f0636d95c5a31ad0e7b1479c5820c8cbd01c` |
| A2.7 | `ee9f5d8c3e3c9f2b64231912236948f66f630ce4` |
| A2.8 | `73e015d620714792b2397997ad7ffa68ceb0fe57` |
| A2.9 | `691c8f4be2325ae40b38225f717545f385cf0a80` |
| A2.10 | Final head of [PR 7](https://github.com/radioastronomyio/cosmos2025-anomalies/pull/7), recorded externally to avoid self-reference |

## Outcome and verification

The final validator returned exit 0 with 72/72 synthetic cases, 5/5 fit
requests, 8/8 floor checks and 34/34 caught mutations. The targeted suite
passed **270 tests in 344.52 seconds**. Final committed and custom replays
preserved recorded interpreter and input argv through the output flag.
Each used a fresh output file. The comparison passed for every semantic
field and rejected nine independent semantic corruptions, changed input
bytes and invalid relocation controls. Test output and exact invocations
are in the amendment staging directory (ml01a-local, gitignored).

```bash
e=staging/2026-10-16-p2r06b-execution
PYTHONDONTWRITEBYTECODE=1 /opt/agents/venv/bin/python -m pytest \
  tests/test_ta_v2_design_contract.py -q -p no:cacheprovider --basetemp "$e/a210-final-tests"
PYTHONDONTWRITEBYTECODE=1 /opt/agents/venv/bin/python \
  src/inspection/validate_ta_v2_design.py --results "$e/new-validator-output.json"
```

Use a previously nonexistent basetemp for reproduction. The original
committed results were kept intact by the test subprocesses.

The evidence SHA-256 is `e4195c0307c47fe3448eb9b396fa6e7015d54f4797018ad182021f57891aaffa`.
The exact three-spec manifest SHA-256 is `daabf4abd577d1a30e81edadb14cef0cbf6a49ae3adc2d58463f4be9ceb6007a`.
The 21 changed paths are inside section 4.2, and 23 changed relative
documentation links were checked. The archived P2R-06 and P2R-06a bytes,
prior worklogs, S5 answers, P2R-05 values, tracked input hashes and
base provenance matched the starting evidence. The ten historical SQL
and result blocks match SHA-256
`cb08a4112bb4f53dd54c98453ca8485f6af41e806afbb396d762d22bd05a1734`
(NUL-separated blocks), and the recorded role paragraph matches
`a8ac27e4523a9a6fecb33a6d0a55bb21ad221e91a74177cd83d2d0085e962635`
(paragraph text between its two existing labels). All eight TA2 question
rows are byte-identical.

The repository archive copy matches the dispatched v0.2 bytes. Central
closeout uses the same worklog, appends one registry row and moves the
frozen spec into the central October archive. The two attributable
authoring gaps are the missing heterogeneous-floor discriminator
(SD-B01) and missing covariance rescaling/per-source normalization
discriminators (SD-B02). The defect register's preimage and exact append
are retained in the amendment staging directory (ml01a-local, gitignored).

## Files and limits

The amendment updates the bounded design package, validator, targeted
tests, existing orientation indexes, this worklog and the v0.2 archive.
The archived parent records and historical audit output remain preserved.
The run used synthetic inputs and pinned repository evidence. No database,
source catalog or raw holdings were accessed. No install, model change,
merge, downstream dispatch or science adoption occurred.

The running Codex process reported the requested `gpt-6.2-sol` and
high-effort launch flags. Token and cost totals are unavailable at
closeout. The registry leaves their numeric fields empty.

## Operator interactions

No in-run operator decisions were needed.

## Next steps

The open PR and review document carry B2-Q01–Q04 for independent Claude
review. Don retains TA2-Q01–Q08 and any merge or downstream decisions.
A separately authorized read-only development count of ambiguous and
unresolved floor cells would inform TA2-Q02.
