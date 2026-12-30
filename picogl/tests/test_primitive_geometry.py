"""Tests for the cylinder and cone geometry producers.

The checks are the ones that catch a wrong primitive: bounds, index
validity, unit normals, outward winding, and counts that follow the
segment count.
"""

from __future__ import annotations

import numpy as np
import pytest

from picogl.core.geometry.cone import (
    ConeGeometrySpec,
    ConeMesh,
    cone_mesh,
)
from picogl.core.geometry.cylinder import (
    CylinderGeometrySpec,
    CylinderMesh,
    cylinder_mesh,
)
from picogl.core.geometry.revolution import build_cap, ring_angles
from picogl.renderer.mesh_arrays import MeshArrays


def _face_normals(mesh: MeshArrays) -> np.ndarray:
    """Unit geometric normal of every triangle, from its winding."""
    triangles = mesh.indices.reshape(-1, 3)
    first = mesh.positions[triangles[:, 0]]
    second = mesh.positions[triangles[:, 1]]
    third = mesh.positions[triangles[:, 2]]
    face = np.cross(second - first, third - first)
    length = np.linalg.norm(face, axis=1)
    assert np.all(length > 1e-9), "a triangle is degenerate"
    return face / length[:, None]


def _vertex_normals_per_face(mesh: MeshArrays) -> np.ndarray:
    """Mean of each triangle's three vertex normals."""
    triangles = mesh.indices.reshape(-1, 3)
    return mesh.normals[triangles].mean(axis=1)


def _assert_wound_outward(mesh: MeshArrays) -> None:
    """Every triangle's winding must agree with its vertex normals."""
    agreement = np.einsum(
        "ij,ij->i",
        _face_normals(mesh),
        _vertex_normals_per_face(mesh),
    )
    assert np.all(agreement > 0.0), (
        f"{int((agreement <= 0.0).sum())} triangles are wound inward"
    )


def _assert_well_formed(mesh: MeshArrays) -> None:
    """Shared invariants: shapes, index range, unit normals, UV range."""
    count = mesh.positions.shape[0]
    assert mesh.normals.shape == (count, 3)
    assert mesh.texcoords is not None
    assert mesh.texcoords.shape == (count, 2)
    assert mesh.indices is not None
    assert mesh.indices.size % 3 == 0
    assert int(mesh.indices.max()) < count

    lengths = np.linalg.norm(mesh.normals, axis=1)
    np.testing.assert_allclose(lengths, 1.0, atol=1e-6)

    assert mesh.texcoords.min() >= -1e-6
    assert mesh.texcoords.max() <= 1.0 + 1e-6


# --------------------------------------------------------------------------
# Cylinder
# --------------------------------------------------------------------------


def test_cylinder_is_well_formed_and_wound_outward() -> None:
    mesh = cylinder_mesh(radius=1.0, height=2.0, segments=12)
    _assert_well_formed(mesh)
    _assert_wound_outward(mesh)


def test_cylinder_is_centred_on_the_origin() -> None:
    mesh = cylinder_mesh(radius=0.75, height=3.0, segments=16)
    low = mesh.positions.min(axis=0)
    high = mesh.positions.max(axis=0)
    np.testing.assert_allclose(low, (-0.75, -0.75, -1.5), atol=1e-6)
    np.testing.assert_allclose(high, (0.75, 0.75, 1.5), atol=1e-6)


def test_cylinder_wall_vertices_sit_on_the_radius() -> None:
    mesh = cylinder_mesh(radius=2.0, height=1.0, segments=8, capped=False)
    radii = np.linalg.norm(mesh.positions[:, :2], axis=1)
    np.testing.assert_allclose(radii, 2.0, atol=1e-6)


def test_cylinder_wall_normals_are_radial() -> None:
    mesh = cylinder_mesh(radius=1.0, height=2.0, segments=8, capped=False)
    np.testing.assert_allclose(mesh.normals[:, 2], 0.0, atol=1e-6)
    expected = mesh.positions[:, :2] / 1.0
    np.testing.assert_allclose(mesh.normals[:, :2], expected, atol=1e-6)


def test_cylinder_cap_normals_are_flat() -> None:
    segments = 8
    mesh = cylinder_mesh(radius=1.0, height=2.0, segments=segments)
    caps = mesh.normals[2 * (segments + 1):]
    assert np.all(np.abs(caps[:, 0]) < 1e-6)
    assert np.all(np.abs(caps[:, 1]) < 1e-6)
    assert np.all(np.abs(np.abs(caps[:, 2]) - 1.0) < 1e-6)


