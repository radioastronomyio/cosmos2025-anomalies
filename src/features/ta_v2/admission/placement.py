#!/usr/bin/env python3
"""
Script Name  : placement.py
Description  : Verify the work tree against an injected mount table and filesystem probe.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

import os
import re
import stat


class Refusal(ValueError):
    """Typed admission refusal carrying exactly one stable reason code, never private values."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


_WORK_BASENAME = "cosmos-p2r07"
_CHILD_KEYS = ("staging_dir", "snapshot_dir", "temporary_dir")


def _components(path):
    if not isinstance(path, str) or not path.startswith("/"):
        raise Refusal("traversal")
    if "\x00" in path:
        raise Refusal("traversal")
    if path == "/":
        return ()
    parts = path.split("/")[1:]
    if any(part in ("", ".", "..") for part in parts):
        raise Refusal("traversal")
    return parts


def _join(parts):
    return "/" + "/".join(parts) if parts else "/"


def _inside(inner, outer):
    return len(inner) > len(outer) and inner[: len(outer)] == outer


def _unescape(raw):
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match.group(1), 8)), raw)


def parse_mountinfo(text):
    entries = []
    for line in text.splitlines():
        tokens = line.split(" ")
        if len(tokens) >= 9 and "-" in tokens[5:]:
            entries.append((tokens[2], _unescape(tokens[4])))
        else:
            raise Refusal("mount_table")
    return entries


def check_placement(config, *, mountinfo_text, probe, minimum_bytes):
    """Admit only the configured work tree on the declared device."""
    if type(minimum_bytes) is not int or minimum_bytes < 0:
        raise Refusal("space_budget")
    p2 = config["p2r07"]
    work = _components(p2["work_root"])
    if not work or work[-1] != _WORK_BASENAME:
        raise Refusal("work_name")
    children = [_components(p2[key]) for key in _CHILD_KEYS]
    targets = [work] + children
    if len({_join(target) for target in targets}) != len(targets):
        raise Refusal("aliasing")
    for child in children:
        if len(child) != len(work) + 1 or child[:-1] != work:
            raise Refusal("not_child")
    for raw in (_components(config["data_root"]), _components(p2["raw_manifest_root"])):
        if raw == work or _inside(work, raw) or _inside(raw, work):
            raise Refusal("raw_overlap")
    mounts = parse_mountinfo(mountinfo_text)
    points = [_components(point) for _, point in mounts]
    parent = work[:-1]
    if points.count(parent) != 1:
        raise Refusal("parent_mount")
    device = mounts[points.index(parent)][0]
    if not re.fullmatch(r"[0-9]+:[0-9]+", device) or device == "0:0":
        raise Refusal("device_mismatch")
    expected = p2.get("expected_device")
    if not isinstance(expected, str) or not expected:
        raise Refusal("device_unset")
    if expected.startswith("UUID="):
        try:
            actual = probe.uuid_for(device)
        except OSError:
            raise Refusal("uuid_mismatch") from None
        if (
            not actual
            or str(actual).removeprefix("UUID=") != expected[5:]
            or not expected[5:]
        ):
            raise Refusal("uuid_mismatch")
    elif device != expected:
        raise Refusal("device_mismatch")
    # A different sibling on the same disk says nothing about this work tree.
    if any(point == work or _inside(point, work) for point in points):
        raise Refusal("nested_mount")
    for depth in range(len(parent)):
        try:
            info = probe.lstat(_join(parent[: depth + 1]))
        except OSError:
            raise Refusal("missing") from None
        if stat.S_ISLNK(info.st_mode):
            raise Refusal("ancestor_link")
        if not stat.S_ISDIR(info.st_mode):
            raise Refusal("missing")
    for target in targets:
        path = _join(target)
        try:
            info = probe.lstat(path)
            if stat.S_ISLNK(info.st_mode):
                raise Refusal("symlink")
            if not stat.S_ISDIR(info.st_mode):
                raise Refusal("missing")
            if not probe.access(path, os.W_OK):
                raise Refusal("not_writable")
            sizes = probe.statvfs(path)
        except OSError:
            raise Refusal("missing") from None
        if sizes.f_bavail * sizes.f_frsize < minimum_bytes:
            raise Refusal("below_minimum")
