#!/usr/bin/env python3
"""
Script Name  : validate_ta_v2_design.py
Description  : Pure synthetic-contract validator for the proposed T_A v2 design (P2R-06 gate 6.3)
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-10-05
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Description
-----------
Validates the proposed T_A v2 feature contract in
docs/research/ta-v2-design/feature-contract.yaml against the synthetic-only
fixture corpus in fixtures.json and the identity record input-identity.json.
It evaluates the declared algebra (state machines, formulas, center
scenarios, scales, partition-use rules) on synthetic records, checks the
declared dependency prohibitions (chi-square quotients, dof recovery,
invented photo-z, truth labels, forbidden covariates), compares recorded
identities by content, and applies each named scratch-copy mutation to
prove it fails its intended invariant. The validator never connects to a
database, never imports an installer, and has no catalog feature-generation
mode: every number it touches is a labelled synthetic fixture value.

Usage
-----
    python src/inspection/validate_ta_v2_design.py [options]

Examples
--------
    python src/inspection/validate_ta_v2_design.py
        Validate the tracked contract, fixtures, and identity record; write
        docs/research/ta-v2-design/validation-results.json; exit 0 on a
        complete pass, 1 on any failure.

    python src/inspection/validate_ta_v2_design.py --mutation M4_chi2_quotient
        Apply the named mutation to an in-memory scratch copy and exit
        nonzero with the intended failure reason (demonstrates the guard).
"""

# =============================================================================
# Imports
# =============================================================================

import argparse
import copy
import hashlib
import json
import math
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

# =============================================================================
# Configuration
# =============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONTRACT = REPO_ROOT / "docs" / "research" / "ta-v2-design" / "feature-contract.yaml"
DEFAULT_FIXTURES = REPO_ROOT / "docs" / "research" / "ta-v2-design" / "fixtures.json"
DEFAULT_IDENTITY = REPO_ROOT / "docs" / "research" / "ta-v2-design" / "input-identity.json"
DEFAULT_RESULTS = REPO_ROOT / "docs" / "research" / "ta-v2-design" / "validation-results.json"
INPUT_CONTRACT_MD = REPO_ROOT / "docs" / "research" / "ta-v2-design" / "input-contract.md"

# Canonical raw-formula identity of the gate 6.2 proposal. A scratch copy
# whose delta formulas drift from these bytes is rejected; the fixtures
# independently check the numeric behaviour, so this guard is not circular.
# AI NOTE: keep in sync with feature-contract.yaml (whitespace normalized).
CANONICAL_DELTA_FORMULAS = {
    "delta_mass_dex": "lephare.mass_med - log10(cigale.mass)",
    "delta_sfr_inst_dex": "lephare.sfr_med - log10(cigale.sfr_inst)",
    "delta_sfr_100_dex": "lephare.sfr_med - log10(cigale.sfr_100myr)",
    "delta_ssfr_inst_dex": "(lephare.sfr_med - lephare.mass_med) - (log10(cigale.sfr_inst) - log10(cigale.mass))",
    "delta_ssfr_100_dex": "(lephare.sfr_med - lephare.mass_med) - (log10(cigale.sfr_100myr) - log10(cigale.mass))",
}

CHI2_IDENTIFIERS = {"lephare.chi2_best", "cigale.chi2_best_fit", "cigale.chi2_red_best_fit"}
REQUIRED_SFR_STATES = {
    "point_comparable",
    "upper_limit_supported",
    "floor_or_censoring_suspected",
    "nonpositive_log_undefined",
    "missing",
    "invalid_or_unsupported",
}
FIT_REQUEST_RULE_SUBSTRING = "validation or holdout catalog_id is rejected"
BANNED_OUTPUT_PHRASES = ("bimodal", "multimodal", "secure redshift",
                         "true anomaly", "significance")
REQUIRED_MARGINAL_OUTPUTS = frozenset({
    "delta_mass_dex", "expected_delta_mass_dex", "center_support",
    "center_requested_cell", "residual_mass_dex", "score_mass",
    "sigma_mass_lp_lo_dex", "sigma_mass_lp_hi_dex", "sigma_mass_cig_dex",
    "delta_sfr_inst_dex", "delta_sfr_100_dex", "residual_sfr_inst_dex",
    "residual_sfr_100_dex", "score_sfr_inst", "score_sfr_100",
    "sigma_sfr_lp_lo_dex", "sigma_sfr_lp_hi_dex",
    "sigma_sfr_cig_inst_dex", "sigma_sfr_cig_100_dex",
})
ALGEBRAIC_COUPLING_TOLERANCE = 1e-12
NUMERIC_TOLERANCE = 1e-9

# =============================================================================
# Safe expression evaluation (no eval; whitelist-only)
# =============================================================================


class ExpressionError(ValueError):
    """Raised when an expression uses anything outside the whitelist."""


_TOKEN_RE = re.compile(
    r"\s*(?:(?P<num>\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)"
    r"|(?P<id>[A-Za-z_][A-Za-z0-9_.]*)"
    r"|(?P<op>\*\*|<=|>=|==|!=|[-+*/^()<>,]))"
)
_ALLOWED_FUNCTIONS = {"log10", "sqrt", "abs", "min", "max", "is_null", "is_nan", "is_finite"}
_COMPARISONS = {"<", "<=", ">", ">=", "==", "!="}


def tokenize(text):
    """Split an expression string into (kind, value) tokens."""
    tokens, pos = [], 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        match = _TOKEN_RE.match(text, pos)
        if not match or match.end() == pos:
            raise ExpressionError(f"unparsable expression near: {text[pos:pos+24]!r}")
        pos = match.end()
        kind = match.lastgroup
        tokens.append((kind, match.group(kind)))
    return tokens


class _Parser:
    """Recursive-descent parser for the whitelisted arithmetic/predicate grammar."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

    def next(self):
        token = self.peek()
        self.pos += 1
        return token

    def expect(self, value):
        kind, val = self.next()
        if val != value:
            raise ExpressionError(f"expected {value!r}, found {val!r}")

    def parse(self):
        node = self.parse_or()
        if self.pos != len(self.tokens):
            raise ExpressionError(f"trailing tokens at {self.peek()!r}")
        return node

    def parse_or(self):
        node = self.parse_and()
        while self.peek() == ("op", "OR") or self.peek() == ("id", "OR"):
            self.next()
            node = ("or", node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_comparison()
        while self.peek() == ("op", "AND") or self.peek() == ("id", "AND"):
            self.next()
            node = ("and", node, self.parse_comparison())
        return node

    def parse_comparison(self):
        node = self.parse_sum()
        if self.peek()[1] in _COMPARISONS:
            op = self.next()[1]
            node = ("cmp", op, node, self.parse_sum())
        return node

    def parse_sum(self):
        node = self.parse_product()
        while self.peek()[1] in ("+", "-"):
            op = self.next()[1]
            node = ("bin", op, node, self.parse_product())
        return node

    def parse_product(self):
        node = self.parse_power()
        while self.peek()[1] in ("*", "/"):
            op = self.next()[1]
            node = ("bin", op, node, self.parse_power())
        return node

    def parse_power(self):
        node = self.parse_unary()
        if self.peek()[1] in ("^", "**"):
            self.next()
            node = ("bin", "**", node, self.parse_power())
        return node

    def parse_unary(self):
        kind, val = self.peek()
        if val == "-":
            self.next()
            return ("neg", self.parse_unary())
        if val == "+":
            self.next()
            return self.parse_unary()
        return self.parse_atom()

    def parse_atom(self):
        kind, val = self.next()
        if kind == "num":
            return ("num", float(val))
        if kind == "id":
            if val in ("true", "True"):
                return ("bool", True)
            if val in ("false", "False"):
                return ("bool", False)
            if self.peek() == ("op", "("):
                if val not in _ALLOWED_FUNCTIONS:
                    raise ExpressionError(f"function {val!r} is not whitelisted")
                self.next()
                args = [self.parse_or()]
                while self.peek()[1] == ",":
                    self.next()
                    args.append(self.parse_or())
                self.expect(")")
                return ("call", val, args)
            return ("id", val)
        if val == "(":
            node = self.parse_or()
            self.expect(")")
            return node
        raise ExpressionError(f"unexpected token {val!r}")


def parse_expression(text):
    """Parse an expression string into an AST node."""
    return _Parser(tokenize(text)).parse()


def finite_number(value):
    """A numeric quantity suitable for point or scale arithmetic."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def eval_node(node, resolver):
    """Evaluate an AST node; identifiers resolve through ``resolver``."""
    kind = node[0]
    if kind == "num":
        return node[1]
    if kind == "bool":
        return node[1]
    if kind == "id":
        return resolver(node[1])
    if kind == "neg":
        value = eval_node(node[1], resolver)
        return None if value is None else -value
    if kind == "bin":
        left = eval_node(node[2], resolver)
        right = eval_node(node[3], resolver)
        if left is None or right is None:
            return None
        if node[1] == "+":
            return left + right
        if node[1] == "-":
            return left - right
        if node[1] == "*":
            return left * right
        if node[1] == "/":
            return None if right == 0 else left / right
        if node[1] == "**":
            try:
                return left ** right
            except (OverflowError, ZeroDivisionError):
                return None
        raise ExpressionError(f"operator {node[1]!r} not supported")
    if kind == "cmp":
        left = eval_node(node[2], resolver)
        right = eval_node(node[3], resolver)
        if left is None or right is None:
            return False
        op = node[1]
        return {
            "<": lambda: left < right, "<=": lambda: left <= right,
            ">": lambda: left > right, ">=": lambda: left >= right,
            "==": lambda: left == right, "!=": lambda: left != right,
        }[op]()
    if kind == "and":
        left = eval_node(node[1], resolver)
        right = eval_node(node[2], resolver)
        return bool(left) and bool(right)
    if kind == "or":
        left = eval_node(node[1], resolver)
        right = eval_node(node[2], resolver)
        return bool(left) or bool(right)
    if kind == "call":
        name, args = node[1], [eval_node(a, resolver) for a in node[2]]
        if name == "is_null":
            return args[0] is None
        if name == "is_finite":
            return finite_number(args[0])
        if name == "is_nan":
            return args[0] is not None and not isinstance(args[0], bool) and math.isnan(args[0])
        if args and any(a is None for a in args):
            return None
        if name == "log10":
            return math.log10(args[0]) if finite_number(args[0]) and args[0] > 0 else None
        if name == "sqrt":
            return None if args[0] < 0 else math.sqrt(args[0])
        if name == "abs":
            return abs(args[0])
        if name == "min":
            return min(args)
        if name == "max":
            return max(args)
    raise ExpressionError(f"node kind {kind!r} not supported")


def collect_identifiers(node, into):
    """Collect every identifier name referenced by an AST node."""
    kind = node[0]
    if kind == "id":
        into.add(node[1])
    elif kind == "num" or kind == "bool":
        pass
    elif kind == "neg":
        collect_identifiers(node[1], into)
    elif kind in ("bin",):
        collect_identifiers(node[2], into)
        collect_identifiers(node[3], into)
    elif kind == "cmp":
        collect_identifiers(node[2], into)
        collect_identifiers(node[3], into)
    elif kind in ("and", "or"):
        collect_identifiers(node[1], into)
        collect_identifiers(node[2], into)
    elif kind == "call":
        for arg in node[2]:
            collect_identifiers(arg, into)
    return into


def normalize_formula(text):
    """Collapse whitespace for byte-identity comparisons of declared formulas."""
    return re.sub(r"\s+", "", str(text))


# =============================================================================
# Contract evaluation on synthetic records
# =============================================================================


class _Symbol(str):
    """Dotless identifier that failed variable resolution; compares by name.

    Population predicates compare machine states to bare value tokens
    (``mass_point_state == point_valid``); those tokens are not record
    fields, so they resolve to symbols that compare equal to the state
    string instead of vanishing to NULL.
    """

    __slots__ = ()


def record_resolver(record, constants, states=None):
    """Resolve identifiers against a synthetic record plus declared constants.

    Computed states (e.g. ``mass_point_state``) overlay the record so that
    population predicates can reference them exactly as declared. Dotted
    record paths that are absent resolve to None (so ``is_null`` fires);
    dotless unknown identifiers resolve to comparison symbols.
    """

    def resolve(name):
        if states is not None and name in states:
            return states[name]
        if name in constants:
            return constants[name]
        if name in record:
            return record[name]
        if "." in name:
            return None
        return _Symbol(name)

    return resolve


