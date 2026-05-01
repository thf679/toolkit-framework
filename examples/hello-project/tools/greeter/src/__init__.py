"""greeter — produces a Hello-style greeting."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from toolkit_framework import BaseTool, ToolContext


class GreeterTool(BaseTool):
    @property
    def name(self) -> str:
        return "greeter"

    @property
    def version(self) -> str:
        return "1.0.0"

    def configure(self, config: Mapping[str, Any]) -> None:
        self._prefix = str(config.get("prefix", "Hello"))

    def start(self, context: ToolContext) -> None:
        self._context = context

    def greet(self, name: str) -> str:
        return f"{self._prefix}, {name}!"


__all__ = ["GreeterTool"]
