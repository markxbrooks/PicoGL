"""CPU-side mesh arrays used by geometry builders."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional

import numpy as np
from picogl.backend.gl.enums import GLDrawMode
from picogl.renderer.draw_spec import MeshDrawInfo
from picogl.renderer.meshdata import MeshData, PNCPart


@dataclass(frozen=True, slots=True)
class MeshArrays:
    """Immutable NumPy arrays for positions, normals, colors, and indices.

    Geometry producers return this type. Color is optional: atom/bond
    geometry typically omits it, and :class:`~picogl.renderer.molecular.atoms.AtomsMesh`
    / :class:`~picogl.renderer.molecular.bonds.BondsMesh` attach it later.
    Primitive mode is not stored here; :meth:`as_meshdata` supplies
    :class:`~picogl.renderer.draw_spec.MeshDrawInfo`.

    Texture coordinates are optional too, and come last so that every
    existing keyword construction keeps working. Untextured producers --
    atom, bond and sphere geometry -- leave them out.
    """

    positions: np.ndarray
    normals: np.ndarray
    colors: Optional[np.ndarray] = None
    indices: Optional[np.ndarray] = None
    texcoords: Optional[np.ndarray] = None

    def __post_init__(self) -> None:
        positions = np.asarray(self.positions, dtype=np.float32)
        normals = np.asarray(self.normals, dtype=np.float32)

        if positions.ndim != 2 or positions.shape[1] != 3:
            raise ValueError("positions must have shape (N, 3)")

        if normals.shape != positions.shape:
            raise ValueError("normals must have shape (N, 3)")

        colors = None
        if self.colors is not None:
            colors = np.asarray(self.colors, dtype=np.float32)
            if colors.shape == (3,):
                colors = np.broadcast_to(colors, positions.shape).copy()
            elif colors.shape != positions.shape:
                raise ValueError("colors must have shape (3,) or (N, 3)")

        indices = None
        if self.indices is not None:
            indices = np.asarray(self.indices, dtype=np.uint32)
            if indices.ndim != 1:
                raise ValueError("indices must have shape (M,)")
            n_vertices = int(positions.shape[0])
            if indices.size and np.any(indices >= n_vertices):
                raise ValueError("indices contain out-of-range vertex references")

        texcoords = None
        if self.texcoords is not None:
            texcoords = np.asarray(self.texcoords, dtype=np.float32)
            if texcoords.ndim != 2 or texcoords.shape[1] != 2:
                raise ValueError("texcoords must have shape (N, 2)")
            if texcoords.shape[0] != positions.shape[0]:
                raise ValueError("texcoords must carry one UV per vertex")

        object.__setattr__(self, "positions", positions)
        object.__setattr__(self, "normals", normals)
        object.__setattr__(self, "colors", colors)
        object.__setattr__(self, "indices", indices)
        object.__setattr__(self, "texcoords", texcoords)

    @property
    def indexed(self) -> bool:
        """Whether this mesh carries an index buffer."""
        return self.indices is not None

    @property
    def textured(self) -> bool:
        """Whether this mesh carries texture coordinates."""
        return self.texcoords is not None

    @classmethod
    def from_pnc(
        cls,
        part: PNCPart,
        *,
        indices: Optional[np.ndarray] = None,
    ) -> "MeshArrays":
        """Build :class:`MeshArrays` from a :data:`~picogl.renderer.meshdata.PNCPart`.

        :param part: ``(positions, normals, colors)``
        :param indices: Optional element buffer
        :return: New MeshArrays value
        """
        positions, normals, colors = part
        return cls(
            positions=positions,
            normals=normals,
            colors=colors,
            indices=indices,
        )

    def as_pnc(self) -> PNCPart:
        """Return ``(positions, normals, colors)``.

        :raises ValueError: When colors are missing
        """
        if self.colors is None:
            raise ValueError("MeshArrays.as_pnc requires colors")
        return self.positions, self.normals, self.colors

    def with_colors(self, colors: np.ndarray) -> MeshArrays:
        """Return a copy with *colors* replacing the current color array.

        Parameters
        ----------
        colors
            RGB triples with shape ``(3,)`` or ``(N, 3)``.

        Returns
        -------
        MeshArrays
            New value with the same positions, normals, and indices.
        """
        return replace(self, colors=colors)

    def as_meshdata(
        self,
        *,
        mode: GLDrawMode = GLDrawMode.TRIANGLES,
        indexed: bool | None = None,
        elements_per_item: int | None = None,
        vertices_per_item: int | None = None,
    ) -> MeshData:
        """Convert these arrays into renderable :class:`~picogl.renderer.meshdata.MeshData`.

        Parameters
        ----------
        mode
            Primitive mode. Defaults to triangles so unindexed geometry is
            not inferred as points.
        indexed
            Whether drawing uses an element buffer. Defaults to
            :attr:`indexed`.
        elements_per_item
            Indices (or vertices, when unindexed) per logical item.
        vertices_per_item
            Vertices per logical item, used when expanding per-item
            attributes.

        Returns
        -------
        MeshData
            CPU mesh with ``draw_info`` built from *mode* and the layout
            arguments.
        """
        if indexed is None:
            indexed = self.indexed
        return MeshData(
            vertices=self.positions,
            normals=self.normals,
            texcoords=self.texcoords,
            colors=self.colors,
            indices=self.indices,
            draw_info=MeshDrawInfo(
                mode=mode,
                indexed=indexed,
                elements_per_item=elements_per_item,
                vertices_per_item=vertices_per_item,
            ),
        )
