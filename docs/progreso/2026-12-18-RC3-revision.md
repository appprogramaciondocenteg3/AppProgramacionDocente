# 2026-12-18 · Felipe Aguilera · claude/eloquent-wright-01z81x (revisión independiente de la Sesión RC3)
Cambian el SPEC (sección «Revisión» y la línea de la revisión) y la fila RC3 del tablero. No cambian el código, `tools/`, `legacy/`, `backend/app/` ni `frontend/`. SPEC en specs/ventanas-corregidas.
- Hecho: revisión del cambio contra el criterio de cierre de la ficha RC3 y `PF_Todo.gs`. Sin errores ni correcciones; tres observaciones (R1 a R3) en el SPEC, ninguna frena.
  - El modo antiguo no cambió: fuera del repositorio, 20 000 casos al azar de las cinco funciones de ventanas, sin modo, iguales a las de `main`.
  - En v23, dos o más clases en el mismo bloque suman choques y 0 ventanas (`[0, 0]` → 0 y 1; `[0, 0, 0]` → 0 y 2), igual en la lista de bloques, en los conteos por día y en el estado.
  - Ningún archivo de `tools/paridad/esperados/` (ni de `tools/` o `legacy/`) cambió.
- Verificado (Linux, Python 3.13): `pytest`, **1829 pasan y 1 se salta** (la copia real); `tools/revisar_documentos.py` sin nada por corregir.
- Sigue: fusionar el PR de la RC3; encender el modo en la API (ficha RC3, «Para las siguientes»); la planificación decide sobre la pregunta 2 del SPEC con la Sesión 15.
- Bloqueado: nada. Sin comprobar: el modo en la app (la API todavía no lo usa).
