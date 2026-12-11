#!/usr/bin/env python3
"""Minimal legacy teapot using built-in GLUT solid/wire teapot.

Works on OpenGL 1.x/2.x compatibility profiles (including older macOS).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Allow ``python path/to/this_file.py`` without an editable install.
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

if sys.platform.startswith("linux"):
    os.environ.setdefault("PYOPENGL_PLATFORM", "glx")

import picogl.ui.backend.glut.prefer_glut_platform  # noqa: F401
from picogl.backend.glut.buffers import glut_swap_buffers
from picogl.backend.glut.glut_renderer import GlutRenderer
from picogl.core.draw.teapot import draw_teapot
from picogl.examples.utils.runtime import require_display


class MinimalTeapotRenderer(GlutRenderer):
    """Minimal teapot renderer using only built-in OpenGL primitives."""

    def __init__(
        self,
        width: int = 800,
        height: int = 600,
        title: str = "Minimal Legacy Teapot",
    ) -> None:
        super().__init__(width=width, height=height, title=title)
        self.update_size(height, width)
        self.title = title
        self.zoom_distance = 5.0
        self.wireframe_mode = False

    def draw_mesh(self) -> None:
        draw_teapot(self.wireframe_mode)
        glut_swap_buffers()

    def run(self) -> None:
        """Initialize GLUT and enter the main loop."""
        self.initialize_glut()
        self.init_gl()

        print("\nControls:")
        print("   Mouse: Rotate view")
        print("   Mouse wheel: Zoom in/out")
        print("   R: Reset rotation")
        print("   W: Toggle wireframe mode")
        print("   F: Fill mode")
        print("   +/-: Zoom in/out")
        print("   ESC: Exit")
        print("\nStarting minimal legacy teapot renderer...")

        from OpenGL.GLUT import glutMainLoop

        glutMainLoop()


def main() -> None:
    """Entry point."""
    print("Minimal Legacy PicoGL Teapot")
    print("=" * 40)
    require_display()

    try:
        renderer = MinimalTeapotRenderer(
            width=800,
            height=600,
            title="Minimal Legacy PicoGL Teapot (OpenGL 1.x Compatible)",
        )
        renderer.run()
    except Exception as exc:
        print(f"Error running minimal teapot renderer: {exc}")
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
