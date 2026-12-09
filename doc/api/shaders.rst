Shaders API
===========

PicoGL has **one** program primitive and **two** app-facing patterns:

* **Many programs by** :class:`~picogl.shaders.type.ShaderType` →
  :class:`~picogl.shaders.manager.ShaderManager` (ElMo, molecular viewers)
* **One program / mesh draw** → :class:`~picogl.backend.modern.core.shader.program.ShaderProgram`
  (tutorials, ``RenderWindow``), optionally wrapped by
  :class:`~picogl.backend.modern.core.pipeline.shader_pipeline.ShaderPipeline`

Prefer public imports::

   from picogl import ShaderManager, ShaderProgram, ShaderType
   from picogl.modern import ShaderPipeline

Which API should I use?
-----------------------

**Apps with a catalog of molecular / typed shaders** (atoms, bonds, ribbons, …):

.. code-block:: python

   from picogl import ShaderManager, ShaderType

   manager = ShaderManager()
   manager.initialize_shaders(shader_dir="path/to/glsl/src")
   # Or a subset:
   manager.load(ShaderType.ATOMS)
   manager.load(ShaderType.BONDS)

   if manager.use(ShaderType.ATOMS):
       manager.update_mvp_uniform(mvp)  # uploads mvp and/or mvp_matrix
       manager.set_uniform_value("zoom_scale", 1.0)

**Single mesh / tutorial GLSL directory**:

.. code-block:: python

   from picogl import ShaderProgram
   from picogl.modern import ShaderPipeline

   shader = ShaderProgram(
       shader_name="cube",
       vertex_source_file="vertex.glsl",
       fragment_source_file="fragment.glsl",
       glsl_dir="examples/glsl/tu01",
   )
   with shader:
       shader.set_mvp(mvp_matrix)
       shader.uniform("color", [1.0, 0.0, 0.0])

   # Optional Bindable wrapper for RenderPass / GLBackend:
   pipeline = ShaderPipeline(shader)
   pipeline.set_uniforms({"mvp_matrix": mvp_matrix})

``ShaderRegistry`` is deprecated; it delegates to ``ShaderManager.load`` /
``get``. Do not introduce new call sites.

Core Classes
------------

ShaderProgram
~~~~~~~~~~~~~

.. autoclass:: picogl.backend.modern.core.shader.program.ShaderProgram
   :members:
   :undoc-members:
   :show-inheritance:

The ``ShaderProgram`` class compiles, binds, and uploads uniforms for a single
GL program.

**Example**:

.. code-block:: python

   from picogl import ShaderProgram
   
   shader = ShaderProgram(
       vertex_source_file="vertex.glsl",
       fragment_source_file="fragment.glsl",
       glsl_dir="glsl/",
   )
   
   with shader:
       shader.set_mvp(mvp_matrix)
       shader.uniform("color", [1.0, 0.0, 0.0])

ShaderManager
~~~~~~~~~~~~~

.. autoclass:: picogl.shaders.manager.ShaderManager
   :members:
   :undoc-members:
   :show-inheritance:

The ``ShaderManager`` class is the canonical multi-program catalog keyed by
``ShaderType``. Applications with domain uniforms attach a
:class:`~picogl.shaders.adapter.ShaderLifecycleAdapter` (for example ElMo's
``ElmoShaderAdapter`` for fog / clipping / headlight sync)—do not fold app
state into PicoGL.

.. autoclass:: picogl.shaders.adapter.ShaderLifecycleAdapter
   :members:

**Example**:

.. code-block:: python

   from picogl import ShaderManager, ShaderType
   
   manager = ShaderManager(shader_directory="glsl/src", adapter=my_adapter)
   manager.initialize_shaders()
   # Selective load (no full catalog):
   manager.load(ShaderType.ATOMS)

   if manager.use(ShaderType.ATOMS):
       manager.update_mvp_uniform(mvp_matrix)

ShaderPipeline
~~~~~~~~~~~~~~

.. autoclass:: picogl.backend.modern.core.pipeline.shader_pipeline.ShaderPipeline
   :members:
   :undoc-members:
   :show-inheritance:

Thin :class:`~picogl.renderer.initializable.Bindable` around one
``ShaderProgram`` for modern mesh / ``RenderPass`` draws. Not a second
catalog — multi-type apps should use ``ShaderManager``.

