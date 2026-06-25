"""sun-protections — carta de trayectoria solar interactiva y diseño de protecciones.

UI en Shiny for Python. Orquesta el núcleo solar (numpy puro) y el renderizado matplotlib
(carta estereográfica + esquema de ventana). Pensado para exportarse con
``shinylive export`` y correr en GitHub Pages vía Pyodide, sin servidor.
"""

from __future__ import annotations

import base64
import math
import os
import re
import time
from datetime import date, datetime

from shiny import App, reactive, render, ui

from charts import (
    impact_summary,
    render_coords,
    render_impact,
    render_sunpath,
    render_window_shadow,
)
from charts.sunpath import (
    LAYER_ANALEMA,
    LAYER_ANILLOS,
    LAYER_DIA,
    LAYER_MASCARA,
    LAYER_REFERENCIA,
    LAYER_RUMBOS,
    LAYER_SOL,
    LAYER_TRANSPORTADOR,
)
from content import edu
from data.cities import CUSTOM, DEFAULT_KEY, city_lat, select_choices
from solar.geometry import day_events, sun_at
from solar.shading import (
    fin_full_shade_hsa,
    overhang_full_shade_vsa,
    vertical_shadow_angle,
    wall_solar_azimuth,
)

# Temixco, Morelos (IER-UNAM) como latitud inicial.
TEMIXCO_LAT = 18.85

_DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")


def _methodology_markdown() -> str:
    """Lee docs/metodologia-sombra.md e incrusta las imágenes como data-URI (autónomo)."""
    try:
        text = open(os.path.join(_DOCS, "metodologia-sombra.md"), encoding="utf-8").read()
    except OSError:
        return "## Metodología\n\nDocumentación no disponible."

    def _inline(m):
        alt, src = m.group(1), m.group(2)
        try:
            data = base64.b64encode(open(os.path.join(_DOCS, src), "rb").read()).decode()
            return f"![{alt}](data:image/png;base64,{data})"
        except OSError:
            return m.group(0)

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _inline, text)


METHODOLOGY_MD = _methodology_markdown()

