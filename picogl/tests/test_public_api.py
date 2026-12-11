"""Frozen public API import surface."""

from __future__ import annotations

import importlib

import pytest


ROOT_EXPORTS = (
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
    "__version__",
)

MODERN_EXPORTS = (
    "ModernBinding",
    "ModernMesh",
    "ShaderPipeline",
    "ShaderProgram",
    "VertexArrayObject",
)

LEGACY_EXPORTS = (
    "LegacyBinding",
    "LegacyMesh",
    "LegacyPipeline",
)

UI_EXPORTS = (
    "RenderWindow",
    "TextureWindow",
)


@pytest.mark.parametrize("name", ROOT_EXPORTS)
def test_picogl_root_exports(name: str) -> None:
    picogl = importlib.import_module("picogl")
    assert hasattr(picogl, name)
    assert name in picogl.__all__


@pytest.mark.parametrize("name", MODERN_EXPORTS)
def test_picogl_modern_exports(name: str) -> None:
    modern = importlib.import_module("picogl.modern")
    assert hasattr(modern, name)
    assert name in modern.__all__


@pytest.mark.parametrize("name", LEGACY_EXPORTS)
def test_picogl_legacy_exports(name: str) -> None:
    legacy = importlib.import_module("picogl.legacy")
    assert hasattr(legacy, name)
    assert name in legacy.__all__


@pytest.mark.parametrize("name", UI_EXPORTS)
def test_picogl_ui_exports(name: str) -> None:
    ui = importlib.import_module("picogl.ui")
    assert hasattr(ui, name)
    assert name in ui.__all__


def test_version_matches_project() -> None:
    from picogl import __version__
    from picogl.project import __version__ as project_version

    assert __version__ == project_version
    assert __version__ == "0.3.0"
