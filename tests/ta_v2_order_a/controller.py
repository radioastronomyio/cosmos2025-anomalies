"""
Script Name  : controller.py
Description  : Trusted, synthetic Order A coordinator. The caller owns the clock, key and anchor.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

import fcntl
import json
import os
import re
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path

from src.features.ta_v2.admission.placement import check_placement

from .cosmos_state import (
    END,
    HEARTBEAT_INTERVAL,
    UNITS,
    Hold,
    Job,
    Tick,
    Unit,
    count,
    digest,
    need,
    open_folder,
    pack,
    read,
    replace,
    signed,
    verify,
)
from .disclosure import order_a_release
from .verification import attest, determine, inspect


def create(fd, name, raw):
    # A new proof must not overwrite an orphan from a previous interrupted write.
    h = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o666, dir_fd=fd
    )
    with os.fdopen(h, "wb") as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    os.fsync(fd)


def snapshot(fd):
    raw = read(fd, "synthetic.json")
    need(raw is not None)
    data = json.loads(raw)
    need(pack(data) == raw)
    inspect(data)
    return data


@dataclass(frozen=True)
class Integrated(Job):
    snapshot_ids: tuple

    @property
    def private_parts(self):
        return ("staging", self.run, "controller")

    @property
    def registration(self):
        r = super().registration
        r["binding"] = digest(pack([r["binding"], self.snapshot_ids]))
        return r

    @contextmanager
    def storage(self):
        with ExitStack() as stack:
            fd, ids = open_folder(stack, self.root, ("snapshot", self.run))
            need(ids == self.snapshot_ids)
            yield fd

    def verified(self, n):
        if n == 0:
            return ()
        need(1 <= n <= 5)
        with self.storage() as fd:
            rows = snapshot(fd)
            claims = []
            for i in range(1, n):
                raw = read(fd, f"claim-{i}")
                need(raw is not None)
                obj = json.loads(raw)
                need(pack(obj) == raw)
                claims.append(obj)
            # Include both fresh TLS observations and the admission digest
            # in every verified unit. Loss or substitution invalidates replay.
            raw = read(fd, "sessions")
            need(raw is not None)
            evidence = json.loads(raw)
            need(
                pack(evidence) == raw
                and set(evidence) == {"protocols", "admission", "verified"}
            )
            need(evidence["verified"] is True and len(evidence["protocols"]) == 2)
            need(all(t in ("TLSv1.2", "TLSv1.3") for t in evidence["protocols"]))
            need(re.fullmatch("[a-f0-9]{64}", evidence["admission"]))
            bound = digest(pack([self.registration["binding"], digest(raw)]))
            return attest(bound, rows, claims)

    def check_evidence(self, items):
        need(tuple(items) == self.verified(len(items)))


class Controller:
    """Registration and external anchors are retained by the simulated operator.

    Only drive() receives callbacks. They supply proposed data, never a verified
    count, the signing key, a release decision, or an independent verdict.
    """

    def __init__(self, job, vault, vault_ids, key):
        self.job, self.vault, self.vault_ids, self.key = job, vault, vault_ids, key
        self.binding = job.registration["binding"]

    @classmethod
    def register(cls, adapter, vault, run, key, clock):
        need(type(run) is str and re.fullmatch(r"run-[a-f0-9]{12}", run))
        need(count(clock) and type(key) is bytes and len(key) == 32)
        cfg = adapter.bind()
        check_placement(
            cfg,
            **{
                k: adapter.args[k] for k in ("probe", "mountinfo_text", "minimum_bytes")
            },
        )
        root = Path(cfg["p2r07"]["work_root"])
        need(not (root.is_relative_to(vault) or vault.is_relative_to(root)))
        with ExitStack() as stack:
            v, vid = open_folder(stack, vault, ())
            fcntl.flock(v, fcntl.LOCK_EX)
            need(not os.listdir(v))
            # Lock the alias before setup. Any partial setup needs reconciliation.
            create(
                v,
                "reservation",
                signed(key, b"reservation", {"run": run, "clock": clock}),
            )
            for component in ("snapshot", "staging"):
                fd, _ = open_folder(stack, root, (component,))
                os.mkdir(run, dir_fd=fd)
                os.fsync(fd)
            _, snap = open_folder(stack, root, ("snapshot", run))
            stage, _ = open_folder(stack, root, ("staging", run))
            for part in ("ops", "controller"):
                os.mkdir(part, dir_fd=stage)
            os.fsync(stage)
            ops, _ = open_folder(stack, root, ("staging", run, "ops"))
            os.mkdir("cosmos-a", dir_fd=ops)
            os.fsync(ops)
            _, p = open_folder(stack, root, ("staging", run, "ops", "cosmos-a"))
            _, q = open_folder(stack, root, ("staging", run, "controller"))
            commit = digest(
                pack(
                    [
                        cfg,
                        clock,
                        adapter.args["revision"],
                        os.getuid(),
                        vid,
                        "synthetic-v1",
                    ]
                )
            )
            job = Integrated(root, run, commit, p, q, snap)
            obj = cls(job, vault, vid, key)
            create(
                v,
                "registration",
                signed(key, b"registration", {"binding": obj.binding, "clock": clock}),
            )
            create(
                v,
                "anchor",
                signed(key, b"anchor", {"binding": obj.binding, "tip": None}),
            )
            obj.clock = clock
            return obj

    @contextmanager
    def exclusive(self):
        try:
            with ExitStack() as stack:
                v, ids = open_folder(stack, self.vault, ())
                need(ids == self.vault_ids)
                fcntl.flock(v, fcntl.LOCK_EX | fcntl.LOCK_NB)
                reg = verify(self.key, b"registration", read(v, "registration"))
                need(reg == {"binding": self.binding, "clock": self.clock})
                need(
                    verify(self.key, b"reservation", read(v, "reservation"))
                    == {"run": self.job.run, "clock": self.clock}
                )
                ack = verify(self.key, b"anchor", read(v, "anchor"))
                need(ack["binding"] == self.binding)
                yield v, ack["tip"]
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):
            raise Hold("reconcile") from None

    def previous(self, tip):
        with self.job.locked() as (_, fd):
            old = self.job.history(fd, self.key, tip)
            if old:
                self.job.check_evidence([Unit(**u) for u in old["units"]])
            return old

    def update(self, v, tip, epoch, events, resume=None):
        new = self.job.publish(self.key, tip, epoch, events, resume=resume)
        replace(
            v,
            "anchor",
            signed(self.key, b"anchor", {"binding": self.binding, "tip": new}),
        )
        return new

    def result(self):
        with self.exclusive() as (_, tip):
            prior = self.previous(tip)
            need(prior is not None)
            proofs = self.job.receipts(self.key, tip)
            return {
                "held": True,
                "proofs": proofs,
                "completed": len(prior["units"]),
                "elapsed": prior["wire"]["elapsed"],
            }

    def drive(self, adapter, supply, events, calculate=determine, grant=None):
        """Injected clock events drive the rehearsal. Batch all events of a tick."""
        with self.exclusive() as (v, tip):
            old = self.previous(tip)
            if old is None:
                need(grant is None and adapter is not None)
                tip = self.update(v, tip, self.clock, [Tick("prepared", 0)])
                old = self.previous(tip)
            else:
                need(grant is not None and old["wire"]["state"] == "running")
                # Resume from a committed extraction only. No new connection or redraw.
                need(len(old["units"]) >= 1 and adapter is None and supply is None)
            n = len(old["units"])
            stop = old["stop"]
            previous_time = old["epoch"]
            charged = old["wire"]["elapsed"]
            for now, actions in events:
                need(
                    count(now)
                    and now > previous_time
                    and type(actions) is tuple
                    and actions
                )
                if grant is not None:
                    need(actions == ("resume",))
                    tip = self.update(
                        v,
                        tip,
                        now,
                        [Tick("running", charged + HEARTBEAT_INTERVAL)],
                        resume=grant,
                    )
                    old = self.previous(tip)
                    stop = old["stop"]
                    charged = old["wire"]["elapsed"]
                    previous_time = now
                    grant = None
                    continue
                cost = charged + now - previous_time
                ticks = []
                try:
                    need(now - previous_time <= HEARTBEAT_INTERVAL and cost <= stop)
                    for action in actions:
                        need(not ticks or ticks[-1].state != "sealed")
                        if action == "seal":
                            need(n == 5)
                            self.job.verified(5)
                            ticks.append(Tick("sealed", cost))
                            continue
                        need(cost < stop)
                        if action == "admit":
                            need(old["wire"]["state"] == "prepared" and not ticks)
                            need(
                                digest(
                                    pack(
                                        [
                                            adapter.bind(),
                                            self.clock,
                                            adapter.args["revision"],
                                            os.getuid(),
                                            self.vault_ids,
                                            "synthetic-v1",
                                        ]
                                    )
                                )
                                == self.job.commitment
                            )
                            adapter.admission()
                            ticks.append(Tick("running", cost))
                            continue
                        need(old["wire"]["state"] == "running" or ticks)
                        if action == "heartbeat":
                            ticks.append(Tick("running", cost))
                            continue
                        need(n < 5 and action == UNITS[n])
                        with self.job.storage() as fd:
                            if n == 0:
                                with adapter.extraction() as connection:
                                    rows = supply(connection)
                                    inspect(rows)
                                    create(fd, "synthetic.json", pack(rows))
                                need(adapter.phase == "consumed")
                                create(
                                    fd,
                                    "sessions",
                                    pack(
                                        {
                                            "protocols": adapter.protocols,
                                            "admission": digest(adapter.receipt),
                                            "verified": True,
                                        }
                                    ),
                                )
                            else:
                                result = calculate(snapshot(fd), n - 1)
                                create(fd, f"claim-{n}", pack(result))
                        verified = self.job.verified(n + 1)
                        ticks.append(Tick("running", cost, (verified[-1],)))
                        n += 1
                except Exception:  # noqa: BLE001 - fail closed without exposing driver or producer errors
                    # Keep earlier verified work, never excuse a failed or late unit.
                    ticks = [t for t in ticks if t.state != "sealed"] + [
                        Tick("failed", cost)
                    ]
                tip = self.update(v, tip, now, ticks)
                if ticks[-1].state in END:
                    return ticks[-1].state
                old = self.previous(tip)
                charged, previous_time = cost, now
            need(grant is None)
            return "interrupted"

    def report(self):
        with self.exclusive() as (_, tip):
            proof = self.job.receipts(self.key, tip)
            need(len(proof) == 1 and proof[0]["state"] == "sealed")
            with self.job.storage() as fd:
                rows = snapshot(fd)
            return order_a_release(rows)