# Tema "golden hour" alineado a la paleta de las cartas (charts/sunpath.py): base slate fría,
# acento ámbar cálido en degradado (sol), tarjetas claras con sombras suaves. CSS puro vía
# head_content → cero deps nuevas, compatible con Pyodide/Shinylive. La tipografía usa una
# pila de sistema (sin red): elegante y con fallback inmediato si no hay fuente externa.
_BRAND = "#cf7a1e"        # naranja quemado (analema/arcos de la carta)
_AMBER = "#f5a623"        # ámbar cálido (extremo claro del degradado "sol")
_SLATE = "#2f3e4d"        # texto / header (color de texto de la carta "pizarra")
_INK = "#1d2935"          # slate profundo (énfasis / fondo de header)
_THEME_CSS = f"""
:root {{
  --bs-body-bg: #eef3f9;
  --bs-body-color: {_SLATE};
  --bs-emphasis-color: {_INK};
  --bs-secondary-color: #66788a;
  --bs-primary: {_BRAND};
  --bs-primary-rgb: 207,122,30;
  --bs-link-color: #b56716;
  --bs-link-hover-color: #94530f;
  --bs-border-color: #d3deeb;
  --bs-body-font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont,
    "Helvetica Neue", Arial, sans-serif;
  --sun: linear-gradient(135deg, {_AMBER} 0%, {_BRAND} 100%);
}}
* {{ -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }}

/* Fondo del cuerpo: degradado lavanda-frío muy sutil, evoca el cielo. */
body {{
  background: radial-gradient(1200px 600px at 78% -8%, #fff6e8 0%, rgba(255,246,232,0) 55%),
              linear-gradient(180deg, #eef3f9 0%, #e4ecf5 100%) fixed;
  color: {_SLATE};
  letter-spacing: .1px;
}}

/* ── Cabecera (barra de título) ───────────────────────────────────────────────
   Slate profundo con un sutil brillo dorado a la derecha (sol naciente) y una
   fina línea de degradado ámbar abajo. */
.navbar.navbar-static-top {{
  background: radial-gradient(640px 220px at 92% -40%, rgba(245,166,35,.28) 0%, rgba(245,166,35,0) 60%),
              linear-gradient(120deg, {_INK} 0%, {_SLATE} 100%);
  border-bottom: none;
  box-shadow: 0 2px 18px rgba(29,41,53,.22);
  position: relative;
  padding-top: .5rem; padding-bottom: .5rem;
}}
.navbar.navbar-static-top::after {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 3px;
  background: linear-gradient(90deg, {_AMBER}, {_BRAND} 60%, rgba(207,122,30,0));
}}
.navbar .bslib-page-title, .navbar-brand {{ color: #f4f8fc; font-weight: 700;
  letter-spacing: .2px; }}
/* Subtítulo (la app pasa el título como bloque con dos líneas). */
.app-title {{ display: flex; align-items: center; gap: .6rem; line-height: 1.05; }}
.app-title .sun-dot {{ width: 18px; height: 18px; border-radius: 50%;
  background: var(--sun); box-shadow: 0 0 0 4px rgba(245,166,35,.18),
  0 0 16px 2px rgba(245,166,35,.45); flex: none; }}
.app-title small {{ display: block; font-weight: 500; font-size: .68rem;
  letter-spacing: 1.4px; text-transform: uppercase; color: #9fb2c6; margin-top: 2px; }}

/* ── Sidebar ──────────────────────────────────────────────────────────────── */
.bslib-sidebar-layout > .sidebar {{
  background: linear-gradient(180deg, #eaf1f8 0%, #e2eaf4 100%);
  border-right: 1px solid #d3deeb;
}}
.bslib-sidebar-layout > .sidebar .sidebar-content {{ padding-top: .85rem; }}
.sidebar-title {{ color: {_SLATE}; font-weight: 700; }}
.control-label {{ font-weight: 600; font-size: .82rem; color: #4a5b6c;
  letter-spacing: .2px; }}

/* ── Tarjetas ─────────────────────────────────────────────────────────────── */
.card.bslib-card {{
  background: #ffffff;
  border: 1px solid #e0e8f1;
  border-radius: 16px;
  box-shadow: 0 1px 2px rgba(29,41,53,.04), 0 8px 24px -12px rgba(29,41,53,.18);
  transition: box-shadow .25s ease, transform .25s ease;
}}
.card.bslib-card:hover {{
  box-shadow: 0 2px 4px rgba(29,41,53,.06), 0 16px 36px -14px rgba(29,41,53,.28);
}}
.card.bslib-card > .card-body {{ padding: .75rem; }}

/* ── Acordeón ─────────────────────────────────────────────────────────────── */
.accordion {{ --bs-accordion-bg: transparent; --bs-accordion-active-color: {_INK};
  --bs-accordion-active-bg: rgba(245,166,35,.12); --bs-accordion-border-color: #d3deeb;
  --bs-accordion-btn-focus-box-shadow: 0 0 0 .2rem rgba(245,166,35,.25);
  --bs-accordion-border-radius: 12px; }}
.accordion-item {{ border-radius: 12px !important; overflow: hidden; margin-bottom: .4rem;
  border: 1px solid #d8e2ee; }}
.accordion-button {{ font-weight: 600; color: {_SLATE}; }}
.accordion-button:not(.collapsed) {{ box-shadow: none;
  border-left: 3px solid {_BRAND}; }}
.accordion-button::after {{ filter: saturate(0) brightness(.6); }}
.accordion-button:not(.collapsed)::after {{ filter: none; }}

/* ── Controles ────────────────────────────────────────────────────────────── */
.form-control, .form-select {{ border-radius: 9px; border-color: #cdd9e7;
  transition: border-color .15s ease, box-shadow .15s ease; }}
.form-control:focus, .form-select:focus {{ border-color: {_BRAND};
  box-shadow: 0 0 0 .2rem rgba(245,166,35,.22); }}
.form-check-input:checked {{ background-color: {_BRAND}; border-color: {_BRAND}; }}
.form-check-input:focus {{ box-shadow: 0 0 0 .2rem rgba(245,166,35,.22); }}

/* ── Sliders (ionRangeSlider, skin "shiny") ──────────────────────────────────
   Barra con degradado "sol" y manija con halo dorado al pasar el ratón. */
.irs--shiny .irs-line {{ background: #d7e1ee; border: none; border-radius: 6px; height: 6px; }}
.irs--shiny .irs-bar {{ background: var(--sun); border: none; height: 6px; }}
.irs--shiny .irs-handle {{ background: #ffffff !important; border: 2px solid {_BRAND} !important;
  box-shadow: 0 1px 4px rgba(29,41,53,.25) !important; top: 22px; width: 18px; height: 18px;
  transition: box-shadow .15s ease; }}
.irs--shiny .irs-handle:hover, .irs--shiny .irs-handle.state_hover {{
  box-shadow: 0 0 0 5px rgba(245,166,35,.22), 0 1px 4px rgba(29,41,53,.25) !important; }}
.irs--shiny .irs-single, .irs--shiny .irs-from, .irs--shiny .irs-to {{
  background-color: {_INK}; border-radius: 6px; font-weight: 600; }}
.irs--shiny .irs-single::before, .irs--shiny .irs-from::before, .irs--shiny .irs-to::before {{
  border-top-color: {_INK}; }}
.irs--shiny .irs-min, .irs--shiny .irs-max {{ color: #66788a; background: #dde6f0;
  border-radius: 6px; }}

/* ── Cartas: responsivas (pestañas en móvil → lado a lado en ≥1200px) ──────── */
#charts {{ padding: .25rem; }}
#charts .card {{ height: clamp(360px, 72vh, 720px); }}
#charts .nav-underline .nav-link {{ font-weight: 600; color: #66788a; }}
#charts .nav-underline .nav-link.active {{ color: {_BRAND};
  border-bottom-color: {_BRAND}; }}
@media (min-width: 1200px) {{
  /* Ocultar la barra de pestañas y poner los dos paneles lado a lado. !important +
     flex-direction:row vencen el flex-column de .html-fill-container. */
  #charts .nav.nav-underline {{ display: none !important; }}
  #charts .tab-content {{ display: flex !important; flex-direction: row !important;
    gap: 1.1rem; align-items: stretch; }}
  #charts .tab-content > .tab-pane {{ display: block !important; flex: 1 1 0 !important;
    min-width: 0; }}
}}

/* La carta solar reserva margen amplio alrededor del círculo (layout "tight" con pad en
   charts/sunpath.py) para que ni el título ni N/S/E/O se corten sea cual sea la proporción
   del contenedor (retrato móvil ↔ apaisado de pestañas). */

/* ── Cabecera propia ──────────────────────────────────────────────────────────
   page_fluid no trae navbar; replicamos el degradado "golden hour" del header. */
.app-header {{
  background: radial-gradient(640px 220px at 92% -40%, rgba(245,166,35,.28) 0%, rgba(245,166,35,0) 60%),
              linear-gradient(120deg, {_INK} 0%, {_SLATE} 100%);
  box-shadow: 0 2px 18px rgba(29,41,53,.22);
  position: relative; padding: .6rem 1.1rem; margin-bottom: .25rem;
}}
.app-header::after {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 3px;
  background: linear-gradient(90deg, {_AMBER}, {_BRAND} 60%, rgba(207,122,30,0));
}}

/* ── Stepper (navset_pill) ──────────────────────────────────────────────────── */
.steps-wrap {{ padding: .55rem 1.1rem 0; }}
.steps-wrap .nav-pills {{ gap: .3rem; margin-bottom: .4rem;
  --bs-nav-pills-border-radius: 999px; }}
.steps-wrap .nav-pills .nav-link {{
  font-weight: 600; font-size: .82rem; color: #5a6b7c; border: 1px solid #d3deeb;
  background: #ffffff; padding: .3rem .8rem; border-radius: 999px;
  transition: all .15s ease; }}
.steps-wrap .nav-pills .nav-link:hover {{ border-color: {_BRAND}; color: {_BRAND}; }}
.steps-wrap .nav-pills .nav-link.active {{
  background: var(--sun); color: #fff; border-color: transparent;
  box-shadow: 0 2px 8px -2px rgba(207,122,30,.6); }}

/* ── Contenido de un paso (placeholder F0) ──────────────────────────────────── */
.step-pane {{ padding: 1.2rem 1.25rem; }}
.step-pane h3 {{ color: {_INK}; font-weight: 700; }}
.step-pane .lead {{ color: #4a5b6c; }}
.step-stub {{ display: inline-block; margin-top: .6rem; padding: .35rem .7rem;
  border-radius: 8px; background: rgba(245,166,35,.12); color: #94530f;
  font-size: .8rem; font-weight: 600; }}

/* ── Controles de navegación (Anterior / Siguiente) ─────────────────────────── */
.nav-controls {{ display: flex; justify-content: space-between; align-items: center;
  gap: .5rem; padding: .4rem 1.1rem 1rem; }}
.nav-controls .btn {{ min-height: 40px; }}             /* área táctil mínima */
.step-progress {{ font-size: .8rem; font-weight: 600; color: #66788a;
  white-space: nowrap; }}

/* ── Ícono de ayuda (?) con tooltip ─────────────────────────────────────────── */
.help-ico {{ display: inline-flex; align-items: center; justify-content: center;
  width: 15px; height: 15px; margin-left: .35rem; border-radius: 50%;
  background: {_BRAND}; color: #fff; font-size: .68rem; font-weight: 700;
  cursor: help; vertical-align: middle; }}

/* ── Botón Restablecer ──────────────────────────────────────────────────────── */
.reset-btn {{ width: 100%; margin-top: .6rem; }}

/* ── Accesibilidad: foco visible y áreas táctiles ───────────────────────────── */
.steps-wrap .nav-pills .nav-link {{ min-height: 36px; display: inline-flex;
  align-items: center; }}
:focus-visible {{ outline: 3px solid rgba(245,166,35,.55); outline-offset: 2px; }}

/* ── Móvil: navegación apilada legible ──────────────────────────────────────── */
@media (max-width: 575px) {{
  .nav-controls {{ flex-wrap: wrap; }}
  .step-progress {{ order: 3; width: 100%; text-align: center; }}
  .step-pane {{ padding: .9rem .8rem; }}
}}
"""

