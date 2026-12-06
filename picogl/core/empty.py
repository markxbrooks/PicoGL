"""
Shared helix meshdata: centerline extrusion with profile and thickness.

Public API: :func:`generate_helix_meshdata` returns :class:`~picogl.renderer.MeshData`.
Legacy flat-strip helpers remain for fallback / tests.
"""

from __future__ import annotations

import numpy as np
from numpy import ndarray
# from picogl.renderer.meshdata import PNCPart


def zeros_vec3() -> ndarray:
    """zeroes vec3"""
    return np.zeros((0, 3), dtype=np.int32)


def empty_vec3_triplet() -> "PNCPart":
    """Return an empty :data:`~picogl.renderer.meshdata.PNCPart`."""
    empty = empty_vec3()
    return empty, empty.copy(), empty.copy()


def empty_vec3() -> ndarray:
    empty = np.empty((0, 3), dtype=np.float32)
    return empty
