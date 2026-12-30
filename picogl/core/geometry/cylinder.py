"""Cylinder geometry helpers (pure math, no OpenGL)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from picogl.core.geometry.revolution import DEFAULT_SEGMENTS, build_cap, ring_angles
from picogl.renderer.mesh_arrays import MeshArrays

DEFAULT_CYLINDER_RADIUS = 1.0

DEFAULT_CYLINDER_HEIGHT = 2.0

DEFAULT_CYLINDER_SEGMENTS = DEFAULT_SEGMENTS


def cylinder_mesh(
    radius: float = DEFAULT_CYLINDER_RADIUS,
    height: float = DEFAULT_CYLINDER_HEIGHT,
    segments: int = DEFAULT_CYLINDER_SEGMENTS,
    *,
    capped: bool = True,
) -> MeshArrays:
    """Build a cylinder triangle mesh centered at the origin.

    This is a geometry producer only: it does not instance, color, texture
    or batch cylinders. The axis of revolution is ``z``, matching
    :func:`~picogl.core.geometry.sphere.sphere_mesh`, and the wall spans
    ``-height / 2`` to ``+height / 2``.

    Vertices are duplicated wherever an attribute is discontinuous, so the
    shading is right at the cost of a larger buffer: the wall's seam is
    split because its two halves need ``u = 0`` and ``u = 1``, and each cap
    owns its rim because a flat cap normal cannot be shared with the
    smooth radial normal of the wall.

    :param radius: Cylinder radius
    :param height: Extent along the axis of revolution
    :param segments: Radial subdivisions
    :param capped: Whether to close both ends
    :return: :class:`~picogl.renderer.mesh_arrays.MeshArrays` with
        origin-centered positions, normals, texture coordinates and
        triangle indices (no colors)
    :raises ValueError: When *radius* or *height* is not positive, or
        *segments* is below three
    """
    if radius <= 0.0:
        raise ValueError(f"Cylinder radius must be positive: {radius}")
    if height <= 0.0:
        raise ValueError(f"Cylinder height must be positive: {height}")

    angles = ring_angles(segments, closed=True)
    cos = np.cos(angles)
    sin = np.sin(angles)

    half = 0.5 * float(height)
    ring_x = float(radius) * cos
    ring_y = float(radius) * sin

    bottom = np.stack((ring_x, ring_y, np.full_like(cos, -half)), axis=-1)
    top = np.stack((ring_x, ring_y, np.full_like(cos, half)), axis=-1)
    positions = [np.vstack((bottom, top)).astype(np.float32, copy=False)]

    radial = np.stack((cos, sin, np.zeros_like(cos)), axis=-1)
    normals = [np.vstack((radial, radial)).astype(np.float32, copy=False)]

    u = angles / (2.0 * np.pi)
    wall_uv = np.vstack(
        (
            np.stack((u, np.zeros_like(u)), axis=-1),
            np.stack((u, np.ones_like(u)), axis=-1),
        )
    )
    texcoords = [wall_uv.astype(np.float32, copy=False)]

    stride = segments + 1
    lower = np.arange(segments, dtype=np.uint32)
    indices = [
        np.stack(
            (
                lower,
                lower + 1,
                lower + stride,
                lower + 1,
                lower + stride + 1,
                lower + stride,
            ),
            axis=-1,
        ).reshape(-1)
    ]

    if capped:
        offset = 2 * stride
        for z, outward in ((half, 1.0), (-half, -1.0)):
            cap = build_cap(
                radius=float(radius),
                z=z,
                outward_z=outward,
                segments=segments,
            )
            positions.append(cap.positions)
            normals.append(cap.normals)
            texcoords.append(cap.texcoords)
            indices.append(cap.indices + offset)
            offset += cap.positions.shape[0]

    return MeshArrays(
        positions=np.vstack(positions),
        normals=np.vstack(normals),
        indices=np.concatenate(indices),
        texcoords=np.vstack(texcoords),
    )


@dataclass(frozen=True, slots=True)
class CylinderGeometrySpec:
    """Parameters controlling cylinder mesh generation.

    This is configuration only: it does not build geometry. Pass an instance
    to :class:`CylinderMesh`.
    """

    radius: float = DEFAULT_CYLINDER_RADIUS
    height: float = DEFAULT_CYLINDER_HEIGHT
    segments: int = DEFAULT_CYLINDER_SEGMENTS
    capped: bool = True


class CylinderMesh:
    """Build origin-centered cylinder geometry from a :class:`CylinderGeometrySpec`.

    Derived vertex and index counts live here so the spec stays parameters
    only. :meth:`build` returns colorless
    :class:`~picogl.renderer.mesh_arrays.MeshArrays`.
    """

    def __init__(self, spec: CylinderGeometrySpec) -> None:
        self.spec = spec

    @property
    def vertices_per_item(self) -> int:
        """Number of vertices in one cylinder instance."""
        wall = 2 * (self.spec.segments + 1)
        if not self.spec.capped:
            return wall
        return wall + 2 * (self.spec.segments + 1)

    @property
    def elements_per_item(self) -> int:
        """Number of triangle indices in one cylinder instance."""
        wall = 6 * self.spec.segments
        if not self.spec.capped:
            return wall
        return wall + 6 * self.spec.segments

    def build(self) -> MeshArrays:
        """Build a cylinder template centered at the origin.

        :return: Positions, normals, texture coordinates and indices with no
            colors
        """
        return cylinder_mesh(
            radius=self.spec.radius,
            height=self.spec.height,
            segments=self.spec.segments,
            capped=self.spec.capped,
        )
