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
