"""PicoGL public package surface.

Deep ``picogl.backend.*`` modules are implementation details. Prefer the
imports documented in ``doc/public_api.rst``.

Exports are loaded eagerly where safe. Heavy UI/GL types that sit on circular
import paths use deferred import via ``__getattr__``.
"""

from __future__ import annotations

from typing import Any

from picogl.project import __version__

__all__ = [
    "__version__",
    "GLContextError",
    "GLResourceError",
    "GLStateError",
    "GPUMesh",
    "GLMesh",
    "LegacyBinding",
    "MeshData",
    "ModernBinding",
    "PicoGLError",
    "RenderWindow",
    "RendererBase",
    "ShaderManager",
    "ShaderProgram",
    "ShaderType",
    "Texture2D",
    "VertexArrayObject",
]

_EXPORT_MAP = {
    "GLContextError": ("picogl.errors", "GLContextError"),
    "GLResourceError": ("picogl.errors", "GLResourceError"),
    "GLStateError": ("picogl.errors", "GLStateError"),
    "GPUMesh": ("picogl.backend.geometry.mesh", "GPUMesh"),
    "GLMesh": ("picogl.renderer.glmesh", "GLMesh"),
    "LegacyBinding": ("picogl.backend.geometry.factory", "LegacyBinding"),
    "MeshData": ("picogl.renderer.meshdata", "MeshData"),
    "ModernBinding": ("picogl.backend.geometry.factory", "ModernBinding"),
    "PicoGLError": ("picogl.errors", "PicoGLError"),
    "RenderWindow": ("picogl.ui.backend.glut.window.object", "RenderWindow"),
    "RendererBase": ("picogl.renderer.base", "RendererBase"),
    "ShaderManager": ("picogl.shaders.manager", "ShaderManager"),
    "ShaderProgram": (
        "picogl.backend.modern.core.shader.program",
        "ShaderProgram",
    ),
    "ShaderType": ("picogl.shaders.type", "ShaderType"),
    "Texture2D": ("picogl.texture.texture2d", "Texture2D"),
    "VertexArrayObject": (
        "picogl.backend.modern.core.vertex.array.object",
        "VertexArrayObject",
    ),
}


_EXPORT_CACHE: dict[str, Any] = {}


def __getattr__(name: str) -> Any:
    """Resolve documented public exports on first access."""
    if name in _EXPORT_CACHE:
        return _EXPORT_CACHE[name]
    if name in _EXPORT_MAP:
        module_name, attr_name = _EXPORT_MAP[name]
        from importlib import import_module

        value = getattr(import_module(module_name), attr_name)
        _EXPORT_CACHE[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(list(__all__))
