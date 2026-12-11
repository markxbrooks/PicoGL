"""Public shader package exports."""

from __future__ import annotations

from typing import Any

__all__ = [
    "ShaderLifecycleAdapter",
    "ShaderManager",
    "ShaderProgram",
    "ShaderType",
]


def __getattr__(name: str) -> Any:
    if name == "ShaderType":
        from picogl.shaders.type import ShaderType

        return ShaderType
    if name == "ShaderManager":
        from picogl.shaders.manager import ShaderManager

        return ShaderManager
    if name == "ShaderProgram":
        from picogl.backend.modern.core.shader.program import ShaderProgram

        return ShaderProgram
    if name == "ShaderLifecycleAdapter":
        from picogl.shaders.adapter import ShaderLifecycleAdapter

        return ShaderLifecycleAdapter
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
