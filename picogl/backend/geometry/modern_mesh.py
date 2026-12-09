"""Modern VAO-based GPU mesh."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from picogl.backend.gl.api import gl_draw_elements
from picogl.backend.gl.enums import GLNumeric
from picogl.backend.geometry.mesh import GPUMesh

if TYPE_CHECKING:
    from picogl.renderer.glmesh import GLMesh


class ModernMesh(GPUMesh):
    """VAO-backed mesh; wraps :class:`GLMesh` or a pre-uploaded VAO object."""

    def __init__(
        self,
        *,
        gl_mesh: Optional["GLMesh"] = None,
        vao: Any = None,
        index_count: int = 0,
    ):
        if gl_mesh is None and vao is None:
            raise ValueError("ModernMesh requires gl_mesh or vao")
        self._gl_mesh = gl_mesh
        self._vao = vao if gl_mesh is None else gl_mesh.vao
        self._index_count = index_count if gl_mesh is None else gl_mesh.index_count

    def bind(self) -> None:
        if self._gl_mesh is not None:
            self._gl_mesh.upload()
            self._gl_mesh.bind()
            return
        if self._vao is None:
            return
        try:
            enter = self._vao.__enter__
        except AttributeError:
            try:
                self._vao.bind()
            except AttributeError:
                return
        else:
            enter()

    def unbind(self) -> None:
        if self._gl_mesh is not None:
            self._gl_mesh.unbind()
            return
        if self._vao is None:
            return
        try:
            exit_ = self._vao.__exit__
        except AttributeError:
            try:
                self._vao.unbind()
            except AttributeError:
                return
        else:
            exit_(None, None, None)

    def draw(self, mode: int) -> None:
        if self._gl_mesh is not None:
            self._gl_mesh.draw(mode=mode)
            return
        try:
            mesh = self._vao.mesh
        except AttributeError:
            mesh = None
        if mesh is not None:
            mesh.draw(mode=mode)
            return
        if self._index_count:
            gl_draw_elements(
                int(self._index_count),
                GLNumeric.UNSIGNED_INT,
                mode,
                pointer=None,
            )
            return
        raise RuntimeError("ModernMesh has no GLMesh or MeshData to draw")

    def delete(self) -> None:
        if self._gl_mesh is not None:
            self._gl_mesh.delete()
