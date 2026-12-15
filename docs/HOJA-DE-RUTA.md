# HOJA DE RUTA

Plan de las sesiones que faltan y preguntas abiertas en un solo lugar. Lo hecho en cada sesión está en `PROGRESO.md`; las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13. Este archivo no las repite: si algo choca, mandan esas fuentes.

Actualizado: 2026-12-15, con las respuestas de Ignacio del 2026-12-14 (HANDOFF §13), las Sesiones 11b, RC1, RC1b, 14a, 14b, 13a y 16a, sus revisiones, y las decisiones del equipo del 2026-12-15 (V-02, E1, E2 y V-07). Estado del código (main con la RC1b, la 14b y la 13a): 1237 pruebas en verde y 1 que solo corre en local; 204 funciones del motor y la API con paridad; la importación del XLSX está hecha (`POST /importar`) y tiene su pantalla en Angular (`/importar`, 20 pruebas; revisada, todavía sin fusionar); el resto de la interfaz falta.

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
| 16a · Angular: esqueleto e importar | `frontend/` y el trabajo `frontend` del CI | Interfaz: `ng test` (200, 422 y 413) y de punta a punta con `fixtures/importacion-a`; revisada (H1 a H9 resueltos) |

El detalle de cada una (funciones, decisiones y hallazgos de las revisiones) está en `PROGRESO.md` y en su SPEC.

## Sesiones que faltan

El orden es una propuesta [PROP] que sigue las dependencias. Se ajusta al escribir el SPEC de cada sesión.

| Id | Sesión | Tipo | Carril | Depende de | Estado |
|---|---|---|---|---|---|
| RC2 | Movimientos con las reglas confirmadas | Regla confirmada | Edición | 11b | **Lista** |
| RC4 | Reservas como bloqueo de sala | Regla confirmada | Edición | 11b | **Lista** |
| RC1 | Normalización corregida | Regla confirmada | Datos | — | Hecha (2026-12-14) |
| RC1b | Modo corregido en todo el motor | Regla confirmada | Datos | RC1 | Hecha (2026-12-14) |
| 13a | Importación del XLSX | API | Datos | RC1 | Hecha (2026-12-15) |
| 13b | Escenario y consultas | API | Datos | 13a, 14b, RC1b | **Lista** |
| 13c | Edición, guardar y exportar | API | Datos | 13b, 11b | Espera 13b |
| 13d | Ingreso y roles | API | Datos | 13b | Espera 13b |
| 14a | Predicción: paridad y núcleo | Paridad | Predicción | — | Hecha (2026-12-14) |
| 14b | Predicción: optativos, réplicas y salida | Paridad | Predicción | 14a | Hecha (2026-12-14) |
| RC3 | Ventanas corregidas | Regla confirmada | Libre | — | **Lista** |
| RC5 | Profesor por actividad | Regla confirmada | Libre | — | **Lista** |
| RC6 | Carga del profesor | Regla confirmada | Libre | RC5 | Lista tras RC5 |
| Rendimiento | Verificación de destinos más rápida | Operación | Libre | — | Espera al equipo (D2) |
| 16a | Angular: esqueleto e importar | Interfaz | Interfaz | 13a | Hecha (2026-12-15) |
| 16b | Semana y barra de cifras | Interfaz | Interfaz | 16a, 13b | Espera 13b |
| 16c | Lista lateral y detalle | Interfaz | Interfaz | 16b | Espera 16b |
| 16d | Mover una clase | Interfaz | Interfaz | 16c, 13c, RC2 | Espera 13c |
| 16e | Otras ediciones y agregar clase | Interfaz | Interfaz | 16d | Espera 16d |
| 16f | Diagnósticos | Interfaz | Interfaz | 16c, RC4 | Espera 16c |
| 16g | Guardar y exportar | Interfaz | Interfaz | 16d | Espera 16d |
| 16h | Predicción y sus parámetros | Interfaz | Interfaz | 16a, 13b, 14b | Espera 13b |
| 16i | Profesores: actividad y carga | Interfaz | Interfaz | 16c, RC6 | Espera RC6 |
| Despliegue | FastAPI en el servidor | Operación | Operación | 13b | Espera 13b y D5 |
| 15 | Evaluación de la FO | Paridad | — | — | En duda (V-12, equipo) |
| Scraping | Horarios reales de profesores | — | — | — | Espera el archivo (V-06) |

