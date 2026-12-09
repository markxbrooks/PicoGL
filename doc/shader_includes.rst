GLSL ``#include`` support
=========================

GLSL has no built-in include mechanism. PicoGL expands ``#include`` lines
**before** compilation so shared fragments (fog, depth cue, lighting helpers)
can live in one place and be reused across shader types.

Directive form
--------------

Only whole-line includes are recognised::

   #include "common/depth_cue.glsl"
   #include <common/depth_cue.glsl>

Quotes and angle brackets are equivalent. The path is relative to the
**search roots** described below, not to the OpenGL working directory.

Anything that is not a lone ``#include`` line is left unchanged, including
``#include`` text inside comments.

Search order
------------

When a shader file is loaded, PicoGL looks for an included path in this order:

1. **Directory of the including file** — so a local ``helpers.glsl`` next to
   ``atoms/fragment.glsl`` resolves first.
2. **Shader tree root** — when loading via
   :func:`~picogl.shaders.load.load_fragment_and_vertex_for_shader_type`, the
   tree root (``…/glsl/src`` or the directory that holds ``atoms/``,
   ``bonds/``, …) is searched so ``#include "common/…"`` works without an
   extra registration step.
3. **Registered include directories** — paths added with
   :func:`~picogl.shaders.includes.add_include_dir`, in registration order.

Includes may nest. Cyclic includes raise :class:`RuntimeError`. A missing
file raises :class:`FileNotFoundError` (wrapped as :class:`RuntimeError` by
the high-level loaders) and the error message lists the directories that were
searched.

Typical layout
--------------

::

   glsl/src/
     common/
       depth_cue.glsl
     atoms/
       vertex.glsl
       fragment.glsl      # contains: #include "common/depth_cue.glsl"
     bonds/
       vertex.glsl
       fragment.glsl

``fragment.glsl`` under ``atoms/`` does **not** need ``../common/…``; the
loader adds the ``src`` root to the search path.

API
---

.. automodule:: picogl.shaders.includes
   :members: add_include_dir, remove_include_dir, include_dirs, resolve_includes
   :undoc-members:
   :show-inheritance:

Registering an application root
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

External apps (for example ElMo) often register their GLSL root once at
startup::

   from picogl.shaders.includes import add_include_dir

   add_include_dir("/path/to/app/glsl/src")

Registering the same directory twice is a no-op.
:func:`~picogl.shaders.includes.remove_include_dir` undoes a registration.

Manual expansion
~~~~~~~~~~~~~~~~

Useful in tests or custom loaders::

   from pathlib import Path
   from picogl.shaders.includes import resolve_includes

   path = Path("atoms/fragment.glsl")
   text = path.read_text(encoding="utf-8")
   expanded = resolve_includes(
       text,
       source_path=path,
       search_dirs=[Path("glsl/src")],
   )

If ``search_dirs`` is omitted, only the includer's directory and the
globally registered include directories are used.

Loader integration
------------------

* :func:`~picogl.shaders.load.load_shader_source_string` always runs
  :func:`~picogl.shaders.includes.resolve_includes` on the file text.
* :func:`~picogl.shaders.load.load_fragment_and_vertex_for_shader_type`
  passes the resolved shader-tree root as the first search directory, then
  any directories from :func:`~picogl.shaders.includes.include_dirs`.
* :func:`~picogl.backend.modern.core.shader.helpers.read_shader_source`
  likewise expands includes (using registered dirs after the file's own
  directory).

ShaderManager / ShaderRegistry load paths go through these helpers, so
application shaders get includes automatically when loaded by type.

Troubleshooting
---------------

**``GLSL include "common/…" not found; searched …/atoms``**

The includer's folder was searched, but the tree root was not. Prefer loading
through :func:`~picogl.shaders.load.load_fragment_and_vertex_for_shader_type`
(or :class:`~picogl.shaders.registry.ShaderRegistry` /
:class:`~picogl.shaders.manager.ShaderManager`), or call
:func:`~picogl.shaders.includes.add_include_dir` with the ``glsl/src`` root
before compiling.

**Includes work in one app but not another**

Check that the consumer registers the same include root, or uses the typed
loader that injects the shader directory as a search path.

See also
--------

* :doc:`api/shaders` — shader programs and managers
* :doc:`public_api` — preferred import surface
