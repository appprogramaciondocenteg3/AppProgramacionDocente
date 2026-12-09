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
