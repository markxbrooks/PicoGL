"""Tests for oriented tube geometry.

A tube exists so a gizmo edge has real thickness instead of depending on
``glLineWidth``, so the checks are the ones that would let a visibly wrong
edge through: endpoint placement, outward winding, unit normals, and counts
that follow the segment count.
"""

from __future__ import annotations

import numpy as np
import pytest

from picogl.core.geometry.tube import (
    MIN_TUBE_LENGTH,
    TubeGeometrySpec,
    TubeMesh,
    elements_per_tube,
    tube_mesh,
    valid_tubes,
    vertices_per_tube,
)
from picogl.renderer.mesh_arrays import MeshArrays

UNIT_CELL_CORNERS = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [1.0, 1.0, 0.0],
        [1.0, 0.0, 1.0],
        [0.0, 1.0, 1.0],
        [1.0, 1.0, 1.0],
    ]
)

UNIT_CELL_EDGES = [
    0, 1, 1, 4, 4, 2, 2, 0,
    3, 5, 5, 7, 7, 6, 6, 3,
    0, 3, 1, 5, 2, 6, 4, 7,
]


def _cell_endpoints(scale: float = 20.0) -> tuple[np.ndarray, np.ndarray]:
    corners = UNIT_CELL_CORNERS * scale
    return corners[UNIT_CELL_EDGES[0::2]], corners[UNIT_CELL_EDGES[1::2]]


def _assert_wound_outward(mesh: MeshArrays) -> None:
    triangles = mesh.indices.reshape(-1, 3)
    first = mesh.positions[triangles[:, 0]]
    second = mesh.positions[triangles[:, 1]]
    third = mesh.positions[triangles[:, 2]]
    face = np.cross(second - first, third - first)
    length = np.linalg.norm(face, axis=1)
    assert np.all(length > 1e-9), "a tube triangle is degenerate"
    face = face / length[:, None]
    vertex = mesh.normals[triangles].mean(axis=1)
    agreement = np.einsum("ij,ij->i", face, vertex)
    assert np.all(agreement > 0.0), (
        f"{int((agreement <= 0.0).sum())} tube triangles are wound inward"
    )


def test_a_tube_is_a_mesh_arrays_value_without_colors() -> None:
    mesh = tube_mesh(np.array([[0.0, 0.0, 0.0]]), np.array([[1.0, 0.0, 0.0]]))
    assert isinstance(mesh, MeshArrays)
    assert mesh.colors is None
    assert mesh.indexed


@pytest.mark.parametrize(
    "end",
    [
        [5.0, 0.0, 0.0],
        [0.0, 5.0, 0.0],
        [0.0, 0.0, 5.0],
        [0.0, 0.0, -5.0],
        [1.0, 2.0, 3.0],
    ],
)
def test_a_tube_is_wound_outward_along_any_axis(end: list[float]) -> None:
    """The axis parallel to z takes its own reference-vector branch."""
    mesh = tube_mesh(
        np.array([[0.0, 0.0, 0.0]]),
        np.array([end]),
        radius=0.2,
        segments=8,
    )
    _assert_wound_outward(mesh)


def test_a_tube_spans_its_endpoints() -> None:
    start = np.array([[1.0, 2.0, 3.0]])
    end = np.array([[1.0, 2.0, 9.0]])
    segments = 8
    mesh = tube_mesh(start, end, radius=0.5, segments=segments)

    # Cap centers sit exactly on the endpoints they close.
    wall = 2 * segments
    np.testing.assert_allclose(mesh.positions[wall], start[0], atol=1e-6)
    np.testing.assert_allclose(mesh.positions[wall + segments + 1], end[0], atol=1e-6)


def test_wall_vertices_sit_at_the_radius_about_the_axis() -> None:
    mesh = tube_mesh(
        np.array([[0.0, 0.0, -4.0]]),
        np.array([[0.0, 0.0, 4.0]]),
        radius=0.75,
        segments=12,
        capped=False,
    )
    distance = np.linalg.norm(mesh.positions[:, :2], axis=1)
    np.testing.assert_allclose(distance, 0.75, atol=1e-6)


def test_wall_normals_are_radial_and_cap_normals_axial() -> None:
    segments = 8
    mesh = tube_mesh(
        np.array([[0.0, 0.0, 0.0]]),
        np.array([[0.0, 0.0, 6.0]]),
        radius=0.4,
        segments=segments,
    )
    wall = 2 * segments
    np.testing.assert_allclose(mesh.normals[:wall, 2], 0.0, atol=1e-6)

    near = mesh.normals[wall:wall + segments + 1]
    far = mesh.normals[wall + segments + 1:]
    np.testing.assert_allclose(near, np.tile((0.0, 0.0, -1.0), (len(near), 1)), atol=1e-6)
    np.testing.assert_allclose(far, np.tile((0.0, 0.0, 1.0), (len(far), 1)), atol=1e-6)


