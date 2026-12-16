# HOJA DE RUTA

Plan de las sesiones que faltan y preguntas abiertas en un solo lugar. Lo hecho en cada sesión está en `PROGRESO.md`; las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13. Este archivo no las repite: si algo choca, mandan esas fuentes.

Actualizado: 2026-12-16 (con las decisiones del equipo A12 y A13 y las Sesiones nuevas 16b2, 16b3 y 16c2), con las respuestas de Ignacio del 2026-12-14 (HANDOFF §13), las Sesiones 11b, RC1, RC1b, 14a, 14b, 13a, 16a, 13b, 16b, 13b2, RC2 y 16c, sus revisiones, y las decisiones del equipo del 2026-12-15 (V-02, E1, E2 y V-07). Estado del código (con la RC2 y la 16c): 1549 pruebas de `pytest` en verde y 1 que solo corre en local; 204 funciones del motor y la API con paridad; el escenario va de la planilla a la fotografía y se guarda en el servidor (`/escenarios`); la importación del XLSX está hecha (`POST /importar`) y tiene su pantalla en Angular (`/importar`), que guarda el escenario y lleva a la semana con sus cifras (`/horario`); la lista lateral y el detalle de una clase también están; la interfaz tiene 202 pruebas. Faltan mover, editar, los diagnósticos, la tabla y los parámetros.

## Cómo se usa: una sesión es un chat nuevo

Cada sesión se hace en un chat distinto de Claude, que no recuerda nada de los anteriores. Todo lo que la sesión necesita saber tiene que estar en su ficha y en los archivos que la ficha cita.

1. **Elegir.** Toma la primera sesión en estado «Lista» de un carril (tabla de abajo). Dos personas no toman a la vez dos sesiones del mismo carril: tocan los mismos archivos.
2. **Empezar.** Rama `sesion-<id>-<nombre>` desde `main` al día. Mensaje de inicio sugerido: «Sesión `<id>` de `docs/HOJA-DE-RUTA.md`. Lee su ficha, lo que indica en "Lee antes" y las dos últimas entradas de `docs/PROGRESO.md`. Usa el modo plan y escribe primero el SPEC.»
3. **Cerrar.** Pruebas en verde, entrada en `PROGRESO.md`, estados del `INVENTARIO.md`, y en este archivo: la sesión pasa a «Hecha», se ajustan las fichas siguientes y se quitan las preguntas respondidas.
4. **Revisar.** Cada sesión de código tiene una revisión en otro chat, que mira solo el cambio, el original y el criterio de cierre. Sin esa revisión no se fusiona el PR.

Tipos de sesión y cómo se cierra cada uno:

| Tipo | Qué es | Criterio de cierre |
|---|---|---|
| Paridad | Portar funciones de `legacy/` tal cual (skill `portar-funcion`) | Igualdad exacta con el código antiguo (G-xx o en vivo con Node) |
| Regla confirmada | Comportamiento nuevo pedido por Ignacio, que el código antiguo no tiene | Casos calculados a mano en el SPEC; va como **modo aparte**: el modo antiguo sigue por defecto en el motor y ninguna prueba de paridad ni esperado cambia |
| API | `backend/app/`: traduce HTTP ⇄ motor e importa archivos | Pruebas de la API con datos inventados |
| Interfaz | `frontend/`, una pantalla por sesión | `ng test` y la verificación de punta a punta del SPEC |
| Operación | Servidor, rendimiento, herramientas | Lo que diga su ficha |

## Sesiones hechas

| Sesión | Módulo | Paridad |
|---|---|---|
| 0–2 | Estructura, higiene y herramienta de paridad (`tools/paridad/`) | runTestsPF 292/0, G-01…G-12 |
| 3 · Base del motor | `azar.py`, `formato.py`, `config.py` | G-01, G-03 |
| 4–5 · Catálogo | `catalogo/` | G-03 y en vivo con Node |
| 6 · Métricas | `metricas/` | G-02, G-08 |
| 7 · Fotografía | `fotografia/` | G-04, G-05, G-08 |
| 8 · Estado y resumen | `resumen/` | G-06, G-07 |
| 9 · Vigencia y recursos | `vigencia.py`, `recursos.py` | runTestsPF y Node |
| 10 · Movimientos | `movimientos/` | G-09, G-10 |
| 11 · Cambios | `cambios/` | G-11, G-12 `salasLibres` |
| 12 · Diagnósticos y exportar | `diagnosticos/`, `exportar/` | G-12 |
| 11b · Otras ediciones | `cambios/ediciones.py` | En vivo con Node (cadenas de ediciones y deshacer); revisada (2026-12-14) |
| RC1 · Normalización corregida | `catalogo/normalizacion.py`, modo `"v09"` | Regla confirmada: casos a mano; G-03 y runTestsPF sin cambios |
| RC1b · Modo corregido en todo el motor | `catalogo/modo.py` y los 39 llamados del motor | Regla confirmada: casos a mano de punta a punta; paridad sin cambios |
| 14a · Predicción: paridad y núcleo | `prediccion/` (parámetros, lectura, incompatibles, una réplica) | G-13…G-17 y en vivo con Node |
| 14b · Predicción: réplicas y salida | `prediccion/salida.py`, `textos.py`, `validar_parametros` | G-18…G-21, de punta a punta hasta la fotografía; revisada (H1 corregido) |
| 13a · Importación del XLSX | `backend/app/importacion/` y `POST /importar` | API con un XLSX inventado (`fixtures/importacion-a`); componente G en vivo con Node (`test.gs`) |
| 13b · Escenario (primera parte) | `backend/app/escenarios/` y las rutas `/escenarios` | API: G-06 y G-07 por HTTP desde un XLSX del escenario B, y reinicio con las mismas cifras; revisada (H1 a H5 resueltos) |
| 16a · Angular: esqueleto e importar | `frontend/` y el trabajo `frontend` del CI | Interfaz: `ng test` (200, 422 y 413) y de punta a punta con `fixtures/importacion-a`; revisada (H1 a H9 resueltos) |
| 16b · Semana y barra de cifras | `frontend/src/app/horario/`, `escenario/` y `comun/` | Interfaz: `ng test` (con y sin predicción, y los errores de la API) y de punta a punta con `fixtures/importacion-a`, igual al JSON de la API; revisión independiente hecha (2026-12-15) |
| RC2 · Movimientos con las reglas confirmadas | `movimientos/detalle.py`, `cambios/mover.py`, `pendientes.py` y `simulacion.py`, modo `"v07"`; `escenarios/consultas.py` | Regla confirmada: casos a mano y API sobre el escenario B; G-09 a G-11 sin cambios |
| 16c · Lista lateral y detalle | `frontend/src/app/horario/` y `escenario/` | Interfaz: `ng test` (filtros, choques, detalle y errores de la API), filtros comparados con los de la app antigua en Node y de punta a punta con `fixtures/importacion-a`, igual al JSON de la API |

El detalle de cada una (funciones, decisiones y hallazgos de las revisiones) está en `PROGRESO.md` y en su SPEC.

## Sesiones que faltan

El orden es una propuesta [PROP] que sigue las dependencias. Se ajusta al escribir el SPEC de cada sesión.

| Id | Sesión | Tipo | Carril | Depende de | Estado |
|---|---|---|---|---|---|
| RC2 | Movimientos con las reglas confirmadas | Regla confirmada | Edición | 11b | Hecha (2026-12-16) |
| RC4 | Reservas como bloqueo de sala | Regla confirmada | Edición | 11b | **Lista** |
| RC1 | Normalización corregida | Regla confirmada | Datos | — | Hecha (2026-12-14) |
| RC1b | Modo corregido en todo el motor | Regla confirmada | Datos | RC1 | Hecha (2026-12-14) |
| 13a | Importación del XLSX | API | Datos | RC1 | Hecha (2026-12-15) |
| 13b | Escenario: importar, predicción, fotografía y persistencia | API | Datos | 13a, 14b, RC1b | Hecha (2026-12-15) |
| 13b2 | Vigencia, diagnósticos y sugerencias | API | Datos | 13b | Hecha (2026-12-15) |
| 13c | Edición, guardar y exportar | API | Datos | 13b, 11b | Espera al equipo (SPEC cambios 1, escenario-consultas 2 y movimientos-confirmados 5 y 6) |
| 13d | Ingreso y roles | API | Datos | 13b | **Lista** (ver «Necesita antes») |
| 14a | Predicción: paridad y núcleo | Paridad | Predicción | — | Hecha (2026-12-14) |
| 14b | Predicción: optativos, réplicas y salida | Paridad | Predicción | 14a | Hecha (2026-12-14) |
| RC3 | Ventanas corregidas | Regla confirmada | Libre | — | **Lista** |
| RC5 | Profesor por actividad | Regla confirmada | Libre | — | **Lista** |
| RC6 | Carga del profesor | Regla confirmada | Libre | RC5 | Lista tras RC5 |
| Rendimiento | Verificación de destinos más rápida | Operación | Libre | — | Espera al equipo (D2) |
| 16a | Angular: esqueleto e importar | Interfaz | Interfaz | 13a | Hecha (2026-12-15) |
| 16b | Semana y barra de cifras | Interfaz | Interfaz | 16a, 13b | Hecha y revisada (2026-12-15) |
| 16b2 | Estructura del frontend | Interfaz | Interfaz | 16b | **Lista** (va antes de la 16b3 y la 16h) |
| 16b3 | Estilo de referencia (mockup V4) | Interfaz | Interfaz | 16b2 | Espera 16b2 |
| 16c | Lista lateral y detalle | Interfaz | Interfaz | 16b, 13b2 | Hecha y revisada (2026-12-16) |
| 16c2 | Panel de diagnóstico y salas del bloque | Interfaz | Interfaz | 16b3 | Espera 16b3 |
| 16d | Mover una clase | Interfaz | Interfaz | 16c, 13b2, 13c, RC2 | Espera 13c |
| 16e | Otras ediciones y agregar clase | Interfaz | Interfaz | 16d | Espera 16d |
| 16f | Diagnósticos | Interfaz | Interfaz | 16c, 13b2, RC4 | Espera RC4 |
| 16g | Guardar y exportar | Interfaz | Interfaz | 16d | Espera 16d |
| 16h | Predicción y sus parámetros | Interfaz | Interfaz | 16b2, 13b, 14b | Espera 16b2 |
| 16i | Profesores: actividad y carga | Interfaz | Interfaz | 16c, RC6 | Espera RC6 |
| Despliegue | FastAPI en el servidor | Operación | Operación | 13b | Espera D5 |
| 15 | Evaluación de la FO | Paridad | — | — | En duda (V-12, equipo) |
| Scraping | Horarios reales de profesores | — | — | — | Espera el archivo (V-06) |

