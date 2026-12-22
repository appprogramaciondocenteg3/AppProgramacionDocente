# 2026-12-21 · Sofía (asignada por reparto del equipo) · claude/determined-newton-1skpoz (Sesión Rendimiento, mover y verificar más rápido)
Cambian `backend/motor/fotografia/` (dos módulos nuevos: `enteros.py` y `lectura.py`), `backend/motor/movimientos/`, `backend/motor/cambios/` y `backend/tests/`. No cambian `backend/app/`, `frontend/`, `legacy/` ni `tools/paridad/esperados/`. SPEC y script de medición en `specs/rendimiento/`.
- Hecho: primero se midió (SPEC, «Medición antes de cambiar nada»): el 80-90 % se iba en la mejora local de cada alumno. Vía rápida para conteos `int` con la general de respaldo, memo por reparto, días recalculados solo donde cambian, histogramas sin reordenar de más; `mover_clase` sin los dos resúmenes completos; `verificar_destino(antes=…)` nuevo.
- Verificado: misma máquina (contenedor Linux, Intel Xeon @ 2,30 GHz, 4 núcleos, Python 3.13.18, Node 22.23.5), 26 000 alumnos simulados inventados, el mejor de 3, modo antiguo (el corregido, igual):

  | Caso | Antes | Después |
  |---|---|---|
  | Mover (`mover_clase`, `"v07"`) | 7,77 s | 2,34 s |
  | Verificar un destino | 14,55 s | 5,11 s (2,55 s con `antes=`) |
  | Sugerencias reubicando, 34 destinos | 3,69 s | 1,12 s |
  | Un reparto completo | 6,66 s | 1,75 s |

  Las huellas de los resultados son iguales antes y después en el modo antiguo y en el corregido (`v09` + `v23`, V-07 en `"v07"` y en el antiguo). `pytest`: 1 959 pasan y 1 se salta (antes 1 918 y 1; 35 nuevas en `tests/test_rendimiento.py`). `node tools/paridad/generar-esperados.js`: sin cambios. Diferencial de la Sesión 10 contra Node: 11 301 iguales y 1 H8 (V8 de Node 22). `python3 tools/revisar_documentos.py`: sin nada por corregir.
- Sigue: la revisión independiente. Que la API pase `antes=` a `verificar_destino` (pregunta 1 del SPEC) y la misma técnica en `metricas/` y `resumen/` (idea 4).
- Bloqueado: nada. Sin comprobar: los tiempos por HTTP y en el servidor (solo el motor, como pedía la ficha).
