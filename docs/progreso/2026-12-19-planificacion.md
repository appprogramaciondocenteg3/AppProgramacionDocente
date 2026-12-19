# 2026-12-19 · Sofía · main-vf9rmo (planificación, después de la 13g, la 13f, la 16e, la 16d2 y la 16f2)
Solo documentos. No cambia `frontend/`, `backend/` ni `legacy/`.
- Hecho:
  - **«Qué sigue» e «Hitos»:** quedan listas la 16e2 y la 16i, de a una porque las dos tocan `horario/`. En el backend solo queda la 13d. La 13c2, la 16g, Rendimiento y la 15 siguen frenadas. La nota del carril Interfaz nombra las dos que quedan.
  - **Sin ficha:** O1 y O2 de la revisión de la 16f2 y dos planillas inventadas que faltan en `fixtures/` (salas Génesis; cátedra y taller con profesores distintos). Quedan en «Qué sigue»; la ficha de la 16e2 apunta a O2 por si toca ese código.
  - **Preguntas:** entran escenario-ventanas («Los escenarios que ya existen»), escenario-profesores 1, interfaz-otras-ediciones 1 e interfaz-mover-consultas 1, todas del equipo. Sale interfaz-diagnosticos-edicion 1, que la 16e resolvió como proponía la planificación. carga-profesor 1 ya no frena a la API (13f). La 13g y la 16f2 no dejan preguntas.
  - **Fichas:** la 16e2 lee las notas de la 16e, la 16d2 y la 16f2. La 16i tiene ahora las rutas de la 13f, su cierre y lo que queda fuera.
  - **`README.md`:** estado y «Cómo usarla» con las ediciones del detalle, mover con las consultas nuevas, los diagnósticos en la semana, el modo Combinación y las ventanas v23.
  - El orden no cambió (16e, 16d2 y 16f2 se hicieron en el orden propuesto): `HISTORIAL.md` no se toca. El resumen del inventario ya estaba al día. `frontend/CLAUDE.md` tiene 61 líneas y `backend/CLAUDE.md`, 53: no se recortan.
- Verificado: los PR 68 (13g), 69 y 71 (16e), 70 (13f), 72 (16d2) y 73 (16f2) están fusionados, cada uno con su revisión. No hay PR abiertos. La única rama sin fusionar, `claude/eloquent-hawking-k8ysx7`, es una planificación del 2026-12-17 que ya no vale. `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: 16e2, después 16i; la 13d, si se sabe lo de su «Necesita antes».
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5; la 13d, saber si el servidor permite el inicio de sesión institucional. Sin comprobar: esta planificación no volvió a correr las pruebas; se apoya en las revisiones y en el CI de cada PR.
