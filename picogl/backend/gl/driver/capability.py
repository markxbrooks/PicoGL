"""OpenGL capability toggles and queries.

A thin state controller: enable, disable and read back pipeline capabilities.
Framebuffer inspection lives in :mod:`picogl.backend.gl.samples`, because what
a framebuffer *is* is a different question from what the pipeline is *doing*.
"""

from decologr import Decologr as log
from OpenGL import platform

from picogl.backend.gl.api.capabilities import GLCapabilities
from picogl.backend.gl.api.enable import gl_disable, gl_enable, gl_is_enabled
from picogl.backend.gl.api.get_integerv import as_int, gl_get_integerv
from picogl.backend.gl.capability import GLPipelineCapability
from picogl.backend.gl.samples import framebuffer_samples
from picogl.backend.state import gl_value

#: Contexts already told that their framebuffer has no sample buffers. The
#: capability is enabled once per frame setup, and the news does not change.
_SAMPLE_WARNED: set[int] = set()


class GLCapabilityDriver:
    """OpenGL capability toggles and queries."""

    @staticmethod
    def enable(cap: GLCapabilities) -> None:
        """Enable a capability.

        :param cap: The capability to enable
        :return: None
        """
        gl_enable(gl_value(cap))

    @staticmethod
    def disable(cap: GLCapabilities) -> None:
        """Disable a capability.

        :param cap: The capability to disable
        :return: None
        """
        gl_disable(gl_value(cap))

    def set_enabled(self, cap: GLCapabilities, enabled: bool) -> None:
        """Enable or disable a capability.

        :param cap: The capability to set
        :param enabled: Whether it should be on
        :return: None
        """
        self.enable(cap) if enabled else self.disable(cap)

    @staticmethod
    def is_enabled(cap: GLCapabilities) -> bool:
        """Read back whether a capability is enabled.

        :param cap: The capability to read
        :return: Its enabled state
        """
        return bool(gl_is_enabled(gl_value(cap)))

    @staticmethod
    def get_integerv(val: int) -> int:
        """Read a single-valued integer parameter.

        :param val: The ``pname`` to read
        :return: Its value
        :raises TypeError: If the parameter returned more than one value
        """
        return as_int(gl_get_integerv(gl_value(val)))

    def enable_multisample(self) -> bool:
        """Enable multisample rasterization, and say whether it can do anything.

        Enabling the capability does not create a multisampled framebuffer.
        Where the context was not asked for sample buffers this is a no-op, and
        silently so -- which is how it can be switched on for a long time while
        changing nothing. The framebuffer is asked first, and a context without
        sample buffers is reported once.

        :return: Whether the bound framebuffer can actually multisample
        """
        samples = framebuffer_samples()
        self.enable(GLPipelineCapability.MULTISAMPLE)

        if samples.is_multisampled:
            return True

        context = platform.PLATFORM.GetCurrentContext()
        if context not in _SAMPLE_WARNED:
            _SAMPLE_WARNED.add(context)
            log.warning(
                "Multisampling enabled, but this framebuffer has "
                "sample_buffers=%s samples=%s and cannot multisample. "
                "Sample buffers are requested when the context is created.",
                samples.sample_buffers,
                samples.samples,
            )
        return False
