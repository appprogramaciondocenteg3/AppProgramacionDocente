# SPEC · Reservas como bloqueo de sala

## Encargo
- Funcionalidad y responsable: reservas «RESERV…» como bloqueo de sala, Samuel Astudillo. Rama `sesion-rc4-reservas-bloqueo`.
- Sesión y tipo: **RC4** (`docs/sesiones/RC4.md`), regla confirmada (V-21). Modo aparte (ARQUITECTURA A10).
- Usuario, situación y decisión: la coordinación mira qué salas están ocupadas en cada bloque. Una sala reservada por otra unidad no se puede usar, y al terminar la reserva hay que poder liberarla sin borrar celda por celda.
- Estado: acordada en el plan de la sesión (modo plan, 2026-12-16). La regla es [CONF Ignacio 2026-12-14]; el formato de la ocupación es [PROP] (pregunta 1).
- Fecha y resultado de la revisión: 2026-12-16, revisión independiente en otro chat; 3 hallazgos, todos de gravedad baja: 1 corregido, 1 resuelto por el CI y 1 que queda como pregunta 6 (ver «Revisión»).

## Comportamiento actual y cambio solicitado
**Antes [OBS]** (`PF_App.html › fueraDePlanilla`, `tipoFuera`, `eliminarFuera`): «RESERVADO DECANATO» sale entre los cursos que no están en la planilla, en el grupo «Reservas y textos sueltos», y se borra marcándolo ahí. No hay exportación de la ocupación de salas.

**Confirmado [CONF Ignacio 2026-12-10 y 2026-12-14] (V-21):** todo texto que empiece por «RESERV», sin importar mayúsculas, bloquea la sala; el bloqueo aparece como «Reservada» en la ocupación de salas exportada y se puede borrar en lote.

**Ya estaba (Sesión 12):** el modo `"v21"` de `fuera_de_planilla` y `tipo_fuera`, y `bloqueos_de_sala`. La sala ya contaba como ocupada en `salas_libres`, porque la celda Curso no está vacía.

**Lo que faltaba:**
1. La ocupación de salas exportada no existía: ni el código antiguo ni `motor.exportar` la tienen. V-16 solo dice que se exporta.
2. `bloqueos_de_sala` partía de `catalogo["excluidas"]` y perdía reservas que la regla incluye: «RESERV» solo (6 caracteres: la normalización la ignora, B-04), todas si no hay hoja de asignaturas (entran al catálogo como clases, B-05) y las excluidas por `paralelo`, que salían como «Paralelos que no están en CursosYProfes».
3. Borrar en lote. `eliminar_varios` servía, pero el texto de su Cambio dice «cursos que no están en la planilla», y una reserva no es un curso.

**Se conserva:** el modo antiguo, por defecto, con su paridad; `eliminar_fuera`, que sigue con los grupos antiguos.

**Fuera de esta entrega:** `backend/app/` y `frontend/`; el catálogo sin hoja de asignaturas (pregunta 4); la revisión H9 de specs/importacion (pregunta 5).

## Datos e interfaces
Solo `backend/motor/`. Nada lee archivos ni muta lo que recibe.

| Función | Módulo | Qué da |
|---|---|---|
| `bloqueos_de_sala(catalogo, grilla, salas_info)` | `diagnosticos/fuera.py` | `[{fila, columna, bloque, sala, texto}]`, misma firma y forma que antes; ahora lee la grilla. Por fila y después por columna |
| `grupos_de_bloqueos(grilla)` (nueva) | ídem | `{texto: {texto, motivo: "reserva", curso: "", celdas: [{fila, columna, bloque}]}}`, la forma de `fuera_de_planilla` |
| `fuera_de_planilla(…, "v21")`, `tipo_fuera(…, "v21")` | ídem | Ninguna reserva queda entre las excluidas, tampoco con motivo `paralelo` |
| `eliminar_varios(trabajo, grupos, marcados)` | `cambios/ediciones.py` | Igual que antes; el texto del Cambio nombra las reservas cuando el grupo trae `motivo: "reserva"` |
| `eliminar_reservas(trabajo, marcados)` (nueva) | ídem | `eliminar_varios` con los grupos de la grilla del mismo trabajo (revisión 11b, H3) |
| `ocupacion_de_salas(grilla, catalogo, salas_info, config)` (nueva) | `exportar/ocupacion.py` | `{encabezado: ["Bloque", sala…], filas: [[…]]}`, la forma de `semana_como_tabla` |

