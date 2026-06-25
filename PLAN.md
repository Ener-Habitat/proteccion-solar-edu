# PLAN — Rediseño educativo «paso a paso»

> Rama: `rediseno-educativo`. Documento de trabajo para revisar **antes** de implementar.
> Estado: propuesta. Marca/edita lo que quieras y lo ajustamos.

## 1. Objetivo

Transformar la app —hoy una **herramienta de diseño** (sidebar + dos cartas en vivo)— en una
**experiencia educativa guiada** que enseñe, *en orden y construyendo sobre lo anterior*, el
**flujo de resolución** completo:

1. entender qué es y cómo se lee la **carta solar estereográfica**, y
2. a partir de ella, **diseñar** una protección solar y **evaluar su impacto**.

Sin perder nada de lo que ya existe: la herramienta actual se conserva íntegra como **Taller
libre** al final del recorrido.

## 2. Público y enfoque pedagógico

- **Quién:** estudiantes de **licenciatura de arquitectura e ingeniería en México**.
- **Contexto que se asume y se aprovecha:** latitudes mexicanas (**~14° a 32° N**), clima
  mayormente **cálido / dominado por enfriamiento** → el problema típico es **sombrear en
  sobrecalentamiento** (sol alto de verano) **sin** bloquear el sol bajo de invierno cuando se
  desea ganancia. El sol pasa **al norte** a mediodía en verano para buena parte del país
  (lat < 23.5°): un hecho contraintuitivo que la carta hace evidente.
- **Principio rector:** cada paso = una pieza del método, con **una idea, una ecuación viva y
  una figura interactiva**. Se avanza con *Siguiente* solo cuando la pieza anterior ya tiene
  sentido. Lo técnico-avanzado (métodos de máscara, transportador, formas cerradas) queda
  disponible pero **plegado**, para no saturar al principiante.
- **Hilo conductor (problema ancla):** **el alumno elige su caso en la Intro** (ciudad +
  orientación de la ventana); ese caso atraviesa todos los pasos para que latitud, fecha, hora,
  orientación y protección **se arrastren** de un paso al siguiente y vea el mismo Sol recorrer
  todo el método. Los **presets de ciudad mexicana muestran su latitud** junto al nombre
  (ciudad↔latitud explícita), de modo que elegir ciudad es también una lección de geografía
  solar.

## 3. Decisiones ya tomadas (de la revisión inicial)

| Tema | Decisión |
|---|---|
| Estructura | **Pasos guiados (Siguiente/Anterior) como modo principal + Taller libre** que conserva la herramienta actual completa. |
| Impacto | **Geométrico, sin nuevas dependencias** (numpy + matplotlib): horas/fechas sombreadas vs. expuestas, sombra estacional verano↔invierno, % de ventana cubierta. *Nada de pvlib/scipy en runtime.* |
| Pedagogía | **Solo demostración interactiva** (explicación + figura viva por paso). Sin ejercicios ni autoevaluación en esta etapa. |
| Presets de ciudad | **Sí**, lista de ciudades mexicanas; cada preset **evidencia su latitud** (la muestra junto al nombre, p. ej. «Mérida — 20.97° N»), para que el alumno relacione ciudad↔latitud. |
| Caso ancla | **Lo elige el alumno en la Intro** (ciudad + orientación de ventana); a partir de ahí se arrastra por todos los pasos. |
| Ecuaciones | **MathJax** (tipografía matemática real) desde CDN, con valores sustituidos en vivo. |
| Paso 8 (impacto) | **Mapa fecha × hora** (meses × hora solar) coloreado sombreado/expuesto/sin sol. |

Restricción técnica heredada (no negociable): **100 % en el navegador** vía Shinylive/Pyodide,
sitio estático en GitHub Pages, **sin servidor**. Toda adición debe ser compatible con Pyodide
(solo `numpy` + `matplotlib` en runtime, más Shiny y, opcionalmente, MathJax desde CDN).

## 4. El flujo de resolución (los pasos)

Barra de pasos superior (resaltando el actual) + navegación *Anterior / Siguiente*:

```
[ Intro ][ 1·Coordenadas ][ 2·Trayectoria ][ 3·Proyección ][ 4·Leer la carta ]
[ 5·Ángulos de sombra ][ 6·Alero ][ 7·Celosía ][ 8·Impacto ][ ★ Taller libre ]
```