Shader Types
------------

ShaderType
~~~~~~~~~~

.. autoclass:: picogl.shaders.type.ShaderType
   :members:
   :undoc-members:
   :show-inheritance:

The ``ShaderType`` enum names GLSL subdirectories under the shader root
(``{root}/{type}/vertex.glsl`` + ``fragment.glsl``).

**Example**:

.. code-block:: python

   from picogl import ShaderType
   
   shader = manager.get(ShaderType.ATOMS)

Shader Compilation
------------------

Compile Shaders
~~~~~~~~~~~~~~~

.. autofunction:: picogl.shaders.compile.compile_shaders

Compiles vertex and fragment shader source code into OpenGL shaders.

**Example**:

.. code-block:: python

   from picogl.shaders.compile import compile_shaders
   
   # Compile shaders
   vertex_source = """
   #version 330 core
   layout(location = 0) in vec3 position;
   uniform mat4 mvp_matrix;
   void main() {
       gl_Position = mvp_matrix * vec4(position, 1.0);
   }
   """
   
   fragment_source = """
   #version 330 core
   out vec4 color;
   uniform vec3 color_uniform;
   void main() {
       color = vec4(color_uniform, 1.0);
   }
   """
   
   shader = compile_shaders(vertex_source, fragment_source, "basic")

Load Shaders
~~~~~~~~~~~~

.. autofunction:: picogl.shaders.load.load_fragment_and_vertex_for_shader_type

Loads vertex and fragment shader source code from files.

**Example**:

.. code-block:: python

   from picogl.shaders.load import load_fragment_and_vertex_for_shader_type
   
   # Load shader files
   vertex_src, fragment_src = load_fragment_and_vertex_for_shader_type(
       "basic", "glsl/"
   )
   
   # Compile shaders
   shader = compile_shaders(vertex_src, fragment_src, "basic")

GLSL includes
~~~~~~~~~~~~~

Every PicoGL shader reader expands ``#include "…"`` / ``#include <…>`` lines
before compilation. Shared helpers typically live under a ``common/`` folder
at the shader-tree root::

   #include "common/depth_cue.glsl"

:func:`~picogl.shaders.load.load_fragment_and_vertex_for_shader_type` searches
that root automatically. Applications can also register extra roots with
:func:`~picogl.shaders.includes.add_include_dir`.

Full behaviour, search order, and troubleshooting are documented in
:doc:`../shader_includes`.

Uniform Management
------------------

Preferred API: ``ShaderProgram`` / ``ShaderManager``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Upload uniforms through :meth:`~picogl.backend.modern.core.shader.program.ShaderProgram.uniform`
(or ``ShaderManager.set_uniform_value`` / ``update_mvp_uniform`` when using a
catalog). The program must be bound first.

.. code-block:: python

   from picogl import ShaderProgram
   from picogl.shaders.uniform_names import LegacyShaderUniformName, ShaderUniformName

   with shader:
       shader.uniform("color", [1.0, 0.0, 0.0])
       shader.set_uniform("time", 0.5)  # alias for uniform()

       # Dual-name helper: uploads mvp and/or mvp_matrix when present
       shader.set_mvp(mvp_matrix)

       # Or set a specific standard name
       shader.uniform(ShaderUniformName.MVP, mvp)
       shader.uniform(LegacyShaderUniformName.MVP_MATRIX, mvp_matrix)

``ShaderProgram.uniform`` skips redundant uploads when the value is unchanged,
and no-ops if the location is ``-1`` (inactive / unused uniform).

**Via** :class:`~picogl.backend.modern.core.pipeline.shader_pipeline.ShaderPipeline`
(single-program modern mesh path):

.. code-block:: python

   from picogl.modern import ShaderPipeline

   pipeline = ShaderPipeline(shader)
   pipeline.set_uniforms({
       "mvp_matrix": mvp_matrix,
       "color": [1.0, 0.0, 0.0],
   })

Supported value shapes
~~~~~~~~~~~~~~~~~~~~~~

``ShaderProgram.uniform`` accepts scalars, sequences, and NumPy arrays.
Typical cases:

