"""Tests for split legacy and shader pipelines."""

import unittest
from unittest.mock import MagicMock, patch

from picogl.backend.geometry.factory import LegacyBinding
from picogl.backend.gl.backend import GLBackend
from picogl.backend.legacy.core.pipeline import GLLegacyPipeline, LegacyPipeline
from picogl.backend.modern.core.pipeline import ShaderPipeline


class TestShaderPipeline(unittest.TestCase):
    def test_bind_calls_program_bind(self):
        program = MagicMock()
        pipeline = ShaderPipeline(program)

        pipeline.bind()

        program.bind.assert_called_once()

    def test_bind_is_idempotent_until_unbind(self):
        program = MagicMock()
        pipeline = ShaderPipeline(program)

        pipeline.bind()
        pipeline.bind()

        program.bind.assert_called_once()

    def test_unbind_calls_gl_use_program_zero(self):
        with patch(
            "picogl.backend.modern.core.pipeline.shader_pipeline.gl_use_program"
        ) as use:
            pipeline = ShaderPipeline(MagicMock())
            pipeline.bind()
            pipeline.unbind()

        use.assert_called_once_with(0)

    def test_unbind_without_bind_is_no_op(self):
        with patch(
            "picogl.backend.modern.core.pipeline.shader_pipeline.gl_use_program"
        ) as use:
            ShaderPipeline(MagicMock()).unbind()

        use.assert_not_called()

    def test_set_uniforms_ensures_bound(self):
        program = MagicMock()
        pipeline = ShaderPipeline(program)

        pipeline.set_uniforms({"uMVP": object()})

        program.bind.assert_called_once()

    def test_set_uniforms_delegates_to_program(self):
        program = MagicMock()
        pipeline = ShaderPipeline(program)

        pipeline.set_uniforms({"uMVP": object(), "uAlpha": 0.5})

        self.assertEqual(program.uniform.call_count, 2)

    def test_bind_without_program_raises(self):
        with self.assertRaises(RuntimeError):
            ShaderPipeline().bind()


class TestGLBackendPipelines(unittest.TestCase):
    def test_legacy_is_legacy_pipeline_instance(self):
        backend = GLBackend(binding=LegacyBinding())
        self.assertIsInstance(backend.legacy, GLLegacyPipeline)
        self.assertIsInstance(backend.legacy, LegacyPipeline)

    def test_shader_pipeline_defaults_empty(self):
        backend = GLBackend(binding=LegacyBinding())
        self.assertIsInstance(backend.shader, ShaderPipeline)
        self.assertIsNone(backend.shader.program)

    def test_create_shader_pipeline_sets_backend_shader(self):
        backend = GLBackend(binding=LegacyBinding())
        program = MagicMock()
        pipeline = backend.create_shader_pipeline(program)

        self.assertIs(backend.shader, pipeline)
        self.assertIs(pipeline.program, program)

    def test_legacy_and_shader_pipelines_are_distinct(self):
        backend = GLBackend(binding=LegacyBinding())
        self.assertIsNotNone(backend.legacy)
        self.assertIsNotNone(backend.shader)
        self.assertIsNot(backend.legacy, backend.shader)


if __name__ == "__main__":
    unittest.main()
