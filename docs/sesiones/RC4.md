# RC4 · Reservas como bloqueo de sala

- **Tipo:** Regla confirmada (V-21). **Módulos:** `diagnosticos/fuera.py`, `exportar/`, `cambios/`.
- **Depende de:** 11b, hecha.
- **Lee antes:** HANDOFF R-DIA-07 y B-05; specs/diagnosticos-exportar (preguntas 1 y 2); specs/otras-ediciones (`eliminar_varios`).

## Encargo

- **Alcance:** el modo `"v21"` ya bloquea con todo texto que empieza por «RESERV». Falta: que el bloqueo salga como «Reservada» en la ocupación de salas exportada y que se pueda borrar en lote: `cambios.eliminar_varios(trabajo, grupos, marcados)` (11b) recibe los grupos ya calculados, así que basta con pasarle los bloqueos agrupados como `fuera_de_planilla` (cambio `eliminarVarios` con su deshacer), calculados con la grilla del mismo trabajo (revisión 11b, H3).
- **Desde la RC2 (2026-12-16):** una celda reservada no está vacía, así que nadie puede mover una clase a esa sala, tampoco la segunda sala de un laboratorio; al borrarla, la sala queda libre. `cambios/mover.py` no necesita cambios para esto.
- **Ojo (RC1b):** el motor ya lee el modo de normalización del catálogo (`normalizacion_de(catalogo)`) o de la configuración (`normalizacion_de_config(config)`); `columna_replica` y `validar_origen` lo reciben como `normalizacion=`. Todo llamado nuevo a `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` o `normalizar_curso` pasa por `Normalizacion` o lleva el modo: `tests/test_llamados_con_modo.py` falla si no.
- **Cierre:** casos a mano; el modo antiguo sin cambios.

## Qué dejó

- **Estado:** completa y revisada (2026-12-16; 3 hallazgos menores, ver «Revisión» del SPEC). SPEC en specs/reservas-bloqueo; registro en `docs/progreso/2026-12-16-RC4.md`.
- **Bloqueos:** `diagnosticos.bloqueos_de_sala` (misma firma y forma) lee las reservas de la grilla y ya no de las excluidas. Antes perdía «RESERV» solo, todas las reservas si no había hoja de asignaturas y las excluidas por `paralelo`. `fuera_de_planilla` y `tipo_fuera` en `"v21"` ya no dejan ninguna reserva entre los cursos.
- **Borrar en lote:** `cambios.eliminar_reservas(trabajo, marcados)`, con los grupos de `diagnosticos.grupos_de_bloqueos(grilla)`. Da un cambio `eliminarVarios` con su deshacer; su texto dice «2 reservas de sala (…)».
- **Ocupación de salas exportada:** `exportar.ocupacion_de_salas(grilla, catalogo, salas_info, config)`, en `exportar/ocupacion.py`. No existía ni en el código antiguo: el formato (bloques en filas, salas en columnas) es [PROP].
- **Cómo se verificó:** casos a mano del SPEC en `tests/test_reservas.py`. El modo antiguo y los esperados no cambian.
- **Ojo (revisión, H2):** una reserva escrita solo en la columna de una sala réplica no bloquea su sala real: `salas_libres` la sigue ofreciendo, como en el código antiguo (pregunta 6 del SPEC).

## Para las siguientes

- **Para la 13c:** para borrar reservas usa `eliminar_reservas`; para los cursos fuera de la planilla, `eliminar_varios` con `fuera_de_planilla(cat, grilla, "v21")`, no `eliminar_fuera`, que en modo antiguo también trae las reservas. Las dos cosas en un solo cambio: junta los dos grupos en un dict. La ocupación de salas se exporta con `ocupacion_de_salas`; `salas_info` es el de la grilla cargada. Sin hoja de asignaturas, una reserva sigue además como clase en el catálogo (pregunta 4 del SPEC): al borrarla desaparece ese paralelo y la fotografía deja de estar vigente. Queda también el aviso que falta al importar una reserva y una clase en la misma sala y bloque (pregunta 5).
- **Para la 16f, la 16g y la 16c2:** `GET …/diagnosticos` ya entrega en `fuera.reservas` todas las reservas, sin cambios en la API. Se borran por texto: marcar «RESERVADO DECANATO» libera todas las celdas con ese texto.

## Preguntas que deja

- SPEC reservas-bloqueo 1 (Ignacio): ¿sirve el formato de la ocupación de salas? No frena ninguna; afecta a la 13c y la 16g.
- SPEC reservas-bloqueo 2 (Ignacio, menor): ¿«Reservada» sola o con su texto? Propuesta: sola. Afecta a la 13c y la 16g.
- SPEC reservas-bloqueo 3 (Ignacio, menor): ¿hay que poder liberar una sola sala en un solo bloque? Propuesta: no por ahora. Afecta a la 13c y la 16f.
- SPEC reservas-bloqueo 4 (equipo): sin hoja de asignaturas, la reserva sigue como clase en el catálogo. ¿En qué sesión se corrige? Propuesta: en la 13c.
- SPEC reservas-bloqueo 5 (equipo): avisar al importar una reserva y una clase en la misma sala y bloque (specs/importacion, H9). Propuesta: en la 13c.
- SPEC reservas-bloqueo 6 (Ignacio, menor; de la revisión): ¿una reserva escrita solo en la sala réplica bloquea también su sala real? Propuesta: sí, en un modo aparte. No frena ninguna; afecta a la 13c y la 16f.
