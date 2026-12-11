"""
gl Backend Interface.

This module provides an interface for a gl backend implementation, which
offers functionalities for managing OpenGL state, draw meshes, managing
materials, handling client-side arrays, and interacting with texture.
"""

from abc import ABC, abstractmethod

from picogl.backend.geometry.factory import (
    GLBindingStrategy,
    LegacyBinding,
    ModernBinding,
)
from picogl.backend.legacy.core.pipeline import (
    GLLegacyPipeline,
    LegacyPipeline,
    LegacyPipelineProtocol,
)

__all__ = [
    "AbstractGLBackend",
    "GLBindingStrategy",
    "GLLegacyPipeline",
    "LegacyBinding",
    "LegacyPipeline",
    "LegacyPipelineProtocol",
    "ModernBinding",
]


class AbstractGLBackend(ABC):
    """
    ALL rendering must go through this interface.
    """

    @abstractmethod
    def set_blend(self, enabled: bool): ...

    @abstractmethod
    def set_depth_test(self, enabled: bool): ...

    @abstractmethod
    def set_depth_write(self, enabled: bool): ...

    @abstractmethod
    def set_cull_face(self, enabled: bool): ...

    @abstractmethod
    def set_line_width(self, width: float): ...

    @abstractmethod
    def set_polygon_mode(self, *args): ...

    @abstractmethod
    def set_lighting(self, enabled: bool): ...

    @abstractmethod
    def set_uniform_color(self, color: tuple, alpha: float): ...

    @abstractmethod
    def draw_elements(self, mode: int, indices): ...
