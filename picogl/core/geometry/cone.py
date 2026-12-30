"""Cone geometry helpers (pure math, no OpenGL)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from picogl.core.geometry.revolution import DEFAULT_SEGMENTS, build_cap, ring_angles
from picogl.renderer.mesh_arrays import MeshArrays

DEFAULT_CONE_RADIUS = 1.0

DEFAULT_CONE_HEIGHT = 2.0

DEFAULT_CONE_SEGMENTS = DEFAULT_SEGMENTS


def cone_mesh(
    radius: float = DEFAULT_CONE_RADIUS,
    height: float = DEFAULT_CONE_HEIGHT,
    segments: int = DEFAULT_CONE_SEGMENTS,
    *,
    capped: bool = True,
) -> MeshArrays:
    """Build a cone triangle mesh centered at the origin.

    This is a geometry producer only: it does not instance, color, texture
    or batch cones. The axis of revolution is ``z``, matching
    :func:`~picogl.core.geometry.sphere.sphere_mesh`: the apex sits at
    ``+height / 2`` and the base at ``-height / 2``.

    The apex is duplicated once per segment. A single shared apex has no
    one normal -- the surface arrives there from every direction at once --
    so each side triangle gets its own apex vertex carrying the normal of
    the segment it belongs to. The base rim is duplicated for the same
    reason the cylinder's is: a flat cap normal cannot be shared with the
    side's.

    :param radius: Base radius
    :param height: Extent along the axis of revolution
    :param segments: Radial subdivisions
    :param capped: Whether to close the base
    :return: :class:`~picogl.renderer.mesh_arrays.MeshArrays` with
        origin-centered positions, normals, texture coordinates and
        triangle indices (no colors)
    :raises ValueError: When *radius* or *height* is not positive, or
        *segments* is below three
    """
    if radius <= 0.0:
        raise ValueError(f"Cone radius must be positive: {radius}")
    if height <= 0.0:
        raise ValueError(f"Cone height must be positive: {height}")

    angles = ring_angles(segments, closed=True)
    half = 0.5 * float(height)

    # The side normal tilts away from the axis by the slant: its radial
    # component is the height and its z component the radius, normalized.
    slant = float(np.hypot(radius, height))
    radial_scale = float(height) / slant
    axial = float(radius) / slant

    cos = np.cos(angles)
    sin = np.sin(angles)

    rim = np.stack(
        (float(radius) * cos, float(radius) * sin, np.full_like(cos, -half)),
        axis=-1,
    )
    rim_normals = np.stack(
        (radial_scale * cos, radial_scale * sin, np.full_like(cos, axial)),
        axis=-1,
    )
    u = angles / (2.0 * np.pi)
    rim_uv = np.stack((u, np.zeros_like(u)), axis=-1)

    # One apex per segment, normal taken at the segment's mid-angle.
    mid = 0.5 * (angles[:-1] + angles[1:])
    apex = np.tile(np.asarray((0.0, 0.0, half), dtype=np.float32), (segments, 1))
    apex_normals = np.stack(
        (
            radial_scale * np.cos(mid),
            radial_scale * np.sin(mid),
            np.full(segments, axial, dtype=np.float32),
        ),
        axis=-1,
    )
    apex_uv = np.stack((mid / (2.0 * np.pi), np.ones(segments)), axis=-1)

    positions = [apex, rim.astype(np.float32, copy=False)]
    normals = [
        apex_normals.astype(np.float32, copy=False),
        rim_normals.astype(np.float32, copy=False),
    ]
    texcoords = [
        apex_uv.astype(np.float32, copy=False),
        rim_uv.astype(np.float32, copy=False),
    ]

    segment = np.arange(segments, dtype=np.uint32)
    rim_base = np.uint32(segments)
    indices = [
        np.stack(
            (segment, rim_base + segment, rim_base + segment + 1),
            axis=-1,
        ).reshape(-1)
    ]

    if capped:
        cap = build_cap(
            radius=float(radius),
            z=-half,
            outward_z=-1.0,
            segments=segments,
        )
        positions.append(cap.positions)
        normals.append(cap.normals)
        texcoords.append(cap.texcoords)
        indices.append(cap.indices + (segments + segments + 1))

    return MeshArrays(
        positions=np.vstack(positions),
        normals=np.vstack(normals),
        indices=np.concatenate(indices),
        texcoords=np.vstack(texcoords),
    )


@dataclass(frozen=True, slots=True)
class ConeGeometrySpec:
    """Parameters controlling cone mesh generation.

    This is configuration only: it does not build geometry. Pass an instance
    to :class:`ConeMesh`.
    """

    radius: float = DEFAULT_CONE_RADIUS
    height: float = DEFAULT_CONE_HEIGHT
    segments: int = DEFAULT_CONE_SEGMENTS
    capped: bool = True


class ConeMesh:
    """Build origin-centered cone geometry from a :class:`ConeGeometrySpec`.

    Derived vertex and index counts live here so the spec stays parameters
    only. :meth:`build` returns colorless
    :class:`~picogl.renderer.mesh_arrays.MeshArrays`.
    """

    def __init__(self, spec: ConeGeometrySpec) -> None:
        self.spec = spec

    @property
    def vertices_per_item(self) -> int:
        """Number of vertices in one cone instance."""
        side = self.spec.segments + self.spec.segments + 1
        if not self.spec.capped:
            return side
        return side + self.spec.segments + 1

    @property
    def elements_per_item(self) -> int:
        """Number of triangle indices in one cone instance."""
        side = 3 * self.spec.segments
        if not self.spec.capped:
            return side
        return side + 3 * self.spec.segments

    def build(self) -> MeshArrays:
        """Build a cone template centered at the origin.

        :return: Positions, normals, texture coordinates and indices with no
            colors
        """
        return cone_mesh(
            radius=self.spec.radius,
            height=self.spec.height,
            segments=self.spec.segments,
            capped=self.spec.capped,
        )