Cada paso comparte el **mismo estado reactivo** (latitud, fecha, hora, ventana, protección):
los controles **aparecen cuando se necesitan** y persisten. Resumen de cada paso:

| # | Paso | Idea central | Figura interactiva | Controles que se introducen |
|---|------|--------------|--------------------|------------------------------|
| 0 | **Intro** | Por qué proteger: confort y energía en clima cálido mexicano; el método en un vistazo. **Aquí el alumno arma su caso ancla.** | Imagen/diagrama del recorrido. | **Preset de ciudad (muestra su latitud) + orientación de la ventana** → define el caso. |
| 1 | **Coordenadas** | El Sol se ubica con **azimut** (rumbo) y **elevación** (altura). | Diagrama bóveda→2 ángulos; punto del Sol movible. Ecuación viva de α y azimut con valores actuales. | Hora (mueve el Sol). |
| 2 | **Trayectoria** | El Sol traza un **arco diario** que cambia con la **fecha** y la **latitud**; solsticios/equinoccios. Mediodía al **norte** en verano para lat<23.5°. | Trayectoria del día sobre el horizonte; al cambiar fecha/lat se ve el cambio. Orto/ocaso/mediodía. | Fecha, latitud. |
| 3 | **Proyección** | Cómo **aplanamos la bóveda**: proyección **estereográfica** (conforme). Círculos = elevación, radios = azimut. | Construcción **por capas** de la carta: horizonte → anillos → rumbos → trayectorias. | (toggles de capa, didácticos) |
| 4 | **Leer la carta** | **Ubicar el Sol** para una fecha/hora; leer orto/ocaso; **¿cuándo da el sol a una fachada?** según su orientación. | Carta completa + lectura numérica; sombra de orientación de fachada. | Orientación (azimut) de la pared. |
| 5 | **Ángulos de sombra** | **HSA** (horizontal) y **VSA / ángulo de perfil** (vertical) relativos a la ventana; el **transportador** de Olgyay. | Carta con **transportador** (arcos VSA / rectas HSA) + ventana resaltada; HSA/VSA actuales. | (transportador on) |
| 6 | **Alero** | Diseñar un **alero horizontal**: `VSA_corte = arctan((H+offset)/profundidad)`. Más profundo → corta sol más bajo. Extensiones laterales. | **Máscara de sombra** del alero sobre la carta + esquema de ventana (sección/VSA). | Alto/ancho ventana, profundidad, extensiones, separación. |
| 7 | **Celosía** | **Aletas verticales** (HSA de corte) y su **combinación** con el alero: la máscara es la **envolvente** de ambos. | Máscara compuesta sobre la carta + planta/HSA en el esquema. | Aletas izq./der. |
| 8 | **Impacto** | **Evaluar**: ¿qué horas/fechas quedan sombreadas vs expuestas? **Verano sombreado / invierno asoleado**; % de ventana cubierta. | **Mapa fecha × hora** (sombreado / expuesto / sin sol) con solsticios y equinoccios marcados + esquema de ventana. | (lectura; reusa todo lo anterior). |
| ★ | **Taller libre** | Exploración sin guías. | **La app actual íntegra** (sidebar + carta + ventana). | Todos. |

> El recorrido es lineal pero no bloqueante: se puede saltar a cualquier paso desde la barra.

## 5. Arquitectura técnica

### 5.1 Navegación y layout
- **Stepper + `ui.navset_hidden`** controlado por botones *Anterior/Siguiente* (vía
  `ui.update_navs` / `nav_select`) y por clic en la barra de pasos. Un solo `App`; cada paso es
  un panel.
- Por paso: **panel de explicación** (texto + ecuación viva) **+ figura** **+ solo los controles
  relevantes** a ese paso. Patrón responsivo: explicación arriba/izquierda, figura dominante.
- **Taller libre** = el `page_sidebar` actual, encapsulado como último panel (reutiliza el
  `server` actual sin cambios funcionales).

### 5.2 Estado compartido
- Un único conjunto de inputs reactivos (lat, fecha, hora, ventana, protección, ciudad)
  vive a nivel de `server`; **todos los pasos leen del mismo estado** → el hilo conductor se
  arrastra solo. Se conserva el `_debounce` actual.