def evaluate_population(contract, pop_id, record, constants, states):
    """Evaluate a declared population predicate; first declared eligibility wins."""
    population = next(p for p in contract["populations"] if p["id"] == pop_id)
    try:
        value = eval_node(
            parse_expression(population["predicate"]),
            record_resolver(record, constants, states),
        )
    except ExpressionError:
        value = False
    return bool(value)


def select_width(policy, residual, delta, lo, hi):
    """Select the LePhare half-width entering a normalized score (A1.3).

    Returns (width, zero_residual). The declared correct policy selects the
    side by the sign of the conditionally centered residual; scratch
    mutations of the declared policy (symmetric average, raw-delta side)
    flow through here so their behaviour differs and the fixtures catch it.
    """
    if residual == 0:
        return lo, True
    if policy == "symmetric_average":
        return (None if lo is None or hi is None else (lo + hi) / 2.0), False
    if policy == "directional_by_delta_sign":
        reference = delta
    else:
        reference = residual
    if reference is None:
        return None, False
    return (lo if reference > 0 else hi), False


def directional_scale(residual, delta, lo, hi, cig, sys_sigma, guards, policy):
    """Combined directional scale entering a normalized quantity (A1.3/A1.7).

    Returns (scale, state, reason) under the declared width policy and
    guards; a zero residual never bypasses an earlier guard.
    """
    import math

    width, zero_residual = select_width(policy, residual, delta, lo, hi)
    if "directional_width" in guards:
        for candidate in (lo, hi):
            if candidate is not None and not finite_number(candidate):
                return None, "invalid_or_unsupported", "nonfinite_quantile_width"
        if zero_residual:
            if lo is None or hi is None or lo <= 0 or hi <= 0:
                return None, "degenerate_quantile_width", "degenerate_quantile_width"
        elif width is None or width <= 0 or not math.isfinite(width):
            return None, "degenerate_quantile_width", "degenerate_quantile_width"
    if residual is None or cig is None or sys_sigma is None:
        return None, "unsupported_scale", "scale_component_unavailable"
    if not all(finite_number(value) for value in (residual, width, cig, sys_sigma)):
        return None, "invalid_or_unsupported", "nonfinite_scale_component"
    if cig < 0 or sys_sigma < 0:
        return None, "invalid_or_unsupported", "negative_scale_component"
    scale = math.hypot(width, cig, sys_sigma)
    if not math.isfinite(scale):
        return None, "invalid_or_unsupported", "nonfinite_combined_scale"
    if scale == 0:
        return None, "zero_combined_scale", "zero_combined_scale"
    return scale, "point_valid", "none"


def evaluate_directional_score(residual, delta, lo, hi, cig, sys_sigma, guards, policy):
    """Compute a normalized score under the declared width policy (A1.3)."""
    scale, state, reason = directional_scale(
        residual, delta, lo, hi, cig, sys_sigma, guards, policy
    )
    if scale is None or residual is None:
        return None, state, reason
    score = residual / scale
    if not math.isfinite(score):
        return None, "invalid_or_unsupported", "nonfinite_score"
    return score, "point_valid", "none"


