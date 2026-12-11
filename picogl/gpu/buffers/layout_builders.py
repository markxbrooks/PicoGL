"""Vertex-buffer layouts named by data contract, not by geometry type.

Modern MeshData layouts bind ``MeshDataAttrs`` names at
:class:`~picogl.gpu.buffers.layouts.VertexLocation`. Legacy VertexBufferGroup layouts
use VBO → NBO → CBO slot order at
:class:`~picogl.gpu.buffers.layouts.RibbonVertexLocation` (position, normal, color).

Position, normal, and RGB color are vec3 attributes
(:attr:`~picogl.core.mixin.vec3.Vec3Mixin.COMPONENTS`).

Element indices are not a vertex attribute; they are supplied separately
through the index buffer.
"""

from dataclasses import dataclass

from picogl.core.mixin.vec3 import Vec3Mixin
from picogl.gpu.buffers.attributes import LayoutDescriptor, attribute_spec
from picogl.gpu.buffers.vertex.aliases import VertexBufferRole
from picogl.gpu.buffers.vertex.vbo.vbo_class import MeshDataAttrs

from picogl.gpu.buffers.layouts import RibbonVertexLocation, VertexLocation

# ---------------------------------------------------------------------------
# Legacy VertexBufferGroup layouts
# ---------------------------------------------------------------------------


def legacy_position_normal_color_layout() -> LayoutDescriptor:
    """VBO → NBO → CBO at locations 0–2 (legacy VertexBufferGroup / ribbons)."""
    return LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                RibbonVertexLocation.POSITION,
                size=Vec3Mixin.COMPONENTS,
            ),
            attribute_spec(
                VertexBufferRole.NBO,
                RibbonVertexLocation.NORMAL,
                size=Vec3Mixin.COMPONENTS,
            ),
            attribute_spec(
                VertexBufferRole.CBO,
                RibbonVertexLocation.COLOR,
                size=Vec3Mixin.COMPONENTS,
            ),
        ]
    )


def legacy_position_layout() -> LayoutDescriptor:
    """Single position (VBO) attribute at location 0, e.g. line-strip outlines."""
    return LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                VertexLocation.POSITION,
                size=Vec3Mixin.COMPONENTS,
            ),
        ]
    )


# ---------------------------------------------------------------------------
# Modern MeshData layouts
# ---------------------------------------------------------------------------


def position_color_normal_layout() -> LayoutDescriptor:
    """Position/color/normal layout for modern MeshData.

    Element indices are not a vertex attribute; they are supplied separately
    through the index buffer.
    """
    return LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                VertexLocation.POSITION,
                name=MeshDataAttrs.POSITIONS,
                size=Vec3Mixin.COMPONENTS,
            ),
            attribute_spec(
                VertexBufferRole.CBO,
                VertexLocation.COLOR,
                name=MeshDataAttrs.COLORS,
                size=Vec3Mixin.COMPONENTS,
            ),
            attribute_spec(
                VertexBufferRole.NBO,
                VertexLocation.NORMAL,
                name=MeshDataAttrs.NORMALS,
                size=Vec3Mixin.COMPONENTS,
            ),
        ]
    )


def position_color_layout() -> LayoutDescriptor:
    """Position/color layout for modern MeshData."""
    return LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                VertexLocation.POSITION,
                name=MeshDataAttrs.POSITIONS,
                size=Vec3Mixin.COMPONENTS,
            ),
            attribute_spec(
                VertexBufferRole.CBO,
                VertexLocation.COLOR,
                name=MeshDataAttrs.COLORS,
                size=Vec3Mixin.COMPONENTS,
            ),
        ]
    )
