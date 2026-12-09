"""Public modern (shader / VAO) backend surface."""

from __future__ import annotations

from typing import Any

__all__ = [
    "ModernBinding",
    "ModernMesh",
    "ShaderPipeline",
    "ShaderProgram",
    "VertexArrayObject",
]


def __getattr__(name: str) -> Any:
    if name == "ModernBinding":
        from picogl.backend.geometry.factory import ModernBinding

        return ModernBinding
    if name == "ModernMesh":
        from picogl.backend.geometry.modern_mesh import ModernMesh

        return ModernMesh
    if name == "ShaderPipeline":
        from picogl.backend.modern.core.pipeline.shader_pipeline import ShaderPipeline

        return ShaderPipeline
    if name == "ShaderProgram":
        from picogl.backend.modern.core.shader.program import ShaderProgram

        return ShaderProgram
    if name == "VertexArrayObject":
        from picogl.backend.modern.core.vertex.array.object import VertexArrayObject

        return VertexArrayObject
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
