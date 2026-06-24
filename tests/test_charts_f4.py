"""Tests de las figuras y helpers de F4 (coords, facade, lecturas de los pasos 1–4)."""

from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

import app
from charts import render_coords, render_sunpath
from charts.sunpath import LAYER_ANILLOS, LAYER_RUMBOS

_LAT = 18.85
_DT = datetime(2026, 6, 21, 12, 0)


def test_render_coords_returns_figure_above_and_below_horizon():
    f1 = render_coords(120.0, 45.0)
    f2 = render_coords(120.0, -5.0)  # Sol bajo el horizonte
    assert isinstance(f1, Figure) and isinstance(f2, Figure)
    assert len(f1.axes) == 2  # planta (azimut) + perfil (elevación)
    plt.close("all")


def test_facade_adds_overlay():
    base = render_sunpath(_LAT, current_dt=_DT, layers=frozenset({LAYER_ANILLOS, LAYER_RUMBOS}))
    facade = render_sunpath(_LAT, current_dt=_DT,
                            layers=frozenset({LAYER_ANILLOS, LAYER_RUMBOS}), facade_az=270.0)
    ax_b, ax_f = base.axes[0], facade.axes[0]
    # La fachada añade un radio (línea) y un relleno (colección) del hemisferio trasero.
    assert len(ax_f.lines) > len(ax_b.lines)
    assert len(ax_f.collections) > len(ax_b.collections)
    plt.close("all")


def test_proj_layers_are_monotonic():
    stages = [app._PROJ_LAYERS[k] for k in ("1", "2", "3", "4")]
    for prev, nxt in zip(stages, stages[1:]):
        assert prev <= nxt  # cada etapa añade capas, nunca quita


def test_fmt_hm():
    assert app._fmt_hm(None) == "—"
    assert app._fmt_hm(6.5) == "06:30"
    assert app._fmt_hm(12.0) == "12:00"
    assert app._fmt_hm(17.999) == "18:00"  # redondeo de 59.94 min → 18:00


def test_leer_md_facade_lit_logic():
    # Sol al Sur (180°), fachada al Sur (180°): iluminada.
    lit = app._leer_md({"azimuth": 180.0, "apparent_elevation": 60.0}, 180.0)
    assert "Sí" in lit
    # Sol al Sur, fachada al Norte (0°): a espaldas del muro.
    back = app._leer_md({"azimuth": 180.0, "apparent_elevation": 60.0}, 0.0)
    assert "No" in back
    # Sol bajo el horizonte.
    night = app._leer_md({"azimuth": 180.0, "apparent_elevation": -3.0}, 180.0)
    assert "horizonte" in night


def test_eventos_md_polar_night():
    msg = app._eventos_md({"polar_night": True})
    assert "Noche polar" in msg
