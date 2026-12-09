# PROGRESO

Registro de cada sesión de trabajo con Claude Code: qué se hizo, qué sigue y qué está bloqueado. La entrada más reciente va arriba. Al empezar una sesión, Claude lee este archivo y `git log` para saber dónde quedó el trabajo.

Formato:

```
## AAAA-MM-DD · integrante · rama
- Hecho: …
- Verificado: (pruebas que corrieron y su resultado)
- Sigue: …
- Bloqueado: … (o «nada»)
```

---

## 2026-12-09 · Samuel · sesion-3-motor-base
- Hecho:
  - `specs/motor-base/SPEC.md`: 4 funciones, reglas marcadas [OBS]/[PROP], criterios de aceptación, sin preguntas para Ignacio.
  - `backend/` como proyecto Python: `pyproject.toml` (Python ≥3.12, como dice backend/CLAUDE.md; FastAPI y uvicorn; extra `dev` con pytest y httpx), `app/main.py` con `GET /salud`, `tests/conftest.py` con los fixtures `esperado` (lee `tools/paridad/esperados/`) y `legacy_js` (evalúa `PF_Todo.gs` en Node; sin `node` falla, salvo con `PARIDAD_SIN_NODE=1`).
  - Portadas: `pfRandom_` → `motor/azar.py` (`mulberry32`), `pfFmt_` y `pfMiles_` → `motor/formato.py` (`fmt`, `miles`, con `redondear_js` = Math.round y `texto_js` = String() de JS), `pfConfigPorDefecto` → `motor/config.py` (`config_por_defecto`, dict nuevo en cada llamada).
  - **Decisión del equipo:** `pfRandom_` va en un módulo propio, `motor/azar.py`, y no en `fotografia.py`. Lo usan la fotografía, los movimientos con reubicación y la verificación completa (§5.6.2). Se movieron la fila del INVENTARIO y la tabla de ARQUITECTURA. Además, ARQUITECTURA cita ahora §7.4 para `config.py` (antes decía §4.6).
  - INVENTARIO: las 4 filas pasan a `con paridad`. Resumen: 277 pendientes del motor o la API y 4 con paridad.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest`: 90 pruebas pasan y ninguna se omite. Cubren G-01 (`==`), la parte `fmt` de G-03, los asertos de runTestsPF l. 5877-5894 y la comparación en vivo con Node:
    - 200 valores para 26 semillas: negativas, ≥2³², >2^53, decimales, texto, None, bool, NaN y ±Infinity.
    - 42 entradas de `pfFmt_`: texto, None, bool, 1e21, 10**400, ±Infinity y NaN.
    - 14 entradas de `pfMiles_`.
  - Segunda mirada en una sesión nueva: 0 diferencias en unas 104 000 entradas de `fmt`, `miles` y `texto_js`. Encontró 5 problemas y todos se corrigieron:
    - Los enteros enormes hacían caer el formato.
    - La semilla mayor que 2^53 daba otra secuencia, y las semillas no enteras se rechazaban. Ahora se aplica ToUint32 completo, así que 12345.0 ya no hace caer el motor.
    - Sin Node, las pruebas en vivo se omitían en silencio. Ahora fallan, salvo con `PARIDAD_SIN_NODE=1`.
    - Los tipos no previstos valían 0 sin avisar. Ahora lanzan `TypeError`; `numbers.Real` y numpy se aceptan. También comparan la configuración (claves, orden y valores) y comprueban que `motor/` no importa módulos de E/S y que sus módulos tienen menos de 400 líneas.
  - `uvicorn app.main:app` → `GET /salud` responde 200 `{"estado":"ok"}`.
  - `legacy/` y `tools/paridad/esperados/` sin cambios.
- Diferencia con el HANDOFF (manda el código): §5.6.3 recomendaba `floor(x + 0.5)` para `Math.round`. Con 0.49999999999999994 esa fórmula da 1 y `Math.round` da 0, así que se implementó `x − floor(x) ≥ 0.5`. No cambia ningún G-xx. §5.6.3 ya está corregido y apunta a `redondear_js`.
- Aviso: la prueba de `/salud` muestra una advertencia de Starlette porque `TestClient` usa `httpx`. No falla.
- Sigue: Sesión 4, catálogo y normalización en `motor/catalogo.py`. Portar `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_` y `pfNormalizarCurso_` contra la parte de paralelos y `token` de G-03. B-01…B-03 se reproducen tal cual (V-09 sigue pendiente con Ignacio). Al portar `pfBarajar_`, decidir si va a `azar.py`.
- Bloqueado: importación (V-01…V-03). Siguen abiertas V-06…V-12 y V-16; ninguna frena el motor.

## 2026-12-09 · Felipe · decisiones-ignacio-2026-12-09
- Hecho: se anotaron las respuestas de Ignacio del 2026-12-09.
  - **Despliegue (antes D1, HANDOFF V-15 parcial):** FastAPI en un servidor propio entregado al equipo; los datos de acceso están pendientes. ARQUITECTURA A5. Queda abierto D5 (dónde se publica el frontend).
  - **Alcance (V-05) y predicción (V-04): se migra todo, A–G.** C y F se migran como su equivalente web. G se migra como importación: los datos reales de `test.gs` nunca entran al repositorio. ARQUITECTURA A6, con `prediccion.py` y `fo.py` agregados a los módulos.
  - HANDOFF §2.2, §12 y §13 actualizados. ARQUITECTURA ahora cita §13 en vez de §9.
  - INVENTARIO: las 84 filas en «decisión pendiente» (Prediccion, ParametrosPrediccion, evaluar_fo, ConfiguracionFO, copiarCursosAProfes y test.gs) pasan a `pendiente` o `pendiente (UI)`. Resumen: 281 del motor o la API, 168 de interfaz, 0 por decidir. `tools/generar_inventario.py` cambió igual, para que regenerarlo no deshaga los estados.
- Verificado: no queda ninguna fila «decisión pendiente (HANDOFF …)» en el INVENTARIO y los conteos del resumen coinciden con las filas.
- Sigue: Sesión 3, esqueleto de `backend/` más `config.py`, `formato.py` y `mulberry32` (G-01, G-03). Cuando lleguen los datos del servidor, anotarlos fuera del repositorio y decidir D5.
- Bloqueado: importación (V-01…V-03). Siguen abiertas las preguntas de reglas V-06…V-12 y V-16; ninguna frena el motor.

## 2026-12-09 · Felipe · sesion-2-paridad
- Hecho:
  - `tools/paridad/`: `cargar-legacy.js` carga `PF_Todo.gs` sin modificarlo, en `vm` y con stubs vacíos de las APIs de Google. También se agregaron `run-tests-pf.js`, `generar-esperados.js`, `handoff-11.js` (cifras de §11 como datos) y `comparar-handoff.js`. Se reescribió el README.
  - `fixtures/escenario-b/`: escenario B de §11 (inventado) con la forma de la grilla antigua (`horario.json`, `prediccion.json`, `config.json`) y su README.
  - `tools/paridad/esperados/G-01.json … G-12.json`, generados con las funciones originales. G-11 reproduce `simularCompleto` (PF_App.html) con las mismas llamadas a `PF_Todo.gs`.
  - HANDOFF: V-17 cerrado con el recuento comprobado. §0 y §1 ya no hablan de anexos «por generar» y apuntan a `tools/paridad/`. §11 dice que fue reverificado.
  - `specs/paridad/SPEC.md`.
- Verificado:
  - `node tools/paridad/run-tests-pf.js` → «TODO OK (293 comprobaciones)», 0 fallas. Son 292 afirmaciones: runTestsPF cuenta una línea vacía (l. 6474-6475). V-17 resuelto: la cifra distinta de la bitácora venía de una ejecución cortada y se descarta.
  - `node tools/paridad/comparar-handoff.js` → 112/112 cifras de §11 coinciden con el código: ninguna diferencia.
  - `generar-esperados.js` es determinista: el md5 de los 12 archivos no cambió entre dos ejecuciones.
  - `legacy/` sin cambios.
  - INVENTARIO sin cambios de estado: no se portó ninguna función, y `runTestsPF`/`pfFixture_` siguen en «portar como pruebas».
- Sigue: portar `runTestsPF` a pytest (primera batería, sobre `pfFixture_`) y empezar el motor Python con `pfRandom_` → G-01 como primera prueba de paridad contra `esperados/`.
- Bloqueado: formato de importación (V-01…V-04, pendiente con Ignacio).

## 2026-12-09 · Felipe · sesion-1-higiene
- Hecho:
  - Hook de `legacy/` multiplataforma: usa `python3` si funciona y si no `python` (en Windows `python3` era el alias roto de la Store y el hook no bloqueaba nada). Mensaje en UTF-8.
  - Referencias al HANDOFF v2: el INVENTARIO y su generador citaban la numeración de la v1 (§3.x, §9.x). Ahora citan §4.x/§5.x y los vacíos V-xx. También se corrigieron ARQUITECTURA, CLAUDE.md y la skill (§5.6 para paridad; §10 B-01…B-03 para las rarezas).
  - HANDOFF §0, §5 y §11: los anexos `motor-referencia-pf.js` y `escenario-prueba-B.json` no se conservaron; ahora apuntan a `tools/paridad/` y `fixtures/escenario-b/`, que se rehacen en la Sesión 2.
  - `tools/paridad/README.md`: recuento de `runTestsPF` corregido a 293 comprobaciones, citando V-17. Python mínimo: 3.12 o superior.
- Verificado: el hook devuelve código 2 con una ruta en `legacy/` y 0 con una en `docs/`; un Write real en `legacy/` fue bloqueado. No quedan citas a §3.x ni a §9.x en INVENTARIO, ARQUITECTURA ni CLAUDE.md.
- Sigue: Sesión 2, harness de paridad. Cargar `PF_Todo.gs` en Node sin modificarlo, correr `runTestsPF` (resuelve V-17), crear `fixtures/escenario-b/` y generar `tools/paridad/esperados/` (G-01…G-12).
- Bloqueado: formato de importación (V-01…V-04, pendiente con Ignacio).

## 2026-12-09 · equipo · main
- Hecho: estructura inicial del repositorio; HANDOFF, INVENTARIO (borrador automático, 537 funciones), CLAUDE.md, plantilla de SPEC, hook que protege legacy/ y skill portar-funcion.
- Verificado: nada todavía (no hay código).
- Sigue:
  1. Crear el tablero en GitHub Projects y llevar a la revisión semanal la decisión de GitHub Pages frente a FastAPI (docs/ARQUITECTURA.md, D1).
  2. Revisar el INVENTARIO: las 42 filas «revisar destino» y las que mezclan lógica con lectura de hojas.
  3. Script de paridad (tools/paridad/) con los datos de prueba de `pfFixture_`.
  4. Prototipo de la semana 1: cargar datos inventados, mostrar la semana y las cifras globales.
- Bloqueado: formato de importación (HANDOFF §9.A, pendiente con Ignacio).