**Hitos.** (1) *Ver la semana con datos importados*: 13b (RC1, RC1b, 14a, 14b, 13a y 16a ya están hechas), 16b y el despliegue. (2) *Mover una clase*: RC2, 13c, Rendimiento y 16d (la 11b ya está hecha). (3) El resto.

**Qué cambió el 2026-12-14.** Como la predicción la genera siempre la app (V-04), la 14 pasa a ser requisito del flujo completo: sin ella no hay fotografía con datos importados. La antigua Sesión 13 se dividió en cuatro. Las reglas que Ignacio confirmó van en sesiones propias (RC1 a RC6), separadas de la paridad.

**Qué cambió el 2026-12-15.** El equipo decidió E1: llevar el modo corregido de la normalización al resto del motor es una sesión aparte, la RC1b, que va antes de la 13b. La 13a ya no espera ninguna decisión.

**Qué cambió con la RC1b (2026-12-14).** El modo `"v09"` llega a todo el motor: viaja en la configuración del escenario (`modoNormalizacion`, `siglasConGuion`) y el catálogo registra con qué se armó. La 13b ya no la espera, y la RC2, la RC4 y la RC5 ya no tienen que ir después.

## Fichas

### RC2 · Movimientos con las reglas confirmadas
- **Tipo:** Regla confirmada (V-07, V-24). **Módulos:** `movimientos/detalle.py`, `cambios/mover.py`, `cambios/pendientes.py`.
- **Alcance:** completar el modo `"v07"`: la clave protegida bloquea, salvo confirmación del rol de coordinación, y la excepción queda registrada en el Cambio; `sugerencias_detalladas` deja los destinos bloqueados al final, con `bloqueado` y `motivo`; un laboratorio en dos salas del mismo bloque se mueve con las dos salas juntas, en las dos formas de A8.
- **Decide el SPEC:** qué guarda el registro de la excepción (quién, cuándo, motivo); si al reubicar se conserva la elección guardada por combinación (specs/movimientos, pregunta 2).
- **Lee antes:** HANDOFF R-MOV-04, 05, 09 y 11; specs/vigencia-recursos («respondido el 2026-12-14»); specs/movimientos (Parte B) y specs/cambios (Parte D y pregunta 3); specs/otras-ediciones (Datos e interfaces).
- **Ojo (RC1b):** el motor ya lee el modo de normalización del catálogo (`normalizacion_de(catalogo)`) o de la configuración (`normalizacion_de_config(config)`); `columna_replica` y `validar_origen` lo reciben como `normalizacion=`. Todo llamado nuevo a `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` o `normalizar_curso` pasa por `Normalizacion` o lleva el modo: `tests/test_llamados_con_modo.py` falla si no.
- **Ojo (11b):** el cambio de sala en el mismo bloque (`ediciones.aplicar_cambio_sala`, también desde las sugerencias de distribución y de salas propias) y `eliminar_clase` usan `mover_en_grilla` y `columna_replica`: el laboratorio en dos salas (V-24) también los afecta. Decide el SPEC si entran en el modo nuevo.
- **Cierre:** casos a mano; G-09, G-10 y G-11 sin cambios.

### RC4 · Reservas como bloqueo de sala
- **Tipo:** Regla confirmada (V-21). **Módulos:** `diagnosticos/fuera.py`, `exportar/`, `cambios/`.
- **Alcance:** el modo `"v21"` ya bloquea con todo texto que empieza por «RESERV». Falta: que el bloqueo salga como «Reservada» en la ocupación de salas exportada y que se pueda borrar en lote: `cambios.eliminar_varios(trabajo, grupos, marcados)` (11b) recibe los grupos ya calculados, así que basta con pasarle los bloqueos agrupados como `fuera_de_planilla` (cambio `eliminarVarios` con su deshacer), calculados con la grilla del mismo trabajo (revisión 11b, H3).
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

