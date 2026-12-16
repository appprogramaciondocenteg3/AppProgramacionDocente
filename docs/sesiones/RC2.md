# RC2 · Movimientos con las reglas confirmadas — Hecha (2026-12-16)

## Qué dejó

- **Estado:** completa y revisada (2026-12-16; 5 hallazgos, ver «Revisión» del SPEC). SPEC en specs/movimientos-confirmados; detalle en `PROGRESO.md`.
- **Qué dejó:** el modo `"v07"` completo en el motor (`validar_mover`, `validar_simulacion`, `mover_juntas`, `mover_clase`, `simular_destino` con `clases=` y `sugerencias_detalladas`) y la API pidiéndolo en `POST …/sugerencias` y `POST …/simular`, que suma `bloqueado`, `motivo` y `salasDestino`. El modo antiguo sigue por defecto.
- **Decidió [PROP]:** la excepción guarda regla, bloque, texto, quién, cuándo y motivo (opcional), y solo levanta la clave protegida; simular un destino bloqueado se permite; cambiar de sala en el mismo bloque y eliminar tocan solo la clase elegida; `/analisis` conserva el orden antiguo.

## Preguntas que deja

- **Preguntas que dejó:** 4 para Ignacio, menores y con propuesta, y 2 para el equipo, de la revisión (`docs/PREGUNTAS.md`).