`fila` y `columna` van en base 0; las del Cambio, en base 1. `salas_info` es el de la grilla **cargada** (revisión 11, H5). `marcados` son los textos de las celdas, como en `eliminar_fuera`. Para borrar reservas y cursos en un solo cambio, los grupos se juntan: `{**fuera_de_planilla(cat, g, "v21"), **grupos_de_bloqueos(g)}` (nunca comparten claves).

Produce el motor. Consumen la API (13c: borrar y exportar) y las pantallas 16f, 16g y 16c2.

## Funciones antiguas que cubre
Ninguna nueva. Agrega comportamiento a `fueraDePlanilla`, `tipoFuera` y `eliminarFuera` (INVENTARIO), que ya tienen paridad. `ocupacion_de_salas` no tiene original.

## Reglas y decisiones abiertas

### Obligatorias [CONF Ignacio, V-21]
- Bloquea toda celda Curso que empiece por «RESERV», sin importar mayúsculas, en una fila con bloque válido. «SALA RESERVADA» y «PEDIDA SALA» no.
- En la ocupación exportada sale como «Reservada».
- Se puede borrar en lote. La sala queda libre y se puede deshacer.

### Propuestas [PROP, Sesión RC4]
- **La reserva se lee de la grilla**, no del catálogo: así no depende de las listas del semestre ni de la normalización.
- **Formato de la ocupación:** una fila por bloque, en orden, y una columna por sala, en el orden de la grilla. Solo salen los bloques que tienen fila en la grilla: sin fila no hay salas libres (B-13) y una fila vacía las mostraría como libres.
- **Cada celda:**
  - clase: `AAA1001-01 cátedra`, con ` · A3` si la pide;
  - reserva: `Reservada`, sin su texto;
  - otro contenido (clave protegida, «PEDIDA…», excluidas, celdas inválidas): su texto original;
  - vacía solo si la celda Curso está vacía, el mismo criterio que `salas_libres`.
- **Bloque escrito en dos filas:** las dos van en la misma fila de la tabla, una línea por contenido distinto.
- **Sala réplica:** no sale, como en ResumenHorarios (R-EXP-03), salvo que en algún bloque tenga algo que no sea copia de su sala real (la misma clase, el mismo texto, o las dos reservadas). Si no, esa reserva desaparecería sin decirlo.
- **Borrado por texto:** los bloqueos se agrupan por el texto exacto, como los cursos fuera de la planilla. «RESERVADO ICI» y «reservado ICI» son dos grupos.
- **Texto del Cambio:** cuenta **celdas** («2 reservas de sala»), porque cada una libera una sala en un bloque; los cursos se siguen contando por texto [OBS]. Conserva la redacción del original «1 curso que no están…».
- Borrar no cambia la fotografía ni el estado: ningún alumno simulado está en una reserva.

### Preguntas para Ignacio o el equipo
1. (Ignacio, V-16 y V-21) ¿Sirve el formato de la ocupación de salas: bloques en filas, salas en columnas y la clase con su tipo? Propuesta: sí. ¿Falta algo, como el profesor o los alumnos?
2. (Ignacio, menor) ¿«Reservada» va sola o con su texto («Reservada: RESERVADO DECANATO»)? Propuesta: sola, que es lo que respondió.
3. (Ignacio, menor) Borrar «RESERVADO DECANATO» libera todas las celdas con ese texto, como los cursos fuera de la planilla. ¿Se necesita también liberar una sola sala en un solo bloque? Propuesta: no por ahora.
4. (Equipo) Sin hoja de asignaturas, una reserva sigue además como clase en el catálogo («RESERVADO DECANA-TO»), y así sale en la semana, en la tabla de horarios y entre los paralelos. specs/escenario e interfaz-semana lo esperaban de esta sesión, pero su ficha no incluye `catalogo/`, y el arreglo necesita que la API pida el modo al construir el catálogo. ¿En qué sesión va? Propuesta: en la 13c, con una clave de configuración como `modoNormalizacion`. **Decidido por el equipo (2026-12-17):** en la 13c, con una clave de configuración, como `modoNormalizacion`.
5. (Equipo) specs/importacion, H9: una reserva y una clase en la misma sala y bloque, en dos filas, se cargan las dos sin aviso. La revisión lo dejó para la RC4, pero está en `backend/app/importacion/horarios.py`. ¿Va en la 13c? Mientras tanto, la ocupación exportada muestra las dos líneas. **Decidido por el equipo (2026-12-17):** en la 13c: al unir las filas de un bloque repetido (ARQUITECTURA A14), la reserva y la clase chocan y sale el aviso.
6. (Ignacio, menor; de la revisión, H2) Si la reserva está escrita solo en la columna de la sala **réplica**, ¿bloquea también su sala real? Hoy no [OBS]: `salas_libres` mira solo la celda de la sala real. Propuesta: sí, porque son la misma sala física; iría en un modo aparte.

