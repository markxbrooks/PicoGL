"""OpenGL error checks that turn driver errors into actionable exceptions."""

from OpenGL.raw.GL.VERSION.GL_1_0 import GL_NO_ERROR, glGetError
from OpenGL.raw.GLU import gluErrorString

from picogl.errors import GLResourceError

__all__ = [
    "GL_NO_ERROR",
    "check_error_after",
    "gl_check_error",
    "gl_check_errors",
    "gl_get_error",
    "glu_error_string",
]


def glu_error_string(error: int) -> bytes | str:
    """Return a human-readable description of an OpenGL error code."""
    return gluErrorString(error)


def _raise_if_error(operation: str) -> None:
    """Raise a typed resource error when the current context reports an error."""
    error = glGetError()
    if error != GL_NO_ERROR:
        description = glu_error_string(error)
        raise GLResourceError(
            f"OpenGL error after {operation}: {error} ({description})"
        )


def gl_check_errors() -> None:
    """Raise :class:`GLResourceError` for the next pending OpenGL error."""
    _raise_if_error("OpenGL operation")


def check_error_after(label: str = "") -> None:
    """Raise :class:`GLResourceError` when an error followed *label*.

    :param label: Operation or resource context associated with the GL call.
    :raises GLResourceError: When OpenGL reports an error.
    """
    _raise_if_error(label or "OpenGL operation")


def gl_check_error(chain_id: str = "") -> None:
    """Raise :class:`GLResourceError` when the checked operation failed.

    :param chain_id: Identifier for the setup operation or resource chain.
    :raises GLResourceError: When OpenGL reports an error.
    """
    _raise_if_error(f"VAO setup for chain {chain_id}" if chain_id else "VAO setup")


def gl_get_error() -> int:
    """Return the next raw OpenGL error code without interpreting it."""
    return glGetError()
