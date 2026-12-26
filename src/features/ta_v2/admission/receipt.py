"""
Script Name  : receipt.py
Description  : Run the injected checks in order and save a fresh redacted receipt.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

import hashlib
import json
from datetime import UTC

from .environment import LIBPQ_NAMES, build_analyst_environment, check_destination
from .placement import Refusal, check_placement
from .session import verify_session

RECEIPT_SCHEMA = "cosmos.ta_v2.admission-receipt/1"
CHECK_FAILED = "p2r07_receipt_check_failed"
RECEIPT_EXISTS = "p2r07_receipt_path_collision"
STAGES = ("placement", "environment", "destination", "session")

# External exceptions cannot supply their own text to the receipt.
_KNOWN = (
    "aliasing",
    "analyst_names",
    "ancestor_link",
    "base_missing",
    "below_minimum",
    "close_failed",
    "connection_failed",
    "database_create",
    "database_mismatch",
    "dest_missing",
    "device_mismatch",
    "device_unset",
    "duplicate",
    "empty",
    "host_name",
    "host_space",
    "inherited_admin",
    "inherited_doppler",
    "malformed",
    "malformed_result",
    "member_privilege",
    "missing",
    "missing_result",
    "mount_table",
    "nested_mount",
    "not_child",
    "not_writable",
    "parent_mount",
    "port_range",
    "port_space",
    "port_syntax",
    "port_zero_pad",
    "query_error",
    "raw_overlap",
    "read_only_masked",
    "read_only_off",
    "role_privilege",
    "schema_create",
    "schema_missing",
    "space_budget",
    "symlink",
    "table_select",
    "table_write",
    "traversal",
    "unknown",
    "user_mismatch",
    "utc_required",
    "uuid_mismatch",
    "work_name",
    "wrong_host",
    "wrong_port",
)
_KNOWN = frozenset(_KNOWN) | {
    "inherited_" + key.lower()
    for key in LIBPQ_NAMES
    | {
        "PGSQL01_HOST",
        "PGSQL01_PORT",
        "PGSQL01_COSMOS2025_V11_DB",
        "PGSQL01_COSMOS2025_V11_USER",
        "PGSQL01_COSMOS2025_V11_PASSWORD",
    }
}


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def admit(
    config,
    *,
    receipt_path,
    revision,
    mountinfo_text,
    probe,
    minimum_bytes,
    handoff_text,
    inherited_env,
    connection_factory,
    now,
):
    """Use only injected inputs and write a new, redacted receipt."""
    if now.utcoffset() is None:
        raise Refusal("utc_required")
    try:
        with open(receipt_path, "x", encoding="utf-8", newline="\n") as handle:
            payload = {
                "schema": RECEIPT_SCHEMA,
                "generated_at": now.astimezone(UTC)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z"),
                "revision": revision,
                "config_digest": hashlib.sha256(
                    _canonical(config).encode("utf-8")
                ).hexdigest(),
                "expected_host": config["p2r07"]["expected_host"],
                "expected_port": config["p2r07"]["expected_port"],
                "statuses": _checks(
                    config,
                    mountinfo_text,
                    probe,
                    minimum_bytes,
                    handoff_text,
                    inherited_env,
                    connection_factory,
                ),
            }
            handle.write(_canonical(payload) + "\n")
    except FileExistsError:
        raise Refusal(RECEIPT_EXISTS) from None
    return payload


def _checks(
    config,
    mountinfo_text,
    probe,
    minimum_bytes,
    handoff_text,
    inherited_env,
    connection_factory,
):
    statuses = []
    child = None
    for stage in STAGES:
        try:
            if stage == "placement":
                check_placement(
                    config,
                    mountinfo_text=mountinfo_text,
                    probe=probe,
                    minimum_bytes=minimum_bytes,
                )
            elif stage == "environment":
                child, _ = build_analyst_environment(
                    handoff_text, inherited_env, config
                )
            elif stage == "destination":
                check_destination(child, config)
            else:
                try:
                    connection = connection_factory(child)
                except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
                    raise Refusal("connection_failed") from None
                session_passed = False
                try:
                    verify_session(connection, config)
                    session_passed = True
                finally:
                    try:
                        connection.close()
                    except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
                        if session_passed:
                            raise Refusal("close_failed") from None
            statuses.append({"stage": stage, "status": "pass", "reason_code": None})
        except Refusal as refusal:
            statuses.append(
                {
                    "stage": stage,
                    "status": "refused",
                    "reason_code": refusal.code
                    if isinstance(refusal.code, str) and refusal.code in _KNOWN
                    else CHECK_FAILED,
                }
            )
        except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
            statuses.append(
                {"stage": stage, "status": "refused", "reason_code": CHECK_FAILED}
            )
        else:
            continue
        break
    for stage in STAGES[len(statuses) :]:
        statuses.append({"stage": stage, "status": "skipped", "reason_code": None})
    return statuses
