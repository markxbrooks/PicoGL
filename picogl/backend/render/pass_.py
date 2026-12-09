"""Render pass primitive."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, Optional, Protocol

from picogl.backend.state import RenderState, gl_value
from picogl.errors import GLStateError

if TYPE_CHECKING:
    from picogl.backend.geometry.mesh import GPUMesh
    from picogl.backend.gl.backend import GLBackend
    from picogl.backend.render.resources import Texture


class _PipelineLike(Protocol):
    """Minimal pipeline bind protocol used by structured passes."""

    def bind(self) -> None: ...

    def unbind(self) -> None: ...


@dataclass
class RenderPass:
    """Declarative render pass with state and optional geometry submission.

    Preferred geometry path (Phase 3)::

        RenderPass(
            name="cube",
            state=RenderState(...),
            pipeline=shader_pipeline,
            gpu_mesh=modern_mesh,
            mode=GLDrawMode.TRIANGLES,
        )

    Legacy callback path remains supported via ``execute_fn``.
    """

    name: str
    state: RenderState
    execute_fn: Optional[Callable[[], None]] = None
    reads: list["Texture"] = field(default_factory=list)
    writes: list["Texture"] = field(default_factory=list)
    pipeline: Optional[_PipelineLike] = None
    gpu_mesh: Optional["GPUMesh"] = None
    mode: Optional[object] = None

    def execute(self, backend: "GLBackend") -> None:
        """Apply state, then draw ``gpu_mesh`` or run ``execute_fn``."""
        backend.apply_state(self.state)
        if self.pipeline is not None and self.gpu_mesh is not None:
            self._execute_geometry()
            return
        if self.execute_fn is not None:
            self.execute_fn()
            return
        raise GLStateError(
            f"RenderPass {self.name!r} needs pipeline+gpu_mesh or execute_fn"
        )

    def _execute_geometry(self) -> None:
        pipeline = self.pipeline
        mesh = self.gpu_mesh
        if pipeline is None or mesh is None:
            raise GLStateError(f"RenderPass {self.name!r} missing geometry inputs")
        if self.mode is None:
            raise GLStateError(f"RenderPass {self.name!r} requires mode")
        draw_mode = gl_value(self.mode)
        pipeline.bind()
        try:
            mesh.bind()
            try:
                mesh.draw(draw_mode)
            finally:
                mesh.unbind()
        finally:
            pipeline.unbind()
