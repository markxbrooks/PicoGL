"""Resources survive Qt recreating a widget's OpenGL context.

Qt makes a new context for a ``QOpenGLWidget`` when it is first shown or
reparented, then calls ``initializeGL`` again. New VAOs must bind in it, and
caches built in the old context must be dropped and rebuilt rather than
rejected forever.
"""

import sys
import threading
from types import SimpleNamespace

import pytest

from picogl.backend.modern.core.vertex.array import object as vao_module
from picogl.errors import GLContextError
from picogl.renderer.glresourceregistry import GLResourceRegistry
from picogl.shaders import manager as manager_module
from picogl.shaders.manager import ShaderManager
from picogl.shaders.type import ShaderType


@pytest.fixture
def one_context(monkeypatch):
    """A single current context, with GL calls recorded instead of made."""
    context = object()
    bound: list[int] = []
    monkeypatch.setattr(vao_module, "_qopengl_context_class", lambda: object)
    monkeypatch.setattr(vao_module, "_current_qt_gl_context", lambda: context)
    monkeypatch.setattr(
        "picogl.backend.modern.core.shader.context.qt_context_identity",
        lambda ctx: None if ctx is None else ("PySide6", id(ctx)),
    )
    monkeypatch.setattr(vao_module, "gl_gen_vertex_arrays", lambda: 7)
    monkeypatch.setattr(vao_module, "gl_gen_safe", lambda handle: handle)
    monkeypatch.setattr(vao_module, "gl_bind_vertex_array", bound.append)
    # A generated name is not a vertex array until it is first bound.
    monkeypatch.setattr(vao_module, "gl_is_vertex_array", lambda handle: False)
    return bound


def test_a_new_vao_records_its_thread_and_context(one_context) -> None:
    vao = vao_module.VertexArrayObject()

    assert vao._creation_thread_id == threading.get_ident()
    assert vao._creation_context_identity is not None
    vao.validate_context()


def test_a_new_vao_binds_before_gl_knows_it_as_a_vertex_array(one_context) -> None:
    vao = vao_module.VertexArrayObject()

    assert one_context == [7]
    vao.bind()
    assert one_context == [7, 7]


def test_binding_a_vao_without_a_handle_is_refused(one_context) -> None:
    vao = vao_module.VertexArrayObject()
    vao.handle = None

    with pytest.raises(GLContextError, match="without a handle"):
        vao.bind()


# --- Shader programs --------------------------------------------------------------

class _Program:
    def __init__(self, name: str) -> None:
        self.shader_name = name
        self.program = 1
        self.released = False

    def release(self) -> None:
        self.released = True


@pytest.fixture
def manager(monkeypatch):
    """A shader manager that 'compiles' by recording, in a switchable context."""
    current = {"identity": ("PySide6", 1)}
    compiled: list[ShaderType] = []
    monkeypatch.setattr(manager_module, "gl_context_available", lambda: True)
    monkeypatch.setattr(manager_module, "current_qt_context", lambda: object())
    monkeypatch.setattr(
        manager_module, "qt_context_identity", lambda ctx: current["identity"]
    )
    shaders = ShaderManager()

    def load_shader(shader_type, shader_number) -> None:
        compiled.append(shader_type)
        shaders.shaders[shader_type] = _Program(shader_type.value)

    def use_shader_program(program) -> None:
        shaders.current_shader = program

    monkeypatch.setattr(shaders, "load_shader", load_shader)
    monkeypatch.setattr(shaders, "use_shader_program", use_shader_program)
    return shaders, current, compiled


def test_shaders_compile_once_per_context(manager) -> None:
    shaders, _current, compiled = manager

    shaders.initialize_shaders(shader_dir="glsl")
    shaders.initialize_shaders(shader_dir="glsl")

    assert compiled == list(ShaderType)
    assert shaders._context_identity == ("PySide6", 1)


def test_a_new_context_recompiles_without_deleting_the_old_programs(manager) -> None:
    shaders, current, compiled = manager
    shaders.initialize_shaders(shader_dir="glsl")
    old = dict(shaders.shaders)

    current["identity"] = ("PySide6", 2)
    shaders.initialize_shaders(shader_dir="glsl")

    assert compiled == list(ShaderType) * 2
    assert all(shaders.shaders[t] is not old[t] for t in ShaderType)
    # Their context is gone; glDeleteProgram from the new one could hit
    # an unrelated program with the same id.
    assert not any(program.released for program in old.values())
    assert shaders._context_identity == ("PySide6", 2)
    assert shaders.current_shader is shaders.shaders[shaders.default_shader_type]


# --- The resource registry ----------------------------------------------------------

def test_the_registry_forgets_old_resources_and_claims_the_new_context(monkeypatch) -> None:
    first, second = object(), object()
    current = {"context": first}
    # The registry checks Qt contexts only once a Qt GUI module is loaded.
    if "PySide6.QtGui" not in sys.modules:
        monkeypatch.setitem(
            sys.modules, "PySide6.QtGui", SimpleNamespace(QOpenGLContext=object)
        )
    monkeypatch.setattr(
        "picogl.renderer.glresourceregistry._current_qt_context",
        lambda: current["context"],
    )
    monkeypatch.setattr(
        "picogl.backend.modern.core.shader.context.qt_context_identity",
        lambda ctx: None if ctx is None else ("PySide6", id(ctx)),
    )
    registry = GLResourceRegistry()
    registry._cache["meshes"] = ["old mesh"]
    registry.textures["face"] = 3

    current["context"] = second
    with pytest.raises(GLContextError, match="different context"):
        registry.validate_context()

    registry.adopt_current_context()

    registry.validate_context()
    assert registry.get_or_create("meshes", lambda: ["new mesh"]) == ["new mesh"]
    assert registry.textures == {}
    assert registry.context is second
