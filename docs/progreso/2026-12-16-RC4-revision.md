# 2026-12-16 · Samuel · sesion-rc4-reservas-bloqueo (revisión independiente de la Sesión RC4)
Detalle en specs/reservas-bloqueo, «Revisión». Solo cambian `backend/tests/test_reservas.py` y documentos; el motor, `backend/app/`, `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho: 3 hallazgos, todos de gravedad baja; ninguno impide fusionar.
  - **Corregido:** 3 pruebas nuevas para errores que no se detectaban (espacios en los extremos, actividad desconocida, etiqueta de bloque «constructor»). El código ya lo hacía bien (H1).
  - **Abierto:** una reserva escrita solo en una sala réplica no bloquea su sala real; ya era así en el código antiguo (H2, pregunta 6 del SPEC, para Ignacio).
  - **Resuelto:** Linux y el CI, que la sesión dejó sin comprobar, pasan en `09cee4d` (H3).
- Verificado (Windows, Python 3.13, Node 26): `pytest`, **1593 pasan y 1 se salta** (antes, 1590). **El modo antiguo no cambió:** misma salida byte a byte que `main` en 300 grillas inventadas. **Ningún archivo de `tools/paridad/esperados/` se tocó**, y los 21 se regeneran con el mismo contenido; runTestsPF 292/0 y HANDOFF §11 112/112. Los bloqueos, el borrado y la ocupación coinciden con un cálculo escrito aparte en 400 grillas. 50 errores a propósito: quedan 6, sin efecto con una grilla real.
- Sigue: fusionar el PR de la RC4. La planificación pasa las 6 preguntas a `PREGUNTAS.md`.
- Bloqueado: nada. Sin comprobar: la planilla real.
