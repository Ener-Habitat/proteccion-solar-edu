"""Tests del render por capas de la carta solar (charts/sunpath.py, F2)."""

from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from charts.sunpath import (
    ALL_LAYERS,
    LAYER_ANILLOS,
    LAYER_REFERENCIA,
    LAYER_RUMBOS,
    LAYER_SOL,
    render_sunpath,
)

_LAT = 18.85  # Temixco
_DT = datetime(2026, 6, 21, 12, 0)  # mediodía solsticio: Sol bien sobre el horizonte


def _fig_ax(**kw):
    fig = render_sunpath(_LAT, current_dt=_DT, **kw)
    return fig, fig.axes[0]


def test_default_is_all_layers_and_returns_figure():
    fig_default, ax_default = _fig_ax()
    fig_all, ax_all = _fig_ax(layers=ALL_LAYERS)
    assert isinstance(fig_default, Figure)
    # layers=None equivale a TODAS las capas (retrocompatibilidad).
    assert len(ax_default.lines) == len(ax_all.lines)
    assert len(ax_default.lines) > 0
    plt.close("all")


def test_empty_layers_draws_only_the_base():
    _fig, ax = _fig_ax(layers=frozenset())
    # Sin capas: ni analema, ni referencia, ni día, ni Sol → sin curvas.
    assert len(ax.lines) == 0
    # Tampoco anillos de elevación (sin radios graduados).
    assert len(ax.get_yticks()) == 0
    plt.close("all")


def test_rings_layer_toggles_elevation_grid():
    _f1, ax_with = _fig_ax(layers=frozenset({LAYER_ANILLOS}))
    _f2, ax_without = _fig_ax(layers=frozenset({LAYER_RUMBOS}))
    assert len(ax_with.get_yticks()) > 0
    assert len(ax_without.get_yticks()) == 0
    plt.close("all")


def test_single_layer_adds_curves():
    _f0, ax_base = _fig_ax(layers=frozenset())
    _f1, ax_ref = _fig_ax(layers=frozenset({LAYER_REFERENCIA}))
    _f2, ax_sun = _fig_ax(layers=frozenset({LAYER_SOL}))
    assert len(ax_ref.lines) > len(ax_base.lines)
    assert len(ax_sun.lines) > 0  # Sol sobre el horizonte → halo + punto
    plt.close("all")


def test_unknown_layer_name_is_ignored_not_crash():
    fig = render_sunpath(_LAT, current_dt=_DT, layers=frozenset({"no-existe"}))
    assert isinstance(fig, Figure)
    assert len(fig.axes[0].lines) == 0
    plt.close("all")
