#!/usr/bin/env python3
"""
Script Name  : test_check_frontmatter.py
Description  : Exercise the document exception on synthetic files.
Repository   : cosmos2025-anomalies
Author       : VintageDon (https://github.com/vintagedon/)
Created      : 2026-12-26
Link         : https://github.com/radioastronomyio/cosmos2025-anomalies
"""

import hashlib

import pytest

from src.inspection import check_frontmatter as checker

REVIEW = "docs/research/specz-science-p2r05/review.md"
VOCAB = {"type": {"review"}, "domain": {"documentation"}}


@pytest.fixture
def example(tmp_path, monkeypatch):
    monkeypatch.setattr(checker, "REPO_ROOT", tmp_path)
    target = tmp_path / REVIEW
    target.parent.mkdir(parents=True)
    target.write_text("""<!--
---
title: "An invented document"
date: "2026-12-26"
tags:
  - type: research
  - domain: documentation
---
-->
An invented record.
""")
    guide = tmp_path / "guide.md"
    monkeypatch.setattr(checker, "TAGGING_STRATEGY", guide)

    def pin():
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        guide.write_text(
            "## Hash-bound exceptions\n\n"
            "| Path | SHA-256 | Allowed tag | Authority | Reason |\n"
            "|---|---|---|---|---|\n"
            f"| `{REVIEW}` | `{digest}` | `type: research` | "
            "`ACT-20261226-f9e765` | Fixture |\n"
        )
        exceptions, issues = checker.load_exceptions(guide)
        assert not issues
        return exceptions

    return target, guide, pin


def test_exception_is_bound_to_every_byte(example):
    target, _, pin = example
    exceptions = pin()
    assert checker.check_file(target, VOCAB, exceptions) == []
    target.write_bytes(target.read_bytes().replace(b"record.", b"record!"))
    assert "type tag 'research'" in checker.check_file(target, VOCAB, exceptions)[0]


@pytest.mark.parametrize("link", [False, True])
def test_same_bytes_at_another_path_are_not_exempt(example, link):
    target, _, pin = example
    exceptions = pin()
    copy = target.with_name("copy.md")
    if link:
        copy.symlink_to(target)
    else:
        copy.write_bytes(target.read_bytes())
    assert "type tag 'research'" in checker.check_file(copy, VOCAB, exceptions)[0]


def test_missing_target_reported(example):
    target, guide, pin = example
    pin()
    target.rename(target.with_suffix(".saved"))
    exceptions, issues = checker.load_exceptions(guide)
    assert not exceptions
    assert any(REVIEW in issue and "missing" in issue for issue in issues)


def test_exception_does_not_cover_another_tag(example):
    target, _, pin = example
    target.write_text(target.read_text().replace("documentation", "space-station"))
    issues = checker.check_file(target, VOCAB, pin())
    assert len(issues) == 1
    assert "domain tag 'space-station'" in issues[0]


@pytest.mark.parametrize("bad", ["type: review", "ACT-000", "duplicate"])
def test_malformed_authority_or_duplicate_fails_closed(example, bad):
    _, guide, pin = example
    pin()
    text = guide.read_text()
    if bad == "duplicate":
        text += text.splitlines()[-1] + "\n"
    else:
        text = text.replace("type: research" if bad.startswith("type") else "ACT-20261226-f9e765", bad)
    guide.write_text(text)
    exceptions, issues = checker.load_exceptions(guide)
    assert issues and not exceptions
