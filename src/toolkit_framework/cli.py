"""``toolkit`` CLI — scaffold tools and projects, validate manifests, resolve order."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

from .manifest import (
    ManifestError,
    load_lock_file,
    load_manifest,
)
from .resolver import DependencyError, resolve_load_order

# Templates ship inside the package (see [tool.setuptools.package-data] in
# pyproject.toml). When running from a checkout, fall back to the repo root.
_PKG_TEMPLATES = Path(__file__).resolve().parent / "templates"
_REPO_TEMPLATES = Path(__file__).resolve().parents[2] / "templates"


def _templates_dir() -> Path:
    if _PKG_TEMPLATES.exists():
        return _PKG_TEMPLATES
    if _REPO_TEMPLATES.exists():
        return _REPO_TEMPLATES
    raise FileNotFoundError(
        "templates directory not found — looked in "
        f"{_PKG_TEMPLATES} and {_REPO_TEMPLATES}"
    )


# ---------- Helpers --------------------------------------------------------


_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def _validate_name(name: str) -> None:
    if not _NAME_RE.match(name):
        raise SystemExit(
            f"error: name {name!r} must be lowercase alphanumeric, with "
            f"optional dashes or underscores; max 64 chars"
        )


def _render(text: str, substitutions: dict[str, str]) -> str:
    """Replace ``{{key}}`` tokens. Unknown tokens are left as-is so generated
    files (e.g. tools.lock examples) can keep literal placeholders."""
    def repl(match: "re.Match[str]") -> str:
        key = match.group(1).strip()
        return substitutions.get(key, match.group(0))

    return re.sub(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}", repl, text)


def _copy_template(
    src: Path,
    dst: Path,
    substitutions: dict[str, str],
) -> list[Path]:
    """Recursively copy ``src`` to ``dst``, rendering text files.

    Filenames containing ``{{key}}`` tokens are renamed during the copy so a
    template like ``src/{{name}}.py`` lands as ``src/linter.py``.
    Returns the list of files written.
    """
    if dst.exists() and any(dst.iterdir()):
        raise SystemExit(f"error: target directory already exists and is not empty: {dst}")
    written: list[Path] = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        # Render filename tokens too.
        rendered_rel = Path(_render(str(rel), substitutions))
        target = dst / rendered_rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            shutil.copyfile(path, target)
        else:
            target.write_text(_render(content, substitutions), encoding="utf-8")
        written.append(target)
    return written


# ---------- Subcommands ----------------------------------------------------


def cmd_init_tool(args: argparse.Namespace) -> int:
    name = args.name
    _validate_name(name)
    description = args.description or f"Tool {name}"
    class_name = "".join(part.capitalize() for part in re.split(r"[-_]", name)) + "Tool"

    target = Path(args.target or f"tool-{name}").resolve()
    src = _templates_dir() / "tool"
    if not src.exists():
        raise SystemExit(f"error: tool template missing at {src}")

    substitutions = {
        "name": name,
        "description": description,
        "class_name": class_name,
        "version": args.version,
        "min_python": args.min_python,
    }
    written = _copy_template(src, target, substitutions)

    print(f"Scaffolded tool-{name} at {target}")
    print(f"  {len(written)} files written")
    print()
    print("Next steps:")
    print(f"  cd {target}")
    print("  git init && git add . && git commit -m 'Initial scaffold'")
    print(f"  gh repo create tool-{name} --public --source=. --push")
    return 0


def cmd_init_project(args: argparse.Namespace) -> int:
    name = args.name
    _validate_name(name)
    description = args.description or f"Composite project {name}"

    target = Path(args.target or name).resolve()
    src = _templates_dir() / "project"
    if not src.exists():
        raise SystemExit(f"error: project template missing at {src}")

    substitutions = {
        "name": name,
        "description": description,
    }
    written = _copy_template(src, target, substitutions)

    print(f"Scaffolded composite project {name} at {target}")
    print(f"  {len(written)} files written")
    print()
    print("Next steps:")
    print(f"  cd {target}")
    print("  # Edit tools.lock to pin the tools you want")
    print("  toolkit validate")
    print("  toolkit resolve")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.path).resolve()
    if path.is_dir():
        # If pointed at a directory, look for tools.lock or tool.yaml inside.
        if (path / "tools.lock").exists():
            path = path / "tools.lock"
        elif (path / "tool.yaml").exists():
            path = path / "tool.yaml"
        else:
            raise SystemExit(
                f"error: {path} contains neither tools.lock nor tool.yaml"
            )

    if path.name == "tool.yaml":
        try:
            manifest = load_manifest(path)
        except ManifestError as exc:
            print(f"INVALID: {exc}", file=sys.stderr)
            return 1
        print(f"OK: {manifest.name} v{manifest.version} ({path})")
        if manifest.dependencies:
            print(f"  declares {len(manifest.dependencies)} dependency entries")
        return 0

    # Otherwise treat as a lock file.
    try:
        lock = load_lock_file(path)
    except ManifestError as exc:
        print(f"INVALID lock file: {exc}", file=sys.stderr)
        return 1

    root = path.parent
    manifests = []
    failures = 0
    for entry in lock.registry:
        manifest_path = root / entry.path / "tool.yaml"
        if not manifest_path.exists():
            print(
                f"  MISSING: {entry.name} — manifest not found at {manifest_path}",
                file=sys.stderr,
            )
            failures += 1
            continue
        try:
            m = load_manifest(manifest_path)
        except ManifestError as exc:
            print(f"  INVALID: {entry.name}: {exc}", file=sys.stderr)
            failures += 1
            continue
        if m.name != entry.name:
            print(
                f"  MISMATCH: lock entry {entry.name!r} points to manifest "
                f"named {m.name!r}",
                file=sys.stderr,
            )
            failures += 1
            continue
        manifests.append(m)
        print(f"  OK: {m.name} v{m.version}")

    if failures:
        print(f"\n{failures} manifest issue(s) — fix and re-run.", file=sys.stderr)
        return 1

    try:
        order = resolve_load_order(manifests)
    except DependencyError as exc:
        print(f"DEPENDENCY ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"\nAll {len(manifests)} tools valid.")
    print(f"Load order: {' -> '.join(order)}")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    path = Path(args.path).resolve()
    if path.is_dir():
        path = path / "tools.lock"
    try:
        lock = load_lock_file(path)
    except ManifestError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    root = path.parent
    manifests = []
    for entry in lock.registry:
        manifests.append(load_manifest(root / entry.path / "tool.yaml"))
    order = resolve_load_order(manifests)
    for i, name in enumerate(order, 1):
        print(f"{i:>3}. {name}")
    return 0


# ---------- Entry point ----------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="toolkit",
        description="Orchestrate independently versioned tool repositories.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_tool = sub.add_parser("init-tool", help="Scaffold a new tool repository.")
    p_tool.add_argument("name", help="Tool name (lowercase, used as 'tool-<name>').")
    p_tool.add_argument("--target", help="Output directory (default: tool-<name>).")
    p_tool.add_argument("--description", default="", help="One-line description.")
    p_tool.add_argument("--version", default="0.1.0", help="Initial tool version.")
    p_tool.add_argument(
        "--min-python", default="3.10", help="Minimum Python version (default: 3.10)."
    )
    p_tool.set_defaults(func=cmd_init_tool)

    p_proj = sub.add_parser("init-project", help="Scaffold a composite project.")
    p_proj.add_argument("name", help="Project name.")
    p_proj.add_argument("--target", help="Output directory (default: <name>).")
    p_proj.add_argument("--description", default="", help="One-line description.")
    p_proj.set_defaults(func=cmd_init_project)

    p_val = sub.add_parser(
        "validate",
        help="Validate a tool.yaml or tools.lock + the manifests it references.",
    )
    p_val.add_argument(
        "path",
        nargs="?",
        default="tools.lock",
        help="Path to tools.lock, tool.yaml, or a directory containing one.",
    )
    p_val.set_defaults(func=cmd_validate)

    p_res = sub.add_parser(
        "resolve", help="Print the topological load order for a tools.lock."
    )
    p_res.add_argument(
        "path",
        nargs="?",
        default="tools.lock",
        help="Path to tools.lock or a directory containing one.",
    )
    p_res.set_defaults(func=cmd_resolve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
