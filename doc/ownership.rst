Resource ownership
==================

Contract
--------

* **Context and thread confined.** VAOs, shader programs, textures, and the
  stateful GL resource registry must be used on their creating thread with a
  current OpenGL context. VAOs, shader programs, and the registry also reject
  use from a different Qt context when a Qt binding is active. Textures check
  thread ownership and require a current context. VAOs cannot be reused through
  a shared context.
* **CPU data.** ``MeshData`` owns CPU arrays and creates no OpenGL resources.
  It is mutable and is not safe to read while another thread mutates or deletes
  its arrays. Immutable layout descriptors and enum values can be shared.
* **Explicit owner.** The object that allocates a GPU handle owns it:

  * ``GLMesh`` / ``ModernMesh`` owns the ``VertexArrayObject`` and its buffers
  * ``VertexArrayObject`` owns its VBO/EBO handles
  * ``ShaderManager`` / shader program objects own program/shader handles
  * ``Texture2D`` owns its texture handle

* **Prefer explicit release.** Call ``delete()`` or ``close()`` (alias) when
  finished. Context managers that only bind/unbind do **not** free GPU memory.
  Python GC is not a reliable OpenGL cleanup mechanism.
* **``delete()`` / ``close()`` are idempotent.** Calling them twice is safe.
* **Double ``upload()``.** A second ``upload()`` on ``GLMesh`` reuses an existing
  valid VAO in the same context, or deletes and recreates if the context is
  invalid.
* **Context destruction.** Destroying the window/context invalidates all
  handles. Deletion requires the owning context to be current; if it is not,
  PicoGL raises ``GLContextError`` and keeps the owning object available for a
  cleanup retry while that context is still usable. After permanent context
  destruction, the driver reclaims its resources with the context.

Example
-------

.. code-block:: python

   from picogl import MeshData, ModernBinding

   mesh = MeshData.from_raw(vertices=verts, colors=colors)
   gpu = ModernBinding().upload(mesh)
   try:
       gpu.bind()
       gpu.draw(mode)
   finally:
       gpu.unbind()
       gpu.delete()  # or gpu.close()