## Criterios de aceptación
Grilla inventada, calculada a mano. Semestre: AAA1001 y BBB2002. Salas S1 (D), S2 (I) y S3 (N).

| Fila de la hoja | Bloque (id) | S1 | S2 | S3 |
|---|---|---|---|---|
| 3 | Lu 1 - 2 (0) | AAA1001-1, cátedra | RESERVADO DECANATO | |
| 4 | Lu 3 - 4 (1) | AAA1001-1, ayudantía, pide A3 | reserva taller | PEDIDA SALA |
| 5 | Ma 1 - 2 (7) | CLAVE PROTEGIDA | | RESERVADO DECANATO |
| 6 | Ma 3 - 4 (8) | RESERV | BBB2002-1, laboratorio | BBB2002-1, laboratorio |

**A. Bloqueos.** Cuatro, en este orden: S2 en 0, S2 en 1, S3 en 7 y S1 en 8. Son los mismos sin lista de asignaturas, con `exigirParaleloEnCursos` y en modo `"v09"`. Entre los cursos fuera de la planilla queda solo «PEDIDA SALA».

**B. Ocupación exportada.**

| Bloque | S1 | S2 | S3 |
|---|---|---|---|
| Lu 1 - 2 | AAA1001-01 cátedra | Reservada | |
| Lu 3 - 4 | AAA1001-01 ayudantía · A3 | Reservada | PEDIDA SALA |
| Ma 1 - 2 | CLAVE PROTEGIDA | | Reservada |
| Ma 3 - 4 | Reservada | BBB2002-01 laboratorio | BBB2002-01 laboratorio |

**C. Borrar en lote.** Dado «RESERVADO DECANATO» marcado, cuando se borra, entonces se limpian I3 y N5 (`[[3, 9], [5, 14]]`), el Cambio dice «Se eliminan de la grilla 2 reservas de sala (RESERVADO DECANATO)», S2 queda libre en Lu 1 - 2 y S3 en Ma 1 - 2, y la fotografía no cambia. Deshacer devuelve la grilla y quita el cambio.

**D. Reservas y cursos juntos.** Con «PEDIDA SALA» y «RESERVADO DECANATO» marcados: un solo Cambio, «Se eliminan de la grilla 1 curso que no están en la planilla (PEDIDA SALA) y 2 reservas de sala (RESERVADO DECANATO)».

**E. Réplica.** Con S3 como réplica de S1: si S3 solo repite lo de S1, la columna no sale. Si S3 está reservada y S1 no, sale.

**F. Bloque en dos filas.** Con Lu 1 - 2 repetido y una reserva en S1 en la segunda fila, la celda es «AAA1001-01 cátedra» y «Reservada», en dos líneas.

**Límite.** Sin marcados, o con un texto que ya no está, `eliminar_reservas` no hace nada.

## Verificación de punta a punta
Sin interfaz todavía: `cd backend && pytest tests/test_reservas.py`. La paridad del modo antiguo la cubren `test_diagnosticos_vivo.py` y `test_ediciones_vivo.py`, sin cambios. Cuando existan la 13c, la 16f y la 16g, la coordinación abre `fixtures/importacion-a/planilla.xlsx`, ve la reserva de LAB 1 en la ocupación exportada, la borra y deshace.

## Entrega
2026-12-16, rama `sesion-rc4-reservas-bloqueo`.

