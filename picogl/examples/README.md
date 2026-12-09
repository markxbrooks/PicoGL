# PicoGL examples

Runnable demos for modern (shader) and legacy (fixed-function) OpenGL paths.

Install the package first (`pip install -e ".[dev]"` from the repo root), then run modules as:

```bash
# Linux Wayland: freeglut needs GLX (examples set this via prefer_glut_platform)
python -m picogl.examples.modern_colored_cube
python -m picogl.examples.modern_teapot
python -m picogl.examples.legacy.legacy_cube_minimal
```

Or as scripts:

```bash
python picogl/examples/modern_colored_cube.py
```

## Conventions

1. **Public imports** — prefer `from picogl import MeshData, RenderWindow, …` and `from picogl.modern` / `from picogl.legacy`. Avoid deep `picogl.backend.*` unless the demo is intentionally low-level.
2. **GLUT bootstrap** — import `picogl.ui.backend.glut.prefer_glut_platform` before any `OpenGL` import.
3. **Display checks** — call `picogl.examples.utils.runtime.require_display()` only inside `main()`, never at import time (so CI/tests can import modules headlessly).
4. **Geometry** — build CPU data with `MeshData.from_raw` / loaders, upload with `ModernBinding` / `LegacyBinding` / `GLMesh` / `LegacyGLMesh`, then `draw()` / `close()`.
5. **Paths** — use `pathlib.Path` and package imports (`picogl.examples.utils…`), not `sys.path.insert` hacks.

## Starter map

| Topic | Module |
|-------|--------|
| Colored cube (modern) | `modern_colored_cube` |
| Teapot (modern OBJ) | `modern_teapot` |
| Textured cube | `modern_texture_without_normal` |
| PDB / molecular (GLUT) | `modern_pdb_picogl_viewer` |
| Legacy cube (immediate) | `legacy.legacy_cube_minimal` |
| Legacy teapot | `legacy_teapot` / `legacy.legacy_teapot_minimal` |
| Qt legacy cube | `legacy.legacy_qt_cube_simple` |

GLSL lives under `glsl/`. Sample meshes and PDB fixtures under `data/`. Helpers under `utils/` (PDB loader, molecular GLUT helpers, `runtime.py`).

Molecular workflow notes: `USAGE_GUIDE.md`, `README_MOLECULAR.md`.

## Headless / CI

Example modules must remain importable without a display. Window creation belongs in `main()`. Unit tests that only need types should import those modules safely under `env -u DISPLAY`.
