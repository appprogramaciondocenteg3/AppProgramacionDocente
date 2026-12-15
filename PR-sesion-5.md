Sesión 5: catálogo, lectura de la grilla y construcción del catálogo (con tres revisiones)

## Qué trae
- `specs/catalogo-grilla/SPEC.md`: 16 funciones portadas, reglas R-CAT-01…04 y la configuración de §7.4 marcadas [OBS]/[PROP], la convención de claves y las preguntas abiertas para el equipo e Ignacio.
- `motor/catalogo.py` pasa a ser el subpaquete `motor/catalogo/` (`normalizacion`, `grilla`, `salas`, `construccion`, `ocupacion`). `from motor.catalogo import …` sigue funcionando.
- Archivos nuevos: `motor/constantes.py` (días y bloques) y `motor/objeto_js.py` (claves del prototipo, orden de claves de JS, `for…in` sobre la configuración y `sort` de V8 con `NaN`).
- Cambios de destino [PROP], registrados en el SPEC, el INVENTARIO y ARQUITECTURA:
  - `pfSalas_` y `pfEsMarcaA3_` pasan de `cambios.py` al catálogo, porque el catálogo las necesita.
  - `pfBarajar_` pasa a `azar.py`.
- `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_` quedan para la Sesión 6.

## Revisiones (hallazgos H1–H11, todos corregidos o documentados)
- **Primera:**
  - H1: las claves de JS son siempre texto (`5` y `"5"` son la misma clave).
  - H2: `ids_bloques` con un valor que no es lista da `{}`, como en JS.
  - H3: nombres de sala inventados en las pruebas.
- **Segunda:**
  - H4: `json_js` ya no junta en silencio dos claves que en JS son la misma.
  - H5: `salasReplica` que no es un objeto se trata como en JS (`pares_for_in`).
  - H6: convención de claves documentada en el SPEC y en `backend/CLAUDE.md`.
  - H7: el SPEC y el motor ya no contienen nombres ni capacidades de la grilla de runTestsPF.
- **Tercera:**
  - H8 [PROP]: el `sort` con `NaN` queda fijado a V8 14.6 (Node 22 ordena distinto).
  - H9: las claves `5.0` y `-0.0` cuentan como claves de índice, como en JS.
  - H10: `cambiar_ocupacion` pasa a texto las claves `int` del dict que recibe.
  - H11: el contrato de `Catalogo` y `Ocupacion` queda documentado para la Sesión 6.

El detalle de cada hallazgo está en el SPEC y en `docs/PROGRESO.md`.

## Verificación
- `cd backend && .venv/Scripts/python -m pytest`: 280 pruebas pasan, ninguna omitida.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- El catálogo del escenario B y las grillas límite dan el mismo JSON que Node, con el orden incluido.
- `legacy/`, `tools/paridad/esperados/`, `backend/app/` y `frontend/` sin cambios. Solo datos inventados.

## Pendiente
- Preguntas para el equipo e Ignacio, en el SPEC:
  - fechas en celdas;
  - filas con un bloque mal escrito;
  - réplicas con una sala que no existe.
- Importación (V-01…V-03) y V-09.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