- **Presets de ciudad** que fijan latitud (pendiente del README, encaja aquí): nuevo
  `data/cities.py`. La etiqueta del selector **evidencia la latitud** (p. ej. «Mérida —
  20.97° N»). Lista propuesta (rango de latitudes/climas MX): **Hermosillo (29.1°N), La Paz
  (24.1°N), Monterrey (25.7°N), CDMX (19.4°N), Temixco (18.85°N), Mérida (20.97°N), Tuxtla
  Gutiérrez (16.75°N)**. Opción **«Personalizado»** que libera el slider de latitud.

### 5.3 Contenido educativo
- `content/edu.py` (previsto en DESIGN.md): textos por paso en **markdown** + plantillas de
  **ecuaciones vivas** (LaTeX con valores sustituidos).
- **MathJax desde CDN** vía `ui.head_content` (decisión confirmada). Las fórmulas clave
  (declinación δ, ecuación del tiempo E, elevación α, azimut, VSA/HSA de corte) se muestran con
  **valores actuales sustituidos** y se recalculan al mover los inputs. ⚠️ *Riesgo conocido*
  (DESIGN.md §panel educativo): hay que **re-tipografiar tras cada update reactivo**
  (`MathJax.typesetPromise()`). **Spike previo (F3)** para confirmar que dispara bien con la
  reactividad de Shiny (probable `@render.ui` que reinyecta el bloque + `typesetPromise`). Si en
  Shinylive el re-typeset resultara frágil, fallback mínimo a fórmulas como figura matplotlib
  **solo en los bloques afectados** (MathJax sigue siendo la vía por defecto).

### 5.4 Render por capas (refactor clave de `charts/sunpath.py`)
- Hoy `render_sunpath` dibuja **todo** siempre. Para los pasos 2–3 se necesita **construir la
  carta por capas**. Refactor: añadir un parámetro `layers` (conjunto/flags) que seleccione qué
  dibujar: `horizonte`, `anillos`, `rumbos`, `analema`, `trayectorias_ref`, `dia_actual`,
  `sol`, `transportador`, `mascara`. Compatibilidad: por defecto = todas (comportamiento
  actual intacto → no rompe el Taller libre ni los tests).

### 5.5 Figuras nuevas (numpy + matplotlib, cero deps)
- `charts/coords.py` — **diagrama de coordenadas** (paso 1): bóveda esquemática con azimut y
  elevación anotados sobre el Sol actual. (Alternativa ligera: anotar sobre la propia carta.)
- `charts/impact.py` — **impacto estacional** (paso 8): **mapa fecha × hora** (eje x = meses /
  año, eje y = hora solar) coloreado en tres estados — *sombreado por la protección* /
  *expuesto al sol directo* / *sin sol* (noche o tras la fachada) — usando `solar.geometry` +
  `solar.shading.shaded_fraction`. Marcadores de solsticios/equinoccios para leer de un vistazo
  el contraste **verano sombreado ↔ invierno asoleado**. (Barras por mes quedan como posible
  extensión futura, no en este alcance.)
- Reúso del `charts/window.py` actual en pasos 6–8, con **un cambio**: el **alzado debe verse
  desde el exterior**, mirando la ventana **de frente** (no la vista interior actual, rotulada
  en el commit `de9e25f`). Implica **invertir el eje horizontal** del alzado e intercambiar los
  rótulos de rumbo de los bordes (izquierda↔derecha) y la posición de extensiones/aletas para
  que correspondan a la vista exterior. La planta y la sección se revisan para quedar coherentes
  con esa orientación. *Pedagógicamente:* es la vista natural de fachada (como en un plano de
  arquitectura) y hace que el rumbo de cada borde coincida con la carta solar.

### 5.6 Núcleo solar
- **Sin cambios** en `solar/position.py`, `solar/geometry.py`, `solar/shading.py` salvo, si
  acaso, helpers de agregación para el gráfico de impacto (p. ej. horas expuestas/sombreadas por
  fecha), que se añaden con sus tests. El motor científico y su validación quedan intactos.

## 6. Cambios por archivo (resumen)

