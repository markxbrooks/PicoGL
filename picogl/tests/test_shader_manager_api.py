"""ShaderManager selective load, uniforms, and dual MVP upload."""

from __future__ import annotations

import importlib
import warnings
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from picogl.backend.modern.core.uniform.mvp import upload_mvp_uniforms
from picogl.shaders.manager import ShaderManager
from picogl.shaders.type import ShaderType
from picogl.shaders.uniform_names import LegacyShaderUniformName, ShaderUniformName


def test_legacy_shader_loader_emits_migration_warning() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", DeprecationWarning)
        module = importlib.reload(importlib.import_module("picogl.shaders.loader"))

    assert module.ShaderLoader is ShaderManager
    assert any(
        issubclass(warning.category, DeprecationWarning)
        and "ShaderManager" in str(warning.message)
        for warning in caught
    )


def test_upload_mvp_uniforms_tries_modern_then_legacy() -> None:
    calls: list[tuple[int, object]] = []

    def fake_loc(program: int, name: str) -> int:
        mapping = {
            ShaderUniformName.MVP.value: 3,
            LegacyShaderUniformName.MVP_MATRIX.value: 7,
        }
        return mapping.get(str(name), -1)

    def fake_uniform(loc, count, transpose, pointer):
        calls.append((loc, pointer))

    mvp = np.eye(4, dtype=np.float32)
    with (
        patch(
            "picogl.backend.modern.core.uniform.mvp.gl_get_uniform_location",
            side_effect=fake_loc,
        ),
        patch(
            "picogl.backend.modern.core.uniform.mvp.gl_uniform_matrix_4fv",
            side_effect=fake_uniform,
        ),
    ):
        uploaded = upload_mvp_uniforms(42, mvp)

    assert uploaded == [
        ShaderUniformName.MVP.value,
        LegacyShaderUniformName.MVP_MATRIX.value,
    ]
    assert [c[0] for c in calls] == [3, 7]


def test_upload_mvp_uniforms_skips_missing_locations() -> None:
    def fake_loc(program: int, name: str) -> int:
        if str(name) == LegacyShaderUniformName.MVP_MATRIX.value:
            return 11
        return -1

    with (
        patch(
            "picogl.backend.modern.core.uniform.mvp.gl_get_uniform_location",
            side_effect=fake_loc,
        ),
        patch(
            "picogl.backend.modern.core.uniform.mvp.gl_uniform_matrix_4fv"
        ) as upload,
    ):
        uploaded = upload_mvp_uniforms(1, np.eye(4, dtype=np.float32))

    assert uploaded == [LegacyShaderUniformName.MVP_MATRIX.value]
    assert upload.call_count == 1


def test_shader_manager_load_compiles_one_type(tmp_path) -> None:
    manager = ShaderManager(shader_directory=str(tmp_path))
    program = MagicMock(name="program")

    with (
        patch(
            "picogl.shaders.manager.gl_context_available", return_value=True
        ),
        patch(
            "picogl.shaders.manager.load_fragment_and_vertex_for_shader_type",
            return_value=("v", "f"),
        ) as load_src,
        patch(
            "picogl.shaders.manager.compile_shaders", return_value=program
        ) as compile_shaders,
    ):
        result = manager.load(ShaderType.ATOMS)

    assert result is program
    assert manager.get(ShaderType.ATOMS) is program
    assert manager.has(ShaderType.ATOMS)
    assert not manager.has(ShaderType.BONDS)
    load_src.assert_called_once_with(ShaderType.ATOMS.value, str(tmp_path))
    compile_shaders.assert_called_once_with("v", "f", shader_name=ShaderType.ATOMS.value)


def test_shader_manager_load_returns_none_without_gl_context(tmp_path) -> None:
    manager = ShaderManager(shader_directory=str(tmp_path))
    with patch(
        "picogl.shaders.manager.gl_context_available", return_value=False
    ):
        assert manager.load(ShaderType.ATOMS) is None
    assert not manager.has(ShaderType.ATOMS)


def test_shader_manager_set_uniform_value_uses_program_uniform() -> None:
    manager = ShaderManager()
    program = MagicMock()
    manager.current_shader = program
    manager.set_uniform_value("color", [1.0, 0.0, 0.0])
    program.uniform.assert_called_once_with("color", [1.0, 0.0, 0.0])


def test_shader_manager_set_uniform_value_requires_current() -> None:
    manager = ShaderManager()
    with pytest.raises(RuntimeError, match="No current shader"):
        manager.set_uniform_value("color", [1.0, 0.0, 0.0])


def test_adapter_hooks_on_bind_and_catalog_reset() -> None:
    calls: list[str] = []

    class _Adapter:
        def on_catalog_reset(self, manager):
            calls.append("reset")

        def on_program_bound(self, manager, program, *, previous_program_id):
            calls.append(f"bound:{previous_program_id}:{program.program}")

        def on_shader_replaced(self, manager, shader_type, old_program_id):
            calls.append(f"replaced:{old_program_id}")

    manager = ShaderManager(adapter=_Adapter())
    program = MagicMock()
    program.program = 3
    program.bind = MagicMock()
    manager.bind(program)
    assert calls == ["bound:None:3"]
    manager.release_shaders()
    assert "reset" in calls


def test_deprecated_shader_registry_delegates_to_manager(tmp_path) -> None:
    from picogl.shaders.registry import ShaderRegistry

    program = MagicMock()
    with (
        pytest.warns(DeprecationWarning, match="ShaderRegistry is deprecated"),
        patch.object(ShaderManager, "load", return_value=program) as load,
        patch.object(ShaderManager, "get", return_value=program) as get,
    ):
        registry = ShaderRegistry(shader_directory=tmp_path)
        assert registry.load_and_add(ShaderType.ATOMS) is program
        assert registry.get(ShaderType.ATOMS) is program
    load.assert_called_once_with(ShaderType.ATOMS)
    get.assert_called_once_with(ShaderType.ATOMS)