**Hitos.** (1) *Ver la semana con datos importados*: **funciona en local desde la 16b (2026-12-15)**, con datos inventados; falta el despliegue, que espera D5, y probar con la planilla real. (2) *Mover una clase*: 13c, Rendimiento, 16b2, 16b3 y 16d (la 11b, la 13b2, la RC2 y la 16c ya están hechas). (3) El resto.

**Qué cambió el 2026-12-14.** Como la predicción la genera siempre la app (V-04), la 14 pasa a ser requisito del flujo completo: sin ella no hay fotografía con datos importados. La antigua Sesión 13 se dividió en cuatro. Las reglas que Ignacio confirmó van en sesiones propias (RC1 a RC6), separadas de la paridad.

**Qué cambió el 2026-12-15.** El equipo decidió E1: llevar el modo corregido de la normalización al resto del motor es una sesión aparte, la RC1b, que va antes de la 13b. La 13a ya no espera ninguna decisión.

**Qué cambió con la 13b (2026-12-15).** La ficha era demasiado grande para un chat y se dividió. La 13b hizo el escenario, la predicción, la fotografía y la persistencia; la vigencia, los diagnósticos y las sugerencias son la 13b2. La 16b, la 16h y el Despliegue dependen de la 13b; la 16d y la 16f, de la 13b2.

**Qué cambió con la 16b (2026-12-15).** La 16c pasa a depender de la 13b2: la API no entrega el nombre, el semestre, las carreras ni el tipo de las asignaturas, y sin eso no hay filtros. Los siete pedidos están en specs/interfaz-semana y en la ficha de la 13b2.

**Qué cambió con la 13b2 (2026-12-15).** Cupo completa: no hay 13b3. La 16c queda lista; a la 16d le faltan la 16c, la 13c y la RC2, y a la 16f, la 16c y la RC4. La API ya entrega los siete pedidos de la 16b, en campos nuevos (specs/escenario-consultas).

**Qué cambió con la RC2 (2026-12-16).** A la 16d le falta solo la 13c (la 16c se hizo el mismo día), y ya no tiene que avisar que las dos formas de simular difieren con un laboratorio en dos salas. La 13c aplica con `mover_clase(..., modo="v07")`; la excepción de la clave protegida no se puede confirmar hasta la 13d.

**Qué cambió con la 16c (2026-12-16).** A la 16d le falta la 13c (la RC2 se hizo el mismo día); a la 16f, la RC4; a la 16i, la RC6. La 16c dejó cuatro pedidos a la 13c (specs/interfaz-lista-detalle), y ninguno la frena.

**Qué cambió con la RC1b (2026-12-14).** El modo `"v09"` llega a todo el motor: viaja en la configuración del escenario (`modoNormalizacion`, `siglasConGuion`) y el catálogo registra con qué se armó. La 13b ya no la espera, y la RC2, la RC4 y la RC5 ya no tienen que ir después.

**Qué cambió el 2026-12-16.** El equipo decidió cómo se organiza el frontend (ARQUITECTURA A12): por funcionalidad, con `pages/`, `components/`, `services/`, `interfaces/` y `shared/`, y `escenario/` como capa común de datos. Entra una sesión corta, la 16b2, que ordena los archivos que ya existen sin cambiar lo que hace la app. Va antes de la 16c y la 16h, que son las que crean archivos nuevos: por eso las dos pasan de «Lista» a esperar la 16b2. El backend no cambia: RC2, RC4, RC3, RC5 y 13d siguen listas y pueden ir en paralelo.

**Qué cambió con el mockup V4 (2026-12-16).** El equipo fijó el diseño de referencia de la interfaz: `docs/mockup/index.html` (V4), que junta la V2 y la V3 y corrige lo que chocaba con las reglas (ARQUITECTURA A13; el detalle, en `docs/mockup/README.md`). Los cambios posteriores al diseño serán ajustes menores. Consecuencias: entra la **16b3**, que lleva los colores, el marco y la semana que ya existe al estilo del V4 sin cambiar lo que hace la app; la 16c pasa a esperarla, para que lo nuevo nazca con ese estilo, y se divide: la **16c** hace los filtros, la lista lateral y la ficha de la clase, y la **16c2**, el panel de diagnóstico y las salas del bloque. La 16d, la 16e, la 16g y la 16h suman lo que el V4 muestra de sus pantallas. La 16h puede ir en paralelo con la 16b3, que no cambia los nombres de las clases de estilo compartidas. El backend no cambia. El mockup dejó seis preguntas (MOCKUP 1 a 6, más abajo).

## Fichas

### RC2 · Movimientos con las reglas confirmadas — Hecha (2026-12-16)
- **Estado:** completa y revisada (2026-12-16; 5 hallazgos, ver «Revisión» del SPEC). SPEC en specs/movimientos-confirmados; detalle en `PROGRESO.md`.
- **Qué dejó:** el modo `"v07"` completo en el motor (`validar_mover`, `validar_simulacion`, `mover_juntas`, `mover_clase`, `simular_destino` con `clases=` y `sugerencias_detalladas`) y la API pidiéndolo en `POST …/sugerencias` y `POST …/simular`, que suma `bloqueado`, `motivo` y `salasDestino`. El modo antiguo sigue por defecto.
- **Decidió [PROP]:** la excepción guarda regla, bloque, texto, quién, cuándo y motivo (opcional), y solo levanta la clave protegida; simular un destino bloqueado se permite; cambiar de sala en el mismo bloque y eliminar tocan solo la clase elegida; `/analisis` conserva el orden antiguo.
- **Preguntas que dejó:** 4 para Ignacio, menores y con propuesta, y 2 para el equipo, de la revisión (abajo).

### RC4 · Reservas como bloqueo de sala
- **Tipo:** Regla confirmada (V-21). **Módulos:** `diagnosticos/fuera.py`, `exportar/`, `cambios/`.
- **Alcance:** el modo `"v21"` ya bloquea con todo texto que empieza por «RESERV». Falta: que el bloqueo salga como «Reservada» en la ocupación de salas exportada y que se pueda borrar en lote: `cambios.eliminar_varios(trabajo, grupos, marcados)` (11b) recibe los grupos ya calculados, así que basta con pasarle los bloqueos agrupados como `fuera_de_planilla` (cambio `eliminarVarios` con su deshacer), calculados con la grilla del mismo trabajo (revisión 11b, H3).
- **Desde la RC2 (2026-12-16):** una celda reservada no está vacía, así que nadie puede mover una clase a esa sala, tampoco la segunda sala de un laboratorio; al borrarla, la sala queda libre. `cambios/mover.py` no necesita cambios para esto.
- **Lee antes:** HANDOFF R-DIA-07 y B-05; specs/diagnosticos-exportar (preguntas 1 y 2); specs/otras-ediciones (`eliminar_varios`).
- **Ojo (RC1b):** el motor ya lee el modo de normalización del catálogo (`normalizacion_de(catalogo)`) o de la configuración (`normalizacion_de_config(config)`); `columna_replica` y `validar_origen` lo reciben como `normalizacion=`. Todo llamado nuevo a `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` o `normalizar_curso` pasa por `Normalizacion` o lleva el modo: `tests/test_llamados_con_modo.py` falla si no.
- **Cierre:** casos a mano; el modo antiguo sin cambios.

### RC1 · Normalización corregida
- **Estado:** Hecha (2026-12-14). SPEC: specs/normalizacion-corregida. Modo `"v09"` en `normalizacion.py`; el antiguo sigue por defecto. Quedan las preguntas I1 a I5 (Ignacio) de ese SPEC; E1 y E2 las respondió el equipo el 2026-12-15 (E1 es la Sesión RC1b, hecha el 2026-12-14). Revisión independiente hecha el 2026-12-14 (H1 a H7 en el SPEC).
- **Tipo:** Regla confirmada (V-09). **Módulo:** `catalogo/normalizacion.py`.
- **Alcance:** modo corregido de la normalización. B-01: `FIN100-14` es una asignatura y su paralelo se escribe `FIN100-14-01`; `FIN100-1401` es un error de datos (el motor lo marca; la importación salta esa clase y avisa). B-02: `IER010-100` es la asignatura `IER010`, paralelo 100. B-03: `MAT1002-X` es el paralelo 01 y conserva la marca de servicio.
- **Decide el SPEC:** los tres puntos [PROP] anotados en specs/catalogo-normalizacion («Decisión de Ignacio del 2026-12-14»). La pregunta del equipo sobre el modo antiguo la respondió el equipo el 2026-12-14 (HANDOFF §13, V-09).
- **Lee antes:** HANDOFF R-NOR-01 a 03, B-01 a B-03 y V-09; specs/catalogo-normalizacion.
- **Cierre:** casos a mano; G-03 y runTestsPF sin cambios en el modo antiguo. Al cerrar, actualizar «Trampas conocidas» de `CLAUDE.md`.

