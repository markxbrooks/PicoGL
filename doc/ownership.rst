Resource ownership
==================

Contract
--------

* **Context-bound.** VAOs, VBOs, shaders, and textures belong to the OpenGL
  context that created them. They are not movable across contexts and are not
  thread-safe.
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
  handles. Do not draw or delete after teardown unless the implementation
  guards against it.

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
