"""Tool runtime contract — every tool implements ``BaseTool``.

The framework instantiates each tool, calls ``configure(config)`` once, then
calls ``start(context)`` after every tool in the dependency graph has been
configured. ``ToolContext`` lets a tool look up its peers by name or by
contract.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping


class ToolError(Exception):
    """Base class for framework runtime errors."""


class ToolNotFoundError(ToolError):
    """Raised when a tool is requested by name or contract but not loaded."""


class BaseTool(ABC):
    """Contract every tool must satisfy."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique tool name. Must match the ``name`` field of ``tool.yaml``."""

    @property
    def version(self) -> str:
        """Tool version. Override to expose your own value; defaults to 0.0.0."""
        return "0.0.0"

    @abstractmethod
    def configure(self, config: Mapping[str, Any]) -> None:
        """Apply tool-specific configuration. Called once at load time."""

    @abstractmethod
    def start(self, context: ToolContext) -> None:
        """Begin operation. Called after every tool has been configured."""

    def stop(self) -> None:
        """Optional cleanup hook. Called in reverse load order on shutdown."""


class ToolContext:
    """Runtime view of the loaded tools, given to each tool's ``start`` call."""

    def __init__(
        self,
        tools: Mapping[str, BaseTool],
        contracts: Mapping[str, str] | None = None,
    ) -> None:
        self._tools = dict(tools)
        # contracts maps contract name -> first tool name that provides it
        self._contracts = dict(contracts or {})

    def get_tool(self, name: str) -> BaseTool:
        """Return a loaded tool by name. Raises ``ToolNotFoundError``."""
        try:
            return self._tools[name]
        except KeyError as exc:
            raise ToolNotFoundError(f"no tool named {name!r}") from exc

    def get_contract(self, contract_name: str) -> BaseTool:
        """Return the first tool providing ``contract_name``."""
        provider = self._contracts.get(contract_name)
        if provider is None:
            raise ToolNotFoundError(
                f"no tool provides contract {contract_name!r}"
            )
        return self._tools[provider]

    def has(self, name: str) -> bool:
        """True if a tool with this name is loaded."""
        return name in self._tools

    def has_contract(self, contract_name: str) -> bool:
        """True if any loaded tool provides this contract."""
        return contract_name in self._contracts

    def loaded_tools(self) -> list[str]:
        """Names of all loaded tools, in load order."""
        return list(self._tools.keys())
