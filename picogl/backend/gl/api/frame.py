"""
Prepare viewport
"""

from typing import Sequence

from OpenGL.GL import GLfloat, glGenFramebuffers
from OpenGL.raw.GL.VERSION.GL_1_0 import (
    GL_COLOR,
    GL_UNSIGNED_INT,
    glReadBuffer,
    glReadPixels,
)
from OpenGL.raw.GL.VERSION.GL_1_1 import GLenum, GLuint
from OpenGL.raw.GL.VERSION.GL_2_0 import glDrawBuffers
from OpenGL.raw.GL.VERSION.GL_3_0 import (
    GL_RGBA_INTEGER,
    glBindFramebuffer,
    glCheckFramebufferStatus,
    glClearBufferfv,
    glClearBufferuiv,
)
from picogl.backend.gl.api.dpr import get_dpr

# from picogl.backend.gl.backend import GLBackend
from picogl.backend.gl.enums import GLBitMask
from picogl.backend.gl.enums.point_size import GLPointCapability
from picogl.backend.gl.enums.frame import GLFrameBufferAttachment
from picogl.backend.gl.enums.target.frame_buffer import GLFrameBufferTarget
from picogl.core.viewport import Viewport


def prepare_viewport(width: int, height: int, backend: "GLBackend") -> None:
    """
    prepare

    :param width: int
    :param height: int
    :param backend: GLBackend
    :return: None

    Prepares an OpenGL Frame Viewport
    """
    dpr = get_dpr()
    backend.frame.set_viewport(Viewport(0, 0, width * dpr, height * dpr))
    backend.depth.set_depth_test(True)
    backend.frame.set_clear_color(color=(0.1, 0.1, 0.1, 1.0))
    backend.capabilities.enable(GLPointCapability.PROGRAM_POINT_SIZE)
    backend.frame.clear(GLBitMask.COLOR_BUFFER | GLBitMask.DEPTH_BUFFER)


def gl_bind_framebuffer(
    framebuffer: int, target: GLFrameBufferTarget = GLFrameBufferTarget.FRAMEBUFFER
) -> None:
    """gl_bind_framebuffer"""
    glBindFramebuffer(target, framebuffer)


def gl_check_framebuffer_status(target: GLFrameBufferTarget) -> bool:
    return glCheckFramebufferStatus(target)


def gl_gen_framebuffers(param):
    return glGenFramebuffers(param)


def gl_clear_buffer_uiv(
    buffer: int, draw_buffer: int, value: tuple[int, int, int, int]
) -> None:
    """Clear one unsigned-integer buffer of the bound framebuffer.

    Positional raw-GL call: ctypes entry points reject keyword arguments.

    :param buffer: ``GL_COLOR``, ``GL_DEPTH``, or ``GL_STENCIL``
    :param draw_buffer: Colour attachment index, or ``0`` for depth/stencil
    :param value: Four unsigned integers written into every texel
    :return: None
    """
    glClearBufferuiv(
        int(buffer), int(draw_buffer), (GLuint * 4)(*(int(v) for v in value))
    )


def gl_clear_buffer_fv(
    buffer: int, draw_buffer: int, value: tuple[float, ...]
) -> None:
    """Clear one float buffer of the bound framebuffer.

    :param buffer: ``GL_COLOR``, ``GL_DEPTH``, or ``GL_STENCIL``
    :param draw_buffer: Colour attachment index, or ``0`` for depth/stencil
    :param value: Floats written into the attachment (one for depth, four for colour)
    :return: None
    """
    count = len(value)
    glClearBufferfv(
        int(buffer),
        int(draw_buffer),
        (GLfloat * count)(*(float(v) for v in value)),
    )


def gl_clear_color_buffer_uiv(draw_buffer: int, value: tuple[int, int, int, int]) -> None:
    """Clear one unsigned-integer colour attachment of the bound framebuffer.

    ``glClear`` writes the float clear colour and leaves an integer attachment
    such as ``GL_RGBA32UI`` untouched, so an ID target needs this instead.

    :param draw_buffer: Index of the colour attachment to clear
    :param value: Four unsigned integers to write into every texel
    :return: None
    """
    gl_clear_buffer_uiv(GL_COLOR, int(draw_buffer), value)


def gl_read_color_attachment_uiv(
    attachment: GLFrameBufferAttachment, x: int, y: int
) -> tuple[int, int, int, int]:
    """Read one texel of an unsigned-integer colour attachment.

    ``glReadPixels`` with a float format silently returns zeros from an
    integer attachment, so an ID target must be read as ``GL_RGBA_INTEGER``.

    :param attachment: Colour attachment to read from
    :param x: Pixel x, framebuffer coordinates (origin bottom-left)
    :param y: Pixel y, framebuffer coordinates (origin bottom-left)
    :return: The texel's four unsigned integers
    """
    glReadBuffer(int(attachment))
    out = (GLuint * 4)(0, 0, 0, 0)
    glReadPixels(int(x), int(y), 1, 1, GL_RGBA_INTEGER, GL_UNSIGNED_INT, out)
    return int(out[0]), int(out[1]), int(out[2]), int(out[3])


def gl_draw_buffers(attachments: Sequence[GLFrameBufferAttachment]) -> None:
    """Route fragment outputs to *attachments*, in shader output order.

    :param attachments: Colour attachment points, output 0 first
    :return: None
    """
    count = len(attachments)
    glDrawBuffers(count, (GLenum * count)(*(int(a) for a in attachments)))
