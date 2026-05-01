"""Tests for manifest parsing and version constraint matching."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from toolkit_framework.manifest import (
    ManifestError,
    load_lock_file,
    load_manifest,
    parse_manifest,
    version_satisfies,
)


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(textwrap.dedent(content), encoding="utf-8")
    return path


# ---------- parse_manifest -------------------------------------------------


def test_parse_manifest_minimal() -> None:
    m = parse_manifest({"name": "linter", "version": "1.0.0"})
    assert m.name == "linter"
    assert m.version == "1.0.0"
    assert m.dependencies == []
    assert m.provides == []


def test_parse_manifest_full(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "tool.yaml",
        """
        schema_version: 1
        name: deployer
        version: 1.5.3
        description: Deploys things.
        entry:
          module: src
          class: DeployerTool
        contracts:
          provides:
            - name: deploy
          consumes:
            - name: build-artifact
              required: true
        runtime:
          min_python: "3.10"
          dependencies:
            - name: packager
              version: ">=1.0.0,<2.0.0"
              required: true
            - name: cache
              required: false
        """,
    )
    m = load_manifest(p)
    assert m.name == "deployer"
    assert m.entry_module == "src"
    assert m.entry_class == "DeployerTool"
    assert [c.name for c in m.provides] == ["deploy"]
    assert [c.name for c in m.consumes] == ["build-artifact"]
    assert len(m.dependencies) == 2
    assert m.dependencies[0].name == "packager"
    assert m.dependencies[0].version == ">=1.0.0,<2.0.0"
    assert m.dependencies[0].required is True
    assert m.dependencies[1].required is False


def test_parse_manifest_rejects_missing_name() -> None:
    with pytest.raises(ManifestError):
        parse_manifest({"version": "1.0.0"})


def test_parse_manifest_rejects_missing_version() -> None:
    with pytest.raises(ManifestError):
        parse_manifest({"name": "x"})


def test_parse_manifest_rejects_bad_name() -> None:
    with pytest.raises(ManifestError):
        parse_manifest({"name": "Bad NAME!", "version": "1.0.0"})


def test_parse_manifest_rejects_unknown_schema_version() -> None:
    with pytest.raises(ManifestError):
        parse_manifest({"name": "x", "version": "1.0.0", "schema_version": 99})


# ---------- load_lock_file -------------------------------------------------


def test_lock_file_with_entries(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "tools.lock",
        """
        schema_version: 1
        registry:
          - name: linter
            source: github.com/acme/tool-linter
            version: v2.1.0
            path: tools/linter
          - name: deployer
            source: github.com/acme/tool-deployer
            version: v1.5.3
            path: tools/deployer
        """,
    )
    lock = load_lock_file(p)
    assert [e.name for e in lock.registry] == ["linter", "deployer"]


def test_lock_file_allows_empty_registry(tmp_path: Path) -> None:
    p = _write(tmp_path, "tools.lock", "schema_version: 1\nregistry: []\n")
    lock = load_lock_file(p)
    assert lock.registry == []


def test_lock_file_rejects_duplicate_names(tmp_path: Path) -> None:
    p = _write(
        tmp_path,
        "tools.lock",
        """
        schema_version: 1
        registry:
          - { name: x, source: a, version: v1, path: tools/x }
          - { name: x, source: b, version: v1, path: tools/y }
        """,
    )
    with pytest.raises(ManifestError):
        load_lock_file(p)


# ---------- version_satisfies ----------------------------------------------


@pytest.mark.parametrize(
    ("version", "constraint", "expected"),
    [
        ("1.0.0", "*", True),
        ("1.0.0", "", True),
        ("1.0.0", "1.0.0", True),
        ("1.0.0", "==1.0.0", True),
        ("1.0.0", "!=1.0.0", False),
        ("1.2.3", ">=1.0.0", True),
        ("0.9.0", ">=1.0.0", False),
        ("1.5.0", ">=1.0.0,<2.0.0", True),
        ("2.0.0", ">=1.0.0,<2.0.0", False),
        ("v1.2.3", ">=1.0.0", True),
        ("1.2", ">=1.2.0", True),
        ("1.2.3-rc1", ">=1.2.0", True),
    ],
)
def test_version_satisfies(version: str, constraint: str, expected: bool) -> None:
    assert version_satisfies(version, constraint) is expected
