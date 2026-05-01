"""Dependency resolution: produce a load order that respects ``runtime.dependencies``.

Given a set of manifests, ``resolve_load_order`` returns the names in an order
such that every required dependency is loaded before its dependent. It raises
on cycles, missing required dependencies, and version mismatches between a
declared constraint and what was actually loaded.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from .manifest import Manifest, version_satisfies


class DependencyError(Exception):
    """Base class for resolver errors."""


class MissingDependencyError(DependencyError):
    """A required dependency is not present in the loaded set."""


class CircularDependencyError(DependencyError):
    """A cycle was detected in the dependency graph."""


class VersionMismatchError(DependencyError):
    """A loaded tool's version does not satisfy a declared constraint."""


def resolve_load_order(manifests: Iterable[Manifest]) -> list[str]:
    """Return tool names in a valid load order (dependencies first).

    Raises:
        MissingDependencyError: a required dep is not present.
        CircularDependencyError: the graph contains a cycle.
        VersionMismatchError: a loaded tool's version violates a constraint.
    """
    by_name: dict[str, Manifest] = {}
    for m in manifests:
        if m.name in by_name:
            raise DependencyError(f"duplicate tool name in input: {m.name!r}")
        by_name[m.name] = m

    # Validate every required dependency is present and version-compatible.
    edges: dict[str, set[str]] = defaultdict(set)
    for m in by_name.values():
        for dep in m.dependencies:
            if dep.name not in by_name:
                if dep.required:
                    raise MissingDependencyError(
                        f"tool {m.name!r} requires {dep.name!r} ({dep.version}) "
                        f"but it is not in the loaded set"
                    )
                continue  # optional + missing = skip
            present_version = by_name[dep.name].version
            if not version_satisfies(present_version, dep.version):
                raise VersionMismatchError(
                    f"tool {m.name!r} requires {dep.name!r} {dep.version}, "
                    f"but loaded version is {present_version}"
                )
            edges[m.name].add(dep.name)

    # Kahn's algorithm. Iterate names in sorted order for deterministic output.
    in_degree: dict[str, int] = {name: 0 for name in by_name}
    reverse: dict[str, set[str]] = defaultdict(set)
    for dependent, deps in edges.items():
        in_degree[dependent] = len(deps)
        for d in deps:
            reverse[d].add(dependent)

    ready = sorted([n for n, deg in in_degree.items() if deg == 0])
    order: list[str] = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for dependent in sorted(reverse[n]):
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                # Insert in sorted order to keep determinism.
                _sorted_insert(ready, dependent)

    if len(order) != len(by_name):
        remaining = sorted(set(by_name) - set(order))
        cycle = _find_cycle(remaining, edges)
        raise CircularDependencyError(
            f"dependency cycle detected involving: {' -> '.join(cycle)}"
        )
    return order


def _sorted_insert(seq: list[str], item: str) -> None:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if seq[mid] < item:
            lo = mid + 1
        else:
            hi = mid
    seq.insert(lo, item)


def _find_cycle(nodes: list[str], edges: dict[str, set[str]]) -> list[str]:
    """Best-effort cycle reconstruction for error messages."""
    visited: set[str] = set()
    stack: list[str] = []
    on_stack: set[str] = set()

    def dfs(n: str) -> list[str] | None:
        if n in on_stack:
            idx = stack.index(n)
            return stack[idx:] + [n]
        if n in visited:
            return None
        visited.add(n)
        on_stack.add(n)
        stack.append(n)
        for dep in sorted(edges.get(n, ())):
            if dep not in nodes:
                continue
            cycle = dfs(dep)
            if cycle is not None:
                return cycle
        on_stack.discard(n)
        stack.pop()
        return None

    for n in nodes:
        cycle = dfs(n)
        if cycle is not None:
            return cycle
    return nodes  # fallback — at least name the implicated set
