<!--
---
title: "Development admission checks"
description: "The package checks a supplied work tree, analyst settings, destination and session before development work can begin. It contains no live launcher."
author: "VintageDon (https://github.com/vintagedon/)"
date: "2026-12-26"
version: "1.1"
status: "Active"
tags:
  - type: directory-readme
  - domain: documentation
---
-->

# Development admission checks

The package checks a supplied work tree, analyst settings, destination and session before development work can begin. It contains no live launcher.

## Scope and use

`admit` in [receipt.py](receipt.py) takes a trusted configuration mapping,
a Git revision, a timezone-aware timestamp, a fresh receipt path outside the
input trees and injected adapters. It runs the following checks in order.

1. [Placement](placement.py) takes mount information, an injected filesystem
   probe and a nonnegative byte minimum. The probe provides `lstat`,
   `statvfs`, `access` for effective write access, and `uuid_for` for UUID
   comparisons. File system paths are absolute. An exact parent mount,
   a work root named `cosmos-p2r07` and three distinct direct children must
   agree with the configuration. The two raw trees stay separate.
2. [Environment](environment.py) accepts five named settings from handoff
   text plus `PATH`, `LANG` and `HOME` from the caller. Additional inherited
   settings never enter the child mapping. Preexisting connection, admin
   or Doppler settings trigger refusal even when empty. `LIBPQ_NAMES` pins
   the [PostgreSQL 19 environment names](https://www.postgresql.org/docs/19/libpq-envars.html).
3. [Destination](environment.py) compares the literal IPv4 address and
   canonical decimal port to the two expected values. There is no DNS lookup.
4. [Session](session.py) calls a supplied connection factory with exactly
   the clean mapping. The factory must open a fresh connection without
   options or preliminary statements. It must never reuse a connection.
   Both users must be `cosmos2025_v11_ro` on `cosmos2025_v11`. Both
   read-only settings must already be on. The fixed checks below also
   cover membership, schema and database privileges, and all seven inputs.

The caller supplies a verified major:minor string or `UUID=<filesystem UUID>`
at dispatch. The [checked-in configuration](../../../../configs/data_paths.yaml)
leaves `p2r07.expected_device` null, which refuses admission. No fallback is
attempted. A caller must supply the actual filesystem data, byte budget,
effective identity, freshly checked analyst handoff and adapter behavior
under a separate order. These tests use temporary directories and scripted
responses only.

## What the receipt means

Cleanup errors refuse an otherwise successful check. An earlier refusal
retains its reason if closing the cursor or connection also fails.
Read the `statuses` array before proceeding. All four stages must pass.
A refusal stops the chain and marks the remaining entries skipped.
An existing receipt is never overwritten. Treat a missing, partial,
malformed or incompatible receipt as failure. The serialized JSON records
the schema, UTC time, supplied revision, SHA-256 of compact sorted
configuration JSON, expected destination, stage states and fixed reasons.
Only configuration goes into the digest. Keep handoff text, user-supplied
secrets, filesystem paths, query text and exception details out of the report.

The CAB job-state contract remains separate. This package does not publish a
heartbeat. Order A owns the partition checks, extraction controls and decisions
about transport encryption. A passing receipt grants no data access.

## Reason codes

| Code | Interpretation and operator check |
|---|---|
| `work_name`, `not_child`, `aliasing` | Verify the exact work directory name, direct parents and distinct destinations. |
| `traversal`, `raw_overlap` | Use canonical absolute components and keep both protected trees disjoint. |
| `ancestor_link`, `symlink` | Inspect ancestors and targets for symbolic links. |
| `missing` | Placement could not verify an existing directory or obtain space readings. At the environment stage, a required handoff key is absent. |
| `not_writable`, `below_minimum`, `space_budget` | Check effective write permission, available bytes and the supplied minimum. |
| `mount_table`, `parent_mount`, `nested_mount` | Check the supplied mount data, unique parent mount and any mount at or below the work root. |
| `device_unset` | No expected device was supplied. Obtain an independently verified identity before dispatch. |
| `device_mismatch`, `uuid_mismatch` | The mount device or filesystem UUID could not be matched. |
| `base_missing`, `analyst_names` | Supply the minimal base variables and restore the approved five configuration names. |
| `inherited_admin`, `inherited_doppler` | The caller inherited an administrator or Doppler setting. Check how the process started. |
| `inherited_<name>` | The caller inherited the indicated analyst or libpq name. The suffix is its lowercase spelling from the fixed lists below. No value is recorded. |
| `malformed`, `unknown`, `duplicate`, `empty` | Check assignment syntax, exact names, uniqueness and nonempty values. |
| `dest_missing`, `host_space`, `host_name`, `wrong_host` | Verify both input fields, whitespace, numeric address format and literal address match. |
| `port_space`, `port_syntax`, `port_zero_pad` | Check whitespace, ASCII digits and absence of leading zeroes. |
| `port_range`, `wrong_port` | Verify the range 1–65535 and the exact expected port. |
| `database_mismatch`, `user_mismatch` | Verify the database, session identity and effective identity. |
| `read_only_masked` | The transaction is read-only but the default is off. Establish the correct connection default before retrying. |
| `read_only_off` | The required read-only settings are not both on. |
| `role_privilege`, `member_privilege` | Check the five role flags and membership in predefined roles. |
| `database_create` | The analyst has CREATE on the database. |
| `schema_missing` | The server reports a required v1.1 schema absent. |
| `schema_create` | The analyst has CREATE in a protected schema. |
| `table_select`, `table_write` | A required relation lacks SELECT or grants a checked write privilege. |
| `query_error`, `missing_result`, `malformed_result` | Verify the cursor and required results. Missing, duplicate, null or incomplete evidence never passes. |
| `connection_failed`, `close_failed` | The injected factory or connection close failed. |
| `p2r07_receipt_check_failed` | A check returned an unexpected error. Inspect a controlled reproduction without publishing private details. |
| `p2r07_receipt_path_collision`, `utc_required` | The output already exists or the timestamp has no offset. No new receipt was written. |

Each forbidden fixed variable produces its own `inherited_` code.

```text
PGAPPNAME PGCHANNELBINDING PGCLIENTENCODING PGCONNECT_TIMEOUT
PGDATABASE PGDATESTYLE PGGEQO PGGSSDELEGATION
PGGSSENCMODE PGGSSLIB PGHOST PGHOSTADDR
PGKRBSRVNAME PGLOADBALANCEHOSTS PGLOCALEDIR PGMAXPROTOCOLVERSION
PGMINPROTOCOLVERSION PGOAUTHCAFILE PGOPTIONS PGPASSFILE
PGPASSWORD PGPORT PGREQUIREAUTH PGREQUIREPEER
PGREQUIRESSL PGSERVICE PGSERVICEFILE PGSSLCERT
PGSSLCERTMODE PGSSLCOMPRESSION PGSSLCRL PGSSLCRLDIR
PGSSLKEY PGSSLMAXPROTOCOLVERSION PGSSLMINPROTOCOLVERSION PGSSLMODE
PGSSLNEGOTIATION PGSSLROOTCERT PGSSLSNI PGSYSCONFDIR
PGTARGETSESSIONATTRS PGTZ PGUSER
PGSQL01_HOST PGSQL01_PORT PGSQL01_COSMOS2025_V11_DB
PGSQL01_COSMOS2025_V11_USER PGSQL01_COSMOS2025_V11_PASSWORD
```

## Evidence read by the session check

[Project state](../../../../docs/project-state.md) at `0d66267` supplies the
relation names. The checker requires SELECT and refuses INSERT, UPDATE,
DELETE, TRUNCATE, REFERENCES and TRIGGER on each. The [v1.1 inventory](../../../../docs/project-state.md#verified-v11-source-mirror)
requires `analysis` and `source`. The older database uses `catalog`. The
left join returns one row for each name. Only `catalog` may be absent,
and only when the row reports false for presence and NULL for CREATE.
Missing or duplicate rows fail. Every present schema and the current
database must report false for CREATE.

[PostgreSQL's MEMBER test](https://www.postgresql.org/docs/19/functions-info.html)
covers direct and indirect membership. The five role flags alone cannot
identify [predefined privileges](https://www.postgresql.org/docs/19/predefined-roles.html).
The checker rejects every `pg_` membership outside the empty allowlist in
`session.py`. Any exception requires a reviewed code change.

| Input | Project state line |
|---|---|
| `source.photometry_primary` | 83 |
| `source.lephare` | 85 |
| `source.cigale` | 86 |
| `analysis.specz_p2r05_runs` | 122 |
| `analysis.specz_p2r05_measurements` | 123 |
| `analysis.specz_p2r05_sources` | 124 |
| `analysis.specz_p2r05_splits` | 125 |

The ordered list below is frozen in `session.STATEMENTS`. Each line
is one statement. No statement changes the session.

```sql
SELECT current_database(), current_user, session_user
SHOW default_transaction_read_only
SHOW transaction_read_only
SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls FROM pg_catalog.pg_roles WHERE rolname = current_user OR pg_has_role(current_user, oid, 'MEMBER') ORDER BY rolname
SELECT r.name, n.oid IS NOT NULL, CASE WHEN n.oid IS NOT NULL THEN pg_catalog.has_schema_privilege(current_user, n.oid, 'CREATE') END FROM (VALUES ('analysis'::name), ('catalog'::name), ('source'::name)) AS r(name) LEFT JOIN pg_catalog.pg_namespace AS n ON n.nspname = r.name ORDER BY r.name
SELECT n.nspname || '.' || c.relname, has_table_privilege(current_user, c.oid, 'SELECT'), has_table_privilege(current_user, c.oid, 'INSERT'), has_table_privilege(current_user, c.oid, 'UPDATE'), has_table_privilege(current_user, c.oid, 'DELETE'), has_table_privilege(current_user, c.oid, 'TRUNCATE'), has_table_privilege(current_user, c.oid, 'REFERENCES'), has_table_privilege(current_user, c.oid, 'TRIGGER') FROM pg_catalog.pg_class AS c JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace WHERE n.nspname || '.' || c.relname IN ('analysis.specz_p2r05_runs', 'analysis.specz_p2r05_splits', 'analysis.specz_p2r05_sources', 'analysis.specz_p2r05_measurements', 'source.photometry_primary', 'source.lephare', 'source.cigale') ORDER BY 1
SELECT pg_catalog.has_database_privilege(current_user, current_database(), 'CREATE')
```

## Reproduce offline

From the repository root in the project environment, run
`python -B -m pytest -p no:cacheprovider -q tests/test_ta_v2_admission.py`.
The [tests](../../../../tests/test_ta_v2_admission.py) check statement text,
refusal reasons and receipt contents. The final full suite
requires a complete Git checkout.
