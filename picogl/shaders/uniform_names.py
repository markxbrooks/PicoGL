"""Standard shader uniform name strings."""

from __future__ import annotations

from enum import Enum


class ShaderUniformName(str, Enum):
    """Modern shader uniform names."""

    MVP = "mvp"
    MODEL = "model"
    VIEW = "view"
    PROJECTION = "projection"
    ZOOM_SCALE = "zoom_scale"


class LegacyShaderUniformName(str, Enum):
    """Legacy / educational shader uniform names."""

    MVP_MATRIX = "mvp_matrix"
    MODEL_MATRIX = "model_matrix"
    VIEW_MATRIX = "view_matrix"
    PROJECTION_MATRIX = "projection_matrix"
