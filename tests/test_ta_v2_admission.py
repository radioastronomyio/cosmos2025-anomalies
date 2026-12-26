#!/usr/bin/env python3
"""
Script Name  : test_ta_v2_admission.py
Description  : Exercise synthetic admission checks without a database or live storage.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.features.ta_v2.admission.environment import (
    LIBPQ_NAMES,
    build_analyst_environment,
    check_destination,
)
from src.features.ta_v2.admission.placement import Refusal, check_placement


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import builtins
    import io
    import socket
    import psycopg

    def forbidden(*args, **kwargs):
        raise AssertionError("no live connections")

    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(psycopg, "connect", forbidden)
    for module in (builtins, io):
        original = module.open

        def guard(file, *args, _original=original, **kwargs):
            if isinstance(file, (str, os.PathLike)):
                assert Path(file).parts[1:2] not in [("mnt",), ("proc",)]
            return _original(file, *args, **kwargs)

        monkeypatch.setattr(module, "open", guard)


class FixtureProbe:
    lstat = staticmethod(os.lstat)

    def __init__(self):
        self.blocked = set()
        self.space = {}

    def access(self, path, mode):
        assert mode == os.W_OK
        return path not in self.blocked

    def statvfs(self, path):
        return SimpleNamespace(f_bavail=self.space.get(path, 100), f_frsize=1)

    def uuid_for(self, device):
        assert device == "259:7"
        return "deadbeef-0000-4444-8800-0123456789ab"


def mount(path, device="259:7"):
    name = str(path).replace(" ", r"\040")
    return f"20 8 {device} / {name} rw - ext4 /dev/fake rw\n"


def tree(parent, basename="cosmos-p2r07"):
    work = parent / basename
    p = {
        "work_root": str(work),
        "expected_device": "259:7",
        "raw_manifest_root": str(parent / "raw-manifest"),
    }
    for key, name in zip(
        ("staging_dir", "snapshot_dir", "temporary_dir"), ("staging", "snapshot", "tmp")
    ):
        folder = work / name
        folder.mkdir(parents=True)
        p[key] = str(folder)
    return {"p2r07": p, "data_root": str(parent / "raw")}


@pytest.fixture
def placement(tmp_path):
    parent = tmp_path / "test disk"
    cfg = tree(parent)
    return dict(
        config=cfg,
        mountinfo_text=mount(parent),
        probe=FixtureProbe(),
        minimum_bytes=100,
    )


def test_accept_exact_layout_and_uuid(placement):
    root = Path(placement["config"]["p2r07"]["work_root"])
    root.with_name("cosmos-p2r07-old").mkdir()
    check_placement(**placement)
    placement["config"]["p2r07"]["expected_device"] = "UUID=" + placement[
        "probe"
    ].uuid_for("259:7")
    check_placement(**placement)


def refuse(placement, code):
    with pytest.raises(Refusal) as exc:
        check_placement(**placement)
    assert exc.value.code == code


def test_prefix_sibling(placement):
    # All children and device readings are valid. Only the final root component differs.
    parent = Path(placement["config"]["p2r07"]["work_root"]).parent
    placement["config"] = tree(parent, "cosmos-p2r07-old")
    refuse(placement, "work_name")


def test_ancestor_link(placement):
    parent = Path(placement["config"]["p2r07"]["work_root"]).parent
    moved = parent.rename(parent.with_name("elsewhere"))
    parent.symlink_to(moved, target_is_directory=True)
    refuse(placement, "ancestor_link")


def test_staging_link(placement):
    cfg = placement["config"]
    folder = Path(cfg["p2r07"]["staging_dir"])
    folder.rename(folder.with_name("saved"))
    Path(cfg["data_root"]).mkdir()
    folder.symlink_to(cfg["data_root"], target_is_directory=True)
    refuse(placement, "symlink")


@pytest.mark.parametrize("key", ["temporary_dir", "work_root"])
def test_nested_mount(placement, key):
    placement["mountinfo_text"] += mount(placement["config"]["p2r07"][key])
    refuse(placement, "nested_mount")


@pytest.mark.parametrize(
    "device,code",
    [
        ("259:1", "device_mismatch"),
        ("UUID=123", "uuid_mismatch"),
        (None, "device_unset"),
        ("", "device_unset"),
    ],
)
def test_device(placement, device, code):
    placement["config"]["p2r07"]["expected_device"] = device
    refuse(placement, code)


def test_missing_device(placement):
    placement["config"]["p2r07"].pop("expected_device")
    refuse(placement, "device_unset")


def test_missing_snapshot(placement):
    path = Path(placement["config"]["p2r07"]["snapshot_dir"])
    path.rename(path.with_name("moved"))
    refuse(placement, "missing")


def test_duplicate_child(placement):
    p = placement["config"]["p2r07"]
    p["temporary_dir"] = p["staging_dir"]
    refuse(placement, "aliasing")


def test_traversal(placement):
    placement["config"]["p2r07"]["staging_dir"] += "/../tmp"
    refuse(placement, "traversal")


@pytest.mark.parametrize(
    "key", ["work_root", "staging_dir", "snapshot_dir", "temporary_dir"]
)
def test_space_and_write(placement, key):
    path = placement["config"]["p2r07"][key]
    probe = placement["probe"]
    probe.blocked.add(path)
    refuse(placement, "not_writable")
    probe.blocked.clear()
    probe.space[path] = 99
    refuse(placement, "below_minimum")


@pytest.mark.parametrize("key", ["data_root", "raw_manifest_root"])
def test_protected(placement, key):
    cfg = placement["config"]
    p = cfg["p2r07"]
    (cfg if key == "data_root" else p)[key] = p["work_root"]
    refuse(placement, "raw_overlap")


NAMES = {
    "host_env": "PGSQL01_HOST",
    "port_env": "PGSQL01_PORT",
    "database_env": "PGSQL01_COSMOS2025_V11_DB",
    "user_env": "PGSQL01_COSMOS2025_V11_USER",
    "password_env": "PGSQL01_COSMOS2025_V11_PASSWORD",
}
MINIMAL = {"PATH": "/fiction/bin", "LANG": "C", "HOME": "/fiction/home"}
ANALYST = dict(
    zip(NAMES.values(), ("192.0.2.8", "5432", "fake-db", "fake-operator", "fake=pw"))
)
HANDOFF = "\n# Invented assignments only\n" + "\n".join(
    f"{k}={v}" for k, v in ANALYST.items()
)


@pytest.fixture
def config(placement):
    cfg = placement["config"]
    cfg["database"] = {"runtime_v11": NAMES.copy()}
    cfg["p2r07"].update(expected_host=ANALYST["PGSQL01_HOST"], expected_port=5432)
    return cfg


def test_environment_is_fresh_and_sanitized(config, monkeypatch):
    import json

    monkeypatch.setenv("PGHOST", "outside-fixture")
    child, record = build_analyst_environment(
        HANDOFF, dict(MINIMAL, EXTRA="ignored"), config
    )
    assert child == {**ANALYST, **MINIMAL}
    assert record
    for private in list(ANALYST.values())[2:]:
        assert private not in json.dumps(record)
    check_destination(child, config)


@pytest.mark.parametrize(
    "name",
    sorted(
        LIBPQ_NAMES
        | set(NAMES.values())
        | {"DOPPLER_CONFIG", "PGSQL01_ADMIN_PASSWORD", "PGSQL01_ADMIN_OTHER"}
    ),
)
def test_inherited_override(config, name):
    with pytest.raises(Refusal) as exc:
        build_analyst_environment(HANDOFF, {**MINIMAL, name: ""}, config)
    assert exc.value.code.startswith("inherited_")


def test_distinct_override_reasons(config):
    reasons = []
    for name in [
        "PGHOST",
        "PGOPTIONS",
        "PGSERVICE",
        "PGPASSFILE",
        "PGSQL01_ADMIN_PASSWORD",
        "PGSQL01_HOST",
    ]:
        with pytest.raises(Refusal) as error:
            build_analyst_environment(HANDOFF, {**MINIMAL, name: "shadow"}, config)
        reasons.append(error.value.code)
    assert len(set(reasons)) == len(reasons)


@pytest.mark.parametrize(
    "text,code",
    [
        (HANDOFF + "\nPGSQL01_HOST=shadow", "duplicate"),
        (HANDOFF + "\nEXTRA=unknown", "unknown"),
        (HANDOFF.replace("fake=pw", ""), "empty"),
        (HANDOFF.rsplit("\n", 1)[0], "missing"),
        (HANDOFF + "\nBROKEN", "malformed"),
    ],
)
def test_bad_handoff(config, text, code):
    with pytest.raises(Refusal) as exc:
        build_analyst_environment(text, MINIMAL, config)
    assert exc.value.code == code


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("HOST", "192.0.2.9", "wrong_host"),
        ("HOST", "fixture-server", "host_name"),
        ("HOST", "192.0.2.8 ", "host_space"),
        ("PORT", "05432", "port_zero_pad"),
        ("PORT", "5432 ", "port_space"),
        ("PORT", "0", "port_range"),
        ("PORT", "65536", "port_range"),
        ("PORT", "+5432", "port_syntax"),
        ("PORT", "５４３２", "port_syntax"),
        ("PORT", "5433", "wrong_port"),
        ("PORT", "9" * 5000, "port_range"),
    ],
)
def test_destination(config, field, value, code):
    with pytest.raises(Refusal) as exc:
        check_destination({**ANALYST, "PGSQL01_" + field: value}, config)
    assert exc.value.code == code


@pytest.mark.parametrize("name", ["PGSQL01_HOST", "PGSQL01_PORT"])
def test_expected_values_never_fill_missing_fields(config, name):
    with pytest.raises(Refusal):
        check_destination({k: v for k, v in ANALYST.items() if k != name}, config)


def test_config_cannot_alias_an_admin_name(config):
    config["database"]["runtime_v11"]["host_env"] = "PGSQL01_ADMIN_HOST"
    with pytest.raises(Refusal, match="analyst_names"):
        build_analyst_environment(HANDOFF, MINIMAL, config)
