"""End-to-end CLI tests — exercise scaffolding and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from toolkit_framework.cli import main


def test_init_tool_creates_expected_files(tmp_path: Path) -> None:
    target = tmp_path / "tool-linter"
    rc = main(
        [
            "init-tool",
            "linter",
            "--target",
            str(target),
            "--description",
            "Lint sources",
            "--version",
            "0.1.0",
        ]
    )
    assert rc == 0
    assert (target / "tool.yaml").exists()
    assert (target / "src" / "__init__.py").exists()
    assert (target / "tests" / "test_tool.py").exists()
    assert (target / ".github" / "workflows" / "ci.yml").exists()

    yaml_text = (target / "tool.yaml").read_text(encoding="utf-8")
    assert "name: linter" in yaml_text
    assert "class: LinterTool" in yaml_text


def test_init_project_creates_expected_files(tmp_path: Path) -> None:
    target = tmp_path / "platform"
    rc = main(
        [
            "init-project",
            "platform",
            "--target",
            str(target),
            "--description",
            "demo",
        ]
    )
    assert rc == 0
    assert (target / "tools.lock").exists()
    assert (target / ".github" / "workflows" / "ci.yml").exists()
    assert (target / "tools").is_dir()


def test_init_tool_then_validate(tmp_path: Path) -> None:
    target = tmp_path / "tool-formatter"
    main(["init-tool", "formatter", "--target", str(target)])
    rc = main(["validate", str(target / "tool.yaml")])
    assert rc == 0


def test_init_project_then_validate(tmp_path: Path) -> None:
    target = tmp_path / "demo"
    main(["init-project", "demo", "--target", str(target)])
    rc = main(["validate", str(target / "tools.lock")])
    assert rc == 0


def test_validate_rejects_invalid_name(tmp_path: Path) -> None:
    bad = tmp_path / "tool.yaml"
    bad.write_text("name: Bad Name\nversion: 1.0.0\n", encoding="utf-8")
    rc = main(["validate", str(bad)])
    assert rc == 1


def test_init_tool_rejects_uppercase_name() -> None:
    with pytest.raises(SystemExit):
        main(["init-tool", "BadName"])


def test_resolve_example_project() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    lock = repo_root / "examples" / "hello-project" / "tools.lock"
    rc = main(["resolve", str(lock)])
    assert rc == 0
