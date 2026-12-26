"""
Script Name  : environment.py
Description  : Construct a clean analyst environment and check its literal destination.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

from ipaddress import IPv4Address

from .placement import Refusal

BASE_KEYS = ("PATH", "LANG", "HOME")
_RUNTIME_KEYS = ("host_env", "port_env", "database_env", "user_env", "password_env")
# PostgreSQL 19, libpq section 32.15. Include connection and session defaults.
# https://www.postgresql.org/docs/19/libpq-envars.html
LIBPQ_NAMES = frozenset(
    [
        "PGAPPNAME",
        "PGCHANNELBINDING",
        "PGCLIENTENCODING",
        "PGCONNECT_TIMEOUT",
        "PGDATABASE",
        "PGDATESTYLE",
        "PGGEQO",
        "PGGSSDELEGATION",
        "PGGSSENCMODE",
        "PGGSSLIB",
        "PGHOST",
        "PGHOSTADDR",
        "PGKRBSRVNAME",
        "PGLOADBALANCEHOSTS",
        "PGLOCALEDIR",
        "PGMAXPROTOCOLVERSION",
        "PGMINPROTOCOLVERSION",
        "PGOAUTHCAFILE",
        "PGOPTIONS",
        "PGPASSFILE",
        "PGPASSWORD",
        "PGPORT",
        "PGREQUIREAUTH",
        "PGREQUIREPEER",
        "PGREQUIRESSL",
        "PGSERVICE",
        "PGSERVICEFILE",
        "PGSSLCERT",
        "PGSSLCERTMODE",
        "PGSSLCOMPRESSION",
        "PGSSLCRL",
        "PGSSLCRLDIR",
        "PGSSLKEY",
        "PGSSLMAXPROTOCOLVERSION",
        "PGSSLMINPROTOCOLVERSION",
        "PGSSLMODE",
        "PGSSLNEGOTIATION",
        "PGSSLROOTCERT",
        "PGSSLSNI",
        "PGSYSCONFDIR",
        "PGTARGETSESSIONATTRS",
        "PGTZ",
        "PGUSER",
    ]
)

# A configuration edit must never turn an administrator name into an analyst key.
_ANALYST = (
    "PGSQL01_HOST",
    "PGSQL01_PORT",
    "PGSQL01_COSMOS2025_V11_DB",
    "PGSQL01_COSMOS2025_V11_USER",
    "PGSQL01_COSMOS2025_V11_PASSWORD",
)


def _runtime(config):
    runtime = config["database"]["runtime_v11"]
    if tuple(runtime.get(key) for key in _RUNTIME_KEYS) != _ANALYST:
        raise Refusal("analyst_names")
    return runtime


def build_analyst_environment(handoff_text, inherited_env, config):
    """Copy only the minimal base and the five unmodified handoff values."""
    runtime = _runtime(config)
    allowed = {runtime[key] for key in _RUNTIME_KEYS}
    for name in sorted(inherited_env):
        if name in LIBPQ_NAMES or name in allowed:
            raise Refusal("inherited_" + name.lower())
        if name.startswith("PGSQL01_ADMIN_"):
            raise Refusal("inherited_admin")
        if name.startswith("DOPPLER_"):
            raise Refusal("inherited_doppler")
    for key in BASE_KEYS:
        if not inherited_env.get(key):
            raise Refusal("base_missing")
    handoff = {}
    for line in handoff_text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, sep, value = line.partition("=")
        if not sep or not name:
            raise Refusal("malformed")
        if not value.strip() or "\x00" in value:
            raise Refusal("empty")
        if name in handoff:
            raise Refusal("duplicate")
        if name not in allowed:
            raise Refusal("unknown")
        handoff[name] = value
    if allowed - handoff.keys():
        raise Refusal("missing")
    child = {key: inherited_env[key] for key in BASE_KEYS}
    child.update(handoff)
    record = {"analyst_fields": len(handoff), "base_fields": len(BASE_KEYS)}
    return child, record


def check_destination(env, config):
    """Require the exact address and canonical decimal port without resolution."""
    runtime = _runtime(config)
    p2 = config["p2r07"]
    host = env.get(runtime["host_env"])
    port = env.get(runtime["port_env"])
    if not isinstance(host, str) or not isinstance(port, str):
        raise Refusal("dest_missing")
    if any(ch.isspace() for ch in host):
        raise Refusal("host_space")
    try:
        IPv4Address(host)
    except ValueError:
        raise Refusal("host_name") from None
    if host != p2["expected_host"]:
        raise Refusal("wrong_host")
    if any(ch.isspace() for ch in port):
        raise Refusal("port_space")
    if not port.isascii() or not port.isdigit():
        raise Refusal("port_syntax")
    if len(port) > 1 and port[0] == "0":
        raise Refusal("port_zero_pad")
    if len(port) > 5 or not 1 <= int(port) <= 65535:
        raise Refusal("port_range")
    if int(port) != p2["expected_port"]:
        raise Refusal("wrong_port")
