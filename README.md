<p align="center">
  <img src="Opengl-logo.png" alt="OpenGL" height="48"/>
</p>

# PicoGL

<p align="center">
  <img src="PicoGL_Mascot_320.png" alt="PicoGL mascot" width="160"/>
</p>

[![Tests](https://github.com/markxbrooks/PicoGL/actions/workflows/tests.yml/badge.svg)](https://github.com/markxbrooks/PicoGL/actions/workflows/tests.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://markxbrooks.github.io/PicoGL/)
[![PyPI](https://img.shields.io/badge/python-3.8%2B-blue)](https://pypi.org/project/picogl/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**PicoGL** is a Python wrapper for modern and legacy OpenGL. It cuts boilerplate for shaders, buffers, and windows while keeping raw PyOpenGL available when you need it.

Version **0.3.0** (`picogl.project.__version__`).

<p align="center">
  <img src="resources/textured_teapot.png" alt="Newell teapot" width="320"/>
</p>

## Features

- **Modern and legacy paths** — shader pipelines (`picogl.modern`) and fixed-function / client-array support (`picogl.legacy`) for platforms that still need it (notably macOS compatibility profiles)
- **Small public API** — prefer `from picogl import ...`; deep `picogl.backend.*` imports are implementation details
- **Clear geometry lifecycle** — `MeshData` (CPU) → `ModernBinding` / `LegacyBinding.upload()` → `GPUMesh` → draw / `close()`
- **Resource ownership** — explicit `delete()` / `close()`, context-bound handles, idempotent cleanup
- **UI helpers** — GLUT `RenderWindow` / `TextureWindow`, optional Qt backends
- **GLSL `#include`** — shared fragments such as `common/depth_cue.glsl` resolve from the shader tree root

## Requirements

| | |
|---|---|
| Python | 3.10+ |
| Core deps | PyOpenGL, NumPy, pyglm, decologr (see `pyproject.toml`) |
| GLUT windows | freeglut / system GLUT |
| Qt windows | optional `PyQt6` (`pip install picogl[qt]`) |
| OpenGL | 3.3+ recommended for the modern path |

### Platform notes

| Component | Linux | macOS | Windows |
|-----------|-------|-------|---------|
| Core / PyOpenGL | yes | yes | yes |
| GLUT examples | freeglut | Apple GLUT / freeglut | freeglut |
| Qt backends | optional PyQt6 | optional PyQt6 | optional PyQt6 |
| Modern shaders | OpenGL 3.3+ | core profile | OpenGL 3.3+ |
| Legacy path | yes | compatibility profile | yes |

On Linux Wayland, GLUT examples often need GLX before importing OpenGL:

```bash
export PYOPENGL_PLATFORM=glx
```

## Install

```bash
git clone https://github.com/markxbrooks/PicoGL.git
cd PicoGL
pip install .
```

Editable / development:

```bash
pip install -e ".[dev]"
```

Optional extras: `pip install -e ".[qt]"` or `pip install -e ".[ui]"`.

## Quick start

```python
from pathlib import Path

from picogl import MeshData, RenderWindow
from picogl.examples.data.cube_data import g_color_buffer_data, g_vertex_buffer_data

GLSL_DIR = Path("picogl/examples/glsl/tu01")

data = MeshData.from_raw(
    vertices=g_vertex_buffer_data,
    colors=g_color_buffer_data,
)
window = RenderWindow(
    width=800,
    height=600,
    title="Colored cube",
    data=data,
    glsl_dir=GLSL_DIR,
)
window.initialize()
window.run()
```

Run the packaged example instead:

```bash
python -m picogl.examples.modern_colored_cube
```

<p align="center">
  <img src="cube.png" alt="Colored cube" width="280"/>
  &nbsp;
  <img src="rotating_cube.gif" alt="Rotating cube" width="280"/>
</p>

## Public API

Prefer the documented surface (`doc/public_api.rst`):

```python
from picogl import (
    MeshData,
    GLMesh,
    GPUMesh,
    ModernBinding,
    LegacyBinding,
    RendererBase,
    RenderWindow,
    ShaderManager,
    ShaderType,
    Texture2D,
    VertexArrayObject,
)

from picogl.modern import ShaderPipeline, ModernMesh
from picogl.legacy import LegacyPipeline, LegacyMesh
from picogl.ui import TextureWindow
```

Deep `picogl.backend.*` modules may change without notice. Raw `OpenGL` / PyOpenGL imports remain an advanced escape hatch.

## Geometry lifecycle

```text
MeshData  (CPU arrays)
    │  ModernBinding / LegacyBinding.upload()
    ▼
GPUMesh   (ModernMesh or LegacyMesh)
    │  bind / draw
    ▼
close() / delete()
```

```python
from picogl import MeshData, ModernBinding
from picogl.backend.gl.enums import GLDrawMode

mesh = MeshData.from_raw(vertices=verts, colors=colors)
gpu = ModernBinding().upload(mesh)
try:
    gpu.bind()
    gpu.draw(GLDrawMode.TRIANGLES)
finally:
    gpu.close()
```

`MeshData.bind` / `MeshData.draw` / `MeshData.draw_legacy` are deprecated. Treat `MeshData` as a CPU description; draw through an uploaded GPU mesh.

See `doc/geometry_lifecycle.rst` and `doc/ownership.rst`.

## Legacy path (no shaders)

On macOS and other compatibility profiles you can keep a fixed-function style with `LegacyGLMesh` / `LegacyBinding`:

```python
from picogl.renderer import MeshData
from picogl.renderer.legacy_glmesh import LegacyGLMesh

mesh = MeshData.from_raw(vertices=verts, colors=colors, indices=faces)
gpu = LegacyGLMesh.from_mesh_data(mesh)
gpu.upload()
gpu.draw()
gpu.close()
```

## More examples

See [`picogl/examples/README.md`](picogl/examples/README.md) for conventions and the full map.

| Example | Module |
|---------|--------|
| Colored cube | `python -m picogl.examples.modern_colored_cube` |
| Textured cube | `python -m picogl.examples.modern_texture_without_normal` |
| Teapot | `python -m picogl.examples.modern_teapot` |
| PDB / molecular | `python -m picogl.examples.modern_pdb_picogl_viewer` |

<p align="center">
  <img src="texture.PNG" alt="Textured cube" width="240"/>
  &nbsp;
  <img src="pdb_viewer_320.gif" alt="PDB viewer" width="240"/>
</p>

## Documentation

| Format | Link |
|--------|------|
| HTML | [markxbrooks.github.io/PicoGL](https://markxbrooks.github.io/PicoGL/) |
| Source | [`doc/`](doc/) (Sphinx) |
| Public API | [`doc/public_api.rst`](doc/public_api.rst) |
| OpenGL vs PicoGL | [`doc/opengl_vs_picogl.rst`](doc/opengl_vs_picogl.rst) |
| Changelog | [`doc/changelog.rst`](doc/changelog.rst) |

## Development

```bash
pip install -e ".[dev]"
python -m pytest picogl/tests/ -q
```

CI runs the full `picogl/tests/` suite on Python 3.10–3.12. Use Conventional Commits on `main`.

## PicoGL.js

There is an unrelated JavaScript library named [PicoGL.js](https://tsherif.github.io/picogl.js/). Both aim to shrink OpenGL boilerplate; this project is the Python package. A short VAO comparison:

```javascript
// PicoGL.js
const vertexArray = app.createVertexArray()
  .vertexAttributeBuffer(0, positionBuffer)
  .vertexAttributeBuffer(1, normalBuffer);
```

```python
# PicoGL (Python)
from picogl import VertexArrayObject
from picogl.gpu.buffers.attributes import AttributeSpec
from picogl.backend.gl.enums import GLNumeric

vao = VertexArrayObject()
vao.add_vbo(AttributeSpec(name="position", index=0, size=3, dtype=GLNumeric.FLOAT), positions)
vao.add_vbo(AttributeSpec(name="normal", index=1, size=3, dtype=GLNumeric.FLOAT), normals)
```

## License

MIT — see `picogl/project.py` and the repository license text.
