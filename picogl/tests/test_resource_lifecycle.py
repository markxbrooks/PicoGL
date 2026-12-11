"""Resource delete / re-upload / idempotency tests (mocked GL)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from picogl.backend.geometry.mesh import GPUMesh
from picogl.renderer.glmesh import GLMesh
from picogl.renderer.meshdata import MeshData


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
