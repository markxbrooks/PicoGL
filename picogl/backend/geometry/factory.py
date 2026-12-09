"""Binding strategies that upload CPU meshes to GPU representations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from picogl.backend.geometry.legacy_mesh import LegacyMesh
from picogl.backend.geometry.mesh import GPUMesh
from picogl.backend.geometry.modern_mesh import ModernMesh

if TYPE_CHECKING:
    from picogl.renderer.meshdata import MeshData


class GLBindingStrategy(ABC):
    """Upload CPU mesh data to a reusable :class:`GPUMesh`."""

    @abstractmethod
    def upload(self, mesh: "MeshData") -> GPUMesh:
        """Create a :class:`GPUMesh` from CPU mesh data."""


class LegacyBinding(GLBindingStrategy):
    """Upload ``MeshData`` to a client-state :class:`LegacyMesh`."""

    def upload(self, mesh: "MeshData") -> GPUMesh:
        return LegacyMesh(mesh)


class ModernBinding(GLBindingStrategy):
    """Upload ``MeshData`` to a VAO-backed :class:`ModernMesh`."""

    def upload(self, mesh: "MeshData") -> GPUMesh:
        from picogl.renderer.glmesh import GLMesh

        gl_mesh = GLMesh.from_mesh_data(mesh)
        gl_mesh.upload()
        return ModernMesh(gl_mesh=gl_mesh)

    def upload_gpu_object(self, mesh: Any) -> GPUMesh:
        """Wrap an object that already has ``vao`` / ``ebo`` / ``index_count``."""
        try:
            vao = mesh.vao
        except AttributeError:
            vao = None
        if vao is not None:
            return ModernMesh(vao=vao, index_count=int(mesh.index_count))
        try:
            ebo = mesh.ebo
        except AttributeError:
            ebo = None
        if ebo is not None:
            return ModernMesh(vao=mesh, index_count=int(mesh.index_count))
        return self.upload(mesh)
