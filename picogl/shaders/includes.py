"""
``#include`` support for GLSL sources.

GLSL has no include directive of its own. Every PicoGL shader reader passes
the text it reads through :func:`resolve_includes`, so a line such as::

    #include "common/depth_cue.glsl"

is replaced by that file's contents before compilation. A file is searched
for first next to the shader that includes it, then in each directory
registered with :func:`add_include_dir`, in registration order. Sources
without an ``#include`` line come back unchanged.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Optional, Union

PathLike = Union[str, Path]

_INCLUDE = re.compile(
    r'^[ \t]*#include[ \t]+["<]([^">]+)[">][ \t]*$',
    re.MULTILINE,
)

_INCLUDE_DIRS: list = []


def add_include_dir(directory: PathLike) -> None:
    """
    Register a directory that ``#include`` paths are resolved against.

    Registering the same directory again has no effect.

    :param directory: Directory holding shared GLSL files
    """
    path = Path(directory).resolve()
    if path not in _INCLUDE_DIRS:
        _INCLUDE_DIRS.append(path)


def remove_include_dir(directory: PathLike) -> None:
    """
    Stop resolving ``#include`` paths against *directory*.

    :param directory: A directory passed to :func:`add_include_dir`
    """
    path = Path(directory).resolve()
    if path in _INCLUDE_DIRS:
        _INCLUDE_DIRS.remove(path)


def include_dirs() -> tuple:
    """
    Return the registered include directories, in search order.

    :return: Tuple of resolved :class:`~pathlib.Path` objects
    """
    return tuple(_INCLUDE_DIRS)


def resolve_includes(
    source: str,
    *,
    source_path: Optional[PathLike] = None,
    search_dirs: Optional[Iterable[PathLike]] = None,
) -> str:
    """
    Expand ``#include "rel/path.glsl"`` lines in *source*, recursively.

    :param source: Shader source text
    :param source_path: File *source* was read from; its directory is
        searched first. ``None`` for source that came from no file.
    :param search_dirs: Directories to search after that one; defaults to
        the directories registered with :func:`add_include_dir`
    :return: Source with every include inlined
    :raises FileNotFoundError: If an included file is in no search directory
    :raises RuntimeError: If includes nest cyclically
    """
    dirs = tuple(
        Path(d).resolve() for d in (include_dirs() if search_dirs is None else search_dirs)
    )
    start = (Path(source_path).resolve(),) if source_path is not None else ()
    return _expand(source, start, dirs)


def _expand(source: str, stack: tuple, dirs: tuple) -> str:
    """
    Inline the includes of *source*, the last file on *stack*.

    :param source: Text to expand
    :param stack: Files being expanded, outermost first (cycle guard)
    :param dirs: Search directories after the including file's own
    :return: Expanded text
    """

    def _replace(match: "re.Match[str]") -> str:
        path = _find(match.group(1).strip(), stack, dirs)
        if path in stack:
            cycle = " -> ".join(str(p) for p in stack + (path,))
            raise RuntimeError(f"Cyclic GLSL include: {cycle}")
        return _expand(path.read_text(encoding="utf-8"), stack + (path,), dirs)

    return _INCLUDE.sub(_replace, source)


def _find(name: str, stack: tuple, dirs: tuple) -> Path:
    """
    Locate the file an ``#include`` names.

    :param name: Path as written in the directive
    :param stack: Files being expanded; the last one is the includer
    :param dirs: Search directories after the includer's own
    :return: Resolved path of the included file
    :raises FileNotFoundError: If no search directory holds it
    """
    candidates = ((stack[-1].parent,) if stack else ()) + dirs
    for directory in candidates:
        path = (directory / name).resolve()
        if path.is_file():
            return path
    searched = ", ".join(str(d) for d in candidates) or "no directories"
    includer = f" (included from {stack[-1]})" if stack else ""
    raise FileNotFoundError(f'GLSL include "{name}" not found{includer}; searched {searched}')
