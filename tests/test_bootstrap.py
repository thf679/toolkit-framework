"""End-to-end: load the example composite project via ``Framework``."""

from __future__ import annotations

from pathlib import Path

from toolkit_framework import Framework


REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_LOCK = REPO_ROOT / "examples" / "hello-project" / "tools.lock"


def test_example_project_loads_and_runs() -> None:
    fw = Framework(EXAMPLE_LOCK)
    ctx = fw.load()
    try:
        assert ctx.loaded_tools() == ["greeter", "wrapper"]
        assert ctx.has_contract("greet")
        assert ctx.has_contract("wrap")

        greeter = ctx.get_tool("greeter")
        assert greeter.greet("toolkit") == "Hello, toolkit!"

        wrapper = ctx.get_tool("wrapper")
        assert wrapper.wrap("toolkit") == "[[Hello, toolkit!]]"
    finally:
        fw.shutdown()


def test_example_with_per_tool_config() -> None:
    fw = Framework(EXAMPLE_LOCK)
    ctx = fw.load(
        configs={
            "greeter": {"prefix": "Howdy"},
            "wrapper": {"left": "<<", "right": ">>"},
        }
    )
    try:
        assert ctx.get_tool("wrapper").wrap("partner") == "<<Howdy, partner!>>"
    finally:
        fw.shutdown()
