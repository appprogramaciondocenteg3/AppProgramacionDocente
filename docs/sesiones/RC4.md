# RC4 · Reservas como bloqueo de sala

- **Tipo:** Regla confirmada (V-21). **Módulos:** `diagnosticos/fuera.py`, `exportar/`, `cambios/`.
- **Depende de:** 11b, hecha.
- **Lee antes:** HANDOFF R-DIA-07 y B-05; specs/diagnosticos-exportar (preguntas 1 y 2); specs/otras-ediciones (`eliminar_varios`).

## Encargo

- **Alcance:** el modo `"v21"` ya bloquea con todo texto que empieza por «RESERV». Falta: que el bloqueo salga como «Reservada» en la ocupación de salas exportada y que se pueda borrar en lote: `cambios.eliminar_varios(trabajo, grupos, marcados)` (11b) recibe los grupos ya calculados, así que basta con pasarle los bloqueos agrupados como `fuera_de_planilla` (cambio `eliminarVarios` con su deshacer), calculados con la grilla del mismo trabajo (revisión 11b, H3).
- **Desde la RC2 (2026-12-16):** una celda reservada no está vacía, así que nadie puede mover una clase a esa sala, tampoco la segunda sala de un laboratorio; al borrarla, la sala queda libre. `cambios/mover.py` no necesita cambios para esto.
- **Ojo (RC1b):** el motor ya lee el modo de normalización del catálogo (`normalizacion_de(catalogo)`) o de la configuración (`normalizacion_de_config(config)`); `columna_replica` y `validar_origen` lo reciben como `normalizacion=`. Todo llamado nuevo a `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` o `normalizar_curso` pasa por `Normalizacion` o lleva el modo: `tests/test_llamados_con_modo.py` falla si no.
- **Cierre:** casos a mano; el modo antiguo sin cambios.