### 13b · Escenario y consultas
- **Tipo:** API. **Módulo:** `backend/app/`.
- **Alcance:** escenario en memoria por id. Flujo importar → generar la predicción → fotografía con su resumen (reemplaza a `pfResumenFotografia` y `pfResumenDeContexto_`, sin la caché de Sheets). La predicción es `prediccion.generar_prediccion(mallas, alumnos, grilla, guardados, segundos=…)` con las filas de MALLAS, ALUMNOS y la grilla tal como las entrega la 13a; devuelve `asignaciones` (A:B), `replicas` (R), `etiquetas`, `resumen`, `texto`, `registro` y `maxReal`, y la fotografía se arma con `cursos_por_alumno(matriz_prediccion(asignaciones), …)` (specs/prediccion-salida). Los parámetros se validan con `prediccion.validar_parametros` antes de guardarlos (su `ValueError` trae el mensaje para la pantalla); la API mide los segundos y reemplaza el lock del original («Ya hay una predicción corriendo») con lo que corresponda a un escenario. R sale de la predicción generada (V-11) y `usarBusquedaLocal` es configuración del escenario (reemplazan a `pfSugerenciaReplicas_` y `pfFijarMejoraLocal_`). Vigencia con la huella de la predicción (`pfHuellaPrediccion_`). Diagnósticos y sugerencias. Ids de bloque desde HTTP: convertir con `int` y validar 0…34 antes del motor (también −1). `nombres_sala` de la grilla cargada (H5 de la revisión 11).
- **Normalización:** el escenario guarda en su configuración `modoNormalizacion: "v09"` y `siglasConGuion` (por defecto `["FIN100-14"]`; decisión del equipo sobre E2, 2026-12-15) y con eso se arman el catálogo, la fotografía y las consultas; el motor lee el modo del catálogo (RC1b, specs/modo-corregido-motor). Las celdas de `catalogo["invalidas"]` y las siglas de `fotografia.siglas_invalidas(matricula, catalogo)` salen como avisos (V-03). Cambiar el modo o la lista deja la fotografía «no al día» (la huella los incluye).
- **Desde la 13a (2026-12-15):** el escenario se arma sobre `importar_xlsx(contenido, siglas_con_guion)` de `app.importacion`: guarda `resultado.datos` (grilla limpia, MALLAS con `prob_aprob` de G, ALUMNOS sin RUT, `clases` y `servicio` en `"v09"`, listas del semestre, `profesores_por_actividad`) y el informe, y le pasa la lista de siglas de la configuración del escenario. `POST /escenarios/importar` (§9.2) reutiliza la validación de `POST /importar`. Las listas del semestre (`datos.listas`, incluido `profesoresCursos`) ya vienen en `"v09"`, igual que los ids de `clases`, `servicio` y `profesores_por_actividad`: el catálogo las lee en `"v09"` desde la RC1b. Decide R4 (revisión de la 13a, H8): si la grilla limpia vacía también Día y Bloque de las filas saltadas. Funciones de PF_Io con destino aquí: `pfVistaPrevia`, `pfListaProfesores`, `pfContextoDesdeHorario_` y `pfAnalizarCelda_`; decide además `pfTextoFiltroAsignaturas_` y `pfUbicarParalelo_` (decisión pendiente en INVENTARIO).
- **Necesita antes (equipo):** D3/V-14 (persistencia), SPEC resumen 2, SPEC fotografia 2 y 4, SPEC prediccion-salida 2 a 5 (encabezado y huella de PREDICCION; la frase final del texto; listas en `validar_parametros`; qué hacer con el `ValueError` de `generar_prediccion` sin alumnos simulados).
- **Lee antes:** HANDOFF §9.2 y §9.4; specs/importacion («Salida»); specs/fotografia, resumen, vigencia-recursos y prediccion-salida (Datos e interfaces); specs/modo-corregido-motor (Datos e interfaces).
- **Cierre:** pruebas de la API sobre el escenario B: las cifras son las de G-06/G-07.