### RC1b · Modo corregido en todo el motor
- **Estado:** Hecha (2026-12-14). SPEC: specs/modo-corregido-motor. El modo viaja en la configuración del escenario (`modoNormalizacion`, `siglasConGuion`; ausentes = antiguo) y el catálogo registra con qué se armó (`catalogo["normalizacion"]`, con el conjunto `servicio`); las celdas `FIN100-1401` de la grilla van a `catalogo["invalidas"]` y las de la matrícula, a `fotografia.siglas_invalidas`. La huella de vigencia suma el modo. Preguntas nuevas: I6 (Ignacio), E3 y E4 (equipo). Revisión independiente hecha el 2026-12-14 (H1 a H6 en el SPEC): sin fallas de paridad ni de coherencia; pregunta nueva E5; los cambios de código de H1, H2 y H5 (tres pruebas que faltaban, el detector de llamados sin modo ampliado, un parámetro sin efecto quitado) ya están aplicados.
- **Tipo:** Regla confirmada (V-09; decisión del equipo sobre E1, 2026-12-15). **Módulos:** `catalogo/construccion.py`, `fotografia/`, `diagnosticos/`, `movimientos/`, `resumen/`, `exportar/`, `cambios/`, `recursos.py` y `vigencia.py`.
- **Alcance:** que el modo `"v09"` de la RC1 llegue de punta a punta. Pasar el modo, el conjunto `servicio` y la lista `siglas_con_guion` a `construir_catalogo` y a los 39 llamados de `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` y `normalizar_curso` fuera de `normalizacion.py` (la lista, archivo por archivo, está en la pregunta E1 de specs/normalizacion-corregida). Los que comparan un id leído de la grilla con un id guardado usan todos el mismo modo. Sumar el modo a la huella de vigencia (`huella_config_foto`). El modo antiguo sigue por defecto en cada función (A10).
- **No incluye:** cambiar lo que hace el modo `"v09"` (eso fue la RC1), las preguntas I1 a I5 (esperan a Ignacio) ni nada de `backend/app/`.
- **Decide el SPEC:** cómo viaja el modo (un parámetro en cada función o un dato del catálogo que las demás leen); quién captura `ParaleloInvalido` cuando lo lanza `normalizar_curso` con un token de la matrícula en `fotografia/asignacion.py` (la predicción o la fotografía) y cómo se informa (V-03: nada se ignora en silencio).
- **Lee antes:** specs/normalizacion-corregida (regla 1, pregunta E1 y hallazgo H1 de la revisión); HANDOFF R-NOR-01 a 03, B-01 a B-03 y V-09; ARQUITECTURA A10; «Trampas conocidas» de `CLAUDE.md`.
- **Cierre:** casos a mano de punta a punta sobre una grilla inventada con `FIN100-14-01`, `IER010-100` y `MAT1002-X`: catálogo, fotografía, diagnósticos, movimientos y exportar dan en `"v09"` los mismos ids y asignaturas. Una prueba que falle si queda un llamado a las cuatro funciones sin modo fuera de `normalizacion.py`. Todas las pruebas de paridad y `tools/paridad/esperados/` sin cambios. Al cerrar, actualizar «Trampas conocidas» de `CLAUDE.md`.

### 13a · Importación del XLSX
- **Estado:** hecha (2026-12-15). SPEC en specs/importacion; detalle en `PROGRESO.md`. `importar_xlsx` (`backend/app/importacion/`) lee la planilla por encabezado, en modo `"v09"`, con la regla mixta de V-03, y devuelve el informe y las matrices limpias (`datos`); `POST /importar` devuelve solo el informe y un resumen. Preguntas que dejó: 1 a 4 para Ignacio y P1, P2 para el equipo (abajo). **Revisión independiente (2026-12-15):** 11 hallazgos (SPEC, «Revisión»). Corregidos con prueba: H1, límites contra XLSX maliciosos (dimensión declarada enorme, filas de millones de celdas, XML descomprimido enorme, DTD), revisados antes de abrir el archivo; H2, textos que Python lee como número y JS no (`nan`, `inf`, `1_000`) y números no finitos; H3, la regla de la hoja de asignaturas como en JS. Quedan como preguntas R1 a R5 (abajo) y H4 para el Despliegue.

### 13b · Escenario: importar, predicción, fotografía y persistencia — Hecha (2026-12-15)
- **Estado:** primera parte de la antigua «Escenario y consultas». SPEC en specs/escenario; detalle en `PROGRESO.md`. Revisada el 2026-12-15: 10 hallazgos, ninguno alto; H1 a H5 corregidos. Quedan abiertos H6 (pruebas), H7 (archivo con estructura dañada), H8 (tiempos con muchas réplicas), H9 (rutas especiales de Windows) y H10 (pregunta al equipo): specs/escenario, «Revisión».
- **Qué dejó:** `backend/app/escenarios/` y las rutas `POST /escenarios/importar`, `GET /escenarios/{id}`, `PATCH …/configuracion`, `GET` y `POST …/prediccion`, `GET …/fotografia`. Un JSON por escenario en `ESCENARIOS_DIR`, con versión. La fotografía guarda su `origen` (las tres huellas).
- **Preguntas que dejó al equipo:** quedan 3 de specs/escenario: P1 (se sigue con los supuestos), cuánto se conservan los archivos y si se oculta `texto` en los avisos de ALUMNOS. Respondidas el 2026-12-15: R4 (implementada en la importación), R5 y el formato del informe (implementadas), E5 (cumplida) y PF_Io (a la 13b2).

### 13b2 · Vigencia, diagnósticos y sugerencias — Hecha (2026-12-15)
- **Estado:** completa. SPEC en specs/escenario-consultas; detalle y tiempos en `PROGRESO.md`. Revisada el 2026-12-15: 7 hallazgos, ninguno alto; H1, H2, H5, H6 y H7 corregidos. Quedan abiertos H3 (bloque en dos filas) y H4 (tiempos): specs/escenario-consultas, «Revisión».
- **Qué dejó:** `GET …/vigencia`, `…/diagnosticos` (y `/combinaciones`, `/malla`, `/reparto`), `…/salas-libres`; `POST …/choques`, `…/sugerencias`, `…/analisis`, `…/simular`; y campos nuevos en `GET /escenarios/{id}`. En el motor, 5 funciones puras de PF_Io con paridad.
- **Preguntas que dejó al equipo:** la 1 (avisar que un laboratorio en dos salas da distinto en las dos formas) ya no hace falta desde la RC2. La revisión agregó 4 (specs/escenario-consultas, preguntas 2 a 5).
- Lo que sigue es la ficha con que se hizo.
- **Tipo:** API. **Módulo:** `backend/app/escenarios/`, sobre el `Escenario` de la 13b. El código ya portado de `backend/motor/` no cambia; las funciones puras de PF_Io (abajo) se agregan ahí con su paridad.
- **Alcance:**
  - **Vigencia:** `vigencia.revisar_fotografia` con el `origen` guardado (`pred`, `paralelos`, `config`). Espera la meta como `{marca, meta, sello}`: hay que armar `marca` (por ejemplo, la fecha) y pasar `origen` como `meta`. Hoy la API regenera sola y la fotografía siempre está al día; empieza a importar con las ediciones de la 13c.
  - **Diagnósticos:** `GET /escenarios/{id}/diagnosticos`, las secciones R-DIA de `motor.diagnosticos`.
  - **Sugerencias y análisis:** `POST …/sugerencias` (`{paralelo, bloqueDesde, reubicar}`) y `POST …/simular` (A8, las dos formas). Ids de bloque desde HTTP: enteros validados en 0…34 antes del motor (también −1). `nombres_sala` sale de la grilla cargada (`cambios.nombres_salas`; H5 de la revisión 11).
  - **Recursos:** la lista de profesores (`recursos.lista_profesores`), que la 13b no entrega.
  - **Pedidos de la 16b** (specs/interfaz-semana, «Pedidos a la 13b2»): (1) el número real del paralelo en `fotografia.resumen.peores[].paralelos[].numero` (`IER010-100` → «100»; decidido por el equipo, sin cambiar el motor); (2) **nombre, semestre, carreras y tipo de cada asignatura en `GET /escenarios/{id}`: los espera la 16c**; (3) la sala real de cada réplica; (4) los bloques protegidos y las clases que piden A3, que deben verse «A3★» en vez de su sala (hoy `entradas[].sala` trae «A3*»); (5) los choques por bloque, entre las clases visibles y de malla; (6) `salas[].nombre` con las salas repetidas numeradas («PISCIS 1»), con `cambios.nombres_salas`; (7) el texto original de la celda en `catalogo.entradas`, como en `excluidas`.
