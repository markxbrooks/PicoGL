"""Attach RGBA vertex colors to mesh data.

Combines RGB colors with a single opacity value and assigns the result to a
:class:`~picogl.renderer.meshdata.MeshData` instance, in the RGBA form the
legacy isosurface renderer expects.

Functions:
- attach_rgba_colors_to_mesh: Attach RGBA colors to mesh data.
"""

import numpy as np
from numpy import ndarray
from picogl.renderer import MeshData

from decologr import Decologr as log


def attach_rgba_colors_to_mesh(
    colors: ndarray, mesh_data: MeshData, opacity: float
) -> None:
    """Attach RGBA colors expected by the legacy isosurface renderer.

    The RGB values in *colors* are widened to RGBA by appending *opacity* as a
    constant alpha channel.

    :param colors: Array of per-vertex RGB colors, shape ``(n, 3)``.
    :param mesh_data: Mesh whose ``colors`` attribute is replaced.
    :param opacity: Alpha applied to every vertex, where ``1.0`` is opaque. A
        caller holding a transparency value passes ``1.0 - transparency``.
    :return: None.
    """
    try:
        rgba = np.hstack(
            (
                colors.astype(np.float32),
                np.full((len(colors), 1), float(opacity), dtype=np.float32),
            )
        )
        mesh_data.colors = rgba
        log.info(
            f"🎨 RGBA colors attached: {rgba.shape}",
            scope="attach_rgba_colors_to_mesh",
        )
    except Exception as ex:
        log.error(
            f"Failed to attach RGBA colors: {ex}",
            scope="attach_rgba_colors_to_mesh",
        )