.. code-block:: python

   with shader:
       shader.uniform("mvp_matrix", mvp_matrix)       # (4, 4) matrix
       shader.uniform("normal_matrix", normal_matrix) # (3, 3) matrix
       shader.uniform("color", [1.0, 0.0, 0.0])       # vec3
       shader.uniform("position", [0.0, 0.0, 0.0, 1.0])  # vec4
       shader.uniform("time", 0.5)                    # float
       shader.uniform("texture_sampler", 0)           # int
       shader.uniform("use_texture", True)            # bool → int

Standard uniform names
~~~~~~~~~~~~~~~~~~~~~~

.. autoclass:: picogl.shaders.uniform_names.ShaderUniformName
   :members:
   :undoc-members:

.. autoclass:: picogl.shaders.uniform_names.LegacyShaderUniformName
   :members:
   :undoc-members:

ShaderUniform (low-level record)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. autoclass:: picogl.shaders.shader_uniform.ShaderUniform
   :members:
   :undoc-members:
   :show-inheritance:

:class:`~picogl.shaders.shader_uniform.ShaderUniform` is a **dataclass** that
holds a uniform's ``name``, GL ``location``, ``value``, and optional
:class:`~picogl.shaders.shader_uniform.UniformKind`. It is not constructed from
a shader object and has no ``set()`` method. Prefer
:meth:`~picogl.backend.modern.core.shader.program.ShaderProgram.uniform` for
normal uploads; use this type when you need an explicit record and
:meth:`~picogl.shaders.shader_uniform.ShaderUniform.upload`.

.. code-block:: python

   from picogl.shaders.shader_uniform import ShaderUniform, UniformKind

   loc = shader.get_uniform_location("mvp_matrix")
   uniform = ShaderUniform(
       name="mvp_matrix",
       location=loc,
       value=mvp_matrix,
       uniform_type=UniformKind.MAT4,  # optional; inferred from value if omitted
   )
   uniform.upload()  # requires a bound program; no-op if location < 0

.. autoclass:: picogl.shaders.shader_uniform.UniformKind
   :members:
   :undoc-members:

Built-in Shaders
----------------

PicoGL includes several built-in shader programs:

Basic Color Shader
~~~~~~~~~~~~~~~~~~

**Vertex Shader**:

.. code-block:: glsl

   #version 330 core
   layout(location = 0) in vec3 position;
   layout(location = 1) in vec3 color;
   
   uniform mat4 mvp_matrix;
   
   out vec3 fragment_color;
   
   void main() {
       gl_Position = mvp_matrix * vec4(position, 1.0);
       fragment_color = color;
   }

**Fragment Shader**:

.. code-block:: glsl

   #version 330 core
   in vec3 fragment_color;
   out vec4 color;
   
   void main() {
       color = vec4(fragment_color, 1.0);
   }

Texture Shader
~~~~~~~~~~~~~~

**Vertex Shader**:

.. code-block:: glsl

   #version 330 core
   layout(location = 0) in vec3 position;
   layout(location = 1) in vec2 uv;
   
   uniform mat4 mvp_matrix;
   
   out vec2 fragment_uv;
   
   void main() {
       gl_Position = mvp_matrix * vec4(position, 1.0);
       fragment_uv = uv;
   }

**Fragment Shader**:

.. code-block:: glsl

   #version 330 core
   in vec2 fragment_uv;
   
   uniform sampler2D texture0;
   
   out vec4 color;
   
   void main() {
       color = texture(texture0, fragment_uv);
   }

Lighting Shader
~~~~~~~~~~~~~~~

**Vertex Shader**:

.. code-block:: glsl

   #version 330 core
   layout(location = 0) in vec3 position;
   layout(location = 1) in vec3 normal;
   
   uniform mat4 mvp_matrix;
   uniform mat4 model_matrix;
   
   out vec3 frag_position;
   out vec3 frag_normal;
   
   void main() {
       gl_Position = mvp_matrix * vec4(position, 1.0);
       frag_position = vec3(model_matrix * vec4(position, 1.0));
       frag_normal = mat3(transpose(inverse(model_matrix))) * normal;
   }

**Fragment Shader**:

