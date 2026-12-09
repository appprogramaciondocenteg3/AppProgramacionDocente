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

## 2026-12-09 · Samuel Astudillo (con Claude Code) · prototipo-v1 (etapa F)
- Hecho:
  - **F1:** API REST de escenarios: importar, ver, evaluar, sugerencias, movimientos (409 por versión) y exportar. La vista incluye las asignaturas con su semestre para el filtro R-UI-02.
  - **F2:** interfaz en Angular 22 (standalone, señales, sin zone.js):
    - importación con su informe;
    - la semana 5 × 7 con los modos Normal y Mover (R-UI-01) y filtro de asignaturas por semestre (R-UI-02);
    - cifras con diferencias contra la fotografía inicial (R-UI-03) y colores por asignatura (R-UI-04);
    - en modo Mover, el Δ de alumnos con choque ÷R en cada bloque, con rayas ocre donde hay avisos; el panel muestra la vista previa, las salas libres, Aplicar o «Mover de todos modos» (V-07) y Descartar;
    - exportar en XLSX y CSV.
    - `fmt`, `signo` y `tono` copiados de legacy/; `fmt` con paridad contra `unidades.json`.
  - **F3:** README («Cómo usarla», «Cómo correrla en local»), ARQUITECTURA (API y frontend), comandos en `frontend/CLAUDE.md` y `.claude/launch.json` para el navegador integrado. En el SPEC de prototipo-v1, «Verificación de punta a punta» con un movimiento concreto del demo.
  - INVENTARIO: `fmt` con paridad; `signo` y `tono` probadas; `R`, `semestreDe` y `alternarAsignatura` portadas; `esc` no se migra (Angular escapa al interpolar).
- Verificado:
  - `pytest`: 493 pruebas pasan. Incluye `test_movimiento_del_spec_prototipo_v1`: DMO1101-01 de Ma 3-4 a Vi 9-10 da Δ = −22 alumnos simulados con choque (−1,1 por semestre) en el código antiguo y en el motor; aplicado, la barra pasa de 24,3 a 22,7. `ruff` y `mypy` no reportan errores.
  - `npx ng test --watch=false`: 18 pruebas pasan. Incluyen la paridad de `fmt`, el 409, y que un texto importado con `<img onerror>` se muestra como texto. `npx ng build` compila. La búsqueda de `innerHTML`, `bypassSecurityTrust` y `toFixed` en `frontend/src` no encuentra nada.
  - `node tools/paridad/generar_esperados.mjs`: «Todo calza», y `fixtures/` no cambia.
  - A mano, en el navegador integrado con el backend real: importar el demo, mover DMO1101-01 de Vi 3-4 a Mi 11-12 (Δ 0, versión 2), exportar XLSX y CSV (`horario-v2.*`). En ancho de celular (375 px), los paneles se apilan y solo la semana se desplaza en horizontal.
- Sigue:
  - Revisar con Ignacio los SPEC de importación y de prototipo-v1 (siguen en borrador): V-02 a V-04, V-07, V-08, V-09 y V-11.
  - Lista lateral de Profesores y Salas, y los modos Asignar y Combinación (fuera de la v1).
  - No se probó a mano el 409 con dos pestañas; lo cubren las pruebas de la API y del estado de la interfaz.
- Bloqueado: formato definitivo de importación (V-01 a V-04) y dónde corre el Python en GitHub Pages (V-15).

## 2026-12-09 · Samuel Astudillo (con Claude Code) · prototipo-v1 (etapa E)
- Hecho:
  - **E1:**
    - Escenario demo inventado, generado con semilla por `tools/fixtures/generar_escenario_demo.mjs`: 25 asignaturas, 41 paralelos, 6 salas y una réplica, 10 profesores, 60 alumnos × R = 20. Sale en formato neutro, CSV y XLSX.
    - Sus esperados vienen de legacy/. Las listas del semestre se leen con las funciones antiguas sobre hojas simuladas.
    - En el dominio se agregaron las listas del semestre (R-CAT-02, con los cursos fuera de la lista) y la estimación por paralelo (R-GUA-04).
  - **E2:** importación provisional en CSV, XLSX y ZIP, con informe por fila (bloquea, rechaza fila, aviso).
  - **E3:** exportación en CSV (ZIP) y XLSX con las mismas columnas. En el XLSX, un texto que parece fórmula se escribe como texto.
  - SPEC de importación actualizado:
    - los profesores y la Est. son por paralelo, como en CursosYProfes;
    - formatos aceptados;
    - más casos en la clasificación de problemas;
    - tres preguntas nuevas para Ignacio.
- Verificado:
  - `pytest`: 484 pruebas pasan. `ruff` y `mypy` no reportan errores. `node tools/paridad/generar_esperados.mjs` termina con «Todo calza».
  - En el demo se detectan las tres mutaciones de control. Entre ellas está la memoria por combinación al reubicar, que el escenario B no cubría.
  - En los adaptadores, dos de tres mutaciones se detectaban con las pruebas de flujo completo. La tercera, la conversión de celdas `3.0`, tiene ahora su prueba unitaria.
- Sigue: etapa F (API, interfaz Angular y cierre).
- Bloqueado: formato definitivo (V-01 a V-04). La importación y la exportación quedan provisionales hasta la revisión del SPEC.