- **Funciones de PF_Io:** `pfVistaPrevia`, `pfListaProfesores`, `pfAnalizarCelda_` y lo que falta de `pfContextoDesdeHorario_` (vigencia y `avisosForma` con `catalogo.validar_columnas`). Asignadas por el equipo el 2026-12-15 (specs/escenario, pregunta 3): `pfNotaExcluida_`, `pfDemandaSinParalelo_`, `pfArmarAnalisis_` y `pfUbicarParalelo_`; de `pfTextoFiltroAsignaturas_`, los datos y no el texto. Usa la skill `portar-funcion`.
- **Desde la 13b:** usa `Escenario.contexto` (trae `estado`, `replicas`, `bloquesFoto`, `busquedaLocal` y `recursos`), `Escenario.catalogo` y `Escenario.config_motor`, ya en `"v09"`; nadie debe modificar sus dicts. Los cálculos que no guardan nada no usan el candado. Errores con `ErrorEscenario`. Sin fotografía, `contexto` es `None`: decide qué responde cada ruta.
- **Necesita antes:** nada pendiente.
- **Lee antes:** HANDOFF §4.4, §4.6, §4.9 y §9.2; specs/escenario; specs/vigencia-recursos, movimientos y diagnosticos-exportar (Datos e interfaces).
- **Cierre:** pruebas de la API sobre el escenario B: las cifras son las de G-09 a G-12, y una prueba de cada motivo de vigencia.

### 13c · Edición, guardar y exportar
- **Tipo:** API. **Módulo:** `backend/app/`.
- **Alcance:** endpoints de cambios y deshacer (`cambios.aplicar_cambio`, `deshacer`): mover y agregar (Sesión 11) y las otras ediciones de la 11b (`cambiar_tipo`, `alternar_a3`, `eliminar_clase`, `eliminar_fuera`, `intercambiar_salas`, `cambiar_sala` con las opciones de `salas_mismo_bloque`, `invertir_profesores`, ofrecido solo si `se_puede_invertir`; los grupos de `eliminar_varios` se calculan con la grilla del mismo trabajo, nunca guardados de antes: revisión 11b, H3). La API valida que el tipo sea uno de los 4 y pasa `nombres_sala` de la grilla cargada; tras cada edición rearma con `contexto_de_trabajo`. Si se ofrecen los bucles «Aplicar los n cambios» de distribución y salas propias, van aquí (specs/otras-ediciones, pregunta 3). Regenerar (reemplaza a `pfRegenerarFotografia`; crea la entrada de deshacer `regeneracion`). Guardar (R-GUA-02…05: `pfGuardarCambiosApp`, `pfGuardarTodoApp`, control de versión en lugar del lock y la huella; `cambios.celdas_cambiadas` y `marcas_a3_cambiadas`). Archivos de exportar (XLSX o CSV) con las filas de `motor.exportar`; el `directorio` y la selección llegan como parámetros; marcar PROF como `mostrarTabla` (H6 de la revisión 12). Componente F (`copiarCursosAProfes.gs`, revisar destino). Avisos de la revisión 11: tras deshacer una regeneración, la configuración sigue a `trabajo["busquedaLocal"]`; la caché de «antes» se invalida con cada cambio de la grilla.
- **Desde la 13b (2026-12-15):** cada cambio va dentro de `Almacen.cambio(id, version)`, que da el 409 y el candado, y termina en `Almacen.guardar`, que escribe el JSON y sube a memoria. `Escenario.trabajo` hoy arma el trabajo sin `pendientes` ni `pila` y toma la grilla de `datos["horarios"]`: hay que guardar la grilla editada, `pendientes` y `pila` (sube `FORMATO` o acepta los archivos viejos) y calcular `estado` con los bloques de la grilla editada, no con `bloquesFoto`. `PATCH …/configuracion` y `POST …/prediccion` regeneran la fotografía: decide qué pasa con los cambios pendientes. Las ediciones pueden dejar celdas inválidas: `avisos` ya las muestra.
- **Desde la 13b2 (2026-12-15):** `Escenario.vigencia` ya compara la fotografía con la grilla y `cambiosDesdeFoto` cuenta los bloques movidos; mover no pide regenerar (R-VIG-02), pero agregar o quitar un paralelo sí, y entonces las sugerencias, el análisis y la simulación dan 409: decide si la edición regenera sola. `trabajo`, `contexto`, `recursos`, `catalogo`, `vistas.py`, `consultas.py` y `diagnosticos.py` leen la grilla de `datos["horarios"]`: todos tienen que pasar a la editada, salvo los nombres de sala, que salen de la cargada (`vistas.nombres_visibles`). `consultas._movimiento` ya valida un movimiento y elige la sala, pero deja pasar un destino bloqueado (es para simular): para aplicar, ver la RC2 abajo. La fotografía guarda `generada` (su fecha). **Ojo (revisión 13b2, H3):** si un bloque está en dos filas de la grilla, `fila_de_bloque` mira solo la primera y una sala ocupada en la segunda sale libre: al aplicar quedarían dos clases en la misma sala. Espera la respuesta del equipo (specs/escenario-consultas, pregunta 2).
- **Desde la RC2 (2026-12-16, specs/movimientos-confirmados):**
  - Aplica con `cambios.mover_clase(..., modo="v07", excepcion=…)`, nunca en modo antiguo: valida por su cuenta, mueve juntas las salas de un laboratorio en un solo Cambio y lanza `MovimientoBloqueado`, que la API traduce a un 422 con su `codigo` (`ocupado`, `clave_protegida`, `sin_sala_libre` o, si es `None`, `movimiento_invalido`). No uses `validar_simulacion` para aplicar.
  - La excepción es `{autorizadoPor, fecha, motivo?}`. Del cuerpo del pedido solo llegan la confirmación y el motivo [PROP]: quién y cuándo los pone el servidor. **Hasta que exista la 13d no hay a quién atribuirla: no la aceptes**, y la clave protegida simplemente bloquea.
  - `Cambio.excepcion` no puede perderse al guardar, aunque se vacíen los `pendientes`: es el registro que pidió Ignacio. Deshacer el cambio sí la quita.
  - Un cambio de sala en el mismo bloque va por `aplicar_cambio_sala` (solo la clase elegida), no por `mover_clase`.
  - Agregar una clase no revisa conflictos todavía (specs/movimientos-confirmados, pregunta 4).
  - **Ojo (revisión RC2):** llama a `exigir_paralelo` antes de `mover_clase`, como `/simular`: el motor mueve una clase excluida de la simulación sin aplicar V-24 ni el bloqueo por profesor (H4; pregunta 6, por confirmar). Exige la sala: sin destino o sin sala, `mover_clase` devuelve el mismo trabajo sin error. `autorizadoPor`, `fecha` y `motivo` son textos; el motor no revisa que la fecha sea válida.
- **Pedidos de la 16c (2026-12-16)** (specs/interfaz-lista-detalle, «Pedidos a la 13c»): (1) `salas[].genesis` (hoy solo en `GET …/salas-libres`, para las libres de un bloque); (2) el tipo de cada profesor, planta o agregado; (3) los bloques donde un profesor no puede; (4) una opción de `POST …/analisis` para no calcular los destinos: el detalle no los usa y son casi todo el tiempo (0,45 s con ellos y 0,02 s sin ellos, con 1800 alumnos simulados; recorrer varias clases los encola). Los tres primeros son campos nuevos de `GET /escenarios/{id}`.
- **Necesita antes (equipo):** SPEC cambios 1 (dónde va la disponibilidad aceptada) y SPEC escenario-consultas 2 (bloque en dos filas).
- **Lee antes:** HANDOFF §4.7, §4.10, §4.11 y §9.2; specs/cambios, otras-ediciones y diagnosticos-exportar.
- **Cierre:** pruebas de la API: una cadena de cambios, deshacer, guardar y exportar sobre el escenario B.

### 13d · Ingreso y roles
- **Tipo:** API. **Módulo:** `backend/app/`.
- **Alcance:** ingreso con el correo institucional y rol de coordinación con acceso completo (A7). La excepción de la clave protegida (RC2) solo la confirma ese rol.
- **Desde la RC2 (2026-12-16):** el motor no comprueba roles: recibe `excepcion` como un dato y la registra. La API comprueba el rol **antes** de pasarla a `mover_clase`; sin él, responde un error y no mueve nada. `autorizadoPor` sale de la sesión iniciada, nunca del pedido. Decide qué identificador se guarda (el correo es un dato personal: queda en el archivo del escenario, en el servidor) y si todos los usuarios ven quién autorizó. Que «el administrador» sea el rol de coordinación es una lectura del equipo [PROP]. Si la 13c ya está hecha, aquí se habilita la excepción en su ruta.
- **Desde la 13b:** todas las rutas están en `escenarios/rutas.py › instalar`; hoy basta conocer el id para leer o cambiar un escenario.
- **Necesita antes:** saber si el servidor permite el inicio de sesión institucional (los datos del servidor los tiene el equipo, fuera del repositorio).
- **Lee antes:** HANDOFF §2.4 y V-15; ARQUITECTURA A7.
- **Cierre:** pruebas de la API con usuarios inventados: sin rol no se edita.

