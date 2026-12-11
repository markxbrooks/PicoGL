"""Deprecated. Use :class:`~picogl.shaders.manager.ShaderManager` instead."""

from __future__ import annotations

import warnings

warnings.warn(
    "picogl.shaders.loader is deprecated; use picogl.shaders.manager.ShaderManager.",
    DeprecationWarning,
    stacklevel=2,
)

from picogl.shaders.manager import ShaderManager as ShaderLoader  # noqa: E402

__all__ = ["ShaderLoader"]
