"""Typed OpenGL error-checking tests."""

import pytest

from picogl.backend.gl.api.error import check as gl_error_check
from picogl.errors import GLResourceError


def test_gl_check_errors_raises_typed_error_with_driver_description(monkeypatch) -> None:
    monkeypatch.setattr(gl_error_check, "glGetError", lambda: 1280)
    monkeypatch.setattr(gl_error_check, "glu_error_string", lambda error: "invalid enum")

    with pytest.raises(GLResourceError, match="OpenGL error.*1280.*invalid enum"):
        gl_error_check.gl_check_errors()


def test_gl_check_error_includes_chain_identifier(monkeypatch) -> None:
    monkeypatch.setattr(gl_error_check, "glGetError", lambda: 1282)
    monkeypatch.setattr(gl_error_check, "glu_error_string", lambda error: "invalid operation")

    with pytest.raises(GLResourceError, match="chain ribbon-3"):
        gl_error_check.gl_check_error("ribbon-3")


def test_gl_check_errors_returns_when_no_error_is_pending(monkeypatch) -> None:
    monkeypatch.setattr(gl_error_check, "glGetError", lambda: gl_error_check.GL_NO_ERROR)

    assert gl_error_check.gl_check_errors() is None
