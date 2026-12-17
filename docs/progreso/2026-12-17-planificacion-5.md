# 2026-12-17 · planificación · claude/dreamy-babbage-yohuox (después de la 16d, la 13e, la RC6 y Despliegue; repositorio público)
Solo documentos. No cambia `backend/`, `frontend/` ni `legacy/`.
- Hecho:
  - **Repositorio público**, autorizado por Ignacio porque el CI se quedó sin minutos en privado: regla en `CLAUDE.md` (no se vuelve a preguntar; nada sensible en commits, PR ni comentarios), ARQUITECTURA A16, y la guía de `deploy/` ya no dice que es privado.
  - **Hitos 1 y 2 cumplidos** en el tablero. «Qué sigue»: 16c4, 16f2 y 16f3 en la interfaz; 13e2 y 13f en el backend.
  - **Sesiones nuevas:** 13e2 (cuatro consultas que pidieron la 16d y la 13e) y 16d2 (el modo mover las muestra). La 16e depende de la 13e2.
  - **Preguntas:** entran las de la RC6, la 13e, la 16d y Despliegue; sale D5, que el equipo decidió (A15).
  - Fichas vecinas, árbol del frontend, `README.md`, resumen del inventario e `HISTORIAL.md` al día.
- Verificado: los PR 56 y 59 (Despliegue), 58 (RC6), 60 (13e) y 61 (16d) están fusionados y el CI de `main` pasa (6 de 6). Búsqueda en el árbol y en el historial de `main`: sin correos reales, llaves, direcciones del servidor ni archivos de datos fuera de `fixtures/`. `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: 16c4 o 16f2, 16f3, 13e2 y 13f.
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5. Sin comprobar: los PR cerrados y sus comentarios, y las ramas que ya se borraron, no se revisaron en busca de datos sensibles.
