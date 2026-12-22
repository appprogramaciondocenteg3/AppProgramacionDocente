# 2026-12-21 · Samuel Astudillo (planificación; asignada por reparto del equipo) · claude/dreamy-babbage-yohuox (decisiones del equipo: A17, A18 y V-12)
Solo documentos. No cambia `frontend/`, `backend/` ni `legacy/`.
- Hecho:
  - **Tres decisiones del equipo** registradas, las que la planificación había propuesto: A17 (antes D2: todo el cálculo en Python, sin duplicar la estimación en TypeScript), A18 (antes MOCKUP 5: no hay «Guardar», se exporta) y V-12 (el componente E se pospone).
  - **V-12 toca una decisión de Ignacio** (V-05 y A6: «se migra todo», también E). Por eso no quedó como descartado sino como pospuesto, con un aviso para él en `docs/PREGUNTAS.md`; A6 no cambia mientras no lo acepte. La propuesta original no lo decía.
  - **Fichas reescritas:** 13c2 y 16g («Exportar»), Rendimiento («Mover y verificar más rápido») y la 15 (pospuesta). Las tres primeras dejan de esperar.
  - `docs/PREGUNTAS.md` (salen D2, MOCKUP 5 y V-12 del equipo; entra el aviso), HANDOFF §2.2 y §13 (V-12 y V-13), ARQUITECTURA, tablero, «Qué sigue», hitos, `README.md` e `HISTORIAL.md`.
- Verificado: `python3 tools/revisar_documentos.py`: todo calza. `main` estaba en el PR 80, sin PR abiertos.
- Sigue: 13c2 y 13h (de a una) y Rendimiento en paralelo; después 16g y 16j.
- Bloqueado: la 13d, saber si el servidor permite el inicio de sesión institucional. Sin comprobar: las fichas reescritas citan funciones y reglas por lo que dicen las fichas y los SPEC anteriores; no se volvió a leer el código de `motor/exportar` ni de `cambios`.