def solve_sigma_sys(residuals, scales, constants):
    """Isolate the roots of 1.4826 times median-centered MAD minus one.

    Bound each standardized residual by its monotone endpoint values, then
    propagate bounds through both order statistics and the absolute values.
    Propagate derivative bounds with respect to sigma squared, including
    every possible median selector and both sides of any absolute-value kink.
    Only certified monotonic brackets can establish a unique crossing.
    """
    import math
    from statistics import median

    tolerance = float(constants.get("sigma_sys_solve_tolerance", 1e-10))
    max_iter = int(constants.get("sigma_sys_max_iterations", 200))
    upper = float(constants.get("sigma_sys_search_upper_dex", 10.0))
    resolution = float(constants.get("sigma_sys_interval_tolerance", 1e-12))
    brackets = set()

    def result(reason, status, value=None):
        return {
            "state": "point_valid" if value is not None else "invalid_or_unsupported",
            "reason": reason,
            "value": value,
            "search_interval": [0.0, upper],
            "root_brackets": sorted(map(list, brackets)),
            "root_count_lower_bound": len(brackets),
            "resolution": resolution,
            "resolution_status": status,
        }

    if not residuals or len(residuals) != len(scales):
        return result("invalid_systematic_inputs", "invalid")
    if any(r is None or not math.isfinite(r) for r in residuals) or any(
        s is None or not math.isfinite(s) or s <= 0 for s in scales
    ):
        return result("invalid_systematic_inputs", "invalid")
    if not any(residuals) or (len(set(residuals)) == len(set(scales)) == 1):
        return result("zero_residual_spread", "excluded")
    pairs = list(zip(residuals, scales, strict=True))

    def objective(sigma):
        ratios = [r / math.hypot(s, sigma) for r, s in pairs]
        center = median(ratios)
        return 1.4826 * median(abs(x - center) for x in ratios) - 1.0

    def outward(low, high):
        return math.nextafter(low, -math.inf), math.nextafter(high, math.inf)

    def subtract(left, right):
        return outward(left[0] - right[1], left[1] - right[0])

    def median_bounds(values, slopes):
        lows = sorted(lo for lo, _ in values)
        highs = sorted(hi for _, hi in values)
        slope_lows, slope_highs = [], []
        ranks = range((len(values) - 1) // 2, len(values) // 2 + 1)
        for rank in ranks:
            candidates = [
                slope for (lo, hi), slope in zip(values, slopes, strict=True)
                if lo <= highs[rank] and hi >= lows[rank]
            ]
            slope_lows.append(min(lo for lo, _ in candidates))
            slope_highs.append(max(hi for _, hi in candidates))
        return (
            outward(median(lows), median(highs)),
            outward(sum(slope_lows) / len(ranks), sum(slope_highs) / len(ranks)),
        )

    def bounds(low, high):
        ratios, slopes = [], []
        for r, s in pairs:
            ratio_limits, slope_limits = [], []
            for endpoint in (low, high):
                norm = math.hypot(s, endpoint)
                norm_low, norm_high = outward(norm, norm)
                if norm_low <= 0:
                    raise ArithmeticError("cannot enclose subnormal scale")
                ratio = outward(*sorted((r / norm_low, r / norm_high)))
                ratio_limits.extend(ratio)
                derivative = outward(-0.5 * ratio[1], -0.5 * ratio[0])
                for _ in range(2):
                    derivative = outward(
                        min(derivative[0] / norm_low, derivative[0] / norm_high),
                        max(derivative[1] / norm_low, derivative[1] / norm_high),
                    )
                slope_limits.extend(derivative)
            ratios.append((min(ratio_limits), max(ratio_limits)))
            slopes.append((min(slope_limits), max(slope_limits)))
        center, center_slope = median_bounds(ratios, slopes)
        distances, distance_slopes = [], []
        for ratio, slope in zip(ratios, slopes, strict=True):
            lo, hi = subtract(ratio, center)
            a, b = subtract(slope, center_slope)
            if lo >= 0:
                distances.append((lo, hi))
                distance_slopes.append((a, b))
            elif hi <= 0:
                distances.append((-hi, -lo))
                distance_slopes.append((-b, -a))
            else:
                distances.append((0.0, max(-lo, hi)))
                extreme = max(abs(a), abs(b))
                distance_slopes.append((-extreme, extreme))
        spread, slope = median_bounds(distances, distance_slopes)
        spread = subtract(outward(1.4826 * spread[0], 1.4826 * spread[1]), (1.0, 1.0))
        return spread, slope

    if any(not math.isfinite(r / s) or not math.isfinite((r / s) / s / s)
           for r, s in pairs):
        return result("systematic_solution_unresolved", "numeric_range")

    def sign_at(sigma):
        (low, high), _ = bounds(sigma, sigma)
        return int(low > 0) - int(high < 0)

    def isolate(low, high, left):
        # Keep certified opposite-sign endpoints throughout. If roundoff
        # obscures the midpoint sign, try the two quarter points as well.
        for _ in range(max_iter):
            if high - low <= resolution:
                return (low, high) if abs(objective((low + high) / 2)) <= tolerance else None
            mid = (low + high) / 2
            samples = (mid, (low + mid) / 2, (mid + high) / 2)
            narrowed = False
            for point in samples:
                if low < point < high and (sign := sign_at(point)):
                    if sign == left:
                        low = point
                    else:
                        high = point
                    narrowed = True
                    break
            if not narrowed:
                return None
        return None

    unresolved = False
    pending = [(0.0, upper)]
    for _ in range(max_iter * 32):
        if not pending:
            break
        low, high = pending.pop()
        try:
            (obj_low, obj_high), (slope_low, slope_high) = bounds(low, high)
            if obj_low > 0 or obj_high < 0:
                continue
            if slope_high < 0 or slope_low > 0:
                left, right = sign_at(low), sign_at(high)
                if left and right:
                    if left != right:
                        bracket = isolate(low, high, left)
                        if bracket is None:
                            unresolved = True
                        else:
                            brackets.add(bracket)
                    if len(brackets) >= 2:
                        return result("ambiguous_systematic_solution", "multiple_roots")
                    continue
                # A computed boundary equality alone cannot establish
                # uniqueness. This interval already has a strict derivative
                # sign and all other intervals still require classification.
                if low == 0 and not left and objective(low) == 0:
                    brackets.add((low, low))
                    continue
                if high == upper and not right and objective(high) == 0:
                    brackets.add((high, high))
                    continue
        except (ArithmeticError, ValueError):
            return result("systematic_solution_unresolved", "numeric_range")
        if high - low <= resolution:
            unresolved = True
        else:
            mid = (low + high) / 2
            pending.extend(((mid, high), (low, mid)))
    if len(brackets) >= 2:
        return result("ambiguous_systematic_solution", "multiple_roots")
    if pending or unresolved:
        return result("systematic_solution_unresolved", "incomplete_isolation")
    if brackets:
        low, high = next(iter(brackets))
        return result("none", "unique_root", (low + high) / 2)
    return result("no_admissible_systematic_solution", "excluded")


def output_decl(contract, name):
    """Return the declared output block for ``name`` (or None)."""
    for output in contract["outputs"]:
        if output["name"] == name:
            return output
    return None


def evaluate_case(contract, case, scenarios):
    """Compute every declared output for one synthetic case record.

    Guard precedence follows contract.guard_precedence: population guards
    first, then point-domain guards, then scale/uncertainty guards, then
    arithmetic. A zero residual never bypasses an earlier guard. Population
    membership and output gating read the contract's declared predicates and
    ``population_gate``/``guards`` fields, so a scratch-copy mutation of those
    declarations changes behaviour and is caught by the fixtures (P2R-06a
    A1.2: the evaluator may not ignore the declared predicate).
    """
    constants = {c["name"]: c["value"] for c in contract["declared_constants"]}
    record = case["record"]
    scenario = scenarios[case["scenario"]]
    machines = contract["state_machines"]
    # AI NOTE: delta outputs are evaluated through the contract's own declared
    # formulas, so a mutated scratch formula yields mutated values that the
    # fixtures catch; the canonical-identity guard is a separate structural
    # check and does not mask value mismatches.
    declared_formulas = {o["name"]: o["formula"] for o in contract["outputs"] if o.get("formula")}
    outputs = {}
    states = {}

    def run_machine(name, output_state, output_reason):
        machine = machines[name]
        precondition = machine.get("precondition")
        if precondition and not precondition_ok(precondition, states):
            state, reason = "invalid_or_unsupported", "parent_state_not_permitted"
        else:
            state, reason = evaluate_rule(machine, record, constants, states)
        states[name] = state
        states[output_state] = state
        outputs[output_state] = state
        if output_reason:
            outputs[output_reason] = reason
        return state, reason

    def eval_formula(text):
        try:
            return eval_node(parse_expression(text), record_resolver(record, constants, states))
        except ExpressionError:
            return None

    def systematic_component(key):
        value = scenario.get(key)
        return value if finite_number(value) and value >= 0 else None

    def population_gate_ok(output_name):
        decl = output_decl(contract, output_name) or {}
        gate = decl.get("population_gate")
        if gate is None:
            return True, "none"
        member = evaluate_population(contract, gate, record, constants, states)
        return member, ("none" if member else "not_in_population")

    def guard_list(output_name):
        decl = output_decl(contract, output_name) or {}
        return decl.get("guards") or []

    # --- mass path -------------------------------------------------------
    run_machine("mass_point", "mass_point_state", "mass_point_reason")
    outputs["selection_type0"] = bool(
        eval_node(parse_expression("lephare.type == 0"), record_resolver(record, constants, states))
    )
    outputs["delta_mass_dex"] = (
        eval_formula(declared_formulas["delta_mass_dex"])
        if outputs["mass_point_state"] == "point_valid"
        else None
    )
    outputs["pop_mass"] = evaluate_population(contract, "POP-MASS", record, constants, states)
    outputs["pop_mass_reason"] = "none" if outputs["pop_mass"] else "not_in_population"

    requested_cell = None
    if scenario["model_kind"] == "S0-constant":
        # AI NOTE: S0 scenarios declare only the per-timescale SFR constants;
        # mass-center outputs stay absent rather than being fabricated.
        expected_delta, support = None, None
    else:
        expected_delta, support, requested_cell = evaluate_center(scenario, record, contract)
    outputs["expected_delta_mass_dex"] = (
        expected_delta if outputs["pop_mass"] else None
    )
    outputs["center_support"] = support if outputs["pop_mass"] else None
    outputs["center_requested_cell"] = requested_cell if outputs["pop_mass"] else None
    member_mass, mass_reason = population_gate_ok("residual_mass_dex")
    outputs["residual_mass_dex"] = (
        outputs["delta_mass_dex"] - expected_delta
        if member_mass
        and outputs["delta_mass_dex"] is not None
        and expected_delta is not None
        else None
    )

    scale_state, scale_reason = run_machine("mass_scale", "mass_scale_state", "mass_scale_reason")
    score_guards = guard_list("score_mass")
    mass_policy = contract["scales"]["mass_scale"]["width_selection"]["policy"]
    scale_ok_for_components = (
        scale_state == "point_valid" or "scale_state" not in score_guards
    )
    if scale_ok_for_components and outputs["mass_point_state"] == "point_valid":
        outputs["sigma_mass_lp_lo_dex"] = eval_formula("lephare.mass_med - lephare.mass_l68")
        outputs["sigma_mass_lp_hi_dex"] = eval_formula("lephare.mass_u68 - lephare.mass_med")
        outputs["sigma_mass_cig_dex"] = eval_formula("(cigale.mass_err / cigale.mass) / ln10")
    else:
        outputs["sigma_mass_lp_lo_dex"] = None
        outputs["sigma_mass_lp_hi_dex"] = None
        outputs["sigma_mass_cig_dex"] = None
    outputs["sigma_sys_mass_dex"] = systematic_component("sigma_sys_mass_dex")
    score_member, _ = population_gate_ok("score_mass")
    if not score_member:
        outputs["score_mass"], outputs["score_mass_state"] = None, "not_in_population"
        outputs["score_mass_reason"] = mass_reason
    elif (
        "scale_state" in score_guards
        and scale_state != "point_valid"
    ):
        outputs["score_mass"], outputs["score_mass_reason"] = None, scale_reason
        outputs["score_mass_state"] = scale_state
    elif outputs["mass_point_state"] != "point_valid":
        outputs["score_mass"], outputs["score_mass_reason"] = None, outputs["mass_point_reason"]
        outputs["score_mass_state"] = outputs["mass_point_state"]
    elif outputs["residual_mass_dex"] is None:
        outputs["score_mass"], outputs["score_mass_state"] = None, "unsupported_scale"
        outputs["score_mass_reason"] = "center_or_delta_unavailable"
    else:
        score_value, score_state, score_reason = evaluate_directional_score(
            outputs["residual_mass_dex"],
            outputs["delta_mass_dex"],
            outputs["sigma_mass_lp_lo_dex"],
            outputs["sigma_mass_lp_hi_dex"],
            outputs["sigma_mass_cig_dex"],
            scenario.get("sigma_sys_mass_dex"),
            score_guards,
            mass_policy,
        )
        outputs["score_mass"] = score_value
        outputs["score_mass_state"] = score_state
        outputs["score_mass_reason"] = score_reason

    # --- SFR paths (T in {inst, 100}; independent of POP-MASS) -----------
    for machine, state_name, reason_name, delta_name in [
        ("sfr_inst_point", "sfr_inst_state", "sfr_inst_reason", "delta_sfr_inst_dex"),
        ("sfr_100_point", "sfr_100_state", "sfr_100_reason", "delta_sfr_100_dex"),
    ]:
        state, _ = run_machine(machine, state_name, reason_name)
        outputs[delta_name] = (
            eval_formula(declared_formulas[delta_name]) if state == "point_comparable" else None
        )
    outputs["pop_sfr_inst"] = evaluate_population(contract, "POP-SFR-INST", record, constants, states)
    outputs["pop_sfr_inst_reason"] = "none" if outputs["pop_sfr_inst"] else "not_in_population"
    outputs["pop_sfr_100"] = evaluate_population(contract, "POP-SFR-100", record, constants, states)
    outputs["pop_sfr_100_reason"] = "none" if outputs["pop_sfr_100"] else "not_in_population"
    outputs["timescale_caveat_lephare"] = True

    s0 = scenarios.get("SYNTH-S0", scenario)
    outputs["expected_delta_sfr_inst_dex"] = (
        s0.get("constant_value_inst") if outputs["pop_sfr_inst"] else None
    )
    outputs["expected_delta_sfr_100_dex"] = (
        s0.get("constant_value_100") if outputs["pop_sfr_100"] else None
    )
    for suffix, delta_name, residual_name, expected_key, pop_flag in [
        ("inst", "delta_sfr_inst_dex", "residual_sfr_inst_dex", "constant_value_inst", "pop_sfr_inst"),
        ("100", "delta_sfr_100_dex", "residual_sfr_100_dex", "constant_value_100", "pop_sfr_100"),
    ]:
        member = outputs[pop_flag]
        outputs[residual_name] = (
            outputs[delta_name] - s0[expected_key]
            if member and outputs[delta_name] is not None and s0.get(expected_key) is not None
            else None
        )
    sfr_quantiles = [record.get(f"lephare.sfr_{field}") for field in ("l68", "med", "u68")]
    outputs["sigma_sfr_lp_lo_dex"] = outputs["sigma_sfr_lp_hi_dex"] = None
    if all(map(finite_number, sfr_quantiles)) and sfr_quantiles == sorted(sfr_quantiles):
        low, middle, high = sfr_quantiles
        outputs["sigma_sfr_lp_lo_dex"] = middle - low
        outputs["sigma_sfr_lp_hi_dex"] = high - middle
    sfr_policy = contract["scales"]["sfr_scale"]["width_selection"]["policy"]

    for suffix, point_state, scale_machine, cig_sigma, sys_sigma, cig_formula, delta_name in [
        ("inst", "sfr_inst_state", "sfr_inst_scale", "sigma_sfr_cig_inst_dex",
         "sigma_sys_sfr_inst_dex", "(cigale.sfr_inst_err / cigale.sfr_inst) / ln10", "delta_sfr_inst_dex"),
        ("100", "sfr_100_state", "sfr_100_scale", "sigma_sfr_cig_100_dex",
         "sigma_sys_sfr_100_dex", "(cigale.sfr_100myr_err / cigale.sfr_100myr) / ln10", "delta_sfr_100_dex"),
    ]:
        scale_state, scale_reason = run_machine(
            scale_machine, f"sfr_{suffix}_scale_state", f"sfr_{suffix}_scale_reason"
        )
        outputs[cig_sigma] = (
            eval_formula(cig_formula) if outputs[point_state] == "point_comparable" else None
        )
        outputs[sys_sigma] = systematic_component(sys_sigma)
        score_name = f"score_sfr_{suffix}"
        residual_name = f"residual_sfr_{suffix}_dex"
        score_guards = guard_list(score_name)
        member = outputs[f"pop_sfr_{suffix}"]
        if not member:
            outputs[score_name] = None
            outputs[f"{score_name}_state"] = "not_in_population"
            outputs[f"{score_name}_reason"] = "not_in_population"
        elif "scale_state" in score_guards and scale_state != "point_valid":
            outputs[score_name] = None
            outputs[f"{score_name}_state"] = scale_state
            outputs[f"{score_name}_reason"] = scale_reason
        elif outputs[point_state] != "point_comparable":
            outputs[score_name] = None
            outputs[f"{score_name}_state"] = outputs[point_state]
            outputs[f"{score_name}_reason"] = outputs[f"sfr_{suffix}_reason"]
        elif outputs[residual_name] is None:
            outputs[score_name] = None
            outputs[f"{score_name}_state"] = "unsupported_scale"
            outputs[f"{score_name}_reason"] = "scale_component_unavailable"
        else:
            score_value, score_state, score_reason = evaluate_directional_score(
                outputs[residual_name],
                outputs[delta_name],
                outputs["sigma_sfr_lp_lo_dex"],
                outputs["sigma_sfr_lp_hi_dex"],
                outputs[cig_sigma],
                scenario.get(sys_sigma),
                score_guards,
                sfr_policy,
            )
            outputs[score_name] = score_value
            outputs[f"{score_name}_state"] = score_state
            outputs[f"{score_name}_reason"] = score_reason

    for machine, state_name, reason_name, delta_name in [
        ("ssfr_inst_view", "ssfr_inst_state", "ssfr_inst_reason", "delta_ssfr_inst_dex"),
        ("ssfr_100_view", "ssfr_100_state", "ssfr_100_reason", "delta_ssfr_100_dex"),
    ]:
        state, _ = run_machine(machine, state_name, reason_name)
        outputs[delta_name] = (
            eval_formula(declared_formulas[delta_name]) if state == "point_valid" else None
        )
    outputs["pop_ssfr_inst"] = bool(outputs["selection_type0"] and outputs["ssfr_inst_state"] == "point_valid")
    outputs["pop_ssfr_100"] = bool(outputs["selection_type0"] and outputs["ssfr_100_state"] == "point_valid")
    outputs["not_independent_of_mass_and_sfr"] = True

    run_machine("ctx_lp_ssfr_point", "ctx_lp_ssfr_point_state", "ctx_lp_ssfr_point_reason")
    ctx_decl = output_decl(contract, "ctx_lp_ssfr_nonadditivity_dex") or {}
    outputs["ctx_lp_ssfr_nonadditivity_dex"] = (
        eval_formula(ctx_decl.get("formula", "lephare.ssfr_med - (lephare.sfr_med - lephare.mass_med)"))
        if outputs["ctx_lp_ssfr_point_state"] == "point_valid"
        else None
    )

    # Frozen covariance and correlation models are resolved independently on
    # the same bin grid. Neither scoring path adds the evaluation row to a fit.
    joint_models = scenario.get("_joint_models") or {}
    components = {
        "mass": (outputs["mass_scale_state"], outputs["mass_scale_reason"],
                 outputs["delta_mass_dex"], outputs["sigma_mass_lp_lo_dex"],
                 outputs["sigma_mass_lp_hi_dex"], outputs["sigma_mass_cig_dex"],
                 scenario.get("sigma_sys_mass_dex"), mass_policy),
    }
    for suffix in ("inst", "100"):
        components[suffix] = (
            outputs[f"sfr_{suffix}_scale_state"], outputs[f"sfr_{suffix}_scale_reason"],
            outputs[f"delta_sfr_{suffix}_dex"], outputs["sigma_sfr_lp_lo_dex"],
            outputs["sigma_sfr_lp_hi_dex"], outputs[f"sigma_sfr_cig_{suffix}_dex"],
            scenario.get(f"sigma_sys_sfr_{suffix}_dex"), sfr_policy,
        )

    def joint_component(residual, component):
        state, reason, delta, lo, hi, cig, systematic, policy = components[component]
        if state != "point_valid":
            return None, state, reason
        return evaluate_directional_score(
            residual, delta, lo, hi, cig, systematic,
            ("directional_width", "combined_scale_guard"), policy,
        )

    for suffix in ("inst", "100"):
        pair = (outputs["residual_mass_dex"], outputs[f"residual_sfr_{suffix}_dex"])
        for standardized in (False, True):
            if standardized:
                output_name = f"score_joint_{suffix}"
                prefix = output_name
                inferred_surface = "correlation"
            else:
                output_name = f"joint_residual_distance_{suffix}"
                prefix = f"joint_{suffix}"
                inferred_surface = "covariance"
            declaration = output_decl(contract, output_name) or {}
            requires = declaration.get("requires_timescales", ["mass", suffix])
            member = outputs["pop_mass"] and all(
                outputs[f"pop_sfr_{t}"] for t in requires if t != "mass"
            )
            surface = declaration.get("matrix_source", inferred_surface)
            model = joint_models.get(suffix, {}).get(surface)
            vector, value = pair, None
            fit, fallback, requested = None, None, None
            if not member:
                state, reason = "not_in_population", "not_in_population"
            elif not all(map(finite_number, pair)):
                state, reason = "unsupported", "residual_unavailable"
            else:
                state, reason = "point_valid", "none"
                if standardized:
                    zn, state, reason = joint_component(pair[0], "mass")
                    if state == "point_valid":
                        zs, state, reason = joint_component(pair[1], suffix)
                        vector = (zn, zs)
                fit, fallback, requested = select_joint_fit(model, record)
                if state == "point_valid":
                    if fit is None:
                        state, reason = "unsupported", f"{surface}_model_absent"
                    elif fit["state"] != "ok":
                        state, reason = "unsupported", fit["reason"]
                    else:
                        matrix = fit["R" if surface == "correlation" else "C"]
                        value = mahalanobis(vector, matrix)
                        if value is None:
                            state, reason = "unsupported", f"singular_{surface}"
            outputs[output_name] = value
            outputs[f"{prefix}_state"] = state
            outputs[f"{prefix}_reason"] = reason
            outputs[f"{prefix}_requested_cell"] = requested
            outputs[f"{prefix}_support_count"] = fit.get("n") if fit else None
            outputs[f"{prefix}_fallback"] = fallback
            outputs[f"{prefix}_model_id"] = model.get("model_id") if model else None
            for key in ("rho_raw", "rho_effective", "regularized"):
                outputs[f"{prefix}_{key}"] = fit.get(key) if fit else None
    # AI NOTE: the sSFR score is unsupported by declared evidence (unknown
    # mass-SFR error correlation); it stays NULL rather than assuming
    # independence, per the contract's unsupported_correlated_errors state.
    outputs["score_ssfr_inst"] = None
    outputs["score_ssfr_100"] = None

    for output in contract["outputs"]:
        if output.get("kind") == "context_passthrough" and "source" in output:
            outputs[output["name"]] = record.get(output["source"])
    return outputs


def evaluate_rule(machine, record, constants, states=None):
    """Apply a state machine's ordered rules; the first match supplies state and reason."""
    for rule in machine["rules"]:
        predicate = str(rule.get("when", "true"))
        if predicate == "true":
            return rule["state"], rule.get("reason", "none")
        if predicate == "false":
            continue
        try:
            value = eval_node(parse_expression(predicate), record_resolver(record, constants, states))
        except ExpressionError:
            value = False
        if value:
            return rule["state"], rule.get("reason", "none")
    return None, "no_rule_matched"


def precondition_ok(text, states):
    """Evaluate a machine precondition of the form 'X == y AND ...' against computed states."""
    for clause in re.split(r"\s+AND\s+", str(text)):
        match = re.fullmatch(r"\s*([A-Za-z0-9_]+)\s*==\s*([A-Za-z0-9_]+)\s*", clause)
        if not match:
            return False
        name, expected = match.groups()
        if states.get(name) != expected:
            return False
    return True


def evaluate_center(scenario, record, contract=None):
    """Evaluate a synthetic center scenario; returns (expected_delta, support, requested).

    Declared C1 scenarios carry synthetic support counts; when the contract
    declares ``support_enforcement: center_min_cell_support`` the counts
    drive the cell/z_fallback/global_fallback hierarchy (A1.5). Scenarios
    of kind C1-fitted resolve through a model built from synthetic rows by
    ``build_center_from_rows`` under the same hierarchy.
    """
    kind = scenario["model_kind"]
    if kind == "C0-constant":
        return scenario["constant_value"], "global_fallback", None
    if kind == "S0-constant":
        raise ExpressionError("S0 scenarios are read per-timescale, not through this path")
    if kind in ("C1-conditional-binned-median", "C1-fitted"):
        z = record.get("lephare.zpdf_med")
        mag = record.get("photometry_primary.mag_auto_f444w")
        enforce = False
        min_support = 0
        if contract is not None:
            c1 = contract["centers"]["mass_center"]["comparison_set"][1]
            enforce = c1.get("support_enforcement") == "center_min_cell_support"
            min_support = int(
                {c["name"]: c["value"] for c in contract["declared_constants"]}[
                    "center_min_cell_support"
                ]
            )
        if kind == "C1-fitted":
            model = scenario["_built_model"]
            if model.get("state") != "ok":
                return None, "unsupported", None
            return resolve_center_model(model, z, mag, min_support)
        if z is None or mag is None:
            return scenario["global_constant"], "out_of_hull", None
        z_edges, mag_edges = scenario["z_bin_edges"], scenario["mag_bin_edges"]

        zi, mi = _bin_index(z, z_edges), _bin_index(mag, mag_edges)
        if zi is None or mi is None:
            return scenario["global_constant"], "out_of_hull", None
        requested = f"{zi}|{mi}"
        cell = scenario["cell_values"].get(requested)
        count = scenario.get("support_counts", {}).get(requested, 0)
        if cell is not None and ((enforce and count >= min_support) or not enforce):
            return cell, "cell", requested
        z_only = scenario["z_only_values"].get(str(zi))
        zc = scenario.get("z_only_support_counts", {}).get(str(zi), 0)
        if z_only is not None and ((enforce and zc >= min_support) or not enforce):
            return z_only, "z_fallback", requested
        return scenario["global_constant"], "global_fallback", requested
    raise ExpressionError(f"unknown scenario kind {kind!r}")


def compare_expected(case, outputs):
    """Compare a case's expected values against computed outputs."""
    mismatches = []
    for key, expected in case["expect"].items():
        observed = outputs.get(key)
        if isinstance(expected, bool) or isinstance(observed, bool):
            if bool(expected) != bool(observed):
                mismatches.append(key)
        elif expected is None:
            if observed is not None:
                mismatches.append(key)
        elif isinstance(expected, (int, float)):
            if not isinstance(observed, (int, float)) or abs(observed - expected) > NUMERIC_TOLERANCE * max(
                1.0, abs(expected)
            ):
                mismatches.append(key)
        elif observed != expected:
            mismatches.append(key)
    return mismatches


def _median(values):
    """Deterministic median: even counts average the two middle order statistics."""
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    return ordered[mid] if n % 2 else (ordered[mid - 1] + ordered[mid]) / 2.0


def _quantile(sorted_values, q):
    """Deterministic linear-interpolation quantile on pre-sorted values."""
    import math

    n = len(sorted_values)
    if n == 1:
        return sorted_values[0]
    h = (n - 1) * q
    lo = math.floor(h)
    hi = min(lo + 1, n - 1)
    frac = h - lo
    return sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo])