### 14a · Predicción: paridad y núcleo — Hecha (2026-12-14)
- Portado a `backend/motor/prediccion/` con G-13…G-17 sobre `fixtures/prediccion-a/` y un diferencial en vivo con Node. Detalle en `PROGRESO.md` y en specs/prediccion/SPEC.md.
- V-20: el código confirma que el sufijo de `OPT_4CR_n` es un índice desde 0 y que nada limita a `_2` (con 4 optativos existe `_3`, que entra si le caben los créditos). Va como pregunta para Ignacio (V-20 abajo; SPEC, pregunta 1).
- Revisión independiente (2026-12-14, rama `revision-sesion-14a`): un hallazgo de paridad corregido (`NaN || 0` del ruido con un `RUIDO_PROB` no numérico) y uno documentado (parámetros guardados como lista u objeto). La explicación de V-20 es correcta, con tres precisiones. Detalle en SPEC prediccion, «Revisión».

### 14b · Predicción: optativos, réplicas y salida — Hecha (2026-12-14)
- `prediccion/salida.py` (`generar_prediccion`, `matriz_prediccion`), `textos.py` (resumen e incompatibles, letra por letra) y `validar_parametros`. G-18…G-21 sobre `fixtures/prediccion-a/` con `grilla.json`: `ejecutarPrediccion_` completo y la fotografía antigua sobre su A:B, con igualdad exacta. Detalle en `PROGRESO.md` y en specs/prediccion-salida/SPEC.md.
- Los alumnos se leen en cada corrida; los parámetros se validan con `validar_parametros` (avisos de la revisión 14a).
- V-20: los `OPT_4CR_n` salen en A:B (sufijo índice, sin cambios), no en la matriz y la fotografía los descarta. Va como pregunta para Ignacio (V-20, punto 4).
- Revisión independiente hecha (2026-12-15, rama `revision-sesion-14b`). H1, corregido: sin alumnos simulados el original falla en Sheets y ahora `generar_prediccion` lanza `ValueError` (la hoja falsa lanza como Sheets con rangos vacíos). H2: la diferencia [PROP] de `validar_parametros` es solo con listas. V-20 confirmado, con dos precisiones. 11 pruebas nuevas, 7 de ellas en vivo con Node. Preguntas 4 y 5 del SPEC para el equipo (13b). Lista para el PR.

### RC3 · Ventanas corregidas
- **Tipo:** Regla confirmada (V-23). **Módulo:** `metricas/`.
- **Alcance:** validar que la ventana ideal sea al menos 1. Las clases en el mismo bloque cuentan como choque y no como ventana (el traslape deja de sumar 7).
- **Decide el SPEC:** cómo llega el modo corregido a la mejora local de la fotografía, al resumen y a la FO, que usan las ventanas.
- **Lee antes:** HANDOFF R-MET-01, 02 y 06, B-06 y V-23; specs/metricas (preguntas 1 y 2).
- **Cierre:** casos a mano; G-02 y G-08 sin cambios.

### RC5 · Profesor por actividad
- **Tipo:** Regla confirmada (V-10). **Módulo:** `recursos.py` (o un módulo nuevo: `recursos.py` ya tiene 386 líneas tras la RC1b).
- **Alcance:** `profesores_por_actividad`: la regla antigua «A, B» da un valor deducido y corregible; una tabla (la de la hoja «ProfesoresPorActividad») manda si viene. Corregir el profesor de una actividad como Cambio con deshacer. Lista de casos dudosos para el informe de importación.
- **Lee antes:** HANDOFF R-PRO-02 y V-10; specs/vigencia-recursos, punto 2.
- **Ojo (RC1b):** `paralelos_con_taller` recibe el modo como `normalizacion=` (`construir_recursos` lo lee del catálogo con `normalizacion_de`); `profesor_del_paralelo` no lo necesita (revisión RC1b, H5). Lo nuevo de la RC5 que compare ids de paralelo usa el mismo modo. `tests/test_llamados_con_modo.py` falla si queda un llamado a las cuatro funciones sin modo o uno a una función con `normalizacion=` sin ese argumento.
- **Cierre:** casos a mano; `construir_recursos` sin la tabla sigue igual a Node.

### RC6 · Carga del profesor
- **Tipo:** Regla confirmada (V-19). **Módulo:** `backend/motor/carga.py` (nuevo).
- **Alcance:** horas por profesor: bloques de sus actividades por las horas de un bloque (parámetro configurable). Una actividad compartida suma completa a cada profesor. Jerarquizados y asociados igual. Sin actividades fuera de la grilla.
- **Decide el SPEC:** los dos detalles [PROP] de R-PRO-07 (ayudantías y réplicas; laboratorio dividido).
- **Lee antes:** HANDOFF R-PRO-07 y V-19; specs/vigencia-recursos, punto 3.
- **Cierre:** casos a mano. Un integrante compara con la fórmula de la planilla real fuera del repositorio y anota solo «coincide» o «difiere en…».

### Rendimiento · Verificación de destinos más rápida
- **Tipo:** Operación. **Módulo:** `fotografia/asignacion.py` o `backend/app/`.
- **Alcance:** «Verificar todos» tarda unos 18 s en Python con 2 000 alumnos. Optimizar `asignar_alumno` (el 84 % del tiempo al reubicar) o repartir la verificación de destinos en paralelo, sin cambiar ningún resultado.
- **Necesita antes (equipo):** D2/V-13. Ignacio sugiere mantener todo en Python y optimizar.
- **Cierre:** todas las pruebas de paridad sin cambios y la medición antes y después en PROGRESO.

### 16a a 16i · Interfaz (con la 16b2, la 16b3 y la 16c2)
- **Tipo:** Interfaz. **Módulo:** `frontend/`. Una pantalla por sesión; toda la lógica de cálculo queda en el backend. Desde el 2026-12-16 el frontend se organiza según ARQUITECTURA A12 y se ve y se usa como el mockup V4, `docs/mockup/index.html` (ARQUITECTURA A13; las dos son decisiones del equipo). **Del mockup se toma el diseño, no el código ni los cálculos:** su JavaScript es una simplificación con datos inventados; las cifras, los choques, las sugerencias y la verificación se piden a la API. Si el V4 muestra algo que la API no entrega, se anota como pedido en el SPEC; no se calcula en el navegador. Las rutas de archivo que citan estas fichas son las de antes de la 16b2, que las actualiza al cerrar.
- **16a:** hecha (specs/interfaz-importar). Dejó el proyecto de Angular 22 en `frontend/`, el trabajo `frontend` del CI y la pantalla `/importar` con el informe. Las sesiones siguientes reutilizan: `API_URL` (`src/app/api-url.ts`, dirección por entorno), la paleta y la letra de `src/styles.css`, el idioma `es-CL` (coma decimal) y los tipos de `src/app/importar/informe.ts`. Pedidos a la 13b y a Despliegue en el SPEC: `escenarioId`, CORS o mismo origen, el límite del proxy y `texto` vacío en lo que falta. De su revisión, para las pantallas que siguen: un botón que espera usa `aria-disabled` (con `disabled` se pierde el foco del teclado) y el mensaje completo va dentro de `role="status"`.
- **16b:** hecha y revisada (specs/interfaz-semana, «Revisión»: 10 hallazgos, ninguno alto; 3 son pedidos a la 13b2 y uno queda abierto, `.gitattributes`). Dejó `/horario?escenario=<id>` con la semana y las cifras, y `/importar` guarda el escenario y ofrece «Ver la semana». Las sesiones siguientes reutilizan: `EscenarioService` (`leer`, `predecir`; los errores llegan como resultado, con el `mensaje` de la API) y los tipos de `src/app/escenario/`; `| cifra` (`fmt`, y `signo` con `| cifra: 'signo'`) y `tono` de `src/app/comun/`; `app-lista-avisos`; y las clases `.boton`, `.ayuda` y `.mal` de `src/styles.css`. El id del paralelo se muestra completo, tal como llega.
- **16b2 · Estructura del frontend:** (lista para empezar; va antes de la 16c y la 16h) ordena los archivos que ya existen según ARQUITECTURA A12 y `frontend/CLAUDE.md` («Organización»). **No cambia lo que hace la app ni cómo se ve**, y no crea nada nuevo: ni componentes, ni servicios de estado, ni carpetas vacías. SPEC en `specs/estructura-frontend/`. Dos partes, en commits separados para que la revisión las distinga:
  - **Parte 1, solo mover** (con `git mv`, para que el historial muestre un cambio de nombre):

    | Hoy | Queda |
    |---|---|
    | `comun/cifra.pipe.ts`, `comun/tono.ts` | `shared/pipes/`, `shared/utils/` |
    | `api-url.ts` | `shared/api-url.ts` |
    | `importar/lista-avisos.*` (lo usa también `horario/`) | `shared/components/lista-avisos/` |
    | `importar/informe.ts` | los tipos que usa `escenario/` (`Aviso`, `Informe` y los que estos necesiten) van a `escenario/interfaces/`; los que solo usa importar, a `importar/interfaces/` |
    | `escenario/escenario.ts`, `escenario.service.ts`, `falla.ts` | `escenario/interfaces/`, `escenario/services/`, `escenario/utils/` |
    | `importar/importar.*` | `importar/pages/importar-page/` (archivo `importar-page`, clase `ImportarPage`) |
    | `importar/informe-vista.*`, `importar.service.ts` | `importar/components/informe-vista/`, `importar/services/` |
    | `horario/horario.*` | `horario/pages/horario-page/` (archivo `horario-page`, clase `HorarioPage`) |
    | `horario/barra-cifras.*`, `horario/semana.*` | `horario/components/barra-cifras/`, `horario/components/semana/` |
    | `nombreBloque`, `nombreSala` y las constantes de días y bloques, hoy dentro de `semana.ts` | `horario/utils/bloques.ts` (`horario.ts` ya no importa funciones de un componente) |
    | plantilla y estilos dentro de `app.ts` | `app.html` y `app.css` |

    Las pruebas se mueven junto a lo que prueban y **no cambia ninguna comprobación**: solo las rutas de importación y los nombres de clase. Una prueba que cubre dos archivos (`comun.spec.ts`) se puede partir en dos sin tocar sus casos. Los selectores (`app-semana`…), las rutas (`/importar`, `/horario`) y los textos no cambian. Al terminar, ninguna funcionalidad importa de otra: solo de `shared/` y `escenario/`.
    **Cierre de la parte 1:** `npm test -- --watch=false` con la misma cantidad de pruebas que antes (98 al cierre de la 13b2; anotar la cifra real antes de empezar) y todas en verde; `npm run build` compila; la comprobación de `innerHTML` del CI sigue pasando; `git diff -M --stat` contra `main` muestra cambios de nombre y de rutas de importación, sin lógica nueva.
  - **Parte 2, el único cambio funcional: carga diferida.** Las dos rutas de `app.routes.ts` pasan de `component` a `loadComponent`. Va en su propio commit y con su propia verificación: las pruebas siguen en verde; `npm run build` muestra un archivo aparte por página (*lazy chunk*); y, con el backend levantado y `fixtures/importacion-a`, el recorrido completo funciona igual que antes: `/importar` → importar → «Ver la semana» → `/horario?escenario=<id>` (el id sigue llegando como `input`), recargar la página en `/horario`, el título de cada ruta, una dirección desconocida lleva a `/importar` y el foco queda donde quedaba. Si algo de esto falla y no se resuelve en la sesión, la parte 2 se deja fuera y se anota: la parte 1 no depende de ella.
  - **Al cerrar:** actualizar en `frontend/CLAUDE.md` las rutas de archivo de «Cómo está armado» y quitar las dos frases que dicen «antes de la Sesión 16b2»; actualizar las rutas que citan las fichas 16c a 16i de este archivo. Probar también en ancho de celular: tiene que verse idéntico.
  - **Fuera de alcance:** estilos y colores (son de la 16b3), componentes nuevos, el servicio de estado del horario (lo crea la 16c si lo necesita) y cualquier cambio en `backend/`.
