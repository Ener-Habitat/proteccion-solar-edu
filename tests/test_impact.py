"""Tests del impacto estacional (charts/impact.py, F6)."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from charts.impact import _categories, impact_summary, render_impact

_SPEC = dict(wall_az=180.0, depth=0.6, window_h=1.5, window_w=1.2,
             ext_left=0.0, ext_right=0.0, offset=0.0, fin_left=0.0, fin_right=0.0)


def test_render_impact_returns_figure():
    fig = render_impact(18.85, _SPEC, year=2026)
    assert isinstance(fig, Figure)
    plt.close("all")


def test_categories_are_in_range():
    days = np.arange(1, 366, 10)
    hours = np.arange(0, 24, 1.0)
    cat = _categories(18.85, _SPEC, days, hours, 2026, 0.5)
    assert cat.shape == (len(hours), len(days))
    assert set(np.unique(cat)).issubset({0, 1, 2})


def test_night_is_always_sin_sol():
    # A medianoche (hora 0) nunca hay sol: categoría 0 en todo el año.
    days = np.arange(1, 366, 10)
    cat = _categories(18.85, _SPEC, days, np.array([0.0]), 2026, 0.5)
    assert (cat == 0).all()


def test_summary_keys_and_nonnegative():
    s = impact_summary(18.85, _SPEC, year=2026)
    assert set(s) == {"verano", "invierno"}
    for v in s.values():
        assert v["sun"] >= 0 and v["shaded"] >= 0 and v["exposed"] >= 0
        assert abs(v["shaded"] + v["exposed"] - v["sun"]) < 1e-6


def test_south_facade_low_latitude_winter_exposed():
    # Caso pedagógico: muro al sur en Temixco (lat 18.85 < 23.5). En verano el Sol pasa al
    # norte → la fachada sur casi no recibe sol; en invierno sí (sol bajo del sur).
    s = impact_summary(18.85, _SPEC, year=2026)
    assert s["invierno"]["sun"] > s["verano"]["sun"]
    assert s["invierno"]["sun"] > 6.0  # el sol invernal sí da de lleno al sur
