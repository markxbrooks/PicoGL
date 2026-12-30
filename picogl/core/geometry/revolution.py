"""Shared helpers for surfaces of revolution (pure math, no OpenGL).

Cylinders and cones both close their ends with a triangle fan whose rim
carries the cap's flat normal rather than the side's. That fan is built
here so each primitive module only describes its own side wall.

Every helper works in the same frame as
:mod:`picogl.core.geometry.sphere`: the axis of revolution is ``z`` and
the geometry is centered on the origin.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

DEFAULT_SEGMENTS = 32
"""Radial subdivisions used when a spec does not say otherwise."""


@dataclass(frozen=True, slots=True)
class CapArrays:
    """One end cap: a center vertex followed by ``segments`` rim vertices.

    Indices are local to this cap and start at zero, so a caller must offset
    them by the number of vertices already emitted.
    """

    positions: np.ndarray
    normals: np.ndarray
    texcoords: np.ndarray
    indices: np.ndarray


def ring_angles(segments: int, *, closed: bool) -> np.ndarray:
    """Return the angles of one ring of vertices.

    :param segments: Radial subdivisions
    :param closed: When true, repeat the start angle at the end so a seam
        vertex can carry ``u = 1`` alongside its twin's ``u = 0``
    :return: Angles in radians, shape ``(segments + 1,)`` when *closed* and
        ``(segments,)`` otherwise
    :raises ValueError: When *segments* is below three
    """
    if segments < 3:
        raise ValueError(f"A ring needs at least 3 segments: {segments}")
    count = segments + 1 if closed else segments
    return np.linspace(0.0, 2.0 * np.pi, segments + 1, dtype=np.float32)[:count]


def build_cap(
    *,
    radius: float,
    z: float,
    outward_z: float,
    segments: int,
) -> CapArrays:
    """Build one flat end cap as a triangle fan about its center.

    The rim repeats the side wall's positions but not its normals, which is
    why a cap owns its vertices instead of sharing them. No seam vertex is
    needed: the disc mapping gives the first and last rim vertex the same
    texture coordinate, so there is nothing to split.

    :param radius: Cap radius
    :param z: Position along the axis of revolution
    :param outward_z: ``+1.0`` for a cap whose outward normal is ``+z``,
        ``-1.0`` for one facing ``-z``; the triangle winding follows
    :param segments: Radial subdivisions
    :return: Center-first positions, flat normals, disc texture coordinates
        and counter-clockwise indices
    :raises ValueError: When *outward_z* is neither positive nor negative
    """
    if outward_z == 0.0:
        raise ValueError("A cap must face along +z or -z, not neither")

    angles = ring_angles(segments, closed=False)
    cos = np.cos(angles)
    sin = np.sin(angles)

    rim = np.stack(
        (radius * cos, radius * sin, np.full_like(cos, z)),
        axis=-1,
    )
    positions = np.vstack(((0.0, 0.0, z), rim)).astype(np.float32, copy=False)

    facing = 1.0 if outward_z > 0.0 else -1.0
    normals = np.tile(
        np.asarray((0.0, 0.0, facing), dtype=np.float32),
        (segments + 1, 1),
    )

    rim_uv = np.stack((0.5 + 0.5 * cos, 0.5 + 0.5 * sin), axis=-1)
    texcoords = np.vstack(((0.5, 0.5), rim_uv)).astype(np.float32, copy=False)

    first = np.arange(segments, dtype=np.uint32) + 1
    second = (np.arange(segments, dtype=np.uint32) + 1) % segments + 1
    center = np.zeros(segments, dtype=np.uint32)

    if facing > 0.0:
        fan = np.stack((center, first, second), axis=-1)
    else:
        fan = np.stack((center, second, first), axis=-1)

    return CapArrays(
        positions=positions,
        normals=normals,
        texcoords=texcoords,
        indices=fan.reshape(-1),
    )
