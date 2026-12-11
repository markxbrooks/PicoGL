"""Explicit PicoGL exception types."""

from __future__ import annotations


class PicoGLError(Exception):
    """Base class for PicoGL failures."""


class GLContextError(PicoGLError):
    """OpenGL context missing, destroyed, or mismatched."""


class GLResourceError(PicoGLError):
    """GPU resource create / upload / delete failure."""


class GLStateError(PicoGLError):
    """Invalid render-state combination or scoped-state misuse."""