# Pasos del recorrido educativo (valor interno, etiqueta visible). El último es el Taller libre
# (la herramienta actual íntegra). En F0 los pasos 0–8 son placeholders; se rellenan en F4–F6.
STEPS = [
    ("s0", "Intro"),
    ("s1", "1 · Coordenadas"),
    ("s2", "2 · Trayectoria"),
    ("s3", "3 · Proyección"),
    ("s4", "4 · Leer la carta"),
    ("s5", "5 · Ángulos de sombra"),
    ("s6", "6 · Alero"),
    ("s7", "7 · Celosía"),
    ("s8", "8 · Impacto"),
    ("s9", "★ Taller libre"),
]
_STEP_INDEX = {value: i for i, (value, _label) in enumerate(STEPS)}


def _step_placeholder(value: str):
    """Panel placeholder de un paso: título y descripción (de content.edu). El contenido
    interactivo de cada paso se irá rellenando en F4–F6."""
    title, desc = edu.STEP_CONTENT.get(value, (value, ""))
    return ui.div(
        ui.h3(title),
        ui.markdown(desc),
        ui.span("Contenido en construcción", class_="step-stub"),
        class_="step-pane",
    )


def _step_header(value: str):
    """Encabezado común de un paso: título + intro en markdown (de content.edu)."""
    title, desc = edu.STEP_CONTENT[value]
    return (ui.h3(title), ui.markdown(desc))


def _step1_coordenadas():
    """Paso 1 · Coordenadas: diagrama azimut/elevación (charts.coords) + ecuación viva de α."""
    return ui.div(
        *_step_header("s1"),
        ui.layout_columns(
            ui.card(
                ui.card_header("¿Dónde está el Sol ahora?"),
                ui.output_plot("chart_coords", height="340px"),
            ),
            ui.card(
                ui.card_header("Elevación del Sol (valores en vivo)"),
                ui.markdown(
                    "La **elevación** α sale de la latitud φ, la **declinación** δ (depende de "
                    "la fecha) y el **ángulo horario** H (depende de la hora). Mueve los "
                    "controles del panel y observa cómo cambian la figura y la ecuación:"),
                ui.output_ui("eq_elevacion"),
            ),
            col_widths=[7, 5],
        ),
        class_="step-pane",
    )


def _step2_trayectoria():
    """Paso 2 · Trayectoria: arco del día sobre la carta + lectura de orto/ocaso/mediodía."""
    return ui.div(
        *_step_header("s2"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Trayectoria del día seleccionado"),
                ui.output_plot("chart_trayectoria", height="460px"),
            ),
            ui.card(
                ui.card_header("Eventos del día"),
                ui.markdown(
                    "Cambia la **fecha** y la **latitud** en el panel: el arco se abre o se "
                    "cierra. Los solsticios y equinoccios (arcos naranjas) lo acotan."),
                ui.output_ui("readout_eventos"),
            ),
            col_widths=[8, 4],
        ),
        class_="step-pane",
    )


def _step3_proyeccion():
    """Paso 3 · Proyección: construye la carta capa por capa (usa el render por capas, F2)."""
    return ui.div(
        *_step_header("s3"),
        ui.input_radio_buttons(
            "proj_stage", "Construye la carta paso a paso:",
            choices={
                "1": "1 · Solo el horizonte (el borde = elevación 0°)",
                "2": "2 · + Anillos de elevación (10°, 20°, … cenit al centro)",
                "3": "3 · + Rumbos (azimut: N, E, S, O)",
                "4": "4 · + Trayectorias del Sol (referencia, día y posición actual)",
            },
            selected="1",
        ),
        ui.card(
            ui.card_header("Carta estereográfica en construcción"),
            ui.output_plot("chart_proyeccion", height="460px"),
        ),
        class_="step-pane",
    )


