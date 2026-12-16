"""OpenGL resources and registries reject cross-thread/context access."""

import sys
import threading
from types import SimpleNamespace

import pytest

from picogl.backend.modern.core.vertex.array import object as vao_module
from picogl.errors import GLContextError
from picogl.renderer.glresourceregistry import GLResourceRegistry
from picogl.texture.texture2d import Texture2D


def _uninitialized_resource() -> vao_module.GLResource:
    resource = object.__new__(vao_module.GLResource)
    resource._creation_thread_id = threading.get_ident()
    resource._creation_context = None
    resource._creation_context_identity = None
    return resource


def test_gl_resource_rejects_use_from_another_thread() -> None:
    resource = _uninitialized_resource()
    errors: list[Exception] = []

    def validate_from_worker() -> None:
        try:
            resource.validate_context()
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=validate_from_worker)
    worker.start()
    worker.join()

    assert len(errors) == 1
    assert isinstance(errors[0], GLContextError)
    assert "different thread" in str(errors[0])


def test_gl_resource_rejects_a_different_qt_context(monkeypatch) -> None:
    creation_context = object()
    current_context = object()
    resource = _uninitialized_resource()
    resource._creation_context = creation_context
    resource._creation_context_identity = ("PyQt6", 10)
    monkeypatch.setattr(vao_module, "_qopengl_context_class", lambda: object)
    monkeypatch.setattr(vao_module, "_current_qt_gl_context", lambda: current_context)
    monkeypatch.setitem(
        sys.modules,
        "PyQt6",
        SimpleNamespace(sip=SimpleNamespace(unwrapinstance=lambda context: 20)),
    )
    monkeypatch.setitem(
        sys.modules,
        "PyQt6.QtGui",
        SimpleNamespace(QOpenGLContext=object),
    )

    with pytest.raises(GLContextError, match="different context"):
        resource.validate_context()


def test_vaos_recognize_pyqt_contexts_without_importing_pyqt(monkeypatch) -> None:
    monkeypatch.delitem(sys.modules, "PySide6.QtGui", raising=False)
    fake_qt_gui = SimpleNamespace(QOpenGLContext=object)
    monkeypatch.setitem(sys.modules, "PyQt6.QtGui", fake_qt_gui)

    assert vao_module._qopengl_context_class() is object


def test_qt_context_identity_uses_native_context_pointer(monkeypatch) -> None:
    from picogl.backend.modern.core.shader.context import qt_context_identity

    first_wrapper = object()
    second_wrapper = object()
    monkeypatch.delitem(sys.modules, "PySide6.QtGui", raising=False)
    monkeypatch.setitem(
        sys.modules, "PyQt6.QtGui", SimpleNamespace(QOpenGLContext=object)
    )
    monkeypatch.setitem(
        sys.modules,
        "PyQt6",
        SimpleNamespace(
            sip=SimpleNamespace(
                unwrapinstance=lambda context: {
                    first_wrapper: 100,
                    second_wrapper: 100,
                }[context]
            )
        ),
    )

    assert qt_context_identity(first_wrapper) == qt_context_identity(second_wrapper)


def test_gl_resource_accepts_a_new_wrapper_for_the_same_qt_context(monkeypatch) -> None:
    creation_wrapper = object()
    current_wrapper = object()
    resource = _uninitialized_resource()
    resource._creation_context = creation_wrapper
    resource._creation_context_identity = ("PyQt6", 100)
    monkeypatch.setattr(vao_module, "_qopengl_context_class", lambda: object)
    monkeypatch.setattr(vao_module, "_current_qt_gl_context", lambda: current_wrapper)
    monkeypatch.setitem(
        sys.modules,
        "PyQt6",
        SimpleNamespace(
            sip=SimpleNamespace(
                unwrapinstance=lambda context: {
                    creation_wrapper: 100,
                    current_wrapper: 100,
                }[context]
            )
        ),
    )
    monkeypatch.setitem(
        sys.modules, "PyQt6.QtGui", SimpleNamespace(QOpenGLContext=object)
    )

    resource.validate_context()


def test_registry_rejects_use_from_another_thread() -> None:
    registry = object.__new__(GLResourceRegistry)
    registry._creation_thread_id = threading.get_ident()
    errors: list[Exception] = []

    def validate_from_worker() -> None:
        try:
            registry.validate_context()
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=validate_from_worker)
    worker.start()
    worker.join()

    assert len(errors) == 1
    assert isinstance(errors[0], GLContextError)
    assert "different thread" in str(errors[0])


def test_vao_bind_rejects_an_invalid_context(monkeypatch) -> None:
    vao = object.__new__(vao_module.VertexArrayObject)

    def reject() -> None:
        raise GLContextError("OpenGL resource used from a different context")

    monkeypatch.setattr(vao, "validate_context", reject)

    with pytest.raises(GLContextError, match="creating thread and OpenGL context"):
        vao.bind()


def test_registry_rejects_a_different_qt_context(monkeypatch) -> None:
    creation_context = object()
    registry = object.__new__(GLResourceRegistry)
    registry._creation_thread_id = threading.get_ident()
    registry._creation_context = creation_context
    registry._creation_context_identity = ("PyQt6", 10)
    monkeypatch.setitem(
        sys.modules, "PyQt6.QtGui", SimpleNamespace(QOpenGLContext=object)
    )
    monkeypatch.setitem(
        sys.modules,
        "PyQt6",
        SimpleNamespace(sip=SimpleNamespace(unwrapinstance=lambda context: 20)),
    )
    monkeypatch.setattr(
        "picogl.renderer.glresourceregistry._current_qt_context", lambda: object()
    )

    with pytest.raises(GLContextError, match="different context"):
        registry.validate_context()


def test_registry_claims_context_on_first_use(monkeypatch) -> None:
    current_context = object()
    registry = object.__new__(GLResourceRegistry)
    registry._creation_thread_id = threading.get_ident()
    registry._creation_context = None
    registry._creation_context_identity = None
    monkeypatch.setitem(
        sys.modules, "PyQt6.QtGui", SimpleNamespace(QOpenGLContext=object)
    )
    monkeypatch.setitem(
        sys.modules,
        "PyQt6",
        SimpleNamespace(sip=SimpleNamespace(unwrapinstance=lambda context: 30)),
    )
    monkeypatch.setattr(
        "picogl.renderer.glresourceregistry._current_qt_context",
        lambda: current_context,
    )

    registry.validate_context()

    assert registry._creation_context is current_context
    assert registry._creation_context_identity == ("PyQt6", 30)


def test_texture_rejects_use_from_another_thread() -> None:
    texture = object.__new__(Texture2D)
    texture._owner_thread_id = threading.get_ident()
    errors: list[Exception] = []

    def validate_from_worker() -> None:
        try:
            texture.validate_thread()
        except Exception as error:
            errors.append(error)

    worker = threading.Thread(target=validate_from_worker)
    worker.start()
    worker.join()

    assert len(errors) == 1
    assert isinstance(errors[0], GLContextError)
    assert "different thread" in str(errors[0])