- **16b3 · Estilo de referencia (mockup V4):** (espera la 16b2) lleva lo que ya existe al diseño del V4. **No cambia lo que hace la app:** mismas rutas, mismos datos, mismos textos y mismas pruebas. SPEC en `specs/estilo-referencia/`.
  - **Qué hace:** (1) los colores y medidas del `:root` del V4 pasan a las variables de `src/styles.css`, incluidos los tonos de texto «-t», que son los que cumplen contraste; la letra IBM Plex Sans ya está en el proyecto. (2) El marco: cabecera oscura con la marca y la navegación, **solo con las pantallas que existen** (Importar y Horario; cada sesión agrega la suya). (3) `/importar` con el aspecto del V4: zona de carga, cifras del informe y tablas. (4) `/horario`: la barra de cifras pasa a la franja única del V4 (escenario, réplicas y las cinco cifras, con lo que la página ya tiene), y la semana toma las tarjetas de clase del V4 (color de la asignatura con borde izquierdo), las marcas de bloque y el reparto del alto, para que los siete bloques se vean sin desplazarse en la vista compacta.
  - **Cómo se hace:** conserva los nombres de las clases compartidas (`.boton`, `.ayuda`, `.mal`) y cambia sus valores, para no chocar con la 16h si van en paralelo. Los estilos de cada componente siguen en su archivo (A12). El color de una asignatura sigue saliendo de `tono` (R-UI-04); el aclarado del V4 se hace con CSS.
  - **Cierre:** `npm test -- --watch=false` con la misma cantidad de pruebas, en verde, sin cambiar ninguna comprobación de contenido (si una prueba mira una clase de estilo que cambia de nombre, se anota); `npm run build`; el control de `innerHTML` del CI; y capturas de `/importar` y `/horario` con `fixtures/importacion-a` a 1440×900, 1366×768 y 390 px, comparadas con el V4 y adjuntas al PR. Contraste de texto de al menos 4,5.
  - **Fuera de alcance:** todo lo que el V4 muestra y la app aún no hace: filtros, paneles laterales, ficha de la clase, vistas compacta y detallada, «Ampliar» (16c); panel de diagnóstico (16c2); mover (16d); el estado de la fotografía en la franja (16d); selector de rol (13d). No se agregan botones que no hacen nada.
- **16c:** hecha y revisada (specs/interfaz-lista-detalle, «Revisión»: dos revisiones independientes, 7 y 10 hallazgos, ninguno alto; corregidos, salvo uno anotado en un pedido y diferencias declaradas). Dejó en `/horario` la lista lateral con sus filtros, los choques por bloque y el detalle de una clase, solo de lectura. Las sesiones siguientes reutilizan: `filtros.ts` (qué se ve), `app-lista-lateral`, `app-detalle-clase` (salidas `ir`, `cerrar` y `cambio`), `EscenarioService.choques` y `analizar`, la señal `elegida` de `Horario` y su aviso «El horario o su predicción cambiaron». La clase elegida y las demás de su paralelo quedan en la semana aunque no pasen los filtros. Con menos de 1280 px la lista va plegada arriba y el detalle es una hoja abajo. La lista plegada de celdas excluidas sigue bajo la semana, con sus dos motivos, hasta la 16f. Cuatro pedidos a la 13c, en su ficha.
- **16c2 · Panel de diagnóstico y salas del bloque:** (espera la 16c; no es requisito para mover una clase) el panel derecho del V4 cuando no hay nada elegido: los choques de todo el escenario ordenados por alumnos, cada uno con salto a su clase (ajusta el semestre y el día para que se vea), y «Otros controles» plegados: sala con sobrecupo (matrícula de la planilla, no se divide por R), profesor no disponible, clases en clave protegida y horas que faltan. Más «ver las salas del bloque» del modo Normal (R-UI-01): al elegir un bloque, qué clase ocupa cada sala, cuáles están libres y cuáles reservadas. Los datos salen de `GET …/diagnosticos`, `POST …/choques` y `GET …/salas-libres`; funcionan sin predicción salvo lo que depende de los alumnos. **Si la API no entrega la lista de choques de todo el escenario en la forma que el panel necesita, se anota como pedido en el SPEC; no se arma en el navegador.** La pantalla completa de diagnósticos sigue siendo la 16f; «Asignar» desde «Horas que faltan» es de la 16e.
- **16d:** (depende de la 13c; la 16c y la RC2 ya están hechas) mover una clase, como en el V4: cada destino de la semana con los alumnos con choque que quedarían (≈ estimado, ✓ verificado), los destinos sugeridos con los bloqueados al final y su motivo, la comparación antes y después, las dos formas de reasignar (A8) con los alumnos reubicados, la sala de destino, «Verificar todos», aplicar y deshacer. La capacidad se compara con la matrícula de la planilla y **avisa, no bloquea** (R-MOV-07; MOCKUP 3). El profesor no disponible pide aceptar; la clave protegida pide motivo y es solo de coordinación (V-07, según lo deje la RC2). La franja muestra el estado de la fotografía (`GET …/vigencia`): mover no la desactualiza (R-VIG-02); si está desactualizada (también cuando llega un 409 `fotografia_desactualizada`), se avisa con el motivo y se ofrece regenerar. Un 409 de versión (A11) se muestra como «otra persona cambió este escenario» y no pisa nada. Arrastrar y soltar y rehacer no entran (MOCKUP 6). La API ya tiene `POST …/sugerencias` (hasta 34 destinos, con `bloqueado` y `motivo`, y los bloqueados al final: muéstralos deshabilitados con su motivo; `conflictosDetallados` trae todos, y el `codigo` `clave_protegida` es el único que admite excepción, solo del rol de coordinación), `GET …/salas-libres` y `POST …/simular` (`forma`: «repartir» o «afectados»; sus resúmenes, `delta` y `reubicados` **ya vienen divididos por R**; las sugerencias, no: tabla «Unidades» de specs/escenario-consultas). `simular` acepta un destino bloqueado y lo dice con `bloqueado` y `motivo`: sirve para ver el efecto antes de autorizar. `salasDestino` dice a qué sala va cada clase: un laboratorio en dos salas mueve las dos, y si no hay sala para ambas da 422 `sin_sala_libre`. Si se usa `profesorSupuesto`, un destino puede salir bloqueado en `/sugerencias` y no en `/simular` (specs/movimientos-confirmados, pregunta 5). No uses las sugerencias de `/analisis`: van en el orden antiguo y sin `bloqueado`. Un 409 `fotografia_desactualizada` trae el motivo. Simular y pedir sugerencias tardan cerca de 1 s con 1800 alumnos simulados y 11 a 12 s con 25 740: la pantalla debe mostrar que trabaja. **Desde la 16c:** se parte del detalle de la clase elegida (`app-detalle-clase`), que ya trae sus bloques, choques y reparto; los destinos van ahí y en la semana, con un modo mover de `app-semana`. `POST …/analisis` ya calcula `sugerencias` y el detalle no las usa: decide si se aprovechan o si se piden aparte (pedido 4 a la 13c). La advertencia de un paralelo sin profesor dice «Elige quién lo dicta para revisarlo»: esa opción falta y va aquí. Al aplicar un cambio sube la `version`: actualiza el escenario para que los choques y el detalle se pidan de nuevo y no salga «El horario o su predicción cambiaron».
- **16e:** otras ediciones y agregar clase. En el V4, agregar una clase es el modo Asignar: se llega desde «Horas que faltan» y usa la misma semana de destinos que mover.
- **16f:** (depende de la RC4; la 16c está hecha) diagnósticos, con las reservas. La API ya tiene `GET …/diagnosticos` (todas las secciones; `carreras` filtra la malla; las reservas, aparte en `fuera.reservas`) y `/combinaciones`, `/malla` y `/reparto`, que se piden al elegir algo. Funcionan sin predicción, salvo `/malla` y `/reparto`. `filtro.fuera` también trae las reservas. Las unidades de cada cifra están en specs/escenario-consultas («Unidades»): el sobrecupo es matrícula y no se divide. `/combinaciones` tarda menos de 0,5 s en casos corrientes, pero 13,6 s con 12 asignaturas de 4 paralelos sin ninguna combinación libre: la pantalla debe mostrar que trabaja. **Desde la 16c:** la semana ya muestra los pares del mismo semestre entre las clases visibles; faltan los de todo el horario; en el detalle, los de la clase con cuántos alumnos llevan ambas (`/diagnosticos/malla`); y la A3 pedida dos veces en un bloque, Génesis libres, «Alumnos con clase» y la combinación. `diagnosticos.fuera` reemplaza la lista «Celdas de la planilla que no están en la semana». Para ir de un diagnóstico a una clase usa `Horario.irA`, que marca su asignatura si no estaba a la vista.
- **16g:** guardar y exportar. El V4 muestra «N cambios sin guardar» y un botón Guardar, pero A11 dice autoguardado: qué significa «Guardar» lo decide el equipo antes (MOCKUP 5).
- **16h:** (espera la 16b2; la pantalla Predicción del V4 muestra el orden: parámetros, opciones avanzadas plegadas, avance y resultado. Es una funcionalidad nueva, `prediccion/`, con su página en `pages/` según ARQUITECTURA A12. Depende de la 13b, hecha: `GET` y `POST /escenarios/{id}/prediccion`; el texto ya viene sin el recordatorio de regenerar; con 25 740 alumnos simulados tardó unos 8 s en un PC, así que la pantalla debe mostrar que está trabajando) predicción y sus parámetros. Desde la 16b, `/horario` ya genera la predicción con los parámetros guardados (botón «Generar predicción», solo si no hay una) y avisa mientras trabaja: la 16h agrega el cambio de parámetros y generar de nuevo. Se llega desde `/horario` con el mismo `?escenario=<id>`; `EscenarioService.predecir` hoy envía solo `version` y hay que agregarle `parametros`. Es la ventana de `ParametrosPrediccion.gs` (los mismos campos y rangos; los errores vienen de `validar_parametros` vía la API), el texto del resumen tal cual y la matriz con sus totales G:K (`resumen` de `generar_prediccion`, con las etiquetas de fila y columna y su semestre). Sin cálculo en el navegador. Lee specs/prediccion-salida. El proyecto, `API_URL` y el formato `es-CL` ya existen (16a): es una ruta nueva. Los textos del resumen se muestran interpolados, con sus saltos de línea por CSS (`white-space: pre-wrap`), nunca con `innerHTML`.
- **16i:** (depende de la RC6; la 16c está hecha) profesor por actividad y tabla de carga. **Desde la 16c:** la pestaña Profesores ya lista a quienes tienen clases, con su sigla y su número de clases, y destaca sus clases en la semana. Faltan «Marcar planta» y «Marcar agregados» y los bloques donde no pueden, que esperan los pedidos 2 y 3 a la 13c. Si la actividad cambia quién dicta cada clase, `profesoresConClases` y `clasesVisibles` (`filtros.ts`) leen `entradas[].profesores`.
- **Lee antes:** `frontend/CLAUDE.md` (con su sección «Organización») y ARQUITECTURA «Organización del frontend (A12)»; `docs/mockup/README.md` y la pantalla del V4 que le toca a la sesión (se abre `docs/mockup/index.html` en el navegador; no hace falta leer su código); HANDOFF §4.12, §6 y §9.3; el manual App_de_horarios.pdf (fuera del repositorio).