def _step4_leer():
    """Paso 4 · Leer la carta: carta completa + orientación de fachada + lectura numérica."""
    return ui.div(
        *_step_header("s4"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Carta completa y orientación de la ventana"),
                ui.output_plot("chart_leer", height="460px"),
            ),
            ui.card(
                ui.card_header("Lectura"),
                ui.markdown(
                    "Ajusta la **orientación** de la ventana en el panel. La zona gris es el "
                    "cielo **a espaldas del muro**: cuando el Sol está ahí, **no** ilumina la "
                    "fachada."),
                ui.output_ui("readout_leer"),
            ),
            col_widths=[8, 4],
        ),
        class_="step-pane",
    )


def _help(text: str, tip: str):
    """Etiqueta de un control con un ícono de ayuda (?) y su tooltip."""
    return ui.span(text, ui.tooltip(ui.span("?", class_="help-ico"), tip))


# ── Sidebar compartido: ÚNICA fuente de inputs, persistente en todo el recorrido ──────
# Vive fuera del navset → sus inputs existen siempre (aunque un grupo esté oculto con
# panel_conditional, el valor sigue registrado): todos los pasos leen el mismo estado.
# Los grupos aparecen "cuando se necesitan" según el paso activo. Ojo: en la condición JS de
# panel_conditional el input se accede como PROPIEDAD, sin paréntesis ("input.steps", no
# "input.steps()"). Como las claves son s0..s9 de un dígito, el orden lexicográfico equivale al
# orden de pasos.
# El afinado fino del gating por paso llega en F4–F6.
_shared_sidebar = ui.sidebar(
    # Ubicación y momento: presente desde la Intro (define el caso ancla).
    ui.accordion(
        ui.accordion_panel(
            "Ubicación",
            ui.input_select("city", "Ciudad (fija la latitud)",
                            choices=select_choices(), selected=DEFAULT_KEY),
            ui.input_slider("lat", "Latitud (°)", min=-90, max=90,
                            value=TEMIXCO_LAT, step=0.05),
        ),
        ui.accordion_panel(
            "Momento",
            ui.input_slider("fecha", "Fecha", min=date(2026, 1, 1),
                            max=date(2026, 12, 31), value=date(2026, 6, 21),
                            time_format="%d %b"),
            ui.input_slider("hora", "Hora solar", min=0, max=24, value=12, step=0.25),
        ),
        id="acc_basic",
        open=["Ubicación", "Momento"],
        multiple=True,
    ),
    # Ventana: a partir del paso 4 (orientación de la fachada).
    ui.panel_conditional(
        "input.steps >= 's4'",
        ui.accordion(
            ui.accordion_panel(
                "Ventana",
                ui.input_numeric(
                    "wall_az",
                    _help("Orientación (azimut °)",
                          "Rumbo hacia el que mira la ventana, en grados desde el Norte "
                          "(Sur = 180°, Oeste = 270°)."),
                    value=180, min=0, max=360, step=5),
                ui.input_numeric("win_h", _help("Alto (m)", "Alto del hueco de la ventana."),
                                 value=1.5, min=0.3, max=3, step=0.1),
                ui.input_numeric("win_w", _help("Ancho (m)", "Ancho del hueco de la ventana."),
                                 value=1.2, min=0.3, max=4, step=0.1),
            ),
            id="acc_ventana", open=["Ventana"],
        ),
    ),
    # Alero horizontal: a partir del paso 6.
    ui.panel_conditional(
        "input.steps >= 's6'",
        ui.accordion(
            ui.accordion_panel(
                "Alero horizontal",
                ui.input_numeric(
                    "depth",
                    _help("Profundidad (m)",
                          "Cuánto sobresale el alero de la fachada. Más profundo → corta sol "
                          "más bajo (VSA de corte menor)."),
                    value=0.6, min=0, max=3, step=0.05),
                ui.input_numeric(
                    "ext_left",
                    _help("Extensión · izquierda (m)",
                          "Cuánto se prolonga el alero más allá del borde de la ventana; "
                          "cierra la sombra cuando el Sol llega de costado."),
                    value=0.0, min=0, max=2, step=0.1),
                ui.input_numeric(
                    "ext_right",
                    _help("Extensión · derecha (m)",
                          "Prolongación del alero por el lado derecho (ver extensión izquierda)."),
                    value=0.0, min=0, max=2, step=0.1),
                ui.input_numeric(
                    "offset",
                    _help("Separación sobre el dintel (m)",
                          "Distancia entre el dintel (borde superior de la ventana) y el alero."),
                    value=0.0, min=0, max=1.5, step=0.05),
            ),
            id="acc_alero", open=["Alero horizontal"],
        ),
    ),
    # Aletas verticales (parasoles): a partir del paso 7.
    ui.panel_conditional(
        "input.steps >= 's7'",
        ui.accordion(
            ui.accordion_panel(
                "Aletas verticales (parasoles)",
                ui.input_numeric(
                    "fin_left",
                    _help("Aleta izquierda · profundidad (m)",
                          "Profundidad de la aleta vertical en ese lado; sombrea cuando el Sol "
                          "está muy de costado (HSA alto)."),
                    value=0.0, min=0, max=2, step=0.05),
                ui.input_numeric(
                    "fin_right",
                    _help("Aleta derecha · profundidad (m)",
                          "Profundidad de la aleta vertical derecha (ver aleta izquierda)."),
                    value=0.0, min=0, max=2, step=0.05),
            ),
            id="acc_aletas", open=["Aletas verticales (parasoles)"],
        ),
    ),
    # Apariencia (técnico/avanzado) + interruptor de protección: solo en el Taller libre.
    ui.panel_conditional(
        "input.steps == 's9'",
        ui.accordion(
            ui.accordion_panel(
                "Apariencia",
                ui.input_checkbox("show_shading", "Protección solar (celosía)", value=True),
                ui.input_select("shade_method", "Máscara de sombra",
                                choices={"practico": "Práctico (99.9999% área)",
                                         "analitico": "100% analítico (cerrado)",
                                         "raycast": "100% ray casting"},
                                selected="practico"),
                ui.input_checkbox("show_protractor",
                                  "Transportador (arcos VSA / rectas HSA)", value=False),
            ),
        ),
    ),
    ui.input_action_button("reset", "↺ Restablecer valores",
                           class_="btn btn-outline-secondary btn-sm reset-btn"),
    width=320,
    open={"desktop": "open", "mobile": "closed"},
)