- **Código:** `diagnosticos/fuera.py`, `cambios/ediciones.py` y `exportar/ocupacion.py` (nuevo, 75 líneas). `backend/app/` no cambia: `GET …/diagnosticos` ya llamaba a `bloqueos_de_sala`, así que ahora entrega también las reservas que faltaban.
- **Pruebas:** `tests/test_reservas.py`, con los casos A a F escritos a mano. Además, con las grillas inventadas de los diagnósticos: cada excluida está en una sola lista, y una celda vacía de la ocupación es una sala libre. `pytest`: 1590 pasan y 1 se salta (Windows, Python 3.13, Node 26.13). Ninguna prueba existente cambia.
- **Paridad:** runTestsPF 292/0, HANDOFF §11 112/112, y `tools/paridad/esperados/` se regenera sin cambios de contenido.
- **Errores a propósito:** 30. 28 detectados. Uno mostró un hueco (un bloque en dos filas con una celda vacía), que ahora tiene prueba. El otro había caído en la función antigua, que cubre la paridad en vivo; repetido en la nueva, se detecta.
- **De punta a punta:** con `fixtures/importacion-a/planilla.xlsx` importada por la API, la reserva de LAB 1 (Ma 5 - 6) sale en `fuera.reservas` y como «Reservada» en la ocupación; se borra y al deshacer vuelve todo.
- **Pendiente:** las 6 preguntas y la planilla real.

## Revisión
2026-12-16, revisión independiente en otro chat, sobre `09cee4d` (`git diff origin/main...`, base `13a1b95`). Se verificó contra el código y `PF_App.html` (`fueraDePlanilla`, `tipoFuera`, `eliminarFuera`), sin dar por bueno este SPEC. Windows, Python 3.13, Node 26.

- **El modo antiguo no cambió.** `fuera_de_planilla`, `tipo_fuera`, `eliminar_fuera` y `eliminar_varios` de `main` y de la rama, sobre 300 grillas inventadas con reservas, pedidas y textos sueltos (con listas, sin listas, por paralelo y en `"v09"`): la salida es idéntica byte a byte. `"antiguo"` sigue por defecto.
- **Esperados y pruebas.** Ningún archivo de `tools/`, `legacy/`, `fixtures/`, `backend/app/` ni `frontend/` cambia, ni ninguna prueba existente. Los 21 archivos de `tools/paridad/esperados/`, regenerados en una copia, tienen el mismo contenido que en `main`; runTestsPF 292/0 y HANDOFF §11 112/112.
- **Lo nuevo, contra un cálculo escrito aparte** desde las reglas de este SPEC: en 400 grillas inventadas (dos pasadas, la segunda con filas en desorden y réplicas que solo repiten) coinciden los bloqueos, los grupos, la ocupación completa y el texto del Cambio. Borrar no muta el trabajo, deshacer lo devuelve igual, y después se puede rearmar el contexto y el resumen, también sin hoja de asignaturas.
- **API.** `fixtures/importacion-a` importada por `/escenarios/importar`: `fuera` de `GET …/diagnosticos` es igual en `main` y en la rama.
- **Errores a propósito** (50): 40 detectados al empezar y 44 al terminar. Los 6 que quedan no tienen efecto con una grilla real (valores de respaldo que nunca se usan y la fila de encabezados).

| # | Gravedad | Hallazgo | Resultado |
|---|---|---|---|
| H1 | Baja | Ninguna prueba nueva detectaba que se dejaran de quitar los espacios de los extremos («  RESERVADO DECANATO » sería otro grupo, o no bloquearía), que una actividad desconocida perdiera su nombre en la ocupación, ni que una etiqueta de bloque como «constructor» (P-01) rompiera la tabla | **Corregido:** 3 pruebas nuevas. El código ya lo hacía bien |
| H2 | Baja | Con S2 réplica de S1 y la reserva escrita solo en S2, `salas_libres` ofrece S1 y la clase se puede mover ahí: la ocupación exportada queda con la clase en S1 y «Reservada» en S2. La reserva no se pierde. Es anterior a esta sesión [OBS] | **Abierto:** pregunta 6. Sin cambio |
| H3 | Baja | «Entrega» dejaba Linux y el CI sin comprobar | **Resuelto:** el CI pasó en `09cee4d` (Python 3.12 y 3.13, Node 22 y 26) |

Después de corregir: `pytest`, 1593 pasan y 1 se salta; `tools/revisar_documentos.py`, bien. Sin comprobar: la planilla real.
