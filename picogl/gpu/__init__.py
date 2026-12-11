"""Public GPU mesh / buffer package exports."""

from __future__ import annotations

from typing import Any

__all__ = [
    "GPUMesh",
]


def __getattr__(name: str) -> Any:
    if name == "GPUMesh":
        from picogl.backend.geometry.mesh import GPUMesh

        return GPUMesh
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
