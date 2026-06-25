"""Contenido educativo del recorrido: textos por paso y **ecuaciones vivas**.

- ``STEP_CONTENT`` — título largo + intro en markdown de cada paso (se enriquecen en F4–F6).
- ``*_latex(...)`` — devuelven cadenas **LaTeX** con los **valores actuales sustituidos**,
  listas para tipografiar con MathJax (ver el spike en app.py / PLAN.md F3). Solo formato:
  el cálculo vive en ``solar``.
"""

from __future__ import annotations

# Título largo + descripción (markdown) por paso. El último (Taller libre) no necesita intro.
STEP_CONTENT: dict[str, tuple[str, str]] = {
    "s0": ("Introducción",
           "Por qué importan las protecciones solares en el clima de México y el método que "
           "seguiremos. Aquí elegirás tu caso (ciudad y orientación de la ventana)."),
    "s1": ("Coordenadas solares",
           "Para ubicar el Sol en el cielo bastan **dos ángulos**: el **azimut** (su rumbo, "
           "medido desde el Norte) y la **elevación** α (su altura sobre el horizonte)."),
    "s2": ("Trayectoria solar aparente",
           "A lo largo del día el Sol traza un **arco**; ese arco cambia con la **fecha** "
           "(declinación δ) y con la **latitud**. Solsticios y equinoccios lo acotan."),
    "s3": ("La proyección estereográfica",
           "Aplanamos la bóveda celeste en una **carta**: los **círculos** marcan elevación y "
           "los **radios** marcan azimut. Vamos a construirla capa por capa."),
    "s4": ("Leer la carta",
           "Ubicar el Sol para una fecha y hora; leer orto y ocaso; y ver **cuándo da el sol a "
           "una fachada** según su orientación."),
    "s5": ("Ángulos de sombra",
           "Relativos a la ventana: el **HSA** (horizontal) y el **VSA** o ángulo de perfil "
           "(vertical). Son la base del **transportador** de Olgyay."),
    "s6": ("Diseñar un alero",
           "Un alero horizontal sombrea por encima de su **VSA de corte**: cuanto más profundo, "
           "más bajo el Sol que llega a cortar."),
    "s7": ("Celosía",
           "Aletas verticales (con su **HSA de corte**) combinadas con el alero: la máscara de "
           "sombra resulta de la **envolvente** de ambos."),
    "s8": ("Evaluar el impacto",
           "¿Qué horas y fechas quedan sombreadas o expuestas? El objetivo en clima cálido: "
           "**verano sombreado, invierno asoleado**."),
}


def _deg(value: float) -> str:
    """Formatea un ángulo en grados para LaTeX (1 decimal, símbolo de grado)."""
    return f"{value:.1f}^\\circ"


def elevation_eq_latex(phi: float, delta: float, hour_angle: float, elevation: float) -> str:
    """Ecuación de la **elevación solar** con los valores actuales sustituidos.

    ``sin α = sin φ · sin δ + cos φ · cos δ · cos H``  →  α.
    Todos los ángulos en grados: latitud ``phi`` (φ), declinación ``delta`` (δ), ángulo
    horario ``hour_angle`` (H) y la elevación resultante ``elevation`` (α).
    """
    return (
        r"\begin{aligned}"
        r"\sin\alpha &= \sin\varphi\,\sin\delta + \cos\varphi\,\cos\delta\,\cos H \\[2pt]"
        rf"&= \sin {_deg(phi)}\cdot\sin {_deg(delta)}"
        rf" + \cos {_deg(phi)}\cdot\cos {_deg(delta)}\cdot\cos {_deg(hour_angle)} \\[2pt]"
        rf"\alpha &= {_deg(elevation)}"
        r"\end{aligned}"
    )


def vsa_relation_eq_latex(elevation: float, gamma: float, vsa: float) -> str:
    """Relación **VSA ↔ elevación** con valores sustituidos: ``tan(VSA) = tan α / cos γ``.

    ``elevation`` (α), ``gamma`` (HSA γ) y ``vsa`` (ángulo de perfil) en grados.
    """
    return (
        r"\begin{aligned}"
        r"\tan(\mathrm{VSA}) &= \frac{\tan\alpha}{\cos\gamma} \\[2pt]"
        rf"&= \frac{{\tan {_deg(elevation)}}}{{\cos {_deg(gamma)}}}"
        rf" \;\Rightarrow\; \mathrm{{VSA}} = {_deg(vsa)}"
        r"\end{aligned}"
    )


def fin_hsa_eq_latex(window_w: float, fin: float, hsa: float) -> str:
    """**HSA de corte de una aleta** vertical: ``HSA = arctan(ancho / profundidad)``."""
    return (
        r"\begin{aligned}"
        r"\mathrm{HSA}_{\text{corte}} &= \arctan\!\frac{W}{\text{prof. aleta}} \\[2pt]"
        rf"&= \arctan\!\frac{{{window_w:.2f}}}{{{fin:.2f}}} = {_deg(hsa)}"
        r"\end{aligned}"
    )


def overhang_vsa_eq_latex(window_h: float, offset: float, depth: float, vsa: float) -> str:
    """Ecuación del **VSA de corte** de un alero horizontal con valores sustituidos.

    ``VSA_corte = arctan((H + offset) / profundidad)``. Por debajo de ese VSA el Sol entra.
    """
    top = window_h + offset
    return (
        r"\begin{aligned}"
        r"\mathrm{VSA}_{\text{corte}} &= \arctan\!\frac{H + \text{sep}}{\text{prof}} \\[2pt]"
        rf"&= \arctan\!\frac{{{top:.2f}}}{{{depth:.2f}}}"
        rf" = {_deg(vsa)}"
        r"\end{aligned}"
    )
