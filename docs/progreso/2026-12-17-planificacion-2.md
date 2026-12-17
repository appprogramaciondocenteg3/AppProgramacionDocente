# 2026-12-17 · Felipe Aguilera · claude/busy-cray-z8p26i (planificación después de la RC5 y la 16f)
Solo documentos y `tools/resumen_inventario.py`. No cambia `backend/`, `frontend/` ni `legacy/`. La 13c está en curso (PR 52): no se tocó su ficha.
- Hecho:
  - **Sesiones nuevas:** 16f2 (diagnósticos en la semana y en el detalle: modo Combinación, A3 repetida, choques de malla de la clase, Génesis libres y «Alumnos con clase»; depende de la 13e) y 16f3 (editar desde Diagnósticos; depende de la 13c). Con eso quedan atendidas las notas de la 16f «Para la 16d y la 16c4» y «Para la planificación», y su pedido 2.
  - **13e:** tres puntos más, que pidió la 16f: carreras en común en `/combinaciones` (pedido 1 de specs/interfaz-diagnosticos; la app antigua lo avisaba), Génesis libres y alumnos con clase por bloque (la app antigua los calculaba en el navegador).
  - **Preguntas:** las cuatro de la RC5 pasaron a `docs/PREGUNTAS.md`; las filas que citaban a la 16f ahora citan a la 16f3 o a la 16d.
  - **Resumen del inventario** al día; `tools/resumen_inventario.py` cuenta aparte «probada (UI)», el estado que usó la 16f (7 filas).
  - «Qué sigue», tablero, `README.md` (pantalla Diagnósticos) e `HISTORIAL.md`.
- Verificado: los PR 50 (RC5) y 51 (16f) están fusionados con su revisión. `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: terminar y revisar la 13c; después, 16d y 16f3 (en paralelo) y 13e; RC6 en el carril Libre.
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5. Sin comprobar: si la 13c entrega todo lo que la 16f3 necesita («¿otro tipo?» de un profesor).
