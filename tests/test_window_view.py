"""Tests del alzado visto desde el exterior (charts/window.py)."""

from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from charts import render_window_shadow
from solar import shading as shd
from solar.geometry import sun_at

# Caso iluminado: muro al sur (180°), 21-dic mediodía en Temixco (Sol casi de frente).
_SUN = sun_at(datetime(2026, 12, 21, 12), 18.85, 0.0)


def _texts(fig):
    return [t.get_text() for t in fig.axes[0].texts]


def test_alzado_caption_is_exterior():
    fig = render_window_shadow(180, 0.6, 1.5, 1.2, 0.0, _SUN["azimuth"], _SUN["apparent_elevation"])
    assert any("vista desde el exterior" in t for t in _texts(fig))
    assert not any("desde el interior" in t for t in _texts(fig))
    assert isinstance(fig, Figure)
    plt.close("all")


def test_south_wall_exterior_labels_west_left_east_right():
    # Mirando un muro SUR desde afuera (de cara al norte): el Oeste queda a la izquierda y el
    # Este a la derecha (espejo de la vista interior).
    fig = render_window_shadow(180, 0.6, 1.5, 1.2, 0.0, _SUN["azimuth"], _SUN["apparent_elevation"])
    texts = _texts(fig)
    assert "O ←" in texts       # borde izquierdo = Oeste
    assert "→ E" in texts       # borde derecho = Este
    plt.close("all")


def test_mirror_is_display_only_fraction_unchanged():
    # El espejo es solo de presentación: el % sombreado (física) no cambia con la vista.
    az, el = _SUN["azimuth"], _SUN["apparent_elevation"]
    frac = shd.shaded_fraction(az, el, 180, 0.6, 1.2, 1.5, 0.0, 0.5, 0.0)
    _X, _Y, blocked = shd.window_shade_grid(180, 0.6, 1.2, 1.5, 0.0, 0.5, 0.0, az, el)
    # La malla del alzado y la fracción exacta coinciden razonablemente (la vista no las altera).
    assert abs(blocked.mean() - frac) < 0.05
    # Y renderiza sin error en una configuración asimétrica (extensión + aleta de un lado).
    fig = render_window_shadow(180, 0.6, 1.5, 1.2, 0.0, az, el, ext_left=0.5, fin_left=0.3)
    assert isinstance(fig, Figure)
    plt.close("all")


def test_west_wall_exterior_labels():
    # Muro al PONIENTE (270°) visto desde afuera: izquierda = wall+90 = 0° = N, derecha = S.
    fig = render_window_shadow(270, 0.6, 1.5, 1.2, 0.0, _SUN["azimuth"], _SUN["apparent_elevation"])
    texts = _texts(fig)
    assert "N ←" in texts
    assert "→ S" in texts
    plt.close("all")
