"""
ShaderManager
=============

Canonical multi-program catalog keyed by :class:`~picogl.shaders.type.ShaderType`.

Example Usage
=============
Illustrative only (needs an OpenGL context and a GLSL tree)::

    from picogl import ShaderManager, ShaderType

    manager = ShaderManager(adapter=my_lifecycle_adapter)  # optional
    manager.initialize_shaders(shader_dir="path/to/glsl/src")

    # Or load a subset:
    manager.load(ShaderType.ATOMS)
    manager.load(ShaderType.BONDS)

    if manager.use(ShaderType.ATOMS):
        manager.update_mvp_uniform(mvp_matrix)
        manager.set_uniform_value("zoom_scale", 1.0)


File layout
===========
Under the shader root (or ``root/src/``)::

    {shader_type}/vertex.glsl
    {shader_type}/fragment.glsl
    common/...   # optional ``#include`` fragments
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional, Tuple, Union

import numpy as np
from picogl.backend.gl.api.shader import gl_get_uniform_location
from picogl.backend.modern.core.shader.context import (
    current_qt_context,
    gl_context_available,
    qt_context_identity,
)
from picogl.backend.modern.core.shader.program import ShaderProgram
from picogl.backend.modern.core.uniform.location_value import set_uniform_location_value
from picogl.backend.modern.core.uniform.mvp import shader_uniform_set_mvp
from picogl.globals import PICOGL_SHADER_SRC_DIRECTORY, SHADER_SRC_DIRECTORY
from picogl.shaders.adapter import ShaderLifecycleAdapter
from picogl.shaders.compile import compile_shaders
from picogl.shaders.generate import generate_shader_programs
from picogl.shaders.load import (
    load_fragment_and_vertex_for_shader_type,
    load_shader_source_string,
)
from picogl.shaders.type import ShaderType
from pyglm import glm

from decologr import Decologr as log

SILENT_SHADER = True


def _progress_iter(
    pairs: Iterable[Tuple[int, ShaderType]], *, desc: str, total: int
) -> Iterable[Tuple[int, ShaderType]]:
    """Optional tqdm in real terminals only; GUI apps use plain iteration (no monitor thread)."""
    import sys

    # tqdm spawns a background monitor thread; mixing that with Qt + gl init has
    # caused segfaults when stderr is not a TTY (IDE / GUI runs).
    if not sys.stderr.isatty():
        return pairs
    try:
        from tqdm.rich import tqdm
    except ImportError:
        try:
            from tqdm import tqdm
        except ImportError:
            return pairs
    # ``monitor_interval`` is a class attribute, not a constructor argument:
    # passed as an argument, tqdm raises TqdmKeyError and shader set-up fails.
    # Zero stops tqdm from starting its monitor thread.
    tqdm.monitor_interval = 0
    return tqdm(
        pairs,
        desc=desc,
        total=total,
        unit="shader",
        leave=False,
    )


@dataclass
class ShaderManager:
    """
    Canonical multi-program catalog keyed by :class:`~picogl.shaders.type.ShaderType`.

    Owns load / bind / uniform / MVP for typed shader sets. Application-specific
    behaviour (fog, clipping, UI state) belongs on an optional
    :class:`~picogl.shaders.adapter.ShaderLifecycleAdapter`, not in this class.

    Attributes:
        shaders: Loaded programs mapped by ShaderType.
        fallback_shader: Fallback program when a type fails to load.
        default_shader_type: Type used by :meth:`use_default_shader`.
        current_shader_type: Currently active shader type.
        current_shader: Currently bound :class:`~picogl.backend.modern.core.shader.program.ShaderProgram`.
        current_shader_program: OpenGL program id of the current shader.
        shader_directory: Root directory for shader sources.
        fallback_shader_directory: Optional fallback source root.
        adapter: Optional lifecycle hooks for app-specific uniforms / caches.
    """

    shaders: Dict[ShaderType, ShaderProgram] = field(default_factory=dict)
    fallback_shader: Optional[ShaderProgram] = None
    default_shader_type: ShaderType = ShaderType.DEFAULT
    current_shader_type: ShaderType = ShaderType.DEFAULT
    current_shader: Optional[ShaderProgram] = None
    current_shader_program: Optional[int] = None
    _initialized: bool = False
    _initializing: bool = False
    #: Native Qt context the cached programs were compiled in, if known.
    _context_identity: Optional[Tuple[str, int]] = None
    shader_directory: str = ""
    fallback_shader_directory: str = ""
    adapter: Optional[ShaderLifecycleAdapter] = None

    def _notify(self, method_name: str, *args: Any, **kwargs: Any) -> None:
        """Invoke *method_name* on :attr:`adapter` when present and callable."""
        adapter = self.adapter
        if adapter is None:
            return
        method = getattr(adapter, method_name, None)
        if callable(method):
            method(self, *args, **kwargs)

    def _notify_program_bound(
        self, shader_program: ShaderProgram, previous_program_id: Optional[int]
    ) -> None:
        self._notify(
            "on_program_bound",
            shader_program,
            previous_program_id=previous_program_id,
        )

    def use_shader_program(self, shader_program: ShaderProgram) -> None:
        """
        use_shader_program

        :param shader_program: PicoGLShader
        :return: None
        Bind the given shader shader_program and update current_shader/shader_program ID
        """
        if not self._initialized and not self._initializing:
            self.initialize_shaders()
        if not shader_program:
            log.error(
                "❌ Cannot bind: shader_program is None or invalid", scope="load_shader"
            )
            return
        previous_program_id = self.current_shader_program
        try:
            shader_program.bind()
            self.current_shader = shader_program
            self.current_shader_program = shader_program.program
            self._notify_program_bound(shader_program, previous_program_id)
        except RuntimeError as ex:
            log.warning(
                f"Shader bind skipped: {ex}",
                scope="load_shader",
            )
        except Exception as ex:
            log.error(
                f"❌ Failed to bind shader shader_program: {ex}", scope="load_shader"
            )

    def bind(self, shader_program: ShaderProgram) -> None:
        """
        bind

        :param shader_program: ShaderProgram
        :return: None
        """
        previous_program_id = self.current_shader_program
        shader_program.bind()
        self.current_shader = shader_program
        self.current_shader_program = shader_program.program
        self._notify_program_bound(shader_program, previous_program_id)

    def unbind(self) -> None:
        """
        unbind

        :return: None
        """
        from OpenGL.GL import glUseProgram

        glUseProgram(0)
        self.current_shader = None
        self.current_shader_program = None

    def used_fallback_for(self, shader_type: ShaderType) -> bool:
        """Return whether *shader_type* is currently the shared fallback program.

        Failed loads still occupy ``shaders[shader_type]``; they point at
        :attr:`fallback_shader` rather than being omitted from the map.

        :param shader_type: Shader type to query
        :return: ``True`` when that entry is the fallback program
        """
        shader = self.shaders.get(shader_type)
        return (
            shader is not None
            and self.fallback_shader is not None
            and shader is self.fallback_shader
        )

    def get_shader_type(
        self, shader_type: ShaderType
    ) -> Optional[ShaderProgram | ShaderProgram]:
        """
        Return the shader shader_program for the given ShaderType, loading if necessary.
        """
        cached = self.shaders.get(shader_type)
        if cached is not None:
            return cached
        if shader_type not in self.shaders:
            shader_number = list(ShaderType).index(shader_type)
            self.load_shader(shader_type, shader_number)
            return self.shaders.get(shader_type)
        return None

    def use_shader_type(
        self,
        shader_type: ShaderType,
        mvp_matrix: np.ndarray | glm.mat4 = None,
        zoom_scale: int | float = None,
    ) -> bool:
        """
        Load (if needed) and bind the shader of the given type.

        Returns True when the program is bound in the current gl context.
        """
        if not self._initialized and not self._initializing:
            self.initialize_shaders()
        shader = self.get_shader_type(shader_type)
        if not shader:
            log.error(
                f"❌ Shader type {shader_type} could not be loaded or bound.",
                scope=self.__class__.__name__,
            )
            return False
        self.use_shader_program(shader)
        if self.current_shader is not shader:
            return False
        self.current_shader_type = shader_type
        if mvp_matrix is not None:
            self.update_mvp_uniform(mvp_matrix=mvp_matrix)
        if zoom_scale is not None:
            if self.current_shader_type == ShaderType.ATOMS:
                loc = gl_get_uniform_location(self.current_shader.program, "zoom_scale")
                if loc != -1:
                    set_uniform_location_value(loc, zoom_scale)
        return True

    def use(self, shader_type: ShaderType) -> Optional[ShaderProgram]:
        """
        Bind *shader_type* without uploading MVP or other draw uniforms.

        Returns the bound program, or ``None`` if bind failed.
        """
        if self.use_shader_type(shader_type):
            return self.current_shader
        return None

    def update_mvp_uniform(self, mvp_matrix: np.ndarray | glm.mat4) -> None:
        """Upload MVP to ``mvp`` and/or ``mvp_matrix`` on the current program.

        :param mvp_matrix: Model-view-projection matrix
        :return: None
        """
        if self.current_shader is None:
            return
        shader_uniform_set_mvp(
            shader_program=self.current_shader.program, mvp_matrix=mvp_matrix
        )

    def set_uniform_value(
        self,
        uniform_name: str,
        uniform_value: Union[
            float, int, glm.vec2, glm.vec3, glm.vec4, glm.mat4, np.ndarray
        ],
    ) -> None:
        """
        set_uniform_value

        :param uniform_name: str
        :param uniform_value: Union[float, int, glm.vec2, glm.vec3, glm.vec4, glm.mat4, np.ndarray]
        :return: None
        """
        if not self.current_shader:
            raise RuntimeError("No current shader")
        # Cached upload path shared with ShaderProgram.uniform / set_uniform.
        self.current_shader.uniform(uniform_name, uniform_value)

    def use_default_shader(self, mvp_matrix: np.ndarray | glm.mat4 = None) -> None:
        """
        use_default_shader

        :param mvp_matrix: np.ndarray | glm.mat4
        :return:
        Bind the default shader type.
        """
        if not self._initialized and not self._initializing:
            self.initialize_shaders()
        self.use_shader_type(
            shader_type=self.default_shader_type, mvp_matrix=mvp_matrix
        )

    def initialize_shaders(
        self,
        shader_dir: str = None,
        *,
        on_shader_loaded: Optional[Callable[[int, int, ShaderType], None]] = None,
    ):
        """Initialize src and mark gl state as ready."""
        # Load src into the manager. If caller does not provide a directory,
        # keep an existing shader_directory or default to PicoGL's packaged src root.
        if shader_dir:
            target_dir = str(shader_dir)
        elif self.shader_directory:
            target_dir = str(self.shader_directory)
        else:
            target_dir = str(PICOGL_SHADER_SRC_DIRECTORY)

        current_identity = qt_context_identity(current_qt_context())
        if self.shaders and self._compiled_in_another_context(current_identity):
            # Qt recreates a widget's context (e.g. when it is first shown or
            # reparented) and calls initializeGL again. The old programs died
            # with their context, so forget them and compile afresh.
            log.message(
                "OpenGL context changed; recompiling shader programs",
                scope="load_shader",
            )
            self.forget_shaders()
            self._initialized = False

        if self._initialized:
            if target_dir == str(self.shader_directory):
                return
            self.release_shaders()
            self._initialized = False

        if not gl_context_available():
            log.warning(
                "ShaderManager.initialize_shaders deferred: no current OpenGL context. "
                "Load shaders from initializeGL / paintGL after the gl widget context is current.",
                scope="load_shader",
            )
            return

        if self._initializing:
            return

        self._initializing = True
        try:
            self.shader_directory = target_dir
            self._context_identity = current_identity
            self._notify("on_catalog_reset")

            failed = []
            shader_pairs = list(enumerate(ShaderType))
            n = len(shader_pairs)
            for shader_number, shader_type in _progress_iter(
                shader_pairs, desc="Shader programs", total=n
            ):
                log.message(
                    f"Loading shader type: '{shader_type.value} from {self.shader_directory}'",
                    silent=True,
                    scope="load_shader",
                )
                self.load_shader(shader_type, shader_number)
                if on_shader_loaded is not None:
                    try:
                        on_shader_loaded(shader_number, n, shader_type)
                    except Exception:
                        pass
                if self.shaders[shader_type] is self.fallback_shader:
                    failed.append(shader_type)

            if failed:
                log.warning(
                    f"⚠️ Shader fallback used for: {', '.join(st.value for st in failed)}",
                    scope="load_shader",
                )

            log.message(
                "✅ Shader sources loaded (including fallback where needed).",
                scope="load_shader",
                silent=True,
            )
            default_shader = self.shaders.get(self.default_shader_type)
            if default_shader is None:
                default_shader = self.get_shader_type(self.default_shader_type)
            if default_shader:
                self.use_shader_program(default_shader)
                if self.current_shader is default_shader:
                    self.current_shader_type = self.default_shader_type
                    self._initialized = True
            if not self._initialized:
                log.error(
                    "ShaderManager: default shader could not be bound; "
                    "modern rendering will stay disabled until gl init succeeds.",
                    scope="load_shader",
                )
        finally:
            self._initializing = False

    def load_shader(self, shader_type: str, shader_number: int) -> None:
        """
        load_shader

        :param shader_number: Shader Number
        :param shader_type: ShaderType
        :return: None
        """
        if not gl_context_available():
            log.warning(
                f"Cannot compile shader {shader_type}: no current OpenGL context",
                scope="load_shader",
            )
            return
        old_program = self.shaders.get(shader_type)
        old_program_id = getattr(old_program, "program", None)
        try:
            log.message(
                f"Loading shaders from {self.shader_directory}",
                silent=True,
                scope="load_shader",
            )
            vertex_src, fragment_src = load_fragment_and_vertex_for_shader_type(
                shader_type.value, self.shader_directory
            )
            picogl_shader_program = generate_shader_programs(
                vertex_src, fragment_src, shader_type
            )
            if picogl_shader_program:
                log.message(
                    f"[{shader_number}/{len(ShaderType)}] ✅ Shader type `{shader_type}` compiled and registered",
                    scope=self.__class__.__name__,
                    silent=True,
                )
                self.shaders[shader_type] = picogl_shader_program
            else:
                log.warning(f"⚠️ Falling back for {shader_type}", scope="load_shader")
                self._ensure_fallback()
                self.shaders[shader_type] = self.fallback_shader
        except Exception as ex:
            log.warning(
                f"⚠️ Shader load failed for shader number {shader_number}, type {shader_type} directory {self.shader_directory}: {ex}",
                scope="load_shader",
            )
            self._ensure_fallback()
            self.shaders[shader_type] = self.fallback_shader
        self._notify("on_shader_replaced", shader_type, old_program_id)

    def _fallback_shader_sources(self) -> tuple[str, str]:
        """Resolve fallback GLSL from the active shader root, then PicoGL defaults."""
        if self.shader_directory:
            base = Path(self.shader_directory)
            root = base / "src" if (base / "src").is_dir() else base
            fallback_dir = root / "fallback"
            vert_path = fallback_dir / "vertex.glsl"
            frag_path = fallback_dir / "fragment.glsl"
            if vert_path.is_file() and frag_path.is_file():
                return (
                    load_shader_source_string(str(vert_path)),
                    load_shader_source_string(str(frag_path)),
                )
        return (
            load_shader_source_string("fallback_vertex.glsl", SHADER_SRC_DIRECTORY),
            load_shader_source_string("fallback_fragment.glsl", SHADER_SRC_DIRECTORY),
        )

    def _ensure_fallback(self):
        """
        _ensure_fallback

        :return: None
        """
        if self.fallback_shader is None:
            try:
                vert, frag = self._fallback_shader_sources()
                self.fallback_shader = compile_shaders(vert, frag, "fallback")
                log.message(
                    "✅ Fallback shader_manager.current_shader_program compiled",
                    silent=True,
                    scope="load_shader",
                )
            except Exception as ex:
                log.error(
                    f"❌ Fallback shader_manager.current_shader_program setup failed: {ex}"
                )

    def get(self, shader_type: ShaderType) -> Optional[ShaderProgram | ShaderProgram]:
        """Return a previously loaded program for *shader_type*, or ``None``."""
        return self.shaders.get(shader_type)

    def load(self, shader_type: ShaderType) -> Optional[ShaderProgram]:
        """Load and compile a single *shader_type* without initializing the full catalog.

        Unlike :meth:`initialize_shaders`, this does not iterate every
        :class:`~picogl.shaders.type.ShaderType`. On failure the type is not
        registered (no fallback), matching the former ``ShaderRegistry`` behaviour.

        :param shader_type: Shader type to compile
        :return: Compiled program, or ``None`` on failure
        """
        if not self.shader_directory:
            self.shader_directory = str(PICOGL_SHADER_SRC_DIRECTORY)
        if not gl_context_available():
            log.warning(
                f"Cannot compile shader {shader_type}: no current OpenGL context",
                scope="load_shader",
            )
            return None
        cached = self.shaders.get(shader_type)
        if cached is not None and cached is not self.fallback_shader:
            return cached
        old_program_id = getattr(cached, "program", None)
        try:
            vertex_src, fragment_src = load_fragment_and_vertex_for_shader_type(
                shader_type.value, self.shader_directory
            )
            if not isinstance(vertex_src, str) or not isinstance(fragment_src, str):
                raise TypeError(
                    f"Expected GLSL source strings for {shader_type}, "
                    f"got {type(vertex_src)} / {type(fragment_src)}"
                )
            program = compile_shaders(
                vertex_src, fragment_src, shader_name=shader_type.value
            )
            if program:
                self.shaders[shader_type] = program
                self._initialized = True
                if self._context_identity is None:
                    self._context_identity = qt_context_identity(current_qt_context())
                self._notify("on_shader_replaced", shader_type, old_program_id)
            return program
        except Exception as ex:
            log.error(
                f"❌ Failed to load shader {shader_type}: {ex}",
                scope="load_shader",
            )
            return None

    def has(self, shader_type: ShaderType) -> bool:
        """Return whether *shader_type* is registered."""
        return shader_type in self.shaders

    def _compiled_in_another_context(
        self, current_identity: Optional[Tuple[str, int]]
    ) -> bool:
        """Whether the cached programs belong to a context other than the current one."""
        return (
            self._context_identity is not None
            and current_identity is not None
            and current_identity != self._context_identity
        )

    def forget_shaders(self) -> None:
        """Drop cached programs without GL calls, after their context is gone.

        Deleting them from the new context could free an unrelated program
        that happens to share an id.
        """
        self.shaders.clear()
        self.fallback_shader = None
        self.current_shader = None
        self.current_shader_program = None
        self._context_identity = None
        self._notify("on_catalog_reset")

    def release_shaders(self):
        """
        release_shaders

        :return: None
        """
        for key, shader in self.shaders.items():
            try:
                shader.release()
            except (Exception,):
                pass
        self.shaders.clear()
        if self.fallback_shader:
            try:
                self.fallback_shader.release()
            except (Exception,):
                pass
            self.fallback_shader = None
        self._notify("on_catalog_reset")
