"""``glGetIntegerv`` wrappers.

PyOpenGL answers some ``pname`` values with a scalar and others with a numpy
array, so a caller that wants a number has to narrow the result itself.
:func:`gl_get_integer` does that once, here.
"""

from typing import Any

from OpenGL.GL import glGetIntegerv


def gl_get_integerv(val) -> Any:
    """Read an integer parameter, in whatever shape the binding returns it.

    :param val: The ``pname`` to read
    :return: A scalar or an array, depending on the parameter
    """
    return glGetIntegerv(val)


def gl_get_integer(val) -> int:
    """Read a single-valued integer parameter.

    Narrows whatever the binding returns, so the result is an ``int`` however
    the parameter happened to come back.

    :param val: The ``pname`` to read, which must be single-valued
    :return: Its value
    :raises TypeError: If the parameter returned more than one value
    """
    return as_int(gl_get_integerv(val))


def as_int(result: Any) -> int:
    """Narrow a ``glGetIntegerv`` result to a single ``int``.

    :param result: What the binding returned
    :return: The single value it holds
    :raises TypeError: If it holds anything other than one value
    """
    try:
        length = len(result)
    except TypeError:
        return int(result)

    if length != 1:
        raise TypeError(
            f"Expected a single-valued GL parameter, got {length} values"
        )
    return int(result[0])
