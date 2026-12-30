"""Rasterized line width, clamped to what the context permits.

A Core profile rasterizes width 1.0 and nothing else. Which widths the
*driver* can rasterize is a different question from which the *profile*
permits, and only the second one decides whether a call is accepted.
"""

from decologr import Decologr as log
from OpenGL import platform
from OpenGL.GL import (
    GL_ALIASED_LINE_WIDTH_RANGE,
    GL_NO_ERROR,
    GL_RENDERER,
    GL_SMOOTH_LINE_WIDTH_RANGE,
    GL_VENDOR,
    GL_VERSION,
    glGetError,
    glGetFloatv,
    glGetString,
)
from OpenGL.raw.GL.VERSION.GL_1_0 import glLineWidth as raw_glLineWidth

from picogl.backend.gl.api.profile import is_core_profile

#: Supported width range per GL context. The queries behind it force a
#: pipeline sync, and line width is set once per draw, so it is cached.
_WIDTH_RANGE: dict[int, tuple[float, float]] = {}

#: Stand-in range when no context is current, so nothing is clamped.
_UNCLAMPED: tuple[float, float] = (0.0, float("inf"))

#: The only width a Core profile rasterizes, whatever the driver reports.
_CORE_RANGE: tuple[float, float] = (1.0, 1.0)


def supported_line_width_range() -> tuple[float, float]:
    """Return the width range this GL context accepts, smallest first.

    In a Core profile the answer is ``(1.0, 1.0)`` by the specification, and
    is not asked of the driver. ``GL_ALIASED_LINE_WIDTH_RANGE`` reports what
    the rasterizer is capable of, which is a wider range on most Windows and
    Linux drivers even under Core -- and clamping to that lets a width through
    that the profile then rejects with ``GL_INVALID_VALUE``. Apple reports
    ``(1.0, 1.0)`` there, which is why trusting the driver looked correct for
    as long as it was only tried on macOS.

    :return: The inclusive ``(minimum, maximum)`` width
    """
    context = platform.PLATFORM.GetCurrentContext()
    if not context:
        # No context to ask, and nothing to clamp against: leave the width be.
        return _UNCLAMPED

    try:
        return _WIDTH_RANGE[context]
    except KeyError:
        pass

    if is_core_profile():
        width_range = _CORE_RANGE
    else:
        low, high = (float(value) for value in glGetFloatv(GL_ALIASED_LINE_WIDTH_RANGE))
        width_range = (low, high)

    _WIDTH_RANGE[context] = width_range
    return width_range


def gl_line_width(line_width: float) -> None:
    """Set the rasterized line width, clamped to what the context accepts.

    A width the driver still refuses is reported rather than raised on: line
    width is a cosmetic property, and letting it abort the draw loses the
    geometry as well as the thickness.

    :param line_width: The requested width, which must be positive
    :raises ValueError: If the requested width is zero or negative
    """
    requested = float(line_width)

    if requested <= 0.0:
        raise ValueError(f"Line width must be positive: {requested}")

    low, high = supported_line_width_range()
    actual = min(max(requested, low), high)

    # Bypass PyOpenGL's checker, which raises, and inspect the error here.
    # This costs the same single glGetError the checker would have made.
    raw_glLineWidth(actual)

    error = glGetError()
    if error != GL_NO_ERROR:
        log.warning(
            "glLineWidth(%s) refused: 0x%04X. Requested %s, "
            "context accepts %s-%s, core profile=%s.",
            actual,
            error,
            requested,
            low,
            high,
            is_core_profile(),
        )


def diagnose_line_width_support() -> None:
    """Report the active OpenGL context and line-width capabilities.

    A debugging aid for a context that refuses a width it ought to accept.

    :return: None
    """
    log.message(f"OpenGL version: {glGetString(GL_VERSION)}")
    log.message(f"OpenGL renderer: {glGetString(GL_RENDERER)}")
    log.message(f"OpenGL vendor: {glGetString(GL_VENDOR)}")
    log.message(f"Core profile: {is_core_profile()}")
    log.message(f"Aliased line width range: {glGetFloatv(GL_ALIASED_LINE_WIDTH_RANGE)}")
    log.message(f"Smooth line width range: {glGetFloatv(GL_SMOOTH_LINE_WIDTH_RANGE)}")
    log.message(f"Clamped to: {supported_line_width_range()}")
