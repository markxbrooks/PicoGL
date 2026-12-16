"""
World Sheet Widget
"""
import os

import numpy as np

from picogl.backend.gl.api import gl_bound_vertex_attrib_arrays
from picogl.backend.gl.api import (
    gl_bind_buffer,
    gl_buffer_data,
    gl_draw_arrays,
    gl_generate_buffers,
    gl_vertex_attrib_pointer,
)
from picogl.backend.gl.enums import GLBufferTarget, GLDrawMode, GLNumeric, GLUsageHint
from picogl import ShaderProgram
from picogl.backend.modern.renderers.mesh import ShaderMeshRenderer
from picogl.boolean import GLBoolean
from picogl.shaders.uniform_names import LegacyShaderUniformName

class WorldSheet(ShaderMeshRenderer):
    """World Sheer Viewer"""

    def __init__(self, base_dir: str, size: int = 10):
        """constructor"""
        super().__init__()
        self.line_buffer = None
        self.base_dir = base_dir
        self.size = size


    @property
    def shader_dir(self) -> str:
        return "glsl/utils/worldsheet"

    def load_shader(self):
        """load shaders"""
        self.shader = ShaderProgram(
            self.compose_shader_file_name("vertex"),
            self.compose_shader_file_name("fragment"),
            glsl_dir=self.base_dir,
        )
        loc = self.shader.get_uniform_location(LegacyShaderUniformName.MVP_MATRIX)
        if loc == -1:
            raise RuntimeError("MVP uniform not found in shader")

    def compose_shader_file_name(self, file_name: str) -> str:
        return os.path.join(self.shader_dir, f"{file_name}.glsl")

    def load_object(self):
        """load object"""
        lines = []
        for i in range(-self.size, self.size + 1):
            fi = float(i)
            lines.extend([-self.size, 0.0, fi, self.size, 0.0, fi])
            lines.extend([fi, 0.0, -self.size, fi, 0.0, self.size])
        self.lines = np.array(lines, dtype=np.float32)

        self.line_buffer = gl_generate_buffers(1)
        gl_bind_buffer(GLBufferTarget.ARRAY, self.line_buffer)
        gl_buffer_data(
            GLBufferTarget.ARRAY, self.lines.nbytes, self.lines, GLUsageHint.STATIC_DRAW
        )

    def load_texture(self):
        """load texture"""
        self.texture = None  # no texture for grid

    def render(self, mvp_matrix, view_matrix, projection_matrix):
        self.shader.begin()
        self.shader.set_mvp(mvp_matrix)

        with gl_bound_vertex_attrib_arrays([0]):
            gl_bind_buffer(GLBufferTarget.ARRAY, self.line_buffer)
            gl_vertex_attrib_pointer(0, 3, GLNumeric.FLOAT, GLBoolean.FALSE, 0, None)
            gl_draw_arrays(GLDrawMode.LINES, 0, len(self.lines) // 3)
        self.shader.end()

    def run(self):
        raise NotImplementedError("Needs to be implemented")


if __name__ == "__main__":
    window = WorldSheet(base_dir=".")
    window.run()
