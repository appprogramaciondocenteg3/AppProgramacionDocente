# 2026-12-17 · Felipe Aguilera · claude/eloquent-hawking-k8ysx7 (planificación después de la RC5 y la 16f)
Solo documentos. No cambia `backend/`, `frontend/` ni `legacy/`. La 13c está en curso (PR 52): no se tocó nada de lo que lee.
- Hecho:
  - **13f:** depende también de la 13c (corregir va por su ruta de cambios) y su encargo suma pasar la tabla de profesores por actividad a los recursos del escenario (nota de la RC5).
  - **RC6:** lee lo que dejó la RC5; la carga sale de `profesores_por_actividad` y las ayudantías de la hoja siguen la propuesta de V-19 mientras Ignacio responde.
  - **Sesión nueva 16c5:** lo que la 16f dejó para la página del horario sin ficha (modo Combinación, Génesis libres, «Alumnos con clase», A3 repetida, choques de malla en el detalle). Va de a una con la 16c4 y la 16d.
  - **16e:** suma los botones de edición de Diagnósticos [PROP] (pedido 2 de la 16f).
  - Preguntas de la RC5 (4) y de la 16f (2) en `docs/PREGUNTAS.md`; «Qué sigue», hitos, `HISTORIAL.md` y `README.md` (pantalla Diagnósticos) al día.
  - Inventario: las 8 filas de interfaz que decían «probada (UI…)» pasan a «portada (UI…)», como las demás, y el resumen coincide con `tools/resumen_inventario.py`.
- Verificado: los PR 50 (RC5) y 51 (16f) están fusionados con su revisión. `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: 13c (en curso); 16c5 y RC6 (o RC3) en paralelo con ella; después, 16d, 13e y 13f.
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5. Sin comprobar: nada.
