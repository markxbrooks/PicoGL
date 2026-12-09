"""
A collection of utility functions for processing and normalizing data into
array-like structures or specific container types.

This module provides functions to convert input data, such as lists or arrays,
into standardized formats that are used in 3D rendering contexts, such as `MeshData`.
"""

from typing import Any

import numpy as np


def as_vec3_array(data: Any) -> np.ndarray:
    """Convert data to a float32 ``(N, 3)`` NumPy array.

    Flat length-``3N`` inputs are reshaped to ``(N, 3)``. Already-shaped
    ``(N, 3)`` arrays are returned as float32 copies via ``asarray``.

    Raises
    ------
    ValueError
        If the data cannot be interpreted as rows of XYZ triplets.
    """
    array = np.asarray(data, dtype=np.float32)

    if array.ndim == 1:
        if array.size % 3 != 0:
            raise ValueError(
                f"expected flat length multiple of 3, got shape {array.shape}"
            )
        return array.reshape(-1, 3)

    if array.ndim != 2 or array.shape[1] != 3:
        raise ValueError(
            f"expected data with shape (N, 3), got {array.shape}"
        )

    return array


def as_meshdata(
    colors: Any, normals: Any, positions: Any, indices: Any = None
) -> "MeshData":
    """Normalize raw strand arrays/lists into a MeshData container."""
    from picogl.backend.gl.enums import GLDrawMode
    from picogl.renderer import MeshData
    from picogl.renderer.draw_spec import MeshDrawInfo

    v = as_vec3_array(positions)
    n = as_vec3_array(normals)
    c = as_vec3_array(colors)
    if indices is None:
        return MeshData(
            vertices=v,
            normals=n,
            colors=c,
            draw_info=MeshDrawInfo(mode=GLDrawMode.TRIANGLES, indexed=False),
        )
    i = np.asarray(indices, dtype=np.int32)
    return MeshData(
        vertices=v,
        normals=n,
        colors=c,
        indices=i,
        draw_info=MeshDrawInfo(mode=GLDrawMode.TRIANGLES, indexed=True),
    )
