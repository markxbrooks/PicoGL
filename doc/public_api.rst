Public API
==========

PicoGL exposes a small, stable import surface. Prefer these paths in
application code. Deep ``picogl.backend.*`` modules are implementation
details and may change without notice.

Canonical root imports
----------------------

.. code-block:: python

   from picogl import (
       MeshData,
       GLMesh,
       GPUMesh,
       RendererBase,
       RenderWindow,
       ShaderManager,
       ShaderProgram,
       ShaderType,
       Texture2D,
       VertexArrayObject,
       ModernBinding,
       LegacyBinding,
   )

Backend-specific imports
------------------------

.. code-block:: python

   from picogl.modern import ShaderPipeline, ShaderProgram, ModernMesh, VertexArrayObject
   from picogl.legacy import LegacyPipeline, LegacyMesh

UI helpers are also available from ``picogl.ui``:

.. code-block:: python

   from picogl.ui import RenderWindow, TextureWindow

Package re-exports
------------------

* ``picogl.shaders`` — ``ShaderManager``, ``ShaderProgram``, ``ShaderType``
* ``picogl.texture`` — ``Texture2D``
* ``picogl.gpu`` — ``GPUMesh``
* ``picogl.renderer`` — ``MeshData``, ``GLMesh``, ``RendererBase``, and mesh builders

Geometry lifecycle
------------------

Use one upload/draw path:

.. code-block:: python

   from picogl import MeshData, ModernBinding
   from picogl.modern import ShaderPipeline

   mesh = MeshData.from_raw(vertices=verts, colors=colors)
   gpu_mesh = ModernBinding().upload(mesh)
   # bind pipeline, then gpu_mesh.bind() / gpu_mesh.draw(mode)
   # or use a structured RenderPass / GLGeometryDriver.draw_gpu_mesh

See :doc:`geometry_lifecycle` for the full contract.

Raw OpenGL
----------

Direct ``OpenGL`` / ``PyOpenGL`` imports remain available as an advanced
escape hatch. Prefer PicoGL types for resources you want PicoGL to own.
See :doc:`opengl_vs_picogl`.
