"""Lifecycle hooks for :class:`~picogl.shaders.manager.ShaderManager`.

Applications attach a :class:`ShaderLifecycleAdapter` (or compatible object)
instead of subclassing the manager for fog, clipping, or cache behaviour.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional, Protocol, runtime_checkable

if TYPE_CHECKING:
    from picogl.backend.modern.core.shader.program import ShaderProgram
    from picogl.shaders.manager import ShaderManager
    from picogl.shaders.type import ShaderType


@runtime_checkable
class ShaderLifecycleAdapter(Protocol):
    """Optional callbacks invoked around shader catalog and bind events.

    All methods are optional at the call site: :class:`ShaderManager` only
    invokes a hook when the attribute exists and is callable. Implement the
    methods you need; unused ones may be omitted.
    """

    def on_catalog_reset(self, manager: "ShaderManager") -> None:
        """Programs were (or are about to be) released / fully reloaded."""

    def on_shader_replaced(
        self,
        manager: "ShaderManager",
        shader_type: "ShaderType",
        old_program_id: Optional[int],
    ) -> None:
        """One catalog entry was replaced; *old_program_id* may be ``None``."""

    def on_program_bound(
        self,
        manager: "ShaderManager",
        program: "ShaderProgram",
        *,
        previous_program_id: Optional[int],
    ) -> None:
        """A program was bound successfully; sync view uniforms here."""
