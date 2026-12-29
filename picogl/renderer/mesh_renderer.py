"""A renderer that owns one GPU mesh.

:class:`MeshRenderer` sits between :class:`~picogl.renderer.base.RendererBase`
and renderers that draw a single :class:`~picogl.renderer.meshdata.MeshData`:
unit cells, axes gizmos, isosurfaces and the like. It owns the GPU side of that
mesh — upload, draw, context renewal and release — and nothing else.

Geometry generation stays with the subclass. A renderer builds its
:attr:`MeshRenderer.mesh_data` however its domain requires, then calls
:meth:`MeshRenderer.upload_mesh` to put it on the GPU.

Draw behaviour varies more than ownership does: a unit cell draws lines, a
surface indexed triangles, a bond renderer may instance. :meth:`render_mesh` is
therefore the one method expected to be overridden; the rest is shared.
"""

from typing import Optional, Protocol, runtime_checkable

from picogl.backend.gl.enums import GLDrawMode
from picogl.renderer.base import RendererBase
from picogl.renderer.meshdata import MeshData


@runtime_checkable
class GLMeshLike(Protocol):
    """The part of a GPU mesh a renderer needs.

    Both :class:`~picogl.renderer.glmesh.GLMesh` and
    :class:`~picogl.renderer.legacy_glmesh.LegacyGLMesh` satisfy this. The
    protocol exists so this module depends on neither: a modern renderer and a
    legacy one hold different mesh classes but the same lifecycle.
    """

    def upload(self) -> None:
        """Send the mesh's arrays to the GPU."""
        ...

    def draw(self, mode: GLDrawMode | None = None) -> None:
        """Issue the draw call."""
        ...

    def delete(self) -> None:
        """Free the mesh's GPU resources."""
        ...


class MeshRenderer(RendererBase):
    """Base for renderers that own a single GPU mesh.

    :ivar mesh_data: The CPU geometry, set by the subclass before upload
    :ivar gl_mesh: The uploaded mesh, or ``None`` before upload and after
        release
    :ivar gpu_ready: Whether :attr:`gl_mesh` is usable. Readiness is named once
        here because subclasses had been splitting it between ``gpu_ready`` and
        ``_initialized``, which meant the same thing in two vocabularies.
    """

    #: Label this renderer's meshes are registered under, for leak reporting.
    #: Subclasses that want their meshes distinguishable override it.
    mesh_registry_label: Optional[str] = None

    def __init__(self, parent=None):
        """Initialize a renderer with no mesh yet.

        :param parent: Owner passed through to :class:`RendererBase`
        """
        super().__init__(parent)
        self.mesh_data: Optional[MeshData] = None
        self.gl_mesh: Optional[GLMeshLike] = None
        self.gpu_ready: bool = False

    # ------------------------------------------------------------------ #
    # OWNERSHIP
    # ------------------------------------------------------------------ #

    @property
    def has_mesh(self) -> bool:
        """Whether a mesh is uploaded and usable.

        :return: ``True`` when :attr:`gl_mesh` exists and upload succeeded
        """
        return self.gl_mesh is not None and self.gpu_ready

    @property
    def vertex_count(self) -> int:
        """Number of vertices in the CPU geometry.

        :return: Vertex count, or 0 when no geometry is set
        """
        if self.mesh_data is None:
            return 0
        return int(self.mesh_data.vertex_count)

    def set_mesh(self, gl_mesh: GLMeshLike) -> None:
        """Adopt an already-built GPU mesh.

        For renderers that obtain a mesh from elsewhere rather than uploading
        their own. Any mesh already held is released first, so adopting one
        cannot strand the previous mesh's buffers.

        :param gl_mesh: The mesh to take ownership of
        """
        if self.gl_mesh is not None and self.gl_mesh is not gl_mesh:
            self.release_mesh()
        self.gl_mesh = gl_mesh
        self.gpu_ready = True

    # ------------------------------------------------------------------ #
    # UPLOAD
    # ------------------------------------------------------------------ #

    def _create_gl_mesh(self, mesh_data: MeshData) -> GLMeshLike:
        """Build the GPU mesh for this renderer's backend.

        The default is a modern :class:`~picogl.renderer.glmesh.GLMesh`. A
        legacy renderer overrides this to return a
        :class:`~picogl.renderer.legacy_glmesh.LegacyGLMesh`.

        Imported here rather than at module scope so a legacy-only renderer
        does not pull in the modern mesh stack.

        :param mesh_data: Geometry to upload
        :return: The GPU mesh
        """
        from picogl.renderer.glmesh import GLMesh

        if self.mesh_registry_label is None:
            return GLMesh.from_mesh_data(mesh=mesh_data)
        return GLMesh.from_mesh_data(
            mesh=mesh_data,
            registry_label=self.mesh_registry_label,
        )

    def upload_mesh(self) -> bool:
        """Put :attr:`mesh_data` on the GPU.

        The CPU geometry is left alone whatever happens, so a caller whose
        upload failed — a lost context, a driver refusing the allocation — can
        retry without rebuilding it.

        :return: ``True`` when a mesh is ready to draw
        """
        if self.mesh_data is None:
            return False

        try:
            self.gl_mesh = self._create_gl_mesh(self.mesh_data)
        except Exception:
            self.gl_mesh = None
            self.gpu_ready = False
            raise

        self.gpu_ready = True
        return True

    # ------------------------------------------------------------------ #
    # DRAWING
    # ------------------------------------------------------------------ #

    def render_mesh(self, mode: GLDrawMode | None = None) -> None:
        """Upload-if-needed and draw the mesh.

        Override this where drawing is not one call: instanced geometry,
        several meshes, or a pass that binds its own state between uploads.

        :param mode: Primitive mode; the mesh's own default when ``None``
        """
        if self.gl_mesh is None:
            return
        self.gl_mesh.upload()
        self.gl_mesh.draw(mode=mode)

    # ------------------------------------------------------------------ #
    # LIFECYCLE
    # ------------------------------------------------------------------ #

    def renew_gl_mesh(self) -> None:
        """Forget the mesh after its OpenGL context has gone.

        No GL call is made on the old mesh: its context took the vertex array
        with it, and deleting that id in the new context could delete something
        else. The CPU geometry is kept, so :meth:`upload_mesh` rebuilds the
        mesh in the current context.
        """
        self.gl_mesh = None
        self.gpu_ready = False

    def release_mesh(self) -> None:
        """Free the GPU mesh, keeping the CPU geometry.

        Safe to call with no mesh held.
        """
        if self.gl_mesh is not None:
            self.gl_mesh.delete()
        self.gl_mesh = None
        self.gpu_ready = False

    def cleanup(self) -> None:
        """Free the GPU mesh and drop the CPU geometry with it."""
        self.release_mesh()
        self.mesh_data = None
