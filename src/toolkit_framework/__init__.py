"""toolkit-framework — orchestrate independent tool repositories.

See ARCHITECTURE.md in the repository root for the full design.
"""

from .base import BaseTool, ToolContext, ToolError, ToolNotFoundError
from .bootstrap import Framework
from .manifest import (
    LockFile,
    Manifest,
    load_lock_file,
    load_manifest,
    validate_lock_file,
    validate_manifest,
)
from .resolver import (
    DependencyError,
    MissingDependencyError,
    CircularDependencyError,
    resolve_load_order,
)

__version__ = "0.1.0"
__all__ = [
    "BaseTool",
    "ToolContext",
    "ToolError",
    "ToolNotFoundError",
    "Framework",
    "Manifest",
    "LockFile",
    "load_manifest",
    "load_lock_file",
    "validate_manifest",
    "validate_lock_file",
    "DependencyError",
    "MissingDependencyError",
    "CircularDependencyError",
    "resolve_load_order",
]
