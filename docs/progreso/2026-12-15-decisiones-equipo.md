# 2026-12-15 · equipo · claude/dreamy-babbage-yohuox (decisiones del equipo y ficha RC1b)
Solo documentación: no se cambió código, pruebas, `legacy/` ni `tools/paridad/esperados/`.
- Hecho:
  - **Decisiones del equipo del 2026-12-15** (no de Ignacio), anotadas en HANDOFF §13 y en specs/normalizacion-corregida:
    - V-02: el caso de prueba del repositorio es un XLSX inventado con la forma de la planilla; la copia real queda solo en local y su prueba no corre en el CI.
    - V-07 (la parte que faltaba para la 13a): un choque de profesor que ya viene en la planilla se avisa al importar y no bloquea. Sigue abierta la pregunta 1 de specs/cambios.
    - E1: el modo `"v09"` se lleva al resto del motor en una sesión aparte, antes de la 13b.
    - E2: la lista de siglas con guion es configuración del escenario, con `("FIN100-14",)` por defecto.
  - **HOJA-DE-RUTA:** sesión nueva **RC1b «Modo corregido en todo el motor»**, con su ficha. La 13b pasa a depender también de ella. La 13a queda lista sin decisiones pendientes. RC2, RC4 y RC5 llevan la nota «mejor tras RC1b», porque tocan los mismos archivos.
  - `CLAUDE.md` y ARQUITECTURA: la trampa de la normalización y la fila de `catalogo/` apuntan a la RC1b.
- Verificado (Linux, Python 3.13, Node 22): `cd backend && .venv/bin/python -m pytest`: 1014 pruebas pasan. `git diff --stat origin/main -- legacy backend tools/paridad/esperados`: vacío.
- Sigue: pueden empezar ya, sin pisarse en el código, **14b** (predicción), **RC1b** (motor) y **13a** (API). RC3 también está libre. RC2, RC4 y RC5, después de la RC1b.
- Bloqueado: nada para estas sesiones. Para la 13b faltan D3/V-14 y las preguntas de los SPEC de fotografia y resumen; para el despliegue, D5.
