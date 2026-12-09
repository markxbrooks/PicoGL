"""Public legacy (fixed-function) backend surface."""

from __future__ import annotations

from typing import Any

__all__ = [
    "LegacyBinding",
    "LegacyMesh",
    "LegacyPipeline",
]


def __getattr__(name: str) -> Any:
    if name == "LegacyBinding":
        from picogl.backend.geometry.factory import LegacyBinding

        return LegacyBinding
    if name == "LegacyMesh":
        from picogl.backend.geometry.legacy_mesh import LegacyMesh

        return LegacyMesh
    if name == "LegacyPipeline":
        from picogl.backend.legacy.core.pipeline import LegacyPipeline

        return LegacyPipeline
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
