"""Colored cube via :class:`~picogl.RenderWindow` (same idea as modern_colored_cube)."""

from __future__ import annotations

from pathlib import Path

import picogl.ui.backend.glut.prefer_glut_platform  # noqa: F401
from picogl import MeshData, RenderWindow
from picogl.examples.data.cube_data import g_color_buffer_data, g_vertex_buffer_data

_EXAMPLES_DIR = Path(__file__).resolve().parent
_GLSL_DIR = _EXAMPLES_DIR / "glsl" / "tu01"


def main() -> None:
    """Build a colored cube and open a GLUT window."""
    data = MeshData.from_raw(
        vertices=g_vertex_buffer_data,
        colors=g_color_buffer_data,
    )
    win = RenderWindow(
        width=800,
        height=600,
        title="Colored Cube",
        data=data,
        glsl_dir=_GLSL_DIR,
        base_dir=_EXAMPLES_DIR,
    )
    win.initialize()
    win.run()


if __name__ == "__main__":
    main()
