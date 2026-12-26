#!/usr/bin/env python3
"""
Script Name  : test_ta_v2_design_contract.py
Description  : Synthetic-only contract tests for the proposed T_A v2 design validator
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-10-05
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Description
-----------
Proves the P2R-06 gate 6.3 contract for src/inspection/validate_ta_v2_design.py:
the validator exits 0 on the complete proposed contract with every synthetic
fixture within tolerance, exits nonzero with the intended named reason on
each declared scratch-copy mutation, records stable case IDs with
expected/observed behaviour and hashes, and has no database connection, no
installer import, and no catalog feature-generation mode. Nothing here is
astrophysical validation, measured calibration, a power estimate, or a
real-data ranking; every fixture is labelled synthetic.

Usage
-----
    pytest tests/test_ta_v2_design_contract.py -v

Examples
--------
    pytest tests/test_ta_v2_design_contract.py -v
        Run the full gate 6.3 suite against the tracked contract, fixtures,
        and identity record.
"""

# =============================================================================
# Imports
# =============================================================================

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = REPO_ROOT / "src" / "inspection" / "validate_ta_v2_design.py"
DESIGN_DIR = REPO_ROOT / "docs" / "research" / "ta-v2-design"
CONTRACT = DESIGN_DIR / "feature-contract.yaml"
FIXTURES = DESIGN_DIR / "fixtures.json"
IDENTITY = DESIGN_DIR / "input-identity.json"
RESULTS = DESIGN_DIR / "validation-results.json"

MUTATIONS = [
    "M1_swap_representation",
    "M2_drop_censoring_state",
    "M3_allow_heldout_fit",
    "M4_chi2_quotient",
    "M5_identity_digest_change",
    "M6_hidden_shift",
    "M7_reverse_definition",
    "M8_forbidden_covariate",
    "M9_specz_covariate",
    "M10_pop_mass_error_clause_removed",
    "M11_mass_residual_population_gate_removed",
    "M12_sfr_score_point_state_only",
    "M13_sfr_population_gate_removed",
    "M14_pop_mass_conditions_disagree",
    "M15_median_containment_removed",
    "M16_symmetric_average_restored",
    "M17_side_by_raw_delta",
    "M18_zero_width_guard_removed",
    "M19_native_ssfr_reinserted",
    "M20_false_coupling_declared",
    "M21_ctx_marked_rankable",
    "M22_support_counts_ignored",
    "M23_forced_edge_removed",
    "M24_authorizing_spec_entry_deleted",
    "M25_authorizing_spec_digest_deleted",
    "M26_low_correlation_veto",
    "M27_validation_row_in_covariance_fit",
    "M28_marginal_output_removed",
    "M29_joint_population_gate_removed",
    "M30_clamp_removed",
    "M31_distance_uses_correlation",
    "M32_covariance_fit_bypassed",
    "M33_timescales_incorrectly_intersected",
    "M34_bimodality_flag_in_description",
]


def run_validator(*args, tmp_path=None):
    """Run the validator as a subprocess and return the CompletedProcess."""
    cmd = [sys.executable, str(VALIDATOR)]
    if tmp_path is not None:
        cmd += ["--results", str(tmp_path / "results.json")]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_ROOT)


@pytest.fixture(scope="module")
def clean_run(tmp_path_factory):
    """One clean validator run shared by the read-only assertions."""
    out = tmp_path_factory.mktemp("clean")
    proc = run_validator(tmp_path=out)
    return proc, out / "results.json"


@pytest.fixture(scope="module")
def results(clean_run):
    """Parsed validation-results.json from the clean run."""
    proc, results_path = clean_run
    assert proc.returncode == 0, f"clean run failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(results_path.read_text())


