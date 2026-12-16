# 2026-12-09 · Samuel · sesion-4-catalogo-normalizacion (revisión)
- Hecho: segunda mirada sobre el diff, el original y G-03. El código no cambia. Se corrigió el SPEC en tres puntos:
  - El `TypeError` con fechas es una diferencia con el original. `getValues()` entrega `Date`, y en la zona de Chile `String(fecha)` lleva `GMT-0300`, así que `pfNormalizarParalelo_` lo acepta como paralelo. Queda como decisión al portar la importación (V-01…V-03, B-22).
  - `corregirSiglasConGuion` corrige B-01 solo en parte: `FIN100-1401` se sigue perdiendo, y si `FIN100` existe el alumno queda en esa asignatura. Las dos llamadas comparan con conjuntos distintos (catálogo y lista del semestre).
  - Hay 3 preguntas nuevas para Ignacio en el SPEC. También se anotó en qué difiere el HANDOFF (§10 B-01 y §13 V-09); el HANDOFF no se editó.
- Verificado: `pytest`, 162 en verde. `run-tests-pf.js`, 292 afirmaciones y 0 fallas. El backend arranca y `GET /salud` responde 200. El diff no toca `backend/app/` ni `frontend/`.
- Sigue: llevar las preguntas a Ignacio y abrir el PR de la rama.
- Bloqueado: nada.