@pytest.mark.parametrize("segments", [3, 8, 16, 32])
@pytest.mark.parametrize("capped", [True, False])
def test_counts_follow_the_segment_count(segments: int, capped: bool) -> None:
    starts, ends = _cell_endpoints()
    mesh = tube_mesh(starts, ends, radius=0.3, segments=segments, capped=capped)
    tubes = len(starts)
    assert mesh.positions.shape[0] == tubes * vertices_per_tube(segments, capped=capped)
    assert mesh.indices.size == tubes * elements_per_tube(segments, capped=capped)


def test_capping_adds_exactly_two_fans() -> None:
    segments = 10
    assert vertices_per_tube(segments, capped=True) - vertices_per_tube(
        segments, capped=False
    ) == 2 * (segments + 1)
    assert elements_per_tube(segments, capped=True) - elements_per_tube(
        segments, capped=False
    ) == 6 * segments


def test_a_twelve_edge_cell_is_well_formed() -> None:
    starts, ends = _cell_endpoints()
    mesh = tube_mesh(starts, ends, radius=0.3, segments=10)
    assert int(mesh.indices.max()) < mesh.positions.shape[0]
    assert mesh.indices.size % 3 == 0
    np.testing.assert_allclose(np.linalg.norm(mesh.normals, axis=1), 1.0, atol=1e-5)
    _assert_wound_outward(mesh)


def test_every_tube_gets_its_own_index_block() -> None:
    """Tube n's indices must not reach into tube n-1's vertices."""
    starts, ends = _cell_endpoints()
    segments = 6
    mesh = tube_mesh(starts, ends, radius=0.2, segments=segments)
    stride = vertices_per_tube(segments)
    per_tube = elements_per_tube(segments)
    for tube in range(len(starts)):
        block = mesh.indices[tube * per_tube:(tube + 1) * per_tube]
        assert block.min() >= tube * stride
        assert block.max() < (tube + 1) * stride


def test_a_zero_length_pair_is_dropped_not_raised() -> None:
    starts = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])
    ends = np.array([[0.0, 0.0, 0.0], [2.0, 2.0, 2.0]])
    mesh = tube_mesh(starts, ends, radius=0.1, segments=6)
    assert mesh.positions.shape[0] == vertices_per_tube(6)
    np.testing.assert_array_equal(valid_tubes(starts, ends), [False, True])


def test_valid_tubes_uses_the_documented_threshold() -> None:
    starts = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    ends = np.array([[MIN_TUBE_LENGTH * 2.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    np.testing.assert_array_equal(valid_tubes(starts, ends), [True, False])


def test_no_input_gives_an_empty_mesh_rather_than_an_error() -> None:
    mesh = tube_mesh(np.empty((0, 3)), np.empty((0, 3)))
    assert mesh.positions.shape == (0, 3)
    assert mesh.indices.size == 0


def test_mismatched_endpoint_counts_are_rejected() -> None:
    with pytest.raises(ValueError, match="one end"):
        tube_mesh(np.zeros((3, 3)), np.zeros((2, 3)))


@pytest.mark.parametrize(("radius", "segments"), [(0.0, 8), (-1.0, 8), (1.0, 2)])
def test_degenerate_parameters_are_rejected(radius: float, segments: int) -> None:
    with pytest.raises(ValueError):
        tube_mesh(
            np.array([[0.0, 0.0, 0.0]]),
            np.array([[1.0, 0.0, 0.0]]),
            radius=radius,
            segments=segments,
        )


def test_tube_mesh_build_matches_tube_mesh() -> None:
    starts, ends = _cell_endpoints()
    spec = TubeGeometrySpec(radius=0.25, segments=9, capped=True)
    built = TubeMesh(spec).build(starts, ends)
    expected = tube_mesh(starts, ends, radius=0.25, segments=9, capped=True)
    np.testing.assert_allclose(built.positions, expected.positions)
    np.testing.assert_allclose(built.normals, expected.normals)
    np.testing.assert_array_equal(built.indices, expected.indices)


def test_spec_counts_describe_what_build_produces() -> None:
    starts, ends = _cell_endpoints()
    builder = TubeMesh(TubeGeometrySpec(radius=0.2, segments=7))
    mesh = builder.build(starts, ends)
    assert mesh.positions.shape[0] == len(starts) * builder.vertices_per_item
    assert mesh.indices.size == len(starts) * builder.elements_per_item


def test_colors_attach_per_tube_through_with_colors() -> None:
    """Geometry stays colorless; a caller expands its own per-tube color."""
    starts = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    ends = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    builder = TubeMesh(TubeGeometrySpec(radius=0.05, segments=6))
    mesh = builder.build(starts, ends)

    axis_colors = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    expanded = np.repeat(axis_colors, builder.vertices_per_item, axis=0)
    colored = mesh.with_colors(expanded)

    assert colored.colors.shape == colored.positions.shape
    np.testing.assert_allclose(colored.colors[0], (1.0, 0.0, 0.0))
    np.testing.assert_allclose(colored.colors[builder.vertices_per_item], (0.0, 1.0, 0.0))
    np.testing.assert_allclose(colored.colors[-1], (0.0, 0.0, 1.0))
