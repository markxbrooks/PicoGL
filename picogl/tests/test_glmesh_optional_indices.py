"""Regression tests for non-indexed GLMesh geometry."""

from unittest.mock import MagicMock, patch

import numpy as np
from picogl.backend.gl.enums import GLDrawMode
from picogl.renderer.glmesh import GLMesh
from picogl.renderer.meshdata import MeshData


def _vertices() -> np.ndarray:
    return np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
        dtype=np.float32,
    )


def test_glmesh_accepts_omitted_faces() -> None:
    mesh = GLMesh(vertices=_vertices())

    assert not mesh.use_indices
    assert mesh.indices.dtype == np.uint32
    assert mesh.indices.size == 0


def test_from_mesh_data_accepts_missing_indices() -> None:
    mesh_data = MeshData.from_raw(vertices=_vertices())

    mesh = GLMesh.from_mesh_data(mesh_data)

    assert not mesh.use_indices
    assert mesh.indices.size == 0


def test_non_indexed_upload_omits_ebo_and_draws_vertex_count() -> None:
    mesh = GLMesh(vertices=_vertices())
    vao = MagicMock()

    with patch("picogl.renderer.glmesh.VertexArrayObject", return_value=vao):
        mesh.upload()

    vao.add_ebo.assert_not_called()
    assert mesh.index_count == 3

    mesh.draw(mode=GLDrawMode.LINES)
    vao.draw.assert_called_once()
    assert vao.draw.call_args.args[0].count == 3
    assert vao.draw.call_args.args[0].mode == GLDrawMode.LINES


def test_indexed_faces_expand_all_attributes_when_indices_are_disabled() -> None:
    vertices = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 1.0, 0.0]],
        dtype=np.float32,
    )
    colors = vertices + 10.0
    normals = vertices + 20.0
    uvs = vertices[:, :2] + 30.0
    faces = np.array([[0, 1, 2], [1, 3, 2]], dtype=np.uint32)

    mesh = GLMesh(
        vertices=vertices,
        faces=faces,
        colors=colors,
        normals=normals,
        uvs=uvs,
        use_indices=False,
    )

    expanded_indices = faces.reshape(-1)
    np.testing.assert_array_equal(mesh.vertices, vertices[expanded_indices])
    np.testing.assert_array_equal(mesh.colors, colors[expanded_indices])
    np.testing.assert_array_equal(mesh.normals, normals[expanded_indices])
    np.testing.assert_array_equal(mesh.uvs, uvs[expanded_indices])
    assert mesh.indices.size == 0
    assert mesh.index_count == 6
    assert not mesh.use_indices


def test_indexed_faces_reject_out_of_range_indices_when_expanding() -> None:
    with np.testing.assert_raises_regex(ValueError, "outside the vertex array"):
        GLMesh(
            vertices=_vertices(),
            faces=np.array([[0, 1, 3]], dtype=np.uint32),
            use_indices=False,
        )