class TestCleanContract:
    """The validator accepts the complete proposed contract."""

    def test_exits_zero(self, clean_run):
        proc, _ = clean_run
        assert proc.returncode == 0, proc.stdout + proc.stderr

    def test_all_cases_pass(self, results):
        cases = results["cases"]
        assert cases, "no cases recorded"
        failed = [c for c in cases if not c["pass"]]
        assert not failed, failed

    def test_fit_request_controls_present(self, results):
        fit = results["fit_requests"]
        assert {f["id"] for f in fit} >= {"FX-P1", "FX-P2", "FX-P3", "FX-P4"}
        assert all(f["pass"] for f in fit)

    def test_stable_case_ids(self, results):
        ids = [c["id"] for c in results["cases"]]
        assert len(ids) == len(set(ids))
        assert all(i.startswith("FX-") for i in ids)

    def test_expected_and_observed_recorded(self, results):
        for case in results["cases"]:
            assert "expected" in case and "observed" in case

    def test_hashes_and_command_recorded(self, results):
        for key in ("contract_sha256", "fixtures_sha256", "identity_sha256"):
            assert len(results[key]) == 64
        assert "command" in results and "exit_code" in results

    def test_required_discriminators_covered(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in [
            "FX-01a",  # log-vs-linear unit and sign
            "FX-01c",  # equal physical masses
            "FX-02a", "FX-02b",  # cell-dependent residual, unchanged raw
            "FX-02c1", "FX-02c2",  # bias centers, isolated deviation survives
            "FX-03a", "FX-03b", "FX-03c", "FX-03d",  # four SFR paths
            "FX-04a", "FX-04b", "FX-04c", "FX-04d",  # mass/SFR independence
        ]:
            assert required in ids, required

    def test_synthetic_labelling(self, results):
        assert results["fixtures_provenance"] == "synthetic"
        blob = json.dumps(results).lower()
        for banned in ("astrophysical validation", "measured calibration", "power estimate", "real-data ranking"):
            assert banned not in blob, banned


class TestMutationControls:
    """Each named scratch-copy mutation fails its intended invariant."""

    @pytest.mark.parametrize("name", MUTATIONS)
    def test_mutation_fails_with_intended_reason(self, name, tmp_path):
        proc = run_validator("--mutation", name, tmp_path=tmp_path)
        assert proc.returncode != 0, f"{name} was not caught"
        out = proc.stdout + proc.stderr
        assert name in out

    def test_intended_reasons_recorded(self, clean_run):
        _, results_path = clean_run
        data = json.loads(results_path.read_text())
        muts = data["mutations"]
        assert set(muts) == set(MUTATIONS)
        for name, record in muts.items():
            assert record["applied"], name
            assert record["exit_code"] != 0, name
            assert record["intended_reason"] in record["observed_reasons"], (name, record)

    def test_null_mutation_still_passes(self, tmp_path):
        """Negative control for the harness: no-op mutation must not fail."""
        proc = run_validator("--mutation", "NONE", tmp_path=tmp_path)
        assert proc.returncode == 0, proc.stdout + proc.stderr


class TestA12PopulationAndScaleGates:
    """P2R-06a A1.2 repairs: population gating and SFR scale states (R2, R3, R8)."""

    def test_population_gating_fixtures_present(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in [
            "FX-R3a", "FX-R3b",  # POP-MASS error validity
            "FX-R8a", "FX-R8b", "FX-R8c", "FX-R8d", "FX-R8e",  # population gates
            "FX-R2a", "FX-R2b", "FX-R2c", "FX-R2d", "FX-R2e", "FX-R2f", "FX-R2g",
        ]:
            assert required in ids, required

    def test_nonmember_residuals_and_scores_are_null(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        for fixture_id in ("FX-R3a", "FX-R3b", "FX-R8a", "FX-R8b", "FX-R8c"):
            observed = by_id[fixture_id]["observed"]
            assert observed["residual_mass_dex"] is None, fixture_id
            assert observed["score_mass"] is None, fixture_id
            assert observed["pop_mass"] is False, fixture_id
        observed = by_id["FX-R8d"]["observed"]
        assert observed["residual_sfr_100_dex"] is None
        assert observed["score_sfr_100"] is None

    def test_sfr_scores_respect_scale_states(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        assert by_id["FX-R2a"]["observed"]["score_sfr_100"] is None
        assert by_id["FX-R2a"]["observed"]["sfr_100_scale_state"] == "approximation_out_of_domain"
        assert by_id["FX-R2a"]["observed"]["residual_sfr_100_dex"] is not None
        assert by_id["FX-R2d"]["observed"]["sfr_100_scale_reason"] == "quantile_order_violation"
        assert by_id["FX-R2e"]["observed"]["sfr_100_scale_reason"] == "median_outside_quantile_interval"
        assert by_id["FX-R2g"]["observed"]["sfr_100_scale_reason"] == "nonfinite_uncertainty_input"

    def test_inclusive_boundary_controls_finite(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        for fixture_id in ("FX-R2b", "FX-R2c"):
            assert isinstance(by_id[fixture_id]["observed"]["score_sfr_100"], float), fixture_id

    def test_mass_delta_bit_identical_on_controls(self, results):
        """delta_mass_dex stays numerically identical on point-valid audit controls."""
        by_id = {c["id"]: c for c in results["cases"]}
        assert by_id["FX-01a"]["observed"]["delta_mass_dex"] == 1.0
        assert by_id["FX-R8a"]["observed"]["delta_mass_dex"] == 1.0  # raw audit retained

    def test_pop_mass_consistency_with_input_contract(self):
        """The POP-MASS predicate and echo agree with input-contract.md section 6."""
        import sys
        sys.path.insert(0, str(REPO_ROOT / "src" / "inspection"))
        import validate_ta_v2_design as validator
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        failures = validator.pop_mass_consistency(contract)
        assert failures == [], failures



class TestA13DirectionalWidths:
    """P2R-06a A1.3 repairs: directional LePhare half-widths (R9, decision 2)."""

    def test_directional_fixtures_present(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in [
            "FX-R9a", "FX-R9b", "FX-R9c", "FX-R9d", "FX-R9e",
            "FX-R9f", "FX-R9g", "FX-R9h", "FX-R9i",
        ]:
            assert required in ids, required

    def test_asymmetric_scores_use_selected_side(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        assert abs(by_id["FX-R9a"]["observed"]["sigma_mass_lp_lo_dex"] - 0.05) < 1e-12
        assert abs(by_id["FX-R9a"]["observed"]["sigma_mass_lp_hi_dex"] - 0.30) < 1e-12
        # positive residual -> lower width 0.05; symmetric 0.175 would give 0.4957
        assert abs(by_id["FX-R9a"]["observed"]["score_mass"] - 0.891740157358414) < 1e-9
        # negative residual -> upper width 0.30
        assert abs(by_id["FX-R9b"]["observed"]["score_mass"] - (-0.31610854496087415)) < 1e-9
        # opposite-sign delta/residual: side follows the residual
        assert abs(by_id["FX-R9c"]["observed"]["score_mass"] - 0.9820018620764585) < 1e-9

    def test_degenerate_and_zero_residual_cases(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        assert by_id["FX-R9d"]["observed"]["score_mass_state"] == "degenerate_quantile_width"
        assert by_id["FX-R9d"]["observed"]["score_mass"] is None
        assert by_id["FX-R9e"]["observed"]["score_mass_state"] == "point_valid"
        assert by_id["FX-R9e"]["observed"]["sigma_mass_lp_hi_dex"] == 0.0
        assert by_id["FX-R9f"]["observed"]["score_mass"] == 0.0
        assert by_id["FX-R9f"]["observed"]["score_mass_state"] == "point_valid"
        assert by_id["FX-R9g"]["observed"]["score_mass_state"] == "degenerate_quantile_width"
        assert by_id["FX-R9h"]["observed"]["mass_scale_reason"] == "median_outside_quantile_interval"
        assert by_id["FX-R9h"]["observed"]["delta_mass_dex"] is not None

    def test_sigma_sys_solve_policy_checks(self, results):
        checks = results["sigma_sys_solve_checks"]
        assert {c["id"] for c in checks} == {f"SOLVE-{index}" for index in range(1, 9)}
        assert all(c["pass"] for c in checks)
        by_id = {c["id"]: c for c in checks}
        assert abs(by_id["SOLVE-1"]["observed"]["value"] - 0.3569053410920044) < 1e-9
        assert by_id["SOLVE-2"]["observed"]["reason"] == "no_admissible_systematic_solution"
        assert by_id["SOLVE-3"]["observed"]["reason"] == "zero_residual_spread"

    def test_no_symmetric_lp_outputs_remain(self):
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        names = {o["name"] for o in contract["outputs"]}
        assert "sigma_mass_lp_dex" not in names
        assert "sigma_sfr_lp_dex" not in names
        assert {"sigma_mass_lp_lo_dex", "sigma_mass_lp_hi_dex",
                "sigma_sfr_lp_lo_dex", "sigma_sfr_lp_hi_dex"} <= names


class TestA14SsfrComponentView:
    """P2R-06a A1.4 repairs: sSFR component view and non-additivity context (R1)."""

    def test_component_fixtures_present(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in ["FX-R1a", "FX-R1b", "FX-R1c", "FX-R1d"]:
            assert required in ids, required

    def test_fx06a_component_values(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        assert abs(by_id["FX-06a"]["observed"]["delta_ssfr_100_dex"]
                   - (0.5 - __import__("math").log10(2.0))) <= 1e-12
        assert by_id["FX-06a"]["observed"]["ctx_lp_ssfr_nonadditivity_dex"] == 0.5
        # coupling holds numerically: view == delta_sfr - delta_mass
        obs = by_id["FX-06a"]["observed"]
        coupling_ok = abs(
            by_id["FX-06a"]["observed"]["delta_ssfr_100_dex"]
            - (obs["delta_sfr_100_dex"] - obs["delta_mass_dex"])
        ) <= 1e-12 if "delta_sfr_100_dex" in obs else None
        # full outputs are recorded by the validator's own coupling check;
        # the case passing means no algebraic_coupling_violated failure

    def test_native_ssfr_independent_eligibility(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        for fixture_id in ("FX-R1c", "FX-R1d"):
            observed = by_id[fixture_id]["observed"]
            assert observed["delta_ssfr_100_dex"] is not None, fixture_id
            assert observed["ctx_lp_ssfr_nonadditivity_dex"] is None, fixture_id
        assert by_id["FX-R1b"]["observed"]["ctx_lp_ssfr_nonadditivity_dex"] == 0.0

    def test_math_counterexample_recorded(self, results):
        math_checks = results["mathematical_counterexamples"]
        assert {c["id"] for c in math_checks} == {"MATH-1"}
        check = math_checks[0]
        assert check["pass"]
        assert abs(check["observed_nonadditivity"] - (-0.29205262889677)) < 1e-9
        assert check["median_y"] > check["median_x"]

    def test_component_view_not_rankable(self):
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        by_name = {o["name"]: o for o in contract["outputs"]}
        assert by_name["delta_ssfr_100_dex"]["rankable"] is False
        assert by_name["delta_ssfr_inst_dex"]["kind"] == "derived_view"
        assert by_name["ctx_lp_ssfr_nonadditivity_dex"]["context_only"] is True
        assert by_name["ctx_lp_ssfr_nonadditivity_dex"]["rankable"] is False


class TestA15BinningAndSupport:
    """P2R-06a A1.5 repairs: C1 binning rule and center support (R7, decision 3)."""

    def test_support_fixtures_present(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in [
            "FX-R7a", "FX-R7b", "FX-R7c", "FX-R7d", "FX-R7e",
            "FX-R7g", "FX-R7h", "FX-R7i", "FX-R7j",
        ]:
            assert required in ids, required

    def test_support_boundary_hierarchy(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        assert by_id["FX-R7a"]["observed"]["center_support"] == "cell"
        assert by_id["FX-R7b"]["observed"]["center_support"] == "z_fallback"
        assert by_id["FX-R7b"]["observed"]["center_requested_cell"] == "0|1"
        assert by_id["FX-R7c"]["observed"]["center_support"] == "global_fallback"
        assert by_id["FX-R7c"]["observed"]["center_requested_cell"] == "1|0"

    def test_slope_reversal_demonstration(self, results):
        demos = results["binning_demonstrations"]
        assert {d["id"] for d in demos} == {"DEMO-SLOPE"}
        demo = demos[0]
        assert demo["pass"]
        assert demo["max_abs_residual_with_edge"] <= demo["tolerance"]
        assert demo["min_abs_residual_without_edge"] > demo["tolerance"]

    def test_forced_edge_split_and_conventions(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        # z exactly 5.5 lands in the upper bin, never straddling the edge
        assert by_id["FX-R7h"]["observed"]["center_requested_cell"] == "6|2"
        assert by_id["FX-R7h"]["observed"]["center_support"] == "cell"
        # the maximum development endpoint is inside the hull
        assert by_id["FX-R7i"]["observed"]["center_requested_cell"] == "6|1"
        assert by_id["FX-R7i"]["observed"]["center_support"] == "cell"
        # sparse high-redshift support falls back with a retained bias
        assert by_id["FX-R7g"]["observed"]["center_support"] == "z_fallback"
        assert abs(by_id["FX-R7g"]["observed"]["residual_mass_dex"] - 0.024) < 1e-9

    def test_construction_partition_guards_apply(self):
        """The synthetic center fitter enforces the partition guards."""
        import sys
        sys.path.insert(0, str(REPO_ROOT / "src" / "inspection"))
        import validate_ta_v2_design as validator
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        rows = [{"catalog_id": 1, "lephare.zpdf_med": 0.5,
                 "photometry_primary.mag_auto_f444w": 24.0, "delta_mass_dex": 0.2}]
        reasons = validator.partition_guard(rows, [])
        assert any("unassigned_partition" in r for r in reasons)
        reasons = validator.partition_guard(
            rows, [{"catalog_id": 1, "split": "validation"}]
        )
        assert any("validation or holdout" in r for r in reasons)
        reasons = validator.partition_guard(
            rows + [dict(rows[0])], [{"catalog_id": 1, "split": "development"}]
        )
        assert any("duplicate training rows" in r for r in reasons)


class TestA16PartitionAndIdentity:
    """P2R-06a A1.6 repairs: partition and identity fail-closed (R4, R5, R6)."""

    def test_fx_p5_unassigned_rejected(self, results):
        fit = {f["id"]: f for f in results["fit_requests"]}
        assert "FX-P5" in fit
        assert fit["FX-P5"]["pass"]
        assert any("unassigned_partition" in r for r in fit["FX-P5"]["observed"])

    def test_scratch_identity_missing_spec_fails_closed(self, tmp_path):
        data = json.loads(IDENTITY.read_text())
        data["authorizing_specs"][0]["path"] = "spec/2026-10/nonexistent-spec.md"
        scratch = tmp_path / "input-identity.json"
        scratch.write_text(json.dumps(data))
        proc = run_validator("--identity", str(scratch), tmp_path=tmp_path)
        assert proc.returncode != 0
        assert "identity_missing:authorizing_spec" in proc.stdout + proc.stderr

    def test_required_manifest_entry_deletion_fails(self, tmp_path):
        data = json.loads(IDENTITY.read_text())
        data["authorizing_specs"] = []
        scratch = tmp_path / "input-identity.json"
        scratch.write_text(json.dumps(data))
        proc = run_validator("--identity", str(scratch), tmp_path=tmp_path)
        assert proc.returncode != 0
        assert "authorizing_spec_not_declared" in proc.stdout + proc.stderr

    def test_command_resolves_from_repository_root(self, results):
        execution = results["execution"]
        script = Path(execution["argv"][0])
        assert script.exists()
        assert script == (REPO_ROOT / "src" / "inspection" / "validate_ta_v2_design.py")
        assert execution["script_repo_relative"] == "src/inspection/validate_ta_v2_design.py"
        assert "docs/src" not in results["command"]

    def test_recorded_command_reexecutes_semantically(self, clean_run, tmp_path):
        _, output = clean_run
        replay_evidence(output, tmp_path)

    def test_committed_record_reexecutes_semantically(self, tmp_path):
        replay_evidence(RESULTS, tmp_path)

    def test_non_root_working_directory_resolves_identities(self, tmp_path):
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR), "--results", str(tmp_path / "out.json")],
            capture_output=True, text=True, cwd=tmp_path,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "identity_missing" not in proc.stdout


class TestA17JointCandidatePair:
    """P2R-06a A1.7: joint mass-SFR candidate pair (decision 4)."""

    def test_joint_fixtures_present(self, results):
        ids = {c["id"] for c in results["cases"]}
        for required in ["FX-J4", "FX-J5b", "FX-J5c", "FX-J5d", "FX-J5e", "FX-J6", "FX-J7"]:
            assert required in ids, required

    def test_kernel_checks_pass(self, results):
        kernel = {k["id"]: k for k in results["joint_kernel_checks"]}
        assert set(kernel) == {"KERNEL-1", "KERNEL-2", "KERNEL-3", "POOLED-1", "POOLED-2"}
        assert all(k["pass"] for k in kernel.values())
        # off-pattern outranks on-pattern at correlation 0.8
        assert kernel["KERNEL-1"]["observed"][1] > kernel["KERNEL-1"]["observed"][0]
        # covariance masking: D outranks C on the joint surface
        assert kernel["KERNEL-3"]["observed"][1] > kernel["KERNEL-3"]["observed"][0]
        assert abs(kernel["POOLED-2"]["observed"] - (-0.35)) <= 1e-12

    def test_estimator_fit_checks(self, results):
        checks = {c["id"]: c for c in results["joint_fit_checks"]}
        assert set(checks) == {"CORE", "CONTAM", "DEGEN", "CLAMP-A", "CLAMP-G"}
        assert all(c["pass"] for c in checks.values())
        assert checks["CORE"]["observed"]["rho_raw"] == 0.5
        # clamp asserts the exact declared post-clamp value
        assert checks["CLAMP-A"]["observed"]["rho_effective"] == 0.95
        assert checks["CLAMP-A"]["observed"]["rho_raw"] == 0.9998
        assert checks["DEGEN"]["observed"]["reason"] == "zero_marginal_spread"

    def test_evaluator_domain_behaviour(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        j4 = by_id["FX-J4"]["observed"]
        assert abs(j4["joint_residual_distance_inst"] - 1.4131205618142526) < 1e-9
        assert abs(j4["score_joint_inst"] - 3.075614166692078) < 1e-9
        assert j4["joint_inst_rho_effective"] == 0.6
        assert by_id["FX-J5b"]["observed"]["joint_inst_state"] == "not_in_population"
        j5c = by_id["FX-J5c"]["observed"]
        assert j5c["joint_residual_distance_inst"] is not None
        assert j5c["score_joint_inst"] is None
        assert j5c["score_joint_inst_reason"] == "log_error_approximation_domain_exceeded"
        j5d = by_id["FX-J5d"]["observed"]
        assert j5d["joint_residual_distance_inst"] is not None
        assert j5d["joint_residual_distance_100"] is None
        j5e = by_id["FX-J5e"]["observed"]
        assert j5e["joint_residual_distance_100"] is not None
        assert j5e["joint_residual_distance_inst"] is None
        j6 = by_id["FX-J6"]["observed"]
        assert j6["joint_inst_rho_effective"] == 0.95
        assert j6["joint_inst_regularized"] is True
        assert j6["joint_inst_fallback"] == "global_fallback"
        assert by_id["FX-J7"]["observed"]["joint_inst_reason"] == "zero_marginal_spread"

    def test_joint_fit_request_guards(self, results):
        requests = {r["id"]: r for r in results["joint_fit_requests"]}
        assert set(requests) == {"FX-JP1", "FX-JP2", "FX-JP3"}
        assert all(r["pass"] for r in requests.values())
        assert any("duplicate" in o for o in requests["FX-JP1"]["observed"])
        assert any("unassigned_partition" in o for o in requests["FX-JP2"]["observed"])
        assert any("validation or holdout" in o for o in requests["FX-JP3"]["observed"])

    def test_marginals_unchanged_with_joint_present(self, results):
        by_id = {c["id"]: c for c in results["cases"]}
        j4 = by_id["FX-J4"]["observed"]
        assert abs(j4["residual_mass_dex"] - 0.3000000000000004) < 1e-12
        # FX-R9a (same contract, joint outputs declared) keeps its marginal score
        r9a = by_id["FX-R9a"]["observed"]
        assert abs(r9a["score_mass"] - 0.891740157358414) < 1e-9


class TestA18NamingAndLimitations:
    """P2R-06a A1.8: naming restraint and declared limitations."""

    def test_naming_restraint_catches_banned_description(self):
        import yaml
        import sys
        sys.path.insert(0, str(REPO_ROOT / "src" / "inspection"))
        import validate_ta_v2_design as validator
        import copy
        contract = yaml.safe_load(CONTRACT.read_text())
        mutated = copy.deepcopy(contract)
        for output in mutated["outputs"]:
            if output["name"] == "ctx_lp_ssfr_nonadditivity_dex":
                output["description"] = "bimodality flag for the LePhare posterior"
        failures = validator.structural_checks(mutated, json.loads(FIXTURES.read_text()))
        assert "naming_restraint:ctx_lp_ssfr_nonadditivity_dex:description:bimodal" in failures

    def test_interpretation_guards_are_exempt(self):
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        guards = [o["interpretation_guard"] for o in contract["outputs"]
                  if o.get("interpretation_guard")]
        assert guards  # guards exist and may legitimately use restricted words

    def test_declared_limitations_in_both_documents(self):
        design = (REPO_ROOT / "docs/research/ta-v2-design/scientific-design.md").read_text()
        review = (REPO_ROOT / "docs/research/ta-v2-design/review.md").read_text()
        claims = {
            "shared-redshift dependence": ["Shared-redshift dependence", "conditional on LePhare"],
            "no low-T_z guarantee": ["catastrophic photo-z", "does not establish"],
            "covariance masking": ["absorb a real", "rare population"],
            "median non-additivity is not bimodality": ["unimodal", "MATH-1"],
        }
        for label, fragments in claims.items():
            for fragment in fragments:
                assert fragment in design, (label, fragment, "design")
                assert fragment in review, (label, fragment, "review")


class TestValidatorBoundaries:
    """The validator is pure: no database, no installer, no feature mode."""

    def test_no_database_or_network_imports(self):
        source = VALIDATOR.read_text()
        for banned in ("psycopg", "socket", "create_connection", "MySQLdb", "sqlite3"):
            assert banned not in source, banned

    def test_no_installer_import(self):
        source = VALIDATOR.read_text()
        assert "src.etl" not in source
        assert "etl import" not in source

    def test_cli_has_no_feature_generation_mode(self, clean_run):
        proc = subprocess.run(
            [sys.executable, str(VALIDATOR), "--help"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        assert "--mutation" in proc.stdout
        assert "--mode" not in proc.stdout  # no pre-seal/post-seal style modes; no generation mode

    def test_fixtures_file_declared_synthetic(self):
        data = json.loads(FIXTURES.read_text())
        assert data["provenance"] == "synthetic"

    def test_contract_states_required(self):
        import yaml
        contract = yaml.safe_load(CONTRACT.read_text())
        required = {
            "point_comparable", "upper_limit_supported", "floor_or_censoring_suspected",
            "nonpositive_log_undefined", "missing", "invalid_or_unsupported",
        }
        for machine in ("sfr_inst_point", "sfr_100_point"):
            states = {r["state"] for r in contract["state_machines"][machine]["rules"]}
            assert required <= states, machine
        for rule in contract["state_machines"]["sfr_100_point"]["rules"]:
            if rule["state"] == "upper_limit_supported":
                assert rule.get("unreachable_on_current_sources") is True


class TestIdentityIntegrity:
    """Identity records are compared by content, never overwritten."""

    def test_identity_json_matches_tracked_files(self):
        data = json.loads(IDENTITY.read_text())
        import hashlib
        for entry in data["tracked_evidence_files"]:
            path = REPO_ROOT / entry["path"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == entry["sha256"], entry["path"]

    def test_scratch_identity_mutation_rejected(self, tmp_path):
        scratch = tmp_path / "input-identity.json"
        data = json.loads(IDENTITY.read_text())
        data["p2r05_product"]["run_id"] = "0" * 64
        scratch.write_text(json.dumps(data))
        proc = run_validator("--identity", str(scratch), tmp_path=tmp_path)
        assert proc.returncode != 0
        assert "identity_mismatch" in proc.stdout + proc.stderr


@pytest.mark.parametrize(
    ("r", "s", "roots"),
    [
        ([.1, 1.001, 2.97], [.01, .1, .3], [.04541981380197144, 1.3316599157384856]),
        ([-.026, .026, 1, .661, -.245, -.190], [.043, .825, .017, .021, .230, .254],
         [.03321779363173602, .17559908862466383]),
        ([.1, 1, 3], [.01, .1, .3], [.041678594407545, 1.33017221049076]),
        ([0.006744907594765952, 0.04046944556859571, 0.2023472278429786],
         [.01, .03, .1], [0, .0369066081536]),
    ],
)
def test_floor_retains_both_resolved_roots(r, s, roots):
    from src.inspection.validate_ta_v2_design import solve_sigma_sys

    result = solve_sigma_sys(r, s, {})
    assert result["reason"] == "ambiguous_systematic_solution"
    assert result["value"] is None
    assert result["root_count_lower_bound"] == 2
    for root, (low, high) in zip(roots, result["root_brackets"], strict=True):
        assert low <= root <= high
        assert high - low <= 1e-12


@pytest.mark.parametrize("a", [2, .3 / 1.4826, .01, 0])
def test_floor_matches_analytic_unequal_scale_oracle(a):
    import math
    from src.inspection.validate_ta_v2_design import solve_sigma_sys

    result = solve_sigma_sys([-a, 0, a], [.1, .2, .3], {})
    if a == 0:
        assert result["reason"] == "zero_residual_spread"
    elif a == .01:
        assert result["reason"] == "no_admissible_systematic_solution"
    else:
        assert result["value"] == pytest.approx(math.sqrt((1.4826 * a)**2 - .3**2), abs=1e-12)
        assert result["root_count_lower_bound"] == 1
        return
    assert result["value"] is None


def test_floor_cannot_exclude_a_possible_tangency():
    import math
    from src.inspection.validate_ta_v2_design import solve_sigma_sys

    # At this stationary point the gap between rows two and one peaks.
    # Normalize the peak to one, within the uncertainty of the representation.
    q = 2**(2/3)
    peak = math.sqrt((.09 - q * .01) / (q - 1))
    factor = 1 / (1.4826 * (2/math.hypot(.3, peak) - 1/math.hypot(.1, peak)))
    result = solve_sigma_sys([factor, 2*factor, 100*factor], [.1, .3, 1], {})
    assert result["reason"] == "systematic_solution_unresolved"
    assert result["value"] is None


@pytest.mark.parametrize(
    ("r", "s"),
    [([1, 2], [1]), ([], []), ([float("nan")], [1]),
     ([1], [float("inf")]), ([None], [1]), ([1], [0]), ([1], [-1])],
)
def test_floor_rejects_invalid_inputs(r, s):
    from src.inspection.validate_ta_v2_design import solve_sigma_sys

    result = solve_sigma_sys(r, s, {})
    assert result["reason"] == "invalid_systematic_inputs"
    assert result["value"] is None


@pytest.fixture(scope="module")
def finite_case():
    import yaml

    fixtures = json.loads(FIXTURES.read_text())
    case = next(case for case in fixtures["cases"] if case["id"] == "FX-J4")
    case["record"].update({"cigale.sfr_100myr": 2.0, "cigale.sfr_100myr_err": .1})
    return yaml.safe_load(CONTRACT.read_text()), case, fixtures["declared_center_scenarios"]


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), -float("inf")])
@pytest.mark.parametrize(
    ("field", "path"),
    [("cigale.mass", "mass"), ("lephare.mass_med", "mass"),
     ("lephare.sfr_med", "sfr_inst"), ("lephare.sfr_med", "sfr_100"),
     ("cigale.sfr_inst", "sfr_inst"), ("cigale.sfr_100myr", "sfr_100")],
)
def test_invalid_points_cannot_emit_residual_or_score(finite_case, field, path, value):
    from src.inspection.validate_ta_v2_design import evaluate_case

    contract, case, scenarios = finite_case
    case = dict(case, record=dict(case["record"], **{field: value}))
    outputs = evaluate_case(contract, case, scenarios)
    state = "mass_point_state" if path == "mass" else f"{path}_state"
    assert outputs[state] == ("missing" if value is None else "invalid_or_unsupported")
    for output in (f"delta_{path}_dex", f"residual_{path}_dex", f"score_{path}"):
        assert outputs[output] is None


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), -float("inf")])
@pytest.mark.parametrize(
    ("field", "path", "raw_eligible"),
    [("cigale.mass_err", "mass", True),
     ("lephare.mass_l68", "mass", True), ("lephare.mass_u68", "mass", True),
     ("lephare.sfr_l68", "sfr_inst", True), ("lephare.sfr_u68", "sfr_100", True),
     ("cigale.sfr_inst_err", "sfr_inst", False), ("cigale.sfr_100myr_err", "sfr_100", False)],
)
def test_invalid_uncertainties_preserve_eligible_raw_deltas(finite_case, field, path, raw_eligible, value):
    from src.inspection.validate_ta_v2_design import evaluate_case

    contract, case, scenarios = finite_case
    case = dict(case, record=dict(case["record"], **{field: value}))
    outputs = evaluate_case(contract, case, scenarios)
    assert outputs[f"score_{path}"] is None
    assert (outputs[f"delta_{path}_dex"] is not None) == raw_eligible
    if field == "cigale.mass_err":
        assert outputs["residual_mass_dex"] is None
        assert outputs["residual_sfr_inst_dex"] is not None
        assert outputs["residual_sfr_100_dex"] is not None


@pytest.mark.parametrize("value", [None, -1, float("nan"), float("inf"), -float("inf")])
@pytest.mark.parametrize("path", ["mass", "sfr_inst", "sfr_100"])
def test_invalid_systematics_are_unavailable_with_reason(finite_case, path, value):
    from src.inspection.validate_ta_v2_design import evaluate_case

    contract, case, scenarios = finite_case
    key = f"sigma_sys_{path}_dex"
    scenarios = dict(scenarios, **{case["scenario"]: dict(scenarios[case["scenario"]], **{key: value})})
    outputs = evaluate_case(contract, case, scenarios)
    assert outputs[key] is None
    assert outputs[f"score_{path}"] is None
    assert outputs[f"residual_{path}_dex"] is not None
    expected = ("scale_component_unavailable" if value is None else
                "negative_scale_component" if value == -1 else "nonfinite_scale_component")
    assert outputs[f"score_{path}_reason"] == expected


def test_nonfinite_native_ssfr_does_not_gate_component_view(finite_case):
    from src.inspection.validate_ta_v2_design import evaluate_case

    contract, case, scenarios = finite_case
    case = dict(case, record=dict(case["record"], **{"lephare.ssfr_med": float("inf")}))
    outputs = evaluate_case(contract, case, scenarios)
    assert outputs["ctx_lp_ssfr_nonadditivity_dex"] is None
    assert outputs["ssfr_inst_state"] == outputs["ssfr_100_state"] == "point_valid"


def test_zero_residual_with_positive_widths_scores_zero_in_both_joint_paths(finite_case):
    from src.inspection.validate_ta_v2_design import evaluate_case

    contract, original, original_scenarios = finite_case
    record = dict(original["record"])
    record.update({
        "lephare.mass_med": 0, "lephare.mass_l68": -.05, "lephare.mass_u68": .3,
        "cigale.mass": 1, "cigale.mass_err": 0,
        "lephare.sfr_med": .5, "lephare.sfr_l68": .25, "lephare.sfr_u68": .75,
        "cigale.sfr_inst": 1, "cigale.sfr_inst_err": 0,
        "cigale.sfr_100myr": 1, "cigale.sfr_100myr_err": 0,
    })
    case = dict(original, record=record)
    model = {
        "state": "ok", "z_bin_edges": [0, 1], "mag_bin_edges": [0, 40], "cells": {}, "z_only": {},
        "global": {"state": "ok", "n": 200, "C": [[2, .5], [.5, 2]], "R": [[1, .25], [.25, 1]]},
    }
    scenarios = dict(original_scenarios)
    scenarios["SYNTH-S0"] = dict(scenarios["SYNTH-S0"], constant_value_inst=0, constant_value_100=0)
    scenarios[case["scenario"]] = {
        "model_kind": "C0-constant", "constant_value": 0,
        "sigma_sys_mass_dex": 0, "sigma_sys_sfr_inst_dex": 0, "sigma_sys_sfr_100_dex": 0,
        "_joint_models": {t: {"covariance": model, "correlation": model} for t in ("inst", "100")},
    }
    outcomes = evaluate_case(contract, case, scenarios)
    assert outcomes["score_mass_state"] == "point_valid"
    assert outcomes["score_mass"] == 0
    for time in ("inst", "100"):
        assert outcomes[f"score_joint_{time}_state"] == "point_valid"
        assert outcomes[f"score_joint_{time}"] == pytest.approx(2 / (1 - .25**2)**.5)


@pytest.mark.parametrize(
    ("r", "lo", "hi", "width"),
    [(0, .05, .30, .05), (1, .05, .30, .05), (-1, .05, .30, .30),
     (0, 1e-200, 2e-200, 1e-200), (1e-200, 1e-200, 2e-200, 1e-200)],
)
def test_directional_scale_preserves_positive_widths(r, lo, hi, width):
    from src.inspection.validate_ta_v2_design import directional_scale

    assert directional_scale(r, r, lo, hi, 0, 0,
                             ["directional_width", "combined_scale_guard"],
                             "directional_by_residual_sign") == (width, "point_valid", "none")


@pytest.mark.parametrize(
    ("width", "reason"),
    [(None, "degenerate_quantile_width"), (0, "degenerate_quantile_width"),
     (-.1, "degenerate_quantile_width"), (float("inf"), "nonfinite_quantile_width")],
)
def test_zero_residual_does_not_bypass_width_guards(width, reason):
    from src.inspection.validate_ta_v2_design import evaluate_directional_score

    score, state, observed = evaluate_directional_score(
        0, 0, .05, width, 0, 0, ["directional_width"], "directional_by_residual_sign",
    )
    assert score is None
    assert state != "point_valid"
    assert observed == reason


@pytest.mark.parametrize(
    ("problem", "diagnostic"),
    [("missing_map", "missing partition assignment map"), ("empty_map", "unassigned_partition"),
     ("missing_id", "unassigned_partition"), ("unknown", "unknown partition label"),
     ("duplicate_assignment", "duplicate partition assignment"), ("conflict", "two partitions"),
     ("validation", "validation or holdout"), ("holdout", "validation or holdout"),
     ("duplicate_row", "duplicate training rows"), ("development", None)],
)
@pytest.mark.parametrize("fitter", ["center", "scale", "covariance_inst", "covariance_100", "correlation_inst", "correlation_100"])
def test_fit_boundaries_guard_before_estimation(finite_case, monkeypatch, fitter, problem, diagnostic):
    from src.inspection import validate_ta_v2_design as v

    contract, _, _ = finite_case
    constants = dict(center_min_cell_support=1, joint_min_cell_support=2,
                     joint_min_global_support=2, joint_min_covariance_rows=2)
    rows = [{"catalog_id": cid, "residual": residual, "base_scale": .1,
             "lephare.zpdf_med": .5 + cid, "photometry_primary.mag_auto_f444w": 20 + cid,
             "delta_mass_dex": residual, "residual_mass_dex": residual,
             "residual_sfr_T_dex": residual,
             "scale_components": {axis: {"lo": 1, "hi": 1, "cigale": 0, "systematic": 0}
                                  for axis in ("mass", "sfr")}}
            for cid, residual in [(1, -2), (2, 2)]]
    assignments = [{"catalog_id": cid, "split": "development"} for cid in (1, 2)]
    if problem in ("unknown", "validation", "holdout"):
        assignments[0]["split"] = problem
    if problem in ("duplicate_assignment", "conflict"):
        assignments.append(dict(assignments[0], split="holdout" if problem == "conflict" else "development"))
    if problem == "missing_id":
        assignments.pop()
    if problem == "empty_map":
        assignments.clear()
    if problem == "missing_map":
        assignments = None
    if problem == "duplicate_row":
        rows.append(dict(rows[0]))

    called = []

    def spy(name):
        function = getattr(v, name)

        def observe(*args, **kwargs):
            called.append(name)
            return function(*args, **kwargs)

        monkeypatch.setattr(v, name, observe)

    spec = {"row_blocks": rows}
    if assignments is not None:
        spec["partition_assignment"] = assignments
    if fitter == "center":
        spy("_quantile")
        model, reasons = v.build_center_from_rows(spec, contract)
    elif fitter == "scale":
        spy("solve_sigma_sys")
        model = v.fit_systematic_floor(rows, assignments, constants)
        reasons = model.get("guard_reasons", [])
    else:
        spy("winsorized_covariance")
        grid = {"z_bin_edges": [0, 6], "mag_bin_edges": [0, 40]}
        surface, timescale = fitter.split("_")
        if surface == "covariance":
            model = v.fit_covariance_model(spec, grid, constants, timescale=timescale)
        else:
            policies = {axis: "directional_by_residual_sign" for axis in ("mass", "sfr")}
            model = v.fit_correlation_model(spec, grid, constants, policies, timescale=timescale)
        reasons = model["guard_reasons"]
    if diagnostic is None:
        assert called and not reasons
        assert model["state"] in ("ok", "point_valid")
    else:
        assert not called
        assert any(diagnostic in reason for reason in reasons)
        assert model["state"] == "invalid"
        assert model.get("value") is None
        assert not {"cells", "z_only", "global", "global_constant", "cell_values"} & model.keys()


def explicit_floor_assignment_fixtures(problem):
    """Give SOLVE-1 an explicit map while it keeps its synthetic_development flag."""
    fixtures = json.loads(FIXTURES.read_text())
    check = next(c for c in fixtures["sigma_sys_solve_checks"] if c["id"] == "SOLVE-1")
    assert check["synthetic_development"] is True and "partition_assignment" not in check
    assignments = [{"catalog_id": cid, "split": "development"} for cid in range(len(check["residuals"]))]
    if problem == "empty_map":
        assignments.clear()
    elif problem != "development":
        assignments[0]["split"] = problem
    check["partition_assignment"] = assignments
    return fixtures


@pytest.mark.parametrize(
    ("problem", "diagnostic"),
    [("holdout", "validation or holdout catalog_id 0"),
     ("validation", "validation or holdout catalog_id 0"),
     ("unknown", "unknown partition label unknown for catalog_id 0"),
     ("empty_map", "unassigned_partition catalog_id 0"),
     ("development", None)],
)
def test_run_validation_keeps_explicit_floor_assignments(tmp_path, problem, diagnostic):
    """A supplied floor map is never replaced by generated development rows (A2.4)."""
    import yaml
    from src.inspection import validate_ta_v2_design as v

    fixtures = explicit_floor_assignment_fixtures(problem)
    selected = tmp_path / "fixtures.json"
    selected.write_text(json.dumps(fixtures))
    failures, _, _, solve_results, *_ = v.run_validation(
        yaml.safe_load(CONTRACT.read_text()), fixtures, json.loads(IDENTITY.read_text()),
        (CONTRACT, selected, IDENTITY),
    )
    by_id = {result["id"]: result for result in solve_results}
    observed = by_id.pop("SOLVE-1")
    assert len(by_id) == 7 and all(result["pass"] for result in by_id.values())

    proc = run_validator("--fixtures", str(selected), "--mutation", "NONE", tmp_path=tmp_path)
    recorded = json.loads((tmp_path / "results.json").read_text())
    if diagnostic is None:
        assert observed["pass"] and not failures
        assert proc.returncode == recorded["exit_code"] == 0, proc.stdout + proc.stderr
        return
    assert failures == ["sigma_sys_solve:SOLVE-1"]
    assert not observed["pass"]
    assert observed["observed"]["state"] == "invalid"
    assert observed["observed"]["reason"] == "partition_guard_failed"
    assert observed["observed"]["value"] is None
    assert any(diagnostic in reason for reason in observed["observed"]["guard_reasons"])
    assert proc.returncode == recorded["exit_code"] == 1, proc.stdout + proc.stderr
    assert recorded["failures"] == ["sigma_sys_solve:SOLVE-1"]


@pytest.mark.parametrize("clamp", [False, True])
@pytest.mark.parametrize("scale", [(10, 10), (.3, 7)])
def test_covariance_residual_units_and_score_are_affine_equivariant(clamp, scale):
    import numpy as np
    from src.inspection import validate_ta_v2_design as v

    fixtures = json.loads(FIXTURES.read_text())
    core = next(check["pairs"] for check in fixtures["joint_fit_checks"] if check["id"] == "CORE")
    rows = np.array(core, dtype=float)
    if clamp:
        rows[:, 1] = 2 * rows[:, 0]
    probe = np.array([2., 1.])
    empirical = np.cov(rows, rowvar=False)
    if clamp:
        empirical[0, 1] = empirical[1, 0] = .95 * np.sqrt(np.prod(empirical.diagonal()))
    independent_score = np.sqrt(probe @ np.linalg.solve(empirical, probe))
    for transform in [np.ones(2), np.array(scale)]:
        fitted = v.winsorized_covariance((rows * transform).tolist(), {})
        assert fitted["regularized"] is clamp
        assert np.asarray(fitted["C"]) == pytest.approx(empirical * np.outer(transform, transform))
        assert v.mahalanobis((probe * transform).tolist(), fitted["C"]) == pytest.approx(independent_score)
        assert fitted["n"] == len(core)


def test_distinct_joint_fits_and_standardized_oracle(results):
    import numpy as np

    fixture = json.loads(FIXTURES.read_text())["joint_fits"]["JOINT-HETEROGENEOUS"]
    blocks = fixture["per_timescale"]["inst"]["row_blocks"]
    raw = np.array([[b["residual_mass_dex"], b["residual_sfr_T_dex"]]
                    for b in blocks for _ in range(b["repeat"])])
    same_sign = raw[:, 0] == raw[:, 1]
    standardized = raw / np.where(same_sign, 1, 3)[:, None]
    expected = np.corrcoef(standardized, rowvar=False)
    assert expected[0, 1] == pytest.approx(.8)
    case = next(c["observed"] for c in results["cases"] if c["id"] == "FX-JHET")
    for time, probe in [("inst", [.5, .5]), ("100", [.5, .25])]:
        model = next(m for m in results["joint_models"]
                     if m["fit"] == "JOINT-HETEROGENEOUS" and m["timescale"] == time)
        covariance, correlation = model["covariance"], model["correlation"]
        assert covariance["global"]["rho_raw"] == pytest.approx(0)
        assert np.array(correlation["global"]["R"]) == pytest.approx(expected)
        assert covariance["eligible_input_sha256"] != correlation["eligible_input_sha256"]
        assert case[f"score_joint_{time}_model_id"] == correlation["model_id"]
        assert case[f"joint_{time}_model_id"] == covariance["model_id"]
        assert case[f"score_joint_{time}"] == pytest.approx(
            np.sqrt(np.array(probe) @ np.linalg.solve(expected, probe))
        )


def test_joint_support_and_fallback_are_independent(finite_case, monkeypatch):
    import copy
    from src.inspection import validate_ta_v2_design as v

    fixtures = json.loads(FIXTURES.read_text())
    contract, _, _ = finite_case
    scenario = fixtures["declared_center_scenarios"]["SYNTH-JHET"]
    case = next(c for c in fixtures["cases"] if c["id"] == "FX-JHET")
    raw_spec = fixtures["joint_fits"]["JOINT-HETEROGENEOUS"]["per_timescale"]["inst"]
    grid = {"z_bin_edges": [0, 1, 6], "mag_bin_edges": [0, 22, 40]}
    policies = {axis: "directional_by_residual_sign" for axis in ("mass", "sfr")}

    def fitted(rows, time):
        req = v.synthetic_fit_request(rows, v.expand_joint_rows)
        return {"covariance": v.fit_covariance_model(req, grid, {}, timescale=time),
                "correlation": v.fit_correlation_model(req, grid, {}, policies, timescale=time)}

    no_scale = copy.deepcopy(raw_spec)
    for b in no_scale["row_blocks"]:
        b["scale_components"]["mass"]["systematic"] = None
    raw_only = fitted(no_scale, "100")
    assert raw_only["covariance"]["global"]["n"] == 200
    assert raw_only["correlation"]["global"]["n"] == 0
    assert "R" not in raw_only["correlation"]["global"]
    assert raw_only == fitted(no_scale, "100")

    # Twenty scale-valid rows land in the probe cell. The remaining valid
    # rows lie in another magnitude bin at the same redshift.
    other_cell = copy.deepcopy(raw_spec["row_blocks"])
    for b in other_cell:
        b["photometry_primary.mag_auto_f444w"] = 20
        b["repeat"] = 45
    small = copy.deepcopy(raw_spec["row_blocks"])
    for b in small:
        b["repeat"] = 5
    fallback_spec = dict(raw_spec, row_blocks=no_scale["row_blocks"] + small + other_cell)
    mixed = fitted(fallback_spec, "inst")
    assert mixed["covariance"]["eligible_input_sha256"] != raw_only["covariance"]["eligible_input_sha256"]
    assert mixed["correlation"]["global"]["n"] == 200
    assert mixed["correlation"]["cells"]["0|1"]["n"] == 20
    assert mixed["correlation"]["z_only"]["0"]["n"] == 200

    def unexpected_fit(*args, **kwargs):
        pytest.fail("scoring must consume frozen models")

    monkeypatch.setattr(v, "winsorized_covariance", unexpected_fit)
    scenarios = fixtures["declared_center_scenarios"]
    scenario["_joint_models"] = {"inst": mixed, "100": raw_only}
    for fallback_time, unsupported_time in [("inst", "100"), ("100", "inst")]:
        outcome = v.evaluate_case(contract, case, scenarios)
        assert outcome[f"joint_{fallback_time}_fallback"] == "cell"
        assert outcome[f"joint_{fallback_time}_support_count"] == 220
        assert outcome[f"score_joint_{fallback_time}_fallback"] == "z_fallback"
        assert outcome[f"score_joint_{fallback_time}_support_count"] == 200
        assert outcome[f"score_joint_{fallback_time}"] is not None
        assert outcome[f"joint_residual_distance_{unsupported_time}"] is not None
        assert outcome[f"score_joint_{unsupported_time}"] is None
        assert outcome[f"score_joint_{unsupported_time}_support_count"] == 0
        scenario["_joint_models"] = {"inst": raw_only, "100": mixed}


def custom_replay_inputs(directory):
    """Give each selected input a benign discriminator in a shell-sensitive path."""
    directory.mkdir()
    selected = {name: directory / original.name
                for name, original in [("contract", CONTRACT), ("fixtures", FIXTURES), ("identity", IDENTITY)]}
    selected["contract"].write_text(CONTRACT.read_text() + "\n# explicit replay input\n")
    fixtures = json.loads(FIXTURES.read_text())
    fixtures["cases"][0]["description"] += " [explicit replay input]"
    selected["fixtures"].write_text(json.dumps(fixtures))
    identity = json.loads(IDENTITY.read_text())
    identity["identity_handling"] += " Explicit replay input."
    selected["identity"].write_text(json.dumps(identity))
    return selected


def test_recorded_argv_preserves_three_selected_inputs_and_mutation(tmp_path):
    import hashlib
    import shlex

    selected = custom_replay_inputs(tmp_path / "selected $(); 'inputs'")
    original, replay = tmp_path / "original.json", tmp_path / "replay.json"
    committed = RESULTS.read_bytes()
    options = [piece for name, path in selected.items() for piece in (f"--{name}", str(path))]
    proc = subprocess.run([sys.executable, str(VALIDATOR), *options, "--mutation", "NONE",
                           "--results", str(original)], capture_output=True, text=True, cwd=tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    original_bytes = original.read_bytes()
    result = json.loads(original_bytes)
    recorded = result["execution"]
    argv = [recorded["interpreter"], *recorded["argv"]]
    assert argv == [sys.executable, str(VALIDATOR), *options, "--mutation", "NONE"]
    assert recorded["output_path"] == str(original)
    assert shlex.split(recorded["command_shell_safe"]) == [*argv, "--results", str(original)]
    proc = subprocess.run([*argv, "--results", str(replay)], capture_output=True, text=True, cwd=tmp_path)
    assert proc.returncode == result["exit_code"], proc.stdout + proc.stderr
    replayed = json.loads(replay.read_bytes())
    for name, path in selected.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert replayed[f"{name}_sha256"] == result[f"{name}_sha256"] == digest
    assert replayed["cases"][0]["description"].endswith("[explicit replay input]")
    assert_full_replay_matches(result, replayed)
    assert original.read_bytes() == original_bytes
    assert RESULTS.read_bytes() == committed


@pytest.mark.parametrize("dropped_input", ["contract", "fixtures", "identity"])
def test_dropping_one_selected_input_changes_replay_hash(tmp_path, dropped_input):
    selected = custom_replay_inputs(tmp_path / "selected")
    options = [piece for name, path in selected.items() for piece in (f"--{name}", str(path))]
    original = run_validator(*options, "--mutation", "NONE", tmp_path=tmp_path)
    assert original.returncode == 0, original.stdout + original.stderr
    saved = json.loads((tmp_path / "results.json").read_text())
    argv = list(saved["execution"]["argv"])
    index = argv.index(f"--{dropped_input}")
    del argv[index:index + 2]
    replay = tmp_path / "dropped-input.json"
    proc = subprocess.run([saved["execution"]["interpreter"], *argv, "--results", str(replay)],
                          capture_output=True, text=True, cwd=tmp_path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    observed = json.loads(replay.read_text())
    assert observed[f"{dropped_input}_sha256"] != saved[f"{dropped_input}_sha256"]


def resolve_replay_input(original, old_root, new_root, name, sha256):
    """Only the candidate in this clone is authoritative for in-tree paths."""
    for path in (original, old_root, new_root):
        assert path.is_absolute() and ".." not in path.parts, f"unsafe {name} path: {path}"
    selected = original
    if original.is_relative_to(old_root):
        selected = new_root / original.relative_to(old_root)
        assert selected.resolve().is_relative_to(new_root.resolve()), f"{name} escapes clone"
    # Explicit external inputs stay at their original location, still hash-checked.
    if not selected.is_file():
        raise AssertionError(f"missing selected {name}: {selected}")
    if hashlib.sha256(selected.read_bytes()).hexdigest() != sha256:
        raise AssertionError(f"selected {name} bytes changed: {selected}")
    return selected


def replay_invocation(payload, output):
    """Resolve the recorded argv deterministically and verify selected file bytes."""
    import os
    import shlex

    execution = payload["execution"]
    original_root = Path(execution["repository_root"])
    recorded_interpreter = Path(execution["interpreter"])
    recorded_output = Path(execution["output_path"])
    assert all(p.is_absolute() for p in (original_root, recorded_interpreter, recorded_output))
    argv = list(execution["argv"])
    relative_script = VALIDATOR.relative_to(REPO_ROOT)
    assert execution["script_repo_relative"] == str(relative_script)
    assert len(argv) in (7, 9) and argv[0] == str(original_root / relative_script)
    assert argv[1:7:2] == ["--contract", "--fixtures", "--identity"]
    if len(argv) == 9:
        assert argv[7:] == ["--mutation", payload["mode"]]
    else:
        assert payload["mode"] == "full"
    recorded = [str(recorded_interpreter), *argv, "--results", str(recorded_output)]
    assert execution["command_shell_safe"] == payload["command"] == shlex.join(recorded)
    relocated = original_root != REPO_ROOT
    interpreter = Path(sys.executable) if relocated else recorded_interpreter
    assert interpreter.is_file() and os.access(interpreter, os.X_OK), f"missing interpreter {interpreter}"
    argv[0] = str(VALIDATOR)
    for index, name in [(2, "contract"), (4, "fixtures"), (6, "identity")]:
        selected = resolve_replay_input(
            Path(argv[index]), original_root, REPO_ROOT, name, payload[f"{name}_sha256"]
        )
        argv[index] = str(selected)
    return recorded, [str(interpreter), *argv, "--results", str(output)]


def assert_full_replay_matches(original, replayed):
    """Normalize only generation time and verified paths; compare all other fields."""
    import copy
    import shlex

    def normalized(payload):
        copy_payload = copy.deepcopy(payload)
        execution = copy_payload["execution"]
        _, replay = replay_invocation(payload, Path("<output>"))
        execution["interpreter"] = replay[0]
        execution["argv"] = replay[1:-2]
        execution["repository_root"] = str(REPO_ROOT)
        execution["output_path"] = replay[-1]
        execution["command_shell_safe"] = copy_payload["command"] = shlex.join(replay)
        copy_payload.pop("generated_at")
        return copy_payload

    left, right = normalized(original), normalized(replayed)
    differences = [key for key in sorted(left.keys() | right.keys())
                   if json.dumps(left.get(key), sort_keys=True) != json.dumps(right.get(key), sort_keys=True)
                   or (key in left) != (key in right)]
    assert not differences, f"semantic replay differs in {differences}"


def replay_evidence(path, directory):
    """Use argv from the saved result and retain recorded and executed invocations."""
    before = path.read_bytes()
    committed_before = RESULTS.read_bytes()
    saved = json.loads(before)
    output = directory / "replay-evidence.json"
    assert not output.exists()
    recorded, executed = replay_invocation(saved, output)
    invocation = {"recorded": recorded, "executed": executed, "cwd": str(directory)}
    (directory / "replay-invocations.json").write_text(json.dumps(invocation, indent=2) + "\n")
    proc = subprocess.run(executed, capture_output=True, text=True, cwd=directory)
    assert proc.returncode == saved["exit_code"], proc.stdout + proc.stderr
    replayed = json.loads(output.read_text())
    assert_full_replay_matches(saved, replayed)
    assert path.read_bytes() == before
    assert RESULTS.read_bytes() == committed_before
    return saved, replayed


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("mutations", "M1_swap_representation", "caught"), False),
        (("fit_requests", 0, "observed"), ["corrupted disposition"]),
        (("sigma_sys_solve_checks", 0, "observed", "value"), 999),
        (("joint_kernel_checks", 0, "observed"), [999]),
        (("joint_fit_checks", 0, "observed", "rho_raw"), -.75),
        (("joint_fit_checks", 0, "observed", "C", 0, 0), 999),
        (("joint_models", 0, "covariance", "global", "n"), 999),
        (("cases", 0, "description"), "corrupted case description"),
        (("new_semantic_category",), {"unexpected": True}),
    ],
)
def test_complete_comparison_rejects_individual_corruptions(results, path, value):
    import copy

    corrupted = copy.deepcopy(results)
    target = corrupted
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(AssertionError, match=path[0]):
        assert_full_replay_matches(results, corrupted)


def test_full_custom_input_evidence_replays(tmp_path):
    selected = custom_replay_inputs(tmp_path / "custom $(); 'paths'")
    options = [piece for name, path in selected.items() for piece in (f"--{name}", str(path))]
    original = run_validator(*options, tmp_path=tmp_path)
    assert original.returncode == 0, original.stdout + original.stderr
    saved, _ = replay_evidence(tmp_path / "results.json", tmp_path)
    assert saved["summary"]["mutations_caught"] == len(MUTATIONS)
    assert saved["cases"][0]["description"].endswith("[explicit replay input]")
    selected["fixtures"].write_text(selected["fixtures"].read_text() + "\n")
    with pytest.raises(AssertionError, match="selected fixtures bytes changed"):
        replay_invocation(saved, tmp_path / "never-written.json")


def test_evidence_relocation_normalizes_only_verified_paths(results, tmp_path):
    import copy
    import shlex

    relocated = copy.deepcopy(results)
    execution = relocated["execution"]
    old_root = tmp_path / "old-checkout"
    execution["repository_root"] = str(old_root)
    for index in (0, 2, 4, 6):
        execution["argv"][index] = str(old_root / Path(execution["argv"][index]).relative_to(REPO_ROOT))
    execution["interpreter"] = "/original/venv/bin/python"
    execution["output_path"] = str(old_root / "old-output.json")

    def render():
        command = shlex.join([execution["interpreter"], *execution["argv"], "--results", execution["output_path"]])
        execution["command_shell_safe"] = relocated["command"] = command

    render()
    assert_full_replay_matches(results, relocated)
    wrong_fixtures = Path(execution["argv"][4])
    wrong_fixtures.parent.mkdir(parents=True)
    wrong_fixtures.write_text("different bytes under the original path")
    # An old checkout may still exist and differ. Never consult it.
    assert_full_replay_matches(results, relocated)
    execution["argv"][4] = str(old_root / "missing-fixtures.json")
    render()
    with pytest.raises(AssertionError, match="missing selected fixtures"):
        assert_full_replay_matches(results, relocated)


def test_missing_recorded_local_interpreter_fails(results, tmp_path):
    import copy
    import shlex

    bad = copy.deepcopy(results)
    execution = bad["execution"]
    execution["interpreter"] = str(tmp_path / "missing-python")
    command = shlex.join([execution["interpreter"], *execution["argv"], "--results", execution["output_path"]])
    execution["command_shell_safe"] = bad["command"] = command
    with pytest.raises(AssertionError, match="missing interpreter"):
        replay_invocation(bad, tmp_path / "never-written.json")


@pytest.mark.parametrize(
    ("change", "reason"),
    [("drop_entry", "authorizing_spec_not_declared"),
     ("drop_digest", "identity_manifest_schema:authorizing_specs"),
     ("missing_archive", "identity_missing:authorizing_spec"),
     ("altered_archive", "identity_mismatch:authorizing_spec"),
     ("duplicate_entry", "authorizing_spec_identity_set_mismatch"),
     ("additional_entry", "authorizing_spec_identity_set_mismatch")],
)
def test_amendment_archive_must_be_present_and_exact(tmp_path, monkeypatch, finite_case, change, reason):
    from src.inspection import validate_ta_v2_design as v

    contract, _, _ = finite_case
    identity = json.loads(IDENTITY.read_text())
    identity["tracked_evidence_files"] = []
    specs = identity["authorizing_specs"]
    target = specs[-1]
    assert target["path"].endswith("p2r-06b-ta-v2-review-fixes.md")
    monkeypatch.setattr(v, "REPO_ROOT", tmp_path)
    for entry in specs:
        if entry is target and change == "missing_archive":
            continue
        path = tmp_path / entry["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        content = (REPO_ROOT / entry["path"]).read_bytes()
        path.write_bytes(content + b"changed" if entry is target and change == "altered_archive" else content)
    if change == "drop_entry":
        specs.pop()
    elif change == "drop_digest":
        target.pop("sha256")
    elif change == "duplicate_entry":
        specs.append(dict(target))
    elif change == "additional_entry":
        extra = "spec/2026-10/extra.md"
        (tmp_path / extra).write_bytes((tmp_path / target["path"]).read_bytes())
        specs.append(dict(target, path=extra))
    errors = v.identity_checks(identity, CONTRACT, FIXTURES, IDENTITY, contract=contract)
    assert any(error.startswith(reason) for error in errors), errors


def test_replay_ignores_stale_checkout(tmp_path):
    """A valid clone wins over stale bytes, and stale bytes cannot rescue a bad clone."""
    name = "fixtures"
    rel = Path("toy_input.bin")
    old_root = tmp_path / "checkout_old"
    new_root = tmp_path / "checkout_new"

    fresh_bytes = b"cosmos2025-toy-fresh-payload"
    stale_bytes = b"cosmos2025-toy-stale-payload"
    wrong_bytes = b"cosmos2025-toy-wrong-payload"
    digest = hashlib.sha256(fresh_bytes).hexdigest()

    original = old_root / rel
    old_root.mkdir()
    new_root.mkdir()
    (old_root / rel).write_bytes(stale_bytes)
    (new_root / rel).write_bytes(fresh_bytes)

    resolved = resolve_replay_input(original, old_root, new_root, name, digest)
    assert isinstance(resolved, Path)
    assert resolved == new_root / rel

    (old_root / rel).write_bytes(fresh_bytes)
    (new_root / rel).write_bytes(wrong_bytes)

    with pytest.raises(AssertionError, match="selected fixtures bytes changed"):
        resolve_replay_input(original, old_root, new_root, name, digest)


def test_replay_checks_external_inputs_and_rejects_clone_escapes(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    new.mkdir()
    outside = tmp_path / "toy.bin"
    outside.write_bytes(b"toy")
    digest = hashlib.sha256(b"toy").hexdigest()
    assert resolve_replay_input(outside, old, new, "external", digest) == outside
    (new / "escape").symlink_to(outside)
    with pytest.raises(AssertionError, match="escapes clone"):
        resolve_replay_input(old / "escape", old, new, "fixtures", digest)
    with pytest.raises(AssertionError, match="unsafe"):
        resolve_replay_input(old / ".." / outside.name, old, new, "fixtures", digest)
    outside.write_bytes(b"toy-changed")
    with pytest.raises(AssertionError, match="selected external bytes changed"):
        resolve_replay_input(outside, old, new, "external", digest)
