# 2026-12-23 · Felipe · claude/admiring-darwin-sz99r5 (revisión independiente de la Sesión BD5)
Con Claude Code, en otro chat; la sesión también la hizo Felipe. Cambia `backend/app/historico/` (`pregunta.py`, `claude.py`, `ia.py`), sus pruebas y documentos; `deploy/` y `frontend/` no. Hallazgos en specs/historico-ia/SPEC.md, «Revisión».
- Hecho: tres defectos corregidos, cada uno con su prueba. El alto: un RUT con otros separadores (`12/345/678-5`, `12345.678`) sí salía. Los demás: cabeceras de otro proyecto que se sumaban al pedido y un 500 con medio carácter en la respuesta.
- Verificado: ningún valor de la base sale (862 marcas únicas y los bytes leídos en un servidor local); la llave no queda en registros, respuestas ni archivos; lector 403. `pytest` completo, 2361 pasan y 1 se salta (antes, 2338), con Python 3.13; `python3 tools/revisar_documentos.py`.
- Sigue: fusionar el PR 108 si el equipo está de acuerdo. Después, la 16m. Al publicar, `deploy/actualizar.sh --forzar` y poner la llave.
- Bloqueado: nada. Sin comprobar: la API de verdad, la calidad de los scripts, el costo real, la salida HTTPS del servidor y el servidor publicado.
