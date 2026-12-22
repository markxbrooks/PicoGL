"""First-class framebuffer with named texture attachments.

Owns colour, depth, depth-stencil, and integer ID attachments. SSAO uses
depth-stencil and ``R8`` colour targets; an integer-colour spec is the
generic ID target ElMo's picking factory specialises.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterator

from picogl.backend.gl.api.frame import (
    gl_clear_buffer_fv,
    gl_clear_buffer_uiv,
    gl_draw_buffers,
    gl_bind_framebuffer,
    gl_read_color_attachment_uiv,
)
from picogl.backend.gl.api.texture.bind import gl_bind_texture
from picogl.backend.gl.api.texture.delete import gl_delete_textures
from picogl.backend.gl.api.texture.generate import gl_gen_textures
from picogl.backend.gl.enums.bitmask import GLBitMask
from picogl.backend.gl.enums.frame import GLFrameBufferAttachment
from picogl.backend.gl.enums.target.frame_buffer import GLFrameBufferTarget
from picogl.gpu.buffers.glframe import GLFramebuffer
from picogl.texture.gltexture import GLTexture


class AttachmentKind(Enum):
    """Kind of texture attached to a :class:`Framebuffer`."""

    COLOR_R8 = auto()
    COLOR_RGBA8 = auto()
    COLOR_ID = auto()
    DEPTH = auto()
    DEPTH_STENCIL = auto()


@dataclass(frozen=True)
class AttachmentSpec:
    """One named texture attachment.

    :param kind: Storage format and attachment point
    :param name: Lookup key for :meth:`Framebuffer.texture`
    """

    kind: AttachmentKind
    name: str


@dataclass(frozen=True)
class FramebufferSpec:
    """Size and attachments for a :class:`Framebuffer`.

    :param width: Width in pixels
    :param height: Height in pixels
    :param attachments: Texture attachments in bind order
    """

    width: int
    height: int
    attachments: tuple[AttachmentSpec, ...]

    @classmethod
    def color_r8(cls, width: int, height: int, name: str = "color") -> "FramebufferSpec":
        """Single ``R8`` colour target (SSAO occlusion / blur).

        :param width: Width in pixels
        :param height: Height in pixels
        :param name: Attachment name
        :return: Spec for a colour-only framebuffer
        """
        return cls(width, height, (AttachmentSpec(AttachmentKind.COLOR_R8, name),))

    @classmethod
    def depth_stencil(
        cls, width: int, height: int, name: str = "depth"
    ) -> "FramebufferSpec":
        """Depth-stencil only, matching a typical Qt widget depth buffer.

        :param width: Width in pixels
        :param height: Height in pixels
        :param name: Attachment name
        :return: Spec for a depth blit destination
        """
        return cls(
            width, height, (AttachmentSpec(AttachmentKind.DEPTH_STENCIL, name),)
        )

    @classmethod
    def integer_color(
        cls,
        width: int,
        height: int,
        color_name: str = "id",
        depth_name: str = "depth",
    ) -> "FramebufferSpec":
        """Unsigned-integer colour plus depth.

        :param width: Width in pixels
        :param height: Height in pixels
        :param color_name: Colour attachment name
        :param depth_name: Depth attachment name
        :return: Spec with integer colour and depth attachments
        """
        return cls(
            width,
            height,
            (
                AttachmentSpec(AttachmentKind.COLOR_ID, color_name),
                AttachmentSpec(AttachmentKind.DEPTH, depth_name),
            ),
        )


#: Integer ID clear: atom index 0 is a valid pick, so a miss is all-ones.
ID_CLEAR = (0xFFFFFFFF, 0, 0, 0)

#: Attachment kinds that occupy a ``GL_COLOR_ATTACHMENTi`` point.
_COLOR_KINDS: frozenset[AttachmentKind] = frozenset(
    {
        AttachmentKind.COLOR_R8,
        AttachmentKind.COLOR_RGBA8,
        AttachmentKind.COLOR_ID,
    }
)


def _texture_storage(kind: AttachmentKind) -> tuple[int, int, int]:
    """Return ``(internal_format, format, type)`` for empty texture storage.

    :param kind: Attachment kind
    :return: Arguments for ``glTexImage2D``
    """
    from OpenGL.raw.GL.VERSION.GL_1_0 import (
        GL_DEPTH_COMPONENT,
        GL_RGBA,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
    )
    from OpenGL.raw.GL.VERSION.GL_1_1 import GL_RED, GL_RGBA8
    from OpenGL.raw.GL.VERSION.GL_1_4 import GL_DEPTH_COMPONENT24
    from OpenGL.raw.GL.VERSION.GL_3_0 import (
        GL_DEPTH24_STENCIL8,
        GL_DEPTH_STENCIL,
        GL_R8,
        GL_RGBA32UI,
        GL_RGBA_INTEGER,
        GL_UNSIGNED_INT_24_8,
    )

    mapping = {
        AttachmentKind.COLOR_R8: (GL_R8, GL_RED, GL_UNSIGNED_BYTE),
        AttachmentKind.COLOR_RGBA8: (GL_RGBA8, GL_RGBA, GL_UNSIGNED_BYTE),
        AttachmentKind.COLOR_ID: (GL_RGBA32UI, GL_RGBA_INTEGER, GL_UNSIGNED_INT),
        AttachmentKind.DEPTH: (
            GL_DEPTH_COMPONENT24,
            GL_DEPTH_COMPONENT,
            GL_UNSIGNED_INT,
        ),
        AttachmentKind.DEPTH_STENCIL: (
            GL_DEPTH24_STENCIL8,
            GL_DEPTH_STENCIL,
            GL_UNSIGNED_INT_24_8,
        ),
    }
    return mapping[kind]


def _attachment_point(kind: AttachmentKind) -> int:
    """Return the framebuffer attachment enum for *kind*.

    :param kind: Attachment kind
    :return: ``GLFrameBufferAttachment`` value
    """
    if kind in (
        AttachmentKind.COLOR_R8,
        AttachmentKind.COLOR_RGBA8,
        AttachmentKind.COLOR_ID,
    ):
        return int(GLFrameBufferAttachment.COLOR0)
    if kind is AttachmentKind.DEPTH:
        return int(GLFrameBufferAttachment.DEPTH)
    return int(GLFrameBufferAttachment.DEPTH_STENCIL)


def _allocate_texture(kind: AttachmentKind, width: int, height: int) -> int:
    """Allocate a nearest-filtered, edge-clamped 2D texture.

    :param kind: Storage format
    :param width: Width in pixels
    :param height: Height in pixels
    :return: Texture handle
    """
    from OpenGL.raw.GL.VERSION.GL_1_0 import (
        GL_NEAREST,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_TEXTURE_WRAP_S,
        GL_TEXTURE_WRAP_T,
        glTexImage2D,
        glTexParameteri,
    )
    from OpenGL.raw.GL.VERSION.GL_1_2 import GL_CLAMP_TO_EDGE

    handle = gl_gen_textures(1)
    gl_bind_texture(handle, GLTexture.TEXTURE_2D)
    internal, fmt, num_type = _texture_storage(kind)
    glTexImage2D(
        int(GLTexture.TEXTURE_2D),
        0,
        internal,
        width,
        height,
        0,
        fmt,
        num_type,
        None,
    )
    for pname, value in (
        (GL_TEXTURE_MIN_FILTER, GL_NEAREST),
        (GL_TEXTURE_MAG_FILTER, GL_NEAREST),
        (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE),
        (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE),
    ):
        glTexParameteri(int(GLTexture.TEXTURE_2D), pname, value)
    gl_bind_texture(0, GLTexture.TEXTURE_2D)
    return handle


class Framebuffer:
    """GPU framebuffer with named texture attachments.

    :param spec: Size and attachments
    """

    def __init__(self, spec: FramebufferSpec) -> None:
        self.spec = spec
        self.handle: int | None = None
        self._fbo = GLFramebuffer()
        self._textures: dict[str, int] = {}
        self._allocate()

    def _allocate(self) -> None:
        """Create the FBO and attachments for :attr:`spec`."""
        from OpenGL.raw.GL.VERSION.GL_1_0 import GL_NONE, glDrawBuffer, glReadBuffer

        self._fbo = GLFramebuffer()
        self._fbo.initialize()
        self.handle = int(self._fbo.handle)
        self._fbo.bind()
        color_points: list[int] = []
        for attachment in self.spec.attachments:
            texture = _allocate_texture(
                attachment.kind, self.spec.width, self.spec.height
            )
            self._textures[attachment.name] = texture
            self._fbo.attach_texture_handle(
                _attachment_point(attachment.kind), texture
            )
            if attachment.kind in _COLOR_KINDS:
                color_points.append(_attachment_point(attachment.kind))
        if color_points:
            gl_draw_buffers(color_points)
        else:
            glDrawBuffer(GL_NONE)
            glReadBuffer(GL_NONE)
        try:
            self._fbo.check_complete()
        except RuntimeError:
            self.release()
            raise
        self._fbo.unbind()

    def texture(self, name: str) -> int:
        """Return the GL texture handle for a named attachment.

        :param name: Attachment name from :class:`AttachmentSpec`
        :return: Texture handle
        :raises KeyError: When *name* is not an attachment
        """
        return self._textures[name]

    def clear_attachment(
        self,
        name: str,
        value: tuple[int, int, int, int] | tuple[float, ...] | float,
    ) -> None:
        """Clear the named attachment to *value*.

        ``glClear`` writes the float clear colour and leaves an integer ID
        attachment holding the previous pick. An ID target must be cleared
        through this (typically with :data:`ID_CLEAR`).

        This framebuffer must be bound for drawing.

        :param name: Attachment name from :class:`AttachmentSpec`
        :param value: Texel value: four uints for ``COLOR_ID``, floats otherwise
        :raises KeyError: When *name* is not an attachment of this framebuffer
        :return: None
        """
        from OpenGL.raw.GL.VERSION.GL_1_0 import GL_COLOR, GL_DEPTH

        kind = self._attachment_kind(name)
        if kind is AttachmentKind.COLOR_ID:
            ints = value if isinstance(value, tuple) else (int(value), 0, 0, 0)
            gl_clear_buffer_uiv(
                int(GL_COLOR),
                self._color_draw_buffer(name),
                (int(ints[0]), int(ints[1]), int(ints[2]), int(ints[3])),
            )
            return
        if kind in _COLOR_KINDS:
            floats = value if isinstance(value, tuple) else (float(value), 0.0, 0.0, 0.0)
            gl_clear_buffer_fv(
                int(GL_COLOR),
                self._color_draw_buffer(name),
                tuple(float(v) for v in floats),
            )
            return
        depth = float(value[0] if isinstance(value, tuple) else value)
        gl_clear_buffer_fv(int(GL_DEPTH), 0, (depth,))

    def clear_color_attachment(
        self, name: str, value: tuple[int, int, int, int]
    ) -> None:
        """Clear one integer colour attachment to *value*.

        :param name: Attachment name from :class:`AttachmentSpec`
        :param value: Four unsigned integers written into every texel
        :raises KeyError: When *name* is not an attachment of this framebuffer
        :return: None
        """
        self.clear_attachment(name, value)

    def read_pixel(self, name: str, x: int, y: int) -> tuple[int, int, int, int]:
        """Read one texel of the named integer colour attachment.

        *y* is in GL convention, origin bottom-left. This framebuffer must
        be bound for reading.

        :param name: Attachment name from :class:`AttachmentSpec`
        :param x: Pixel x
        :param y: Pixel y, origin bottom-left
        :return: Four unsigned integers
        :raises KeyError: When *name* is not a colour attachment
        """
        index = self._color_draw_buffer(name)
        attachment = GLFrameBufferAttachment.COLOR0
        return gl_read_color_attachment_uiv(
            GLFrameBufferAttachment(int(attachment) + index), int(x), int(y)
        )

    def _attachment_kind(self, name: str) -> AttachmentKind:
        """Return the kind of the named attachment.

        :param name: Attachment name
        :return: Attachment kind
        :raises KeyError: When *name* is not an attachment
        """
        for attachment in self.spec.attachments:
            if attachment.name == name:
                return attachment.kind
        raise KeyError(f"{name!r} is not an attachment of this framebuffer")

    def _color_draw_buffer(self, name: str) -> int:
        """Return the draw-buffer index of the named colour attachment.

        :param name: Attachment name
        :return: Index among this framebuffer's colour attachments
        :raises KeyError: When *name* is not a colour attachment
        """
        index = 0
        for attachment in self.spec.attachments:
            if attachment.kind not in _COLOR_KINDS:
                continue
            if attachment.name == name:
                return index
            index += 1
        raise KeyError(f"{name!r} is not a colour attachment of this framebuffer")

    def bind(self, target: GLFrameBufferTarget = GLFrameBufferTarget.FRAMEBUFFER) -> None:
        """Bind this framebuffer to *target*.

        :param target: Read, draw, or combined framebuffer target
        :return: None
        """
        if self.handle is None:
            raise RuntimeError("Framebuffer has no GL handle")
        if target is GLFrameBufferTarget.FRAMEBUFFER:
            self._fbo.bind()
            return
        gl_bind_framebuffer(self.handle, target)

    def unbind(
        self, target: GLFrameBufferTarget = GLFrameBufferTarget.FRAMEBUFFER
    ) -> None:
        """Bind the default framebuffer on *target*.

        :param target: Read, draw, or combined framebuffer target
        :return: None
        """
        if target is GLFrameBufferTarget.FRAMEBUFFER:
            self._fbo.unbind()
            return
        gl_bind_framebuffer(0, target)

    def resize(self, width: int, height: int) -> None:
        """Reallocate when the size changes.

        :param width: New width in pixels
        :param height: New height in pixels
        :return: None
        """
        if self.spec.width == width and self.spec.height == height:
            return
        self.release()
        self.spec = FramebufferSpec(width, height, self.spec.attachments)
        self._allocate()

    def forget(self) -> None:
        """Drop GL ids without deleting (their context is gone)."""
        self.handle = None
        self._fbo.handle = None
        self._textures.clear()

    def release(self) -> None:
        """Delete the FBO and textures. Needs the context current."""
        from OpenGL.raw.GL.VERSION.GL_3_0 import glDeleteFramebuffers

        if self.handle is not None:
            glDeleteFramebuffers(1, [self.handle])
            self.handle = None
        if self._textures:
            gl_delete_textures(list(self._textures.values()))
            self._textures.clear()

    @classmethod
    def color_r8(cls, width: int, height: int, name: str = "color") -> "Framebuffer":
        """Allocate an ``R8`` colour framebuffer.

        :param width: Width in pixels
        :param height: Height in pixels
        :param name: Colour attachment name
        :return: Allocated framebuffer
        """
        return cls(FramebufferSpec.color_r8(width, height, name))

    @classmethod
    def depth_stencil(
        cls, width: int, height: int, name: str = "depth"
    ) -> "Framebuffer":
        """Allocate a depth-stencil framebuffer.

        :param width: Width in pixels
        :param height: Height in pixels
        :param name: Depth attachment name
        :return: Allocated framebuffer
        """
        return cls(FramebufferSpec.depth_stencil(width, height, name))

    @classmethod
    def integer_color(
        cls,
        width: int,
        height: int,
        color_name: str = "id",
        depth_name: str = "depth",
    ) -> "Framebuffer":
        """Allocate an unsigned-integer colour plus depth framebuffer.

        :param width: Width in pixels
        :param height: Height in pixels
        :param color_name: Colour attachment name
        :param depth_name: Depth attachment name
        :return: Allocated framebuffer
        """
        return cls(
            FramebufferSpec.integer_color(width, height, color_name, depth_name)
        )


def blit_depth(
    src_fbo: int,
    dst: Framebuffer,
    width: int,
    height: int,
) -> None:
    """Copy the depth buffer of *src_fbo* into *dst*.

    :param src_fbo: Source framebuffer handle (typically the Qt widget FBO)
    :param dst: Depth (or depth-stencil) destination
    :param width: Width in pixels
    :param height: Height in pixels
    :return: None
    """
    from OpenGL.raw.GL.VERSION.GL_1_0 import GL_NEAREST
    from OpenGL.raw.GL.VERSION.GL_3_0 import (
        GL_DRAW_FRAMEBUFFER,
        GL_READ_FRAMEBUFFER,
        glBindFramebuffer,
        glBlitFramebuffer,
    )

    if dst.handle is None:
        raise RuntimeError("Destination framebuffer has no GL handle")
    glBindFramebuffer(GL_READ_FRAMEBUFFER, int(src_fbo))
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER, dst.handle)
    glBlitFramebuffer(
        0,
        0,
        width,
        height,
        0,
        0,
        width,
        height,
        int(GLBitMask.DEPTH_BUFFER),
        GL_NEAREST,
    )


def iter_attachment_names(spec: FramebufferSpec) -> Iterator[str]:
    """Yield attachment names in spec order.

    :param spec: Framebuffer specification
    :return: Attachment name iterator
    """
    for attachment in spec.attachments:
        yield attachment.name
