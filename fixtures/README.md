# fixtures/ — datos inventados

Solo datos inventados. Nunca copias ni extractos de la planilla real, de ALUMNOS ni de PREDICCION, aunque estén anonimizados: este repositorio y GitHub Pages son públicos.

Cada escenario va en su carpeta, con los archivos del formato de importación (propuesta en HANDOFF v2, «Importación», dentro de «Propuesta de diseño web»; pendiente de V-02, V-03 y V-04) y un README corto que diga qué caso prueba y qué resultado se espera.

## Escenarios

| Archivo | Qué es | Origen |
|---|---|---|
| `escenario-prueba-B.json` | Escenario B de las pruebas doradas: 3 salas, 7 paralelos, 9 alumnos simulados (R = 1) | **Reconstruido desde HANDOFF v2, «Pruebas doradas», verificado contra legacy/** |

`escenario-prueba-B.json` usa un **formato neutro**, que no es el de importación: bloques con `fila_planilla`, salas con `columna_planilla`, clases, profesores, disponibilidad por bloque y PREDICCION. Lo leen `tools/paridad/` (que arma con él la grilla de la planilla para el código antiguo) y las pruebas de `backend/`.

- **Por qué está reconstruido:** el anexo `claude/escenario-prueba-B.json` que cita el HANDOFF falta en el repositorio (ver `docs/PROGRESO.md`). Si llega, se compara con este.
- **Supuestos de la reconstrucción** (el HANDOFF no los dice; están también en la clave `_supuestos_reconstruccion`):
  - toda clase es CATEDRA;
  - una fila por cada uno de los 35 bloques, de Lu 1 - 2 a Vi 13 - 14;
  - columnas de sala en el orden S1, S2, S3;
  - MAT1000-XX sin profesor;
  - sin filtros del semestre ni salas réplica;
  - Ju 7 - 8 como clave protegida.
- **Verificación:** `node tools/paridad/generar_esperados.mjs` ejecuta el código antiguo sobre este escenario y lo compara con los valores de G-04 a G-12 copiados del HANDOFF (clave `esperados_handoff`). Todos calzan (2026-12-09). Si alguno no calzara, el error estaría en la reconstrucción: no se ajustan los valores del HANDOFF.
