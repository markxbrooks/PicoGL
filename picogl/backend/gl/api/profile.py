"""
Context profile queries.

A Core profile removes the fixed-function pipeline and the capabilities that
went with it. Enabling one of those is ``GL_INVALID_ENUM``, so draw code has to
know which profile it is running under.
"""

from OpenGL import platform
from OpenGL.GL import GL_CONTEXT_CORE_PROFILE_BIT, GL_CONTEXT_PROFILE_MASK, glGetIntegerv

#: Profile per GL context. The query needs GL 3.2 and forces a sync, so the
#: answer is cached for as long as the context lives.
_IS_CORE: dict[int, bool] = {}


def is_core_profile() -> bool:
    """Return whether the current context is a Core profile.

    ``GL_CONTEXT_PROFILE_MASK`` arrived in GL 3.2; an older context rejects the
    query, and such a context is a compatibility one by definition.

    :return: True for a Core profile, False for compatibility or pre-3.2
    """
    context = platform.PLATFORM.GetCurrentContext()
    try:
        return _IS_CORE[context]
    except KeyError:
        pass
    try:
        mask = int(glGetIntegerv(GL_CONTEXT_PROFILE_MASK))
        core = bool(mask & GL_CONTEXT_CORE_PROFILE_BIT)
    except Exception:
        core = False
    _IS_CORE[context] = core
    return core