def _collapse_edges(edges):
    """Drop duplicate/non-increasing edges; record effective bins via length."""
    collapsed = []
    for edge in edges:
        if not collapsed or edge > collapsed[-1]:
            collapsed.append(edge)
    return collapsed


def _bin_index(value, edges):
    """Left-closed/right-open bin lookup; the final endpoint is included."""
    for index in range(len(edges) - 1):
        if edges[index] <= value < edges[index + 1]:
            return index
    if value == edges[-1]:
        return len(edges) - 2
    return None


def partition_guard(rows, assignment_rows):
    """Shared partition/duplicate guards for every synthetic fitter (A1.5/A1.6).

    Every fitted row needs an explicit, valid ``development`` assignment;
    missing assignments reject as unassigned_partition, unknown labels,
    conflicting assignments and duplicate training IDs reject, and any
    validation/holdout ID in the request rejects.
    """
    reasons = []
    assignment = {}
    if assignment_rows is None:
        reasons.append("missing partition assignment map")
    for entry in assignment_rows or []:
        cid = entry["catalog_id"]
        if cid in assignment:
            if assignment[cid] != entry["split"]:
                reasons.append(f"catalog_id {cid} appears in two partitions")
            else:
                reasons.append(f"duplicate partition assignment for catalog_id {cid}")
        assignment[cid] = entry["split"]
    for cid, split in sorted(assignment.items()):
        if split not in ("development", "validation", "holdout"):
            reasons.append(f"unknown partition label {split} for catalog_id {cid}")
    seen = set()
    for row in rows:
        cid = row["catalog_id"]
        if cid in seen:
            reasons.append(f"duplicate training rows for catalog_id {cid}")
        seen.add(cid)
    for cid in sorted(seen):
        if cid not in assignment:
            reasons.append(f"unassigned_partition catalog_id {cid}")
        elif assignment[cid] in ("validation", "holdout"):
            reasons.append(f"validation or holdout catalog_id {cid} in fit request")
    return reasons


def build_center_from_rows(construction, contract, force_no_edge=False):
    """Pure synthetic construction of a C1 center model (A1.5).

    Builds quantile edges (plus the forced high-redshift edge when strictly
    inside the development support), cell medians, z-only medians, global
    constant, and unique-source support counts from synthetic fixture rows
    only. Reads declared contract parameters (z/mag bin counts, forced
    edge, min support) rather than hardcoded mirrors; has no database
    path. Returns (model, guard_reasons).
    """
    import math

    constants = {c["name"]: c["value"] for c in contract["declared_constants"]}
    c1 = contract["centers"]["mass_center"]["comparison_set"][1]
    z_bins = int(c1["z_quantile_bins"])
    mag_bins = int(c1["mag_quantile_bins"])
    forced = constants.get("forced_highz_edge")
    if force_no_edge:
        forced = None

    rows = expand_construction_rows(construction)
    guard_reasons = partition_guard(rows, construction.get("partition_assignment"))
    if guard_reasons:
        return {"state": "invalid", "reason": "partition_guard_failed"}, guard_reasons
    if not rows:
        return {"state": "invalid", "reason": "empty_training_rows"}, guard_reasons

    points = []
    for row in rows:
        z = row.get("lephare.zpdf_med")
        mag = row.get("photometry_primary.mag_auto_f444w")
        if z is None or mag is None or not math.isfinite(z) or not math.isfinite(mag):
            return {"state": "invalid", "reason": "nonfinite_or_missing_covariate"}, guard_reasons
        points.append((z, mag, row["delta_mass_dex"], row["catalog_id"]))

    zs = sorted(p[0] for p in points)
    mags = sorted(p[1] for p in points)
    z_edges = _collapse_edges([_quantile(zs, k / z_bins) for k in range(z_bins + 1)])
    mag_edges = _collapse_edges([_quantile(mags, k / mag_bins) for k in range(mag_bins + 1)])
    forced_inserted = False
    if forced is not None and zs[0] < forced < zs[-1]:
        z_edges = _collapse_edges(sorted(z_edges + [float(forced)]))
        forced_inserted = True

    cells, z_only = {}, {}
    for z, mag, delta, cid in points:
        zi = _bin_index(z, z_edges)
        mi = _bin_index(mag, mag_edges)
        if zi is None or mi is None:
            return {"state": "invalid", "reason": "covariate_outside_support"}, guard_reasons
        cells.setdefault(f"{zi}|{mi}", {}).setdefault(cid, delta)
        z_only.setdefault(str(zi), {}).setdefault(cid, delta)

    model = {
        "state": "ok",
        "z_bin_edges": z_edges,
        "mag_bin_edges": mag_edges,
        "effective_z_bins": len(z_edges) - 1,
        "effective_mag_bins": len(mag_edges) - 1,
        "forced_edge_inserted": forced_inserted,
        "cell_values": {key: _median(list(members.values())) for key, members in cells.items()},
        "support_counts": {key: len(members) for key, members in cells.items()},
        "z_only_values": {key: _median(list(members.values())) for key, members in z_only.items()},
        "z_only_support_counts": {key: len(members) for key, members in z_only.items()},
        "global_constant": _median([p[2] for p in points]),
        "n_rows": len(points),
    }
    return model, guard_reasons


def expand_construction_rows(construction):
    """Expand the declared deterministic row blocks into concrete rows."""
    rule = construction.get("delta_rule", {})
    base_id = int(construction.get("base_catalog_id", 950000))
    rows = []
    next_id = base_id
    for block in construction["row_blocks"]:
        repeat = int(block.get("repeat", 1))
        z = block["lephare.zpdf_med"]
        mag = block["photometry_primary.mag_auto_f444w"]
        slope = rule.get("slope_below", 0.0) if z < rule.get("z_boundary", 5.5) else rule.get(
            "slope_above", 0.0
        )
        delta = rule.get("intercept", 0.0) + slope * (mag - rule.get("pivot_mag", 24.0))
        for _ in range(repeat):
            rows.append({
                "catalog_id": block.get("catalog_id", next_id),
                "lephare.zpdf_med": z,
                "photometry_primary.mag_auto_f444w": mag,
                "delta_mass_dex": delta,
            })
            next_id += 1
    return rows


