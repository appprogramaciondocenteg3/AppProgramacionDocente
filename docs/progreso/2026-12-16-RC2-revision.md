# 2026-12-16 · Samuel · sesion-rc2-movimientos-confirmados (revisión independiente de la Sesión RC2)
Detalle en specs/movimientos-confirmados, «Revisión». `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hallazgos: 5, ninguno alto.
  - **Corregidos:** una excepción mal formada (`autorizadoPor: false`) levantaba la clave protegida y quedaba registrada (H1); 11 errores a propósito con efecto que nada detectaba, sobre todo réplicas y deshacer (H2); documentos (H5).
  - **Abiertos:** el profesor supuesto bloquea en `/sugerencias` y no en `/simular` (H3); el motor mueve una clase excluida de la simulación sin las reglas nuevas (H4; la API de hoy no lo permite).
- Verificado (Windows, Python 3.13): `pytest`, **1549 pasan y 1 se salta** (19 nuevas). Casos del SPEC recalculados sin el motor. Barrido de 59 430 pedidos en 60 grillas inventadas (11 608 movimientos con clases en varias salas), sin fallos. Con uvicorn y `fixtures/importacion-a`, las dos formas coinciden y ningún pedido da 500. De 72 errores a propósito quedan 2 sin detectar, sin efecto observado.
- Sin comprobar: la planilla real, Linux, el CI y la interfaz con estas rutas.
- Sigue: commit y PR de la RC2 cuando el equipo lo pida. Después, la **RC4**.
- Bloqueado: la 13c espera además las preguntas 5 y 6 de specs/movimientos-confirmados.