.. code-block:: glsl

   #version 330 core
   in vec3 frag_position;
   in vec3 frag_normal;
   
   uniform vec3 light_pos;
   uniform vec3 view_pos;
   uniform vec3 object_color;
   
   out vec4 color;
   
   void main() {
       vec3 norm = normalize(frag_normal);
       vec3 light_dir = normalize(light_pos - frag_position);
       
       float diff = max(dot(norm, light_dir), 0.0);
       vec3 diffuse = diff * object_color;
       
       vec3 ambient = 0.1 * object_color;
       vec3 result = ambient + diffuse;
       
       color = vec4(result, 1.0);
   }

Fallback Shaders
~~~~~~~~~~~~~~~~

PicoGL includes fallback shaders for systems with limited OpenGL support:

**Fallback Vertex Shader**:

.. code-block:: glsl

   #version 120
   attribute vec3 in_position;
   uniform mat4 mvp;
   
   void main() {
       gl_Position = mvp * vec4(in_position, 1.0);
   }

**Fallback Fragment Shader**:

.. code-block:: glsl

   #version 120
   void main() {
       gl_FragColor = vec4(1.0, 0.0, 1.0, 1.0);  // Hot pink
   }

Shader Usage
------------

Creating Shader Programs
~~~~~~~~~~~~~~~~~~~~~~~~

**From Files**:

.. code-block:: python

   from picogl import ShaderProgram
   
   # Create shader from files
   shader = ShaderProgram(
       vertex_source_file="vertex.glsl",
       fragment_source_file="fragment.glsl",
       glsl_dir="glsl/"
   )

**From Source**:

.. code-block:: python

   # Create shader from source code
   shader = ShaderProgram(
       vertex_source=vertex_source,
       fragment_source=fragment_source
   )

Using Shaders
~~~~~~~~~~~~~

**Basic Usage**:

.. code-block:: python

   # Use shader
   with shader:
       shader.uniform("mvp_matrix", mvp_matrix)
       shader.uniform("color", [1.0, 0.0, 0.0])
       # Draw calls here

**Advanced Usage**:

.. code-block:: python

   # Bind shader
   shader.bind()
   
   # Set uniforms
   shader.uniform("mvp_matrix", mvp_matrix)
   shader.uniform("model_matrix", model_matrix)
   shader.uniform("view_pos", camera_position)
   
   # Draw
   mesh.draw()
   
   # Unbind shader
   shader.unbind()

Error Handling
--------------

Shader operations include comprehensive error handling:

**Compilation Errors**: Check shader source code
**Link Errors**: Check shader program compatibility
**Uniform Errors**: Validate uniform names and types
**Context Errors**: Check OpenGL context

**Example**:

.. code-block:: python

   try:
       shader = ShaderProgram(
           vertex_source_file="vertex.glsl",
           fragment_source_file="fragment.glsl"
       )
   except ShaderCompilationError as e:
       print(f"Shader compilation error: {e}")
       # Check shader source code
   except ShaderLinkError as e:
       print(f"Shader link error: {e}")
       # Check shader compatibility
   except Exception as e:
       print(f"Unexpected error: {e}")
       # Handle gracefully

Performance Considerations
-------------------------

**Modern Shaders (OpenGL 3.3+)**:
* Best performance and features
* Full shader pipeline support
* Advanced uniform types
* Requires modern OpenGL

**Legacy Shaders (OpenGL 1.x/2.x)**:
* Compatible with older OpenGL versions
* Limited shader features
* Uses fixed function pipeline
* Good performance on older hardware

**Fallback Shaders**:
* Maximum compatibility
* Basic functionality only
* Uses immediate mode rendering
* Works on any OpenGL system

Best Practices
--------------

1. **Use appropriate shader type** for your target platform
2. **Compile shaders once** and reuse them
3. **Handle compilation errors** gracefully
4. **Use fallback shaders** for compatibility
5. **Test on multiple platforms** for compatibility

**Example**:

.. code-block:: python

   # Choose shader based on OpenGL support
   if has_modern_opengl():
       shader = ShaderProgram(
           vertex_source_file="vertex.glsl",
           fragment_source_file="fragment.glsl"
       )
   elif has_legacy_opengl():
       shader = ShaderProgram(
           vertex_source_file="legacy_vertex.glsl",
           fragment_source_file="legacy_fragment.glsl"
       )
   else:
       # Use fallback shader
       shader = ShaderProgram(
           vertex_source=fallback_vertex_source,
           fragment_source=fallback_fragment_source
       )
