"""Shared runtime helpers for PicoGL examples.

Import :mod:`picogl.ui.backend.glut.prefer_glut_platform` **before** any
``OpenGL`` import when using GLUT windows. Call :func:`require_display` only
from ``main()`` — never at module import time — so unit tests and headless CI
can import example modules safely.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def prefer_linux_glx() -> None:
    """Set ``PYOPENGL_PLATFORM=glx`` on Linux when unset.

    Prefer importing ``picogl.ui.backend.glut.prefer_glut_platform`` instead;
    this helper exists for scripts that must set the env var before any
    PicoGL import.
    """
    if sys.platform.startswith("linux"):
        os.environ.setdefault("PYOPENGL_PLATFORM", "glx")


def require_display() -> None:
    """Exit if no graphical display is available (Unix only).

    Call from ``main()`` before creating a GLUT/Qt window. Do **not** call at
    import time.

    :raises SystemExit: When ``DISPLAY`` is unset on a non-Windows host
    """
    if os.name == "nt":
        return
    if os.environ.get("DISPLAY") is None:
        print("No display available. This example needs a graphical environment.")
        print("Try X11, Wayland, or macOS, or set DISPLAY appropriately.")
        raise SystemExit(1)


def examples_dir() -> Path:
    """Return the ``picogl/examples`` package directory."""
    return Path(__file__).resolve().parents[1]
