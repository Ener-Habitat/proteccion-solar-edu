# sun-protections

App web **educativa e interactiva** que enseña, **paso a paso**, a leer la **carta de
trayectoria solar estereográfica** y a **diseñar protecciones solares de ventanas** (alero,
extensiones, aletas) y evaluar su **impacto** estacional. Pensada para estudiantes de
**licenciatura de arquitectura e ingeniería en México**.

Corre **100 % en el navegador** vía [Shinylive](https://shiny.posit.co/py/docs/shinylive.html)
(Shiny for Python compilado a WebAssembly con Pyodide). Se publica como sitio **estático** en
GitHub Pages: **sin servidor**.

## El recorrido (paso a paso)

Flujo guiado (botones *Anterior / Siguiente* + barra de pasos) con un **caso ancla** que el
alumno elige en la Intro (ciudad mexicana → latitud, + orientación de la ventana) y que se
arrastra por todos los pasos:

1. **Coordenadas** — azimut y elevación; ecuación viva de α (MathJax).
2. **Trayectoria** — arco del día según fecha/latitud; orto, ocaso, mediodía.
3. **Proyección** — la carta estereográfica construida **capa por capa**.
4. **Leer la carta** — ubicar el Sol; cuándo da el sol a una fachada según su orientación.
5. **Ángulos de sombra** — HSA y VSA; el transportador de Olgyay.
6. **Alero** — VSA de corte = `arctan((H+sep)/prof)`; máscara y sección de ventana.
7. **Celosía** — aletas verticales (HSA de corte) y la máscara compuesta.
8. **Impacto** — mapa **fecha × hora** (sin sol / expuesta / sombreada): *verano sombreado,
   invierno asoleado*.
9. **★ Taller libre** — la herramienta completa para explorar sin guías.

## Qué hace (componentes)

- **Carta de trayectoria solar estereográfica**: solsticios/equinoccios + 7 arcos de
  referencia, analema horario, día seleccionado en rojo con marcadores de hora y posición
  del Sol. Depende solo de **latitud + fecha + hora solar** (la longitud no afecta la
  trayectoria aparente). Render **por capas** para construirla progresivamente.
- **Diseño de protección (celosía)**: máscara de sombra total real proyectada sobre la carta,
  con los ángulos de corte **VSA** (profundidad) y **HSA** laterales (extensiones/aletas).
- **Esquema de ventana** en proyección ortográfica alineada (planta · sección · alzado) con
  la sombra real a la hora elegida y las cotas/ángulos relacionados.
- **Mapa de impacto** fecha × hora del sol directo en la ventana a lo largo del año.

## Precisión

La posición solar usa el algoritmo **NOAA / Jean Meeus** en **numpy puro** (sin pvlib ni
scipy en runtime → carga ligera). Validado contra el SPA de `pvlib`: error máximo
**~0.014° en elevación** y **~0.06° en azimut** para todo un año en latitudes de −34° a 70°.

## Desarrollo

Requiere [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # instala dependencias
uv run pytest                    # corre los tests (valida contra pvlib)
uv run shiny run app.py          # app de desarrollo en http://127.0.0.1:8000
```

La suite de pruebas (posición solar, geometría y sombreado) está documentada en
[`TESTS.md`](TESTS.md). La **metodología analítica** del borde de sombra 100% (alero, aleta y
celosía completa en forma cerrada, validada contra el ray casting) está en
[`docs/metodologia-sombra.md`](docs/metodologia-sombra.md).

### Exportar el sitio estático (como en producción)

```bash
uv run shinylive export . _site
uv run python -m http.server --directory _site --bind localhost 8008
```

> **Nota Pyodide:** `requirements.txt` declara los paquetes que el navegador instala en
> runtime. La app usa solo `numpy` y `matplotlib` (ambos provistos por Pyodide); `pvlib`
> queda como dependencia de desarrollo (validación en los tests).

## Estructura

```
app.py              UI Shiny: recorrido (pasos) + Taller libre (orquesta; no calcula)
solar/
  position.py       posición solar NOAA/Meeus (numpy puro)
  geometry.py       trayectorias, analema, eventos del día (hora solar por longitud)
  shading.py        geometría de sombreado (VSA, HSA, fracción, malla)
charts/
  sunpath.py        carta estereográfica (render por capas; transportador; máscara; fachada)
  coords.py         diagrama de coordenadas (azimut en planta · elevación en perfil)
  window.py         esquema de ventana (planta · sección · alzado)
  impact.py         mapa de impacto fecha × hora + balance estacional
content/
  edu.py            textos por paso + ecuaciones vivas (LaTeX para MathJax)
data/
  cities.py         presets de ciudades mexicanas (latitud visible en la etiqueta)
tests/              validación (incl. contra pvlib)
```

## Próximos desarrollos

El recorrido educativo y la herramienta están completos (ver [`PLAN.md`](PLAN.md)). Ya
incorporados: presets de ciudad con latitud visible, lectura numérica por paso, ecuaciones
vivas (MathJax), botón **Reset**, **tooltips** de ayuda y pulido responsivo/accesible.

Pendientes, por prioridad:
- **Estado en la URL** para compartir una configuración (evaluar viabilidad en Shinylive).
- **Impacto cuantitativo** con irradiancia (pvlib, cielo despejado) — fase opcional, añade
  dependencias de runtime.
- **Exportar** figura/CSV del caso y del mapa de impacto.

## Despliegue

Cada push a `main` exporta y publica en **GitHub Pages** mediante GitHub Actions
(`.github/workflows/deploy.yml`).
