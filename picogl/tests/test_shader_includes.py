"""``#include`` expansion in PicoGL's shader readers."""

from __future__ import annotations

from pathlib import Path

import pytest

from picogl.backend.modern.core.shader.helpers import read_shader_source
from picogl.shaders import includes
from picogl.shaders.includes import add_include_dir, remove_include_dir, resolve_includes
from picogl.shaders.load import load_shader_source_string


@pytest.fixture
def shader_tree(tmp_path: Path):
    """``src/atoms/fragment.glsl`` including ``common/cue.glsl`` from ``src``."""
    src = tmp_path / "src"
    (src / "atoms").mkdir(parents=True)
    (src / "common").mkdir()
    (src / "common" / "cue.glsl").write_text('#include "inner.glsl"\nvec3 cue();\n')
    (src / "common" / "inner.glsl").write_text("float inner;\n")
    (src / "atoms" / "fragment.glsl").write_text(
        '#version 330 core\n#include "common/cue.glsl"\nvoid main() {}\n'
    )
    (src / "atoms" / "local.glsl").write_text("float local;\n")
    add_include_dir(src)
    yield src
    remove_include_dir(src)


# Each include line keeps its own newline after the inlined text.
EXPANDED = "#version 330 core\nfloat inner;\n\nvec3 cue();\n\nvoid main() {}\n"


def test_both_readers_expand_includes(shader_tree: Path) -> None:
    fragment = shader_tree / "atoms" / "fragment.glsl"
    assert read_shader_source(fragment) == EXPANDED
    assert read_shader_source("fragment.glsl", glsl_dir=fragment.parent) == EXPANDED
    assert load_shader_source_string(str(fragment)) == EXPANDED
    assert load_shader_source_string("fragment.glsl", str(fragment.parent)) == EXPANDED


def test_includer_directory_is_searched_first(shader_tree: Path) -> None:
    out = resolve_includes(
        '#include "local.glsl"\n', source_path=shader_tree / "atoms" / "x.glsl"
    )
    assert out == "float local;\n\n"


def test_source_without_includes_is_unchanged(shader_tree: Path) -> None:
    text = "#version 330 core\n// #include in a comment stays\nvoid main() {}\n"
    assert resolve_includes(text) == text


def test_missing_include_names_what_was_searched(tmp_path: Path) -> None:
    shader = tmp_path / "s.glsl"
    shader.write_text('#include "nope.glsl"\n')
    with pytest.raises(FileNotFoundError, match="nope.glsl.*searched"):
        read_shader_source(shader)
    with pytest.raises(RuntimeError, match="nope.glsl"):
        load_shader_source_string(str(shader))


def test_missing_shader_still_reports_the_shader(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="Shader file not found"):
        load_shader_source_string(str(tmp_path / "absent.glsl"))


def test_cyclic_include_is_refused(tmp_path: Path) -> None:
    (tmp_path / "a.glsl").write_text('#include "b.glsl"\n')
    (tmp_path / "b.glsl").write_text('#include "a.glsl"\n')
    with pytest.raises(RuntimeError, match="Cyclic GLSL include"):
        read_shader_source(tmp_path / "a.glsl")


def test_include_dirs_are_registered_once(tmp_path: Path) -> None:
    before = includes.include_dirs()
    add_include_dir(tmp_path)
    add_include_dir(str(tmp_path))
    assert includes.include_dirs() == before + (tmp_path.resolve(),)
    remove_include_dir(tmp_path)
    assert includes.include_dirs() == before


def test_load_fragment_and_vertex_searches_shader_root(tmp_path: Path) -> None:
    """ShaderRegistry-style loads find ``common/`` under the tree root."""
    from picogl.shaders.load import load_fragment_and_vertex_for_shader_type

    src = tmp_path / "src"
    (src / "atoms").mkdir(parents=True)
    (src / "common").mkdir()
    (src / "common" / "depth_cue.glsl").write_text("float cue;\n")
    (src / "atoms" / "vertex.glsl").write_text("#version 330 core\nvoid main() {}\n")
    (src / "atoms" / "fragment.glsl").write_text(
        '#version 330 core\n#include "common/depth_cue.glsl"\nvoid main() {}\n'
    )

    vertex_src, fragment_src = load_fragment_and_vertex_for_shader_type(
        "atoms", str(tmp_path)
    )
    assert "void main()" in vertex_src
    assert "float cue;" in fragment_src
    assert '#include "common/depth_cue.glsl"' not in fragment_src