### 13c · Edición, guardar y exportar
- **Tipo:** API. **Módulo:** `backend/app/`.
- **Alcance:** endpoints de cambios y deshacer (`cambios.aplicar_cambio`, `deshacer`): mover y agregar (Sesión 11) y las otras ediciones de la 11b (`cambiar_tipo`, `alternar_a3`, `eliminar_clase`, `eliminar_fuera`, `intercambiar_salas`, `cambiar_sala` con las opciones de `salas_mismo_bloque`, `invertir_profesores`, ofrecido solo si `se_puede_invertir`; los grupos de `eliminar_varios` se calculan con la grilla del mismo trabajo, nunca guardados de antes: revisión 11b, H3). La API valida que el tipo sea uno de los 4 y pasa `nombres_sala` de la grilla cargada; tras cada edición rearma con `contexto_de_trabajo`. Si se ofrecen los bucles «Aplicar los n cambios» de distribución y salas propias, van aquí (specs/otras-ediciones, pregunta 3). Regenerar (reemplaza a `pfRegenerarFotografia`; crea la entrada de deshacer `regeneracion`). Guardar (R-GUA-02…05: `pfGuardarCambiosApp`, `pfGuardarTodoApp`, control de versión en lugar del lock y la huella; `cambios.celdas_cambiadas` y `marcas_a3_cambiadas`). Archivos de exportar (XLSX o CSV) con las filas de `motor.exportar`; el `directorio` y la selección llegan como parámetros; marcar PROF como `mostrarTabla` (H6 de la revisión 12). Componente F (`copiarCursosAProfes.gs`, revisar destino). Avisos de la revisión 11: tras deshacer una regeneración, la configuración sigue a `trabajo["busquedaLocal"]`; la caché de «antes» se invalida con cada cambio de la grilla.
- **Necesita antes (equipo):** SPEC cambios 1 (dónde va la disponibilidad aceptada).
- **Lee antes:** HANDOFF §4.7, §4.10, §4.11 y §9.2; specs/cambios, otras-ediciones y diagnosticos-exportar.
- **Cierre:** pruebas de la API: una cadena de cambios, deshacer, guardar y exportar sobre el escenario B.

### 13d · Ingreso y roles
- **Tipo:** API. **Módulo:** `backend/app/`.
- **Alcance:** ingreso con el correo institucional y rol de coordinación con acceso completo (A7). La excepción de la clave protegida (RC2) solo la confirma ese rol.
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

### 16a a 16i · Interfaz
- **Tipo:** Interfaz. **Módulo:** `frontend/`. Una pantalla por sesión; toda la lógica de cálculo queda en el backend.
- **16a:** hecha (specs/interfaz-importar). Dejó el proyecto de Angular 22 en `frontend/`, el trabajo `frontend` del CI y la pantalla `/importar` con el informe. Las sesiones siguientes reutilizan: `API_URL` (`src/app/api-url.ts`, dirección por entorno), la paleta y la letra de `src/styles.css`, el idioma `es-CL` (coma decimal) y los tipos de `src/app/importar/informe.ts`. Pedidos a la 13b y a Despliegue en el SPEC: `escenarioId`, CORS o mismo origen, el límite del proxy y `texto` vacío en lo que falta. De su revisión, para las pantallas que siguen: un botón que espera usa `aria-disabled` (con `disabled` se pierde el foco del teclado) y el mensaje completo va dentro de `role="status"`.
- **16b:** semana de 7 bloques por 5 días y barra de cifras (R-UI-01, R-UI-03), en la ruta `/horario`. Es una ruta nueva en `src/app/app.routes.ts`. También conecta la importación: con el `escenarioId` que entregue la 13b, `/importar` debe ofrecer el paso a `/horario` (hoy termina en el informe, porque `POST /importar` no guarda nada). `tono` (color de la asignatura, R-UI-04), `fmt` y `signo` del INVENTARIO entran aquí; los números, con `DecimalPipe` en `es-CL` o con el texto que entregue la API.
- **16c:** lista lateral (Asignaturas, Profesores, Salas) y detalle.
- **16d:** mover una clase: sugerencias con los bloqueados al final, verificación, aplicar y deshacer.
- **16e:** otras ediciones y agregar clase.
- **16f:** diagnósticos, con las reservas.
- **16g:** guardar y exportar.
- **16h:** predicción y sus parámetros: la ventana de `ParametrosPrediccion.gs` (los mismos campos y rangos; los errores vienen de `validar_parametros` vía la API), el texto del resumen tal cual y la matriz con sus totales G:K (`resumen` de `generar_prediccion`, con las etiquetas de fila y columna y su semestre). Sin cálculo en el navegador. Lee specs/prediccion-salida. El proyecto, `API_URL` y el formato `es-CL` ya existen (16a): es una ruta nueva. Los textos del resumen se muestran interpolados, con sus saltos de línea por CSS (`white-space: pre-wrap`), nunca con `innerHTML`.
- **16i:** profesor por actividad y tabla de carga.
- **Lee antes:** `frontend/CLAUDE.md`; HANDOFF §4.12, §6 y §9.3; el manual App_de_horarios.pdf (fuera del repositorio).

