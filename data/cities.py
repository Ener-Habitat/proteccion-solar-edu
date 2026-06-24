"""Presets de ciudades mexicanas (latitud).

La etiqueta del selector **evidencia la latitud** (p. ej. «Mérida, Yuc. — 20.97° N») para que
el alumno relacione *ciudad ↔ latitud*: elegir ciudad es también una lección de geografía solar
(ver PLAN.md, F1). La longitud no afecta la trayectoria aparente, así que solo se guarda la
latitud. Cubre el rango de latitudes y climas de México (~16°–29° N).
"""

from __future__ import annotations

# (clave, nombre, latitud °N). Ordenadas de norte a sur.
CITIES: list[tuple[str, str, float]] = [
    ("hermosillo", "Hermosillo, Son.", 29.07),
    ("monterrey", "Monterrey, N.L.", 25.67),
    ("lapaz", "La Paz, B.C.S.", 24.14),
    ("merida", "Mérida, Yuc.", 20.97),
    ("cdmx", "Ciudad de México", 19.43),
    ("temixco", "Temixco, Mor.", 18.85),
    ("tuxtla", "Tuxtla Gutiérrez, Chis.", 16.75),
]

# Clave de la opción "latitud libre" (no es una ciudad).
CUSTOM = "custom"

# Ciudad inicial: Temixco (IER-UNAM), coherente con TEMIXCO_LAT en app.py.
DEFAULT_KEY = "temixco"

_LAT_BY_KEY = {key: lat for key, _name, lat in CITIES}


def city_lat(key: str) -> float | None:
    """Latitud de la ciudad; ``None`` si es ``CUSTOM`` o desconocida."""
    return _LAT_BY_KEY.get(key)


def select_choices() -> dict[str, str]:
    """Opciones para ``ui.input_select``: cada ciudad muestra su latitud, + Personalizado."""
    choices = {key: f"{name} — {lat:.2f}° N" for key, name, lat in CITIES}
    choices[CUSTOM] = "Personalizado (latitud libre)"
    return choices
