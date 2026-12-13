"""Real OpenGL smoke tests using a headless Qt offscreen surface."""

from __future__ import annotations

import os

import numpy as np
import pytest


@pytest.fixture(scope="module")
def current_gl_context():
    """Create a current 3.3 OpenGL context for integration tests."""
    try:
        from PyQt6.QtGui import QGuiApplication, QOffscreenSurface, QOpenGLContext, QSurfaceFormat
    except ImportError as error:
        if os.environ.get("PICOGL_REQUIRE_GL") == "1":
            pytest.fail(f"PyQt6 is unavailable: {error}")
        pytest.skip(f"PyQt6 is unavailable: {error}")

    app = QGuiApplication.instance() or QGuiApplication([])
    surface_format = QSurfaceFormat()
    surface_format.setRenderableType(QSurfaceFormat.RenderableType.OpenGL)
    surface_format.setVersion(3, 3)
    surface_format.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)

    surface = QOffscreenSurface()
    surface.setFormat(surface_format)
    surface.create()
    context = QOpenGLContext()
    context.setFormat(surface_format)
    created = context.create()
    current = created and surface.isValid() and context.makeCurrent(surface)
    if not current:
        message = "Could not create a current OpenGL 3.3 offscreen context"
        if os.environ.get("PICOGL_REQUIRE_GL") == "1":
            pytest.fail(message)
        pytest.skip(message)

    yield app, context, surface
    context.doneCurrent()


def test_real_shader_compile_and_link(current_gl_context) -> None:
    """Compile and link a minimal GLSL program with the active driver."""
    from OpenGL import GL

    from picogl.backend.modern.core.shader.program import ShaderCompiler

    program = ShaderCompiler.init_shader(
        "#version 330 core\nvoid main() { gl_Position = vec4(0.0); }",
        "#version 330 core\nout vec4 color;\nvoid main() { color = vec4(1.0); }",
    )
    try:
        assert GL.glGetProgramiv(program, GL.GL_LINK_STATUS) == GL.GL_TRUE
    finally:
        GL.glDeleteProgram(program)


def test_real_indexed_and_non_indexed_mesh_lifecycle(current_gl_context) -> None:
    """Upload, draw, and release both mesh draw paths against real GL."""
    from OpenGL import GL

    from picogl.backend.gl.enums import GLDrawMode
    from picogl.renderer.glmesh import GLMesh

    vertices = np.array(
        [[-0.5, -0.5, 0.0], [0.5, -0.5, 0.0], [0.0, 0.5, 0.0]],
        dtype=np.float32,
    )
    from picogl.backend.modern.core.shader.program import ShaderCompiler

    program = ShaderCompiler.init_shader(
        "#version 330 core\nlayout(location = 0) in vec3 position;\n"
        "void main() { gl_Position = vec4(position, 1.0); }",
        "#version 330 core\nout vec4 color;\nvoid main() { color = vec4(1.0); }",
    )
    GL.glUseProgram(program)
    try:
        for mesh in (
            GLMesh(vertices=vertices, faces=np.array([0, 1, 2], dtype=np.uint32)),
            GLMesh(
                vertices=vertices,
                faces=np.array([0, 1, 2], dtype=np.uint32),
                use_indices=False,
            ),
        ):
            mesh.upload()
            assert mesh.vao is not None
            vao_handle = int(mesh.vao.handle)
            buffer_handles = [int(vbo.handle) for vbo in mesh.vao.vbos]
            if mesh.vao.ebo is not None:
                buffer_handles.append(int(mesh.vao.ebo.handle))
            mesh.draw(mode=GLDrawMode.TRIANGLES)
            mesh.delete()
            assert mesh.vao is None
            assert GL.glIsVertexArray(vao_handle) == GL.GL_FALSE
            assert all(GL.glIsBuffer(handle) == GL.GL_FALSE for handle in buffer_handles)
            assert GL.glGetError() == GL.GL_NO_ERROR
    finally:
        GL.glUseProgram(0)
        GL.glDeleteProgram(program)
