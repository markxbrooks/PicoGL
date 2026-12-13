"""OpenGL cleanup failures must remain visible to callers."""

from unittest.mock import MagicMock

import pytest

from picogl.backend.gl.api import glcleanup
from picogl.errors import GLContextError, GLResourceError


def test_release_requires_a_current_context(monkeypatch) -> None:
    monkeypatch.setattr(glcleanup, "_gl_context_ok", lambda: False)

    with pytest.raises(GLContextError, match="current context"):
        glcleanup.gl_release_vertex_array_object(MagicMock())


def test_release_propagates_cleanup_failure(monkeypatch) -> None:
    monkeypatch.setattr(glcleanup, "_gl_context_ok", lambda: True)
    vao = MagicMock()
    vao.handle = 23
    vao.delete_buffers.side_effect = RuntimeError("buffer delete failed")

    with pytest.raises(GLResourceError, match="buffer delete failed"):
        glcleanup.gl_release_vertex_array_object(vao)

    vao.delete.assert_called_once_with()
