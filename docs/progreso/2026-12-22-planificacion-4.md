# 2026-12-22 · Claude Code (planificación) · claude/brave-bell-nbla9d (después de fusionar la 16g)
Solo documentos. No cambia código. No se tocó la ficha ni la fila de la 13d, que sigue en su rama (PR 94, en borrador).
- Hecho:
  - «Qué sigue» e «Hitos»: exportar desde la pantalla queda cumplido (16g). Listas: la 16k, desde la rama de la 13d, y Respaldo.
  - `docs/PREGUNTAS.md`: entran la pregunta 1 y las propuestas 1 a 3 de specs/interfaz-exportar, y su pedido a la API (una disponibilidad aceptada no sale en ningún archivo).
  - Resumen del inventario (`tools/resumen_inventario.py`): 67 portadas y 50 pendientes de interfaz.
  - `README.md`, «Estado»: ya se exporta desde la pantalla.
- Verificado: `python3 tools/revisar_documentos.py`, todo calza. No se corrieron `pytest` ni `npm test`: no cambia código.
- Sigue: la 16k y el ajuste de V-15 en la rama de la 13d; Respaldo; la BD1 cuando la 13d esté en `main`.
- Bloqueado: nada. Sin comprobar: la 13d guarda el rol en `autorizadoPor` y la respuesta de Ignacio pide a la persona (está anotado en el PR 94).
