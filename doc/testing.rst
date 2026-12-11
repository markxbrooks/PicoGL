Testing
=======

PicoGL tests live under ``picogl/tests/`` and are run with pytest.

Quick start
-----------

.. code-block:: bash

   pip install -e ".[dev]"
   python -m pytest picogl/tests -q

Canonical consolidation suite (CI)
----------------------------------

These modules cover the frozen public API and geometry lifecycle:

.. code-block:: bash

   python -m pytest \
     picogl/tests/test_public_api.py \
     picogl/tests/test_binding.py \
     picogl/tests/test_geometry_binding.py \
     picogl/tests/test_shader_pipeline.py \
     picogl/tests/test_resource_lifecycle.py \
     picogl/tests/test_headless_smoke.py \
     picogl/tests/test_legacy_renderer.py \
     picogl/tests/test_texture_renderer.py \
     picogl/tests/test_vertex_array_object.py \
     picogl/tests/test_backend_state.py

Headless OpenGL
---------------

Mocked unit tests do not require a display. Optional real-GL smoke tests are
gated:

.. code-block:: bash

   PICOGL_HEADLESS_GL=1 python -m pytest picogl/tests/test_headless_smoke.py

CI sets ``QT_QPA_PLATFORM=offscreen`` for Qt-related paths.

Layout
------

.. code-block:: text

   picogl/tests/
   ├── test_public_api.py
   ├── test_binding.py
   ├── test_geometry_binding.py
   ├── test_shader_pipeline.py
   ├── test_resource_lifecycle.py
   ├── test_headless_smoke.py
   ├── test_vertex_array_object.py
   ├── test_meshdata.py
   └── ...

Molecular / MoLib-dependent examples and tests require MoLib on ``PYTHONPATH``
and are not part of the default CI gate.
