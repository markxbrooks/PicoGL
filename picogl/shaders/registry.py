"""
ShaderRegistry
==============

Deprecated thin wrapper around :class:`~picogl.shaders.manager.ShaderManager`.

Prefer::

    from picogl import ShaderManager, ShaderType

    manager = ShaderManager(shader_directory=glsl_root)
    manager.load(ShaderType.ATOMS)
    program = manager.get(ShaderType.ATOMS)
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from picogl.backend.modern.core.shader.program import ShaderProgram
from picogl.globals import PICOGL_SHADER_SRC_DIRECTORY
from picogl.shaders.manager import ShaderManager
from picogl.shaders.type import ShaderType


@dataclass
class ShaderRegistry:
    """Deprecated catalog facade; delegates to :class:`ShaderManager`.

    .. deprecated::
       Use :class:`~picogl.shaders.manager.ShaderManager` directly.
    """

    shader_directory: str | Path = field(
        default_factory=lambda: PICOGL_SHADER_SRC_DIRECTORY
    )
    _manager: ShaderManager = field(init=False, repr=False)

    def __post_init__(self) -> None:
        warnings.warn(
            "ShaderRegistry is deprecated; use picogl.ShaderManager instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        self._manager = ShaderManager(shader_directory=str(self.shader_directory))

    @property
    def shaders(self) -> dict[ShaderType, ShaderProgram]:
        """Loaded programs keyed by :class:`~picogl.shaders.type.ShaderType`."""
        return self._manager.shaders

    def load_and_add(self, shader_type: ShaderType) -> Optional[ShaderProgram]:
        """Load, compile, and register a shader program for *shader_type*."""
        self._manager.shader_directory = str(self.shader_directory)
        return self._manager.load(shader_type)

    def get(self, shader_type: ShaderType) -> Optional[ShaderProgram]:
        """Return a previously loaded program, or ``None``."""
        return self._manager.get(shader_type)

    def has(self, shader_type: ShaderType) -> bool:
        """Return whether *shader_type* is registered."""
        return self._manager.has(shader_type)

    def release_all(self) -> None:
        """Release every registered program."""
        self._manager.release_shaders()
