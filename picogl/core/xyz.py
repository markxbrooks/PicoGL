"""Lightweight XYZ/XY protocols used instead of MoLib coordinates."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class HasXY(Protocol):
    """Object with ``x`` and ``y`` attributes."""

    x: float
    y: float


@runtime_checkable
class HasXYZ(Protocol):
    """Object with ``x``, ``y``, and ``z`` attributes."""

    x: float
    y: float
    z: float