### Despliegue
- **Tipo:** Operación. FastAPI en el servidor propio (A5). Los datos de acceso los tiene el equipo y no van al repositorio.
- **Desde la revisión de la 13a (H4):** el tope de 15 MB de `POST /importar` se mide cuando Starlette ya recibió y guardó el cuerpo entero. Poner el tope antes: en el proxy (por ejemplo, `client_max_body_size 16m`) o con un middleware que corte por `Content-Length` y por bytes leídos; y un tope de memoria y de tiempo por proceso.
- **Desde la 16a:** la interfaz llama a la API en `/api` (`frontend/src/environments/environment.ts`, provisional). En el mismo servidor, el proxy lleva `/api` a FastAPI sin el prefijo y sirve `index.html` en las rutas de Angular; en otro origen (GitHub Pages), cambiar esa dirección y permitir CORS en el backend, que hoy no lo hace.
- **Necesita antes (equipo):** D5, dónde se publica la interfaz.

### 15 · Evaluación de la FO
- **Tipo:** Paridad. **Módulo:** `backend/motor/fo.py` (46 funciones de `evaluar_fo.gs`).
- **Estado:** en duda; el equipo decide si el componente E sigue en el alcance (V-12). Si entra: semilla fija 12345 [CONF Ignacio 2026-12-14] y, con alfa editable, portar el `pow` de fdlibm (SPEC metricas).

### Scraping de profesores
- Programa de la celda K1 (V-06). Espera el archivo de Ignacio. Entra en `legacy/` como referencia; sus datos son reales y no van al repositorio.

## Preguntas abiertas

Las respondidas el 2026-12-14 (V-03, V-04, V-07, V-09, V-10, V-12, V-18, V-19, V-21 y las de ventanas, laboratorio en dos salas y réplicas) están en HANDOFF §13 y en el SPEC que las hizo. Las que decidió el equipo el 2026-12-15 (V-02, E1, E2 y la parte de V-07 sobre los choques que ya vienen en la planilla) están en HANDOFF §13 y en specs/normalizacion-corregida.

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
| SPEC otras-ediciones 2 | Pedir A3 no marca la réplica de la clase (cambiar el tipo y eliminar sí la tocan). ¿La réplica debería pedir A3 junto con su clase? | 16e |

### Para el equipo

