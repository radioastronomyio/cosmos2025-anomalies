"""
Script Name  : session.py
Description  : Check session identity, read-only state and privileges using fixed read-only statements.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

from types import MappingProxyType

from .placement import Refusal

DATABASE_NAME = "cosmos2025_v11"
READONLY_USER = "cosmos2025_v11_ro"
# Predefined memberships can confer privileges even with all five flags off.
PREDEFINED_ROLE_ALLOWLIST: frozenset[str] = frozenset()
SCHEMAS = ("analysis", "catalog", "source")
TABLES = (
    "analysis.specz_p2r05_runs",
    "analysis.specz_p2r05_splits",
    "analysis.specz_p2r05_sources",
    "analysis.specz_p2r05_measurements",
    "source.photometry_primary",
    "source.lephare",
    "source.cigale",
)
STATEMENTS = MappingProxyType(
    {
        "identity": "SELECT current_database(), current_user, session_user",
        "show_default_transaction_read_only": "SHOW default_transaction_read_only",
        "show_transaction_read_only": "SHOW transaction_read_only",
        "role_flags": (
            "SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls"
            " FROM pg_catalog.pg_roles WHERE rolname = current_user OR pg_has_role(current_user, oid, 'MEMBER')"
            " ORDER BY rolname"
        ),
        "schema_create": (
            "SELECT r.name, n.oid IS NOT NULL, CASE WHEN n.oid IS NOT NULL THEN"
            " pg_catalog.has_schema_privilege(current_user, n.oid, 'CREATE') END"
            " FROM (VALUES ('analysis'::name), ('catalog'::name), ('source'::name)) AS r(name)"
            " LEFT JOIN pg_catalog.pg_namespace AS n ON n.nspname = r.name ORDER BY r.name"
        ),
        "relation_privileges": (
            "SELECT n.nspname || '.' || c.relname, has_table_privilege(current_user, c.oid, 'SELECT'),"
            " has_table_privilege(current_user, c.oid, 'INSERT'), has_table_privilege(current_user, c.oid, 'UPDATE'),"
            " has_table_privilege(current_user, c.oid, 'DELETE'), has_table_privilege(current_user, c.oid, 'TRUNCATE'),"
            " has_table_privilege(current_user, c.oid, 'REFERENCES'), has_table_privilege(current_user, c.oid, 'TRIGGER')"
            " FROM pg_catalog.pg_class AS c JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace"
            " WHERE n.nspname || '.' || c.relname IN ('analysis.specz_p2r05_runs', 'analysis.specz_p2r05_splits',"
            " 'analysis.specz_p2r05_sources', 'analysis.specz_p2r05_measurements', 'source.photometry_primary',"
            " 'source.lephare', 'source.cigale') ORDER BY 1"
        ),
        "database_create": (
            "SELECT pg_catalog.has_database_privilege(current_user, current_database(), 'CREATE')"
        ),
    }
)


def _rows(cursor, key):
    try:
        cursor.execute(STATEMENTS[key])
        rows = cursor.fetchall()
    except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
        raise Refusal("query_error") from None

    if not isinstance(rows, (list, tuple)) or any(
        not isinstance(row, (list, tuple)) for row in rows
    ):
        raise Refusal("malformed_result")
    return rows


def _single(cursor, key, width):
    rows = _rows(cursor, key)
    if not rows:
        raise Refusal("missing_result")
    if len(rows) != 1 or len(rows[0]) != width:
        raise Refusal("malformed_result")
    return rows[0]


def _check_schemas(rows):
    """Only the legacy catalog can be absent. Require proof even in that case."""
    remaining = set(SCHEMAS)
    for row in rows:
        if len(row) != 3:
            raise Refusal("malformed_result")
        name, present, can_create = row
        if (
            not isinstance(name, str)
            or name not in remaining
            or type(present) is not bool
        ):
            raise Refusal("malformed_result")
        remaining.remove(name)
        if not present:
            if can_create is not None:
                raise Refusal("malformed_result")
            if name != "catalog":
                raise Refusal("schema_missing")
        elif type(can_create) is not bool:
            raise Refusal("malformed_result")
        elif can_create:
            raise Refusal("schema_create")
    if remaining:
        raise Refusal("malformed_result")


def verify_session(connection, config):
    """Observe both read-only settings before inspecting privileges."""
    del config  # The approved database, roles and statements are fixed.
    try:
        cursor = connection.cursor()
    except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
        raise Refusal("query_error") from None
    checks_passed = False
    try:
        row = _single(cursor, "identity", 3)
        if row[0] != DATABASE_NAME:
            raise Refusal("database_mismatch")
        if row[1] != READONLY_USER or row[2] != READONLY_USER:
            raise Refusal("user_mismatch")
        default = _single(cursor, "show_default_transaction_read_only", 1)[0]
        current = _single(cursor, "show_transaction_read_only", 1)[0]
        # A transaction override can hide an unsafe session default.
        if default == "off" and current == "on":
            raise Refusal("read_only_masked")
        if (default, current) != ("on", "on"):
            raise Refusal("read_only_off")
        rows = _rows(cursor, "role_flags")
        names = []
        for row in rows:
            if (
                len(row) != 6
                or not isinstance(row[0], str)
                or not row[0]
                or any(not isinstance(flag, bool) for flag in row[1:])
            ):
                raise Refusal("malformed_result")
            names.append(row[0])
            if row[0].startswith("pg_") and row[0] not in PREDEFINED_ROLE_ALLOWLIST:
                raise Refusal("member_privilege")
            if any(row[1:]):
                raise Refusal(
                    "role_privilege" if row[0] == READONLY_USER else "member_privilege"
                )
        if len(names) != len(set(names)) or READONLY_USER not in names:
            raise Refusal("malformed_result")
        _check_schemas(_rows(cursor, "schema_create"))
        rows = _rows(cursor, "relation_privileges")
        names = set()
        for row in rows:
            if (
                len(row) != 8
                or not isinstance(row[0], str)
                or not isinstance(row[1], bool)
                or any(not isinstance(flag, bool) for flag in row[2:])
            ):
                raise Refusal("malformed_result")
            names.add(row[0])
            if not row[1]:
                raise Refusal("table_select")
            if any(row[2:]):
                raise Refusal("table_write")
        if len(rows) != len(names) or names != set(TABLES):
            raise Refusal("malformed_result")
        can_create = _single(cursor, "database_create", 1)[0]
        if type(can_create) is not bool:
            raise Refusal("malformed_result")
        if can_create:
            raise Refusal("database_create")
        checks_passed = True
    finally:
        try:
            cursor.close()
        except Exception:  # noqa: BLE001 - never expose driver or injected probe diagnostics
            # Preserve the original refusal if cleanup also fails.
            if checks_passed:
                raise Refusal("query_error") from None
