"""
Enumeration of OpenGL renderbuffer targets and parameters.

Used with ``glBindRenderbuffer`` / ``glGetRenderbufferParameteriv`` and
framebuffer attachment size queries (HiDPI DPR).
"""

from enum import IntEnum

from OpenGL.raw.GL.VERSION.GL_3_0 import (
    GL_RENDERBUFFER,
    GL_RENDERBUFFER_BINDING,
    GL_RENDERBUFFER_HEIGHT,
    GL_RENDERBUFFER_WIDTH,
)


class GLRenderbufferTarget(IntEnum):
    """``target`` for renderbuffer bind / query calls."""

    RENDERBUFFER = GL_RENDERBUFFER


class GLRenderbufferParameter(IntEnum):
    """``pname`` values for ``glGetRenderbufferParameteriv`` / binding query."""

    BINDING = GL_RENDERBUFFER_BINDING
    WIDTH = GL_RENDERBUFFER_WIDTH
    HEIGHT = GL_RENDERBUFFER_HEIGHT
