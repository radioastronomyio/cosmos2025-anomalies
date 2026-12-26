"""Isolated clone paths, optional integrity checks and synthetic source schemas.

Repository: cosmos2025-anomalies
Usage: python -m pytest
"""

import csv
import hashlib
from pathlib import Path

from astropy.io import fits
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/data_paths.yaml"
ARCHIVE = ROOT / "spec/2026-08/spec-p2r-03-etl-v2-mirror.md"


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "local_inputs(reason): check an actual input property at the configured roots"
    )


def pytest_addoption(parser):
    parser.addoption(
        "--require-local-inputs", action="store_true",
        help="Fail rather than skip when local validation was explicitly requested.",
    )


def _exists(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def pytest_runtest_setup(item):
    marker = item.get_closest_marker("local_inputs")
    if marker is None:
        return
    reason, = marker.args
    assert isinstance(reason, str) and reason.strip()
    config = yaml.safe_load(CONFIG.read_text())
    # Only a completely absent installation may skip. Partial staging, broken
    # symlinks and permission problems must surface as ordinary failures.
    roots = (
        Path(config["data_root"]),
        Path(config["specz"]["compilation_root"]),
        ROOT / "docs/reference/data-manifest-v1.1-cigale-seds.csv",
    )
    if not any(map(_exists, roots)) and not item.config.getoption("require_local_inputs"):
        pytest.skip(reason)


def _relocate(value, old_root, root):
    if isinstance(value, dict):
        return {key: _relocate(v, old_root, root) for key, v in value.items()}
    if isinstance(value, str) and Path(value).is_relative_to(old_root):
        return str(root / Path(value).relative_to(old_root))
    return value


@pytest.fixture(scope="session")
def clone_config(tmp_path_factory):
    """Use clone-owned files for the dictionary, policy, code and reports."""
    config = yaml.safe_load(CONFIG.read_text())
    relocated = _relocate(config, Path(config["repo_root"]), ROOT)
    target = tmp_path_factory.mktemp("toy-paths") / "paths.yaml"
    target.write_text(yaml.safe_dump(relocated))
    return target


@pytest.fixture
def toy_settings(tmp_path):
    """Create the required task directory without writing to the checkout."""
    config = yaml.safe_load(CONFIG.read_text())
    relocated = _relocate(config, Path(config["repo_root"]), tmp_path)
    Path(relocated["reconciliation"]["mismatch_ledger"]).parent.mkdir(parents=True)
    target = tmp_path / "toy-settings.yaml"
    target.write_text(yaml.safe_dump(relocated))
    return target


def toy_inventory(folder, schema_rows, master_sources):
    """Create toy zero-row binary tables and one-row text stubs."""
    tables = {}
    for row in schema_rows:
        if row["column_origin"] != "source_native":
            continue
        tables.setdefault(row["target_table"], []).append(row)

    tokens = {"text integer": "1", "text decimal": "1.5", "text string": "toy"}

    def write_fits(path, table, extname=None):
        cols = [fits.Column(name=r["source_column"], format=r["source_type"]) for r in tables[table]]
        fits.HDUList([fits.PrimaryHDU(), fits.BinTableHDU.from_columns(cols, name=extname)]).writeto(path)
        return str(path)

    for sub in ("catalogs", "supplementary", "specz"):
        (folder / sub).mkdir(parents=True, exist_ok=True)

    catalogs = {
        key: write_fits(folder / "catalogs" / f"toy_{key}.fits", table)
        for key, table in master_sources
    }
    overdensity = write_fits(
        folder / "supplementary" / "toy_lss_overdensity.fits",
        "lss_overdensity",
        extname="OVERDENSITY",
    )
    supplementary = {"lss_overdensity": overdensity}
    for key, table in (
        ("group_catalog_groups", "galaxy_groups"),
        ("group_catalog_memberships", "galaxy_group_memberships"),
    ):
        rows = tables[table]
        header = " ".join(r["source_column"] for r in rows)
        line = " ".join(tokens[r["source_type"]] for r in rows)
        path = folder / "supplementary" / f"toy_{key}.txt"
        path.write_text(header + "\n" + line + "\n")
        supplementary[key] = str(path)
    specz = {
        "unique_fits": write_fits(folder / "specz" / "toy_unique_fits.fits", "specz_compilation_unique"),
        "all_fits": write_fits(folder / "specz" / "toy_all_fits.fits", "specz_compilation_all"),
    }
    return {"catalogs": catalogs, "supplementary": supplementary, "specz": specz}


def _toy_descriptions(folder, rows):
    """Build invented metadata with whitespace, unit and section boundaries."""
    from src.etl.load_dictionary import DETAILED_DESCRIPTION_SECTIONS

    lines = []
    for section, table in DETAILED_DESCRIPTION_SECTIONS.items():
        lines.append(f"{section}: Toy {table}")
        columns = [
            row["source_column"] for row in rows
            if row["target_table"] == table and row["description_status"] == "verified"
        ]
        if section == "1":
            columns.remove("flux_auto_hst-f814w")
            columns.insert(47, "flux_auto_hst-f814w")
        lines.extend(f"{column}\t  Toy   flux  [microJy] " for column in columns)
    (folder / "master_descriptions").write_text("\n".join(lines) + "\n")
    (folder / "lss_readme").write_text(
        "\n" * 88
        + "Byte-by-byte Description of file: OVERDENSITY\n"
        "Bytes   Format Units  Label          Explanations\n"
        "----\n"
        "1-2 I2 --- id  Toy identifier\n"
        "               over  two lines\n"
        "3-4 I2 deg RA  Toy longitude\n"
        "5-6 I2 deg Dec  Toy latitude\n"
        "7-8 I2 --- density_excess  Toy excess\n"
        "----\n"
    )
    (folder / "yang_v1_pdf").write_bytes(b"toy digest input, never parsed")
    (folder / "specz_root_readme").write_text("toy quality\n" * 70)
    (folder / "specz_schema_readme").write_text("toy survey\n" * 6)


@pytest.fixture(scope="session")
def toy_sources(clone_config, tmp_path_factory):
    """Read schema fields only, never catalogue values or published profiles."""
    from src.etl import load_dictionary

    folder = tmp_path_factory.mktemp("toy")
    config = yaml.safe_load(clone_config.read_text())
    fields = ("target_table", "column_origin", "source_column", "source_type", "description_status")
    with Path(config["dictionary"]["columns_v11"]).open(newline="") as stream:
        rows = [{field: row[field] for field in fields} for row in csv.DictReader(stream)]
    config.update(toy_inventory(folder, rows, load_dictionary.MASTER_SOURCES))
    _toy_descriptions(folder, rows)
    pins = {}
    for key in ("master_descriptions", "lss_readme", "yang_v1_pdf", "specz_root_readme", "specz_schema_readme"):
        path = folder / key
        config["semantic_sources"][key] = str(path)
        pins[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    config["semantic_sources"]["etl_v2_spec"] = str(folder / "inactive.md")
    config["verification_surface"]["central_spec_archive"] = str(ARCHIVE)
    target = folder / "toy.yaml"
    target.write_text(yaml.safe_dump(config))
    return target, pins


@pytest.fixture
def toy_config(toy_sources, monkeypatch):
    """Limit the invented digests to the synthetic CLI invocation."""
    from src.etl import load_dictionary

    config, pins = toy_sources
    for key, digest in pins.items():
        monkeypatch.setitem(load_dictionary.EXPECTED_SEMANTIC_HASHES, key, digest)
    return config


@pytest.fixture(scope="session")
def toy_dictionary(toy_sources):
    """Use real loader logic against deterministic headers, text and metadata."""
    from src.etl import load_dictionary

    config, pins = toy_sources
    with pytest.MonkeyPatch.context() as patch:
        for key, digest in pins.items():
            patch.setitem(load_dictionary.EXPECTED_SEMANTIC_HASHES, key, digest)
        return load_dictionary.build_dictionary(config)
