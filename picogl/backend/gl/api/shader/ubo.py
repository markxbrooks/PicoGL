"""Uniform-block binding helpers (OpenGL 3.1)."""

from __future__ import annotations

import ctypes

from OpenGL.raw.GL.VERSION.GL_2_0 import GLchar
from OpenGL.raw.GL.VERSION.GL_3_1 import (
    GL_UNIFORM_BLOCK_INDEX,
    glGetActiveUniformsiv,
    glGetUniformBlockIndex,
    glGetUniformIndices,
    glUniformBlockBinding,
)

#: ``glGetUniformBlockIndex`` when the block is absent (``GL_INVALID_INDEX``).
INVALID_UNIFORM_BLOCK = 0xFFFFFFFF


def gl_get_uniform_block_index(program: int, name: str) -> int:
    """Return the uniform-block index of *name* on *program*.

    :param program: Linked program object
    :param name: Block name as declared in GLSL
    :return: Block index, or :data:`INVALID_UNIFORM_BLOCK`
    """
    return int(glGetUniformBlockIndex(int(program), name))


def gl_uniform_block_binding(program: int, block_index: int, binding: int) -> None:
    """Assign *block_index* on *program* to indexed binding *binding*.

    :param program: Linked program object
    :param block_index: Index from :func:`gl_get_uniform_block_index`
    :param binding: Binding point (``0`` for the view block)
    :return: None
    """
    glUniformBlockBinding(int(program), int(block_index), int(binding))


def gl_bind_uniform_block(program: int, name: str, binding: int) -> bool:
    """Point *program*'s ``name`` block at indexed binding *binding*.

    Looking the index up and assigning it are always done together, and the
    absent case has to be distinguished from the bound one: a program that
    does not declare the block reads its members as zeros, silently, since a
    uniform inside a block has no location for ``glUniform*`` to write to.
    Returning a bool lets the caller treat that as the error it is.

    :param program: Linked program object
    :param name: Block name as declared in GLSL
    :param binding: Binding point (``0`` for the view block)
    :return: ``True`` when *program* declares the block and it was bound
    """
    index = gl_get_uniform_block_index(program, name)
    if index < 0 or index == INVALID_UNIFORM_BLOCK:
        return False
    gl_uniform_block_binding(program, index, binding)
    return True


def gl_uniform_is_block_member(program: int, name: str) -> bool:
    """Whether *name* is a uniform of *program* that lives in a uniform block.

    ``glGetUniformLocation`` answers ``-1`` both for a uniform the program
    does not have and for one that sits inside a block, where it can only be
    written through the block's buffer. Telling those apart is what makes a
    stale ``glUniform*`` call reportable: the first is ordinary, the second
    is a write that goes nowhere.

    :param program: Linked program object
    :param name: Uniform name as declared in GLSL
    :return: ``True`` only when *name* exists and belongs to a block
    """
    buffer = ctypes.create_string_buffer(name.encode("utf-8"))
    names = (ctypes.POINTER(GLchar) * 1)(
        ctypes.cast(buffer, ctypes.POINTER(GLchar))
    )
    index = (ctypes.c_uint * 1)()
    glGetUniformIndices(int(program), 1, names, index)
    if index[0] == INVALID_UNIFORM_BLOCK:
        return False
    block = (ctypes.c_int * 1)()
    glGetActiveUniformsiv(
        int(program), 1, index, GL_UNIFORM_BLOCK_INDEX, block
    )
    return block[0] >= 0