def resolve_center_model(model, z, mag, min_support):
    """Resolve a fitted center model with the support hierarchy (A1.5)."""
    if z is None or mag is None:
        return model["global_constant"], "out_of_hull", None
    zi = _bin_index(z, model["z_bin_edges"])
    mi = _bin_index(mag, model["mag_bin_edges"])
    if zi is None or mi is None:
        return model["global_constant"], "out_of_hull", None
    requested = f"{zi}|{mi}"
    count = model["support_counts"].get(requested, 0)
    if count >= min_support:
        return model["cell_values"][requested], "cell", requested
    zc = model["z_only_support_counts"].get(str(zi), 0)
    if zc >= min_support:
        return model["z_only_values"][str(zi)], "z_fallback", requested
    return model["global_constant"], "global_fallback", requested


def run_binning_demonstrations(fixtures, contract, built_models):
    """Slope-reversal demonstration: with vs without the forced edge (A1.5)."""
    import math

    results = []
    failures = []
    for demo in fixtures.get("binning_demonstrations", []):
        construction = synthetic_fit_request(
            fixtures["center_constructions"][demo["construction"]], expand_construction_rows,
        )
        model_with = built_models[demo["construction"]]
        if model_with["state"] != "ok":
            failures.append(f"binning_demonstration:{demo['id']}:invalid_center")
            continue
        model_without, _ = build_center_from_rows(construction, contract, force_no_edge=True)
        tolerance = float(demo["tolerance"])
        with_residuals, without_residuals = [], []
        for probe in demo["probes"]:
            min_support = int(
                {c["name"]: c["value"] for c in contract["declared_constants"]}[
                    "center_min_cell_support"
                ]
            )
            value_with, support_with, _ = resolve_center_model(
                model_with, probe["lephare.zpdf_med"], probe["photometry_primary.mag_auto_f444w"], min_support
            )
            value_without, _, _ = resolve_center_model(
                model_without, probe["lephare.zpdf_med"], probe["photometry_primary.mag_auto_f444w"], min_support
            )
            with_residuals.append(abs(probe["delta_mass_dex"] - value_with))
            without_residuals.append(abs(probe["delta_mass_dex"] - value_without))
        max_with = max(with_residuals)
        min_without = min(without_residuals)
        ok = max_with <= tolerance and min_without > tolerance
        if not ok:
            failures.append(f"binning_demonstration:{demo['id']}")
        results.append({
            "id": demo["id"], "tolerance": tolerance,
            "max_abs_residual_with_edge": max_with,
            "min_abs_residual_without_edge": min_without,
            "adequate_support_declared": demo.get("adequate_support_declared"),
            "pass": ok,
        })
    return failures, results


def mahalanobis(residual, matrix):
    """Compute sqrt(r^T M^-1 r) without forming an absolute-scale determinant."""
    (xx, xy), (yx, yy) = matrix
    if not all(map(finite_number, (xx, xy, yx, yy, *residual))) or xx <= 0 or yy <= 0 or xy != yx:
        return None
    sx, sy = math.sqrt(xx), math.sqrt(yy)
    rho = (xy / max(sx, sy)) / min(sx, sy)
    if abs(rho) >= 1:
        return None
    x, y = residual[0] / sx, residual[1] / sy
    score = math.hypot(x, (y - rho * x) / math.sqrt((1 - rho) * (1 + rho)))
    return score if math.isfinite(score) else None


def winsorized_covariance(pairs, constants, *, correlation_only=False):
    """The one declared robust covariance/correlation estimator (A1.7).

    Complete procedure (winsorized-median-covariance-v1): componentwise
    median centering; marginal scale MAD_k = 1.4826 * median(|x_k - m_k|);
    standardize, winsorize at joint_winsor_c; S_w = sample covariance
    (n-1 denominator) of the winsorized standardized vectors; correlation
    R from S_w normalized to unit diagonal with the off-diagonal clamped
    to +-joint_rho_clamp; C = diag(d) R diag(d) with d_k = MAD_k * sqrt(S_w[kk]).
    Covariance centering is the componentwise median for spread estimation
    ONLY; the distance formula keeps the fixed residual origin and no
    second conditional mean enters it. No iteration, no seed; medians
    average the two middle order statistics for even counts.
    """
    import math

    winsor_c = float(constants.get("joint_winsor_c", 3.0))
    rho_clamp = float(constants.get("joint_rho_clamp", 0.95))
    min_rows = int(constants.get("joint_min_covariance_rows", 10))

    if len(pairs) < min_rows:
        return {"state": "unsupported", "reason": "insufficient_covariance_support", "n": len(pairs)}
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    if not all(math.isfinite(v) for v in xs + ys):
        return {"state": "unsupported", "reason": "nonfinite_covariance_input", "n": len(pairs)}
    mx, my = _median(xs), _median(ys)
    mad_x = 1.4826 * _median([abs(x - mx) for x in xs])
    mad_y = 1.4826 * _median([abs(y - my) for y in ys])
    if not all(map(finite_number, (mad_x, mad_y))):
        return {"state": "unsupported", "reason": "nonfinite_covariance_input", "n": len(pairs)}
    if mad_x <= 0 or mad_y <= 0:
        return {"state": "unsupported", "reason": "zero_marginal_spread", "n": len(pairs)}

    def clip(v):
        return max(-winsor_c, min(winsor_c, v))

    wx = [clip((x - mx) / mad_x) for x in xs]
    wy = [clip((y - my) / mad_y) for y in ys]
    n = len(pairs)
    mean_x, mean_y = sum(wx) / n, sum(wy) / n
    sxx = sum((v - mean_x) ** 2 for v in wx) / (n - 1)
    syy = sum((v - mean_y) ** 2 for v in wy) / (n - 1)
    sxy = sum((a - mean_x) * (b - mean_y) for a, b in zip(wx, wy)) / (n - 1)
    if sxx <= 0 or syy <= 0:
        return {"state": "unsupported", "reason": "zero_marginal_spread", "n": n}
    rho_raw = sxy / math.sqrt(sxx * syy)
    if not math.isfinite(rho_raw):
        return {"state": "unsupported", "reason": "nonfinite_covariance_input", "n": n}
    rho_eff = math.copysign(min(abs(rho_raw), rho_clamp), rho_raw)
    estimate = {
        "state": "ok",
        "reason": "none",
        "n": n,
        "rho_raw": rho_raw,
        "rho_effective": rho_eff,
        "regularized": rho_eff != rho_raw,
        "R": [[1.0, rho_eff], [rho_eff, 1.0]],
        "covariance_center": [mx, my],
    }
    if correlation_only:
        return estimate
    s0, s1 = mad_x * math.sqrt(sxx), mad_y * math.sqrt(syy)
    variances = (s0 * s0, s1 * s1)
    cross = rho_eff * s0 * s1
    if not all(map(finite_number, (*variances, cross))) or min(variances) <= 0:
        return {"state": "unsupported", "reason": "covariance_numeric_range", "n": n}
    estimate.update(C=[[variances[0], cross], [cross, variances[1]]], marginal_scales=[s0, s1])
    return estimate


def expand_joint_rows(spec):
    """Expand declared deterministic joint-fit row blocks into concrete rows."""
    base_id = int(spec.get("base_catalog_id", 980000))
    rows = []
    next_id = base_id
    for block in spec["row_blocks"]:
        repeat = int(block.get("repeat", 1))
        for _ in range(repeat):
            rows.append({
                "catalog_id": block.get("catalog_id", next_id),
                "lephare.zpdf_med": block["lephare.zpdf_med"],
                "photometry_primary.mag_auto_f444w": block["photometry_primary.mag_auto_f444w"],
                "residual_mass_dex": block["residual_mass_dex"],
                "residual_sfr_T_dex": block["residual_sfr_T_dex"],
                "scale_components": block.get("scale_components", spec.get("scale_components")),
            })
            next_id += 1
    return rows


def synthetic_development_assignments(rows):
    """Materialize fixture-declared development assignments before a fit."""
    return [{"catalog_id": row["catalog_id"], "split": "development"} for row in rows]


def synthetic_fit_request(specification, expand):
    request = dict(specification)
    if request.get("synthetic_development") is True and "partition_assignment" not in request:
        request["partition_assignment"] = synthetic_development_assignments(expand(request))
    return request


def fit_systematic_floor(rows, assignments, constants):
    """Guard the data-to-scale request before passing values to the pure solver."""
    reasons = partition_guard(rows, assignments)
    if reasons:
        return {"state": "invalid", "value": None, "reason": "partition_guard_failed",
                "guard_reasons": reasons}
    return solve_sigma_sys(
        [row["residual"] for row in rows], [row["base_scale"] for row in rows], constants,
    )


_JOINT_FIT_INJECTIONS = []


def fit_covariance_model(fit_spec, grid, constants, fit_name=None, timescale=None):
    """Fit residual-unit C on explicitly assigned development residual pairs."""
    return _fit_joint_model(fit_spec, grid, constants, fit_name, timescale, "covariance", None)


def fit_correlation_model(fit_spec, grid, constants, policies, fit_name=None, timescale=None):
    """Fit R on explicitly assigned, directionally standardized development pairs."""
    return _fit_joint_model(fit_spec, grid, constants, fit_name, timescale, "correlation", policies)


def _fit_joint_model(fit_spec, grid, constants, fit_name, timescale, surface, policies):
    """Apply the shared partition guard and fixed support hierarchy before fitting."""
    min_cell = int(constants.get("joint_min_cell_support", 200))
    min_global = int(constants.get("joint_min_global_support", 200))
    rows = expand_joint_rows(fit_spec)
    assignments = fit_spec.get("partition_assignment")
    for injection in _JOINT_FIT_INJECTIONS:
        if injection.get("fit") == fit_name and injection.get("timescale") == timescale:
            injected = dict(injection["row"])
            injected["catalog_id"] = 999999
            rows.append(injected)
            assignments = [*(assignments or []), {"catalog_id": 999999, "split": injection["split"]}]
    guard_reasons = partition_guard(rows, assignments)
    if guard_reasons:
        return {"state": "invalid", "reason": "partition_guard_failed", "guard_reasons": guard_reasons}
    z_edges = grid["z_bin_edges"]
    mag_edges = grid["mag_bin_edges"]
    cells, z_only, eligible = {}, {}, []
    for row in sorted(rows, key=lambda row: row["catalog_id"]):
        pair = (row["residual_mass_dex"], row["residual_sfr_T_dex"])
        if not all(map(finite_number, pair)):
            continue
        provenance = {key: row[key] for key in (
            "catalog_id", "lephare.zpdf_med", "photometry_primary.mag_auto_f444w",
            "residual_mass_dex", "residual_sfr_T_dex",
        )}
        if surface == "correlation":
            components = row.get("scale_components") or {}
            taus = []
            for axis, residual in zip(("mass", "sfr"), pair, strict=True):
                terms = components.get(axis) or {}
                widths = (terms.get("lo"), terms.get("hi"))
                if not all(finite_number(w) and w >= 0 for w in widths):
                    taus.append(None)
                    continue
                # These are synthetic width/error terms for an eligible
                # point pair. A missing floor or component cannot supply a z.
                tau, _, _ = directional_scale(
                    residual, terms.get("delta", residual),
                    terms.get("lo"), terms.get("hi"),
                    terms.get("cigale"), terms.get("systematic"),
                    ("directional_width", "combined_scale_guard"), policies[axis],
                )
                taus.append(tau)
            if any(tau is None for tau in taus):
                continue
            pair = tuple(r / tau for r, tau in zip(pair, taus, strict=True))
            if not all(map(finite_number, pair)):
                continue
            provenance.update(scale_components=components, directional_scales=taus)
        provenance["fit_pair"] = pair
        eligible.append(provenance)
        z, mag = row["lephare.zpdf_med"], row["photometry_primary.mag_auto_f444w"]
        zi = _bin_index(z, z_edges) if finite_number(z) else None
        mi = _bin_index(mag, mag_edges) if finite_number(mag) else None
        if zi is not None:
            z_only.setdefault(str(zi), []).append(pair)
            if mi is not None:
                cells.setdefault(f"{zi}|{mi}", []).append(pair)

    def estimate(pairs, minimum, reason):
        if len(pairs) < minimum:
            return {"state": "unsupported", "reason": reason, "n": len(pairs)}
        return winsorized_covariance(pairs, constants, correlation_only=surface == "correlation")

    estimator = {name: constants.get(name, default) for name, default in {
        "joint_winsor_c": 3.0, "joint_rho_clamp": .95, "joint_min_covariance_rows": 10,
    }.items()}
    estimator.update(id="winsorized-median-covariance-v1", min_cell=min_cell,
                     min_global=min_global, directional_width_policies=policies)
    model = {
        "state": "ok",
        "surface": surface,
        "timescale": timescale,
        "partition": "development",
        "eligible_input_sha256": record_digest(eligible),
        "estimator": estimator,
        "cells": {key: estimate(members, min_cell, "insufficient_cell_support")
                  for key, members in cells.items()},
        "z_only": {key: estimate(members, min_cell, "insufficient_cell_support")
                   for key, members in z_only.items()},
        "global": estimate([row["fit_pair"] for row in eligible], min_global, "insufficient_global_support"),
        "n_rows": len(eligible),
        "n_requested": len(rows),
        "guard_reasons": guard_reasons,
        "z_bin_edges": z_edges,
        "mag_bin_edges": mag_edges,
    }
    model["model_id"] = f"{surface}:{record_digest(model)}"
    return model


