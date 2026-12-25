<!--
---
title: "P2R-06b: bounded PR 7 mathematical and evidence fixes"
description: "Repair G1-G7 and N1-N2 from the independent P2R-06a review; preserve frozen inputs and return an evidenced proposal for scientific review"
author: "Codex / GPT-6; v0.2 revisions by Claude (claude-opus-5-5)"
date: "2026-12-24"
version: "0.2"
status: "Reviewed by Claude 2026-12-24; ready for named-builder dispatch on its own Action Registry row"
preimage: "/opt/agents/repos/spec-ml01/2026-10-05-cosmos2025-spec-p2r-06b-ta-v2-review-fixes.md (v0.1, SHA-256 70dbd384c591b3a27250b9dfdf3aff4b58d77b054c9b76f163ee6c8bdd09d3f1)"
amends: "/opt/agents/repos/spec/2026-10/2026-10-05-cosmos2025-spec-p2r-06a-ta-v2-design-repairs.md"
tags:
  - type: specification
  - domain: [feature-engineering, sed-fitting, testing]
  - tech: [python]
related_documents:
  - "[Repository instructions](/opt/agents/repos/cosmos2025-anomalies/AGENTS.md)"
  - "[P2R-06a archive](/opt/agents/repos/spec/2026-10/2026-10-05-cosmos2025-spec-p2r-06a-ta-v2-design-repairs.md)"
  - "[Claude pre-dispatch review, 2026-12-24](/opt/agents/repos/cluster-coordination-office/rooms/2026-12-24-astronomy-2027-cosmos-p2r06b-claude.md)"
  - "[Independent review, ml01a-local and gitignored](/opt/agents/repos/cosmos2025-anomalies/staging/2026-10-16-p2r06a-independent-review/review.md)"
  - "[PR 7](https://github.com/radioastronomyio/cosmos2025-anomalies/pull/7)"
---
-->

# Spec P2R-06b: bounded PR 7 mathematical and evidence fixes

Repo mode. Second amendment of P2R-06, repairing the completed P2R-06a implementation. Gates A2.1 through A2.10 continue on **task/p2r06a-ta-v2-design-repairs**, carried by the still-open **PR #7**. This explicitly replaces A1's startup-from-main/new-PR requirement for this amendment. Do not create another branch or PR.

Authoring authority: Don, “Write the bounded fix spec and claude will review. Approved, execute.” This authorizes writing this draft. **Claude reviews the spec before a named builder is dispatched. This draft is not an implementation dispatch.** No new Action Registry identifier was supplied for this instruction; do not reuse a historical record as proof of a new authorization. Spec approval, implementation dispatch, scientific adoption and merge remain distinct.

