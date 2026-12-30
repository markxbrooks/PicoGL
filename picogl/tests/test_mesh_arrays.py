"""Tests for CPU-side MeshArrays."""

from __future__ import annotations

import numpy as np
import pytest
from picogl.backend.gl.enums import GLDrawMode
from picogl.renderer.mesh_arrays import MeshArrays
from picogl.renderer.meshdata import MeshData


def test_mesh_arrays_casts_to_float32_and_uint32() -> None:
    mesh = MeshArrays(
        positions=np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float64),
        normals=np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float64),
        colors=np.array([0.1, 0.2, 0.3], dtype=np.float64),
        indices=np.array([0, 1, 0], dtype=np.int64),
    )
    assert mesh.positions.dtype == np.float32
    assert mesh.normals.dtype == np.float32
    assert mesh.colors is not None
    assert mesh.colors.dtype == np.float32
    assert mesh.colors.shape == (2, 3)
    assert mesh.indices is not None
    assert mesh.indices.dtype == np.uint32
    assert mesh.indexed is True
    np.testing.assert_allclose(mesh.colors[0], [0.1, 0.2, 0.3])
    np.testing.assert_allclose(mesh.colors[1], [0.1, 0.2, 0.3])


def test_mesh_arrays_rejects_bad_shapes() -> None:
    positions = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    normals = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    with pytest.raises(ValueError, match="positions"):
        MeshArrays(positions=np.array([1.0, 0.0, 0.0]), normals=normals)
    with pytest.raises(ValueError, match="normals"):
        MeshArrays(positions=positions, normals=np.array([[0.0, 0.0, 1.0]]))
    with pytest.raises(ValueError, match="colors"):
        MeshArrays(
            positions=positions,
            normals=normals,
            colors=np.array([[1.0, 0.0, 0.0]]),
        )
    with pytest.raises(ValueError, match="indices"):
        MeshArrays(
            positions=positions,
            normals=normals,
            indices=np.array([[0, 1]]),
        )


def test_mesh_arrays_rejects_out_of_range_indices() -> None:
    positions = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    normals = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    with pytest.raises(ValueError, match="out-of-range"):
        MeshArrays(
            positions=positions,
            normals=normals,
            indices=np.array([0, 2], dtype=np.uint32),
        )


def test_mesh_arrays_with_colors_returns_new_instance() -> None:
    mesh = MeshArrays(
        positions=np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32),
        normals=np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32),
        indices=np.array([0, 1, 0], dtype=np.uint32),
    )
    colors = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    colored = mesh.with_colors(colors)
    assert mesh.colors is None
    np.testing.assert_allclose(colored.colors, colors)
    np.testing.assert_array_equal(colored.positions, mesh.positions)
    np.testing.assert_array_equal(colored.indices, mesh.indices)


def test_mesh_arrays_as_meshdata_defaults_to_triangles() -> None:
    mesh = MeshArrays(
        positions=np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
            dtype=np.float32,
        ),
        normals=np.array(
            [[0.0, 0.0, 1.0], [0.0, 0.0, 1.0], [0.0, 0.0, 1.0]],
            dtype=np.float32,
        ),
        colors=np.array(
            [[1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]],
            dtype=np.float32,
        ),
    )
    data = mesh.as_meshdata()
    assert isinstance(data, MeshData)
    assert data.draw_info.mode == GLDrawMode.TRIANGLES
    assert data.draw_info.indexed is False
    np.testing.assert_allclose(data.vertices, mesh.positions)

    indexed = MeshArrays(
        positions=mesh.positions,
        normals=mesh.normals,
        colors=mesh.colors,
        indices=np.array([0, 1, 2], dtype=np.uint32),
    ).as_meshdata()
    assert indexed.draw_info.indexed is True
    assert indexed.draw_info.mode == GLDrawMode.TRIANGLES


def test_mesh_arrays_as_meshdata_accepts_draw_layout() -> None:
    mesh = MeshArrays(
        positions=np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float32),
        normals=np.zeros((2, 3), dtype=np.float32),
        colors=np.ones((2, 3), dtype=np.float32),
        indices=np.array([0, 1], dtype=np.uint32),
    )
    data = mesh.as_meshdata(
        mode=GLDrawMode.LINES,
        indexed=True,
        elements_per_item=2,
    )
    assert data.draw_info.mode == GLDrawMode.LINES
    assert data.draw_info.indexed is True
    assert data.draw_info.elements_per_item == 2
    assert data.draw_info.vertices_per_item is None


def test_mesh_arrays_accepts_texture_coordinates() -> None:
    mesh = MeshArrays(
        positions=np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32),
        normals=np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32),
        texcoords=np.array([[0.0, 0.0], [1.0, 1.0]], dtype=np.float64),
    )
    assert mesh.textured
    assert mesh.texcoords.dtype == np.float32
    np.testing.assert_allclose(mesh.texcoords, [[0.0, 0.0], [1.0, 1.0]])


def test_mesh_arrays_without_texture_coordinates_is_untextured() -> None:
    mesh = MeshArrays(
        positions=np.array([[1.0, 0.0, 0.0]], dtype=np.float32),
        normals=np.array([[0.0, 0.0, 1.0]], dtype=np.float32),
    )
    assert not mesh.textured
    assert mesh.texcoords is None


def test_mesh_arrays_rejects_misshapen_texture_coordinates() -> None:
    positions = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    normals = np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32)

    with pytest.raises(ValueError, match=r"shape \(N, 2\)"):
        MeshArrays(
            positions=positions,
            normals=normals,
            texcoords=np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]], dtype=np.float32),
        )

    with pytest.raises(ValueError, match="one UV per vertex"):
        MeshArrays(
            positions=positions,
            normals=normals,
            texcoords=np.array([[0.0, 0.0]], dtype=np.float32),
        )


def test_as_meshdata_carries_texture_coordinates_through() -> None:
    mesh = MeshArrays(
        positions=np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32),
        normals=np.array([[0.0, 0.0, 1.0], [0.0, 0.0, 1.0]], dtype=np.float32),
        texcoords=np.array([[0.25, 0.75], [0.5, 0.5]], dtype=np.float32),
    )
    data = mesh.as_meshdata(mode=GLDrawMode.TRIANGLES)
    assert isinstance(data, MeshData)
    assert data.texcoords is not None
    np.testing.assert_allclose(data.texcoords, [[0.25, 0.75], [0.5, 0.5]])
