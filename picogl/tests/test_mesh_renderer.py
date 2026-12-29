"""A renderer owns its GPU mesh, and only that.

:class:`~picogl.renderer.mesh_renderer.MeshRenderer` is exercised against a
recording stand-in rather than a real mesh, so these run with no OpenGL
context: what is under test is the ownership lifecycle, not the driver.
"""

import numpy as np
import pytest

from picogl.backend.gl.enums import GLDrawMode
from picogl.renderer.mesh_renderer import GLMeshLike, MeshRenderer
from picogl.renderer.meshdata import MeshData


class RecordingMesh:
    """A GPU mesh that records calls instead of making them."""

    def __init__(self) -> None:
        self.uploads = 0
        self.draws: list[GLDrawMode | None] = []
        self.deletes = 0

    def upload(self) -> None:
        self.uploads += 1

    def draw(self, mode: GLDrawMode | None = None) -> None:
        self.draws.append(mode)

    def delete(self) -> None:
        self.deletes += 1


class Renderer(MeshRenderer):
    """A MeshRenderer whose uploads hand back a RecordingMesh."""

    mesh_registry_label = "TestMesh"

    def __init__(self) -> None:
        super().__init__()
        self.created: list[RecordingMesh] = []

    def _create_gl_mesh(self, mesh_data: MeshData) -> GLMeshLike:
        mesh = RecordingMesh()
        self.created.append(mesh)
        return mesh


@pytest.fixture
def geometry() -> MeshData:
    """Eight vertices wired as twelve lines, like a unit cell."""
    corners = np.ones((8, 3), dtype=np.float32)
    return MeshData(
        vertices=corners,
        colors=corners,
        indices=np.arange(24, dtype=np.uint32) % 8,
    )


class TestItStartsWithNothing:
    def test_a_new_renderer_holds_no_mesh(self) -> None:
        renderer = Renderer()

        assert renderer.mesh_data is None
        assert renderer.gl_mesh is None
        assert renderer.gpu_ready is False
        assert renderer.has_mesh is False
        assert renderer.vertex_count == 0

    def test_uploading_without_geometry_reports_failure(self) -> None:
        renderer = Renderer()

        assert renderer.upload_mesh() is False
        assert renderer.has_mesh is False
        assert renderer.created == []

    def test_drawing_without_a_mesh_does_nothing(self) -> None:
        """Not an error: a renderer may be asked to draw before its first upload."""
        Renderer().render_mesh()


class TestUpload:
    def test_upload_builds_a_mesh_from_the_geometry(self, geometry: MeshData) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry

        assert renderer.upload_mesh() is True
        assert renderer.has_mesh is True
        assert renderer.vertex_count == 8
        assert len(renderer.created) == 1

    def test_a_failed_upload_keeps_the_geometry_for_a_retry(
        self, geometry: MeshData
    ) -> None:
        """A lost context must not cost the CPU geometry."""

        class Failing(Renderer):
            def _create_gl_mesh(self, mesh_data: MeshData) -> GLMeshLike:
                raise RuntimeError("no context")

        renderer = Failing()
        renderer.mesh_data = geometry

        with pytest.raises(RuntimeError):
            renderer.upload_mesh()

        assert renderer.mesh_data is geometry
        assert renderer.gl_mesh is None
        assert renderer.gpu_ready is False


class TestDrawing:
    def test_render_mesh_uploads_then_draws(self, geometry: MeshData) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()

        renderer.render_mesh(mode=GLDrawMode.LINES)

        mesh = renderer.created[0]
        assert mesh.uploads == 1
        assert mesh.draws == [GLDrawMode.LINES]

    def test_the_mesh_chooses_the_mode_when_none_is_given(
        self, geometry: MeshData
    ) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()

        renderer.render_mesh()

        assert renderer.created[0].draws == [None]

    def test_a_subclass_can_replace_drawing_entirely(
        self, geometry: MeshData
    ) -> None:
        """Instanced or multi-mesh renderers override render_mesh, not the rest."""

        class Instanced(Renderer):
            def render_mesh(self, mode: GLDrawMode | None = None) -> None:
                self.instanced = True

        renderer = Instanced()
        renderer.mesh_data = geometry
        renderer.upload_mesh()
        renderer.render_mesh()

        assert renderer.instanced is True
        assert renderer.created[0].draws == []


class TestLifecycle:
    def test_release_frees_the_mesh_and_keeps_the_geometry(
        self, geometry: MeshData
    ) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()

        renderer.release_mesh()

        assert renderer.created[0].deletes == 1
        assert renderer.gl_mesh is None
        assert renderer.gpu_ready is False
        assert renderer.mesh_data is geometry

    def test_release_is_safe_with_no_mesh(self) -> None:
        Renderer().release_mesh()

    def test_renewal_forgets_the_mesh_without_touching_gl(
        self, geometry: MeshData
    ) -> None:
        """The old context took the vertex array; deleting that id could hit another."""
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()
        mesh = renderer.created[0]

        renderer.renew_gl_mesh()

        assert mesh.deletes == 0
        assert renderer.gl_mesh is None
        assert renderer.gpu_ready is False
        assert renderer.mesh_data is geometry

    def test_a_renewed_renderer_uploads_again(self, geometry: MeshData) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()
        renderer.renew_gl_mesh()

        assert renderer.upload_mesh() is True
        assert len(renderer.created) == 2
        assert renderer.has_mesh is True

    def test_cleanup_drops_the_geometry_too(self, geometry: MeshData) -> None:
        renderer = Renderer()
        renderer.mesh_data = geometry
        renderer.upload_mesh()

        renderer.cleanup()

        assert renderer.created[0].deletes == 1
        assert renderer.mesh_data is None
        assert renderer.has_mesh is False


class TestAdoptingAMesh:
    def test_set_mesh_takes_ownership(self) -> None:
        renderer = Renderer()
        mesh = RecordingMesh()

        renderer.set_mesh(mesh)

        assert renderer.gl_mesh is mesh
        assert renderer.has_mesh is True

    def test_adopting_a_second_mesh_releases_the_first(self) -> None:
        """Otherwise the replaced mesh's buffers are stranded."""
        renderer = Renderer()
        first, second = RecordingMesh(), RecordingMesh()

        renderer.set_mesh(first)
        renderer.set_mesh(second)

        assert first.deletes == 1
        assert second.deletes == 0
        assert renderer.gl_mesh is second

    def test_re_adopting_the_same_mesh_does_not_delete_it(self) -> None:
        renderer = Renderer()
        mesh = RecordingMesh()

        renderer.set_mesh(mesh)
        renderer.set_mesh(mesh)

        assert mesh.deletes == 0
        assert renderer.gl_mesh is mesh


class TestTheProtocol:
    def test_the_real_mesh_classes_satisfy_it(self) -> None:
        """The base must work with either backend's mesh without importing it."""
        from picogl.renderer.glmesh import GLMesh
        from picogl.renderer.legacy_glmesh import LegacyGLMesh

        assert issubclass(GLMesh, GLMeshLike)
        assert issubclass(LegacyGLMesh, GLMeshLike)

    def test_the_default_factory_builds_a_modern_mesh(self) -> None:
        """Unoverridden, _create_gl_mesh reaches for GLMesh."""
        import inspect

        source = inspect.getsource(MeshRenderer._create_gl_mesh)
        assert "GLMesh.from_mesh_data" in source
