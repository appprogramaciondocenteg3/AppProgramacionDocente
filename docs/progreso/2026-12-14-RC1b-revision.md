# 2026-12-14 · Samuel · sesion-rc1b-modo-corregido-motor (revisión independiente de la Sesión RC1b)
Revisión sobre el worktree sin commit (`main` + `bd298cb`). Solo se cambió documentación: código, pruebas, `legacy/`, `backend/app/` y `tools/paridad/esperados/` sin tocar.
- Hecho:
  - Sección «Revisión independiente» en specs/modo-corregido-motor con H1 a H6. Sin fallas de paridad (modo antiguo idéntico, también en el orden de las claves y en la huella) ni llamados que lean el modo de otro lugar que el que corresponde.
  - **Esperan aprobación (código):** H1, faltan pruebas para tres lecturas del modo que, vueltas a la antigua, no hacen fallar nada (`diagnosticos/horas.py:108`, `exportar/tablas.py:187` y `:244`; casos concretos en el SPEC). H2, el detector de `test_llamados_con_modo.py` no ve un alias de import ni `getattr`, ni las 8 funciones con `normalizacion=` (un `texto_paralelo(p)` nuevo usaría el modo antiguo sin que nada falle). H5, `normalizacion=` de `profesor_del_paralelo` no tiene efecto.
  - **Documentación corregida:** E4 ampliada con las lecturas del número de paralelo que se ven en `"v09"` (`IER010-100` sale como «0» en el resumen y en el reparto, y se ordena antes que `IER010-01` en la tabla de horarios; H3). Pregunta nueva **E5** (H4): una celda inválida que queda en la grilla ocupa la sala, pero no se ve ni se puede borrar. Criterio 6 y fecha del SPEC precisados (H6). La afirmación de la entrega sobre las mutaciones, corregida. HOJA-DE-RUTA: estado de la RC1b con la revisión, filas E4 y E5.
- Verificado (Windows, Python 3.13 del entorno de `backend/.venv` de la carpeta principal, importando el motor del worktree con `-m`; Node 26):
  - `python -m pytest`: 1115 pruebas pasan.
  - `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112; `generar-esperados.js` cambia solo los fines de línea de G-01 a G-17 (restaurados con `git checkout`).
  - `git diff HEAD -- legacy backend/app tools backend/motor/catalogo/normalizacion.py`: vacío. Módulos de `motor/` de menos de 400 líneas, sin E/S.
  - Mutaciones en una copia aparte (fuera del repositorio): 12 lecturas del modo vueltas a la antigua; 6 sobreviven (3 con efecto, H1; 3 equivalentes).
- Sigue: que el equipo decida si se aplican H1, H2 y H5 antes del commit de la RC1b; E5 va a la 13a.
- Bloqueado: nada.
