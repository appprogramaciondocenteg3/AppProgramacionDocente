# 2026-12-19 · Claude Code (planificación) · claude/admiring-mendel-offqm1 (planificación, después de la 16i)
Solo documentos. No cambia `frontend/`, `backend/` ni `legacy/`.
- Hecho:
  - **«Qué sigue» e «Hitos»:** profesores en la pantalla queda hecho (16i). No queda ninguna sesión de interfaz lista: la 16g espera MOCKUP 5; en el backend, solo la 13d. La nota del carril Interfaz ya no habla de la 16i.
  - **Sin ficha:** a la sesión de API corta posible se suman los pedidos 1 y 2 de specs/interfaz-profesores; entre las menores, «ver al profesor» desde el detalle (nota de la 16i). O1 y O2 de la revisión de la 16f2 siguen abiertas: la 16i no tocó ese código.
  - **Preguntas:** entran SPEC interfaz-profesores 1, 3 y 4 y sus propuestas 1 a 4 (para el equipo; la 3 y la 4 son de la revisión). La 2 de ese SPEC es la misma que carga-profesor 1, que ya estaba. escenario-profesores 1 y carga-profesor ya no frenan a ninguna sesión.
  - **Fichas:** la 16g lee también «Para las siguientes» de la 16i.
  - **Inventario:** el resumen, al día con `tools/resumen_inventario.py` (la 16i pasó `marcarTipoProfesores` a «portada (interfaz)»: 61 y 56 pendientes).
  - **`README.md`:** estado y «Cómo usarla» con corregir profesores, marcar planta o agregados y la pantalla Profesores.
  - El orden no cambió: `HISTORIAL.md` no se toca. `frontend/CLAUDE.md` tiene 61 líneas y `backend/CLAUDE.md`, 53: no se recortan.
- Verificado: el PR 77 (16i, con su revisión) está fusionado y su CI en verde. No hay PR abiertos; la única rama sin fusionar, `claude/eloquent-hawking-k8ysx7`, es la planificación vieja del 2026-12-17 (PR 54, cerrado sin fusionar). `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: la 13d, si se sabe lo de su «Necesita antes»; las decisiones MOCKUP 5 y D2.
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5; la 13d, saber si el servidor permite el inicio de sesión institucional. Sin comprobar: esta planificación no volvió a correr las pruebas; se apoya en la revisión y en el CI del PR 77.
