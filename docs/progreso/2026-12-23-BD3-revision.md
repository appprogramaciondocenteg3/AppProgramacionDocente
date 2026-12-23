# 2026-12-23 · Sofía · claude/vibrant-turing-mkj9ab (revisión de la Sesión BD3)
En otro chat. Cambian `backend/app/historico/consola.py` y `base.py`, sus pruebas y documentos. No cambian el motor, `deploy/`, los permisos ni el esquema de la base. Hallazgos en `specs/historico-consola/SPEC.md`, «Revisión».
- Hecho: seis hallazgos corregidos, dos altos: una sola fila con funciones pesadas pasaba de los 100 segundos, y un CTE que se duplica pedía varios GB de memoria. No se pudo escribir, abrir otro archivo ni leer un valor fuera del histórico.
- El CI estaba en rojo por un error de verdad: en SQLite 3.45, `printf` de un texto muy largo daba `NULL` en vez de un error.
- Verificado: `pytest` completo en Python 3.12 y 3.13, 2227 pasan y 1 se salta (antes, 2213 y 1 falla); las 90 pruebas de la consola, también con SQLite 3.53; `python3 tools/revisar_documentos.py`; a mano con el servidor y datos inventados.
- Sigue: con el CI en verde, fusionar el PR 103. El equipo decide las preguntas 1 a 3 del SPEC; la 3 es nueva: correr cada consulta en un proceso aparte.
- Bloqueado: nada. Sin comprobar: el servidor publicado, su disco libre y una planilla real.