### Despliegue
- **Tipo:** Operación. FastAPI en el servidor propio (A5). Los datos de acceso los tiene el equipo y no van al repositorio.
- **Desde la revisión de la 13a (H4):** el tope de 15 MB de `POST /importar` se mide cuando Starlette ya recibió y guardó el cuerpo entero. Poner el tope antes: en el proxy (por ejemplo, `client_max_body_size 16m`) o con un middleware que corte por `Content-Length` y por bytes leídos; y un tope de memoria y de tiempo por proceso.
- **Desde la 16a:** la interfaz llama a la API en `/api` (`frontend/src/environments/environment.ts`, provisional). En el mismo servidor, el proxy lleva `/api` a FastAPI sin el prefijo y sirve `index.html` en las rutas de Angular; en otro origen (GitHub Pages), cambiar esa dirección y permitir CORS en el backend, que hoy no lo hace.
- **Desde la 13b (2026-12-15):** definir `ESCENARIOS_DIR` con una carpeta fuera del código, que solo lea el usuario del servicio, y respaldarla: ahí están los datos reales. Correr **un solo proceso** (`uvicorn` sin `--workers`): la memoria y los candados no se comparten entre procesos. El tiempo de espera del proxy debe cubrir una predicción (unos 8 s medidos con 25 740 alumnos simulados; 132 s con 200 réplicas, el máximo: specs/escenario, H8). No abrirlo a internet sin ingreso (13d): hoy basta el id para ver un escenario. Decidir cuánto se conservan los archivos (specs/escenario, pregunta 7).
- **Necesita antes (equipo):** D5, dónde se publica la interfaz.

### 15 · Evaluación de la FO
- **Tipo:** Paridad. **Módulo:** `backend/motor/fo.py` (46 funciones de `evaluar_fo.gs`).
- **Estado:** en duda; el equipo decide si el componente E sigue en el alcance (V-12). Si entra: semilla fija 12345 [CONF Ignacio 2026-12-14] y, con alfa editable, portar el `pow` de fdlibm (SPEC metricas).

### Scraping de profesores
- Programa de la celda K1 (V-06). Espera el archivo de Ignacio. Entra en `legacy/` como referencia; sus datos son reales y no van al repositorio.

## Preguntas abiertas

Las respondidas el 2026-12-14 (V-03, V-04, V-07, V-09, V-10, V-12, V-18, V-19, V-21 y las de ventanas, laboratorio en dos salas y réplicas) están en HANDOFF §13 y en el SPEC que las hizo. Las que decidió el equipo el 2026-12-15 (V-02, E1, E2 y la parte de V-07 sobre los choques que ya vienen en la planilla) están en HANDOFF §13 y en specs/normalizacion-corregida. La de SPEC resumen 1 (número real del paralelo) la respondió el equipo el 2026-12-15 y está en HANDOFF §13 y en specs/resumen. Las ocho que respondió el equipo para la 13b (D3/V-14, SPEC fotografia 2 y 4, resumen 2 y prediccion-salida 2 a 5) están en HANDOFF §13, en specs/escenario y en el SPEC que las hizo.

### Para Ignacio