def record_digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def select_joint_fit(model, record):
    """Return the supported fit or the global failure and its own support count."""
    if not model or model.get("state") != "ok":
        return None, None, None
    z, mag = record.get("lephare.zpdf_med"), record.get("photometry_primary.mag_auto_f444w")
    zi = _bin_index(z, model["z_bin_edges"]) if finite_number(z) else None
    mi = _bin_index(mag, model["mag_bin_edges"]) if finite_number(mag) else None
    requested = f"{zi}|{mi}" if zi is not None and mi is not None else None
    for label, fit in [
        ("cell", model["cells"].get(requested)),
        ("z_fallback", model["z_only"].get(str(zi))),
        ("global_fallback", model["global"]),
    ]:
        if fit and fit["state"] == "ok":
            return fit, label, requested
    return model["global"], "unsupported", requested


def check_joint_kernel_checks(fixtures):
    """Kernel checks on stated matrices and analytic pooled moments (A1.7)."""
    failures = []
    results = []
    for check in fixtures.get("joint_kernel_checks", []):
        if check["type"] == "distance":
            observed = [mahalanobis(r, check["matrix"]) for r in check["points"]]
            ok = all(
                abs(o - e) <= 1e-3 * max(1.0, abs(e))
                for o, e in zip(observed, check["expected"])
                if o is not None
            ) and all(o is not None for o in observed)
            results.append({"id": check["id"], "observed": observed,
                            "expected": check["expected"], "pass": ok})
        elif check["type"] == "pooled_correlation":
            # Analytic pooled moment from declared means, variances, weights.
            within = check["within_correlations"]
            weights = check["weights"]
            means = check["component_means"]
            variances = check["component_variances"]
            pooled_var = sum(w * v for w, v in zip(weights, variances)) + sum(
                w * (m[0] ** 2) for w, m in zip(weights, means)
            )
            pooled_cross = sum(w * rho * v for w, rho, v in zip(weights, within, variances)) + sum(
                w * (m[0] * m[1]) for w, m in zip(weights, means)
            )
            observed = pooled_cross / pooled_var
            ok = abs(observed - check["expected"]) <= 1e-12
            results.append({"id": check["id"], "observed": observed,
                            "expected": check["expected"], "pass": ok})
        else:
            continue
        if not results[-1]["pass"]:
            failures.append(f"joint_kernel:{check['id']}")
    return failures, results


def check_fit_requests(fixtures):
    """Enforce the partition-use rules on the synthetic fit requests (A1.6).

    Delegates to the shared ``partition_guard`` used by every synthetic
    fitter: every fitted row needs an explicit, valid development
    assignment; missing assignments reject as ``unassigned_partition``;
    unknown labels, conflicting assignments, duplicate training IDs, and
    validation/holdout IDs all reject.
    """
    results = []
    for request in fixtures.get("fit_requests", []):
        reasons = partition_guard(request["training_rows"], request["partition_assignment"])
        expected = request["expect"]
        ok = (not reasons) if expected == "accepted" else bool(reasons)
        if expected == "rejected" and request.get("intended_reason") and not any(
            request["intended_reason"] in r for r in reasons
        ):
            ok = False
            reasons.append(f"intended reason absent: {request['intended_reason']}")
        results.append(
            {
                "id": request["id"],
                "description": request["description"],
                "expected": expected,
                "observed": reasons or ["accepted"],
                "pass": ok,
            }
        )
    return results


# =============================================================================
# Structural contract checks and mutation controls
# =============================================================================


def run_math_counterexamples(fixtures):
    """Check the declared deterministic mathematical counterexamples (A1.4).

    MATH-1 solves the median of Y = X + Z for independent Exp(1) X, Z by
    bisection (exp(-m)(1+m) = 1/2) and verifies the median non-additivity
    2*ln2 - m against the declared expected value: a provably unimodal
    (log-concave) distribution with nonzero median non-additivity. No
    sampled data is involved; the check is analytic and deterministic.
    """
    import math

    results = []
    failures = []
    for check in fixtures.get("mathematical_counterexamples", []):
        if check["id"] != "MATH-1":
            continue
        low, high = 0.0, 5.0
        f = lambda m: math.exp(-m) * (1.0 + m) - 0.5  # noqa: E731
        for _ in range(200):
            mid = (low + high) / 2.0
            if f(mid) > 0:
                low = mid
            else:
                high = mid
        median_y = (low + high) / 2.0
        median_x = math.log(2.0)
        observed = 2.0 * median_x - median_y
        expected = check["expected_nonadditivity"]
        ok = (
            abs(observed - expected) <= 1e-9
            and median_y > median_x
            and abs(observed - check["checks"]["approx_value"]) < 1e-4
        )
        if not ok:
            failures.append(f"math_counterexample:{check['id']}")
        results.append({
            "id": check["id"], "description": check["description"],
            "expected_nonadditivity": expected, "observed_nonadditivity": observed,
            "median_y": median_y, "median_x": median_x, "pass": ok,
        })
    return failures, results


def check_algebraic_couplings(contract, outputs, case_id):
    """Numerically enforce every declared algebraic coupling (A1.4, R1).

    Each output carrying ``coupling_expr`` has that expression evaluated
    against the computed outputs; where both sides are defined the identity
    must hold to absolute tolerance 1e-12 on full-precision values. A
    declared identity that fails is a validation failure, never prose.
    """
    failures = []

    def resolver(name):
        return outputs.get(name)

    for output in contract["outputs"]:
        expression = output.get("coupling_expr")
        if not expression:
            continue
        try:
            tree = parse_expression(expression)
        except ExpressionError as exc:
            failures.append(f"coupling_unparsable:{output['name']}:{exc}")
            continue
        if not isinstance(tree, tuple) or tree[0] != "cmp" or tree[1] != "==":
            failures.append(f"coupling_malformed:{output['name']}")
            continue
        identifiers = collect_identifiers(tree, set())
        if any(outputs.get(name) is None for name in identifiers):
            continue  # checked only where both sides are defined
        try:
            left = eval_node(tree[2], resolver)
            right = eval_node(tree[3], resolver)
        except ExpressionError:
            left = right = None
        held = (
            left is not None
            and right is not None
            and (
                left == right
                or (
                    isinstance(left, (int, float))
                    and isinstance(right, (int, float))
                    and abs(left - right) <= ALGEBRAIC_COUPLING_TOLERANCE
                )
            )
        )
        if not held:
            failures.append(f"algebraic_coupling_violated:{output['name']}:{case_id}")
    return failures


def pop_mass_consistency(contract):
    """Compare the POP-MASS predicate and echo against input-contract.md (P2R-06a R3).

    The feature contract's predicate and its echo of the input contract's
    conditions must agree with the POP-MASS row actually present in
    input-contract.md section 6, so the two artefacts cannot drift apart.
    """
    failures = []
    population = next(
        (p for p in contract["populations"] if p["id"] == "POP-MASS"), None
    )
    if population is None:
        return ["pop_mass_missing"]
    predicate = population.get("predicate", "")
    echo = population.get("input_contract_echo", "")
    required_dsl = [
        "lephare.type == 0",
        "mass_point_state == point_valid",
        "is_null(cigale.mass_err) == false",
        "cigale.mass_err >= 0",
        "is_finite(cigale.mass_err)",
    ]
    for fragment in required_dsl:
        if fragment not in predicate:
            failures.append(f"pop_mass_predicate_condition_missing:{fragment}")
    if not INPUT_CONTRACT_MD.exists():
        failures.append("input_contract_absent")
        return failures
    text = INPUT_CONTRACT_MD.read_text()
    row = next(
        (line for line in text.splitlines() if line.strip().startswith("| `POP-MASS`")),
        "",
    )
    normalized_row = " ".join(row.split())
    required_shared = [
        "lephare.type = 0",
        "point_valid",
        "> 0",
        "error present and ≥ 0",
        "with finite error",
    ]
    for fragment in required_shared:
        if fragment not in normalized_row:
            failures.append(f"pop_mass_input_contract_condition_missing:{fragment}")
        if " ".join(fragment.split()) not in " ".join(echo.split()):
            failures.append(f"pop_mass_echo_drift:{fragment}")
    return failures


