"""
Shader
"""

from picogl.utils.strenum import StrEnum


class ShaderUniformName(StrEnum):
    """Symbolic names for GLSL shader uniform variables."""

    # --- Matrices
    USE_HIGHLIGHT = "useHighlight"
    PROJECTION = "projection"
    VIEW = "view"
    MVP = "mvp"
    MODEL = "model"

    # --- Atom scaling / impostors
    ZOOM_SCALE = "zoom_scale"
    ATOM_RADIUS = "uAtomRadius"
    VIEWPORT_HEIGHT = "uViewportHeight"

    # --- Lighting
    LIGHT_DIR = "uLightDir"
    PROJECTION_INVERSE = "projectionInverse"

    # --- Fog
    FOG_DENSITY = "fogDensity"
    FOG_NEAR = "fogNear"
    FOG_FAR = "fogFar"

    TEXTURE = "uTexture"
    UALPHA = "uAlpha"
    AMBIENT_STRENGTH = "ambientStrength"

    # --- Rendering controls
    ZOOM = "zoom"
    # Picked atom overlay (atoms fragment): solid white, no lighting
    PICKED_PASS = "uPickedPass"
    ENABLE_BLENDING = "enable_blending"
    ALPHA = "alpha"

    # --- Material controls
    MATERIAL_SHININESS = "material_shininess"
    MATERIAL_COLOR = "material_color"
    MATERIAL_TEXTURE = "material_texture"
    MATERIAL_SPECULAR = "material_specular"
    MATERIAL_DIFFUSE = "material_diffuse"
    MATERIAL_AMBIENT = "material_ambient"


class LegacyShaderUniformName(StrEnum):
    """Legacy shader uniform names kept for compatibility."""

    MVP_MATRIX = "mvp_matrix"
    COLOR_ARRAY = "color_array"
