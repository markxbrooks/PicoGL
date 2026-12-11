"""Shader vertex-attribute layouts for :class:`~picogl.renderer.glmesh.GLMesh`.

This module answers how a shader interprets vertex data (attribute locations,
component counts, and OpenGL byte stride). It does not decide which buffers a
mesh contains or how drawing occurs.

Canonical locations live on :class:`VertexLocation` (position, color, normal,
optional UV). Ribbons are the only documented ABI exception and use
:class:`RibbonVertexLocation` (position, normal, color).

GLSL attribute names are standardized as ``aPos`` / ``aColor`` / ``aNormal`` /
``aUV``; varyings as ``fragColor`` / ``fragNormal`` / ``fragPosition`` /
``fragUV`` / ``vFogEyeZ``; fragment outputs as ``outColor``.
"""

from enum import IntEnum

from picogl.backend.gl.enums import GLNumeric
from picogl.boolean import GLBoolean
from picogl.gpu.buffers.attributes import (
    AttributeSpec,
    LayoutDescriptor,
    attribute_spec,
)
from picogl.gpu.buffers.vertex.aliases import VertexBufferName, VertexBufferRole
from picogl.gpu.buffers.vertex.vbo.vbo_class import VBOType
from picogl.shaders.type import ShaderType

TIGHTLY_PACKED_STRIDE = 0


class VBOComponents(IntEnum):
    """Component counts for ``glVertexAttribPointer`` (must be 1–4)."""

    VEC2 = 2
    VEC3 = 3
    VEC4 = 4


class VBOComponentType(IntEnum):
    """Semantic vertex attributes and their component counts."""

    FLOAT_BYTES = 4

    COLOR_RGB = VBOComponents.VEC3
    COLOR_RGBA = VBOComponents.VEC4
    POSITIONS = VBOComponents.VEC3
    NORMALS = VBOComponents.VEC3
    UVS = VBOComponents.VEC2

    @property
    def size(self) -> int:
        """Component count for ``glVertexAttribPointer`` (must be 1–4).

        Do not use :meth:`nbytes` here. Passing ``vec3 * 4 == 12`` as
        ``AttributeSpec.size`` raises ``GL_INVALID_VALUE``.
        """
        return int(self)

    @property
    def nbytes(self) -> int:
        """Packed byte width of one float32 attribute element."""
        return int(self) * int(self.FLOAT_BYTES)


class StrideCalculator:
    """Calculate OpenGL vertex attribute strides.
        calculator = StrideCalculator([
        VBOType.POSITIONS,
        VBOType.NORMALS,
        VBOType.COLORS,
        VBOType.UVS,
    ])

    calculator.interleaved()
    # 44
    """

    FLOAT_SIZE = 4
    TIGHTLY_PACKED = TIGHTLY_PACKED_STRIDE

    def __init__(self, vbos: list[VBOComponentType]):
        self.vbos = vbos

    def explicitly_packed(self, vbo: VBOComponentType) -> int:
        """Return the explicit byte stride for a single VBO."""
        return vbo * self.FLOAT_SIZE

    def interleaved(self) -> int:
        """Return the byte stride for an interleaved VBO."""
        return sum(self.vbos) * self.FLOAT_SIZE


class VBOSize:
    """Calculate the byte size of a vertex attribute."""

    FLOAT_SIZE = 4

    @classmethod
    def bytes(cls, components: VBOComponents) -> int:
        return int(components) * cls.FLOAT_SIZE


class VertexLocation(IntEnum):
    """Canonical mesh ABI: position, color, normal, optional UV."""

    POSITION = 0
    COLOR = 1
    NORMAL = 2
    UV = 3


class RibbonVertexLocation(IntEnum):
    """Ribbon shader ABI: position, normal, color, optional UV."""

    POSITION = 0
    NORMAL = 1
    COLOR = 2
    UV = 3


# Compatibility names used by older layout builders.
MeshAttributeIndex = VertexLocation
BondAttributeIndex = VertexLocation
RibbonsAttributeIndex = RibbonVertexLocation


def _uv_attribute(index: int) -> AttributeSpec:
    """Return a tightly packed vec2 UV attribute at *index*."""
    return AttributeSpec(
        name=VertexBufferName.UV,
        index=index,
        size=VBOComponents.VEC2,
        dtype=GLNumeric.FLOAT,
        normalized=GLBoolean.FALSE,
        stride=StrideCalculator.TIGHTLY_PACKED,
        offset=0,
        vbo_type=VBOType.UVS,
    )


def build_shader_layouts() -> dict[ShaderType, LayoutDescriptor]:
    """Build per-shader vertex layouts for :class:`~picogl.renderer.glmesh.GLMesh`.

    ``AttributeSpec.stride`` is the OpenGL byte stride passed to
    ``glVertexAttribPointer``. Separate tightly packed VBOs must use
    :data:`StrideCalculator.TIGHTLY_PACKED` (0), or ``components * 4`` for float32. A
    component count such as ``3`` is not a valid stride and garbles Connolly /
    isosurface geometry.

    :return: Mapping from shader type to its vertex layout descriptor.
    """
    ribbon_layout = LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                RibbonVertexLocation.POSITION,
                name=VertexBufferName.VBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            attribute_spec(
                VertexBufferRole.NBO,
                RibbonVertexLocation.NORMAL,
                name=VertexBufferName.NBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            attribute_spec(
                VertexBufferRole.CBO,
                RibbonVertexLocation.COLOR,
                name=VertexBufferName.CBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            _uv_attribute(RibbonVertexLocation.UV),
        ]
    )

    mesh_layout = LayoutDescriptor(
        attributes=[
            attribute_spec(
                VertexBufferRole.VBO,
                VertexLocation.POSITION,
                name=VertexBufferName.VBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            attribute_spec(
                VertexBufferRole.CBO,
                VertexLocation.COLOR,
                name=VertexBufferName.CBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            attribute_spec(
                VertexBufferRole.NBO,
                VertexLocation.NORMAL,
                name=VertexBufferName.NBO,
                size=VBOComponents.VEC3,
                dtype=GLNumeric.FLOAT,
                stride=StrideCalculator.TIGHTLY_PACKED,
            ),
            _uv_attribute(VertexLocation.UV),
        ]
    )

    return {
        ShaderType.RIBBONS: ribbon_layout,
        ShaderType.ISOSURFACE: mesh_layout,
        ShaderType.TEXTURES: mesh_layout,
    }


SHADER_LAYOUTS = build_shader_layouts()


def get_layout_for_shader_type(shader_type: ShaderType) -> LayoutDescriptor:
    """Return the cached vertex layout associated with *shader_type*.

    :param shader_type: Shader whose attribute layout is requested.
    :return: The corresponding :class:`~picogl.gpu.buffers.attributes.LayoutDescriptor`.
    :raises KeyError: If *shader_type* has no registered layout.
    """
    return SHADER_LAYOUTS[shader_type]
