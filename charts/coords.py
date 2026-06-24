"""Diagrama didáctico de coordenadas solares (paso 1).

Dos vistas que separan los dos ángulos con que ubicamos al Sol:

- **Azimut** — vista en planta (brújula): rumbo medido desde el Norte, en sentido horario.
- **Elevación** α — vista de perfil: altura del Sol sobre el horizonte.

Solo numpy + matplotlib; la interactividad la dan los inputs reactivos de Shiny.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Paleta alineada al tema "pizarra" de charts/sunpath.py.
_BG = "#e9eef4"
_GRID = "#b9c6d6"
_TEXT = "#2f3e4d"
_SUN_FACE = "#e10600"
_SUN_HALO = "#ffd21a"
_ACCENT = "#cf7a1e"
_RAY = "#4a5b6c"


def _arc(ax, x0, y0, r, a0, a1, **kw):
    """Dibuja un arco (ángulos en grados, math convention: 0°=+x, CCW) como polilínea."""
    t = np.radians(np.linspace(a0, a1, 60))
    ax.plot(x0 + r * np.cos(t), y0 + r * np.sin(t), **kw)


def render_coords(azimuth: float, elevation: float):
    """Figura de dos paneles (azimut en planta · elevación en perfil) para la posición dada.

    ``azimuth`` en grados desde el Norte (horario); ``elevation`` (α) en grados sobre el
    horizonte (puede ser ≤ 0 si el Sol está bajo el horizonte).
    """
    fig, (axp, axe) = plt.subplots(1, 2, figsize=(9.2, 4.6))
    fig.patch.set_facecolor(_BG)
    for ax in (axp, axe):
        ax.set_facecolor(_BG)
        ax.set_aspect("equal")
        ax.axis("off")

    _plan_azimuth(axp, azimuth)
    _profile_elevation(axe, elevation)

    fig.set_layout_engine("tight", pad=1.5)
    return fig


def _plan_azimuth(ax, azimuth):
    """Vista en planta: brújula con el rumbo (azimut) del Sol desde el Norte, horario."""
    ax.set_title("Azimut · vista en planta", fontsize=10, color=_TEXT)
    ax.set_xlim(-1.3, 1.3)
    ax.set_ylim(-1.3, 1.35)

    # Círculo del horizonte + rosa de los rumbos (N arriba; horario → E a la derecha).
    th = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.cos(th), np.sin(th), color=_GRID, lw=1.2)
    for ang, lbl in ((90, "N"), (0, "E"), (-90, "S"), (180, "O")):
        x, y = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        ax.text(1.15 * x, 1.15 * y, lbl, ha="center", va="center",
                fontsize=10, color=_TEXT, fontweight="bold")
    ax.plot(0, 0, "o", color=_TEXT, ms=4)  # observador

    # Dirección del Sol: azimut horario desde N → pantalla (x=sin az, y=cos az).
    a = np.radians(azimuth)
    sx, sy = np.sin(a), np.cos(a)
    ax.annotate("", xy=(0.95 * sx, 0.95 * sy), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=_RAY, lw=1.8))
    ax.plot(0.95 * sx, 0.95 * sy, "o", color=_SUN_HALO, ms=16, alpha=0.85, zorder=4)
    ax.plot(0.95 * sx, 0.95 * sy, "o", color=_SUN_FACE, ms=8,
            markeredgecolor="#7a0000", markeredgewidth=0.8, zorder=5)

    # Arco del azimut: desde N (math 90°) en sentido horario hasta el rumbo del Sol.
    _arc(ax, 0, 0, 0.4, 90, 90 - azimuth, color=_ACCENT, lw=1.6)
    mid = np.radians(90 - azimuth / 2.0)
    ax.text(0.56 * np.cos(mid), 0.56 * np.sin(mid), f"{azimuth:.0f}°",
            ha="center", va="center", fontsize=9, color=_ACCENT, fontweight="bold")
    ax.text(0, -1.28, "rumbo desde el Norte, en sentido horario",
            ha="center", va="center", fontsize=7.5, color=_TEXT, style="italic")


def _profile_elevation(ax, elevation):
    """Vista de perfil: cuarto de bóveda con la altura (elevación α) del Sol."""
    ax.set_title("Elevación α · vista de perfil", fontsize=10, color=_TEXT)
    ax.set_xlim(-0.15, 1.35)
    ax.set_ylim(-0.2, 1.3)

    # Bóveda (cuarto de círculo) y horizonte.
    _arc(ax, 0, 0, 1.0, 0, 90, color=_GRID, lw=1.2)
    ax.plot([-0.05, 1.2], [0, 0], color=_GRID, lw=1.2)            # horizonte
    ax.text(1.16, -0.1, "horizonte", ha="right", va="center", fontsize=8, color=_TEXT)
    ax.text(0.0, 1.18, "cenit", ha="center", va="center", fontsize=8, color=_TEXT)
    ax.plot(0, 0, "o", color=_TEXT, ms=4)                         # observador

    el = max(elevation, 0.0)
    a = np.radians(el)
    sx, sy = np.cos(a), np.sin(a)
    # Rayo al Sol + proyección al horizonte (línea punteada).
    ax.annotate("", xy=(0.96 * sx, 0.96 * sy), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=_RAY, lw=1.8))
    ax.plot([0, 0.96 * sx], [0, 0], color=_RAY, lw=0.8, ls=":")
    ax.plot(0.96 * sx, 0.96 * sy, "o", color=_SUN_HALO, ms=16, alpha=0.85, zorder=4)
    ax.plot(0.96 * sx, 0.96 * sy, "o", color=_SUN_FACE, ms=8,
            markeredgecolor="#7a0000", markeredgewidth=0.8, zorder=5)

    # Arco de la elevación desde el horizonte hasta el rayo.
    _arc(ax, 0, 0, 0.34, 0, max(el, 1.0), color=_ACCENT, lw=1.6)
    mid = np.radians(el / 2.0)
    ax.text(0.5 * np.cos(mid), 0.5 * np.sin(mid) + 0.04, f"α = {elevation:.0f}°",
            ha="center", va="center", fontsize=9, color=_ACCENT, fontweight="bold")
    if elevation <= 0:
        ax.text(0.6, 0.6, "Sol bajo el horizonte", ha="center", va="center",
                fontsize=8.5, color=_SUN_FACE, style="italic")
