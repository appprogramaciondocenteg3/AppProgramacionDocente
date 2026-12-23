# 2026-12-23 · Felipe (planificación) · claude/brave-bell-nbla9d (después de la 13d con la 16k, la BD1, Respaldo y la 16o)
Solo documentos. No cambia código. Sin sesiones en curso al hacerla.
- Hecho:
  - «Qué sigue» e «Hitos»: el ingreso y las cuentas quedan cumplidos; hechas la base histórica, el respaldo y la pestaña Cuentas. Listas: la BD3 y la BD2, que no van a la vez; se sugiere la BD3 primero.
  - `docs/PREGUNTAS.md`: salen SPEC escenario 7, SPEC despliegue 3 e Histórico 2; entran las de specs/ingreso, interfaz-ingreso, historico-base y respaldo, e Histórico 9 (archivar no tiene pantalla).
  - ARQUITECTURA A15 y «Base histórica (A19)», `CLAUDE.md` y `README.md` («Estado» y cómo correrla en local, que ahora pide `BD_RUTA` y una cuenta). Ficha 16l: qué leer de la BD1 y la 16o.
- Verificado: `python3 tools/revisar_documentos.py`, todo calza; `python3 tools/resumen_inventario.py` da lo mismo que el resumen. No se corrieron `pytest` ni `npm test`: no cambia código.
- Sigue: la BD3. En el servidor, una vez: actualizar con `--forzar`, crear la primera cuenta e instalar el cron del respaldo.
- Bloqueado: nada. Sin comprobar: los comandos del `README.md` para correrla en local no se corrieron en esta planificación; salen de `backend/CLAUDE.md`. Nada de lo nuevo se ha probado en el servidor publicado.
