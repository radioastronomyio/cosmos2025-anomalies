"""
Script Name  : disclosure.py
Description  : Release fixed families of synthetic aggregates with a shared disclosure floor.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

from dataclasses import dataclass

from .cosmos_state import need

MINIMUM = 20
TILE_LABELS = tuple(f"tile-{i}" for i in range(12))
PROFILE = ("pool", *TILE_LABELS)
SPARSE = ("redshift",)
LABELS = frozenset(
    (*PROFILE, *SPARSE, "fraction", "paired", "overlap", "unsupported", "zero")
    + tuple(f"omit-{i}" for i in range(12))
)


@dataclass(frozen=True)
class Cell:
    name: str
    members: tuple
    numerator: tuple | None = None
    partner: tuple | None = None
    supported: bool = True


def _members(values):
    need(type(values) is tuple and all(type(i) is int and i >= 0 for i in values))
    return set(values)


def _evaluate(cell, population):
    """Validate the cell and yield only the memberships whose counts can be seen."""
    need(type(cell.supported) is bool)
    selected = _members(cell.members)
    need(selected <= population)
    if cell.partner is not None:
        partner = _members(cell.partner)
        need(partner <= population)
        selected &= partner
    result = {"status": "released", "count": len(selected)}
    masks = [selected]
    if cell.numerator is not None:
        yes = _members(cell.numerator)
        need(yes <= selected)
        result.update(numerator=len(yes), complement=len(selected - yes))
        masks.append(yes)
    if not cell.supported:
        return {"status": "unsupported"}, []
    return result, masks


def _release_families(population, families):
    """Consider complete fixed families in priority order under one partition."""
    allowed = _members(population)
    parts = [allowed] if allowed else []
    result = {}
    for plan, cells in families:
        need(
            type(plan) is tuple
            and all(type(name) is str and name in LABELS for name in plan)
        )
        need(len(set(plan)) == len(plan) and result.keys().isdisjoint(plan))
        cells = tuple(cells)
        need(
            all(type(cell) is Cell for cell in cells)
            and tuple(c.name for c in cells) == plan
        )
        candidate = {}
        proposed = parts
        for cell in cells:
            record, masks = _evaluate(cell, allowed)
            candidate[cell.name] = record
            for mask in masks:
                proposed = [
                    s for part in proposed for s in (part & mask, part - mask) if s
                ]
        # Each visible membership is a union of these disjoint atoms. Refining
        # the shared partition catches small differences, intersections and
        # complements even when obtaining them requires more than two families.
        if any(len(part) < MINIMUM for part in proposed):
            result.update((name, {"status": "suppressed"}) for name in plan)
        else:
            parts = proposed
            result.update(candidate)
    return result


def release(plan, population, cells):
    """Evaluate a single complete family for the synthetic disclosure tests."""
    return _release_families(population, ((plan, cells),))


def order_a_release(rows):
    """Publish the fixed Order A report for a verified invented snapshot."""
    population = tuple(row[0] for row in rows)
    profile = (Cell("pool", population),) + tuple(
        Cell(label, tuple(row[0] for row in rows if row[1] == tile))
        for tile, label in enumerate(TILE_LABELS)
    )
    # Forty invented members are spread across twelve populated tiles. Only
    # their pooled count can be considered. The tile cross-tab stays local.
    sparse = (Cell("redshift", tuple(i for i in population if i % 6 == 0)),)
    return _release_families(population, ((PROFILE, profile), (SPARSE, sparse)))
