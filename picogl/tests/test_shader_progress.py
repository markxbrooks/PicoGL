"""The shader-loading progress bar works when stderr is a terminal."""

import sys

import pytest

from picogl.shaders.manager import _progress_iter


def test_progress_bar_in_a_terminal_yields_every_shader(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run from a terminal, tqdm wraps the shaders; it must accept its arguments."""
    tqdm = pytest.importorskip("tqdm")
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    pairs = [(1, "atoms"), (2, "bonds")]

    assert list(_progress_iter(pairs, desc="Shaders", total=2)) == pairs
    assert tqdm.tqdm.monitor is None


def test_without_a_terminal_the_shaders_are_returned_unwrapped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """In a GUI or IDE run there is no progress bar at all."""
    monkeypatch.setattr(sys.stderr, "isatty", lambda: False)
    pairs = [(1, "atoms")]

    assert _progress_iter(pairs, desc="Shaders", total=1) is pairs
