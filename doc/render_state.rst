Render state semantics
======================

``RenderState`` is a **declarative, advisory** description of pass setup. It is
not a complete second OpenGL API.

Roles
-----

* **Input:** high-level enums / nested state objects (blend, depth, raster, …)
* **Apply:** ``GLBackend.apply_state`` / ``RenderStateApplier`` convert values
  and call drivers
* **Not authoritative for shaders:** program binding and uniforms stay outside
  ``RenderState`` (``ShaderPipeline``, ``ShaderManager``)

Legacy vs modern
----------------

* Legacy fixed-function bits (lighting, matrix mode, client arrays) live on
  ``LegacyPipeline`` / legacy drivers
* Modern shader state lives on ``ShaderPipeline`` and shader helpers
* A single ``RenderState`` may still mention blend/depth/cull that apply to both

Scoped state
------------

Scoped helpers must restore previous OpenGL state on normal exit **and** on
exceptions. Nested scopes restore in reverse order (stack discipline).

Framebuffer / viewport
----------------------

Framebuffer and viewport lifetimes are owned by the window / ``GLFramebuffer``
helpers, not by ``RenderState``. Passes may request a viewport size, but the
backend owns bind/unbind of FBO targets.

Design notes
------------

Internal planning notes historically lived in ``picogl/backend/state.md``.
Prefer this page for user-facing contracts; keep ``state.md`` as maintainer
scratch if needed.
