"""Parsers and validators for ``tool.yaml`` and ``tools.lock``.

The structures here mirror the schema described in ARCHITECTURE.md sections 2
and 3. We deliberately keep validation forgiving so unknown fields pass through
— tools may add metadata the framework does not yet know about.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

SCHEMA_VERSION = 1


# ---------- Errors ----------------------------------------------------------


class ManifestError(ValueError):
    """A ``tool.yaml`` or ``tools.lock`` file failed validation."""


# ---------- Dataclasses -----------------------------------------------------


@dataclass
class Contract:
    name: str
    schema: str | None = None
    description: str | None = None
    required: bool = True


@dataclass
class Dependency:
    name: str
    version: str = "*"
    required: bool = True


@dataclass
class Manifest:
    name: str
    version: str
    schema_version: int = SCHEMA_VERSION
    description: str = ""
    entry_module: str | None = None
    entry_class: str | None = None
    entry_cli: str | None = None
    provides: list[Contract] = field(default_factory=list)
    consumes: list[Contract] = field(default_factory=list)
    dependencies: list[Dependency] = field(default_factory=list)
    min_python: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def required_dependencies(self) -> list[Dependency]:
        return [d for d in self.dependencies if d.required]


@dataclass
class LockEntry:
    name: str
    source: str
    version: str
    path: str


@dataclass
class LockFile:
    schema_version: int
    registry: list[LockEntry]


# ---------- Loaders ---------------------------------------------------------


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ManifestError(f"file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ManifestError(f"{path}: expected a YAML mapping at the root")
    return data


def load_manifest(path: str | Path) -> Manifest:
    """Read and validate a ``tool.yaml`` file."""
    p = Path(path)
    data = _read_yaml(p)
    return parse_manifest(data, source=str(p))


def load_lock_file(path: str | Path) -> LockFile:
    """Read and validate a ``tools.lock`` (or ``tools.yaml``) file."""
    p = Path(path)
    data = _read_yaml(p)
    return parse_lock_file(data, source=str(p))


# ---------- Parsers / validators -------------------------------------------


def parse_manifest(data: dict[str, Any], source: str = "<dict>") -> Manifest:
    name = data.get("name")
    if not name or not isinstance(name, str):
        raise ManifestError(f"{source}: 'name' is required and must be a string")
    if not re.match(r"^[a-z0-9][a-z0-9_-]{0,63}$", name):
        raise ManifestError(
            f"{source}: 'name' must be lowercase alphanumeric/underscore/dash, "
            f"got {name!r}"
        )

    version = data.get("version")
    if not version or not isinstance(version, str):
        raise ManifestError(f"{source}: 'version' is required and must be a string")

    schema_version = int(data.get("schema_version", SCHEMA_VERSION))
    if schema_version != SCHEMA_VERSION:
        raise ManifestError(
            f"{source}: schema_version {schema_version} not supported "
            f"(this framework speaks schema_version {SCHEMA_VERSION})"
        )

    entry = data.get("entry") or {}
    if not isinstance(entry, dict):
        raise ManifestError(f"{source}: 'entry' must be a mapping if present")

    contracts = data.get("contracts") or {}
    provides = _parse_contract_list(
        contracts.get("provides") or [], source, "contracts.provides"
    )
    consumes = _parse_contract_list(
        contracts.get("consumes") or [], source, "contracts.consumes"
    )

    runtime = data.get("runtime") or {}
    deps_raw = runtime.get("dependencies") or []
    if not isinstance(deps_raw, list):
        raise ManifestError(f"{source}: 'runtime.dependencies' must be a list")
    dependencies = [_parse_dependency(d, source) for d in deps_raw]

    return Manifest(
        name=name,
        version=version,
        schema_version=schema_version,
        description=data.get("description", "") or "",
        entry_module=entry.get("module"),
        entry_class=entry.get("class"),
        entry_cli=entry.get("cli"),
        provides=provides,
        consumes=consumes,
        dependencies=dependencies,
        min_python=runtime.get("min_python"),
        raw=data,
    )


def parse_lock_file(data: dict[str, Any], source: str = "<dict>") -> LockFile:
    schema_version = int(data.get("schema_version", SCHEMA_VERSION))
    if schema_version != SCHEMA_VERSION:
        raise ManifestError(
            f"{source}: schema_version {schema_version} not supported"
        )

    registry_raw = data.get("registry", [])
    if not isinstance(registry_raw, list):
        raise ManifestError(f"{source}: 'registry' must be a list")

    entries: list[LockEntry] = []
    seen: set[str] = set()
    for i, entry in enumerate(registry_raw):
        if not isinstance(entry, dict):
            raise ManifestError(f"{source}: registry[{i}] must be a mapping")
        for key in ("name", "source", "version", "path"):
            if key not in entry:
                raise ManifestError(
                    f"{source}: registry[{i}] missing required field {key!r}"
                )
        name = entry["name"]
        if name in seen:
            raise ManifestError(f"{source}: duplicate tool name {name!r}")
        seen.add(name)
        entries.append(
            LockEntry(
                name=name,
                source=entry["source"],
                version=entry["version"],
                path=entry["path"],
            )
        )

    return LockFile(schema_version=schema_version, registry=entries)


def _parse_contract_list(
    items: list[Any], source: str, field_name: str
) -> list[Contract]:
    result: list[Contract] = []
    if not isinstance(items, list):
        raise ManifestError(f"{source}: {field_name!r} must be a list")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise ManifestError(
                f"{source}: {field_name}[{i}] must be a mapping"
            )
        name = item.get("name")
        if not name or not isinstance(name, str):
            raise ManifestError(
                f"{source}: {field_name}[{i}].name is required and must be a string"
            )
        result.append(
            Contract(
                name=name,
                schema=item.get("schema"),
                description=item.get("description"),
                required=bool(item.get("required", True)),
            )
        )
    return result


def _parse_dependency(item: Any, source: str) -> Dependency:
    if not isinstance(item, dict):
        raise ManifestError(f"{source}: dependency entries must be mappings")
    name = item.get("name")
    if not name or not isinstance(name, str):
        raise ManifestError(f"{source}: dependency.name is required")
    return Dependency(
        name=name,
        version=str(item.get("version", "*")),
        required=bool(item.get("required", True)),
    )


def validate_manifest(path: str | Path) -> Manifest:
    """Convenience alias — load + parse + return the manifest."""
    return load_manifest(path)


def validate_lock_file(path: str | Path) -> LockFile:
    """Convenience alias — load + parse + return the lock file."""
    return load_lock_file(path)


# ---------- Version constraints --------------------------------------------


_OP_RE = re.compile(r"^\s*(>=|<=|==|>|<|=|!=)?\s*([0-9][^,\s]*)\s*$")


def _parse_semver(v: str) -> tuple[int, ...]:
    """Parse 'v1.2.3' / '1.2.3' / '1.2' / '1' to a tuple of ints.

    Pre-release suffixes (``-alpha.1``, ``+build``) are dropped. Missing
    components are zero-padded so '1.2' becomes ``(1, 2, 0)``.
    """
    s = v.strip()
    if s.startswith("v") or s.startswith("V"):
        s = s[1:]
    s = re.split(r"[-+]", s, maxsplit=1)[0]
    parts: list[int] = []
    for piece in s.split("."):
        if not piece.isdigit():
            raise ValueError(f"non-numeric version component in {v!r}: {piece!r}")
        parts.append(int(piece))
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def version_satisfies(version: str, constraint: str) -> bool:
    """True if ``version`` satisfies a comma-separated constraint expression.

    Constraint examples: ``"*"``, ``">=1.0.0"``, ``">=1.0.0,<2.0.0"``,
    ``"1.0.0"`` (treated as ``==``), ``"!=1.2.3"``.
    """
    constraint = (constraint or "*").strip()
    if constraint in {"", "*"}:
        return True
    actual = _parse_semver(version)
    for clause in constraint.split(","):
        clause = clause.strip()
        if not clause:
            continue
        m = _OP_RE.match(clause)
        if not m:
            raise ValueError(f"unparseable version constraint: {clause!r}")
        op = m.group(1) or "=="
        if op == "=":
            op = "=="
        target = _parse_semver(m.group(2))
        if op == ">=" and not (actual >= target):
            return False
        if op == "<=" and not (actual <= target):
            return False
        if op == ">" and not (actual > target):
            return False
        if op == "<" and not (actual < target):
            return False
        if op == "==" and not (actual == target):
            return False
        if op == "!=" and not (actual != target):
            return False
    return True
