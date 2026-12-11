"""Public texture package exports."""

from __future__ import annotations

from typing import Any

__all__ = [
    "Texture2D",
]


def __getattr__(name: str) -> Any:
    if name == "Texture2D":
        from picogl.texture.texture2d import Texture2D

        return Texture2D
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
