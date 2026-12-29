"""
This module provides a wrapper for setting the line width in OpenGL.

The module contains a single function to set the width of lines rendered
using OpenGL, providing a more Pythonic access to the underlying OpenGL
functionality.
"""

from decologr import Decologr as log
from OpenGL.GL import GL_ALIASED_LINE_WIDTH_RANGE, glGetFloatv
from OpenGL.raw.GL.VERSION.GL_1_0 import glLineWidth, GL_NO_ERROR, glGetError

from OpenGL.raw.GL.VERSION.GL_1_0 import glLineWidth as raw_glLineWidth
from OpenGL.GL import glGetError, GL_NO_ERROR

#: Supported width range per GL context. ``glGetFloatv`` forces a pipeline
#: sync, and line width is set once per draw, so the query is cached.
_WIDTH_RANGE: dict[int, tuple[float, float]] = {}

#: Stand-in range when no context is current, so nothing is clamped.
_UNCLAMPED: tuple[float, float] = (0.0, float("inf"))


def supported_line_width_range() -> tuple[float, float]:
    """Return the width range this GL context rasterizes, smallest first.

    A Core profile reports ``(1.0, 1.0)``: it rasterizes no wide lines, and
    asking for one is ``GL_INVALID_VALUE`` rather than a silent clamp.

    :return: The inclusive ``(minimum, maximum)`` width
    """
    from OpenGL import platform
    context = platform.PLATFORM.GetCurrentContext()
    if not context:
        # No context to ask, and nothing to clamp against: leave the width be.
        return _UNCLAMPED
    try:
        return _WIDTH_RANGE[context]
    except KeyError:
        low, high = (float(v) for v in glGetFloatv(GL_ALIASED_LINE_WIDTH_RANGE))
        _WIDTH_RANGE[context] = (low, high)
        return low, high



def gl_line_width(line_width: float) -> None:
    """Set rasterized line width with explicit error checking."""
    import platform
    if platform.system() == "Windows":
        line_width = 1.0
    requested = float(line_width)

    if requested <= 0.0:
        raise ValueError(
            f"Line width must be positive: {requested}"
        )

    low, high = supported_line_width_range()

    actual = min(max(requested, float(low)), float(high))

    # Clear existing errors for this diagnostic.
    errors = []

    while True:
        error = glGetError()

        if error == GL_NO_ERROR:
            break

        errors.append(hex(error))

    if errors:
        log.warning(
            "OpenGL errors before glLineWidth: %s",
            errors,
        )

    # Bypass PyOpenGL's automatic error checker.
    raw_glLineWidth(actual)

    # Inspect the actual GL error state.
    error = glGetError()

    if error != GL_NO_ERROR:
        log.error(
            "Raw glLineWidth failed: width=%s, error=0x%04X",
            actual,
            error,
        )
    else:
        pass
        """log.debug(
            "Raw glLineWidth succeeded: %s",
            actual,
        )"""


def gl_line_width_regular(line_width: float) -> None:
    """
    Sets the width of rasterized lines for OpenGL rendering.

    The `gl_line_width` function adjusts the thickness of lines drawn in OpenGL
    contexts. This affects the rendering of all future lines after this function
    is executed, until the line width is modified again.

    The width is clamped to what the context actually rasterizes. A Core
    profile accepts 1.0 alone, so an unclamped call there raises
    ``GL_INVALID_VALUE`` for every line drawn.

    Parameters:
    line_width: float
        The width to be set for rasterized lines. Values must be positive.
        The specific range and clamping behavior depend on the OpenGL
        implementation.
    """
    low, high = supported_line_width_range()
    diagnose_line_width_support()
    glLineWidth(min(max(float(line_width), low), high))

from OpenGL.GL import (
    glGetFloatv,
    GL_ALIASED_LINE_WIDTH_RANGE,
    GL_SMOOTH_LINE_WIDTH_RANGE,
    GL_VERSION,
    GL_RENDERER,
    GL_VENDOR,
    glGetString,
)


def diagnose_line_width_support() -> None:
    """Report the active OpenGL context and line-width capabilities."""

    print("OpenGL version:", glGetString(GL_VERSION))
    print("OpenGL renderer:", glGetString(GL_RENDERER))
    print("OpenGL vendor:", glGetString(GL_VENDOR))

    aliased = glGetFloatv(GL_ALIASED_LINE_WIDTH_RANGE)
    smooth = glGetFloatv(GL_SMOOTH_LINE_WIDTH_RANGE)

    print("Aliased line width range:", aliased)
    print("Smooth line width range:", smooth)
