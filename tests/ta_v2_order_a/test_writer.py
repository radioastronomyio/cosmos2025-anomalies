"""
Script Name  : test_writer.py
Description  : Exercise the COSMOS A local contract on disposable invented jobs.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

import dataclasses
import json
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import cosmos_state
from .cosmos_state import UNITS, Hold, Job, Tick, Unit, digest, pack

T = 1925089325


def unit(n):
    return Unit(
        UNITS[n], "verified", digest(pack([UNITS[n], "verified", "fixture-v1"]))
    )


class Cases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.key = secrets.token_bytes(32)
        self.job = Job.register(self.base, "run-000000000aaa", "synthetic-one")
        self.anchor = None
        self.tick("prepared", 0)
        self.tick("running", 1)

    def tick(self, s, t, *e, **kwargs):
        self.anchor = self.job.publish(
            self.key, self.anchor, T + t, [Tick(s, t, e)], **kwargs
        )
        return json.loads(self.job.wire.read_bytes())

    def test_seal(self):
        self.assertRaises(Hold, self.tick, "sealed", 2)
        for n in range(5):
            self.tick("running", 2 + n, unit(n))
        self.assertEqual(self.job.receipts(self.key, self.anchor), ())
        self.tick("sealed", 7)
        self.assertEqual(self.job.receipts(self.key, self.anchor)[0]["completed"], 5)
        self.assertRaises(Hold, self.tick, "running", 8)

    def test_five_and_unsupported(self):
        row = self.tick(
            "running",
            2,
            unit(0),
            Unit(
                UNITS[1],
                "unsupported",
                digest(pack([UNITS[1], "unsupported", "fixture-v1"])),
            ),
        )
        self.assertEqual(row["completed"], 2)
        self.assertEqual(len(row), 13)
        self.assertNotIn("unsupported", self.job.wire.read_text())
        self.assertRaises(Hold, self.tick, "running", 3, unit(1))
        self.assertRaises(Hold, self.tick, "running", 3, unit(3))
        self.assertRaises(
            Hold, self.tick, "running", 3, Unit(UNITS[2], "verified", "0" * 64)
        )
        self.assertRaises(
            Hold, self.tick, "running", 3, Unit(UNITS[2], "error", "0" * 64)
        )
        self.assertEqual(self.tick("running", 3, unit(2))["completed"], 3)

    def test_extraction_required(self):
        self.assertRaises(
            Hold,
            self.tick,
            "running",
            2,
            Unit(
                UNITS[0],
                "unsupported",
                digest(pack([UNITS[0], "unsupported", "fixture-v1"])),
            ),
        )

    def test_tampered_terminal(self):
        self.tick("failed", 2)
        self.assertRaises(Hold, self.job.receipts, secrets.token_bytes(32), self.anchor)
        p = self.base / "controller" / "terminal"
        original = p.read_bytes()
        p.write_bytes(original.replace(b"failed", b"sealed"))
        self.assertRaises(Hold, self.job.receipts, self.key, self.anchor)
        p.rename(p.with_suffix(".lost"))
        self.assertRaises(Hold, self.job.receipts, self.key, self.anchor)

    def test_missing_or_old_anchor(self):
        old = self.anchor
        self.tick("running", 2, unit(0))
        for bad in (None, old):
            self.assertRaises(
                Hold, self.job.publish, self.key, bad, T + 3, [Tick("running", 3)]
            )
        p = self.base / "controller" / "checkpoint"
        p.rename(p.with_suffix(".lost"))
        self.assertRaises(Hold, self.tick, "running", 3)

    def test_cache_does_not_decide(self):
        raw = self.job.wire.read_bytes()
        self.tick("failed", 2)
        self.job.wire.write_bytes(raw)
        self.assertEqual(self.job.receipts(self.key, self.anchor)[0]["state"], "failed")
        self.assertRaises(Hold, self.tick, "running", 3)

    def test_binding(self):
        wrong = dataclasses.replace(self.job, commitment="different")
        self.assertRaises(
            Hold, wrong.publish, self.key, self.anchor, T + 2, [Tick("running", 2)]
        )

    def test_same_second_batch(self):
        a = self.job.publish(
            self.key,
            self.anchor,
            T + 2,
            [
                Tick("running", 2, (unit(0),)),
                Tick("running", 2, (unit(1),)),
                Tick("failed", 2),
            ],
        )
        self.assertEqual(self.job.receipts(self.key, a)[0]["completed"], 2)

    def test_malformed_updates_preserve_prior(self):
        initial = self.job.wire.read_bytes()
        for bad in [
            Tick("running", True),
            Tick("running", 1.0),
            Tick("prepared", 2),
            Tick("running", 0),
            Tick("running", 2**53),
            Tick("unknown", 1),
            Tick("sealed", 2),
        ]:
            self.assertRaises(
                Hold, self.job.publish, self.key, self.anchor, T + 2, [bad]
            )
        self.assertRaises(Hold, self.tick, "running", 1, unit(0))
        self.assertEqual(initial, self.job.wire.read_bytes())

    def test_stale_caller(self):
        self.tick("running", 241)
        self.assertRaises(Hold, self.tick, "running", 482)
        self.tick("failed", 482)

    def test_resume(self):
        self.tick("running", 2, unit(0))
        resume = {
            "kind": "resume",
            "binding": self.job.registration["binding"],
            "order": True,
            "custody": True,
            "interrupted": True,
            "commitment": self.job.commitment,
            "completed": 1,
            "elapsed": 2,
            "remaining": 260,
        }
        for bad in [
            {"order": 1},
            {"elapsed": 1},
            {"custody": False},
            {"remaining": 7200},
            {"completed": 2},
            {"interrupted": False},
        ]:
            self.assertRaises(
                Hold,
                self.job.publish,
                self.key,
                self.anchor,
                T + 800,
                [Tick("running", 242)],
                resume=resume | bad,
            )
        for invalid in (
            [Tick("running", 2)],
            [Tick("running", 241)],
            [Tick("running", 243)],
            [Tick("running", 242, (unit(1),))],
            [Tick("running", 242), Tick("failed", 242)],
        ):
            self.assertRaises(
                Hold,
                self.job.publish,
                self.key,
                self.anchor,
                T + 800,
                invalid,
                resume=resume,
            )
        a = self.job.publish(
            self.key,
            self.anchor,
            T + 800,
            [Tick("running", 242)],
            resume=resume,
        )
        wire = json.loads(self.job.wire.read_bytes())
        self.assertEqual((wire["completed"], wire["elapsed"]), (1, 242))
        a = self.job.publish(self.key, a, T + 801, [Tick("running", 243, (unit(1),))])
        self.assertEqual(json.loads(self.job.wire.read_bytes())["completed"], 2)
        self.assertRaises(
            Hold, self.job.publish, self.key, a, T + 821, [Tick("running", 263)]
        )

    def test_ceiling(self):
        for t in range(240, 7201, 240):
            self.tick("running", t)
        self.assertRaises(Hold, self.tick, "running", 7201, unit(0))
        self.tick("failed", 7201)
        self.assertEqual(self.job.receipts(self.key, self.anchor)[0]["elapsed"], 7201)

    def test_wrong_directory(self):
        folder = self.job.wire.parent
        saved = folder.with_name("saved")
        folder.rename(saved)
        folder.symlink_to(saved)
        self.assertRaises(Hold, self.tick, "running", 2)

    def test_same_name_replacement(self):
        folder = self.job.wire.parent
        folder.rename(folder.with_name("other"))
        folder.mkdir()
        self.assertRaises(Hold, self.tick, "running", 2)

    def test_hardlink(self):
        os.link(self.job.wire, self.base / "other")
        self.assertRaises(Hold, self.tick, "running", 2)

    def test_nonregular(self):
        self.job.wire.rename(self.base / "moved")
        os.mkfifo(self.job.wire)
        self.assertRaises(Hold, self.tick, "running", 2)

    def test_link(self):
        self.job.wire.rename(self.base / "moved")
        self.job.wire.symlink_to(self.base / "moved")
        self.assertRaises(Hold, self.tick, "running", 2)

    def test_owner_denied(self):
        with patch("os.getuid", return_value=-1):
            self.assertRaises(Hold, self.tick, "running", 2)

    def test_mount_denied(self):
        with patch.object(cosmos_state, "mount", side_effect=[1, 1, 1, 2]):
            self.assertRaises(Hold, self.tick, "running", 2)

    def test_denied(self):
        with patch("os.open", side_effect=PermissionError):
            self.assertRaises(Hold, self.tick, "running", 2)

    def test_write_failure(self):
        before = self.job.wire.read_bytes()
        with patch("os.replace", side_effect=PermissionError):
            self.assertRaises(Hold, self.tick, "running", 2)
        self.assertEqual(before, self.job.wire.read_bytes())
        self.tick("running", 2)

    def test_interrupted_promotion(self):
        before = self.job.wire.read_bytes()
        real = os.replace

        def abort(src, dst, **kw):
            if dst == "job-state.json":
                raise OSError()
            real(src, dst, **kw)

        with patch("os.replace", side_effect=abort):
            self.assertRaises(Hold, self.tick, "running", 2)
        self.assertEqual(before, self.job.wire.read_bytes())
        self.assertRaises(Hold, self.tick, "running", 3)
        self.assertEqual(list(self.job.wire.parent.iterdir()), [self.job.wire])

    def test_two_processes(self):
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(
            max_workers=2, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            jobs = [
                pool.submit(
                    self.job.publish,
                    self.key,
                    self.anchor,
                    T + i,
                    [Tick("running", i, (unit(0),))],
                )
                for i in (2, 3)
            ]
            winners = [j for j in jobs if j.exception() is None]
            self.assertEqual(len(winners), 1)
            self.assertTrue(any(isinstance(j.exception(), Hold) for j in jobs))
            self.anchor = winners[0].result()
        self.tick("running", 4, unit(1))

    def test_durable_rollback(self):
        cp = self.base / "controller" / "checkpoint"
        old = cp.read_bytes()
        self.tick("running", 2, unit(0))
        cp.write_bytes(old)
        self.assertRaises(Hold, self.tick, "running", 3)

    def test_checkpoint_forgery(self):
        cp = self.base / "controller" / "checkpoint"
        raw = cp.read_bytes().replace(b'"completed":0', b'"completed":5')
        cp.write_bytes(raw)
        self.assertRaises(Hold, self.job.receipts, self.key, digest(raw))

    def test_fake_seal(self):
        w = self.job.wire
        w.write_bytes(
            pack(json.loads(w.read_bytes()) | {"state": "sealed", "completed": 5})
        )
        self.assertEqual(self.job.receipts(self.key, self.anchor), ())
        self.assertRaises(Hold, self.tick, "running", 3)

    def test_seal_at_ceiling(self):
        for i in range(240, 7200, 240):
            self.tick("running", i)
        a = self.job.publish(
            self.key,
            self.anchor,
            T + 7200,
            [
                Tick("running", 7200, tuple(unit(i) for i in range(5))),
                Tick("sealed", 7200),
            ],
        )
        self.assertEqual(self.job.receipts(self.key, a)[0]["elapsed"], 7200)

    def test_invalid_registration(self):
        for alias in ["run-00000000000A", "run-../escape", "run-000000000001\n", 123]:
            self.assertRaises(Hold, Job.register, self.base, alias, "test")

    def test_wrong_probe_order(self):
        for mutation in ("false", "old", "reversed"):
            raw = self.job.wire.read_bytes()
            self.job.wire.write_bytes(pack(json.loads(raw) | {"state": mutation}))
            self.assertRaises(Hold, self.tick, "running", 2)
            self.job.wire.write_bytes(raw)

    def test_fresh_process_receipt(self):
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        self.tick("failed", 2)
        with ProcessPoolExecutor(
            max_workers=1, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            proof = pool.submit(self.job.receipts, self.key, self.anchor).result()
            self.assertEqual(proof[0]["state"], "failed")

    def test_lost_ack(self):
        self.job.publish(self.key, self.anchor, T + 2, [Tick("running", 2)])
        self.assertRaises(Hold, self.tick, "running", 3)

    def test_initial_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            j = Job.register(Path(folder), "run-001122334455", "new")
            a = j.publish(self.key, None, T, [Tick("prepared", 0), Tick("failed", 0)])
            self.assertEqual(j.receipts(self.key, a)[0]["completed"], 0)

    def test_invalid_states(self):
        for state in [True, [], "restarted", None]:
            self.assertRaises(Hold, self.tick, state, 2)

    def test_unsupported_not_extraction(self):
        for name in ("mass-c0", "sfr-instant"):
            self.assertRaises(
                Hold,
                self.tick,
                "running",
                2,
                Unit(
                    name,
                    "unsupported",
                    digest(pack([name, "unsupported", "fixture-v1"])),
                ),
            )

    def test_illegal_batch_after_failure(self):
        self.assertRaises(
            Hold,
            self.job.publish,
            self.key,
            self.anchor,
            T + 2,
            [Tick("failed", 2), Tick("running", 2)],
        )
        self.assertEqual(self.job.receipts(self.key, self.anchor), ())

    def test_fresh_heartbeat_cannot_resume(self):
        grant = {
            "kind": "resume",
            "binding": self.job.registration["binding"],
            "order": True,
            "custody": True,
            "interrupted": True,
            "commitment": self.job.commitment,
            "completed": 0,
            "elapsed": 1,
            "remaining": 500,
        }
        for age in [30, 600]:
            self.assertRaises(
                Hold,
                self.job.publish,
                self.key,
                self.anchor,
                T + 1 + age,
                [Tick("running", 241)],
                resume=grant,
            )
        self.job.publish(
            self.key, self.anchor, T + 602, [Tick("running", 241)], resume=grant
        )
