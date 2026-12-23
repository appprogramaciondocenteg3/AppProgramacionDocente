# 2026-12-23 · Sofía · claude/peaceful-archimedes-rj5f6y (revisión de la Sesión BD1)
Con Claude Code, en otro chat. Cambia `backend/app/historico/` (`volcado.py` y `descripcion.py`), dos archivos de pruebas y documentos. Hallazgos en `specs/historico-base/SPEC.md`, «Revisión».
- Hecho: se comprobaron las consultas de los ejemplos de Ignacio que el SPEC da por respondidas y qué pasa si archivar falla a mitad. Una corrección: la consulta 3b decía «0 alumnos predichos» en paralelos cuya asignatura no se predijo; ahora no tienen fila. Tres pruebas nuevas.
- Consultas: sin diferencias con un cálculo aparte, en 120 horarios inventados al azar y tres periodos.
- Fallo a mitad: no queda nada escrito, ni cortando cada orden SQL, ni matando el proceso, ni con la base sin espacio.
- Verificado: `pytest` completo, 2109 pasan y 1 se salta (antes, 2106), con `OPENPYXL_LXML=False` porque este equipo tiene `lxml` (sin eso falla `test_el_zip_no_depende_del_sistema`, de la 16g, ya conocido); `python3 tools/revisar_documentos.py`.
- Sigue: fusionar el PR 99.
- Bloqueado: nada. Sin comprobar: una planilla real y el servidor publicado.
