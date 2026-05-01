"""Framework bootstrap — load tools from a lock file and wire them together.

Mirrors section 6 of ARCHITECTURE.md. The orchestration is intentionally
minimal: read the lock, parse each manifest, resolve a load order, import the
entry class, configure each tool, then call ``start`` with a shared
``ToolContext``.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

from .base import BaseTool, ToolContext, ToolError
from .manifest import (
    LockEntry,
    Manifest,
    load_lock_file,
    load_manifest,
)
from .resolver import resolve_load_order


class Framework:
    """Load, configure, and start the tools declared in a lock file."""

    def __init__(self, lock_path: str | Path, root: str | Path | None = None) -> None:
        self.lock_path = Path(lock_path)
        self.root = Path(root) if root else self.lock_path.parent
        self.tools: dict[str, BaseTool] = {}
        self._manifests: dict[str, Manifest] = {}
        self._entries: dict[str, LockEntry] = {}
        self._load_order: list[str] = []

    # ---- loading ----------------------------------------------------------

    def load(self, configs: dict[str, dict[str, Any]] | None = None) -> ToolContext:
        """Run the full bootstrap. Returns the ``ToolContext`` after start."""
        configs = configs or {}
        lock = load_lock_file(self.lock_path)
        for entry in lock.registry:
            tool_root = self.root / entry.path
            manifest_path = tool_root / "tool.yaml"
            manifest = load_manifest(manifest_path)
            if manifest.name != entry.name:
                raise ToolError(
                    f"lock entry {entry.name!r} points to a tool whose manifest "
                    f"declares name {manifest.name!r} (path: {tool_root})"
                )
            self._entries[entry.name] = entry
            self._manifests[entry.name] = manifest

        self._load_order = resolve_load_order(self._manifests.values())

        # Import + instantiate + configure in load order.
        for name in self._load_order:
            entry = self._entries[name]
            manifest = self._manifests[name]
            tool_root = self.root / entry.path
            instance = self._instantiate(tool_root, manifest)
            instance.configure(configs.get(name, {}))
            self.tools[name] = instance

        # Build contract -> provider map (first writer wins; deterministic
        # because we iterate in load order).
        contracts: dict[str, str] = {}
        for name in self._load_order:
            for c in self._manifests[name].provides:
                contracts.setdefault(c.name, name)

        context = ToolContext(self.tools, contracts)
        for name in self._load_order:
            self.tools[name].start(context)
        return context

    def shutdown(self) -> None:
        """Stop loaded tools in reverse load order."""
        for name in reversed(self._load_order):
            tool = self.tools.get(name)
            if tool is not None:
                tool.stop()

    # ---- helpers ----------------------------------------------------------

    def _instantiate(self, tool_root: Path, manifest: Manifest) -> BaseTool:
        if not manifest.entry_module or not manifest.entry_class:
            raise ToolError(
                f"tool {manifest.name!r}: entry.module and entry.class are required "
                f"to instantiate (declare them in tool.yaml)"
            )
        module = self._import_tool_module(tool_root, manifest)
        try:
            cls = getattr(module, manifest.entry_class)
        except AttributeError as exc:
            raise ToolError(
                f"tool {manifest.name!r}: module {manifest.entry_module!r} has no "
                f"attribute {manifest.entry_class!r}"
            ) from exc
        instance = cls()
        if not isinstance(instance, BaseTool):
            raise ToolError(
                f"tool {manifest.name!r}: {manifest.entry_class} does not "
                f"subclass BaseTool"
            )
        return instance

    def _import_tool_module(self, tool_root: Path, manifest: Manifest) -> Any:
        """Load the tool's entry module under a unique sys.modules key.

        Tools commonly use generic names like ``src`` for the entry module.
        Loading them with ``import_module`` would collide because Python caches
        the first ``src`` it sees. Instead, we load the module file directly
        via ``importlib.util`` and register it under a tool-specific alias.
        """
        module_path = manifest.entry_module
        # Resolve the on-disk path of the module (package or single file).
        candidates = [
            tool_root / module_path / "__init__.py",
            tool_root / f"{module_path}.py",
        ]
        init_file = next((p for p in candidates if p.exists()), None)
        if init_file is None:
            raise ToolError(
                f"tool {manifest.name!r}: cannot locate module {module_path!r} "
                f"under {tool_root}"
            )

        unique_name = f"_toolkit_{manifest.name}_{module_path}"
        if unique_name in sys.modules:
            return sys.modules[unique_name]

        is_package = init_file.name == "__init__.py"
        if is_package:
            spec = importlib.util.spec_from_file_location(
                unique_name,
                init_file,
                submodule_search_locations=[str(init_file.parent)],
            )
        else:
            spec = importlib.util.spec_from_file_location(unique_name, init_file)

        if spec is None or spec.loader is None:
            raise ToolError(
                f"tool {manifest.name!r}: could not create import spec for {init_file}"
            )

        module = importlib.util.module_from_spec(spec)
        # Register before exec so relative imports inside the module resolve.
        sys.modules[unique_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:
            sys.modules.pop(unique_name, None)
            raise ToolError(
                f"tool {manifest.name!r}: failed to import {module_path}: {exc}"
            ) from exc
        return module
