"""tool-{{name}} — {{description}}"""

from __future__ import annotations

from typing import Any
from collections.abc import Mapping

from toolkit_framework import BaseTool, ToolContext


class {{class_name}}(BaseTool):
    """Implementation of the {{name}} tool."""

    @property
    def name(self) -> str:
        return "{{name}}"

    @property
    def version(self) -> str:
        return "{{version}}"

    def configure(self, config: Mapping[str, Any]) -> None:
        self._config: dict[str, Any] = dict(config)

    def start(self, context: ToolContext) -> None:
        # TODO — implement {{name}} startup logic.
        # Look up peers via context.get_tool / context.get_contract.
        self._context = context


__all__ = ["{{class_name}}"]