**v0.2 (2026-12-24).** Applies R1 to R3 from [Claude's pre-dispatch review](/opt/agents/repos/cluster-coordination-office/rooms/2026-12-24-astronomy-2027-cosmos-p2r06b-claude.md). Under ACT-20261224-ca5375 Don approved committing the November 7 ml01a pickup audit before startup and writing this version. That record does not dispatch this spec; dispatch needs its own Action Registry row. The science decisions are unchanged from v0.1.

Starting head: **5dd8d0ddda3e277ad85c849e7a74451d777350d1**. It is the reviewed PR head **c26a0cd4661cfa56d29da3253420a46e22bb2abd** plus one commit that adds only the November 7 pickup audit (`work-logs/worklog-2026-11-07-ml01a-pickup-audit.md`) and its `work-logs/README.md` index line. GitHub shows PR 7 at c26a0cd until closeout pushes the branch; the startup check expects local HEAD 5dd8d0d, remote PR head c26a0cd and a clean tree. Current PR base: **156cb9eee863a9fabd14e9f828991042fbe59d4b**. P2R-06a archive SHA-256: **77c612032c0e251c2ddbd45fb0b4746c323a5ae0d0aac60d4e9ef7378f466871**. Copy hashes from git/files, never reconstruct them by typing. Verify these facts at startup; an intervening change, a closed PR or dirty tree stops execution for reconciliation.

Builder: named at dispatch. Claude is the requested pre-execution spec reviewer; the builder must not also supply the independent implementation review. This unit invokes no paid model service or reviewer agent automatically. It ends with an updated, unmerged PR and an unanswered scientific review surface. **P2R-07 does not dispatch until the corrected implementation is independently reviewed and Don answers TA2-Q01..Q08.**

## 1. Objective

The proposed T_A v2 contract, synthetic validator, tests and review package agree on finite eligibility, zero-residual behavior, partition enforcement, systematic-floor solution states, residual-unit covariance, standardized correlation, and replay identity. G1-G7 and N1-N2 each have a discriminating baseline-versus-repair record. Full committed evidence reproduces without losing selected inputs or semantic fields. All scientific choices remain proposed_not_adopted; no catalog query, fitting, ranking, installation, P2R-05 change, acceptance answer or merge occurs.

## 2. Why this exists and attribution

At the reviewed head the 88-test suite and all 71 cases/34 mutations pass. Nevertheless, independent probes reproduce all seven Greptile findings and two further guard defects. A passing test that copies an implementation's mistaken expectation does not establish the mathematical contract.

The review bundle is **ml01a-local and gitignored** at staging/2026-10-16-p2r06a-independent-review/. It is additional evidence, absent from a fresh checkout. Section 6 below contains the essential inputs, expected relationships and source locators; the new tracked worklog must record observed values inline. Read the reviewed code and reproduce the findings, rather than treating this spec's assertions as evidence.

| Finding | Requirement/source at starting head | Repair gate |
|---|---|---|
| G1, P1: C loses MAD scales | A1.7 requires dex-squared covariance; validator lines 1263-1294, feature-contract line 726 | A2.5 |
| G2, P1: R fitted from raw rather than standardized residuals | A1.7 requires separate eligible fits; validator lines 1299-1358 and 858-859 | A2.6 |
| G3, P1: false monotonicity rejects actual roots | A1.3 solve policy; feature-contract lines 350-355, validator lines 464-519 | A2.1 |
| G4, P1: valid zero residual becomes NULL or divides by zero | A1.3 zero-score rule; validator lines 436-439 and 775-859 | A2.3 |
| G5, P2: replay loses selected inputs | A1.6 actual argv; validator lines 2155-2166 | A2.7 |
| G6, P2: semantic comparison omits result categories | A1.6 full payload; test_recorded_command_reexecutes_semantically | A2.8 |
| G7, P2: contamination description contradicts output | fixtures.json CONTAM and validation-results.json copy | A2.9 |
| N1, P2: +infinity receives a valid mass/SFR score state | A1.2 finite-input requirement; mass/SFR point and scale machines | A2.2 |
| N2, P2: missing assignments default to development; scale fit unguarded | A1.6 every fitted row explicit; expand_construction_rows, expand_joint_rows, fit_joint_model, scale-solve calls | A2.4 |

The explicit requirements for units, separate fit populations, finite inputs, valid zero scores, complete argv, replay payload and partition assignment were already present in P2R-06a. Failures to implement them are not retrospectively attributed to an absent requirement. Two validation gaps also belong to the amendment author/pre-run review: no heterogeneous-scale/multiple-root floor discriminator, and no independent rescaling/heterogeneous-normalization joint-fit discriminator. Section 9 records these limited authoring defects. Do not relabel all nine findings as spec defects.

Qualification to preserve: full replay of the committed record currently succeeds after excluding only generation time. G6 demonstrates inadequate protection against drift, not stale committed evidence. Explicit invalid partitions produce outer-validator failure today; N2 does not establish that real holdout data were read.

## 3. Inheritance, environment and effects

Inherit P2R-06a's frozen scientific decisions and exclusions, narrowed by this spec's exact Modify list. The source remains immutable; P2R-05 adoption and its frozen database sentinel remain as recorded. The -0.30 raw correlation is neither a parameter nor a bound. Marginals remain available alongside the joint candidates, component sSFR remains non-rankable, and chi-square quantities stay separate context.

Read and follow the lifecycle skills:
- /opt/agents/repos/local-agent-skills/skills/spec-startup/SKILL.md
- /opt/agents/repos/local-agent-skills/skills/spec-closeout/SKILL.md

Use their open-amendment branch path and repository conventions. Preserve the closed P2R-06/P2R-06a specs, worklogs and registry rows; this amendment has its own records. No fetch, pull, rebase, force-push, reset or history rewrite is authorized. Read-only GitHub inspection and closeout push/update of PR #7 are the only remote operations in the future implementation unit.

| Item | Delta |
|---|---|
| Host | ml01a required: the repository, its gitignored staging evidence and /opt/agents/venv live there. This is development work, not ML01 compute. At c26a0cd the targeted suite passed 88 tests in about 107 s on ml01a (Claude, 2026-12-24) |
| Toolchain | Existing repository environment, /opt/agents/venv; no installs or environment repair |
| Reasoning effort | High for root isolation and the two fit populations |
| Attended | Claude reviewed this draft (v0.2); the subsequent implementation runs without routine approval pauses and stops on section 8 boundaries |
| Database | **No database access, including privilege checks**; the parent's optional support count does not carry into this unit |

Effects are repository edits, local evidence and lifecycle records, followed by the bounded branch push/PR update. A later reviewed revert can reverse repository changes while preserving history. No service, credential, database, release or provenance mutation is within scope.

## 4. Scope

### 4.1 Pre-existing (do not create)

PR #7 and its branch at the head above; the proposed design package; validator and tests; existing shared environment; immutable P2R-06/P2R-06a archives; the independent review bundle. Do not recreate infrastructure, source tables, sealed analysis products, branch or pull request.

### 4.2 Modify: exhaustive write boundary

- Under docs/research/ta-v2-design/: feature-contract.yaml (bump to 0.3.0-proposed), input-contract.md, scientific-design.md, evaluation-protocol.md, fixtures.json, validation-results.json, review.md and README.md, solely for these findings and their evidence.
- docs/research/ta-v2-design/exposure-log.md: dated correction/qualification prose and audit-category labels only. Preserve **all executed SQL, reported results, role/session facts and historical evidence**.
- docs/research/ta-v2-design/input-identity.json: append this amendment's required archive identity at closeout and update its gate/date metadata; preserve existing spec identities, base provenance, tracked input hashes, S5 answers and P2R-05 identity values.
- src/inspection/validate_ta_v2_design.py and tests/test_ta_v2_design_contract.py. Keep helpers in these files; a new implementation module needs scope reconciliation.
- Interior indexes only where made stale: docs/README.md, docs/research/README.md, src/inspection/README.md, tests/README.md, spec/README.md, spec/2026-10/README.md, work-logs/README.md.
- New work-logs/worklog-2026-10-05-p2r06b-ta-v2-review-fixes.md, checkpointed per gate with evidence inline.
- New spec/2026-10/2026-10-05-cosmos2025-spec-p2r-06b-ta-v2-review-fixes.md at successful closeout, byte-identical to the dispatched/frozen central spec. During authoring only, the active central draft may change through review; once dispatched, its bytes are frozen.
- New staging/2026-10-16-p2r06b-execution/ with README, baseline snapshots, scratch replays and check outputs. Preserve artifacts; do not delete. Label every durable link to it ml01a-local and gitignored.
- The central archival move and this unit's registry row per spec-closeout; a central copy at work-logs/2026-10-05-cosmos2025-worklog-p2r-06b-ta-v2-review-fixes.md, byte-identical to the completed repository worklog. Maintain one narrative and copy it; do not author two execution histories. Only the confirmed section 9 spec-defect entries and their required append record/preimage may modify the central spec-defect register; no retrospective rewrite, bulk count reconciliation or skill patch.

### 4.3 Reference only

AGENTS.md, README.md, docs/project-state.md, documentation standards, unit conventions, scientific opportunities; archived P2R-06/P2R-06a; P2R-05 review, policy, partitions/tile-map documentation and identities; the independent review and Greptile discussions linked there. The unit-conventions file contains historical v1 symmetric widths/floors; it remains the representation authority, while the approved amendment chain supplies the proposed directional v2 semantics.

### 4.4 Do not touch

All files outside section 4.2. In particular: root README/ROADMAP/src README architecture drift, AGENTS/project-state operational claims, dependencies/environment/configs, raw files, source manifests, P2R-05 hashed modules/policy/spec/tables/seal, previous spec/worklog/registry records, and TA2 acceptance answers. These are separate authority or provenance surfaces, not collateral fixes.

No database or raw-file read is needed. No repeated Appendix A queries, optional support audit, real fit, source count, candidate ranking, threshold tuning, validation/holdout evaluation, reroll or upstream transmission is authorized.

## 5. Gate discipline and baseline

Before A2.1, complete startup and preserve a read-only snapshot of the actual reviewed validator, contract, fixtures, identities and results in staging. Record startup head, branch, PR state, dispatch-spec digest and protected-file hashes. A changed premise stops the unit. No source credentials are loaded.

Each gate ends with **one commit referring to A2.n**, the spec-closeout attestation trailers, and a new worklog checkpoint. The model trailer is the executor's actual runtime model. Do not amend prior commits. After successful closeout PR 7 carries the pickup-audit commit and the ten gate commits.

For G1-G7/N1-N2, run the same behavioral assertion on the baseline and repaired code where its interface exists. Record actual values and the expected failure/pass. A thin adapter may observe outputs but must not implement the repair. Import failure is not regression evidence. Guards already correct are passing controls. New policy states need an independent oracle plus a deliberately wrong variant rejected for its intended reason.

Replays always write to distinct scratch paths. Use a new, previously nonexistent pytest basetemp for each invocation; pytest removes existing basetemp contents, which would violate the preservation rule. The default validator currently writes committed evidence; never use that default during a check. Regenerate committed results deliberately only after the relevant source/fixture changes, and finally after all required identity entries exist.

## 6. Gates

### A2.1: correct the floor objective and declare a unique-solution proposal (G3)

Keep the objective **g(sigma) = 1.4826 MAD(r_i / sqrt(s_i^2 + sigma^2))**, with MAD about the median and the existing even-count median convention. Keep the declared [0,10] dex search interval, objective tolerance 1e-10 and sigma resolution 1e-12. Do not replace it with median absolute value about zero, a historical fixed floor, or a threshold selected from data.

**Proposed policy for Claude's pre-run review and Don's later TA2-Q02 answer:** return a numeric floor only when one solution in the declared interval is established to the stated resolution. No root gives no_admissible_systematic_solution **within this interval**; two resolved roots give ambiguous_systematic_solution and NULL; incomplete isolation, possible tangency or unresolved close roots give systematic_solution_unresolved and NULL. All-zero residuals give zero_residual_spread and NULL. A zero MAD of standardized inputs at sigma=0 is not by itself evidence of zero residual spread or no later root.

A root at sigma=0 is valid only after the same uniqueness assessment. A residual within objective tolerance is a numerical acceptance check, not proof of existence, uniqueness or global absence. Report the search interval, isolated root brackets/count or lower bound, resolution status and reason. Do not merge distinct unresolved roots into a supposedly unique solution. Invalid/nonfinite data, mismatched array lengths and nonpositive base scales fail with reasons before arithmetic.

The algorithm is the executor's choice, but its completeness claims need justification: use appropriate interval/order-statistic analysis or another defensible exclusion/isolation argument. Bisection is allowed within a justified bracket, never on an assumed globally monotone function. A fixed grid without exclusion bounds cannot certify no solution or uniqueness. Computational exhaustion returns unresolved rather than guessed science. No production-performance claim is required.

**Validation:**

- [ ] The baseline reproduces the reported rejection for r=[0.1,1.001,2.97], s=[0.01,0.1,0.3]. Independent roots near 0.04541981380197144 and 1.3316599157384856 are both recognized; repaired result is ambiguous with NULL, not no-solution.
- [ ] For exactly median-zero r=[-0.026,0.026,1,0.661,-0.245,-0.190], s=[0.043,0.825,0.017,0.021,0.230,0.254], independent roots near 0.03321779363173602 and 0.17559908862466383 receive the same disposition.
- [ ] Unique/no-root controls have independent analytic expectations. For r=[-a,0,a] and s=[0.1,0.2,0.3], g(sigma)=1.4826*a/sqrt(0.3^2+sigma^2). Use a=2 for a unique positive root sqrt((2*1.4826)^2-0.3^2), a=0.3/1.4826 for a unique zero root, and a=0.01 for no root in the interval. Also distinguish all-zero residuals and invalid inputs. Never copy solver output into its oracle.
- [ ] r=[0.1,1,3], s=[0.01,0.1,0.3] has g(0)=0, g(0.3)>1 and g(10)<1 despite equal initial standardized ratios. Resolve roots in both sign-change intervals and return ambiguous_systematic_solution, never zero_residual_spread from the initial ratios alone.
- [ ] A case with a zero root plus another root is ambiguous. A narrow/tangent or unresolved interval cannot be labeled no-solution just because sampled points miss it. Tests exercise the actual declared objective.
- [ ] Reinstating the g(0)<1 shortcut or returning the first root fails for the intended reason. Contract, docstring and review wording describe the same objective and policy.

### A2.2: reject non-finite inputs before valid states or arithmetic (N1)

Enforce finite domains consistently for point values, uncertainty inputs, quantile endpoints and systematic terms in mass and both SFR paths. Preserve domain/population/scale precedence. Positive CIGALE values must also be finite; errors/systematic terms must be finite and nonnegative; quantiles must be finite and completely ordered. Do not turn NaN/infinity into sentinel values or finite scores.

Invalid uncertainty may still leave a valid point-domain raw delta available; invalid point inputs cannot produce valid raw deltas. Preserve population independence, context-only native sSFR semantics and audit reasons. A non-finite native sSFR context value cannot disable an otherwise valid component-built sSFR view.

**Validation:**

- [ ] Otherwise valid FX-J4 with cigale.mass=+inf, or either CIGALE SFR=+inf, reproduces the baseline's improper valid output; repaired point/residual/score states are invalid with NULL numeric outputs where required.
- [ ] NaN, +inf, -inf and missing values are covered across both codes' relevant point/uncertainty fields and systematic terms. Required arithmetic is never reached for invalid inputs; no valid state carries a non-finite value.
- [ ] Missing/negative mass error still allows a valid audit delta but no POP-MASS residual/score; SFR populations remain independent of mass and of each other. Existing finite sentinel/domain and 0.3-boundary controls remain correct.
- [ ] Invalid scale does not erase an otherwise eligible raw-residual distance; invalid point data does. Systematic negative/non-finite parameters fail, rather than disappearing when squared.
- [ ] A scratch mutation removing finiteness checks is caught through evaluator behavior, not merely a textual predicate check.

### A2.3: valid zero residuals score zero without division failure (G4)

After all required population, point, quantile and uncertainty checks, an exactly zero residual yields a zero standardized component. For a deterministic positive denominator convention, use the **lower half-width at zero only after both half-widths are finite and strictly positive**. The component remains zero, so this tie convention changes no normalized value. Nonzero residuals continue choosing the side by centered-residual sign. Use numerically sound norm/division handling; never replace a valid width with zero.

Apply the same rule to marginals, joint standardized components and synthetic scale-fit preparation. Do not bypass invalid parameters at zero or introduce a new floor. Zero CIGALE error and zero systematic term remain legal.

**Validation:**

- [ ] Positive widths 0.05/0.30, zero residual, zero CIGALE error and zero systematic term produce marginal score 0 with valid state.
- [ ] The corresponding supported joint case is finite, with no exception; its zero mass component plus known SFR component agrees with an independent matrix calculation. Exercise both timescales.
- [ ] Missing, reversed, non-finite and zero-width invalid cases remain NULL with the correct preceding reason, including at zero residual.
- [ ] Positive/negative residual sign controls and tiny valid scales distinguish numerical handling from a fabricated floor. Reintroducing width=0 fails the regression.

### A2.4: enforce explicit assignment at every fitting boundary (N2)

Fixture generators may create explicitly declared synthetic development maps before the fitting request is constructed. A fitter may not infer development because its assignment map/key is absent. Require exactly one known development assignment for every training ID; reject missing/unknown/conflicting/duplicate assignments, duplicate training IDs, validation and holdout labels. Validation must precede any fitted output.

Apply this to center construction, scale-fit entry wrappers, raw covariance and standardized correlation. A pure scalar solver need not own ID logic, but all data-to-scale-fit entry paths must pass through a guarded wrapper. A rejected fit returns an invalid request with no fitted parameters or supported model; preserve diagnostic reasons. The CLI must fail the corresponding validation run.

**Validation:**

- [ ] Actual fitter entry points, not only partition_guard, reject missing map, empty map, missing one ID, unknown label, duplicate ID, conflicting assignment and held-out assignment.
- [ ] Positive explicit-development controls still fit. A missing entire map no longer manufactures success.
- [ ] Verify that the estimator/solver is not invoked after guard failure, and no supported cell/global model or scale value escapes.
- [ ] Cover every actual fit entry point present at this gate: center, scale and the existing shared joint fitter, independently by timescale. The separate C/R fitting paths are introduced at A2.6; that gate must apply these same boundary tests before completion. Do not use an absent future API as regression evidence here.
- [ ] Preserve the qualification that explicit bad assignments already caused outer-validator failure. Baseline evidence separates that correct behavior from fitter output/defaulting defects; no historical holdout exposure is inferred.

### A2.5: restore covariance units and affine-scale behavior (G1)

Retain the proposed winsorized estimator family, median centering, multiplier 1.4826, clipping constant 3, correlation clamp 0.95 and existing support thresholds. For raw residual input, let a_k be its positive MAD scale and S_w the covariance of clipped standardized residuals. Restore residual-unit marginal scales **d_k = a_k sqrt(S_w,kk)** and form **C = diag(d) R_clamped diag(d)**. Document units, the effective matrix and all regularization flags. Do not add an absolute dex-squared eigenvalue floor.

**Validation:**

- [ ] Baseline CORE plus probe [2,1] yields approximately 2.87104255 and 28.71042555 under common 10x rescaling. The repaired fitter/scorer gives equal distances to numerical tolerance and covariance entries scaled by 100.
- [ ] Independently rescale the two coordinates by unequal positive factors: C transforms as D C D and distance is invariant. Test both unclamped and clamp-active supported fits.
- [ ] Independent matrix algebra, with expected values calculated outside production estimator code, verifies the exact reconstructed covariance and score.
- [ ] Degenerate/non-finite input remains unsupported. Existing clamp and fallback controls still assert effective matrices, counts and flags.
- [ ] Omitting MAD factors or substituting R for C fails. Update contract and dependent fixture expectations from independent calculations.

### A2.6: distinct fit populations and matrices for distance and score (G2)

For each SFR timescale, fit C on eligible development raw residual vectors and fit R separately on **z_i=(r_mass_i/tau_mass_i, r_sfr_i/tau_sfr_i)** with both directional scales valid under A2.2/A2.3 and the proposed floor states. Keep population and scale provenance explicit at the fit boundary. Component-wide estimator MAD normalization is an internal robustness step, not a substitute for tau_i.

Distance and normalized score each have their own fit support, fallback/state/reason, matrix identity and regularization record. Use the fixed declared bin grid and inherited cell -> redshift-only -> global hierarchy with the existing support thresholds, independently for each surface/timescale. Do not borrow support from raw-distance, mass-only or the other SFR timescale. Preserve selected C0/C1 mass and S0 SFR centers; no new mean, ranker, veto, quota, budget or selection rule.

**Validation:**

- [ ] Construct 200 explicit development rows: 50 each of (1,1), (1,-1), (-1,1), (-1,-1). Legal directional denominators are 1 for same-sign pairs and 3 for opposite-sign pairs. Raw correlation is 0; standardized correlation is 0.8. An independent calculation and the actual fitter-to-scorer path agree.
- [ ] The fixture includes enough source/scale provenance to establish those denominators through the same scale policy used for evaluation; arbitrary extra fields silently ignored by row expansion cannot satisfy the test.
- [ ] A supported raw-distance fit with too few scale-valid rows leaves distance available but score unsupported or on its independently supported fallback, with correct counts. Include different C/R fallback levels in the same timescale.
- [ ] A case supported in instantaneous SFR but not 100-Myr, and the converse, remains independent. No supported R means no invented identity matrix.
- [ ] Model IDs and output metadata distinguish C from R and bind their actual eligible training inputs, policy, grid and effective matrices; repeat fits are deterministic.
- [ ] Both distinct C/R entry points pass the full A2.4 partition-boundary controls, including non-invocation of estimation on a rejected request. Scoring new rows consumes frozen models without fitting on those rows. Mutation reusing raw R for standardized scores fails.
- [ ] Marginal outputs on unaffected valid controls remain unchanged by the addition of joint paths. Any intended correction from earlier gates is isolated in its own regression evidence.

### A2.7: preserve actual selected inputs in replay commands (G5)

Record actual interpreter and argument vector with resolved --contract, --fixtures, --identity and any mutation selection; use the same information for shell-safe renderings. Separate output destination so a replay can replace it safely without ambiguous duplicated options. Never execute arbitrary saved command text via a shell. Repository-relative identities remain root-resolved with no search-order fallback.

**Validation:**

- [ ] A default run and a run with three non-default scratch inputs replay to the same selected hashes and semantic payload. Give each scratch input a benign, schema-valid discriminator.
- [ ] Paths containing spaces/metacharacters are transported as argv without shell execution. Replay from a non-root working directory preserves selected files and identity resolution.
- [ ] Replay writes a new scratch file and leaves both the original output and committed evidence byte-identical.
- [ ] Dropping any selected input argument is detected by the recorded-input/hash and semantic comparison.

### A2.8: compare the full saved and replayed evidence (G6)

Test the committed record's replay as well as a fresh custom-input run. Compare every semantic payload category recursively. The allowlist of normalization is limited to generation time and explicit representation of the relocated interpreter/script/repository/input/output paths in execution metadata; relocation is permitted only when each recorded selected input maps unambiguously to the same file bytes and identities. Do not ignore whole execution objects, identities, result categories, support counts or descriptions. Record exact invocation separately.

On ml01a, where the recorded interpreter and script paths are identical, replay the actual recorded argv unchanged except the scratch output. For a fresh checkout, use a documented, narrowly checked relocation adapter with the local interpreter; compare semantic results and retain original/executed invocation records. Missing input, ambiguous relocation or missing interpreter is a failure with a reason, never a silent default-input success.

**Validation:**

- [ ] Fresh baseline committed replay equality is recorded honestly; do not claim the current record is stale.
- [ ] The same test fails when individually changing a mutation's caught flag, a fit-request disposition, a floor result, a kernel result, a covariance/correlation value, a support count or a case description, without updating summary counts.
- [ ] Reproduce the previous test's false pass with mutation caught=false, floor value=999 and correlation=-0.75 in scratch evidence; repaired comparison rejects each separately.
- [ ] No semantic payload category is absent from comparison; a newly added semantic field is compared by default.
- [ ] Replay under changed output path passes; changed input bytes or changed numerical outcomes fail. Committed bytes remain unchanged by tests.

### A2.9: correct interpretation and historical audit labels (G7 and review observations)

Correct CONTAM description and its generated copy: clean CORE correlation 0.5, one-outlier 17-row fit approximately 0.9260373689896785, unclipped Pearson approximately 0.9999915001444976. Recompute these from synthetic rows. Describe limited influence relative to the unclipped result and substantial remaining sensitivity. No claim that correlation stays near zero or that catalog robustness is established.

Add a dated correction section to the current design review with G1-G7/N1-N2 disposition, exact evidence, limits, and links to each gate. Withdraw “mathematical correctness proven” and “every fitter guarded” at the reviewed head; describe what repaired tests actually establish. Closed historical worklogs remain untouched.

In exposure-log.md, preserve SQL and counts but correct first audit labels to their executed predicates: for finite non-null values, z<1 and magnitude<21 have no lower bound. Do not infer that negative rows occurred or counts are wrong. Preserve transaction_read_only=off and its analyst-role claim as recorded evidence, qualifying that it does not prove connection-time read-only enforcement or exhaustively audited privileges. No infrastructure diagnosis or recheck occurs.

**Validation:**

- [ ] CONTAM prose and numerical output agree, and its limitation appears in the TA2-Q07 evidence.
- [ ] All historical SQL blocks, result text and optional-audit count table/role facts remain byte-identical to the starting head; only clearly separated labels/qualifications change.
- [ ] Every finding's response states what is proved and unestablished; no live-catalog occurrence, independence or robustness claim derives solely from synthetic tests.
- [ ] TA2-Q01..Q08 text and pending/unanswered status remain unchanged. TA2-Q02 now links the proposed unique-solution policy and explicit ambiguous/unresolved exclusions; TA2-Q07 links both separate fits and contamination limits.
- [ ] S5 conditions, sSFR non-rankability, raw-correlation non-bound, no automatic fusion and no new scientific adoption remain intact.

### A2.10: independent-ready evidence, identity and closeout

Follow AGENTS.md and spec-closeout within this explicit amendment boundary. Archive the dispatched spec byte-identically to central and repository month locations. Add its required identity alongside the existing two; only then regenerate committed validation-results.json. Required manifest entries are the exact P2R-06/P2R-06a/P2R-06b set; deleting an entry/digest, missing an archive or altering its bytes must fail. Protected scientific/source identities are compared unchanged, never refreshed.

The review surface is docs/research/ta-v2-design/review.md. Add technical fix-acceptance questions **B2-Q01..B2-Q04**, all unanswered, alongside the unchanged TA2 questions:
- B2-Q01: Do the independent numerical and finite/zero controls establish that G1-G4/N1 are mechanically repaired under the stated proposed floor policy?
- B2-Q02: Do actual fitter-boundary tests establish N2's assignment behavior without implying real-data holdout independence?
- B2-Q03: Do full committed/custom replay and negative controls establish G5/G6 within the documented relocation rules?
- B2-Q04: Are G7, audit qualifiers, remaining scientific limitations and protected-scope evidence accurate enough for Don to consider TA2-Q01..Q08?

These are review prompts, not automatic yes answers or additional scientific adoption.

**Validation:**

- [ ] Targeted tests pass: /opt/agents/venv/bin/python -m pytest tests/test_ta_v2_design_contract.py -q -p no:cacheprovider --basetemp <new-staging-test-path>. Record actual counts; do not freeze 88 as a target. No full repository suite or install is required.
- [ ] Full validator and all mutation checks pass on the final identities; scratch replay reproduces all semantic evidence and fails intended corruptions. Input hashes, results and reported counts reconcile.
- [ ] Entire incremental diff from startup HEAD is in section 4.2; field-level restrictions hold. Verify unchanged old spec bytes, source/P2R-05 identity blocks, historical evidence and old worklogs.
- [ ] All ten gates have one commit/checkpoint and required trailers. Record hashes copied from git. Do not attempt to embed the final commit's own hash inside itself; final head is recorded in external closeout/PR metadata.
- [ ] Own worklog and registry row distinguish this execution from A1; central and repository worklog copies are byte-identical. Record final-head metadata in the registry summary and PR description rather than editing either closed worklog. Required defect-register entries follow section 9 with preimage preserved.
- [ ] Push only the existing working branch and update **PR #7**, with final behavior, findings dispositions and reproduction commands. Confirm remote head equals local HEAD. Attach the existing PR to the task where supported. Do not open another PR, invoke paid reviewers, post unrelated messages or merge.
- [ ] Closeout names the independent review/Don decision next step, and recommends a read-only count of ambiguous and unresolved floor cells on development data before TA2-Q02 is answered. New findings that invalidate this spec's premise or exceed its scope stop the affected execution and are reported; green bots alone never authorize merging.

## 7. What the executor may choose

Helper names, internal factoring within the allowed files, efficient numerical search/isolation implementation, test organization and evidence formatting. The objective, tolerances, solution-state policy, eligibility, split semantics, matrix units, separate fit populations, fixed estimator constants, artifact layout, question wording and stop boundaries are this spec's decisions. The proposed unique-solution policy and zero-width tie convention must be reviewed before dispatch; do not choose a different root policy during execution.

## 8. Stop conditions

A dirty/unexpected branch or head; missing prerequisite; inability to justify an algorithm's claimed root classification; changed science semantics needed outside the declared proposal; protected identity drift; required write outside scope; real-data/credential/service access; a new irreversible step; or evidence invalidating a premise stops execution. Record the issue and facts in this amendment's worklog and staging README, preserve current artifacts, and report. Do not widen scope, refresh pins, change acceptance criteria, install packages or silently weaken checks to finish. A routine ambiguous/unresolved solver output on a declared negative fixture is an expected state, not an execution stop.

Claude's spec review is complete. Dispatch on its own Action Registry row is the present stop boundary. Later implementation closes at the reviewable unmerged PR. Scientific adoption and any merge require Don's separate decisions; the current authorization to write this draft answers none of them.

## 9. Spec-defect attribution for closeout

The reviewed implementation violations remain named G1-G7/N1-N2. In addition, the following **author/pre-run review validation gaps** are attributable to P2R-06a's spec, subject to Claude's pre-run attribution review. Do not allocate global IDs before append time or register duplicate earlier SD/RV records.

| Local ID | Exact omission | Class and bounded correction |
|---|---|---|
| SD-B01 | A1.3 required a deterministic floor policy plus no-solution/zero-spread cases, but no unequal-scale or multiple-root discriminator. A mathematically false monotonic policy passed its examples. | detector-not-discriminator; A2.1 adds explicit multi-root, median-centered and unresolved cases. The false proof itself is a builder error, not something the spec instructed. |
| SD-B02 | A1.7 required independent oracles and distinct C/R definitions, but its named examples did not require fitted covariance rescaling or differing per-source normalizers. Correct hand-matrix examples coexisted with a wrong fitter. | detector-not-discriminator; A2.5/A2.6 require these actual fitter-to-scorer discriminators. Units and distinct fit semantics were already explicit requirements. |

For SD-B01, quote the exact floor-policy requirement at append time. Claude's review could not locate it by search in the P2R-06a archive; if it sits in P2R-06 or another A1.x gate, cite that location, and if no such requirement exists, record the omission instead.

Append only the confirmed authoring gaps through the register's normal entry process after preserving a preimage; retain exact original requirement/omission, PR evidence, attribution and correction. Other newly discovered spec defects are recorded with evidence, not inferred to excuse an implementation. No repair of historical register counts or lifecycle skills is authorized.

## 10. Execution order and review handoff

A2.1 policy/solver; A2.2 finite states; A2.3 zero residual; A2.4 guarded fitting; A2.5 covariance units; A2.6 distinct correlation fitting; A2.7 argv; A2.8 full replay; A2.9 interpretation; A2.10 closeout.

Claude's pre-dispatch review should specifically confirm: (1) unique-solution-only with explicit ambiguous/unresolved outcomes is an acceptable proposal to implement for Don's later TA2-Q02 decision; (2) root-classification evidence can be delivered within this synthetic scope without a hidden guarantee based on a sampling grid; (3) separate C/R support and replay normalization are fully bounded; (4) attribution and open-PR lifecycle are accurate. **Done 2026-12-24.** [Claude's review](/opt/agents/repos/cluster-coordination-office/rooms/2026-12-24-astronomy-2027-cosmos-p2r06b-claude.md) confirmed all four. Unique-solution-only is acceptable as a proposal. Interval bounds from the monotone ratios make root classification feasible without a grid guarantee. C/R support and replay normalization are bounded. SD-B02 is confirmed and SD-B01 needs the exact quote noted in section 9. If review changes a decision, revise this unexecuted draft with a new version and preserve its preimage before dispatch. Do not edit an archived parent or a dispatched spec.

No acceptance answer, implementation gate or merge occurs merely because this authoring task is complete.
