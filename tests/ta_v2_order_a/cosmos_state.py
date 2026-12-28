"""
Script Name  : cosmos_state.py
Description  : COSMOS A synthetic controller. No live adapter, secrets, network or science I/O.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies

Usage
-----
    python -m pytest -q tests/ta_v2_order_a
"""

import fcntl
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

BUNDLE = "8de552a20d53c55c4d38bd60f2c4e950f4a8e6ce26d3ac3e97507fd93fc419b5"
UNITS = ("extraction", "mass-c0", "mass-c1", "sfr-instant", "sfr-100myr")
END = ("sealed", "failed")
WIRE = "job-state.json"
LIMIT = 7200
HEARTBEAT_INTERVAL = 240
MAX = 9007199254740991


class Hold(Exception):
    """Retain evidence and capacity pending reconciliation."""


def need(ok):
    if not ok:
        raise Hold("unconfirmed")


def count(n):
    return type(n) is int and 0 <= n <= MAX


def pack(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def stamp(t):
    need(count(t) and t <= 253402300799)
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def authenticate(key, domain, obj):
    need(type(key) is bytes and len(key) == 32)
    return hmac.digest(key, domain + b"\0" + pack(obj), "sha256").hex()


def verify(key, domain, raw):
    # Canonical byte equality also rejects duplicates, whitespace and trailing bytes.
    try:
        msg, mac = json.loads(raw)
        need(type(msg) is dict and type(mac) is str and pack([msg, mac]) == raw)
        need(hmac.compare_digest(authenticate(key, domain, msg), mac))
        return msg
    except (ValueError, TypeError, RecursionError):
        raise Hold("invalid") from None


def signed(key, domain, msg):
    return pack([msg, authenticate(key, domain, msg)])


@dataclass(frozen=True)
class Unit:
    name: str
    outcome: str
    evidence: str


@dataclass(frozen=True)
class Tick:
    state: str
    elapsed: int
    evidence: tuple = ()


def check_units(items):
    # Fixed, invented oracle for the independent verifier. No count from the producer.
    need(len(items) <= 5)
    for i, item in enumerate(items):
        need(type(item) is Unit and item.name == UNITS[i])
        need(item.outcome == "verified" or (i > 0 and item.outcome == "unsupported"))
        need(item.evidence == digest(pack([UNITS[i], item.outcome, "fixture-v1"])))


def mount(fd):
    # Linux mount IDs distinguish a nested bind even when st_dev is identical.
    for line in Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines():
        if line.startswith("mnt_id:"):
            return int(line.split()[1])
    raise Hold("mount")


DIRECTORY = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY


def identity(fd):
    s = os.fstat(fd)
    need(s.st_uid == os.getuid() and stat.S_ISDIR(s.st_mode))
    return (s.st_dev, s.st_ino, mount(fd), s.st_uid)


def open_folder(stack, root, parts, create=False):
    need(root.is_absolute() and root == root.resolve(strict=True))
    fd = os.open(root, DIRECTORY)
    stack.callback(os.close, fd)
    ids = [identity(fd)]
    for part in parts:
        if create:
            os.mkdir(part, dir_fd=fd)
            os.fsync(fd)
        fd = os.open(part, DIRECTORY, dir_fd=fd)
        stack.callback(os.close, fd)
        ids.append(identity(fd))
        need(ids[-1][2] == ids[0][2])
    return fd, tuple(ids)


def read(fd, name):
    try:
        handle = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    except FileNotFoundError:
        return None
    try:
        st = os.fstat(handle)
        need(stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1)
        need(mount(handle) == mount(fd) and st.st_size <= 8192)
        raw = os.read(handle, 8193)
        need(len(raw) == st.st_size)
        return raw
    finally:
        os.close(handle)


def replace(fd, name, raw):
    temp = ".new-" + secrets.token_hex(12)
    out = os.open(
        temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o666, dir_fd=fd
    )
    try:
        with os.fdopen(out, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, name, src_dir_fd=fd, dst_dir_fd=fd)
        os.fsync(fd)
    finally:
        try:
            os.unlink(temp, dir_fd=fd)
        except FileNotFoundError:
            pass


@dataclass(frozen=True)
class Job:
    root: Path
    run: str
    commitment: str
    public_ids: tuple
    private_ids: tuple

    @classmethod
    def register(cls, root, run, commitment):
        # Caller supplies a fresh disposable job root, never an existing live registration.
        need(type(run) is str and re.fullmatch(r"run-[0-9a-f]{12}", run))
        need(type(commitment) is str and 0 < len(commitment) <= 128)
        with ExitStack() as stack:
            fd, _ = open_folder(stack, root, ())
            need(not os.listdir(fd))
            _, public = open_folder(
                stack, root, ("staging", run, "ops", "cosmos-a"), True
            )
            _, private = open_folder(stack, root, ("controller",), True)
            return cls(root, run, commitment, public, private)

    # Keep the CAB compatibility fixtures, and let the integration insist on
    # evidence computed from the registered synthetic snapshot.
    check_evidence = staticmethod(check_units)

    @property
    def private_parts(self):
        return ("controller",)

    @property
    def wire(self):
        return self.root / "staging" / self.run / "ops" / "cosmos-a" / WIRE

    @property
    def registration(self):
        r = {
            "host": "ml01",
            "run": self.run,
            "phase": "cosmos-a",
            "planned": 5,
            "ceiling": LIMIT,
            "commitment": self.commitment,
            "prior_ok": True,
        }
        binding = digest(
            pack(
                [
                    BUNDLE,
                    r,
                    str(self.wire),
                    self.public_ids,
                    self.private_ids,
                    "initial",
                ]
            )
        )
        return dict(r, binding=binding)

    @contextmanager
    def locked(self):
        try:
            with ExitStack() as stack:
                private, ids = open_folder(stack, self.root, self.private_parts)
                need(ids == self.private_ids)
                fcntl.flock(private, fcntl.LOCK_EX)
                yield stack, private
        except (OSError, RuntimeError):
            raise Hold("storage") from None

    def history(self, fd, key, anchor):
        raw = read(fd, "checkpoint")
        if raw is None:
            need(anchor is None and read(fd, "terminal") is None)
            return None
        need(digest(raw) == anchor)
        old = verify(key, b"checkpoint", raw)
        need(old["binding"] == self.registration["binding"])
        return old

    def receipts(self, key, anchor):
        # A receipt survives replacement, corruption, or loss of the public cache.
        with self.locked() as (_, fd):
            previous = self.history(fd, key, anchor)
            raw = read(fd, "terminal")
            if previous is None or previous["wire"]["state"] not in END:
                need(raw is None)
                return ()
            need(raw is not None)
            proof = verify(key, b"terminal", raw)
            need(pack(proof) == pack(self.proof(previous)))
            # Check completion independently of the public count and terminal label.
            units = [Unit(**obj) for obj in previous["units"]]
            self.check_evidence(units)
            need(count(proof["completed"]) and proof["completed"] == len(units))
            need(count(proof["elapsed"]) and proof["at"] == stamp(previous["epoch"]))
            if proof["state"] == "sealed":
                need(
                    len(units) == len(UNITS)
                    and proof["elapsed"] <= previous["stop"] <= LIMIT
                )
            return (proof,)

    def proof(self, record):
        item = record["wire"]
        return {
            "binding": record["binding"],
            "state": item["state"],
            "at": item["observed"],
            "completed": item["completed"],
            "elapsed": item["elapsed"],
        }

    def publish(self, key, anchor, now, events, *, resume=None):
        """Trusted controller runs once per observed second, batching same-second events."""
        with self.locked() as (stack, fd):
            public, ids = open_folder(
                stack, self.root, ("staging", self.run, "ops", "cosmos-a")
            )
            need(ids == self.public_ids)
            previous = self.history(fd, key, anchor)
            need(read(fd, "terminal") is None)
            need(read(public, WIRE) == (pack(previous["wire"]) if previous else None))
            record = self.advance(previous, now, events, resume)
            raw = pack(record["wire"])
            need(len(raw) <= 4096)
            stored = signed(key, b"checkpoint", record)
            # An ambiguous crash between commits requires reconciliation with the
            # external anchor. No missing or rolled-back checkpoint is a fresh run.
            replace(fd, "checkpoint", stored)
            if record["wire"]["state"] in END:
                replace(fd, "terminal", signed(key, b"terminal", self.proof(record)))
            replace(public, WIRE, raw)
            return digest(stored)

    def advance(self, previous, now, events, resume):
        at = stamp(now)
        need(
            type(events) in (tuple, list)
            and events
            and all(type(e) is Tick and type(e.state) is str for e in events)
        )
        prior = previous["wire"] if previous else None
        state = prior["state"] if prior else None
        elapsed = prior["elapsed"] if prior else 0
        items = [Unit(**row) for row in previous["units"]] if previous else []
        stop = previous["stop"] if previous else LIMIT
        need(state not in END)
        if previous:
            need(previous["epoch"] < now)
            if resume is None:
                need(
                    now - previous["epoch"] <= HEARTBEAT_INTERVAL
                    or events[0].state == "failed"
                )
        if resume is not None:
            # Already checked by the separate order authority. Silence alone is insufficient.
            need(state == "running" and len(items) < 5 and type(resume) is dict)
            # A valid-looking grant cannot authorize a duplicate active writer.
            # This adapter requires an intact prior file. Missing state stays held.
            need(now - previous["epoch"] > 600)
            left = resume.get("remaining")
            # The grant is measured from the last durable charge. The owner may
            # shorten its stop, and the crash tail consumes that grant immediately.
            need(count(left) and HEARTBEAT_INTERVAL < left <= stop - elapsed)
            expected = {
                "kind": "resume",
                "binding": self.registration["binding"],
                "order": True,
                "custody": True,
                "interrupted": True,
                "commitment": self.commitment,
                "completed": len(items),
                "elapsed": elapsed,
                "remaining": left,
            }
            need(pack(resume) == pack(expected))
            stop = elapsed + left
            # Require a recovery-only observation so evidence or a terminal state
            # cannot skip the conservative charge. Later work starts at this tick.
            need(
                len(events) == 1
                and events[0] == Tick("running", elapsed + HEARTBEAT_INTERVAL)
            )
        for e in events:
            need(
                type(e.evidence) is tuple and count(e.elapsed) and e.elapsed >= elapsed
            )
            allowed = {
                None: ("prepared",),
                "prepared": ("running", "failed"),
                "running": ("running", "sealed", "failed"),
            }
            need(e.state in allowed.get(state, ()))
            if e.state == "prepared":
                need(e.elapsed == 0)
            if e.evidence:
                need(e.state == "running" and elapsed < stop)
                items.extend(e.evidence)
                self.check_evidence(items)
            if e.state == "sealed":
                need(len(items) == 5)
            if e.state != "failed":
                need(e.elapsed <= stop)
            if elapsed >= stop:
                need(e.state in END)
            state, elapsed = e.state, e.elapsed
        wire = {
            "schema": 1,
            "host": "ml01",
            "run": self.run,
            "phase": "cosmos-a",
            "state": state,
            "observed": at,
            "heartbeat": at,
            "planned": 5,
            "completed": len(items),
            "produced": 0,
            "verified": 0,
            "elapsed": elapsed,
            "ceiling": LIMIT,
        }
        return {
            "binding": self.registration["binding"],
            "wire": wire,
            "epoch": now,
            "units": [asdict(u) for u in items],
            "stop": stop,
        }
