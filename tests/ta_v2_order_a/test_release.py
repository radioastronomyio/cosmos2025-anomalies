"""
Script Name  : test_release.py
Description  : Confidentiality thresholds at the complete linked-view boundary.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

import pytest

from .cosmos_state import Hold
from .disclosure import Cell, _release_families, order_a_release, release
from .verification import determine, sample

U = tuple(range(200))


def export(*cells):
    return release(tuple(c.name for c in cells), U, cells)


@pytest.mark.parametrize(
    "n,ok",
    [
        (0, True),
        (1, False),
        (19, False),
        (20, True),
        (180, True),
        (181, False),
        (199, False),
        (200, True),
    ],
)
def test_fraction(n, ok):
    record = export(Cell("fraction", U, U[:n]))["fraction"]
    if ok:
        assert record == {
            "status": "released",
            "count": 200,
            "numerator": n,
            "complement": 200 - n,
        }
    else:
        assert record == {"status": "suppressed"}


@pytest.mark.parametrize("n,ok", [(0, True), (1, False), (19, False), (20, True)])
def test_repetition_and_pairing(n, ok):
    for c in [Cell("pool", U[:n] * 4), Cell("paired", U[:80], partner=U[80 - n :])]:
        out = export(c)[c.name]
        assert out == (
            {"status": "released", "count": n} if ok else {"status": "suppressed"}
        )


def test_linked_overlap_and_difference():
    for b in (U[:81], U[79:169], U[1:81]):
        args = (
            Cell("pool", U),
            Cell("tile-0", U[:80]),
            Cell("overlap", b),
            Cell("zero", ()),
        )
        assert all(v == {"status": "suppressed"} for v in export(*args).values())
    assert export(Cell("unsupported", (), supported=False)) == {
        "unsupported": {"status": "unsupported"}
    }
    assert export(Cell("zero", ()))["zero"]["count"] == 0


def test_identity_and_plan():
    for cell in (
        Cell("pool", (True,)),
        Cell("pool", (500,)),
        Cell("pool", U[:20], (42,)),
        Cell("target-1", U),
    ):
        with pytest.raises(Hold):
            export(cell)
    with pytest.raises(Hold):
        release(("pool",), U, (Cell("zero", ()),))
    with pytest.raises(Hold):
        export(Cell("pool", U), Cell("pool", U))


def test_suppression_does_not_affect_fit():
    rows = sample()
    baseline = determine(rows, 0)
    assert export(Cell("pool", U[:19]))["pool"] == {"status": "suppressed"}
    assert determine(rows, 0) == baseline and baseline["n"] == 240


def report_for(population, *families):
    return _release_families(
        population, tuple((tuple(c.name for c in cells), cells) for cells in families)
    )


def test_fixed_order_a_report_keeps_all_profile_counts():
    released = order_a_release(sample())
    assert released == {
        "pool": {"status": "released", "count": 240},
        **{f"tile-{i}": {"status": "released", "count": 20} for i in range(12)},
        "redshift": {"status": "suppressed"},
    }


@pytest.mark.parametrize("cross_tile, released", [(19, False), (20, True)])
def test_pooled_sparse_family_uses_global_twenty_floor(cross_tile, released):
    profile = (Cell("pool", U), Cell("tile-0", U[:80]))
    sparse = (Cell("redshift", U[:cross_tile] + U[80 : 120 - cross_tile]),)
    # Each candidate family passes in isolation, including a pooled count of 40.
    assert all(c["status"] == "released" for c in report_for(U, sparse).values())
    result = report_for(U, profile, sparse)
    assert result["pool"]["count"] == 200
    assert result["tile-0"]["count"] == 80
    assert result["redshift"] == (
        {"status": "released", "count": 40} if released else {"status": "suppressed"}
    )


def test_later_family_cannot_reveal_a_small_triple_intersection():
    from itertools import product

    # Every pair passes on its own. Only the combined third mask makes 19 visible.
    signatures = [
        bits
        for bits in product((0, 1), repeat=3)
        for _ in range(19 if bits == (1, 1, 1) else 20)
    ]
    population = tuple(range(len(signatures)))
    families = tuple(
        (Cell(name, tuple(i for i, bits in enumerate(signatures) if bits[col])),)
        for col, name in enumerate(("tile-0", "redshift", "overlap"))
    )
    for i, j in ((0, 1), (0, 2), (1, 2)):
        assert all(
            record["status"] == "released"
            for record in report_for(population, families[i], families[j]).values()
        )
    result = report_for(population, *families)
    assert [result[c[0].name]["status"] for c in families] == [
        "released",
        "released",
        "suppressed",
    ]


def test_unsafe_family_is_atomic_and_does_not_taint_subsequent_safe_counts():
    profile = (Cell("pool", U), Cell("tile-0", U[:80]))
    unsafe = (Cell("redshift", U[:19] + U[80:101]), Cell("omit-0", U[80:]))
    safe = (Cell("paired", U[40:80], partner=U[60:80]),)
    result = report_for(U, profile, unsafe, safe)
    assert result["redshift"] == result["omit-0"] == {"status": "suppressed"}
    assert result["paired"] == {"status": "released", "count": 20}
    with pytest.raises(Hold):
        report_for(U, profile, unsafe, (unsafe[0],))


def test_small_fraction_complement_across_families_has_no_numbers():
    profile = (Cell("pool", U), Cell("tile-0", U[:80]))
    # The standalone complement has 40, but 19 of those belong to tile 0.
    fraction = (Cell("fraction", U, U[19:80] + U[101:]),)
    assert report_for(U, fraction)["fraction"]["complement"] == 40
    assert report_for(U, profile, fraction)["fraction"] == {"status": "suppressed"}
