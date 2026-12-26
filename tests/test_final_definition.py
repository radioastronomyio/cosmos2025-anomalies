#!/usr/bin/env python3
"""
Script Name  : test_final_definition.py
Description  : Check the one-based range and unit of the last OVERDENSITY entry.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

from src.etl.load_dictionary import _parse_lss_descriptions

HEADER = (
    "Byte-by-byte Description of file: OVERDENSITY\n"
    "Bytes   Format Units  Label          Explanations\n"
    "----\n"
    "1-2 I2 --- id  Toy identifier\n"
    "3-4 I2 deg RA  Toy longitude\n"
    "5-6 I2 deg Dec  Toy latitude\n"
    "7-8 I2 --- density_excess  Toy excess\n"
)

SINGLE = HEADER + "----\n"
MULTI = HEADER + "                second line\n" + "----\n"


def _parse(tmp_path, text):
    path = tmp_path / "OVERDENSITY.lss"
    path.write_text(text, encoding="utf-8")
    return _parse_lss_descriptions(path)


def test_single_line_final_definition(tmp_path):
    result = _parse(tmp_path, SINGLE)
    entry = result["density_excess"]
    assert entry["locator"] == "OVERDENSITY, line 7, Explanations"
    assert entry["unit_locator"] == "OVERDENSITY, line 7, Units"


def test_multiline_final_definition(tmp_path):
    result = _parse(tmp_path, MULTI)
    entry = result["density_excess"]
    assert entry["locator"] == "OVERDENSITY, lines 7-8, Explanations"
    assert entry["unit_locator"] == "OVERDENSITY, line 7, Units"