def test_cylinder_seam_is_split_so_u_spans_the_full_range() -> None:
    segments = 6
    mesh = cylinder_mesh(radius=1.0, height=2.0, segments=segments)
    first = mesh.positions[0]
    seam_twin = mesh.positions[segments]
    np.testing.assert_allclose(first, seam_twin, atol=1e-6)
    assert mesh.texcoords[0][0] == pytest.approx(0.0)
    assert mesh.texcoords[segments][0] == pytest.approx(1.0)


@pytest.mark.parametrize("segments", [3, 8, 16, 32])
def test_cylinder_counts_follow_the_segment_count(segments: int) -> None:
    spec = CylinderGeometrySpec(segments=segments)
    builder = CylinderMesh(spec)
    mesh = builder.build()
    assert builder.vertices_per_item == 4 * (segments + 1)
    assert builder.elements_per_item == 12 * segments
    assert mesh.positions.shape[0] == builder.vertices_per_item
    assert mesh.indices.size == builder.elements_per_item


@pytest.mark.parametrize("segments", [3, 8, 16])
def test_uncapped_cylinder_counts_drop_the_caps(segments: int) -> None:
    spec = CylinderGeometrySpec(segments=segments, capped=False)
    builder = CylinderMesh(spec)
    mesh = builder.build()
    assert builder.vertices_per_item == 2 * (segments + 1)
    assert builder.elements_per_item == 6 * segments
    assert mesh.positions.shape[0] == builder.vertices_per_item
    assert mesh.indices.size == builder.elements_per_item


def test_cylinder_mesh_build_matches_cylinder_mesh() -> None:
    spec = CylinderGeometrySpec(radius=0.5, height=4.0, segments=9)
    built = CylinderMesh(spec).build()
    expected = cylinder_mesh(radius=0.5, height=4.0, segments=9)
    assert isinstance(built, MeshArrays)
    assert built.colors is None
    np.testing.assert_allclose(built.positions, expected.positions)
    np.testing.assert_allclose(built.normals, expected.normals)
    np.testing.assert_array_equal(built.indices, expected.indices)


@pytest.mark.parametrize(
    ("radius", "height", "segments"),
    [(0.0, 1.0, 8), (-1.0, 1.0, 8), (1.0, 0.0, 8), (1.0, -1.0, 8), (1.0, 1.0, 2)],
)
def test_cylinder_rejects_degenerate_parameters(
    radius: float, height: float, segments: int
) -> None:
    with pytest.raises(ValueError):
        cylinder_mesh(radius=radius, height=height, segments=segments)


# --------------------------------------------------------------------------
# Cone
# --------------------------------------------------------------------------


def test_cone_is_well_formed_and_wound_outward() -> None:
    mesh = cone_mesh(radius=1.0, height=2.0, segments=12)
    _assert_well_formed(mesh)
    _assert_wound_outward(mesh)


def test_cone_is_centred_on_the_origin() -> None:
    mesh = cone_mesh(radius=0.5, height=4.0, segments=16)
    low = mesh.positions.min(axis=0)
    high = mesh.positions.max(axis=0)
    np.testing.assert_allclose(low, (-0.5, -0.5, -2.0), atol=1e-6)
    np.testing.assert_allclose(high, (0.5, 0.5, 2.0), atol=1e-6)


def test_cone_apex_is_duplicated_once_per_segment() -> None:
    segments = 7
    mesh = cone_mesh(radius=1.0, height=2.0, segments=segments, capped=False)
    apexes = mesh.positions[:segments]
    np.testing.assert_allclose(apexes, np.tile((0.0, 0.0, 1.0), (segments, 1)), atol=1e-6)
    # Each apex carries its own segment's normal, so none repeat.
    assert len(np.unique(mesh.normals[:segments], axis=0)) == segments


def test_cone_side_normals_tilt_by_the_slant() -> None:
    radius, height = 3.0, 4.0
    mesh = cone_mesh(radius=radius, height=height, segments=8, capped=False)
    # slant = 5, so the axial component of every side normal is radius/slant.
    np.testing.assert_allclose(mesh.normals[:, 2], radius / 5.0, atol=1e-6)


