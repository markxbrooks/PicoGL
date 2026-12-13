"""OpenGL context checks for shader compile/bind (Qt + headless)."""

from __future__ import annotations

from OpenGL import GL as gl
from picogl.errors import GLContextError


def current_qt_context():
    """Return a current context from an already-imported Qt binding, if any."""
    import sys

    if "PySide6.QtGui" in sys.modules:
        from PySide6.QtGui import QOpenGLContext

        return QOpenGLContext.currentContext()
    if "PyQt6.QtGui" in sys.modules:
        from PyQt6.QtGui import QOpenGLContext

        return QOpenGLContext.currentContext()
    return None


def qt_context_identity(context: object | None) -> tuple[str, int] | None:
    """Return the native Qt context pointer without relying on wrapper identity."""
    import sys

    if context is None:
        return None
    if "PySide6.QtGui" in sys.modules:
        import shiboken6

        return "PySide6", int(shiboken6.getCppPointer(context)[0])
    if "PyQt6.QtGui" in sys.modules:
        from PyQt6 import sip

        return "PyQt6", int(sip.unwrapinstance(context))
    return None


def clear_gl_errors(max_clear: int = 8) -> None:
    """Drain pending gl error so the next call's status is meaningful."""
    for _ in range(max_clear):
        err = gl.glGetError()
        if err == gl.GL_NO_ERROR:
            return


def gl_context_available() -> bool:
    """True when a gl context is current and ``glGetString(GL_VERSION)`` works."""
    # Only touch Qt if it is already imported — importing PySide6 here pulls
    # shiboken into GLUT-only apps and can hard-fail on NumPy ABI mismatches.
    import sys

    if "PySide6.QtGui" in sys.modules or "PyQt6.QtGui" in sys.modules:
        try:
            ctx = current_qt_context()
            return bool(ctx is not None and ctx.isValid())
        except Exception:
            return False
    try:
        return gl.glGetString(gl.GL_VERSION) is not None
    except Exception:
        return False


def require_gl_context(operation: str) -> None:
    if not gl_context_available():
        raise GLContextError(
            f"{operation} requires a current OpenGL context "
            "(call from initializeGL / paintGL with the widget context current)"
        )


def program_is_valid(program_id: int | None) -> bool:
    if program_id is None:
        return False
    try:
        return bool(gl.glIsProgram(int(program_id)))
    except Exception:
        return False
