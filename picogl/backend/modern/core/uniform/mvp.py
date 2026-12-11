"""
This module provides utilities for setting the Model-View-Projection (MVP)
matrix uniforms in a given shader program. It includes functions that
abstract the process of locating and updating uniform variables for shaders
that utilize MVP matrices.

This module primarily leverages OpenGL utilities and matrix libraries such as
numpy and pyglm to interact with shaders.

Functions:
- set_mvp_uniform: Sets the MVP matrix uniform in a given shader program.
- shader_uniform_set_mvp: Assigns modern (``mvp``) and legacy (``mvp_matrix``)
  uniforms when present.
"""

from __future__ import annotations

from typing import Union

import numpy as np
from decologr import Decologr as log
from picogl.backend.gl.api.shader import gl_uniform_matrix_4fv
from picogl.backend.modern.core.shader.program import ShaderProgram
from picogl.backend.modern.core.uniform.location import gl_get_uniform_location
from picogl.boolean import GLBoolean
from picogl.shaders.uniform_names import LegacyShaderUniformName, ShaderUniformName
from pyglm import glm

_MVP_UNIFORM_NAMES: tuple[str, ...] = (
    str(ShaderUniformName.MVP.value),
    str(LegacyShaderUniformName.MVP_MATRIX.value),
)


def _mvp_pointer(mvp_matrix: Union[np.ndarray, glm.mat4]):
    """Return a float pointer / flat array suitable for ``glUniformMatrix4fv``."""
    if isinstance(mvp_matrix, np.ndarray):
        return mvp_matrix.astype(np.float32).flatten()
    return glm.value_ptr(mvp_matrix)


def upload_mvp_uniforms(
    shader_program: int, mvp_matrix: Union[np.ndarray, glm.mat4]
) -> list[str]:
    """Upload MVP to every known uniform name that exists on *shader_program*.

    Tries :attr:`~picogl.shaders.uniform_names.ShaderUniformName.MVP` (``mvp``)
    then :attr:`~picogl.shaders.uniform_names.LegacyShaderUniformName.MVP_MATRIX`
    (``mvp_matrix``). Inactive locations (``-1``) are skipped.

    :param shader_program: Linked GL program id
    :param mvp_matrix: Model-view-projection matrix
    :return: Names that were uploaded
    """
    pointer = _mvp_pointer(mvp_matrix)
    uploaded: list[str] = []
    for name in _MVP_UNIFORM_NAMES:
        loc = gl_get_uniform_location(shader_program, name)
        if loc == -1:
            continue
        gl_uniform_matrix_4fv(loc, 1, GLBoolean.FALSE, pointer)
        uploaded.append(name)
    return uploaded


def set_mvp_uniform(shader: ShaderProgram = None, mvp: glm.mat4 = None) -> None:
    """
    set_mvp_uniform

    :param shader: Bound :class:`~picogl.backend.modern.core.shader.program.ShaderProgram`
    :param mvp: Model-view-projection matrix
    :return: None
    Set modern and/or legacy MVP matrix uniforms on the shader program.
    """
    if shader is None or mvp is None:
        return
    uploaded = upload_mvp_uniforms(shader.program, mvp)
    if not uploaded:
        log.warning("Neither 'mvp' nor 'mvp_matrix' found in shader.")


def shader_uniform_set_mvp(
    shader_program: int, mvp_matrix: Union[np.ndarray, glm.mat4]
) -> None:
    """
    shader_uniform_set_mvp

    :param mvp_matrix: np.ndarray or glm.mat4 - model-view-projection matrix
    :param shader_program: Linked GL program id
    :return: None
    """
    uploaded = upload_mvp_uniforms(shader_program, mvp_matrix)
    if not uploaded:
        log.warning("Neither 'mvp' nor 'mvp_matrix' found in shader.")