def test_cone_base_normals_are_flat() -> None:
    segments = 8
    mesh = cone_mesh(radius=1.0, height=2.0, segments=segments)
    base = mesh.normals[2 * segments + 1:]
    np.testing.assert_allclose(base, np.tile((0.0, 0.0, -1.0), (len(base), 1)), atol=1e-6)


@pytest.mark.parametrize("segments", [3, 8, 16, 32])
def test_cone_counts_follow_the_segment_count(segments: int) -> None:
    spec = ConeGeometrySpec(segments=segments)
    builder = ConeMesh(spec)
    mesh = builder.build()
    assert builder.vertices_per_item == 3 * segments + 2
    assert builder.elements_per_item == 6 * segments
    assert mesh.positions.shape[0] == builder.vertices_per_item
    assert mesh.indices.size == builder.elements_per_item


@pytest.mark.parametrize("segments", [3, 8, 16])
def test_uncapped_cone_counts_drop_the_base(segments: int) -> None:
    spec = ConeGeometrySpec(segments=segments, capped=False)
    builder = ConeMesh(spec)
    mesh = builder.build()
    assert builder.vertices_per_item == 2 * segments + 1
    assert builder.elements_per_item == 3 * segments
    assert mesh.positions.shape[0] == builder.vertices_per_item
    assert mesh.indices.size == builder.elements_per_item


def test_cone_mesh_build_matches_cone_mesh() -> None:
    spec = ConeGeometrySpec(radius=2.0, height=1.0, segments=11)
    built = ConeMesh(spec).build()
    expected = cone_mesh(radius=2.0, height=1.0, segments=11)
    assert isinstance(built, MeshArrays)
    assert built.colors is None
    np.testing.assert_allclose(built.positions, expected.positions)
    np.testing.assert_allclose(built.normals, expected.normals)
    np.testing.assert_array_equal(built.indices, expected.indices)


@pytest.mark.parametrize(
    ("radius", "height", "segments"),
    [(0.0, 1.0, 8), (-1.0, 1.0, 8), (1.0, 0.0, 8), (1.0, -1.0, 8), (1.0, 1.0, 2)],
)
def test_cone_rejects_degenerate_parameters(
    radius: float, height: float, segments: int
) -> None:
    with pytest.raises(ValueError):
        cone_mesh(radius=radius, height=height, segments=segments)


# --------------------------------------------------------------------------
# Shared revolution helpers
# --------------------------------------------------------------------------


def test_ring_angles_closes_only_when_asked() -> None:
    closed = ring_angles(8, closed=True)
    opened = ring_angles(8, closed=False)
    assert closed.shape == (9,)
    assert opened.shape == (8,)
    assert closed[0] == pytest.approx(0.0)
    assert closed[-1] == pytest.approx(2.0 * np.pi, abs=1e-6)
    np.testing.assert_allclose(opened, closed[:-1])


@pytest.mark.parametrize("segments", [0, 1, 2])
def test_ring_angles_rejects_a_ring_that_cannot_enclose_area(segments: int) -> None:
    with pytest.raises(ValueError):
        ring_angles(segments, closed=True)


def test_build_cap_puts_the_centre_first() -> None:
    cap = build_cap(radius=1.0, z=0.5, outward_z=1.0, segments=6)
    assert cap.positions.shape == (7, 3)
    np.testing.assert_allclose(cap.positions[0], (0.0, 0.0, 0.5), atol=1e-6)
    np.testing.assert_allclose(cap.texcoords[0], (0.5, 0.5), atol=1e-6)
    assert cap.indices.size == 3 * 6


def test_build_cap_reverses_winding_for_the_far_face() -> None:
    near = build_cap(radius=1.0, z=1.0, outward_z=1.0, segments=5)
    far = build_cap(radius=1.0, z=-1.0, outward_z=-1.0, segments=5)
    near_tri = near.indices.reshape(-1, 3)
    far_tri = far.indices.reshape(-1, 3)
    # Same fan, opposite rim order.
    np.testing.assert_array_equal(near_tri[:, 1], far_tri[:, 2])
    np.testing.assert_array_equal(near_tri[:, 2], far_tri[:, 1])


def test_build_cap_rejects_a_cap_facing_nowhere() -> None:
    with pytest.raises(ValueError):
        build_cap(radius=1.0, z=0.0, outward_z=0.0, segments=8)
