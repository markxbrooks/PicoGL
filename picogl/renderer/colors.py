"""
Attach RGBA colors to mesh data for translucent surface rendering.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np
from decologr import Decologr as log
from numpy import ndarray
from picogl.renderer.meshdata import MeshData


class _HasConnollyTransparency(Protocol):
    """Minimal view surface for Connolly transparency."""

    @property
    def connolly_surface(self) -> object: ...


def attach_rgba_colors_to_mesh(
    colors: ndarray,
    mesh_data: MeshData,
    view: _HasConnollyTransparency,
) -> None:
    """Attach RGBA colors expected by legacy isosurface renderer."""
    try:
        opacity = 1.0 - float(view.connolly_surface.transparency)
        rgba = np.hstack(
            (
                colors.astype(np.float32),
                np.full((len(colors), 1), opacity, dtype=np.float32),
            )
        )
        mesh_data.colors = rgba
        log.info(
            f"Connolly colors attached: {rgba.shape}",
            scope="attach_rgba_colors_to_mesh",
        )
    except Exception as ex:
        log.error(
            f"Failed to attach Connolly RGBA colors: {ex}",
            scope="attach_rgba_colors_to_mesh",
        )
