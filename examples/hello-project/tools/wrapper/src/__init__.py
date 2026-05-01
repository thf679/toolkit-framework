"""wrapper — depends on greeter, decorates the greeting it produces."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from toolkit_framework import BaseTool, ToolContext


class WrapperTool(BaseTool):
    @property
    def name(self) -> str:
        return "wrapper"

    @property
    def version(self) -> str:
        return "0.2.0"

    def configure(self, config: Mapping[str, Any]) -> None:
        self._left = str(config.get("left", "[["))
        self._right = str(config.get("right", "]]"))

    def start(self, context: ToolContext) -> None:
        self._greeter = context.get_contract("greet")

    def wrap(self, name: str) -> str:
        return f"{self._left}{self._greeter.greet(name)}{self._right}"


__all__ = ["WrapperTool"]
