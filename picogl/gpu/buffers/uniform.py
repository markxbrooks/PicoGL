"""Indexed uniform buffer objects (``GL_UNIFORM_BUFFER``).

Binding point 0 is the convention for a per-frame view block. Callers pack
``std140`` bytes themselves; this type only allocates, uploads, and binds.
"""

from __future__ import annotations

from picogl.backend.gl.api.buffer.bind import gl_bind_buffer, gl_bind_buffer_base
from picogl.backend.gl.api.buffer.data import gl_buffer_data
from picogl.backend.gl.api.buffer.generate import gl_generate_buffers
from picogl.backend.gl.api.glcleanup import gl_delete_buffers
from picogl.backend.gl.enums import GLBufferTarget, GLUsageHint

#: Default binding point for a view-uniform block.
VIEW_BLOCK_BINDING = 0


class UniformBuffer:
    """A ``GL_UNIFORM_BUFFER`` bound at a numbered binding point.

    :param binding: Indexed binding point (``0`` for the view block)
    """

    def __init__(self, binding: int = VIEW_BLOCK_BINDING) -> None:
        self.binding = int(binding)
        self.handle: int | None = None
        self._allocate()

    def _allocate(self) -> None:
        """Create the GL buffer name."""
        self.handle = int(gl_generate_buffers(1))

    def upload(
        self,
        data: bytes,
        usage: GLUsageHint = GLUsageHint.DYNAMIC_DRAW,
    ) -> None:
        """Replace the buffer store with *data*.

        :param data: Packed ``std140`` payload
        :param usage: Buffer usage hint
        :return: None
        :raises RuntimeError: When the buffer has no GL handle
        """
        if self.handle is None:
            raise RuntimeError("UniformBuffer has no GL handle")
        payload = bytes(data)
        gl_bind_buffer(GLBufferTarget.UNIFORM, self.handle)
        gl_buffer_data(
            GLBufferTarget.UNIFORM,
            len(payload),
            payload,
            usage,
        )
        gl_bind_buffer(GLBufferTarget.UNIFORM, 0)

    def bind(self, binding: int | None = None) -> None:
        """Bind this buffer to indexed target *binding*.

        :param binding: Binding point; defaults to :attr:`binding`
        :return: None
        :raises RuntimeError: When the buffer has no GL handle
        """
        if self.handle is None:
            raise RuntimeError("UniformBuffer has no GL handle")
        gl_bind_buffer_base(
            GLBufferTarget.UNIFORM,
            self.binding if binding is None else int(binding),
            self.handle,
        )

    def forget(self) -> None:
        """Drop the GL id without deleting it; the context is gone."""
        self.handle = None

    def release(self) -> None:
        """Delete the buffer. Needs the context current."""
        if self.handle is not None:
            gl_delete_buffers(self.handle)
            self.handle = None
