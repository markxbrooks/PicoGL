"""Public UI entrypoints (GLUT windows)."""

from __future__ import annotations

from typing import Any

__all__ = [
    "RenderWindow",
    "TextureWindow",
]


def __getattr__(name: str) -> Any:
    if name == "RenderWindow":
        from picogl.ui.backend.glut.window.object import RenderWindow

        return RenderWindow
    if name == "TextureWindow":
        from picogl.ui.backend.glut.window.texture import TextureWindow

        return TextureWindow
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
