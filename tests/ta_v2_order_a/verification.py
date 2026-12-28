"""
Script Name  : verification.py
Description  : Independent challenge of invented development records. No COSMOS science model.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

from .cosmos_state import UNITS, Unit, digest, need, pack


# A deliberately simple synthetic pipeline with 12 tiles and four channels.
# Synthetic truth is external to the producer. The last channel has no support.
def sample():
    return [[i, i // 20, "dev", [i % 5, i % 7, i % 9, None]] for i in range(240)]


def determine(rows, k):
    values = [row[3][k] for row in rows if row[3][k] is not None]
    if not values:
        return {"state": "unsupported", "n": 0}
    return {"state": "verified", "n": len(values), "sum": sum(values)}


def inspect(rows):
    # Validate the exact key set and assignment first, before any summaries.
    need(type(rows) is list and len(rows) == 240)
    for pos, row in enumerate(rows):
        need(
            type(row) is list
            and len(row) == 4
            and type(row[0]) is int
            and type(row[1]) is int
        )
        need(row[:3] == [pos, pos // 20, "dev"])
        need(pack(row[3]) == pack([pos % j for j in (5, 7, 9)] + [None]))


def expected(index):
    # Independent counts and totals via frequency arithmetic, no call to determine.
    if index == 4:
        return {"state": "unsupported", "n": 0}
    modulus = (5, 7, 9)[index - 1]
    q, r = divmod(240, modulus)
    return {
        "state": "verified",
        "n": 240,
        "sum": (q * modulus * (modulus - 1) + r * (r - 1)) // 2,
    }


def attest(binding, rows, claims):
    inspect(rows)
    need(len(claims) <= 4)
    snapshot = digest(pack(rows))

    def evidence(idx, outcome, obj):
        return Unit(UNITS[idx], outcome, digest(pack([binding, snapshot, idx, obj])))

    out = [evidence(0, "verified", snapshot)]
    for i, obj in enumerate(claims, 1):
        need(pack(obj) == pack(expected(i)))
        out.append(evidence(i, obj["state"], obj))
    return tuple(out)
