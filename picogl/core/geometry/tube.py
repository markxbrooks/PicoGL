"""Oriented tube geometry: cylinders spanning arbitrary endpoint pairs.

:mod:`picogl.core.geometry.cylinder` builds one cylinder centered on the
origin, which is what an instanced renderer wants: a single template placed
many times by a transform. A gizmo wants the opposite -- a handful of
cylinders, each already spanning two known points -- and that is what this
module builds.

The two are the same shape seen from different ends of the pipeline, so
neither replaces the other. This one exists because drawing an edge as a
line leaves its width at the mercy of the GL profile: a Core profile
rasterizes every line at 1 pixel and rejects any other width outright. A
tube has real geometry, so it has the same thickness everywhere.

Colors stay out of the geometry. Expand a per-tube color with
:attr:`TubeMesh.vertices_per_item` and attach it with
:meth:`~picogl.renderer.mesh_arrays.MeshArrays.with_colors`.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass

import numpy as np

from picogl.core.geometry.revolution import DEFAULT_SEGMENTS, ring_angles
from picogl.renderer.mesh_arrays import MeshArrays

MIN_TUBE_LENGTH = 1e-12
"""Shorter than this and a tube has no direction to be built along."""

DEFAULT_TUBE_RADIUS = 0.1

_PARALLEL_Z = 0.99
"""Above this the axis is too close to ``z`` to use ``z`` as a reference."""


@functools.lru_cache(maxsize=32)
def _ring_trig(segments: int) -> tuple[np.ndarray, np.ndarray]:
    """Return cached ``(cos, sin)`` for one unclosed ring of *segments*."""
    angles = ring_angles(segments, closed=False)
    return np.cos(angles), np.sin(angles)


@functools.lru_cache(maxsize=32)
def _side_indices(segments: int) -> np.ndarray:
    """Return the side wall's triangle indices, local to one tube.

    The wall's vertices are interleaved as ``start, end`` pairs around the
    ring, so vertex ``2k`` is on the start ring and ``2k + 1`` on the end.
    """
    k = np.arange(segments, dtype=np.uint32)
    k1 = (k + 1) % np.uint32(segments)
    return np.stack(
        (2 * k, 2 * k1, 2 * k + 1, 2 * k1, 2 * k1 + 1, 2 * k + 1),
        axis=1,
    ).reshape(-1)


@functools.lru_cache(maxsize=32)
def _cap_indices(segments: int, *, forward: bool) -> np.ndarray:
    """Return one cap's fan indices, local to that cap's center vertex.

    ``cross(radial[j], radial[j + 1])`` points along the tube's own
    direction, so the ring order already winds the far cap outward and the
    near cap has to be reversed.

    :param segments: Radial subdivisions
    :param forward: True for the cap whose outward normal is the tube's
        direction, False for the one facing back along it
    :return: ``3 * segments`` indices, with the center at local index 0
    """
    k = np.arange(segments, dtype=np.uint32)
    first = k + 1
    second = (k + 1) % np.uint32(segments) + 1
    center = np.zeros(segments, dtype=np.uint32)
    if forward:
        fan = np.stack((center, first, second), axis=1)
    else:
        fan = np.stack((center, second, first), axis=1)
    return fan.reshape(-1)


def _orthonormal_basis(directions: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return two unit vectors spanning the plane normal to each direction.

    :param directions: ``(N, 3)`` unit axes
    :return: ``(basis_u, basis_v)``, each ``(N, 3)``
    """
    parallel_z = np.abs(directions[:, 2]) > _PARALLEL_Z
    references = np.where(
        parallel_z[:, None],
        np.array([1.0, 0.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
    )
    basis_u = np.cross(directions, references)
    basis_u /= np.linalg.norm(basis_u, axis=1, keepdims=True)
    basis_v = np.cross(directions, basis_u)
    return basis_u, basis_v


def tube_mesh(
    starts: np.ndarray,
    ends: np.ndarray,
    *,
    radius: float = DEFAULT_TUBE_RADIUS,
    segments: int = DEFAULT_SEGMENTS,
    capped: bool = True,
) -> MeshArrays:
    """Build one oriented tube per ``(start, end)`` pair.

    This is a geometry producer only: it does not color or draw tubes. The
    side wall carries smooth radial normals and each cap a flat one, so cap
    vertices are not shared with the wall.

    Degenerate pairs -- those shorter than :data:`MIN_TUBE_LENGTH` -- are
    dropped rather than raising, because a caller feeding a lattice or a
    path cannot always know in advance that two points coincide. Use
    :func:`valid_tubes` when the caller needs to know which survived, such
    as to line colors up with tubes.

    :param starts: ``(N, 3)`` world-space origins
    :param ends: ``(N, 3)`` world-space termini
    :param radius: Tube radius
    :param segments: Radial subdivisions
    :param capped: Whether to close both ends
    :return: :class:`~picogl.renderer.mesh_arrays.MeshArrays` with
        positions, normals and triangle indices (no colors)
    :raises ValueError: When *radius* is not positive, *segments* is below
        three, or the two endpoint arrays differ in length
    """
    if radius <= 0.0:
        raise ValueError(f"Tube radius must be positive: {radius}")

    starts_a = np.asarray(starts, dtype=np.float64).reshape(-1, 3)
    ends_a = np.asarray(ends, dtype=np.float64).reshape(-1, 3)
    if starts_a.shape[0] != ends_a.shape[0]:
        raise ValueError(
            f"Each start needs one end: {starts_a.shape[0]} vs {ends_a.shape[0]}"
        )

    cosines, sines = _ring_trig(int(segments))

    valid = valid_tubes(starts_a, ends_a)
    starts_a = starts_a[valid]
    ends_a = ends_a[valid]
    count = int(starts_a.shape[0])
    if count == 0:
        return _empty_tube_mesh()

    axis = ends_a - starts_a
    directions = axis / np.linalg.norm(axis, axis=1)[:, None]
    basis_u, basis_v = _orthonormal_basis(directions)

    radial = (
        basis_u[:, None, :] * cosines[None, :, None]
        + basis_v[:, None, :] * sines[None, :, None]
    )
    near_ring = starts_a[:, None, :] + radial * radius
    far_ring = ends_a[:, None, :] + radial * radius

    wall = np.stack((near_ring, far_ring), axis=2).reshape(count, -1, 3)
    wall_normals = np.repeat(radial[:, :, None, :], 2, axis=2).reshape(count, -1, 3)

    blocks = [wall]
    normal_blocks = [wall_normals]
    local_indices = [_side_indices(int(segments))]

    if capped:
        wall_vertices = 2 * int(segments)
        cap_vertices = int(segments) + 1
        for ring, center, outward, forward, offset in (
            (near_ring, starts_a, -directions, False, wall_vertices),
            (far_ring, ends_a, directions, True, wall_vertices + cap_vertices),
        ):
            blocks.append(np.concatenate((center[:, None, :], ring), axis=1))
            normal_blocks.append(
                np.repeat(outward[:, None, :], cap_vertices, axis=1)
            )
            local_indices.append(
                _cap_indices(int(segments), forward=forward) + np.uint32(offset)
            )

    positions = np.concatenate(blocks, axis=1).reshape(-1, 3)
    normals = np.concatenate(normal_blocks, axis=1).reshape(-1, 3)

    per_tube = np.concatenate(local_indices)
    tube_offsets = np.arange(count, dtype=np.uint32) * np.uint32(
        vertices_per_tube(int(segments), capped=capped)
    )
    indices = (per_tube[None, :] + tube_offsets[:, None]).reshape(-1)

    return MeshArrays(
        positions=positions.astype(np.float32, copy=False),
        normals=normals.astype(np.float32, copy=False),
        indices=np.asarray(indices, dtype=np.uint32),
    )


def valid_tubes(starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Return a mask of the endpoint pairs long enough to build.

    :param starts: ``(N, 3)`` world-space origins
    :param ends: ``(N, 3)`` world-space termini
    :return: ``(N,)`` boolean mask, True where the pair spans a real axis
    """
    starts_a = np.asarray(starts, dtype=np.float64).reshape(-1, 3)
    ends_a = np.asarray(ends, dtype=np.float64).reshape(-1, 3)
    lengths = np.linalg.norm(ends_a - starts_a, axis=1)
    return lengths >= MIN_TUBE_LENGTH


def vertices_per_tube(segments: int, *, capped: bool = True) -> int:
    """Return the vertex count of one tube.

    :param segments: Radial subdivisions
    :param capped: Whether both ends are closed
    :return: Vertices in one tube
    """
    wall = 2 * segments
    return wall + 2 * (segments + 1) if capped else wall


def elements_per_tube(segments: int, *, capped: bool = True) -> int:
    """Return the triangle-index count of one tube.

    :param segments: Radial subdivisions
    :param capped: Whether both ends are closed
    :return: Indices in one tube
    """
    wall = 6 * segments
    return wall + 6 * segments if capped else wall


def _empty_tube_mesh() -> MeshArrays:
    """Return zero-vertex indexed tube arrays."""
    empty = np.empty((0, 3), dtype=np.float32)
    return MeshArrays(
        positions=empty,
        normals=empty,
        indices=np.empty((0,), dtype=np.uint32),
    )


@dataclass(frozen=True, slots=True)
class TubeGeometrySpec:
    """Parameters controlling tube mesh generation.

    This is configuration only: it does not build geometry. Pass an instance
    to :class:`TubeMesh`.
    """

    radius: float = DEFAULT_TUBE_RADIUS
    segments: int = DEFAULT_SEGMENTS
    capped: bool = True


class TubeMesh:
    """Build oriented tubes from a :class:`TubeGeometrySpec`.

    Derived vertex and index counts live here so the spec stays parameters
    only. :meth:`build` returns colorless
    :class:`~picogl.renderer.mesh_arrays.MeshArrays`.
    """

    def __init__(self, spec: TubeGeometrySpec) -> None:
        self.spec = spec

    @property
    def vertices_per_item(self) -> int:
        """Number of vertices in one tube."""
        return vertices_per_tube(self.spec.segments, capped=self.spec.capped)

    @property
    def elements_per_item(self) -> int:
        """Number of triangle indices in one tube."""
        return elements_per_tube(self.spec.segments, capped=self.spec.capped)

    def build(self, starts: np.ndarray, ends: np.ndarray) -> MeshArrays:
        """Build one tube per endpoint pair.

        :param starts: ``(N, 3)`` world-space origins
        :param ends: ``(N, 3)`` world-space termini
        :return: Positions, normals and indices with no colors
        """
        return tube_mesh(
            starts,
            ends,
            radius=self.spec.radius,
            segments=self.spec.segments,
            capped=self.spec.capped,
        )
