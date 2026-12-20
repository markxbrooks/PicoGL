"""State-preserving context managers for temporary OpenGL capability changes."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from picogl.backend.gl.api.enable import (
    GLCapabilities,
    gl_disable,
    gl_enable,
    gl_is_enabled,
)
from picogl.backend.gl.driver.depth import GLDepthDriver


@contextmanager
def gl_capability(capability: GLCapabilities, enabled: bool) -> Iterator[None]:
    """Temporarily set an OpenGL capability and restore the previous state on exit."""
    was_enabled = bool(gl_is_enabled(capability))
    if enabled:
        gl_enable(capability)
    else:
        gl_disable(capability)
    try:
        yield
    finally:
        if was_enabled:
            gl_enable(capability)
        else:
            gl_disable(capability)


@contextmanager
def gl_disabled(capability: GLCapabilities) -> Iterator[None]:
    """Temporarily disable an OpenGL capability and restore the previous state on exit."""
    with gl_capability(capability, False):
        yield


@contextmanager
def enabled(capability: GLCapabilities) -> Iterator[None]:
    """Temporarily enable an OpenGL capability and restore the previous state on exit."""
    with gl_capability(capability, True):
        yield


@contextmanager
def depth_write(enabled: bool) -> Iterator[None]:
    """Temporarily set the depth write mask and restore the previous state on exit.

    Draw code must not query GL state itself, so the read of the current mask
    is kept here beside the capability managers above.

    :param enabled: True to write depth, False to leave the depth buffer alone
    :return: Iterator yielding once with the mask applied
    """
    was_enabled = GLDepthDriver.get_depth_write_enabled()
    GLDepthDriver.set_depth_write(enabled)
    try:
        yield
    finally:
        GLDepthDriver.set_depth_write(was_enabled)
