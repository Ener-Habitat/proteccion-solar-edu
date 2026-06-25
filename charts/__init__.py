"""Renderizado de figuras (matplotlib)."""

from .coords import render_coords
from .impact import impact_summary, render_impact
from .sunpath import render_sunpath
from .window import render_window_shadow

__all__ = ["impact_summary", "render_coords", "render_impact", "render_sunpath",
           "render_window_shadow"]
