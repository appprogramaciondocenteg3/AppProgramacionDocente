# 2026-12-24 · Samuel Astudillo (revisión) · claude/compassionate-allen-ydhcnl (Sesión BD2)
Con Claude Code, en otro chat. Cambia `backend/app/importacion/`, `app/historico/pregunta.py`, `app/rut.py` (nuevo), sus pruebas y documentos. El motor, `frontend/`, `deploy/` y `tools/paridad/` no. Los hallazgos están en `specs/alumnos-periodo/SPEC.md`, «Revisión».
- Hecho: siete correcciones. La grave: con las columnas de ALUMNOS corridas, `/importar` dejaba el RUT en el escenario y el lector lo veía en la predicción. Ahora esa fila se salta con aviso.
- Hecho: un RUT sin su dígito verificador ya no pasa en silencio por el de otra persona, y la consulta 3a incluye lo que se predijo y nadie cursó.
- Decidido por Samuel Astudillo: saltar la fila con un RUT fuera de lugar, y cargar con aviso el RUT corto sin guion.
- Verificado: 31 pruebas nuevas; `pytest` completo en Linux, 2476 pasan y 1 se salta; las consultas contra un cálculo aparte, 100 casos al azar sin diferencias; 33 resguardos quitados de a uno, y siempre falla una prueba; `python3 tools/revisar_documentos.py`.
- Sigue: fusionar el PR. La planificación pone al día `specs/importacion/SPEC.md`.
- Bloqueado: nada. Sin comprobar: un archivo real y el servidor publicado.
