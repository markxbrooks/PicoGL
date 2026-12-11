"""Optional headless GL smoke tests (skipped without a usable context)."""

from __future__ import annotations

import os

import pytest


pytestmark = pytest.mark.skipif(
    os.environ.get("PICOGL_HEADLESS_GL", "0") != "1",
    reason="Set PICOGL_HEADLESS_GL=1 to enable real GL smoke tests",
)


def test_modern_binding_upload_requires_context() -> None:
    import numpy as np
    from picogl import MeshData, ModernBinding

    mesh = MeshData.from_raw(
        vertices=np.array(
            [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
            dtype=np.float32,
        ),
        colors=np.ones((3, 3), dtype=np.float32),
    )
    gpu = ModernBinding().upload(mesh)
    assert gpu is not None
    gpu.close()
