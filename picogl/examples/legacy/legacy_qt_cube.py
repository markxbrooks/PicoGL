"""
Qt-based Cube Renderer using PicoGL's GLBase

This example demonstrates how to create a simple cube renderer using Qt's QOpenGLWidget
through PicoGL's GLBase class. It's designed for legacy displays and systems that
prefer Qt over GLUT.

Features:
- Legacy OpenGL rendering (compatible with older systems)
- Mouse controls for rotation and zoom
- Colorful cube with vertex colors
- Qt-based window management
- Cross-platform compatibility

Requirements:
- PySide6 (Qt6)
- PyOpenGL
- NumPy
- PicoGL

Usage:
    python examples/legacy_qt_cube.py
"""

import sys

from picogl.examples.legacy.legacy_qt_cube_simple import SimpleQtCubeWidget


def main() -> int:
    """Run the Qt cube renderer."""
    print("Starting PicoGL Qt Cube Renderer...")

    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("Error: PySide6 not available")
        print("Install with: pip install PySide6")
        return 1

    app = QApplication(sys.argv)
    window = SimpleQtCubeWidget()
    window.show()

    print("Qt Cube Renderer started successfully!")
    print("   - Window: 800x600")
    print("   - Rendering: Legacy OpenGL")
    print("   - Controls: Mouse drag, wheel, keyboard")

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
