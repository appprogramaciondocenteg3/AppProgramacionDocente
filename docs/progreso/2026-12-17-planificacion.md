# 2026-12-17 · planificación · claude/dreamy-babbage-yohuox (después de las Sesiones RC4, 16c3 y 16c2, y con decisiones del equipo)
Solo documentos. No cambia `backend/`, `frontend/` ni `legacy/`.
- Hecho:
  - **Decisiones del equipo** sobre lo que frenaba la 13c, registradas en cada SPEC: la disponibilidad aceptada va en la grilla; un bloque en dos filas se une al importar (ARQUITECTURA A14); el profesor supuesto bloquea en las consultas y no al mover; una clase que no entra en la simulación no se mueve (queda avisado a Ignacio).
  - **La 13c se partió:** 13c (cambios, deshacer y regenerar), lista, y 13c2 (guardar y exportar), que espera MOCKUP 5. La ficha de la 13c quedó ordenada.
  - **Sesiones nuevas 13e y 16c4:** los diez pedidos de solo lectura que la 16c, la 16c2 y la 16h le dejaron a la API, y la interfaz que los usa.
  - **Sesión nueva 13f:** lleva a la API el profesor por actividad y la carga (RC5 y RC6); la 16i dependía directo del motor.
  - Las preguntas de la RC4 pasaron a `docs/PREGUNTAS.md`; «Qué sigue», hitos, fichas vecinas, árbol del frontend, `README.md`, resumen del inventario e `HISTORIAL.md` al día.
- Verificado: los PR 45 (RC4), 46 (16c3) y 47 (16c2) están fusionados con su revisión, y el CI de `main` pasa (6 de 6). `python3 tools/revisar_documentos.py`: todo calza. El resumen de `docs/INVENTARIO.md` coincide con `tools/resumen_inventario.py`.
- Sigue: 13c, 16f y RC5 en paralelo; después, 16d y 13e.
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5. Sin comprobar: nada.
