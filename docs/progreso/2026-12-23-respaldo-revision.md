# 2026-12-23 · Sofía · claude/hopeful-noether-kzu0su (revisión de la Sesión Respaldo)
En otro chat. Cambian `deploy/respaldo.py`, `deploy/comun.sh`, `deploy/README.md`, `backend/tests/test_respaldo.py` y documentos. No cambian el motor, la API ni `frontend/`. Hallazgos en `specs/respaldo/SPEC.md`, «Revisión».
- Hecho: ocho hallazgos corregidos, dos altos: una carpeta de respaldos imposible dejaba la app caída, y un solo archivo raro dejaba al servidor sin respaldo. Dos bajos quedan anotados. De acuerdo con las tres propuestas.
- Verificado: `pytest` completo, 2137 pasan y 1 se salta (antes, 2120); `tests/test_respaldo.py`, 28 pasan; `python3 tools/revisar_documentos.py`. Con los scripts reales en un `HOME` temporal: disco lleno, procesos cortados, corridas a la vez, una base de 300 MB mientras se escribía y la guía de restaurar completa.
- Sigue: fusionar el PR 100 y, en el servidor ya actualizado, correr una vez `deploy/instalar-cron.sh && deploy/respaldar.sh`. El equipo decide las preguntas 1 a 4 del SPEC.
- Bloqueado: nada. Sin comprobar: servidor-ignacio, el túnel y datos del porte real.