def structural_checks(contract, fixtures):
    """Declare-and-verify the contract's own invariants; return failure codes."""
    failures = []
    machines = contract["state_machines"]

    for machine_name in ("sfr_inst_point", "sfr_100_point"):
        states = {rule["state"] for rule in machines[machine_name]["rules"]}
        for required in sorted(REQUIRED_SFR_STATES - states):
            failures.append(f"required_state_missing:{required}")
        for rule in machines[machine_name]["rules"]:
            if rule["state"] == "upper_limit_supported" and not rule.get("unreachable_on_current_sources"):
                failures.append("reachable_upper_limit_declared")

    # P2R-06a A1.2: every centered residual and normalized residual output
    # must declare the population gate that controls its emission, and every
    # normalized residual must declare the full guard list, so removing a
    # declared gate from a scratch copy is a structural failure before any
    # fixture runs.
    for output in contract["outputs"]:
        if output.get("kind") in ("centered_residual", "normalized_residual"):
            if not output.get("population_gate"):
                failures.append(f"population_gate_missing:{output['name']}")
        if output.get("kind") == "normalized_residual":
            guards = output.get("guards") or []
            for guard in (
                "population", "point_state", "scale_state", "directional_width",
                "combined_scale_guard",
            ):
                if guard not in guards:
                    failures.append(f"guard_missing:{output['name']}:{guard}")
        if output.get("kind") in ("uncertainty",) and output["name"].startswith("sigma_"):
            if "_lp_dex" in output["name"]:
                failures.append(f"symmetric_lp_output_present:{output['name']}")
        # P2R-06a A1.4: context outputs are never rankable, and native
        # lephare.ssfr_med appears in no rankable output and no
        # raw_disagreement/derived_view formula.
        if output.get("context_only") and output.get("rankable") is not False:
            failures.append(f"context_output_rankable:{output['name']}")
        if output.get("rankable") is True or output.get("rankable") in ("primary", "secondary"):
            identifiers = set()
            if output.get("formula"):
                try:
                    collect_identifiers(parse_expression(output["formula"]), identifiers)
                except ExpressionError:
                    identifiers = set()
            if "lephare.ssfr_med" in identifiers:
                failures.append(f"native_ssfr_in_rankable_formula:{output['name']}")
        if output.get("kind") in ("raw_disagreement", "derived_view") and output.get("formula"):
            identifiers = set()
            try:
                collect_identifiers(parse_expression(output["formula"]), identifiers)
            except ExpressionError:
                identifiers = set()
            if "lephare.ssfr_med" in identifiers:
                failures.append(f"native_ssfr_in_delta_formula:{output['name']}")

    failures.extend(pop_mass_consistency(contract))

    # P2R-06a A1.7: the joint candidate pair must declare its gates, matrix
    # sources and estimator identity; no veto/budget/quota may appear; the
    # marginal output set is structurally required so joint outputs cannot
    # remove or alter marginals.
    joint_decl = contract.get("joint_surfaces", {})
    estimator = joint_decl.get("estimator", {})
    if estimator.get("id") != "winsorized-median-covariance-v1":
        failures.append("joint_estimator_invalid")
    veto_keys = [k for k in joint_decl if "veto" in k or "budget" in k or "quota" in k]
    for key in veto_keys:
        failures.append(f"joint_veto_declared:{key}")
    for output in contract["outputs"]:
        if output.get("kind") in ("joint_distance", "joint_standardized_distance"):
            if not output.get("population_gate"):
                failures.append(f"population_gate_missing:{output['name']}")
            if not output.get("requires_timescales"):
                failures.append(f"joint_timescales_missing:{output['name']}")
            if not output.get("matrix_source"):
                failures.append(f"joint_matrix_source_missing:{output['name']}")
        if output.get("kind") == "joint_standardized_distance":
            guards = output.get("guards") or []
            for guard in ("population", "point_state", "scale_state", "directional_width",
                          "combined_scale_guard"):
                if guard not in guards:
                    failures.append(f"guard_missing:{output['name']}:{guard}")
    declared_names = {o["name"] for o in contract["outputs"]}
    for required in REQUIRED_MARGINAL_OUTPUTS:
        if required not in declared_names:
            failures.append(f"required_output_missing:{required}")

    # P2R-06a A1.8: naming restraint. Output names and description fields
    # carry none of the banned interpretive phrases; interpretation_guard
    # fields, which state what an output does not establish, are exempt.
    for output in contract["outputs"]:
        for field in ("name", "description"):
            value = output.get(field)
            if not isinstance(value, str):
                continue
            for phrase in BANNED_OUTPUT_PHRASES:
                if phrase in value.lower():
                    failures.append(
                        f"naming_restraint:{output.get('name', '?')}:{field}:{phrase}"
                    )

    # P2R-06a A1.5: the C1 center must declare support enforcement against
    # center_min_cell_support and the forced high-redshift edge must exist
    # as a declared constant with its rationale.
    c1_entry = contract["centers"]["mass_center"]["comparison_set"][1]
    if c1_entry.get("support_enforcement") != "center_min_cell_support":
        failures.append("support_enforcement_missing")
    constant_names = {c["name"] for c in contract["declared_constants"]}
    if "forced_highz_edge" not in constant_names:
        failures.append("declared_constant_missing:forced_highz_edge")
    if not c1_entry.get("z_quantile_bins") or not c1_entry.get("mag_quantile_bins"):
        failures.append("binning_parameters_missing")

    for output in contract["outputs"]:
        formula = output.get("formula")
        if not formula:
            continue
        name = output["name"]
        if name in CANONICAL_DELTA_FORMULAS and normalize_formula(formula) != normalize_formula(
            CANONICAL_DELTA_FORMULAS[name]
        ):
            failures.append(f"delta_formula_identity:{name}")
        if output.get("kind") in ("joint_distance", "joint_standardized_distance"):
            if any(identifier in formula for identifier in CHI2_IDENTIFIERS):
                failures.append(f"chi2_predictor:{name}")
            continue
        try:
            tree = parse_expression(formula)
        except ExpressionError as exc:
            failures.append(f"unparsable_formula:{name}:{exc}")
            continue
        identifiers = collect_identifiers(tree, set())
        chi2_refs = identifiers & CHI2_IDENTIFIERS
        if len(chi2_refs) >= 2 and ("/" in re.sub(r"\s+", "", formula)):
            failures.append("chi2_quotient")
        if chi2_refs and output.get("kind") != "context_passthrough":
            failures.append(f"chi2_predictor:{name}")
        if "lephare.nbfilt" in identifiers and output.get("kind") != "context_passthrough":
            failures.append(f"dof_from_nbfilt:{name}")
        for identifier in identifiers:
            if re.match(r"^cigale\.(z|photoz)", identifier):
                failures.append(f"independent_cigale_photoz:{identifier}")
        if "true_" in name or name.endswith("_truth"):
            failures.append(f"mass_truth_label:{name}")

    rules_text = " ".join(contract["partition_use"]["rules"])
    if FIT_REQUEST_RULE_SUBSTRING not in rules_text:
        failures.append("fit_request_rule_missing")

    forbidden_covariates = contract["centers"]["mass_center"]["forbidden_covariates"]
    for covariate in contract["centers"]["mass_center"]["comparison_set"][1]["covariates"]:
        if covariate in forbidden_covariates:
            failures.append(f"forbidden_covariate:{covariate}")
        elif "specz" in covariate:
            failures.append(f"forbidden_covariate:{covariate}")
        elif "tile" in covariate or "survey" in covariate:
            failures.append(f"forbidden_covariate:{covariate}")

    if fixtures.get("provenance") != "synthetic":
        failures.append("fixtures_not_synthetic")
    ids = [case["id"] for case in fixtures.get("cases", [])]
    if len(ids) != len(set(ids)) or not all(i.startswith("FX-") for i in ids):
        failures.append("fixture_ids_unstable")

    for case in fixtures.get("cases", []):
        field = case.get("asserts_no_rule_references")
        if not field:
            continue
        referenced = set()
        for machine in machines.values():
            for rule in machine["rules"]:
                try:
                    collect_identifiers(parse_expression(str(rule.get("when", "true"))), referenced)
                except ExpressionError:
                    continue
        for output in contract["outputs"]:
            if output.get("formula"):
                try:
                    collect_identifiers(parse_expression(output["formula"]), referenced)
                except ExpressionError:
                    continue
        if field in referenced:
            failures.append(f"undeclared_bound_field_referenced:{case['id']}")
    return failures


def identity_checks(identity, contract_path, fixtures_path, identity_path, contract=None):
    """Compare recorded identities by content; never regenerate or overwrite.

    Each required spec resolves under the repository root. Validate the
    exact manifest of the base specification and its two amendments.
    """
    failures = []

    def sha256_file(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    for entry in identity.get("tracked_evidence_files", []):
        path = REPO_ROOT / entry["path"]
        if not path.exists():
            failures.append(f"identity_file_absent:{entry['path']}")
        elif sha256_file(path) != entry["sha256"]:
            failures.append("identity_content_mismatch")

    specs = identity.get("authorizing_specs")
    if not isinstance(specs, list) or not specs:
        failures.append("identity_manifest_missing:authorizing_specs")
        specs = []
    for entry in specs:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) \
                or not isinstance(entry.get("sha256"), str):
            failures.append("identity_manifest_schema:authorizing_specs")
            continue
        relative = Path(entry["path"])
        path = (REPO_ROOT / relative).resolve()
        if relative.is_absolute() or ".." in relative.parts or not path.is_relative_to(REPO_ROOT):
            failures.append(f"identity_invalid_path:authorizing_spec:{entry['path']}")
        elif not path.is_file():
            failures.append(f"identity_missing:authorizing_spec:{entry['path']}")
        elif sha256_file(path) != entry["sha256"]:
            failures.append(f"identity_mismatch:authorizing_spec:{entry['path']}")

    required = {
        f"spec/2026-10/2026-10-05-cosmos2025-spec-p2r-{name}.md"
        for name in ("06-ta-v2-design", "06a-ta-v2-design-repairs", "06b-ta-v2-review-fixes")
    }
    if contract is not None:
        manifest = contract.get("contract", {}).get("minimum_required_authorizing_specs", [])
        if len(manifest) != len(required) or set(manifest) != required:
            failures.append("authorizing_spec_contract_set_mismatch")
    declared = [entry["path"] for entry in specs if isinstance(entry, dict)
                and isinstance(entry.get("path"), str) and entry.get("required") is True]
    for missing in sorted(required - set(declared)):
        failures.append(f"authorizing_spec_not_declared:{missing}")
    if len(specs) != len(required) or len(declared) != len(set(declared)) or set(declared) - required:
        failures.append("authorizing_spec_identity_set_mismatch")

    if INPUT_CONTRACT_MD.exists():
        text = INPUT_CONTRACT_MD.read_text()
        product = identity.get("p2r05_product", {})
        for key in ("run_id", "spec_sha256", "snapshot_manifest_sha256", "tile_map_canonical_digest"):
            if product.get(key) and product[key] not in text:
                failures.append(f"identity_mismatch:{key}")
    return failures


def apply_mutation(contract, identity, action):
    """Apply one named scratch-copy mutation in memory."""
    kind = action["kind"]
    if kind == "set_output_formula":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output["formula"] = action["formula"]
    elif kind == "drop_state_rule":
        machine = contract["state_machines"][action["machine"]]
        machine["rules"] = [r for r in machine["rules"] if r["state"] != action["state"]]
    elif kind == "drop_machine_rule_matching":
        machine = contract["state_machines"][action["machine"]]
        machine["rules"] = [
            r for r in machine["rules"] if action["match"] not in str(r.get("reason", ""))
        ]
    elif kind == "drop_partition_rule":
        rules = contract["partition_use"]["rules"]
        contract["partition_use"]["rules"] = [r for r in rules if action["match"] not in r]
    elif kind == "add_output":
        contract["outputs"].append(copy.deepcopy(action["output"]))
    elif kind == "change_identity_hash":
        identity["tracked_evidence_files"][0]["sha256"] = action["value"]
    elif kind == "add_center_covariate":
        contract["centers"][action["center"]]["comparison_set"][1]["covariates"].append(action["covariate"])
    elif kind == "edit_population_predicate":
        population = next(
            p for p in contract["populations"] if p["id"] == action["population"]
        )
        population["predicate"] = action["predicate"]
    elif kind == "edit_pop_mass_echo":
        population = next(p for p in contract["populations"] if p["id"] == "POP-MASS")
        population["input_contract_echo"] = action["echo"]
    elif kind == "remove_output_field":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output.pop(action["field"], None)
    elif kind == "edit_output_guards":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output["guards"] = list(action["guards"])
    elif kind == "edit_scales_policy":
        contract["scales"][action["scale"]]["width_selection"]["policy"] = action["policy"]
    elif kind == "set_output_coupling":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output["coupling_expr"] = action["coupling_expr"]
                output["algebraic_coupling"] = action.get(
                    "algebraic_coupling", output.get("algebraic_coupling")
                )
    elif kind == "set_output_field":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output[action["field"]] = action["value"]
    elif kind == "set_center_field":
        entry = contract["centers"][action["center"]]["comparison_set"][action["index"]]
        entry[action["field"]] = action["value"]
    elif kind == "remove_declared_constant":
        contract["declared_constants"] = [
            c for c in contract["declared_constants"] if c["name"] != action["name"]
        ]
    elif kind == "remove_identity_spec_entry":
        identity["authorizing_specs"] = [
            e for e in identity.get("authorizing_specs", [])
            if e.get("path") != action["path"]
        ]
    elif kind == "change_identity_spec_digest":
        for entry in identity.get("authorizing_specs", []):
            if entry.get("path") == action["path"]:
                entry["sha256"] = action["value"]
    elif kind == "add_contract_field":
        container = contract
        for key in action["path"][:-1]:
            container = container[key]
        container[action["path"][-1]] = action["value"]
    elif kind == "remove_output":
        contract["outputs"] = [o for o in contract["outputs"] if o["name"] != action["output"]]
    elif kind == "edit_declared_constant":
        for c in contract["declared_constants"]:
            if c["name"] == action["name"]:
                c["value"] = action["value"]
    elif kind == "set_joint_matrix_source":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output["matrix_source"] = action["matrix_source"]
    elif kind == "edit_requires_timescales":
        for output in contract["outputs"]:
            if output["name"] == action["output"]:
                output["requires_timescales"] = list(action["requires_timescales"])
    elif kind == "inject_joint_fit_row":
        global _JOINT_FIT_INJECTIONS
        _JOINT_FIT_INJECTIONS.append(action)
    else:
        raise ValueError(f"unknown mutation kind {kind!r}")


