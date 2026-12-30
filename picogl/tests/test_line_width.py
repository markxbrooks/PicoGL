"""The line-width clamp, and which question it asks the context.

A Core profile rasterizes width 1.0 alone. What the *driver* can rasterize is
a different question, and most Windows and Linux drivers answer it generously
even under Core -- so clamping to the driver's answer lets a width through
that the profile then rejects. These tests pin the profile as the authority.
"""

from unittest.mock import patch

import pytest

from picogl.backend.gl.api import line


@pytest.fixture(autouse=True)
def _clear_cache():
    """Start each test with no cached range, and leave none behind."""
    line._WIDTH_RANGE.clear()
    yield
    line._WIDTH_RANGE.clear()


def _with_context(context: int = 1):
    """Patch a current GL context into place.

    :param context: Stand-in context handle
    :return: The patcher, ready to use as a context manager
    """
    return patch.object(
        line.platform.PLATFORM, "GetCurrentContext", return_value=context
    )


def test_a_core_profile_reports_one_without_asking_the_driver() -> None:
    """The specification settles it, so no pipeline sync is spent asking."""
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=True),
        patch.object(line, "glGetFloatv") as get_float,
    ):
        assert line.supported_line_width_range() == (1.0, 1.0)

    get_float.assert_not_called()


def test_a_compatibility_profile_takes_the_driver_range() -> None:
    """Outside Core the rasterizer's own limits are the real ones."""
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=False),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
    ):
        assert line.supported_line_width_range() == (1.0, 10.0)


def test_a_core_profile_clamps_even_when_the_driver_claims_otherwise() -> None:
    """The reported Windows failure: Core, with a driver offering 1.0-10.0.

    Clamping to the driver's range let 2.0 through, and the profile answered
    GL_INVALID_VALUE -- which aborted the draw, losing the geometry too.
    """
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=True),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
        patch.object(line, "raw_glLineWidth") as set_width,
        patch.object(line, "glGetError", return_value=line.GL_NO_ERROR),
    ):
        line.gl_line_width(2.0)

    set_width.assert_called_once_with(1.0)


def test_a_compatibility_profile_keeps_the_width_it_was_given() -> None:
    """Nothing is flattened where wide lines genuinely rasterize."""
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=False),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
        patch.object(line, "raw_glLineWidth") as set_width,
        patch.object(line, "glGetError", return_value=line.GL_NO_ERROR),
    ):
        line.gl_line_width(2.0)

    set_width.assert_called_once_with(2.0)


def test_no_context_means_nothing_to_clamp_against() -> None:
    """glGetFloatv segfaults with no context current, so it is not called."""
    with (
        patch.object(line.platform.PLATFORM, "GetCurrentContext", return_value=0),
        patch.object(line, "glGetFloatv") as get_float,
    ):
        assert line.supported_line_width_range() == line._UNCLAMPED

    get_float.assert_not_called()


def test_the_range_is_cached_per_context() -> None:
    """Both queries behind it force a sync, and width is set once per draw."""
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=False) as core,
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)) as get_float,
    ):
        line.supported_line_width_range()
        line.supported_line_width_range()

    assert get_float.call_count == 1
    assert core.call_count == 1


def test_a_second_context_is_asked_separately() -> None:
    """A new context can be a different profile; the old answer does not carry."""
    with (
        _with_context(1),
        patch.object(line, "is_core_profile", return_value=False),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
    ):
        assert line.supported_line_width_range() == (1.0, 10.0)

    with (
        _with_context(2),
        patch.object(line, "is_core_profile", return_value=True),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
    ):
        assert line.supported_line_width_range() == (1.0, 1.0)


def test_a_non_positive_width_is_a_caller_error() -> None:
    """Zero and negative widths are undefined, not something to clamp."""
    with pytest.raises(ValueError):
        line.gl_line_width(0.0)

    with pytest.raises(ValueError):
        line.gl_line_width(-1.0)


def test_a_refused_width_is_reported_not_raised() -> None:
    """Line width is cosmetic; raising here would lose the geometry as well."""
    with (
        _with_context(),
        patch.object(line, "is_core_profile", return_value=True),
        patch.object(line, "glGetFloatv", return_value=(1.0, 10.0)),
        patch.object(line, "raw_glLineWidth"),
        patch.object(line, "glGetError", return_value=0x0501),
        patch.object(line.log, "warning") as warned,
    ):
        line.gl_line_width(1.0)

    warned.assert_called_once()
