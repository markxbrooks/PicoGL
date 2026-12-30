"""Multisampling: what the framebuffer is, against what the pipeline is doing.

Enabling the capability on a framebuffer with no sample buffers is legal,
silent and useless. These tests pin the difference, so a context that cannot
multisample says so instead of looking configured.
"""

from unittest.mock import patch

import numpy as np
import pytest

from picogl.backend.gl import samples as samples_module
from picogl.backend.gl.api.get_integerv import as_int
from picogl.backend.gl.capability import CAP_MAP, GLPipelineCapability
from picogl.backend.gl.driver import capability as driver_module
from picogl.backend.gl.driver.capability import GLCapabilityDriver
from picogl.backend.gl.samples import FramebufferSamples, framebuffer_samples
from picogl.backend.state import gl_value


@pytest.fixture(autouse=True)
def _forget_warned_contexts():
    """Each test starts with no context having been warned."""
    driver_module._SAMPLE_WARNED.clear()
    yield
    driver_module._SAMPLE_WARNED.clear()


# ---------------------------------------------------------------------- #
# THE CAPABILITY IS TYPED
# ---------------------------------------------------------------------- #


def test_multisample_is_a_named_capability() -> None:
    """Callers pass the enum, not a raw GLenum that gl_value waves through."""
    assert GLPipelineCapability.MULTISAMPLE in CAP_MAP
    assert gl_value(GLPipelineCapability.MULTISAMPLE) == 0x809D


# ---------------------------------------------------------------------- #
# WHAT THE FRAMEBUFFER IS
# ---------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("sample_buffers", "samples", "expected"),
    [
        (0, 0, False),  # no sample buffer at all, as QSurfaceFormat(0) gives
        (0, 4, False),  # samples reported without a buffer to hold them
        (1, 1, False),  # a buffer, but one sample is not multisampling
        (1, 4, True),
        (1, 8, True),
    ],
)
def test_is_multisampled_needs_both_a_buffer_and_samples(
    sample_buffers: int, samples: int, expected: bool
) -> None:
    """One sample in a buffer rasterizes exactly as no buffer does.

    :param sample_buffers: Buffers the framebuffer reports
    :param samples: Samples per pixel it reports
    :param expected: Whether that counts as multisampled
    """
    config = FramebufferSamples(sample_buffers=sample_buffers, samples=samples)

    assert config.is_multisampled is expected


def test_the_framebuffer_is_asked_for_both_values() -> None:
    """Either one alone is not an answer."""
    with patch.object(samples_module, "gl_get_integer", side_effect=[1, 4]) as query:
        config = framebuffer_samples()

    assert config == FramebufferSamples(sample_buffers=1, samples=4)
    assert query.call_count == 2


# ---------------------------------------------------------------------- #
# WHAT THE PIPELINE IS DOING
# ---------------------------------------------------------------------- #


def _enable(*, sample_buffers: int, samples: int, context: int = 1):
    """Enable multisampling against a stated framebuffer.

    :param sample_buffers: Buffers the framebuffer reports
    :param samples: Samples per pixel it reports
    :param context: Stand-in context handle
    :return: ``(result, gl_enable mock, log.warning mock)``
    """
    config = FramebufferSamples(sample_buffers=sample_buffers, samples=samples)

    with (
        patch.object(driver_module, "framebuffer_samples", return_value=config),
        patch.object(driver_module, "gl_enable") as enable,
        patch.object(
            driver_module.platform.PLATFORM, "GetCurrentContext", return_value=context
        ),
        patch.object(driver_module.log, "warning") as warned,
    ):
        result = GLCapabilityDriver().enable_multisample()

    return result, enable, warned


def test_a_multisampled_framebuffer_enables_quietly() -> None:
    """Nothing to report when the capability can do what it says."""
    result, enable, warned = _enable(sample_buffers=1, samples=4)

    assert result is True
    enable.assert_called_once_with(gl_value(GLPipelineCapability.MULTISAMPLE))
    warned.assert_not_called()


def test_a_framebuffer_without_sample_buffers_says_so() -> None:
    """ElMo asks QSurfaceFormat for 0 samples, so this is its real case."""
    result, enable, warned = _enable(sample_buffers=0, samples=0)

    assert result is False
    # Still enabled: the call is legal and harmless, just inert.
    enable.assert_called_once_with(gl_value(GLPipelineCapability.MULTISAMPLE))
    warned.assert_called_once()


def test_the_warning_is_once_per_context_not_once_per_call() -> None:
    """Frame setup enables it every time; the news does not change."""
    config = FramebufferSamples(sample_buffers=0, samples=0)
    driver = GLCapabilityDriver()

    with (
        patch.object(driver_module, "framebuffer_samples", return_value=config),
        patch.object(driver_module, "gl_enable") as enable,
        patch.object(
            driver_module.platform.PLATFORM, "GetCurrentContext", return_value=1
        ),
        patch.object(driver_module.log, "warning") as warned,
    ):
        for _ in range(3):
            assert driver.enable_multisample() is False

    assert enable.call_count == 3
    warned.assert_called_once()


def test_a_second_context_is_warned_on_its_own_account() -> None:
    """A new context can have been made with sample buffers, or without."""
    _, _, first = _enable(sample_buffers=0, samples=0, context=1)
    _, _, second = _enable(sample_buffers=0, samples=0, context=2)

    assert first.call_count == 1
    assert second.call_count == 1


# ---------------------------------------------------------------------- #
# READING INTEGERS BACK
# ---------------------------------------------------------------------- #


@pytest.mark.parametrize("value", [7, np.int32(7), np.array([7]), [7], (7,)])
def test_a_single_valued_parameter_narrows_to_an_int(value) -> None:
    """PyOpenGL answers some pnames with a scalar and others with an array.

    :param value: A shape the binding might return
    """
    narrowed = as_int(value)

    assert narrowed == 7
    assert isinstance(narrowed, int)


def test_a_multi_valued_parameter_is_a_caller_error() -> None:
    """Returning the array unnarrowed is how it used to break its own type."""
    with pytest.raises(TypeError):
        as_int(np.array([1, 2, 3]))


def test_the_driver_returns_an_int_for_an_array_result() -> None:
    """get_integerv is annotated -> int and now is one in every branch."""
    with patch.object(driver_module, "gl_get_integerv", return_value=np.array([4])):
        value = GLCapabilityDriver.get_integerv(GLPipelineCapability.MULTISAMPLE)

    assert value == 4
    assert isinstance(value, int)
