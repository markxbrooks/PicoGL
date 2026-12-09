# Geometry / Binding / Pipeline

## Three layers (current)

| Layer | Responsibility | Types |
|-------|----------------|-------|
| **Geometry (CPU)** | arrays only | `MeshData` |
| **GPU representation** | upload once, bind + draw | `GPUMesh` → `LegacyMesh` / `ModernMesh` (+ `DrawableBufferAdapter`) |
| **Pipeline** | how vertices are interpreted | `LegacyPipeline` / `ShaderPipeline` |

## Canonical path

```python
from picogl import MeshData, ModernBinding
from picogl.modern import ShaderPipeline
from picogl.backend.render import RenderPass
from picogl.backend.state import RenderState

gpu = ModernBinding().upload(mesh_data)
RenderPass(
    name="main",
    state=RenderState(),
    pipeline=ShaderPipeline(program),
    gpu_mesh=gpu,
    mode=mode,
).execute(backend)
```

Or: `backend.geometry.draw_gpu_mesh(gpu, mode)` after binding a pipeline.

## Binding strategies

| Class | Role |
|-------|------|
| `LegacyBinding.upload()` | → `LegacyMesh` (client arrays) |
| `ModernBinding.upload()` | → `ModernMesh` via `GLMesh` VAO |
| `ModernBinding.upload_gpu_object()` | wrap existing VAO/EBO objects |
| `GLGeometryDriver.draw_gpu_mesh` | bind + draw + unbind |

## Pipelines

| Type | Location |
|------|----------|
| `LegacyPipeline` | `picogl.legacy` / `backend/legacy/core/pipeline.py` |
| `ShaderPipeline` | `picogl.modern` / `backend/modern/core/pipeline/` |
| `GLBackend.legacy` / `.shader` | backend entrypoints |

Removed in 0.3.0: `GLPipeline`, `GLBackend.pipeline`, per-frame `bind_mesh` / `draw_mesh`.

## Status

1. Phase 1 — `GPUMesh`, `upload()`, adapter **(done)**
2. Phase 2 — split pipelines **(done)**
3. Phase 3 — structured `RenderPass` **(done)**
4. Phase 4 — ElMo migration to public imports **(in progress)**
5. Phase 5 — shim removal **(done)**
