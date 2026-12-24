# 2026-12-24 · Sofía · claude/pensive-noether-xd1xwr (revisión de la Sesión BD4)
Con Claude Code, en otro chat. Cambia `backend/app/historico/guardadas.py`, sus dos archivos de pruebas y documentos; el motor, `frontend/` y `deploy/` no. Hallazgos en specs/consultas-guardadas/SPEC.md, «Revisión». Sofía también hizo la sesión.
- Hecho: dos defectos menores corregidos, cada uno con su prueba. Un nombre de caracteres invisibles se guardaba; y al dar acceso a un dueño desactivado o de lector, el mensaje decía que ya podía ver la consulta.
- Hecho: pruebas de lo que funcionaba sin que nada lo cuidara, como designar principal a una cuenta desactivada o seis cambios a la vez.
- Verificado con el servidor levantado y seis cuentas inventadas: la tabla de permisos en las ocho rutas, también con ids ajenos; el principal designado seis veces a la vez; compartir y quitar; la consola; la base de la versión 3 a la 4; el registro. `deploy/cuenta-admin.sh principal`, en una terminal y sin cambiarlo.
- Verificado además: 16 cambios al código, de a uno. Las pruebas vieron 14; uno de los otros dos ya tiene prueba, y el último (`BEGIN` en vez de `BEGIN IMMEDIATE`) solo se nota entre procesos.
- `pytest` completo en Linux, en 4 procesos: 2533 pasan y 1 se salta (antes, 2521). `python3 tools/revisar_documentos.py`, sin problemas.
- Sigue: que el equipo decida si la regla del RUT deja pasar los ids de escenario y las huellas de archivo, que hoy rechaza a menudo. Después, el CI en verde y fusionar el PR 118.
- Bloqueado: nada. Sin comprobar: el servidor publicado y Windows.
