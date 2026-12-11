"""
Wrapper for glVertex3f
"""

from __future__ import annotations

from OpenGL.raw.GL.VERSION.GL_1_0 import glVertex3f

from picogl.core.xyz import HasXYZ


def gl_vertex_3f(x: float, y: float, z: float) -> None:
    """Emit a single vertex."""
    glVertex3f(x, y, z)


def gl_vertex_coord(coord: HasXYZ) -> None:
    """Emit a vertex from an object with ``x``, ``y``, ``z``."""
    gl_vertex_3f(coord.x, coord.y, coord.z)


def gl_vertex_line(coord_end: HasXYZ, coord_start: HasXYZ) -> None:
    """Emit a GL_LINES segment from start to end."""
    gl_vertex_coord(coord_start)
    gl_vertex_coord(coord_end)
