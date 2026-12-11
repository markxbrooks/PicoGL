"""
Shader utilities
"""

import os
from pathlib import Path
from typing import Iterable, Optional

from picogl.globals import PICOGL_SHADER_SRC_DIRECTORY
from picogl.shaders.includes import include_dirs, resolve_includes

# from picoui.resources import resource_path


def load_shader_source_string(
    file_name: str | Path,
    directory: Optional[str] = None,
    *,
    search_dirs: Optional[Iterable[str | Path]] = None,
) -> str:
    """
    Loads a shader_manager.current_shader_program source file as a string.

    :param file_name: Shader file name (e.g., "atoms_vertex.glsl").
    :param directory: Optional base shader_directory; defaults to script's shader_directory.
    :param search_dirs: Extra ``#include`` roots after the file's own directory.
        When omitted, registered :func:`~picogl.shaders.includes.include_dirs`
        are used.
    :return: Shader source code.
    :raises RuntimeError: If file not found or unreadable.
    """
    if directory is None:
        directory = os.path.dirname(os.path.abspath(__file__))
    file_name = str(file_name)
    path = os.path.join(directory, file_name)
    # print(f"📄 Loading shader_manager.current_shader_program from: {path}")

    try:
        with open(path, encoding="utf-8") as f:
            return resolve_includes(
                f.read(), source_path=path, search_dirs=search_dirs
            )
    except FileNotFoundError as ex:
        if Path(path).is_file():  # the shader exists: an include is missing
            raise RuntimeError(f"❌ {ex}") from ex
        raise RuntimeError(f"❌ Shader file not found: {path}")
    except Exception as ex:
        raise RuntimeError(
            f"❌ Error reading shader_manager.current_shader_program '{path}': {ex}"
        )


#: Module attributes resolved lazily by :func:`__getattr__`, so that importing
#: this module never performs file I/O. Reading the default shaders eagerly at
#: import time made ``import picogl.shaders.load`` raise ``RuntimeError`` on any
#: installation where the GLSL assets were absent.
_LAZY_SHADER_SOURCES = {
    "DEFAULT_VERTEX_SHADER_SRC": "default_vertex.glsl",
    "DEFAULT_FRAGMENT_SHADER_SRC": "default_fragment.glsl",
}


def __getattr__(name: str) -> str:
    """Load a default shader source on first attribute access.

    :param name: Module attribute name, e.g. ``DEFAULT_VERTEX_SHADER_SRC``.
    :return: The shader source text.
    :raises AttributeError: If *name* is not a known module attribute.
    :raises RuntimeError: If the shader file is missing or unreadable.
    """
    try:
        file_name = _LAZY_SHADER_SOURCES[name]
    except KeyError:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}"
        ) from None

    return load_shader_source_string(
        os.path.join(PICOGL_SHADER_SRC_DIRECTORY, file_name)
    )


class ShaderSourceType:
    """Shader Source Types"""

    vertex = "vertex"
    fragment = "fragment"


def load_fragment_and_vertex_for_shader_type(
    shader_type_value: str, shader_directory: str
) -> tuple[str, str]:
    """
    load_fragment_and_vertex_for_shader_type

    :param shader_directory: str
    :param shader_type_value: ShaderType
    :return: None
    """
    base_dir = (
        Path(shader_directory) if shader_directory else PICOGL_SHADER_SRC_DIRECTORY
    )
    # Support both bases:
    # - <base>/src/<shader_type>/<stage>.glsl
    # - <base>/<shader_type>/<stage>.glsl
    # This keeps compatibility with external shader roots (e.g. ElMo shaders/src).
    if (base_dir / "src").is_dir():
        root = base_dir / "src"
    else:
        root = base_dir

    # ``#include "common/...."`` is relative to the shader tree root (e.g.
    # ``elmo/glsl/src``), not the per-type folder (``atoms/``, ``bonds/``).
    # Search root first, then any directories registered via add_include_dir.
    include_search = (root.resolve(),) + tuple(
        d for d in include_dirs() if d != root.resolve()
    )

    vert_path = root / get_shader_path(shader_type_value, ShaderSourceType.vertex)
    frag_path = root / get_shader_path(shader_type_value, ShaderSourceType.fragment)
    vertex_src = load_shader_source_string(
        str(vert_path), search_dirs=include_search
    )
    fragment_src = load_shader_source_string(
        str(frag_path), search_dirs=include_search
    )
    return vertex_src, fragment_src


def get_shader_path(
    shader_type_value: str, shader_source_type=ShaderSourceType.vertex
) -> Path:
    """get shader path"""
    return Path(shader_type_value) / f"{shader_source_type}.glsl"
