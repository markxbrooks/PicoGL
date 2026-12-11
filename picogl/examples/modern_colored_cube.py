"""Tutorial 01 — Colored cube (modern PicoGL).

Uses :class:`~picogl.MeshData` and :class:`~picogl.RenderWindow`.
Mouse drag rotates; wheel zooms; R resets.
"""

from __future__ import annotations

from pathlib import Path

# Prefer GLX/Apple GLUT before any OpenGL import.
import picogl.ui.backend.glut.prefer_glut_platform  # noqa: F401
from picogl import MeshData, RenderWindow
from picogl.examples.data.cube_data import g_color_buffer_data, g_vertex_buffer_data

_EXAMPLES_DIR = Path(__file__).resolve().parent
_GLSL_DIR = _EXAMPLES_DIR / "glsl" / "tu01"


def main() -> None:
    """Build a colored cube mesh and open a GLUT window."""
    data = MeshData.from_raw(
        vertices=g_vertex_buffer_data,
        colors=g_color_buffer_data,
    )
    win = RenderWindow(
        width=800,
        height=600,
        title="Tutorial 01 - Colored Cube",
        data=data,
        glsl_dir=_GLSL_DIR,
        base_dir=_EXAMPLES_DIR,
    )
    # Closer eye than the default so the cube fills the view.
    win.zoom_distance = 3.0
    win.distance_threshold = 1.5
    win.sync_zoom_to_context()
    win.initialize()
    win.run()


if __name__ == "__main__":
    main()