def run_validation(contract, fixtures, identity, paths):
    """Run cases, fit requests, structural and identity checks; return failure codes and details."""
    failures = []
    scenarios = fixtures["declared_center_scenarios"]
    built_models = {}
    for name, construction in fixtures.get("center_constructions", {}).items():
        request = synthetic_fit_request(construction, expand_construction_rows)
        model, guard_reasons = build_center_from_rows(request, contract)
        built_models[name] = model
        for reason in guard_reasons:
            failures.append(f"construction_partition:{name}:{reason}")
        if model.get("state") != "ok":
            failures.append(f"construction_invalid:{name}:{model.get('reason')}")
    for scenario in scenarios.values():
        if scenario.get("model_kind") == "C1-fitted":
            scenario["_built_model"] = built_models[scenario["construction"]]
    constants_all = {c["name"]: c["value"] for c in contract["declared_constants"]}
    joint_models = {}
    policies = {axis: contract["scales"][f"{axis}_scale"]["width_selection"]["policy"]
                for axis in ("mass", "sfr")}
    for name, fit in fixtures.get("joint_fits", {}).items():
        grid = built_models[fit["grid_from"]]
        for timescale, spec in fit["per_timescale"].items():
            request = synthetic_fit_request(spec, expand_joint_rows)
            if grid["state"] == "ok":
                covariance = fit_covariance_model(request, grid, constants_all, name, timescale)
                correlation = fit_correlation_model(request, grid, constants_all, policies, name, timescale)
            else:
                covariance = correlation = {"state": "invalid", "reason": "invalid_center_grid"}
            joint_models[(name, timescale)] = {"covariance": covariance, "correlation": correlation}
            for reason in sorted(set(covariance.get("guard_reasons", []) + correlation.get("guard_reasons", []))):
                failures.append(f"joint_fit_partition:{name}:{timescale}:{reason}")
    for scenario in scenarios.values():
        if scenario.get("joint_fits"):
            scenario["_joint_models"] = {
                timescale: joint_models[(fit_id, timescale)]
                for timescale, fit_id in scenario["joint_fits"].items()
            }
    case_results = []
    for case in fixtures.get("cases", []):
        try:
            outputs = evaluate_case(contract, case, scenarios)
        except (ExpressionError, KeyError, TypeError) as exc:
            failures.append(f"case_error:{case['id']}:{exc}")
            case_results.append(
                {"id": case["id"], "description": case["description"], "expected": case["expect"],
                 "observed": {"error": str(exc)}, "pass": False}
            )
            continue
        mismatches = compare_expected(case, outputs)
        for key in mismatches:
            failures.append(f"case_mismatch:{case['id']}:{key}")
        failures.extend(check_algebraic_couplings(contract, outputs, case["id"]))
        observed = {key: outputs.get(key) for key in case["expect"]}
        if scenarios[case["scenario"]].get("_joint_models"):
            observed.update({key: value for key, value in outputs.items()
                             if key.startswith(("joint_", "score_joint_"))})
        case_results.append(
            {"id": case["id"], "description": case["description"], "expected": case["expect"],
             "observed": observed, "pass": not mismatches}
        )
    fit_results = check_fit_requests(fixtures)
    for fit in fit_results:
        if not fit["pass"]:
            failures.append(f"fit_request:{fit['id']}")
    solve_results = []
    constants = {c["name"]: c["value"] for c in contract["declared_constants"]}
    for check in fixtures.get("sigma_sys_solve_checks", []):
        rows = [
            {"catalog_id": catalog_id, "residual": residual, "base_scale": scale}
            for catalog_id, (residual, scale) in enumerate(zip(check["residuals"], check["scales"], strict=True))
        ]
        assignments = synthetic_development_assignments(rows) if check.get("synthetic_development") else check.get("partition_assignment")
        outcome = fit_systematic_floor(rows, assignments, constants)
        expected = check["expect"]
        ok = (
            outcome["state"] == expected.get("state")
            and outcome["reason"] == expected.get("reason", "none")
            and (
                (outcome["value"] is None and expected.get("value") is None)
                or (
                    expected.get("value") is not None
                    and outcome["value"] is not None
                    and abs(outcome["value"] - expected["value"])
                    <= NUMERIC_TOLERANCE * max(1.0, abs(expected["value"]))
                )
            )
        )
        if not ok:
            failures.append(f"sigma_sys_solve:{check['id']}")
        solve_results.append(
            {"id": check["id"], "description": check["description"],
             "expected": expected, "observed": outcome, "pass": ok}
        )
    math_failures, math_results = run_math_counterexamples(fixtures)
    failures.extend(math_failures)
    joint_fit_request_results = []
    for request in fixtures.get("joint_fit_requests", []):
        grid = {"z_bin_edges": [0, 6], "mag_bin_edges": [0, 40]}
        model = fit_covariance_model(request, grid, constants_all)
        reasons = model["guard_reasons"]
        expected = request["expect"]
        ok = (not reasons) if expected == "accepted" else bool(reasons)
        if expected == "rejected" and request.get("intended_reason") and not any(
            request["intended_reason"] in r for r in reasons
        ):
            ok = False
            reasons.append(f"intended reason absent: {request['intended_reason']}")
        if not ok:
            failures.append(f"joint_fit_request:{request['id']}")
        joint_fit_request_results.append({
            "id": request["id"], "description": request["description"],
            "expected": expected, "observed": reasons or ["accepted"], "pass": ok,
        })
    joint_fit_check_results = []
    for check in fixtures.get("joint_fit_checks", []):
        if "pairs" in check:
            outcome = winsorized_covariance(
                [tuple(p) for p in check["pairs"]], constants_all
            )
        else:
            model = joint_models[(check["fit"], check["timescale"])][check.get("surface", "covariance")]
            level = check["level"]
            if model["state"] != "ok":
                outcome = model
            elif level == "global":
                outcome = model["global"]
            elif level == "cell":
                outcome = model["cells"][check["cell"]]
            else:
                outcome = model["z_only"][check["z_bin"]]
        expected = check["expect"]
        ok = outcome.get("state") == expected.get("state") and all(
            (expected.get(k) is None)
            or (
                outcome.get(k) is not None
                and abs(outcome[k] - expected[k]) <= 1e-9 * max(1.0, abs(expected[k]))
            )
            for k in ("rho_raw", "rho_effective", "n")
        ) and outcome.get("reason", "none") == expected.get("reason", "none") \
            and outcome.get("regularized") == expected.get("regularized")
        if not ok:
            failures.append(f"joint_fit_check:{check['id']}")
        joint_fit_check_results.append({
            "id": check["id"], "description": check["description"],
            "expected": expected, "observed": outcome, "pass": ok,
        })
    kernel_failures, kernel_results = check_joint_kernel_checks(fixtures)
    failures.extend(kernel_failures)
    demo_failures, demo_results = run_binning_demonstrations(fixtures, contract, built_models)
    failures.extend(demo_failures)
    failures.extend(structural_checks(contract, fixtures))
    failures.extend(identity_checks(identity, *paths, contract=contract))
    del _JOINT_FIT_INJECTIONS[:]
    return (failures, case_results, fit_results, solve_results, math_results,
            demo_results, kernel_results, joint_fit_check_results, joint_fit_request_results,
            [{"fit": name, "timescale": time, **models}
             for (name, time), models in joint_models.items()])


# =============================================================================
# Entry point
# =============================================================================


def build_arg_parser():
    """Declare the complete CLI surface (no database, installer, or generation modes)."""
    parser = argparse.ArgumentParser(description="Validate the proposed T_A v2 design contract (synthetic only)")
    parser.add_argument("--contract", default=str(DEFAULT_CONTRACT))
    parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES))
    parser.add_argument("--identity", default=str(DEFAULT_IDENTITY))
    parser.add_argument("--results", help="output path; full runs default to the committed results path")
    parser.add_argument(
        "--mutation",
        default=None,
        help="apply one named scratch-copy mutation (or NONE for the no-op control)",
    )
    parser.add_argument("--list-mutations", action="store_true", help="list named mutations and exit")
    return parser


def main(argv=None):
    """Validate, write results, and exit 0 on a complete pass."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    contract_path, fixtures_path, identity_path = (
        Path(value).resolve() for value in (args.contract, args.fixtures, args.identity)
    )
    results_path = Path(args.results).resolve() if args.results else DEFAULT_RESULTS
    contract = yaml.safe_load(contract_path.read_text())
    fixtures = json.loads(fixtures_path.read_text())
    identity = json.loads(identity_path.read_text())

    if args.list_mutations:
        for name, record in fixtures.get("mutations", {}).items():
            print(f"{name}: {record['description']}")
        return 0

    selected = [args.mutation] if args.mutation else list(fixtures.get("mutations", {}))
    mutation_records = {}
    for name in selected:
        if name == "NONE":
            mutated_contract, mutated_identity = copy.deepcopy(contract), copy.deepcopy(identity)
            action, description, intended = {"kind": "none"}, "no-op control", None
        else:
            record = fixtures["mutations"][name]
            mutated_contract = copy.deepcopy(contract)
            mutated_identity = copy.deepcopy(identity)
            apply_mutation(mutated_contract, mutated_identity, record["action"])
            action, description, intended = record["action"], record["description"], record["intended_reason"]
        (failures, case_results, fit_results, solve_results, math_results,
         demo_results, kernel_results, joint_fit_check_results,
         joint_fit_request_results, joint_model_results) = run_validation(
            mutated_contract, fixtures, mutated_identity,
            (contract_path, fixtures_path, identity_path),
        )
        exit_code = 1 if failures else 0
        if name != "NONE":
            mutation_records[name] = {
                "applied": True,
                "description": description,
                "action": action,
                "intended_reason": intended,
                "observed_reasons": sorted(set(failures)),
                "exit_code": exit_code,
                "caught": bool(intended and any(f.startswith(intended) or intended in f for f in failures)),
            }
        if args.mutation:
            # Single-mutation demonstration run: exit with the mutation's own
            # code so a caught mutation is visibly nonzero.
            print(f"mutation {name}: exit {exit_code}")
            for failure in sorted(set(failures)):
                print(f"  reason: {failure}")
            if not failures:
                print("  no invariant failed (mutation not caught)")
            if args.results is None:
                return exit_code

    if args.mutation is None:
        (failures, case_results, fit_results, solve_results, math_results,
         demo_results, kernel_results, joint_fit_check_results,
         joint_fit_request_results, joint_model_results) = run_validation(
            contract, fixtures, identity, (contract_path, fixtures_path, identity_path)
        )
        exit_code = int(bool(failures) or not all(m["caught"] for m in mutation_records.values()))
    caught = [m["caught"] for m in mutation_records.values()]
    interpreter = sys.executable
    resolved_argv = [
        str(Path(__file__).resolve()), "--contract", str(contract_path),
        "--fixtures", str(fixtures_path), "--identity", str(identity_path),
    ]
    if args.mutation is not None:
        resolved_argv += ["--mutation", args.mutation]
    command = shlex.join([interpreter, *resolved_argv, "--results", str(results_path)])

    results = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "execution": {
            "interpreter": interpreter,
            "argv": resolved_argv,
            "output_path": str(results_path),
            "repository_root": str(REPO_ROOT),
            "script_repo_relative": "src/inspection/validate_ta_v2_design.py",
            "script_resolved_from": "repository root (REPO_ROOT derived from this file); identities never depend on the working directory",
            "command_shell_safe": command,
        },
        "command": command,
        "mode": args.mutation or "full",
        "validator": "src/inspection/validate_ta_v2_design.py",
        "contract_sha256": hashlib.sha256(contract_path.read_bytes()).hexdigest(),
        "fixtures_sha256": hashlib.sha256(fixtures_path.read_bytes()).hexdigest(),
        "identity_sha256": hashlib.sha256(identity_path.read_bytes()).hexdigest(),
        "fixtures_provenance": fixtures.get("provenance"),
        "exit_code": exit_code,
        "summary": {
            "cases_total": len(case_results),
            "cases_passed": sum(1 for c in case_results if c["pass"]),
            "fit_requests_total": len(fit_results),
            "fit_requests_passed": sum(1 for f in fit_results if f["pass"]),
            "mutations_total": len(mutation_records),
            "mutations_caught": sum(1 for m in mutation_records.values() if m["caught"]),
            "sigma_sys_checks_total": len(solve_results),
            "sigma_sys_checks_passed": sum(1 for s in solve_results if s["pass"]),
            "failures": sorted(set(failures)),
        },
        "cases": case_results,
        "fit_requests": fit_results,
        "sigma_sys_solve_checks": solve_results,
        "mathematical_counterexamples": math_results,
        "binning_demonstrations": demo_results,
        "joint_kernel_checks": kernel_results,
        "joint_fit_checks": joint_fit_check_results,
        "joint_fit_requests": joint_fit_request_results,
        "joint_models": joint_model_results,
        "mutations": mutation_records,
        "failures": sorted(set(failures)),
    }
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"cases {results['summary']['cases_passed']}/{results['summary']['cases_total']} passed; "
          f"fit requests {results['summary']['fit_requests_passed']}/{results['summary']['fit_requests_total']} passed; "
          f"sigma_sys checks {results['summary']['sigma_sys_checks_passed']}/{results['summary']['sigma_sys_checks_total']} passed; "
          f"mutations caught {results['summary']['mutations_caught']}/{results['summary']['mutations_total']}")
    if failures:
        print("failures:")
        for failure in sorted(set(failures)):
            print(f"  {failure}")
    print(f"results written to {results_path}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