| Archivo | Acción |
|---|---|
| `app.py` | **Reescritura grande de la UI**: stepper + navset_hidden + paneles por paso + Taller libre. Server: render por paso, navegación, estado compartido. |
| `charts/sunpath.py` | Refactor → parámetro `layers` (retrocompatible). |
| `charts/window.py` | **Alzado desde el exterior** (de frente): invertir eje horizontal, intercambiar rótulos de rumbo y posición de extensiones/aletas; revisar coherencia de planta/sección. Ajustar tests asociados. |
| `charts/coords.py` | **Nuevo** — diagrama de coordenadas (paso 1). |
| `charts/impact.py` | **Nuevo** — impacto estacional (paso 8). |
| `content/edu.py` | **Nuevo** — textos y ecuaciones por paso. |
| `data/cities.py` | **Nuevo** — presets de ciudades mexicanas (lat). |
| `solar/geometry.py` | Posible helper de agregación para impacto (con tests). |
| `tests/` | Tests para `charts/impact` (conteos) y `data/cities`; los existentes deben seguir verdes. |
| `README.md` / `DESIGN.md` | Actualizar al nuevo flujo educativo. |

## 7. Plan de implementación (incremental, cada fase deja la app funcionando)

- [x] **F0 · Andamiaje de navegación.** Stepper (navset_pill) + Anterior/Siguiente; Taller
      libre = app actual como último panel.
- [x] **F1 · Estado compartido + presets.** Sidebar persistente (estado único); `data/cities.py`
      con latitud visible y sincronía ciudad↔latitud.
- [x] **F2 · Render por capas** en `charts/sunpath.py` (retrocompatible; Taller libre intacto).
- [x] **F3 · Contenido + ecuaciones vivas.** `content/edu.py` + MathJax con re-typeset reactivo
      (**verificado en el navegador** — sin fallback).
- [x] **F4 · Pasos 1–4** (coordenadas, trayectoria, proyección, leer la carta). Incluye
      `charts/coords.py` y el param `facade_az`.
- [x] **F5 · Pasos 5–7** (ángulos, alero, celosía): transportador y máscaras; reusa
      `charts/window.py`. Gating fino del sidebar por paso.
- [x] **F6 · Paso 8 · Impacto.** `charts/impact.py` (mapa fecha×hora + balance estacional).
- [x] **F7 · Pulido**: tooltips `?`, Reset, navegación con extremos deshabilitados + progreso,
      foco visible/áreas táctiles/móvil; README/DESIGN actualizados.
- [x] **Alzado desde el exterior** (`charts/window.py`): reflejo horizontal, rótulos y
      extensiones/aletas intercambiados; física intacta.
- [x] **F8 · Verificación**: `uv run pytest` (95 verdes) + `shinylive export` y prueba del sitio
      estático local (index/app.json/pyodide OK). *Pendiente: merge a `main`.*

## 8. Riesgos y mitigaciones

- **MathJax + reactividad en Shinylive** (re-typeset). → Spike temprano (F3); fallback a
  fórmulas en matplotlib.
- **Peso/tiempo de carga en Pyodide** al crecer la UI. → No añadir deps; figuras bajo demanda;
  mantener `_debounce`.
- **Estado en la URL** para compartir un paso/config (deseable, en README). → Evaluar
  viabilidad en Shinylive; **no** bloquea el MVP.
- **Complejidad del paso 8** (mapa fecha×hora). → Empezar con malla gruesa; refinar.
- **No romper lo existente**: el Taller libre y los tests son la red de seguridad; cada refactor
  debe mantenerlos verdes.

## 9. Fuera de alcance (por ahora)

- Irradiancia / energía con pvlib (Fase 3 del roadmap original).
- Ejercicios, quizzes o seguimiento de progreso del alumno.
- Exportar CSV/figuras y multilenguaje (queda como futuro).

## 10. Criterios de aceptación

- Un alumno puede recorrer **Intro → 8** y, sin tocar el Taller, **entender** qué es la carta
  estereográfica, **cómo leerla**, **cómo diseñar** un alero/celosía y **ver el impacto**
  estacional — todo con el **mismo caso** arrastrándose entre pasos.
- El **Taller libre** conserva el 100 % de la funcionalidad actual.
- `uv run pytest` verde; el sitio **exporta y corre** estático sin servidor.
- Cero dependencias nuevas en runtime.

---

### Decisiones de la revisión (cerradas)

1. **Ciudades preset:** sí — Hermosillo, La Paz, Monterrey, CDMX, Temixco, Mérida, Tuxtla
   Gutiérrez + «Personalizado»; cada una **muestra su latitud** en la etiqueta.
2. **Caso ancla:** lo **elige el alumno en la Intro** (ciudad + orientación).
3. **Ecuaciones:** **MathJax** (con valores vivos sustituidos).
4. **Impacto (paso 8):** **mapa fecha × hora**.
