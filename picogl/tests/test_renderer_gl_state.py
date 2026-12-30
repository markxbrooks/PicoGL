"""What RendererBase asks of the GL context before it draws.

Both calls it makes beyond the depth test are fixed-function leftovers that a
Core profile refuses: a line width other than 1.0 is ``GL_INVALID_VALUE``, and
``GL_LINE_SMOOTH`` is ``GL_INVALID_ENUM``. Either aborts the draw.
"""

from unittest.mock import patch

from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINE_SMOOTH

from picogl.renderer import base
from picogl.renderer.base import RendererBase


class _Renderer(RendererBase):
    """Smallest concrete renderer, for exercising the shared GL state."""


def _set_state(*, core: bool):
    """Run ``_set_gl_state`` under a stated profile, recording the GL calls.

    :param core: Whether to present the context as a Core profile
    :return: The ``gl_enable``, ``gl_disable`` and ``gl_line_width`` mocks
    """
    renderer = _Renderer()

    with (
        patch.object(base, "is_core_profile", return_value=core),
        patch.object(base, "gl_line_width") as line_width,
        patch.object(base, "gl_disable") as disable,
        patch.object(base, "gl_enable") as enable,
    ):
        renderer._set_gl_state()

    return enable, disable, line_width


def test_a_core_profile_is_not_asked_for_line_smoothing() -> None:
    """Enabling it there is GL_INVALID_ENUM, which aborts the draw."""
    enable, _, _ = _set_state(core=True)

    assert GL_LINE_SMOOTH not in [call.args[0] for call in enable.call_args_list]


def test_a_compatibility_profile_still_gets_line_smoothing() -> None:
    """Where the fixed-function pipeline survives, the nicety is kept."""
    enable, _, _ = _set_state(core=False)

    enable.assert_called_once_with(GL_LINE_SMOOTH)


def test_the_width_goes_through_the_clamping_helper() -> None:
    """Not glLineWidth directly: the clamp is what keeps Core from refusing."""
    _, _, line_width = _set_state(core=True)

    line_width.assert_called_once_with(2.0)
