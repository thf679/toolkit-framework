"""Tests for the dependency resolver."""

from __future__ import annotations

import pytest

from toolkit_framework.manifest import Dependency, Manifest
from toolkit_framework.resolver import (
    CircularDependencyError,
    MissingDependencyError,
    VersionMismatchError,
    resolve_load_order,
)


def _m(name: str, version: str = "1.0.0", deps: list[Dependency] | None = None) -> Manifest:
    return Manifest(
        name=name,
        version=version,
        dependencies=deps or [],
    )


def test_no_dependencies_returns_sorted_order() -> None:
    order = resolve_load_order([_m("zoo"), _m("alpha"), _m("middle")])
    assert order == ["alpha", "middle", "zoo"]


def test_required_dep_loaded_first() -> None:
    order = resolve_load_order([
        _m("dependent", deps=[Dependency(name="base", required=True)]),
        _m("base"),
    ])
    assert order == ["base", "dependent"]


def test_chain_of_dependencies() -> None:
    order = resolve_load_order([
        _m("c", deps=[Dependency(name="b", required=True)]),
        _m("b", deps=[Dependency(name="a", required=True)]),
        _m("a"),
    ])
    assert order == ["a", "b", "c"]


def test_missing_required_dependency_errors() -> None:
    with pytest.raises(MissingDependencyError) as exc:
        resolve_load_order([
            _m("dependent", deps=[Dependency(name="missing", required=True)]),
        ])
    assert "missing" in str(exc.value)


def test_missing_optional_dependency_is_ignored() -> None:
    order = resolve_load_order([
        _m("dependent", deps=[Dependency(name="absent", required=False)]),
    ])
    assert order == ["dependent"]


def test_circular_dependency_detected() -> None:
    with pytest.raises(CircularDependencyError):
        resolve_load_order([
            _m("a", deps=[Dependency(name="b", required=True)]),
            _m("b", deps=[Dependency(name="a", required=True)]),
        ])


def test_version_constraint_satisfied() -> None:
    order = resolve_load_order([
        _m("dependent", deps=[Dependency(name="base", version=">=1.0.0", required=True)]),
        _m("base", version="1.2.3"),
    ])
    assert order == ["base", "dependent"]


def test_version_constraint_violated() -> None:
    with pytest.raises(VersionMismatchError):
        resolve_load_order([
            _m("dependent", deps=[Dependency(name="base", version=">=2.0.0", required=True)]),
            _m("base", version="1.2.3"),
        ])


def test_duplicate_tool_name_rejected() -> None:
    with pytest.raises(Exception):
        resolve_load_order([_m("dup"), _m("dup")])


def test_diamond_resolution() -> None:
    # Both b and c depend on a; d depends on b and c. a must load first; d last.
    order = resolve_load_order([
        _m("d", deps=[
            Dependency(name="b", required=True),
            Dependency(name="c", required=True),
        ]),
        _m("c", deps=[Dependency(name="a", required=True)]),
        _m("b", deps=[Dependency(name="a", required=True)]),
        _m("a"),
    ])
    assert order[0] == "a"
    assert order[-1] == "d"
    assert set(order[1:-1]) == {"b", "c"}