| Id | Pregunta | Antes de |
|---|---|---|
| SPEC cambios 1 | La disponibilidad aceptada se escribe hoy en la columna donde la sigla ya aparece y, si no aparece, en «Disponibilidad». ¿Ese lugar, «Disponibilidad Agregados» por defecto, o una tabla aparte con `origen`? | 13c |
| SPEC movimientos 2 | Al reubicar, la elección guardada por combinación de asignaturas se reutiliza aunque la ocupación haya cambiado. Fuera del modo antiguo, ¿se conserva o se vuelve a elegir por alumno? | RC2 |
| D2 / V-13 | ¿La estimación de movimientos se duplica en TypeScript? Sugerencia de Ignacio (2026-12-14): mantener todo en Python y optimizar primero. Datos: una fotografía de 2 000 alumnos tarda 0,96 s en Python y 0,13 s en Node (Sesión 7); sugerencias de 35 destinos, 0,14 s sin reubicar y 1,24 s reubicando en Python, 0,011 s y 0,16 s en Node (Sesión 10); una verificación completa, 0,53 s en Python y 0,069 s en Node, y «Verificar todos» hace hasta 34 (Sesión 11) | Rendimiento, 16d |
| D3 / V-14 | Persistencia del escenario sin base de datos: archivo JSON en el servidor con autoguardado y versión, o que el usuario descargue y suba su escenario | 13b |
| D5 | ¿La interfaz va en el mismo servidor de FastAPI o en GitHub Pages? Ya se puede decidir: el equipo tiene los datos del servidor | Despliegue |
| V-12 | ¿El componente E (`fo.py`, 46 funciones) sigue en el alcance? | 15 |
| SPEC fotografia 2 | ¿Se confirma no portar `pfSugerenciaReplicas_`? | 13b |
| SPEC fotografia 4 | PF1 falla sin avisar con más de 46 656 paralelos: si se usa para la persistencia, ¿se valida el tamaño o se cambia el formato? | 13b |
| SPEC resumen 1 | `numero` toma los 2 últimos caracteres del paralelo (`IER010-100` → «0»): ¿la pantalla muestra el sufijo real? | 16b |
| SPEC resumen 2 | `servicio` en `choquesTop` siempre es `false`: ¿la API lo conserva o lo quita? | 13b |
| SPEC importacion P1 | Los encabezados reales de `Asignaturas⟨año⟩-⟨n⟩` no se vieron; la 13a supone `Clave`, `Tipo`, `Nombre`, `Semestre`, `Carreras`, `Audiencias`. Confirmarlos corriendo en local la prueba de la copia real (`IMPORTACION_COPIA_REAL`) | 13b |
| SPEC importacion R1 a R5 | (Revisión de la 13a, con propuesta) R1: `"1,5"` en las horas de MALLAS pasa la validación pero el motor lo lee como 0, sin aviso; ¿advertencia? R2: un semestre que no es número salta la asignatura entera; ¿hay textos legítimos en la copia real («Optativo»)? R3: con varias columnas «Paralelos ⟨año⟩», ¿la de año mayor? R4: ¿la grilla limpia vacía también Día y Bloque de una fila saltada? R5: ¿`siglas_con_guion` vacío vale «por defecto»? | 13b, 16a |
| SPEC importacion P2 | ¿Sirven los límites de 15 MB y 2 000 000 de celdas para la planilla real? Desde la revisión (H1), también 256 MiB de XML descomprimido, 5 000 000 de elementos XML y 16 384 celdas por fila: confirmar que la copia local sigue cargándose | 16a, Despliegue |
| SPEC interfaz-importar 1 | (Revisión de la 16a, con propuesta) Las fechas del valor leído se ven como `2026-02-03T00:00:00`. ¿La API las entrega como `03-02-2026`? Propuesta: sí | 13b |
| INVENTARIO PF_Io | Tres funciones puras del panel de análisis quedaron sin sesión (`pfNotaExcluida_`, `pfDemandaSinParalelo_`, `pfArmarAnalisis_`): ¿se suman a la 13b, a la 16f o no se migran? Y `pfTextoFiltroAsignaturas_`, `pfUbicarParalelo_` (decisión pendiente) | 13b, 16f |
| SPEC prediccion-salida 2 | Encabezado de PREDICCION: el motor usa `["alumno", "asignaturas"]` (la hoja antigua no lo escribía). La huella de la predicción (`pfHuellaPrediccion_`) se calcula sobre `matriz_prediccion` | 13b |
| SPEC prediccion-salida 3 | El texto de la predicción termina con «Recuerda regenerar la Fotografía…». Si la API regenera la fotografía sola, ¿se muestra igual? | 13b, 16h |
| SPEC prediccion-salida 4 | (Revisión 14b, H2) `validar_parametros` rechaza las listas [PROP]; el original las convierte con `Number` (`[5]` → 5, `[]` → 0). ¿Se igualan (unas diez líneas) o se siguen rechazando? | 13b |
| SPEC prediccion-salida 5 | (Revisión 14b, H1) Sin alumnos simulados, `generar_prediccion` lanza `ValueError` (el original fallaba en Sheets). ¿Qué muestra la API y se conserva la predicción anterior del escenario? | 13b |
| V-15 | ¿Se anota el nombre o el dominio del rol de coordinación? | 13d |
| E3 (SPEC modo-corregido-motor) | La fotografía informa las siglas mal escritas de la matrícula (`siglas_invalidas`). ¿Se validan además las de MALLAS al importar (13a) o en la predicción (14b)? Propuesta: en la 13a, con la regla de V-03 | 13a |
| E4 (SPEC modo-corregido-motor) | Lecturas del número de paralelo que no pasan por la normalización: `cambios/nuevo._numero_final` y `paralelos_sin_horario`, `diagnosticos/fuera.tipo_fuera`, `resumen/cifras._numero_paralelo` (SPEC resumen 1), `diagnosticos/reparto._numero`, el orden de `exportar/tablas.tabla_horarios` y `prediccion/incompatibles` (`-XX`). En `"v09"` se ven: `IER010-100` sale como paralelo «0» y se ordena antes que `IER010-01` (revisión RC1b, H3). ¿Se revisan en la RC2 o en una sesión propia? No cambian ids ni asignaturas | RC2 |
| E5 (SPEC modo-corregido-motor) | Una celda inválida (`FIN100-1401`) que queda en la grilla ocupa la sala para `salas_libres` y `validar_mover`, pero no se ve en la semana ni en «fuera de planilla» ni se puede borrar. ¿La 13a la deja vacía en la grilla del escenario? Propuesta: sí, y la informa con hoja y celda (revisión RC1b, H4) | 13a |
| SPEC otras-ediciones 3 | ¿La versión web ofrece «Aplicar los n cambios» de distribución y de salas propias (bucles de la interfaz, hasta 300 y 500)? | 13c |
