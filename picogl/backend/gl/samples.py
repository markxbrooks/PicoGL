"""How the bound framebuffer is multisampled.

Whether multisample rasterization is *enabled* and whether the framebuffer
has sample buffers to rasterize into are two different questions, and only
the second is decided by the framebuffer. ``glEnable(GL_MULTISAMPLE)`` does
not create a multisampled framebuffer: the context or framebuffer has to be
asked for one when it is made, through ``QSurfaceFormat.setSamples`` or the
equivalent, and enabling the capability on a framebuffer without sample
buffers changes nothing at all.
"""

from dataclasses import dataclass

from OpenGL.raw.GL.VERSION.GL_1_3 import GL_SAMPLE_BUFFERS, GL_SAMPLES

from picogl.backend.gl.api.get_integerv import gl_get_integer


@dataclass(frozen=True, slots=True)
class FramebufferSamples:
    """The sample configuration of the bound draw framebuffer.

    :ivar sample_buffers: Multisample buffers it has, 0 or 1 in practice
    :ivar samples: Samples per pixel in those buffers
    """

    sample_buffers: int
    samples: int

    @property
    def is_multisampled(self) -> bool:
        """Whether multisample rasterization has anything to rasterize into.

        :return: True when a sample buffer exists holding more than one sample
        """
        return self.sample_buffers > 0 and self.samples > 1


def framebuffer_samples() -> FramebufferSamples:
    """Ask the bound framebuffer how it is multisampled.

    :return: Its sample configuration
    """
    return FramebufferSamples(
        sample_buffers=gl_get_integer(GL_SAMPLE_BUFFERS),
        samples=gl_get_integer(GL_SAMPLES),
    )