| Id | Pregunta | Afecta a |
|---|---|---|
| V-06 | Envío del script de K1 (dijo que lo manda en unos días) | Scraping |
| V-20 | (1) La 14a confirmó en el código que el sufijo de `OPT_4CR_n` es un **índice** (`_0` = primer optativo que falta; a quien le faltan 3 se le agregan `_0`, `_1` y `_2`) y que el máximo `_2` observado se debe a los datos y al tope de 23 créditos, no a un límite (con 4 optativos existe `_3`). ¿Es lo que esperaba? Si no, es un cambio de regla (modo aparte, A10). (2) ¿Dónde se configura la cantidad de optativos por carrera: el parámetro `N_OPTATIVOS` (uno para todas, 4) o una tabla por carrera? ¿De qué hoja sale `opt_faltantes`? (3) ¿Es intencional que los optativos de ICI_ e INF_ no pidan prerrequisito? (specs/prediccion, preguntas 1 a 3). (4) La 14b confirmó que los optativos aparecen en las asignaciones de cada alumno simulado, pero no en la matriz de demanda ni en la fotografía: no tienen paralelo, no ocupan horario ni cuentan para choques o ventanas, y un alumno al que solo le quedan optativos queda sin carga. ¿Es lo esperado, o deberían ocupar algo en la fotografía? (specs/prediccion-salida, pregunta 1) | 13b, 16h (si cambia: RC) |
| V-03 | (Menor) Confirmar que «su tabla» es la del informe de importación de HANDOFF §9.1. La 13a la siguió (specs/importacion, tabla §9.1 → informe) | 13b, 16a |
| SPEC importacion 1 a 4 | (Con propuesta, la 13a la siguió) (1) ¿Se acepta la actividad con tilde u otra forma («Cátedra»)? Hoy se salta la clase con aviso. (2) ¿De dónde salen la aprobación y los paralelos del semestre anterior (componente G)? Hoy, hoja `AprobacionAnterior` en el mismo XLSX. (3) G pedía confirmación antes de escribir en MALLAS: ¿basta con mostrar los cambios en el informe? (4) Un bloque escrito en dos filas: ¿se cargan las dos con aviso (hoy) o se salta la segunda? | 13b, 16a |
| V-19 | (Menor) ¿De acuerdo con que la carga no cuente ayudantías ni réplicas y que un laboratorio dividido cuente una vez? | RC6 |
| I1 a I5 (SPEC normalizacion-corregida) | (Menores, con propuesta; la 13a siguió las propuestas) ¿`-x` minúscula vale como `-X`? ¿`FIN100-14` sin paralelo y `FIN100-140` son errores de datos? ¿Un paralelo escrito una vez `MAT1002-X` y otra `MAT1002-01` es de servicio? ¿`ICI1241-` y `-123456` deberían ser errores con aviso (V-03)? ¿Espacios y minúsculas en `FIN100-14` (I5, de la revisión)? | 13b |
| I6 (SPEC modo-corregido-motor) | (Menor, con propuesta) En el modo corregido, el paralelo de servicio `MAT1002-01` (escrito `MAT1002-X`) se muestra como `MAT1002-1` en los diagnósticos y `MAT 1002-1` en la tabla de horarios. Se propone así, porque es el paralelo 01 | 13b, 16b |
| SPEC otras-ediciones 1 | Invertir cátedra ↔ taller: el botón exige cátedra y taller con profesores distintos, pero la función invierte cualquier lista de 2 o más nombres; con 3 («A, B, C» → «B, A, C») solo mueve los dos primeros. ¿Es lo correcto? | 13c, 16e |
| MOCKUP 1 | ¿Se necesita comparar dos escenarios lado a lado (por ejemplo, dos versiones del horario)? El mockup V3 lo proponía; el V4 solo compara contra la fotografía inicial, que es lo que hace la app actual (R-UI-03) | Sesión nueva, si se quiere |
| MOCKUP 2 | ¿Se necesita un historial permanente de cambios (quién movió qué y cuándo), además de la lista de cambios sin guardar y deshacer (R-GUA-01)? | 13c, 16g |
| MOCKUP 3 | Cuando ninguna sala libre alcanza para la matrícula, la app actual deja mover igual (R-MOV-07, observado). ¿Debe seguir siendo un aviso o tiene que bloquear? El V4 lo deja como aviso | RC2, 16d |
| SPEC otras-ediciones 2 | Pedir A3 no marca la réplica de la clase (cambiar el tipo y eliminar sí la tocan). ¿La réplica debería pedir A3 junto con su clase? | 16e |
| SPEC movimientos-confirmados 1 a 4 | (Menores, con propuesta; la RC2 siguió las tres primeras) (1) Al autorizar una clase en clave protegida, ¿el motivo es obligatorio? Propuesta: opcional. (2) Al eliminar un laboratorio en dos salas, ¿se eliminan las dos? Propuesta: solo la elegida. (3) Si lo que ocupa dos salas es una cátedra u otro tipo, ¿también se mueven juntas? Propuesta: sí. (4) Al agregar una clase, ¿también bloquean la clave protegida y el profesor con dos clases a la vez? Propuesta: sí; no está hecho | 13c, 16d, 16e |

### Para el equipo

| Id | Pregunta | Antes de |
|---|---|---|
| SPEC cambios 1 | La disponibilidad aceptada se escribe hoy en la columna donde la sigla ya aparece y, si no aparece, en «Disponibilidad». ¿Ese lugar, «Disponibilidad Agregados» por defecto, o una tabla aparte con `origen`? | 13c |
| D2 / V-13 | ¿La estimación de movimientos se duplica en TypeScript? Sugerencia de Ignacio (2026-12-14): mantener todo en Python y optimizar primero. Datos: una fotografía de 2 000 alumnos tarda 0,96 s en Python y 0,13 s en Node (Sesión 7); sugerencias de 35 destinos, 0,14 s sin reubicar y 1,24 s reubicando en Python, 0,011 s y 0,16 s en Node (Sesión 10); una verificación completa, 0,53 s en Python y 0,069 s en Node, y «Verificar todos» hace hasta 34 (Sesión 11). Por HTTP, con el escenario B y 200 réplicas (1800 alumnos): sugerencias, 0,78 s sin reubicar y 0,85 s reubicando; simular, 0,78 s repartiendo a todos y 0,11 s solo a los afectados (Sesión 13b2) | Rendimiento, 16d |
| MOCKUP 4 | En la semana, los choques se marcan entre las clases visibles, como en la app actual (R-UI-01): con un semestre elegido no se ve un choque con una clase de otro semestre. El V4 lo compensa con el panel de diagnóstico, que lista los de todo el escenario. ¿Basta, o la semana debe marcar también los choques con clases ocultas? | 16c |
| MOCKUP 5 | A11 dice autoguardado y el V4 muestra «cambios sin guardar» y un botón Guardar, como la app actual. ¿Cada cambio se guarda al aplicarlo (y «Guardar» desaparece o pasa a ser «exportar») o los cambios quedan pendientes hasta guardar? | 13c, 16g |
| MOCKUP 6 | Quedaron fuera del V4: arrastrar y soltar, rehacer, vistas favoritas y paneles de ancho ajustable (`docs/mockup/README.md`). ¿Alguno se quiere? Cada uno sería una sesión nueva después de la 16d; rehacer además necesita motor y API | Después de la 16d |
| D5 | ¿La interfaz va en el mismo servidor de FastAPI o en GitHub Pages? Ya se puede decidir: el equipo tiene los datos del servidor | Despliegue |
| V-12 | ¿El componente E (`fo.py`, 46 funciones) sigue en el alcance? | 15 |
| SPEC importacion P1 | Los encabezados reales de `Asignaturas⟨año⟩-⟨n⟩` no se vieron; la 13a supone `Clave`, `Tipo`, `Nombre`, `Semestre`, `Carreras`, `Audiencias`. Confirmarlos corriendo en local la prueba de la copia real (`IMPORTACION_COPIA_REAL`). El equipo indicó seguir con los supuestos (2026-12-15) | Primera carga real |
| SPEC importacion R1 a R3 | (Revisión de la 13a, con propuesta) R1: `"1,5"` en las horas de MALLAS pasa la validación pero el motor lo lee como 0, sin aviso; ¿advertencia? R2: un semestre que no es número salta la asignatura entera; ¿hay textos legítimos en la copia real («Optativo»)? R3: con varias columnas «Paralelos ⟨año⟩», ¿la de año mayor? | Despliegue |
| SPEC importacion P2 | ¿Sirven los límites de 15 MB y 2 000 000 de celdas para la planilla real? Desde la revisión (H1), también 256 MiB de XML descomprimido, 5 000 000 de elementos XML y 16 384 celdas por fila: confirmar que la copia local sigue cargándose | 16a, Despliegue |
| V-15 | ¿Se anota el nombre o el dominio del rol de coordinación? | 13d |
| E3 (SPEC modo-corregido-motor) | La fotografía informa las siglas mal escritas de la matrícula (`siglas_invalidas`). ¿Se validan además las de MALLAS al importar (13a) o en la predicción (14b)? Propuesta: en la 13a, con la regla de V-03. Desde la 13b, una sigla así de MALLAS sale en `avisos` del escenario al generar la predicción | Despliegue |
| E4 (SPEC modo-corregido-motor) | Lecturas del número de paralelo que no pasan por la normalización: `cambios/nuevo._numero_final` y `paralelos_sin_horario`, `diagnosticos/fuera.tipo_fuera`, `resumen/cifras._numero_paralelo` (SPEC resumen 1), `diagnosticos/reparto._numero`, el orden de `exportar/tablas.tabla_horarios` y `prediccion/incompatibles` (`-XX`). En `"v09"` se ven: `IER010-100` sale como paralelo «0» y se ordena antes que `IER010-01` (revisión RC1b, H3). ¿Se revisan en una sesión propia? La RC2 no las tocó: no estaban en su ficha. No cambian ids ni asignaturas | Por decidir |
| SPEC escenario 7 | Cada importación crea un archivo de escenario y nada los borra. ¿Cuánto se conservan y quién los borra? Propuesta: decidirlo con el respaldo de la carpeta | Despliegue |
| SPEC escenario 8 | (Revisión de la 13b, H10, con propuesta) Un dato en la columna equivocada de ALUMNOS, por ejemplo un RUT, sale en `texto` del aviso y se guarda con el escenario. ¿Se oculta? Propuesta: sí, la hoja y la celda bastan | Despliegue |
| SPEC escenario-consultas 2 a 5 | (2) Con un bloque en dos filas de la grilla, ¿se miran todas, se impide mover ahí o solo se avisa? (3) ¿Un tope de asignaturas o de tiempo a las combinaciones? (4) ¿Se permite simular hacia el mismo bloque (cambio de sala)? (5) ¿Y mover un curso de servicio, que no tiene sugerencias? | 13c (la 2), 16d, 16f |
| SPEC movimientos-confirmados 5 y 6 | (Revisión de la RC2, con propuesta) (5) Un profesor supuesto que ya hace clases en el destino, ¿bloquea o solo avisa? Hoy bloquea en `/sugerencias` y no en `/simular` ni al mover. Propuesta: bloquea en todas. (6) ¿Se puede mover una clase excluida de la simulación? Propuesta: no, como en `/simular` | 13c, 16d |
| SPEC otras-ediciones 3 | ¿La versión web ofrece «Aplicar los n cambios» de distribución y de salas propias (bucles de la interfaz, hasta 300 y 500)? | 13c |
