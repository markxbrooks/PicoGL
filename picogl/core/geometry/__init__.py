"""Pure geometry helpers.

Each primitive is generated the same way: a frozen ``*GeometrySpec`` of
parameters, a ``*Mesh`` builder that derives counts and calls the producer,
and a free function for callers that would rather pass arguments. All of
them return :class:`~picogl.renderer.mesh_arrays.MeshArrays` centered on
the origin, with ``z`` as the axis of revolution, and none of them touch
OpenGL.
"""

from picogl.core.geometry.cone import (
    ConeGeometrySpec,
    ConeMesh,
    cone_mesh,
)
from picogl.core.geometry.cylinder import (
    CylinderGeometrySpec,
    CylinderMesh,
    cylinder_mesh,
)
from picogl.core.geometry.revolution import (
    CapArrays,
    build_cap,
    ring_angles,
)
from picogl.core.geometry.tube import (
    DEFAULT_TUBE_RADIUS,
    TubeGeometrySpec,
    TubeMesh,
    elements_per_tube,
    tube_mesh,
    valid_tubes,
    vertices_per_tube,
)
from picogl.core.geometry.sphere import (
    SphereGeometrySpec,
    SphereMesh,
    generate_ring,
    iter_longitudes,
    latitude_for_stack,
    sphere_mesh,
)

__all__ = [
    "DEFAULT_TUBE_RADIUS",
    "CapArrays",
    "ConeGeometrySpec",
    "ConeMesh",
    "CylinderGeometrySpec",
    "CylinderMesh",
    "SphereGeometrySpec",
    "SphereMesh",
    "TubeGeometrySpec",
    "TubeMesh",
    "build_cap",
    "cone_mesh",
    "cylinder_mesh",
    "elements_per_tube",
    "generate_ring",
    "iter_longitudes",
    "latitude_for_stack",
    "ring_angles",
    "sphere_mesh",
    "tube_mesh",
    "valid_tubes",
    "vertices_per_tube",
]