# Cartas: pestañas en móvil (una a la vez) que el CSS convierte en lado-a-lado en ≥1200px.
# Un solo juego de outputs → no duplica renders. Es el contenido del paso "Taller libre".
_charts = ui.div(
    ui.navset_underline(
        ui.nav_panel("Carta solar",
                     ui.card(ui.output_plot("sunpath", height="100%"), full_screen=True)),
        ui.nav_panel("Ventana",
                     ui.card(ui.output_plot("window_diagram", height="100%"), full_screen=True)),
        id="charts_tabs",
    ),
    id="charts",
)


def _step5_angulos():
    """Paso 5 · Ángulos de sombra: carta con transportador + lectura HSA/VSA del Sol actual."""
    return ui.div(
        *_step_header("s5"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Transportador de ángulos de sombra (Olgyay)"),
                ui.output_plot("chart_angulos", height="460px"),
            ),
            ui.card(
                ui.card_header("HSA y VSA del Sol ahora"),
                ui.markdown(
                    "El **HSA** (γ) mide cuánto se desvía el Sol de la normal de la ventana en "
                    "horizontal; el **VSA** (ángulo de perfil) hace lo propio en vertical:"),
                ui.output_ui("readout_angulos"),
            ),
            col_widths=[8, 4],
        ),
        class_="step-pane",
    )


def _step6_alero():
    """Paso 6 · Alero: máscara del alero en la carta + sección de ventana + VSA de corte."""
    return ui.div(
        *_step_header("s6"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Máscara de sombra del alero"),
                ui.output_plot("chart_alero", height="430px"),
            ),
            ui.card(
                ui.card_header("La ventana y su sombra"),
                ui.output_plot("window_alero", height="280px"),
                ui.output_ui("eq_alero"),
            ),
            col_widths=[6, 6],
        ),
        class_="step-pane",
    )


def _step7_celosia():
    """Paso 7 · Celosía: alero + aletas; máscara compuesta + HSA de corte de las aletas."""
    return ui.div(
        *_step_header("s7"),
        ui.layout_columns(
            ui.card(
                ui.card_header("Máscara compuesta (alero + aletas)"),
                ui.output_plot("chart_celosia", height="430px"),
            ),
            ui.card(
                ui.card_header("La ventana y su sombra"),
                ui.output_plot("window_celosia", height="280px"),
                ui.output_ui("readout_celosia"),
            ),
            col_widths=[6, 6],
        ),
        class_="step-pane",
    )


def _step8_impacto():
    """Paso 8 · Impacto: mapa fecha×hora del sol directo en la ventana + balance estacional."""
    return ui.div(
        *_step_header("s8"),
        ui.card(
            ui.card_header("Mapa anual: ¿cuándo entra el Sol a la ventana?"),
            ui.output_plot("chart_impacto", height="420px"),
        ),
        ui.card(
            ui.card_header("Balance estacional (solsticios)"),
            ui.output_ui("readout_impacto"),
        ),
        class_="step-pane",
    )


_STEP_BUILDERS = {
    "s1": _step1_coordenadas,
    "s2": _step2_trayectoria,
    "s3": _step3_proyeccion,
    "s4": _step4_leer,
    "s5": _step5_angulos,
    "s6": _step6_alero,
    "s7": _step7_celosia,
    "s8": _step8_impacto,
}


def _panel_content(value: str):
    """Contenido de un paso: cartas del Taller (s9), pasos 1–4 ya construidos, o placeholder."""
    if value == "s9":
        return _charts
    builder = _STEP_BUILDERS.get(value)
    return builder() if builder else _step_placeholder(value)


# ── MathJax: ecuaciones tipográficas con valores vivos ───────────────────────────────
# 1) Config (antes de cargar MathJax). 2) Carga desde CDN (la ve el navegador del alumno;
# DESIGN.md ya preveía esta vía). 3) Re-tipografiado reactivo: cuando un output de Shiny
# cambia su valor (la ecuación viva es un output_ui), re-tipografiamos solo ese elemento.
# El setTimeout(…,0) difiere al siguiente tick para que el DOM ya tenga el contenido nuevo;
# el guard evita correr antes de que MathJax cargue (el typeset inicial lo hace su startup).
_MATHJAX_HEAD = ui.head_content(
    ui.tags.script(
        "window.MathJax = {"
        " tex: { displayMath: [['\\\\[','\\\\]']], inlineMath: [['\\\\(','\\\\)']] },"
        " svg: { fontCache: 'global' },"
        " options: { skipHtmlTags: ['script','noscript','style','textarea','pre','code'] }"
        "};"
    ),
    ui.tags.script(
        src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js",
        id="MathJax-script", **{"async": "async"},
    ),
    ui.tags.script(
        "$(document).on('shiny:value', function(e){"
        "  if (window.MathJax && window.MathJax.typesetPromise) {"
        "    setTimeout(function(){ window.MathJax.typesetPromise([e.target]); }, 0);"
        "  }"
        "});"
    ),
)

app_ui = ui.page_fluid(
    ui.head_content(ui.tags.style(_THEME_CSS), ui.tags.title("Protección solar")),
    _MATHJAX_HEAD,
    # Cabecera propia (page_fluid no trae navbar): conserva el branding "golden hour".
    ui.div(
        ui.div(
            ui.span(class_="sun-dot"),
            ui.div(
                ui.span("Protección solar"),
                ui.tags.small("Aprende la carta solar · diseña protecciones · paso a paso"),
            ),
            class_="app-title",
        ),
        class_="app-header",
    ),
    # Sidebar compartido persistente (estado único) + a su lado el stepper y su contenido.
    ui.layout_sidebar(
        _shared_sidebar,
        # Stepper + contenido: navset_pill da la barra de pasos (resaltado del activo) y, debajo,
        # el panel del paso. Las píldoras navegan; Anterior/Siguiente avanzan en orden.
        ui.div(
            ui.navset_pill(
                *[ui.nav_panel(label, _panel_content(value), value=value)
                  for value, label in STEPS],
                id="steps",
            ),
            class_="steps-wrap",
        ),
        ui.div(
            ui.input_action_button("nav_prev", "← Anterior",
                                   class_="btn btn-outline-secondary"),
            ui.output_ui("step_progress", inline=True),
            ui.input_action_button("nav_next", "Siguiente →", class_="btn btn-primary"),
            class_="nav-controls",
        ),
    ),
    # Metodología (METHODOLOGY_MD) sigue disponible para reintroducir como un paso si hace falta.
    title="Protección solar",
)