## 2026-12-09 · Samuel Astudillo (con Claude Code) · prototipo-v1 (etapas B a D)
- Hecho:
  - **B:** `tools/paridad/` ejecuta legacy/ en Node sin copiarlo ni editarlo (G-01 y `runTestsPF`). Escenario B reconstruido desde HANDOFF v2, «Pruebas doradas», y verificado contra legacy/. Los resultados esperados están en `fixtures/esperados/`: unidades, escenario B y variantes con réplica, filtros, A3, taller y tildes.
  - **C:** esqueleto del backend hexagonal: `GET /salud`, import-linter y la revisión de que el dominio solo usa la biblioteca estándar.
  - **D1–D6:** dominio portado con paridad exacta. Incluye azar, normalización, formato, modelo, catálogo, fotografía con mejora local y PF1, métricas, resumen, recursos, conflictos, salas libres, movimientos, sugerencias, mover una clase (R-MOV-10, réplica de R-MOV-08) y el reparto tras mover (V-08).
  - **D7:** capa de aplicación, con puertos de escenarios (lectura y escritura separadas, versión para el 409), puertos de importación y exportación, seis casos de uso y la sesión en memoria.
  - INVENTARIO: 60 filas con paridad, 9 probadas y 4 portadas. Las funciones que leen la grilla de Sheets quedan como «no migrar».
- Verificado:
  - `pytest`: 454 pruebas pasan. Incluyen 430 movimientos, 26 listas completas de sugerencias, el reparto tras mover y G-01 a G-12 (salvo G-08, FO, fuera de v1). `ruff` y `mypy` no reportan errores.
  - Mutaciones de control en cada paso: invertir órdenes, usar la desviación muestral, quitar la normalización NFD, desempatar con `<=` o quitar el desempate por ventana. Las pruebas las detectan todas.
  - Una mutación no se detecta: quitar la memoria por combinación de asignaturas al reubicar. En el escenario B nunca se usa: en ninguno de los 430 movimientos hay dos alumnos afectados con la misma combinación (medido). Se cubrirá con el escenario demo (E1), que tiene 60 alumnos.
- Nota: el mensaje del commit D5 dice «700 + 560 casos de salas libres»; son 700 + 700. No se reescribió la historia.
- Sigue: etapa E (escenario demo con semilla, importación y exportación provisionales).
- Bloqueado: formato definitivo de importación (V-01 a V-04). Se sigue con el adaptador provisional [PROP].

## 2026-12-09 · Samuel Astudillo (con Claude Code) · prototipo-v1
- Hecho:
  - Citas al HANDOFF por identificador estable (R-, V-, B-, G-) en lugar de la numeración de la versión 1; regla nueva en CLAUDE.md.
  - Hook de legacy/ reescrito en Node: falla cerrado (bloquea si falta Node o si el script falla). Probado en Windows: bloquea Write y Edit en legacy/. Antes usaba `python3`, que no existe en Windows, y no protegía nada.
  - Generador del INVENTARIO en Node (`tools/generar_inventario.mjs`). Acepta el nombre dañado `C├│digo.gs` de la copia de legacy/.
  - Python ≥ 3.12 fijado en `backend/pyproject.toml`; Angular 22 admite Node 26 (sin `.nvmrc`).
  - Arquitectura hexagonal documentada (`docs/ARQUITECTURA.md`) y rutas nuevas en el INVENTARIO (`motor/dominio/…`).
- Verificado: búsqueda de «§» y de rutas antiguas sin restos; hook probado con Write y Edit reales y sin Node en el PATH.
- Sigue: plan aprobado del prototipo v1, etapas A a F (`specs/prototipo-v1/SPEC.md`).
- **Anexos del HANDOFF que faltan:** `claude/motor-referencia-pf.js` y `claude/escenario-prueba-B.json` no están en el repositorio. Se los pediremos a quien escribió el HANDOFF. Mientras tanto:
  - el motor de referencia es `legacy/apps-script-2026-12-07/PF_Todo.gs`, ejecutado en Node por `tools/paridad/`;
  - el escenario B se reconstruye desde HANDOFF v2, «Pruebas doradas», y se verifica contra legacy/.
  - Si llegan los anexos, se comparan con lo reconstruido y se anota cualquier diferencia.
- **Decisión pendiente con Ignacio (V-15): dónde corre el Python si la app se publica en GitHub Pages.** Por ahora el prototipo corre en local. Opciones:
  1. Correr el motor en el navegador con Pyodide. Es posible porque `motor/dominio` solo usa la biblioteca estándar; no se le deben agregar dependencias que lo impidan.
  2. Alojar el backend en otro servidor.
  3. Demos locales en la v1.
  No se implementa ninguna todavía.
- Bloqueado: formato definitivo de importación (V-01 a V-04, pendientes con Ignacio). Se avanza con un adaptador provisional [PROP].

## 2026-12-09 · equipo · main
- Hecho: estructura inicial del repositorio; HANDOFF, INVENTARIO (borrador automático, 537 funciones), CLAUDE.md, plantilla de SPEC, hook que protege legacy/ y skill portar-funcion.
- Verificado: nada todavía (no hay código).
- Sigue:
  1. Crear el tablero en GitHub Projects y llevar a la revisión semanal la decisión de GitHub Pages frente a FastAPI (docs/ARQUITECTURA.md, D1).
  2. Revisar el INVENTARIO: las 42 filas «revisar destino» y las que mezclan lógica con lectura de hojas.
  3. Script de paridad (tools/paridad/) con los datos de prueba de `pfFixture_`.
  4. Prototipo de la semana 1: cargar datos inventados, mostrar la semana y las cifras globales.
- Bloqueado: formato de importación (V-02, V-03 y V-04 del HANDOFF, pendientes con Ignacio).
