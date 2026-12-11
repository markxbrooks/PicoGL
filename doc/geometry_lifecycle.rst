Geometry lifecycle
==================

PicoGL uses one geometry object lifecycle for new code:

.. code-block:: text

   MeshData (CPU arrays)
     -> ModernBinding / LegacyBinding.upload()
   GPUMesh (LegacyMesh or ModernMesh)
     -> bind / draw / delete
   Renderer / RenderPass
     -> arrange state and submit

Canonical upload and draw
-------------------------

.. code-block:: python

   from picogl import MeshData, ModernBinding
   from picogl.backend.gl.enums import GLDrawMode
   from picogl.backend.render import RenderPass
   from picogl.backend.state import RenderState
   from picogl.modern import ShaderPipeline

   mesh = MeshData.from_raw(vertices=verts, colors=colors)
   gpu_mesh = ModernBinding().upload(mesh)
   pipeline = ShaderPipeline(program)

   pass_ = RenderPass(
       name="main",
       state=RenderState(),
       pipeline=pipeline,
       gpu_mesh=gpu_mesh,
       mode=GLDrawMode.TRIANGLES,
   )
   pass_.execute(backend)

Alternatively, call ``backend.geometry.draw_gpu_mesh(gpu_mesh, mode)`` after
binding the pipeline.

What not to use
---------------

* ``MeshData.bind`` / ``MeshData.draw`` / ``MeshData.draw_legacy`` — deprecated
  GL client helpers; ``MeshData`` is a CPU description.
* Per-frame ``GLBindingStrategy.bind_mesh`` / ``draw`` — removed.
* Drawing through a bare VAO without a ``GPUMesh`` wrapper in application code —
  prefer ``ModernMesh`` / ``DrawableBufferAdapter``.

Adapters
--------

ElMo entity buffers that already implement ``DrawableBuffer`` should wrap with
``DrawableBufferAdapter`` so they participate in the ``GPUMesh`` draw path.