def _clamp(value, lo: float, hi: float, default: float) -> float:
    """Limita un input numérico a [lo, hi]; usa default si viene vacío (None)."""
    if value is None:
        return default
    return max(lo, min(hi, float(value)))


def _placeholder(text: str):
    """Figura con un mensaje centrado (cuando no hay nada que dibujar)."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.text(0.5, 0.5, text, ha="center", va="center", fontsize=11, color="#888")
    ax.axis("off")
    return fig


# Capas reveladas en cada etapa del paso 3 (construcción progresiva de la carta).
_PROJ_LAYERS = {
    "1": frozenset(),                                         # solo el horizonte (base)
    "2": frozenset({LAYER_ANILLOS}),
    "3": frozenset({LAYER_ANILLOS, LAYER_RUMBOS}),
    "4": frozenset({LAYER_ANILLOS, LAYER_RUMBOS, LAYER_REFERENCIA, LAYER_DIA, LAYER_SOL}),
}


def _fmt_hm(hour: float | None) -> str:
    """Hora decimal → 'HH:MM' (o '—' si no aplica)."""
    if hour is None:
        return "—"
    hh = int(hour)
    mm = int(round((hour - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return f"{hh:02d}:{mm:02d}"


def _eventos_md(ev: dict) -> str:
    """Markdown con orto/ocaso/mediodía/duración/elevación máxima del día."""
    if ev.get("polar_night"):
        return "**Noche polar:** el Sol no sale en esta fecha y latitud."
    extra = "  · *(Sol siempre sobre el horizonte: día polar)*" if ev.get("polar_day") else ""
    return (
        f"- **Orto (salida):** {_fmt_hm(ev['sunrise'])}\n"
        f"- **Ocaso (puesta):** {_fmt_hm(ev['sunset'])}\n"
        f"- **Mediodía solar:** {_fmt_hm(ev['solar_noon'])}\n"
        f"- **Duración del día:** {ev['day_length']:.1f} h{extra}\n"
        f"- **Elevación máxima:** {ev['max_elevation']:.1f}°\n"
    )


def _impacto_md(summary: dict) -> str:
    """Markdown con el balance de horas de sol/sombra en verano e invierno + lectura."""
    def line(label, x):
        if x["sun"] < 0.05:
            return f"- **{label}:** la fachada **no recibe sol directo** ese día."
        return (f"- **{label}:** {x['sun']:.1f} h de sol en la fachada → "
                f"**{x['shaded']:.1f} h sombreadas**, {x['exposed']:.1f} h expuestas.")

    v, w = summary["verano"], summary["invierno"]
    return (
        f"{line('Verano (21 jun)', v)}\n"
        f"{line('Invierno (21 dic)', w)}\n\n"
        "En clima cálido el objetivo es **sombrear en verano** (sobrecalentamiento) y, si se "
        "busca ganancia, **dejar pasar el Sol bajo de invierno**. Ojo: en latitudes mexicanas "
        "(< 23.5°) el Sol de verano pasa **al norte**, así que una fachada al **sur** se "
        "comporta muy distinto a la intuición del hemisferio norte de latitud media."
    )


def _leer_md(sun: dict, wall_az: float) -> str:
    """Markdown con azimut/elevación del Sol y si ilumina la fachada orientada a ``wall_az``."""
    az, el = sun["azimuth"], sun["apparent_elevation"]
    diff = abs((az - wall_az + 180.0) % 360.0 - 180.0)   # separación angular [0,180]
    if el <= 0:
        estado = "🌙 El Sol está **bajo el horizonte**."
    elif diff < 90.0:
        estado = f"☀️ **Sí**, el Sol ilumina la fachada (a {diff:.0f}° de su normal)."
    else:
        estado = f"🚫 **No**: el Sol está a espaldas del muro ({diff:.0f}° > 90°)."
    return (
        f"- **Azimut del Sol:** {az:.0f}°\n"
        f"- **Elevación:** {el:.0f}°\n"
        f"- **Orientación de la fachada:** {wall_az:.0f}°\n\n"
        f"{estado}"
    )


def _debounce(read, delay: float = 0.25):
    """Versión "debounced" de una expresión reactiva: emite el último valor sólo cuando
    deja de cambiar durante ``delay`` segundos (evita la avalancha de renders al arrastrar).

    Devuelve un ``reactive.value`` que se lee como ``salida()``.
    """
    out = reactive.value(None)
    stamp = reactive.value(None)

    @reactive.effect
    def _watch():
        v = read()                       # dependencia: la(s) entrada(s) en vivo
        stamp.set((v, time.monotonic()))

    @reactive.effect
    def _emit():
        s = stamp()                      # dependencia: cada cambio reprograma
        if s is None:
            return
        v, t = s
        with reactive.isolate():
            first = out() is None
        if first:                        # el primer valor se emite de inmediato
            out.set(v)
            return
        elapsed = time.monotonic() - t
        if elapsed >= delay:
            out.set(v)
        else:
            reactive.invalidate_later(delay - elapsed)

    return out


def server(input, output, session):
    # ── Navegación del recorrido (Anterior / Siguiente) ──────────────────────────
    # Las píldoras navegan solas; estos botones mueven ±1 paso desde el activo.
    @reactive.effect
    @reactive.event(input.nav_prev)
    def _go_prev():
        idx = max(0, _STEP_INDEX[input.steps()] - 1)
        ui.update_navs("steps", selected=STEPS[idx][0])

    @reactive.effect
    @reactive.event(input.nav_next)
    def _go_next():
        idx = min(len(STEPS) - 1, _STEP_INDEX[input.steps()] + 1)
        ui.update_navs("steps", selected=STEPS[idx][0])

    @reactive.effect
    def _nav_ends():
        """Deshabilita Anterior en el primer paso y Siguiente en el último."""
        idx = _STEP_INDEX[input.steps()]
        ui.update_action_button("nav_prev", disabled=idx == 0)
        ui.update_action_button("nav_next", disabled=idx == len(STEPS) - 1)

    @render.ui
    def step_progress():
        idx = _STEP_INDEX[input.steps()]
        return ui.span(f"Paso {idx + 1} de {len(STEPS)}", class_="step-progress")

    @reactive.effect
    @reactive.event(input.reset)
    def _reset():
        """Restablece todos los controles a sus valores por defecto."""
        ui.update_select("city", selected=DEFAULT_KEY)
        ui.update_slider("lat", value=TEMIXCO_LAT)
        ui.update_slider("fecha", value=date(2026, 6, 21))
        ui.update_slider("hora", value=12)
        ui.update_numeric("wall_az", value=180)
        ui.update_numeric("win_h", value=1.5)
        ui.update_numeric("win_w", value=1.2)
        ui.update_numeric("depth", value=0.6)
        for k in ("ext_left", "ext_right", "offset", "fin_left", "fin_right"):
            ui.update_numeric(k, value=0.0)
        ui.update_checkbox("show_shading", value=True)
        ui.update_select("shade_method", selected="practico")
        ui.update_checkbox("show_protractor", value=False)
        ui.update_radio_buttons("proj_stage", selected="1")

    # ── Sincronía ciudad ↔ latitud ───────────────────────────────────────────────
    # Elegir ciudad fija la latitud; mover el slider a mano cambia a "Personalizado".
    # La tolerancia (>0.05°) absorbe el "snap" del slider al paso y evita lazos reactivos.
    @reactive.effect
    @reactive.event(input.city)
    def _city_to_lat():
        lat = city_lat(input.city())
        if lat is not None:
            ui.update_slider("lat", value=lat)

    @reactive.effect
    @reactive.event(input.lat)
    def _lat_to_custom():
        lat = city_lat(input.city())
        if lat is not None and abs(input.lat() - lat) > 0.05:
            ui.update_select("city", selected=CUSTOM)

    @reactive.calc
    def latitude() -> float:
        """Latitud validada (clamp a rango físico)."""
        return _clamp(input.lat(), -90.0, 90.0, 0.0)

    @reactive.calc
    def current_dt() -> datetime:
        d: date = input.fecha()
        h = input.hora()
        hour = int(h)
        minute = int(round((h - hour) * 60))
        if hour >= 24:
            hour, minute = 23, 59
        return datetime(d.year, d.month, d.day, hour, minute)

    @render.ui
    def eq_elevacion():
        """Ecuación viva de la elevación (paso 1). Se re-tipografía sola al cambiar lat/fecha/
        hora gracias al listener shiny:value de MathJax."""
        s = sun_at(current_dt(), latitude(), 0.0)
        latex = edu.elevation_eq_latex(latitude(), s["declination"],
                                       s["hour_angle"], s["apparent_elevation"])
        return ui.HTML(f"\\[{latex}\\]")

    def _spec():
        """Dict de la protección a partir de los inputs (siempre; ignora show_shading)."""
        def n(value, default):  # los input_numeric devuelven None si se vacían
            return default if value is None else float(value)

        return {"wall_az": n(input.wall_az(), 180.0), "depth": n(input.depth(), 0.6),
                "window_h": n(input.win_h(), 1.5), "window_w": n(input.win_w(), 1.2),
                "ext_left": n(input.ext_left(), 0.0), "ext_right": n(input.ext_right(), 0.0),
                "offset": n(input.offset(), 0.0),
                "fin_left": n(input.fin_left(), 0.0), "fin_right": n(input.fin_right(), 0.0)}

    @reactive.calc
    def _raw():
        """Snapshot del Taller: spec sólo si la protección está activada (show_shading)."""
        return (latitude(), current_dt(), _spec() if input.show_shading() else None)

    @reactive.calc
    def _raw_design():
        """Snapshot de los pasos de diseño (6–8): la protección SIEMPRE presente."""
        return (latitude(), current_dt(), _spec())

    # Snapshots "debounced": se recalcula al SOLTAR (tras una breve pausa), sin avalancha al
    # arrastrar. ``snap`` lo usa el Taller; ``snap_design`` los pasos de diseño.
    snap = _debounce(_raw, 0.3)
    snap_design = _debounce(_raw_design, 0.3)

    @render.plot
    def sunpath():
        s = snap()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        return render_sunpath(lat, current_dt=dt, year=dt.year, shading=spec,
                              shade_method=input.shade_method(),
                              show_protractor=input.show_protractor())

    @render.plot
    def window_diagram():
        s = snap()
        if s is None or s[2] is None:
            return _placeholder("Activa la protección para ver la sombra en la ventana")
        lat, dt, spec = s
        sun = sun_at(dt, lat, 0.0)
        return render_window_shadow(spec["wall_az"], spec["depth"], spec["window_h"],
                                    spec["window_w"], spec["offset"],
                                    sun["azimuth"], sun["apparent_elevation"],
                                    ext_left=spec["ext_left"], ext_right=spec["ext_right"],
                                    fin_left=spec["fin_left"], fin_right=spec["fin_right"])

    # ── Pasos 1–4 (F4): cada uno lee el snapshot compartido (lat, instante) ───────────
    @render.plot
    def chart_coords():
        s = snap()
        if s is None:
            return _placeholder("…")
        lat, dt, _spec = s
        sun = sun_at(dt, lat, 0.0)
        return render_coords(sun["azimuth"], sun["apparent_elevation"])

    @render.plot
    def chart_trayectoria():
        s = snap()
        if s is None:
            return _placeholder("…")
        lat, dt, _spec = s
        return render_sunpath(lat, current_dt=dt, year=dt.year, show_analemma=False,
                              layers={LAYER_ANILLOS, LAYER_RUMBOS, LAYER_REFERENCIA,
                                      LAYER_DIA, LAYER_SOL})

    @render.ui
    def readout_eventos():
        s = snap()
        if s is None:
            return ui.HTML("")
        lat, dt, _spec = s
        return ui.markdown(_eventos_md(day_events(dt.date().isoformat(), lat, 0.0)))

    @render.plot
    def chart_proyeccion():
        s = snap()
        if s is None:
            return _placeholder("…")
        lat, dt, _spec = s
        return render_sunpath(lat, current_dt=dt, year=dt.year, show_analemma=False,
                              layers=_PROJ_LAYERS.get(input.proj_stage(), frozenset()))

    @render.plot
    def chart_leer():
        s = snap()
        if s is None:
            return _placeholder("…")
        lat, dt, _spec = s
        wall_az = input.wall_az() if input.wall_az() is not None else 180.0
        return render_sunpath(lat, current_dt=dt, year=dt.year,
                              layers={LAYER_ANILLOS, LAYER_RUMBOS, LAYER_ANALEMA,
                                      LAYER_REFERENCIA, LAYER_DIA, LAYER_SOL},
                              facade_az=float(wall_az))

    @render.ui
    def readout_leer():
        s = snap()
        if s is None:
            return ui.HTML("")
        lat, dt, _spec = s
        wall_az = input.wall_az() if input.wall_az() is not None else 180.0
        return ui.markdown(_leer_md(sun_at(dt, lat, 0.0), float(wall_az)))

    # ── Pasos 5–7 (F5): usan snap_design (protección siempre presente) ────────────────
    @render.plot
    def chart_angulos():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        return render_sunpath(lat, current_dt=dt, year=dt.year, shading=spec,
                              show_protractor=True,
                              layers={LAYER_ANILLOS, LAYER_RUMBOS, LAYER_DIA, LAYER_SOL,
                                      LAYER_TRANSPORTADOR})

    @render.ui
    def readout_angulos():
        s = snap_design()
        if s is None:
            return ui.HTML("")
        lat, dt, spec = s
        sun = sun_at(dt, lat, 0.0)
        wall = spec["wall_az"]
        g = float(wall_solar_azimuth(sun["azimuth"], wall))
        vsa = float(vertical_shadow_angle(sun["azimuth"], sun["apparent_elevation"], wall))
        if math.isnan(vsa):
            return ui.markdown(
                f"- **HSA (γ):** {g:.0f}°\n\n"
                "El Sol **no ilumina** la cara de la ventana ahora (|γ| ≥ 90° o bajo el "
                "horizonte): no hay VSA que leer.")
        return ui.TagList(
            ui.markdown(f"- **HSA (γ):** {g:.0f}°\n"
                        f"- **Elevación α:** {sun['apparent_elevation']:.0f}°\n"
                        f"- **VSA (perfil):** {vsa:.0f}°"),
            ui.HTML(f"\\[{edu.vsa_relation_eq_latex(sun['apparent_elevation'], g, vsa)}\\]"),
        )

    @render.plot
    def chart_alero():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        spec_alero = {**spec, "fin_left": 0.0, "fin_right": 0.0}  # foco: solo el alero
        return render_sunpath(lat, current_dt=dt, year=dt.year, shading=spec_alero,
                              shade_method=input.shade_method(),
                              layers={LAYER_ANILLOS, LAYER_RUMBOS, LAYER_DIA, LAYER_SOL,
                                      LAYER_MASCARA})

    @render.plot
    def window_alero():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        sun = sun_at(dt, lat, 0.0)
        return render_window_shadow(spec["wall_az"], spec["depth"], spec["window_h"],
                                    spec["window_w"], spec["offset"],
                                    sun["azimuth"], sun["apparent_elevation"],
                                    ext_left=spec["ext_left"], ext_right=spec["ext_right"])

    @render.ui
    def eq_alero():
        s = snap_design()
        if s is None:
            return ui.HTML("")
        _lat, _dt, spec = s
        cutoff = overhang_full_shade_vsa(spec["depth"], spec["window_h"], spec["offset"])
        return ui.HTML(
            "\\[" + edu.overhang_vsa_eq_latex(spec["window_h"], spec["offset"],
                                              spec["depth"], cutoff) + "\\]")

    @render.plot
    def chart_celosia():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        return render_sunpath(lat, current_dt=dt, year=dt.year, shading=spec,
                              shade_method=input.shade_method(),
                              layers={LAYER_ANILLOS, LAYER_RUMBOS, LAYER_DIA, LAYER_SOL,
                                      LAYER_MASCARA})

    @render.plot
    def window_celosia():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        sun = sun_at(dt, lat, 0.0)
        return render_window_shadow(spec["wall_az"], spec["depth"], spec["window_h"],
                                    spec["window_w"], spec["offset"],
                                    sun["azimuth"], sun["apparent_elevation"],
                                    ext_left=spec["ext_left"], ext_right=spec["ext_right"],
                                    fin_left=spec["fin_left"], fin_right=spec["fin_right"])

    @render.ui
    def readout_celosia():
        s = snap_design()
        if s is None:
            return ui.HTML("")
        _lat, _dt, spec = s
        parts = []
        for side, fin in (("izquierda", spec["fin_left"]), ("derecha", spec["fin_right"])):
            if fin > 0:
                hsa = fin_full_shade_hsa(fin, spec["window_w"])
                parts.append(ui.markdown(f"**Aleta {side}** (prof. {fin:.2f} m):"))
                parts.append(ui.HTML(
                    "\\[" + edu.fin_hsa_eq_latex(spec["window_w"], fin, hsa) + "\\]"))
        if not parts:
            parts = [ui.markdown(
                "Añade una **aleta** (izquierda o derecha) en el panel para ver su **HSA de "
                "corte** y cómo cierra la máscara por los lados, donde el alero no llega.")]
        return ui.TagList(*parts)

    # ── Paso 8 (F6): impacto estacional ───────────────────────────────────────────────
    @render.plot
    def chart_impacto():
        s = snap_design()
        if s is None:
            return _placeholder("…")
        lat, dt, spec = s
        return render_impact(lat, spec, year=dt.year)

    @render.ui
    def readout_impacto():
        s = snap_design()
        if s is None:
            return ui.HTML("")
        lat, dt, spec = s
        return ui.markdown(_impacto_md(impact_summary(lat, spec, year=dt.year)))


app = App(app_ui, server)
