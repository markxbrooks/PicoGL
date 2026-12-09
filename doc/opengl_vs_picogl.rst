OpenGL vs PicoGL
================

This guide maps common raw OpenGL sequences to PicoGL's public API.

Create and draw a colored mesh
------------------------------

**Raw OpenGL (conceptual):**

.. code-block:: c

   glGenVertexArrays(1, &vao);
   glBindVertexArray(vao);
   glGenBuffers(1, &vbo);
   glBindBuffer(GL_ARRAY_BUFFER, vbo);
   glBufferData(...);
   glVertexAttribPointer(...);
   glUseProgram(program);
   glUniformMatrix4fv(...);
   glDrawArrays(GL_TRIANGLES, 0, count);

**PicoGL:**

.. code-block:: python

   from picogl import MeshData, ModernBinding
   from picogl.modern import ShaderPipeline
   from picogl.backend.gl.enums import GLDrawMode
   from picogl.backend.render import RenderPass
   from picogl.backend.state import RenderState

   mesh = MeshData.from_raw(vertices=verts, colors=colors)
   gpu = ModernBinding().upload(mesh)
   pipeline = ShaderPipeline(program)
   pipeline.set_uniforms({"mvp_matrix": mvp})

   RenderPass(
       name="cube",
       state=RenderState(),
       pipeline=pipeline,
       gpu_mesh=gpu,
       mode=GLDrawMode.TRIANGLES,
   ).execute(backend)

Windowed hello cube
-------------------

.. code-block:: python

   from picogl import MeshData, RenderWindow

   data = MeshData.from_raw(vertices=verts, colors=colors)
   window = RenderWindow(width=800, height=600, title="Cube", data=data, glsl_dir=glsl)
   window.initialize()
   window.run()

Resource cleanup
----------------

**Raw:** ``glDeleteBuffers`` / ``glDeleteVertexArrays`` / ``glDeleteProgram``

**PicoGL:** call ``delete()`` or ``close()`` on ``GLMesh``, ``VertexArrayObject``,
``GPUMesh``, and texture objects. Prefer explicit release over relying on GC.

Escape hatch
------------

Advanced code may still import ``OpenGL`` / ``PyOpenGL`` directly. Prefer
keeping PicoGL as the owner of resources you create through PicoGL types.
