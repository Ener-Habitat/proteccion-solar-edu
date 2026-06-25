"""Impacto estacional de la protección: mapa **fecha × hora** (paso 8).

Para cada día del año y cada hora solar, clasifica la ventana en tres estados:

- **sin sol** — de noche o con el Sol a espaldas del muro (la fachada no recibe sol directo);
- **expuesta** — el Sol incide y la protección sombrea menos de la mitad del área;
- **sombreada** — el Sol incide y la protección sombrea la mayor parte del área.

El objetivo didáctico (clima cálido mexicano): **verano sombreado, invierno asoleado**. Solo
numpy + matplotlib; usa ``solar.position`` y ``solar.shading.shaded_fraction``.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap

from solar import shading as shd
from solar.position import solar_position

# Estados (categorías del mapa) y sus colores.
_C_SINSOL = "#d4dce6"     # gris azulado — sin sol directo en la fachada
_C_EXPUESTA = "#f4b860"   # ámbar — entra el Sol (no deseable en clima cálido)
_C_SOMBRA = "#27c2d6"     # cian — la protección sombrea (color de sombra de la app)
_BG = "#e9eef4"
_TEXT = "#2f3e4d"
_GRID = "#b9c6d6"

# Días (1-based, aprox.) de fechas clave para marcar en el eje.
_MARKS = [(80, "Equinoccio\n21 mar"), (172, "Solsticio\n21 jun"),
          (266, "Equinoccio\n23 sep"), (355, "Solsticio\n21 dic")]
_MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
_MONTH_LBL = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
              "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _categories(lat, spec, days, hours, year, threshold):
    """Matriz de categorías (0 sin sol · 1 expuesta · 2 sombreada) en la malla días×horas."""
    HH, DD = np.meshgrid(hours, days, indexing="ij")        # (n_h, n_d)
    base = np.datetime64(f"{year}-01-01T00:00", "s")
    secs = (DD * 86400.0 + HH * 3600.0).astype("timedelta64[s]")
    times = base + secs                                     # lon=0 → hora solar media = UTC
    sp = solar_position(times, lat, 0.0)
    az, el = sp["azimuth"], sp["apparent_elevation"]

    frac = shd.shaded_fraction(
        az, el, spec["wall_az"], spec["depth"], spec["window_w"], spec["window_h"],
        spec.get("offset", 0.0), spec.get("ext_left", 0.0), spec.get("ext_right", 0.0),
        spec.get("fin_left", 0.0), spec.get("fin_right", 0.0))
    lit = shd.illuminated(az, el, spec["wall_az"])

    cat = np.zeros(el.shape, dtype=int)                     # 0 = sin sol
    cat[lit & (frac < threshold)] = 1                       # 1 = expuesta
    cat[lit & (frac >= threshold)] = 2                      # 2 = sombreada
    return cat


def render_impact(lat: float, spec: dict, *, year: int = 2026,
                  day_step: int = 3, hour_step: float = 0.5, threshold: float = 0.5):
    """Mapa fecha×hora del sol directo en la ventana, coloreado por estado.

    ``spec`` es el dict de la protección (mismo formato que en ``render_window_shadow``).
    ``threshold`` separa "expuesta" de "sombreada" por fracción de área sombreada.
    """
    days = np.arange(1, 366, day_step)
    hours = np.arange(0, 24 + hour_step / 2, hour_step)
    cat = _categories(lat, spec, days, hours, year, threshold)

    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    fig.patch.set_facecolor(_BG)
    ax.set_facecolor(_BG)

    cmap = ListedColormap([_C_SINSOL, _C_EXPUESTA, _C_SOMBRA])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)
    ax.pcolormesh(days, hours, cat, cmap=cmap, norm=norm, shading="nearest")

    for d, lbl in _MARKS:
        ax.axvline(d, color=_TEXT, lw=0.8, ls=":", alpha=0.7)
        ax.text(d, 24.4, lbl, ha="center", va="bottom", fontsize=7, color=_TEXT)
    ax.set_xticks(_MONTH_STARTS)
    ax.set_xticklabels(_MONTH_LBL, fontsize=8, color=_TEXT)
    ax.set_xlim(1, 365)
    ax.set_ylim(0, 24)
    ax.set_yticks(range(0, 25, 4))
    ax.set_yticklabels([f"{h:02d}:00" for h in range(0, 25, 4)], fontsize=8, color=_TEXT)
    ax.set_ylabel("Hora solar", fontsize=9, color=_TEXT)
    ax.tick_params(colors=_TEXT)
    for sp_ in ax.spines.values():
        sp_.set_color(_GRID)
    ax.axhline(12, color=_TEXT, lw=0.6, alpha=0.35)         # mediodía solar de referencia

    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for c in (_C_SINSOL, _C_EXPUESTA, _C_SOMBRA)]
    ax.legend(handles, ["Sin sol en la fachada", "Expuesta (entra el Sol)", "Sombreada"],
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, fontsize=8,
              frameon=False)
    ax.set_title("Sol directo en la ventana a lo largo del año", fontsize=10, color=_TEXT)
    fig.set_layout_engine("tight", pad=1.2)
    return fig


def impact_summary(lat: float, spec: dict, year: int = 2026) -> dict:
    """Horas/día de sol en la fachada y cuántas quedan sombreadas, en verano y en invierno.

    Devuelve, para el solsticio de verano (21 jun) y el de invierno (21 dic), un dict con
    ``sun`` (horas con sol en la fachada), ``shaded`` y ``exposed`` (horas). Resolución fina
    en hora (paso 0.1 h) para un solo día → barato.
    """
    out = {}
    hours = np.arange(0, 24, 0.1)
    for key, (m, d) in {"verano": (6, 21), "invierno": (12, 21)}.items():
        base = np.datetime64(f"{year}-{m:02d}-{d:02d}T00:00", "s")
        times = base + (hours * 3600.0).astype("timedelta64[s]")
        sp = solar_position(times, lat, 0.0)
        az, el = sp["azimuth"], sp["apparent_elevation"]
        lit = shd.illuminated(az, el, spec["wall_az"])
        frac = shd.shaded_fraction(
            az, el, spec["wall_az"], spec["depth"], spec["window_w"], spec["window_h"],
            spec.get("offset", 0.0), spec.get("ext_left", 0.0), spec.get("ext_right", 0.0),
            spec.get("fin_left", 0.0), spec.get("fin_right", 0.0))
        sun_h = float(lit.sum()) * 0.1
        shaded_h = float((lit & (frac >= 0.5)).sum()) * 0.1
        out[key] = {"sun": sun_h, "shaded": shaded_h, "exposed": sun_h - shaded_h}
    return out
