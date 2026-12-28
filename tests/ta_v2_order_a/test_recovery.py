"""
Script Name  : test_recovery.py
Description  : Exercise recovery against an invented clock, adapter and trusted operator.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-28
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

import json
import os
import secrets
from contextlib import contextmanager

import pytest

from .controller import Controller
from .cosmos_state import UNITS, Hold
from .verification import sample

T = 1924992000
RUN = "run-c00000000001"


class FixtureAdapter:
    """Supply placement and phase fixtures entirely in process."""

    def __init__(self, parent):
        self.root = parent / "cosmos-p2r07"
        for name in ("staging", "snapshot", "temporary"):
            (self.root / name).mkdir(parents=True)
        self.args = {
            "probe": os,
            "mountinfo_text": f"1 0 1:2 / {parent} rw - tmpfs fixture rw",
            "minimum_bytes": 1,
            "revision": "synthetic-recovery",
        }
        self.phase = "registered"
        self.calls = []
        self.protocols = ["TLSv1.3", "TLSv1.3"]
        self.receipt = b"invented-admission-receipt"

    def bind(self):
        return {
            "data_root": str(self.root.parent / "raw"),
            "p2r07": {
                "work_root": str(self.root),
                "raw_manifest_root": str(self.root.parent / "manifest"),
                "expected_device": "1:2",
                **{
                    f"{name}_dir": str(self.root / name)
                    for name in ("staging", "snapshot", "temporary")
                },
            },
        }

    def admission(self):
        assert self.phase == "registered"
        self.phase = "admitted"
        self.calls.append("admission")

    @contextmanager
    def extraction(self):
        assert self.phase == "admitted"
        self.calls.append("extraction")
        yield None
        self.phase = "consumed"


@pytest.fixture
def registered(tmp_path):
    vault = tmp_path / "operator"
    vault.mkdir()
    adapter = FixtureAdapter(tmp_path)
    return Controller.register(adapter, vault, RUN, secrets.token_bytes(32), T), adapter


def prepare(ctl, adapter, last=2):
    events = [(T + 1, ("admit",)), (T + 2, (UNITS[0],))]
    if last > 2:
        events.extend((T + second, ("heartbeat",)) for second in range(242, last, 240))
        events.append((T + last, ("heartbeat",)))
    assert ctl.drive(adapter, lambda _: sample(), events) == "interrupted"


def grant(ctl, elapsed, remaining):
    return {
        "kind": "resume",
        "binding": ctl.binding,
        "order": True,
        "custody": True,
        "interrupted": True,
        "commitment": ctl.job.commitment,
        "completed": 1,
        "elapsed": elapsed,
        "remaining": remaining,
    }


def recovered(ctl):
    """Construct a fresh coordinator from operator-held registration material."""
    restored = Controller(ctl.job, ctl.vault, ctl.vault_ids, ctl.key)
    restored.clock = ctl.clock
    return restored


def test_recovery_charge_survives_two_interruptions_and_grant_never_grows(registered):
    ctl, adapter = registered
    prepare(ctl, adapter)
    first = grant(ctl, 2, 500)
    with pytest.raises(Hold):
        ctl.drive(None, None, [(T + 602, ("resume",))], grant=first)
    ctl = recovered(ctl)
    assert ctl.drive(None, None, [(T + 603, ("resume",))], grant=first) == "interrupted"
    assert ctl.result()["elapsed"] == 242
    original = ctl.job.wire.read_bytes()
    ctl = recovered(ctl)
    for rejected in (first, grant(ctl, 242, 261), grant(ctl, 242, 240)):
        with pytest.raises(Hold):
            ctl.drive(None, None, [(T + 1204, ("resume",))], grant=rejected)
        assert ctl.job.wire.read_bytes() == original
    assert (
        ctl.drive(None, None, [(T + 1204, ("resume",))], grant=grant(ctl, 242, 260))
        == "interrupted"
    )
    assert ctl.result()["elapsed"] == 482
    assert json.loads(ctl.job.wire.read_bytes())["completed"] == 1
    ctl = recovered(ctl)
    with pytest.raises(Hold):
        ctl.drive(None, None, [(T + 1805, ("resume",))], grant=grant(ctl, 482, 241))
    assert ctl.result()["elapsed"] == 482
    assert adapter.calls == ["admission", "extraction"]


def test_resumed_units_and_terminal_inherit_the_charge(registered):
    ctl, adapter = registered
    prepare(ctl, adapter)
    ctl = recovered(ctl)
    with pytest.raises(Hold):
        ctl.report()
    assert (
        ctl.drive(
            None,
            None,
            [(T + 603, ("resume",)), (T + 604, UNITS[1:]), (T + 605, ("seal",))],
            grant=grant(ctl, 2, 242),
        )
        == "sealed"
    )
    result = ctl.result()
    assert result["completed"] == 5 and result["elapsed"] == 244
    assert result["proofs"][0]["elapsed"] == 244
    report = ctl.report()
    assert report["pool"]["count"] == 240
    assert all(report[f"tile-{i}"]["count"] == 20 for i in range(12))
    assert report["redshift"] == {"status": "suppressed"}
    assert adapter.calls == ["admission", "extraction"]


@pytest.mark.parametrize(
    "last, can_resume", [(6959, True), (6960, False), (7199, False)]
)
def test_tail_charge_near_ceiling(registered, last, can_resume):
    ctl, adapter = registered
    prepare(ctl, adapter, last)
    restored = recovered(ctl)
    start = T + last + 601
    order = grant(ctl, last, 7200 - last)
    if not can_resume:
        prior = ctl.job.wire.read_bytes()
        with pytest.raises(Hold):
            restored.drive(None, None, [(start, ("resume",))], grant=order)
        assert restored.job.wire.read_bytes() == prior
        assert restored.result()["elapsed"] == last
    else:

        def must_not_run(*_):
            pytest.fail("no unit may start at the ceiling")

        assert (
            restored.drive(
                None,
                None,
                [(start, ("resume",)), (start + 1, UNITS[1:])],
                must_not_run,
                grant=order,
            )
            == "failed"
        )
        result = restored.result()
        assert result["elapsed"] == 7200 and result["completed"] == 1
    assert adapter.calls == ["admission", "extraction"]
