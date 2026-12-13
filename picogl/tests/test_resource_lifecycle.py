"""Resource delete / re-upload / idempotency tests (mocked GL)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from picogl.backend.geometry.mesh import GPUMesh
from picogl.errors import GLContextError
from picogl.renderer.glmesh import GLMesh
from picogl.renderer.meshdata import MeshData
from picogl.backend.modern.core.shader.program import ShaderProgram


def test_gpumesh_close_aliases_delete() -> None:
    class _Mesh(GPUMesh):
        def __init__(self) -> None:
            self.deleted = 0

        def bind(self) -> None:
            return None

        def draw(self, mode: int) -> None:
            return None

        def delete(self) -> None:
            self.deleted += 1

    mesh = _Mesh()
    mesh.close()
    mesh.close()
    assert mesh.deleted == 2


def test_glmesh_delete_is_idempotent() -> None:
    mesh = MeshData.from_raw(
        vertices=np.zeros((3, 3), dtype=np.float32),
        colors=np.ones((3, 3), dtype=np.float32),
    )
    gl_mesh = GLMesh.from_mesh_data(mesh)
    gl_mesh.vao = MagicMock()
    with patch("picogl.renderer.glmesh.gl_release_vertex_array_object") as release:
        gl_mesh.delete()
        gl_mesh.delete()
        gl_mesh.close()
    assert release.call_count == 1
    assert gl_mesh.vao is None


def test_meshdata_close_clears_cpu_arrays() -> None:
    mesh = MeshData.from_raw(
        vertices=np.zeros((3, 3), dtype=np.float32),
        colors=np.ones((3, 3), dtype=np.float32),
    )
    mesh.close()
    mesh.close()
    assert mesh.vertices is None
    assert mesh.colors is None


def test_meshdata_draw_emits_deprecation(recwarn: pytest.WarningsRecorder) -> None:
    mesh = MeshData.from_raw(
        vertices=np.zeros((3, 3), dtype=np.float32),
        colors=np.ones((3, 3), dtype=np.float32),
    )
    mesh.vao = MagicMock()
    mesh.vao.draw = MagicMock()
    with patch("picogl.renderer.meshdata.execute_draw_spec"):
        mesh.draw()
    assert any(issubclass(w.category, DeprecationWarning) for w in recwarn)


def test_glmesh_delete_retains_resource_when_context_is_invalid() -> None:
    gl_mesh = GLMesh(vertices=np.zeros((3, 3), dtype=np.float32))
    vao = MagicMock()
    vao.is_valid_in_current_context.return_value = False
    gl_mesh.vao = vao
    gl_mesh.index_count = 3

    with pytest.raises(GLContextError, match="owning context"):
        gl_mesh.delete()

    assert gl_mesh.vao is vao
    assert gl_mesh.index_count == 3
    vao.delete.assert_not_called()


def test_shader_program_delete_frees_program_once() -> None:
    program = ShaderProgram(shader_name="owned")
    with patch("picogl.backend.modern.core.shader.program.log_gl_error"):
        program.program = 42

    with (
        patch("picogl.backend.modern.core.shader.program.require_gl_context"),
        patch("picogl.backend.modern.core.shader.program.glGetIntegerv", return_value=0),
        patch("picogl.backend.modern.core.shader.program.glDeleteProgram") as delete,
    ):
        program.delete()
        program.delete()

    delete.assert_called_once_with(42)
    assert program.program is None
