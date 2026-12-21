"""
gl Cull Face
"""

from contextlib import contextmanager
from enum import IntEnum

from OpenGL.raw.GL.VERSION.GL_1_0 import (
    GL_BACK,
    GL_CULL_FACE,
    GL_FRONT,
    GL_FRONT_AND_BACK,
    glCullFace,
    glDisable,
    glEnable,
    glIsEnabled,
)
from picogl.backend.gl.api.capabilities import GLCapabilities
from picogl.backend.gl.api.enable import gl_disable, gl_enable


class GLFaceSide(IntEnum):
    """Which side of a triangle ``glCullFace`` discards."""

    FRONT = GL_FRONT
    BACK = GL_BACK
    FRONT_AND_BACK = GL_FRONT_AND_BACK


class GLCullFace:
    """Cull face state wrapper"""

    @staticmethod
    def is_enabled() -> bool:
        return glIsEnabled(GL_CULL_FACE)

    @staticmethod
    def enable() -> None:
        gl_enable(GL_CULL_FACE)

    @staticmethod
    def disable() -> None:
        gl_disable(GL_CULL_FACE)


def gl_capability_enabled(capability: int) -> bool:
    return bool(glIsEnabled(capability))


def gl_set_capability(capability: GLCapabilities, enabled: bool) -> None:
    if enabled:
        gl_enable(capability)
    else:
        gl_disable(capability)


@contextmanager
def preserve_gl_capability(capability: GLCapabilities):
    was_enabled = gl_capability_enabled(capability)
    try:
        yield
    finally:
        gl_set_capability(capability, was_enabled)


@contextmanager
def cull_face(enabled: bool = True):
    with preserve_gl_capability(GL_CULL_FACE):
        gl_set_capability(GL_CULL_FACE, enabled)
        yield


def gl_cull_face_side(side: GLFaceSide) -> None:
    """Discard triangles of *side* while ``GL_CULL_FACE`` is enabled.

    :param side: Face side to cull
    """
    glCullFace(int(side))
