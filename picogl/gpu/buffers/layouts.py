"""Re-export of :mod:`picogl.gpu.layouts` (single :class:`VertexLocation`).

``layout_builders`` and other buffer helpers import locations from here.
Canonical definitions live in :mod:`picogl.gpu.layouts`.
"""

from picogl.gpu.layouts import (  # noqa: F401
    SHADER_LAYOUTS,
    BondAttributeIndex,
    MeshAttributeIndex,
    RibbonVertexLocation,
    RibbonsAttributeIndex,
    StrideCalculator,
    TIGHTLY_PACKED_STRIDE,
    VBOComponents,
    VBOComponentType,
    VBOSize,
    VertexLocation,
    build_shader_layouts,
    get_layout_for_shader_type,
)

__all__ = [
    "SHADER_LAYOUTS",
    "BondAttributeIndex",
    "MeshAttributeIndex",
    "RibbonVertexLocation",
    "RibbonsAttributeIndex",
    "StrideCalculator",
    "TIGHTLY_PACKED_STRIDE",
    "VBOComponents",
    "VBOComponentType",
    "VBOSize",
    "VertexLocation",
    "build_shader_layouts",
    "get_layout_for_shader_type",
]
