"""Minimal PicoGL teapot (OBJ load → MeshData → RenderWindow)."""

from __future__ import annotations

from pathlib import Path

import picogl.ui.backend.glut.prefer_glut_platform  # noqa: F401
from picogl import MeshData, RenderWindow
from picogl.utils.loader.object import ObjectLoader

BASE_DIR = Path(__file__).resolve().parent
GLSL_DIR = BASE_DIR / "glsl" / "teapot"


def main() -> None:
    """Load the Newell teapot and open a GLUT window."""
    obj_loader = ObjectLoader(str(BASE_DIR / "data" / "teapot.obj"))
    teapot_mesh_data = MeshData.from_object_data(obj_loader.to_array_style())
    render_window = RenderWindow(
        width=800,
        height=600,
        title="Newell Teapot",
        glsl_dir=GLSL_DIR,
        base_dir=BASE_DIR,
        data=teapot_mesh_data,
    )
    render_window.initialize()
    render_window.run()


if __name__ == "__main__":
    main()
