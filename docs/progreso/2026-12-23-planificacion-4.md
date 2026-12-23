# 2026-12-23 · Felipe (planificación) · claude/brave-bell-nbla9d (sesiones nuevas BD6 y 16p, y el arreglo de Cuentas en la 16m)
Solo documentos. No cambia código. Sin sesiones en curso al hacerla.
- Hecho:
  - **Dos fichas nuevas, pedidas por el equipo,** con su fila en el tablero: **BD6** (la API lista y borra escenarios y quita una carga archivada) y **16p** (pantalla Escenarios: abrir, borrar y archivar), que depende de la BD6 y de la 16l.
  - **16m:** suma, en un commit aparte, el arreglo de la contraseña que «Rehacer» devuelve en Cuentas al cambiar de cuenta.
  - `docs/PREGUNTAS.md`: salen Histórico 9 y la fila de «Rehacer»; SPEC respaldo 2, interfaz-ingreso 1 e historico-base 2 dicen que las toma la BD6. «Qué sigue» y el historial del plan.
- Verificado: `python3 tools/revisar_documentos.py`, todo calza. No se corrieron `pytest` ni `npm test`: no cambia código.
- Sigue: la BD5; después la BD6 con la 16m, y la 16p.
- Bloqueado: nada. Sin comprobar: lo que las fichas nuevas proponen (quién ve la lista, qué pasa al quitar la carga vigente) son propuestas de la planificación, a confirmar en cada SPEC; el hallazgo de «Rehacer» no se reprodujo aquí.
