"""Renderizado de figuras (matplotlib)."""

from .coords import render_coords
from .sunpath import render_sunpath
from .window import render_window_shadow

__all__ = ["render_coords", "render_sunpath", "render_window_shadow"]
