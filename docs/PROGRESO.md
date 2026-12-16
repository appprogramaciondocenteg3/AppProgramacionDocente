# PROGRESO

Registro de cada sesión de trabajo con Claude Code: qué se hizo, qué sigue y qué está bloqueado. La entrada más reciente va arriba. Al empezar una sesión, Claude lee las dos entradas más recientes (no hace falta leer el archivo entero) y `git log` para saber dónde quedó el trabajo. Qué sesión sigue y qué necesita está en `HOJA-DE-RUTA.md`.

Formato:

```
## AAAA-MM-DD · integrante · rama
- Hecho: …
- Verificado: (pruebas que corrieron y su resultado)
- Sigue: …
- Bloqueado: … (o «nada»)
```

---

## 2026-12-16 · equipo · claude/dreamy-babbage-yohuox (decisión: mockup V4 como diseño de referencia)
Solo documentos y mockups. `frontend/src/`, `backend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho:
  - **Decisión del equipo (no de Ignacio), ARQUITECTURA A13:** el diseño de referencia de la interfaz es el mockup V4, `docs/mockup/index.html`. Junta la V2 (flujo completo, modo mover con estimado y verificado, clave protegida, laboratorio en dos salas, roles, celular) con lo mejor de la V3 que propuso el equipo (marco nuevo, una sola franja de cifras, paneles plegables, vistas compacta y detallada, panel de diagnóstico con salto a la clase, ficha rápida, destinos sugeridos, comparación antes y después). Los cambios posteriores al diseño serán ajustes menores.
  - El V4 corrige lo que en la V3 chocaba con las reglas: mover no desactualiza la fotografía (R-VIG-02); la falta de capacidad avisa y no bloquea, y se compara con la matrícula de la planilla (R-MOV-07); en la semana los choques se marcan entre las clases visibles (R-UI-01); las cifras usan el formato de R-MET-07. Agrega lo que faltaba en las dos: fotografía desactualizada, conflicto de versión (A11), las dos formas de reasignar (A8), el modo Asignar y las salas del bloque.
  - Fuera del V4, sin sesión asignada: arrastrar y soltar, rehacer, vistas favoritas, paneles de ancho ajustable, comparar dos escenarios e historial permanente.
  - `docs/mockup/`: `index.html` es el V4; la V2 pasa a `v2.html` (antes era `index.html`) y se agrega `v3.html`, las dos para comparar; `README.md` explica cuál es cuál, qué se toma del mockup (el diseño) y qué no (el código y los cálculos).
  - HOJA-DE-RUTA: sesión nueva **16b3 · Estilo de referencia**, que lleva lo que ya existe al diseño del V4 sin cambiar lo que hace la app. La 16c pasa a esperarla y se divide: **16c** (filtros, lista lateral y ficha de la clase) y **16c2** (panel de diagnóstico y salas del bloque, que no es requisito para mover). Las fichas 16d, 16e, 16g y 16h suman lo que el V4 muestra de sus pantallas. Seis preguntas nuevas, MOCKUP 1 a 6 (tres para Ignacio y tres para el equipo).
  - `frontend/CLAUDE.md`: el diseño de referencia y cómo usarlo.
- Verificado: el V4 se recorrió con Playwright a 1920×1080, 1440×900, 1366×768, 1000×800 y 390×800 (el detalle del recorrido está en `docs/mockup/README.md`): sin errores de página y sin desborde horizontal. Los siete bloques se ven sin desplazarse con un semestre elegido en todos los tamaños de escritorio; con todos los semestres, desde 1440×900, y a 1366×768 con «Ampliar». El archivo no usa `innerHTML`. No se corrió `pytest` ni `npm test`: no cambió código.
- Sigue: **16b2** (lista), después la **16b3** y la **16c**; la 16h puede ir en paralelo desde la 16b2. En el backend, RC2, RC4, RC3, RC5 y 13d.
- Bloqueado: nada nuevo. La 13c sigue esperando al equipo (SPEC cambios 1 y escenario-consultas 2). Conviene responder MOCKUP 5 (qué significa «Guardar» si hay autoguardado, A11) antes de la 13c y la 16g.

## 2026-12-16 · equipo · claude/dreamy-babbage-yohuox (decisión: organización del frontend, y mockup v2 en revisión)
Solo documentos y un mockup. `frontend/src/`, `backend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho:
  - **Decisión del equipo (no de Ignacio), ARQUITECTURA A12:** el frontend se organiza por funcionalidad, como en el curso de Angular de Fernando Herrera que el equipo conoce (`pages/`, `components/`, `services/`, `interfaces/`, `shared/`), con tres adaptaciones: `escenario/` sigue como capa común de datos, no hay *mappers* por defecto y no hay archivo de rutas por funcionalidad mientras cada una tenga una sola ruta. ARQUITECTURA tiene el árbol, las nueve reglas y los casos en que hay que volver a discutirla.
  - `frontend/CLAUDE.md`: sección «Organización» con las convenciones para las sesiones. `CLAUDE.md`: una línea que apunta a ella.
  - HOJA-DE-RUTA: sesión nueva **16b2 · Estructura del frontend**, que ordena los archivos que ya existen. Parte 1, solo mover (tabla de qué va dónde); parte 2, carga diferida, en commit aparte y con su verificación. La 16c y la 16h pasan de «Lista» a esperar la 16b2.
  - `docs/mockup/index.html` (desde la entrada de arriba, `docs/mockup/v2.html`): versión 2 del mockup de la interfaz que propuso el equipo, navegable y con datos inventados. En ese momento estaba en revisión, sin aprobar.
- Verificado: el mockup se recorrió con Playwright a 1440, 1000 y 390 px (importar, predicción, horario, mover con aviso y con clave protegida, deshacer, pestañas y rol de solo lectura): sin errores de página y sin desborde horizontal. De la organización no hay nada que probar todavía: no se movió ningún archivo.
- Sigue: **16b2** (lista), y después la 16c o la 16h. En paralelo, el backend: RC2, RC4, RC3, RC5 y 13d. El equipo decide si aprueba el mockup v2 (resuelto en la entrada de arriba: la referencia es el V4).
- Bloqueado: nada nuevo. La 13c sigue esperando al equipo (SPEC cambios 1 y escenario-consultas 2).

## 2026-12-16 · Samuel · sesion-16c-lista-detalle (segunda revisión independiente de la Sesión 16c)
Detalle en specs/interfaz-lista-detalle, «Revisión», R1 a R10. Solo `frontend/` y documentos: `backend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hallazgos: 10, ninguno alto. Corregidos, salvo cuatro diferencias con la app antigua, que quedan declaradas en el SPEC.
  - **Lo que cambia en la pantalla:** la capacidad de las salas (la API sí la entregaba); quién dicta el paralelo, también en ayudantías, y a qué actividad le falta profesor; tres columnas desde 1280 px y no desde 1100; la clase elegida sigue en la semana al filtrar; Esc cierra el detalle desde cualquier parte; el aviso de predicción desactualizada no parpadea; «El horario o su predicción cambiaron».
  - **Pruebas:** de los 26 errores a propósito que no se detectaban queda uno, sin efecto visible. Se probaron unos 115, 28 de ellos sobre el código nuevo.
- Verificado (Windows, Node 26, Python 3.12): `npm test -- --watch=false`, **202 pasan** (29 nuevas); las 23 de comportamiento fallaban antes de corregir. Compilación y Prettier, bien. `pytest` (antes de corregir; `backend/` no cambia), 1492 pasan y 1 se salta. Con `fixtures/importacion-a` y otra planilla inventada, en 1366, 1280, 1270 y 375 px.
- Sigue: PR de la 16c, cuando lo pida el equipo.
- Bloqueado: nada. Sin comprobar: la planilla real, cientos de clases, un lector de pantalla real, un celular real y el CI.

## 2026-12-16 · Samuel · sesion-16c-lista-detalle (Sesión 16c: la lista lateral y el detalle)
Rama creada desde `main` (`8792a49`, con la 13b2). Solo `frontend/` y documentos: `backend/`, `legacy/`, `tools/` y `fixtures/` no cambian. SPEC y capturas en specs/interfaz-lista-detalle.
- Hecho:
  - **Lista lateral** con Asignaturas, Profesores y Salas, y los filtros de R-UI-02. Al abrir se marca el primer semestre. Con menos de 1100 px va plegada tras «Elegir qué se ve».
  - **Detalle de una clase**, de solo lectura, con `POST …/analisis`. Sin predicción muestra los datos básicos. En celular es una hoja abajo, que deja ver la semana.
  - **Semana:** cada clase es un botón; el nombre de la asignatura se ve con puntero, con teclado y siempre en pantalla táctil. Se agregan la sala visible, la réplica junto a su sala real, la clave protegida, los alumnos con choque y los pares del mismo semestre.
  - **Choques por bloque:** se piden 300 ms después del último cambio, una vez, y se descarta lo que ya no corresponde a lo visible.
  - **Celdas excluidas:** la lista plegada se mantiene, separada por motivo, hasta la 16f.
  - **Cuatro pedidos a la 13c** (en su ficha): salas Génesis, tipo de profesor, bloques donde un profesor no puede y análisis sin destinos.
  - **Documentos:** INVENTARIO (29 filas a «portada (UI)», 6 parciales), HOJA-DE-RUTA (16c hecha; fichas 13c, 16d, 16f y 16i) y `frontend/CLAUDE.md`.
- **Revisión independiente** (un agente sin el contexto de la sesión): 7 hallazgos, ninguno grave; 6 corregidos y uno anotado en el pedido 4.
- Verificado (Windows, Node 26, Python 3.12): `ng test`, **173 pasan** (75 nuevas); compilación y Prettier, bien; `pytest`, 1492 pasan y 1 se salta, sin cambios. Los filtros coinciden con los de la app antigua en 39 000 comparaciones. De punta a punta con `fixtures/importacion-a`, el detalle de las 15 clases y los choques coinciden con la API, ya divididos por 20 réplicas.
- Sigue: PR de la 16c, cuando lo pida el equipo. Después, la **16h**, la **RC4** (para la 16f) o la **RC5** y la **RC6** (para la 16i).
- Bloqueado: nada. Sin comprobar: la planilla real, un lector de pantalla real, un celular real y el CI.

## 2026-12-16 · Samuel · sesion-rc2-movimientos-confirmados (revisión independiente de la Sesión RC2)
Detalle en specs/movimientos-confirmados, «Revisión». `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hallazgos: 5, ninguno alto.
  - **Corregidos:** una excepción mal formada (`autorizadoPor: false`) levantaba la clave protegida y quedaba registrada (H1); 11 errores a propósito con efecto que nada detectaba, sobre todo réplicas y deshacer (H2); documentos (H5).
  - **Abiertos:** el profesor supuesto bloquea en `/sugerencias` y no en `/simular` (H3); el motor mueve una clase excluida de la simulación sin las reglas nuevas (H4; la API de hoy no lo permite).
- Verificado (Windows, Python 3.13): `pytest`, **1549 pasan y 1 se salta** (19 nuevas). Casos del SPEC recalculados sin el motor. Barrido de 59 430 pedidos en 60 grillas inventadas (11 608 movimientos con clases en varias salas), sin fallos. Con uvicorn y `fixtures/importacion-a`, las dos formas coinciden y ningún pedido da 500. De 72 errores a propósito quedan 2 sin detectar, sin efecto observado.
- Sin comprobar: la planilla real, Linux, el CI y la interfaz con estas rutas.
- Sigue: commit y PR de la RC2 cuando el equipo lo pida. Después, la **RC4**.
- Bloqueado: la 13c espera además las preguntas 5 y 6 de specs/movimientos-confirmados.

## 2026-12-16 · Samuel · sesion-rc2-movimientos-confirmados (Sesión RC2: movimientos con las reglas confirmadas)
SPEC: specs/movimientos-confirmados. `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho:
  - **Motor, modo `"v07"` (el antiguo sigue por defecto):** la clave protegida bloquea, salvo una excepción que queda en el Cambio (regla, bloque, quién, cuándo y motivo); los destinos bloqueados van al final; un laboratorio en dos salas se mueve con las dos, en un solo Cambio. `mover_clase` valida por su cuenta en ese modo: quien aplica no puede saltarse el bloqueo.
  - **API:** `/sugerencias` y `/simular` piden el modo nuevo. `/simular` suma `bloqueado`, `motivo` y `salasDestino`; ningún campo se quita. Un destino bloqueado se puede simular.
  - **Decisión del equipo:** al reubicar se conserva la elección guardada por combinación (specs/movimientos, pregunta 2).
- Verificado (Windows, Python 3.13):
  - `pytest`: **1530 pasan y 1 se salta** (la copia real); 38 nuevas, con los casos a mano del SPEC y todas las clases de 8 grillas inventadas. G-09 a G-11 y `test_llamados_con_modo.py` en verde.
  - Una afirmación cambió: `test_validar_mover_v07_bloquea_dos_clases_a_la_vez` decía que la clave protegida era un aviso en `"v07"`. No es de paridad.
  - 23 errores puestos a propósito: 19 detectados al principio y los 23 tras agregar 4 pruebas.
  - Con uvicorn y `fixtures/importacion-a`: Ju 7-8 sale al final con su motivo, se puede simular, y el laboratorio de `CCC3003-01` da lo mismo en las dos formas.
  - No se probó con la planilla real. La interfaz todavía no usa estas rutas.
- Sigue: revisión independiente de esta sesión en un chat nuevo y su PR. Después, la **RC4** (mismo carril).
- Bloqueado: nada en esta sesión. Para Ignacio, 4 preguntas menores con propuesta (motivo obligatorio, eliminar en dos salas, otros tipos en dos salas, agregar en clave protegida). La E4 sigue abierta para el equipo: no estaba en la ficha.

## 2026-12-15 · Sofía · sesion-13b2-consultas (revisión independiente de la Sesión 13b2)
Detalle en specs/escenario-consultas, «Revisión». `frontend/`, `legacy/`, `fixtures/`, `tools/` y `backend/motor/` no cambian.
- Hallazgos: 7, ninguno alto.
  - **Corregidos:** las unidades de `/simular` estaban mal dichas en el SPEC (H1); 57 de 143 errores a propósito no los detectaba ninguna prueba (H2); `combinaciones` con una palabra de JS culpaba a la planilla (H5); importar `constructor-01` daba 500 y dejaba un archivo ilegible (H6, anterior a la 13b2); documentos (H7).
  - **Abiertos:** una sala ocupada sale libre si el bloque está en dos filas (H3); tiempos con muchos alumnos o muchas asignaturas (H4).
- Verificado (Windows, Python 3.12, Node 26): `pytest`, **1492 pasan y 1 se salta** (45 nuevas); `npm test -- --watch=false`, 98 pasan; con uvicorn y `fixtures/importacion-a`, las 10 rutas responden, también mientras se predice. Repetidos los errores a propósito, quedan 24, sin efecto observable. Los tiempos con 100 y 200 réplicas coinciden con los de la entrada de abajo; la primera vigencia con 25 740 alumnos dio 0,9 s y no 1,5.
- **Tiempos nuevos** (para D2, sin optimizar nada), con 25 740 alumnos simulados: predecir 7,6 s, sugerencias 11,8 s, simular 11,1 s. Combinaciones sin ninguna libre: 13,6 s con 12 asignaturas de 4 paralelos, por HTTP; mientras tanto otra consulta pasó de 0,03 a 0,23 s.
- Sigue: PR de la 13b2. Después, la **16c** o la **16h**.
- Bloqueado: la 13c espera al equipo (SPEC cambios 1 y, desde esta revisión, SPEC escenario-consultas 2). Preguntas nuevas al equipo: SPEC escenario-consultas 2 a 5. Sin comprobar: la planilla real y la interfaz con estas rutas.

## 2026-12-15 · Sofía · sesion-13b2-consultas (Sesión 13b2: vigencia, diagnósticos y sugerencias)
Completa, sin 13b3. SPEC: specs/escenario-consultas. `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho:
  - **Motor (con paridad):** `catalogo/filtro.py` (`nota_excluida`, `demanda_sin_paralelo`, `datos_filtro_asignaturas`), `movimientos/ubicacion.py` (`ubicar_paralelo`) y `diagnosticos/analisis.py` (`armar_analisis`). El código ya portado no cambia.
  - **API:** 10 rutas de consulta sobre `/escenarios/{id}`: vigencia, choques por bloque, diagnósticos (generales, combinaciones, malla, reparto), sugerencias, análisis, simular y salas libres. Ninguna guarda ni usa el candado.
  - **`GET /escenarios/{id}`:** campos nuevos para los 7 pedidos de la 16b y los profesores. Lo único que cambia de valor es `peores[].paralelos[].numero`, que da el número real (`IER010-100` → «100»).
  - La fotografía guarda su fecha (`generada`). Los archivos anteriores se leen igual.
- Verificado (Windows, Python 3.12, Node 26):
  - `pytest`: **1447 pasan y 1 se salta** (la copia real); 117 nuevas (36 del motor, 72 de la API y 9 de las que revisan cada módulo). G-09 a G-12 por HTTP, un caso por motivo de vigencia y paridad en vivo de las 5 funciones.
  - Frontend: `npm test -- --watch=false`, 98 pasan. `tools/paridad/esperados/` sin cambios.
  - Con uvicorn y `fixtures/importacion-a`: importar, predecir y las 10 rutas responden. `/malla` da 422 porque esa planilla no tiene choques de malla; con choques está en las pruebas.
  - No se probó con la planilla real ni desde la interfaz, que todavía no usa estas rutas. No hubo revisión independiente.
- **Tiempos** (para D2; mediana por HTTP, en un PC, sin optimizar nada), escenario B, `CCC3003-01` desde Lu 3-4:

  | Réplicas (alumnos) | Sugerencias sin reubicar | Reubicando | Simular, repartir | Simular, afectados |
  |---|---|---|---|---|
  | 1 (9) | 12 ms | 23 ms | 12 ms | 7 ms |
  | 100 (900) | 398 ms | 435 ms | 393 ms | 60 ms |
  | 200 (1800) | 782 ms | 846 ms | 778 ms | 111 ms |

  La primera vigencia calcula la huella de la predicción: 0,07 s con 1800 alumnos y 1,5 s con 25 740. Después queda calculada hasta el próximo cambio.
- Sigue: revisión independiente de esta sesión en un chat nuevo y su PR. Después, la **16c**, que queda lista, o la **16h**.
- Bloqueado: la 13c espera al equipo (SPEC cambios 1). Pregunta nueva al equipo, para la 16d: avisar, hasta la RC2, que un laboratorio en dos salas da distinto en las dos formas de simular.

## 2026-12-15 · Sofía · sesion-16b-semana-cifras (revisión independiente de la Sesión 16b)
Solo `frontend/` y documentos. `backend/`, `legacy/`, `tools/` y `fixtures/` no cambian. Detalle en specs/interfaz-semana, «Revisión».
- Hallazgos: 10, ninguno alto.
  - **Corregidos:** `/horario` no decía qué quedó sin cargar (H3); el foco del teclado se perdía (H4); con muchas clases no se veía el día (H5); 16 cambios a propósito que las pruebas no detectaban, salvo el puerto del proxy (H6); redondeo a un paso del medio (H7); INVENTARIO y README (H8).
  - **Pedidos a la 13b2:** numerar las salas repetidas (H1), mostrar A3 en vez de la sala (H2) y el texto original de una reserva (H9).
  - **Abierto:** `.gitattributes` para que `prettier --check` pase en Windows (H10).
- Verificado (Windows, Node 22.24 y 26): `npm test -- --watch=false`, **98 pasan** (24 nuevas); compilación y formato de lo cambiado, bien; `pytest`, 1330 pasan y 1 se salta. De punta a punta con `fixtures/importacion-a`: 16 clases, 5 cifras y 28 avisos, iguales a la API. Con 759 clases inventadas, la semana coincide con `pintarGrilla` ejecutado en Node, salvo lo anotado. El CI, en verde antes de las correcciones; no ha corrido con ellas.
- Sigue: commit de las correcciones y PR de la 16b. Después, la **13b2** y la **16h**.
- Bloqueado: nada. Sin comprobar: la planilla real y un lector de pantalla real.

---

## 2026-12-15 · Sofía · sesion-16b-semana-cifras (Sesión 16b: la semana y la barra de cifras)
Rama creada desde `main` (`e3be391`, con la 13b). Solo `frontend/` y documentos: `backend/`, `legacy/`, `tools/` y `fixtures/` no cambian.
- Hecho:
  - **SPEC** specs/interfaz-semana, con cinco pedidos a la 13b2 y capturas.
  - **`/horario?escenario=<id>`:** semana de 7 bloques por 5 días y cifras de `fotografia.resumen`, sin otra cuenta. Sin predicción, la semana se ve igual y la barra ofrece «Generar predicción». En celular se ve un día a la vez.
  - **`/importar`** sube a `POST /escenarios/importar` y ofrece «Ver la semana». Ahora necesita `ESCENARIOS_DIR` en el servidor.
  - **Decisión del equipo (SPEC resumen 1):** se muestra el número real del paralelo. La semana muestra el id completo; corregir `numero` en la API queda para la 13b2.
  - **Documentos:** INVENTARIO (4 filas a «portada (UI)», 3 parciales), HOJA-DE-RUTA (16b hecha; fichas 13b2, 16c y 16h; primer hito), HANDOFF §13, README y `frontend/CLAUDE.md`.
- Verificado (Windows, Node 26): `ng test`, **74 pasan** (54 nuevas); compilación de producción bien; `pytest`, 1330 pasan y 1 se salta, sin cambios. De punta a punta con `fixtures/importacion-a`: las 16 entradas y las 5 cifras de la pantalla coinciden con `GET /escenarios/{id}`; 404 y 409 reales; sin desplazamiento lateral a 375 px. Sin comprobar: la planilla real, Node 22 y el CI.
- Sigue: revisión independiente y PR de la 16b. Después, la **13b2** (la 16c espera sus datos de asignaturas) y la **16h**.
- Bloqueado: nada. El primer hito funciona en local; publicarlo espera D5.

---

## 2026-12-15 · Sofía · sesion-13b-escenario (revisión independiente de la Sesión 13b, primera parte)
Solo `backend/app/`, sus pruebas y documentos. `backend/motor/`, `legacy/`, `tools/` y `frontend/` no cambian. Detalle en specs/escenario, «Revisión».
- Hallazgos: 10, ninguno alto.
  - **Corregidos con prueba previa:** faltaba un parámetro y la predicción corría igual, con falso o 0 (H1); un `NaN` en el cuerpo daba un 500 sin formato (H2); los errores 500 no dejaban su causa en el registro (H3); podían quedar temporales con datos reales (H4). Además, conteos y estado de la 16a en HOJA-DE-RUTA y README (H5).
  - **Abiertos:** seis cambios que las pruebas no detectan (H6); archivo con estructura dañada (H7); tiempos con 200 réplicas (H8); rutas especiales de Windows (H9); pregunta al equipo sobre `texto` en los avisos de ALUMNOS (H10).
- Verificado (Windows): `pytest`: **1330 pasan** y 1 se salta (26 nuevas); `run-tests-pf.js`, 292 sin fallas; `comparar-handoff.js`, 112 cifras; `npm test`, 20 (antes de corregir; `frontend/` no cambió). H1 a H3, también con uvicorn real. El CI todavía no corre con esta rama.
- Sigue: commit y PR de la 13b. Después, la 16b, la 16h y la 13b2.
- Bloqueado: nada.

---

## 2026-12-15 · Sofía · sesion-13b-escenario (Sesión 13b, primera parte: el escenario en la API)
Rama creada desde `main` (`734ed22`). Solo `backend/app/`, pruebas y documentos: `backend/motor/`, `legacy/`, `tools/` y `frontend/` no cambian.
- Hecho:
  - **SPEC** specs/escenario: rutas, errores, persistencia, las 8 decisiones del equipo del 2026-12-15 y 7 preguntas, 5 ya respondidas.
  - **`backend/app/escenarios/`:** importar crea un escenario en `"v09"`; la predicción y la fotografía se generan y guardan juntas; R sale de la predicción; `usarBusquedaLocal` se cambia y regenera. Las celdas y siglas mal escritas salen como avisos. Los datos de alumnos no salen por la API.
  - **Persistencia (D3, ahora A11):** un JSON por escenario en `ESCENARIOS_DIR`, escritura atómica, versión con 409 y un candado por escenario. Un error no cambia nada, tampoco si falla el disco.
  - **Respuestas posteriores del equipo (2026-12-15):** R4, la importación vacía también Día y Bloque de una fila saltada (`importacion/horarios.py`); R5, `siglas_con_guion` sin ninguna sigla usa la lista por defecto; el informe muestra las fechas como `03-02-2026` y no pone `texto` en lo que falta; E5, cumplida desde la 13a; las 5 funciones de PF_Io sin sesión, a la 13b2; P1, se sigue con los supuestos de la 13a.
  - **Documentos:** las 8 respuestas en HANDOFF §13 y en los SPEC que preguntaron; ficha nueva **13b2** y fichas 13c, 13d, 16b, 16d, 16f, 16h y Despliegue ajustadas; INVENTARIO (4 «probada», 1 «no migrar»).
- Verificado (Windows, Python 3.12, Node 26): `pytest`: **1304 pasan** y 1 se salta (67 nuevas). G-06 y G-07 por HTTP desde un XLSX del escenario B. Con uvicorn real, la respuesta tras reiniciar es idéntica. `run-tests-pf.js` y `comparar-handoff.js` bien; `generar-esperados.js` no cambia el contenido de `tools/paridad/esperados/`. El CI todavía no corre con esta rama.
- Sigue: revisión de esta parte en otro chat y PR. Después, la **16b** y la **16h** quedan listas, y la **13b2** en el carril Datos. Para el equipo: las preguntas de specs/escenario y D5.
- Bloqueado: nada. P1 (encabezados reales de la hoja de asignaturas) se confirma con la planilla real.

---

## 2026-12-15 · Sofía · sesion-16a-angular-importar (revisión independiente de la Sesión 16a)
Solo `frontend/` y documentos. `backend/`, `legacy/`, `tools/` y el CI no cambian en la revisión. Detalle y capturas en specs/interfaz-importar, «Revisión».
- Hallazgos: 11, ninguno alto.
  - **Corregidos con prueba previa:** el 413 por exceso de celdas no decía en qué hoja y daba un consejo equivocado (H1); el foco del teclado se perdía al importar (H2); no se mostraban el código del aviso (H3) ni los cursos del promedio de aprobación (H4); el lector de pantalla no recibía el motivo de la falla (H5); se juntaban los espacios del valor leído (H6).
  - **Otros corregidos:** pruebas para el doble envío y el aviso del resultado (H7), `@angular/forms` sobraba (H8), cifras del README (H9).
  - **Corregido después:** nada de la 16a estaba en un commit (H10); ya hay commit, rama subida y PR.
  - **Sin corregir:** `texto` en lo que falta, pedido a la 13b (H11).
- Verificado (Windows, Node 26): `npm test -- --watch=false`: **20 pruebas pasan**; `npm run build` sin avisos; `npm audit`, 0 vulnerabilidades; backend, 1237 pasan y 1 se salta. Al romper a propósito el 422 falla 1 prueba y al romper el 413, 2. De punta a punta desde una copia limpia: los 28 avisos coinciden con el JSON de la API; HTML y scripts en celdas, hoja y nombre de archivo se ven como texto; 928 avisos en 0,14 s; a 360 px no hay desplazamiento horizontal. Después, desde una copia limpia del commit con Node 22.24: `npm ci`, 20 pruebas y compilación, bien. El trabajo `frontend` del CI corre en GitHub desde que se subió la rama (resultado en el PR).
- Sigue: fusionar el PR con el CI en verde. Pregunta nueva para el equipo: formato de las fechas en el informe.
- Bloqueado: nada.

---

## 2026-12-15 · Sofía · sesion-16a-angular-importar (Sesión 16a: Angular, esqueleto e importar)
Rama creada desde `main` (`1b3ac79`). Solo `frontend/`, el CI y documentos: `backend/`, `legacy/` y `tools/` no cambian.
- Hecho:
  - **SPEC** specs/interfaz-importar: qué muestra la pantalla en cada respuesta, criterios y tres pedidos a la 13b y a Despliegue (CORS o mismo origen, `escenarioId`, límite del proxy).
  - **Proyecto de Angular 22.3** en `frontend/`, con TypeScript y plantillas en modo estricto. La dirección de la API es el token `API_URL`, por entorno; en desarrollo pasa por el proxy de `ng serve`, porque el backend no envía CORS.
  - **Pantalla `/importar`:** elegir el XLSX, subirlo y ver el informe: cifras, avisos por hoja con su celda y filtro por nivel, filas cargadas, hojas no leídas y cambios de aprobación. Trata 200, 422 y 413, y además las fallas sin informe (422 de FastAPI, 413 de un proxy, 5xx, sin conexión). Los textos del archivo van siempre interpolados.
  - **CI:** trabajo `frontend` en `pruebas.yml` (Node 22 y 26): instala, corre las pruebas con jsdom, compila y falla si aparece `innerHTML` o `bypassSecurityTrust*`. El trabajo `motor` no cambia.
  - INVENTARIO (`errorGeneral` portada, `esc` no migrar), HOJA-DE-RUTA (16a hecha; fichas 16b, 16h y Despliegue), comandos en `frontend/CLAUDE.md`, `CLAUDE.md` y README.
- Verificado (Windows): `npm test -- --watch=false`: **16 pruebas pasan**, y `npm run build` compila sin avisos, con Node 26.15; lo mismo con Node 22.24 y npm 10 desde una copia con `npm ci`. `cd backend && .venv/Scripts/python -m pytest`: 1237 pasan y 1 se salta (la copia local). De punta a punta con el backend real: el XLSX de `fixtures/importacion-a/` da los 28 avisos y las cifras de su README; un archivo que no es XLSX da 422; uno de 16 MB, 413; con el backend apagado se ve la falla. En 375 px la página no se desplaza hacia el lado. El trabajo nuevo del CI todavía no corre en GitHub: falta subir la rama.
- Sigue: revisión de la 16a en otro chat y PR. La **16b** y la **16h** esperan a la **13b**. Antes de publicar, decidir D5.
- Bloqueado: nada.

---

## 2026-12-15 · Samuel · sesion-rc1b-modo-corregido-motor (correcciones de código de la revisión RC1b)
El equipo aprobó los cambios de código de H1, H2 y H5 de la revisión (entrada de abajo). Solo `backend/motor/recursos.py` y las dos pruebas de la RC1b; `legacy/`, `backend/app/`, `tools/paridad/esperados/` y `normalizacion.py` sin tocar.
- Hecho:
  - **H1:** tres pruebas nuevas en `tests/test_modo_corregido_motor.py` (39): `revisar_horas` con paralelos de CursosYProfes y `tabla_horarios` con paralelos sin horario y por profesor, en `"v09"` y en antiguo.
  - **H2:** `tests/test_llamados_con_modo.py` (68) resuelve los alias de import, marca `getattr` y revisa las 7 funciones con `normalizacion=` (`CON_NORMALIZACION`, que debe coincidir con las firmas del motor). No confunde un parámetro con la función (`texto_paralelo` de texto en `cambios/pendientes.py` y `simulacion.py`) y exceptúa `cambios/grilla.texto_paralelo`, que es otra función.
  - **H5:** `recursos.profesor_del_paralelo` ya no recibe `normalizacion=` (no cambiaba el resultado); pasa `NORMALIZACION_ANTIGUA` explícito, con el porqué en el docstring. `recursos.py`: 388 líneas.
  - Docs: SPEC (hallazgos «Aplicado», tabla de parámetros, criterio 7, entrega), HOJA-DE-RUTA (estado RC1b y nota de la RC5), `CLAUDE.md` y `backend/CLAUDE.md`.
- Verificado: `python -m pytest` (motor del worktree): **1123 pruebas pasan** (1115 + 3 de H1 + 5 del detector). Mutaciones en una copia aparte: las tres de H1 ahora hacen fallar una prueba, y quitar un `normalizacion=` del motor (`codigo_tabla` en `tabla_horarios`, `choques_principales` en `armar_resumen`) hace fallar la prueba de llamados.
- Sigue: commit de la RC1b (con la revisión) y PR. E5 va a la 13a.
- Bloqueado: nada.

---

## 2026-12-15 · Samuel · sesion-13a-importacion-xlsx (revisión independiente de la Sesión 13a)
Revisión en otro chat, sin memoria de la sesión, en el mismo worktree (`.claude/worktrees/sesion-13a`) y la misma rama; sin commit. No toca `backend/motor/`, `legacy/` ni `tools/paridad/esperados/`.
- Hecho:
  - Revisados los 11 puntos del encargo: alcance y modo `"v09"`, la regla mixta de V-03 con casos borde (palabras del prototipo de JS en Bloque, número en Bloque, booleano en Día, bloque repetido, sala doble, `ParaleloInvalido`, servicio, siglas con guion por parámetro), la tabla de §9.1 contra el fixture (las 28 celdas de `AVISOS_A` abiertas con openpyxl), V-07, G línea a línea y en vivo con Node con entradas que las pruebas no cubren, las listas contra `pfListasSemestre_`, la seguridad, la API, el CI, el INVENTARIO (suma 537, transiciones cuadran) y el estado [PROP] de las preguntas.
  - **11 hallazgos** en specs/importacion, «Revisión». Corregidos con prueba previa (`backend/tests/test_importacion_revision.py`, 29 pruebas): **H1** (alta, seguridad): el límite de celdas no protegía. Un XLSX de 7,6 KB con una dimensión declarada enorme tardaba 6,8 s (minutos con más filas), y uno de 95 KB con una fila de 3 millones de celdas usaba 1,26 GB y se cargaba. Ahora `libro.revisar_paquete` revisa el zip antes de abrirlo: tope de lo descomprimido, expat sin árbol, sin DTD, tope de elementos y 16 384 celdas por fila. Además, `reset_dimensions()` y las celdas se cuentan antes de recortar. **H2**: `float()` aceptaba `nan`, `inf`, `1_000`, `١٢` y `1e999` como números, y un `float` infinito pasaba como tipo válido (también en Sala y Est.). **H3**: la regla de la hoja de asignaturas como en JS (`[0-9]`, `\Z`).
  - Sin cambio en el código: H4 (el tope de 15 MB se mide con el cuerpo ya recibido) va a la ficha de Despliegue; H5 a H10 quedan como preguntas R1 a R5 con propuesta; H11 corrige la ficha 13b (también son ids `"v09"` `clases`, `servicio`, `profesoresCursos` y `profesores_por_actividad`) y el conteo del SPEC (4 lecturas de PF_Io y 2 de PF_App).
  - HOJA-DE-RUTA: encabezado, fichas 13a, 13b y Despliegue, P2 con los topes nuevos y la fila R1 a R5.
- Verificado (Windows, Python 3.13, Node 26): `cd backend && .venv/Scripts/python -m pytest`: 1085 pasan y 1 se salta (la copia local). `run-tests-pf.js` 292/0; `comparar-handoff.js` 112 cifras; `generar-esperados.js` sin cambios en `tools/paridad/esperados/`; `git diff --stat bd298cb -- backend/motor legacy tools/paridad/esperados`: vacío.
- Sigue: lo mismo que la entrada de la 13a. Antes de fusionar, conviene correr en local la prueba de la copia real (`IMPORTACION_COPIA_REAL`) para confirmar P2 con los topes nuevos y mirar R2.
- Bloqueado: nada.

---

## 2026-12-15 · Samuel · sesion-13a-importacion-xlsx (Sesión 13a: importación del XLSX)
Rama creada desde `bd298cb` (`origin/claude/dreamy-babbage-yohuox`: main + las decisiones del equipo del 2026-12-15, que todavía no están en main). Hecha en un worktree aparte (`.claude/worktrees/sesion-13a`), porque la RC1b usaba la carpeta principal al mismo tiempo. No toca `backend/motor/`, `legacy/` ni `tools/paridad/esperados/`.
- Hecho:
  - **SPEC** specs/importacion: hojas que se leen y las que no (PREDICCION, «Tabla horarios»…), encabezados obligatorios, tabla de HANDOFF §9.1 → códigos del informe, salida, API, componente G y preguntas.
  - **`backend/app/importacion/`:** `importar_xlsx(contenido, siglas_con_guion)` lee el XLSX por encabezado (openpyxl en solo lectura, con defusedxml; límite de celdas), valida tipos (fechas, `fecha_en_celda`), aplica la regla mixta de V-03 (error en el bloque → se salta la fila; error en una celda → solo esa clase), lee los paralelos en modo `"v09"` con `leer_paralelo` (`ParaleloInvalido` → se salta la clase con aviso), arma `servicio`, avisa choques de profesor que ya vienen (V-07, no bloquea), profesores sin sigla, paralelos sin profesor, salas sin capacidad, réplicas sin sala y asignaturas fuera de las listas. Devuelve el informe (errores, avisos con nivel, código, hoja y celda; conteos por hoja; hojas no leídas) y las matrices limpias para la 13b (ALUMNOS sin RUT).
  - **Listas del semestre** (`pfListasSemestre_` y sus lecturas: Asignaturas⟨año⟩-⟨n⟩, CursosYProfes, horas de MALLAS, DIRECTORIO) en `"v09"`.
  - **Componente G** (`test.gs`: `calcularProbAprobacion_`, `calcularParalelos_`) portado con la hoja `AprobacionAnterior` [PROP] en vez de las constantes; paridad en vivo con Node (`tools/paridad/cargar-test-gs.js`, nuevo, carga `test.gs` sin modificarlo).
  - **`POST /importar`:** 200 con informe y resumen, 422 si no se puede cargar, 413 sobre 15 MB [PROP]. Dependencias nuevas: `openpyxl`, `defusedxml`, `python-multipart` (el CI las instala desde `pyproject.toml`).
  - **Datos inventados:** `fixtures/importacion-a/` (XLSX reproducible con un caso de cada error de §9.1, más `FIN100-1401`, `FIN100-14-01`, `IER010-100`, `MAT1002-X`, una fecha en Bloque y en una celda Curso, un choque de profesor y un semestre con nombre de profesor). Prueba de la copia real solo en local (V-02): `IMPORTACION_COPIA_REAL`.
  - **INVENTARIO:** destino para las 37 funciones de PF_Io «(revisar destino)» y estados de G (47 filas). Quedan 2 «(revisar destino)», de la 13c (`copiarCursosAProfes`, `letraAColumna_`).
  - HOJA-DE-RUTA (13a hecha, 16a lista, fichas 13b y 16a), ARQUITECTURA (A3 y el paquete), `backend/CLAUDE.md`, README y `fixtures/README.md`.
- Verificado (Windows, Python 3.13.14, Node 26.13): `cd backend && .venv/Scripts/python -m pytest`: 1056 pasan y 1 se salta (la copia local). `run-tests-pf.js` 292/0; `comparar-handoff.js` 112 cifras; `generar-esperados.js` sin cambios en `tools/paridad/esperados/`. `git diff --stat bd298cb -- backend/motor legacy tools/paridad/esperados`: vacío. `uvicorn` + `POST /importar` con el XLSX del fixture: 200 con el informe del README.
- Sigue: **16a** (pantalla de importar) ya puede empezar. La **13b** espera a la 14b y a la RC1b: las listas del semestre salen en `"v09"` y el catálogo en modo antiguo no debe usarlas antes de la RC1b. Fusionar antes la rama de las decisiones del 15-12 (o esta, que la incluye).
- Bloqueado: nada. Preguntas nuevas (con propuesta, la sesión las siguió): 1 a 4 de specs/importacion para Ignacio; P1 (encabezados reales de Asignaturas, verlos con la copia local) y P2 (límites) para el equipo.

---

## 2026-12-14 · Samuel · sesion-rc1b-modo-corregido-motor (revisión independiente de la Sesión RC1b)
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

---

## 2026-12-14 · Samuel · sesion-rc1b-modo-corregido-motor (Sesión RC1b: modo corregido en todo el motor)
Regla confirmada (V-09; decisión del equipo sobre E1), no de paridad: `legacy/`, `backend/app/`, `tools/paridad/esperados/` y las pruebas de paridad no cambian. La ficha venía del commit `bd298cb` (sin fusionar): la rama es `main` + ese commit.
- Hecho:
  - SPEC `specs/modo-corregido-motor/SPEC.md`. Decide [PROP]: (1) el modo viaja en la **configuración del escenario** (`modoNormalizacion`, `siglasConGuion`; ausentes = antiguo, fuera de `config_por_defecto()`) y el catálogo registra con qué se armó (`catalogo["normalizacion"]`, con el conjunto `servicio`); cada función lo lee del catálogo, de la configuración o de un parámetro `normalizacion=`. (2) El `ParaleloInvalido` de la matrícula lo captura la **fotografía**: `cursos_por_alumno` salta el token y `siglas_invalidas` lo informa (V-03). Además: celdas inválidas de la grilla en `catalogo["invalidas"]`, huella con el modo y `"antiguo"` explícito = ausente.
  - `motor/catalogo/modo.py` (nuevo, 108 líneas): `Normalizacion`, `NORMALIZACION_ANTIGUA`, `normalizacion_de`, `normalizacion_de_config`. `construir_catalogo` con la rama `"v09"`; los 39 llamados de la pregunta E1 pasan por `Normalizacion` (21 módulos); `huella_config_foto` suma el modo solo fuera del antiguo. Ningún módulo pasa de 400 líneas.
  - Pruebas nuevas: `tests/test_modo_corregido_motor.py` (36: casos a mano de punta a punta con `FIN100-14-01`, `IER010-100`, `MAT1002-X`, `MAT1003-X` y `FIN100-1401`) y `tests/test_llamados_con_modo.py` (63: falla si queda un llamado a las cuatro funciones sin modo fuera de `normalizacion.py`).
  - Docs: INVENTARIO (nota «Sesión RC1b» en las 4 funciones y `pfConstruirCatalogo_`; estados sin cambio), ARQUITECTURA (`catalogo/modo.py`, fotografía, vigencia y A10), `CLAUDE.md` («Trampas conocidas»), `backend/CLAUDE.md`, specs/normalizacion-corregida (E1 hecha) y HOJA-DE-RUTA (RC1b «Hecha»; fichas 13a, 13b, RC2, RC4 y RC5 ajustadas; sin la nota «mejor tras RC1b»; preguntas nuevas).
- Verificado (Windows, Python 3.13.14, Node 26.13):
  - `cd backend && .venv/Scripts/python -m pytest`: 1115 pruebas pasan.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112. `generar-esperados.js`: sin cambios de contenido (solo fines de línea de Windows, restaurados).
  - Mutaciones a mano (cada lectura del modo vuelta a la antigua): las pruebas nuevas las detectan todas salvo una equivalente con estos datos (`movimientos/aplicar.py`, clave de memo `firma`). *(Corregido en la revisión, H1: sobreviven además tres que cambian el resultado y tres equivalentes; ver la entrada de arriba.)*
- Sigue: **13b** ya no espera a la RC1b (espera 13a y 14b): guarda `modoNormalizacion: "v09"` y `siglasConGuion` en la configuración del escenario y muestra `catalogo["invalidas"]` y `siglas_invalidas` como avisos. RC2, RC4 y RC5 pueden empezar. Preguntas nuevas: I6 (Ignacio: `MAT1002-01` se muestra `MAT1002-1`), E3 (¿se validan las siglas de MALLAS en la 13a?) y E4 (`_numero_final` y `tipo_fuera`). Falta la revisión independiente de esta sesión.
- Bloqueado: nada.

---

## 2026-12-15 · equipo · claude/dreamy-babbage-yohuox (decisiones del equipo y ficha RC1b)
Solo documentación: no se cambió código, pruebas, `legacy/` ni `tools/paridad/esperados/`.
- Hecho:
  - **Decisiones del equipo del 2026-12-15** (no de Ignacio), anotadas en HANDOFF §13 y en specs/normalizacion-corregida:
    - V-02: el caso de prueba del repositorio es un XLSX inventado con la forma de la planilla; la copia real queda solo en local y su prueba no corre en el CI.
    - V-07 (la parte que faltaba para la 13a): un choque de profesor que ya viene en la planilla se avisa al importar y no bloquea. Sigue abierta la pregunta 1 de specs/cambios.
    - E1: el modo `"v09"` se lleva al resto del motor en una sesión aparte, antes de la 13b.
    - E2: la lista de siglas con guion es configuración del escenario, con `("FIN100-14",)` por defecto.
  - **HOJA-DE-RUTA:** sesión nueva **RC1b «Modo corregido en todo el motor»**, con su ficha. La 13b pasa a depender también de ella. La 13a queda lista sin decisiones pendientes. RC2, RC4 y RC5 llevan la nota «mejor tras RC1b», porque tocan los mismos archivos.
  - `CLAUDE.md` y ARQUITECTURA: la trampa de la normalización y la fila de `catalogo/` apuntan a la RC1b.
- Verificado (Linux, Python 3.13, Node 22): `cd backend && .venv/bin/python -m pytest`: 1014 pruebas pasan. `git diff --stat origin/main -- legacy backend tools/paridad/esperados`: vacío.
- Sigue: pueden empezar ya, sin pisarse en el código, **14b** (predicción), **RC1b** (motor) y **13a** (API). RC3 también está libre. RC2, RC4 y RC5, después de la RC1b.
- Bloqueado: nada para estas sesiones. Para la 13b faltan D3/V-14 y las preguntas de los SPEC de fotografia y resumen; para el despliegue, D5.

---
## 2026-12-15 · Samuel (revisión independiente de la Sesión 14b) · revision-sesion-14b
- Hecho:
  - Revisión del diff de la 14b (`main...sesion-14b-prediccion-salida`, `ebe715b`) contra `Prediccion.gs` y `ParametrosPrediccion.gs`, línea a línea, y en vivo con Node: un comparador fuera del repositorio corrió `ejecutarPrediccion_` sin modificar y el motor con 27 corridas hechas a mano, 61 validaciones y 12 textos de incompatibles (datos inventados). Detalle en specs/prediccion-salida/SPEC.md, «Revisión».
  - **H1, corregido (paridad).** Sin alumnos simulados (ALUMNOS vacío y sin ingresos con malla, o 0 réplicas sin validar), el original falla en Sheets al pedir un rango de 0 filas en `escribirAsignaciones_`, y el motor entregaba una predicción vacía. Ahora `generar_prediccion` lanza `ValueError` (mensaje del motor [PROP]). `hojaEscribible` lanza como Sheets con 0 filas o columnas y fuera de la hoja. Prueba `test_sin_alumnos_simulados_falla_como_en_sheets` (fallaba antes del arreglo), con el fixture nuevo `legacy_ejecutar_prediccion` (corre `ejecutarPrediccion_` completo con datos dados).
  - **H2, documentado.** La diferencia [PROP] de `validar_parametros` es solo con listas: con objetos el original da el mismo error. Pregunta 4 para el equipo.
  - **H3, V-20.** La explicación es correcta. Dos precisiones: se descartan de la fotografía porque la grilla no tiene esa asignatura, y en la simulación ocupan créditos sobrantes.
  - **H4.** La copia de `maxReal` (l. 117-130) es fiel: es igual al argumento real de `escribirResumen_`, capturado con un espía.
  - Pruebas nuevas: `test_corrida_en_vivo_como_node` (7 casos límite de JS en vivo; la de ausentes detecta un orden no estable que antes ninguna prueba veía) y `test_solo_ingresos_de_primer_ano_como_en_node`.
- Verificado (Windows, Python 3.13.14, Node 26.13.0):
  - `cd backend && .venv/Scripts/python -m pytest`: 1055 pasan (1044 + 11).
  - `node tools/paridad/generar-esperados.js`: G-01…G-21 sin cambios de contenido (`git diff --ignore-cr-at-eol --stat` vacío; fin de línea restaurado con `git checkout`). `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112.
  - `git diff --stat main -- legacy`: vacío.
- Sigue: PR de la 14b con esta revisión cuando lo pidan. Después, 13b (decide qué hace con el `ValueError` sin alumnos: SPEC prediccion-salida, pregunta 5) y 16h.
- Bloqueado: nada. Para el equipo: SPEC prediccion-salida, preguntas 4 y 5.

## 2026-12-14 · Samuel (Sesión 14b: predicción, réplicas y salida) · sesion-14b-prediccion-salida
- Hecho:
  - SPEC nuevo `specs/prediccion-salida/SPEC.md` (plan aprobado en modo plan). Decide: el texto del resumen se porta letra por letra (sin `toast` ni lock; los segundos los mide quien llama); el motor entrega a la API `generar_prediccion(...)` → `asignaciones` (A:B), `replicas` (R, V-11), `semilla`, `etiquetas`, `resumen` (encabezado, totales G:K, matriz), `texto`, `registro` (la línea del `Logger`) y `maxReal`; `matriz_prediccion` arma la entrada de `fotografia.cursos_por_alumno`.
  - Motor: `prediccion/salida.py` (bucle de N réplicas con un generador, ingresos sumados a `max_real`, A:B, totales y matriz), `prediccion/textos.py` (resumen, incompatibles con su redondeo de JS y coma, ausentes) y `validar_parametros` en `parametros.py` (`guardarParametrosPrediccion` sin guardar).
  - Avisos de la revisión 14a: `generar_prediccion` lee MALLAS y ALUMNOS en cada corrida (el `nivel` guardado no queda viejo; prueba con corridas seguidas) y `validar_parametros` corta antes del motor las listas y objetos que harían lanzar a `numero_js` [PROP: JS los convertiría con `Number`].
  - **V-20 [OBS]**: el sufijo de `OPT_4CR_n` sigue siendo un índice. Los optativos salen en A:B, no en totales ni matriz (no son etiquetas SI) y la fotografía los descarta (no tienen paralelo en el catálogo): no ocupan bloque ni cuentan para choques o ventanas. Va como pregunta 1 del SPEC y punto 4 de V-20.
  - No se reproduce [PROP]: las «filas fantasma» de `pfLeerPrediccion_` (lee hasta `getLastRow()`, que en una hoja chica incluye la matriz). El motor entrega solo A:B; el generador de esperados falla si un caso las tuviera.
  - Paridad: `fixtures/prediccion-a/grilla.json` (inventada, forma de escenario-b). `tools/paridad/esperados-prediccion-salida.js` corre `ejecutarPrediccion_` completo sin modificarlo sobre una planilla falsa (`hojaEscribible` registra cada `setValues`) y la fotografía antigua sobre su A:B: **G-18** (por defecto: 380 filas, matriz 25 × 25) y **G-19** (`N_SIMULACIONES` "3", ingresos 2,5 / XYZ / "10" / 0,3, semilla 99, 2 optativos); **G-20** (`textoIncompatibles_`) y **G-21** (`guardarParametrosPrediccion`, 29 entradas).
  - Pruebas: `tests/test_prediccion_salida.py` (26), igualdad estricta de punta a punta: predicción → `matriz_prediccion` → `cursos_por_alumno` → `construir_fotografia`.
  - Docs: INVENTARIO (5 filas a «con paridad»; resumen 102 / 202 / 134 / 95 / 4 = 537), ARQUITECTURA (fila `prediccion/`), HOJA-DE-RUTA (14b hecha; fichas 13b y 16h; V-20 punto 4; dos preguntas para el equipo), `tools/paridad/README.md`, `fixtures/prediccion-a/README.md` y README (estado).
- Verificado (Windows, Python 3.13, Node 22):
  - `cd backend && .venv/Scripts/python -m pytest`: 1044 pasan (1018 + 26). Las nuevas fallaban antes de portar. Mutaciones a mano detectadas: `round` de Python en el texto (3 fallas) y un generador nuevo por réplica (8 fallas).
  - `node tools/paridad/generar-esperados.js`: 21 archivos; G-01…G-17 sin cambios de contenido (en Windows solo cambia el fin de línea; se restauran con `git checkout`); G-18…G-21 iguales en dos corridas. `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112.
  - `git diff --stat main -- legacy`: vacío.
- Sigue: revisión independiente de la 14b en otro chat; PR cuando lo pidan. Después, 13b (usa `generar_prediccion`) y 16h.
- Bloqueado: nada. Para Ignacio: V-20 punto 4 (optativos en la fotografía). Para el equipo: SPEC prediccion-salida 2 y 3.

---

## 2026-12-14 · Felipe (revisión independiente de la Sesión 14a)
- Hecho:
  - Revisión del diff de la 14a contra `Prediccion.gs`, línea a línea, y en vivo con Node, con escenarios hechos a mano. Detalle en specs/prediccion/SPEC.md, «Revisión».
  - **H1, corregido.** `simular_alumno` usaba `ruido.get(clave) or 0`. Con un `RUIDO_PROB` guardado no numérico, el ruido es `NaN`: en JS `NaN || 0` da 0, en Python daba `nan`, y el alumno reprobaba siempre lo que cursa. Arreglo: `_o_cero`. Prueba `test_ruido_nan_vale_cero_como_en_js`, que fallaba antes del arreglo.
  - **H2, documentado.** Un parámetro guardado como lista u objeto hace lanzar a `numero_js` (decisión de motor-base), mientras el original lo convierte con `Number`. La ventana del original nunca lo guarda; la 14b o la 13b validan antes del motor.
  - **V-20.** La explicación de la sesión es correcta: el sufijo es un índice, nada limita a `_2` y «el resto ≤ 7» es una condición necesaria. Tres precisiones: `_4` existe si `N_OPTATIVOS` es 5; un ramo con semestre vacío o igual a 13 empata con los optativos y uno de semestre mayor que 13 va después; el prerrequisito puede aprobarse en la misma réplica.
  - HOJA-DE-RUTA: ficha de la 14b con dos avisos (nivel guardado en el alumno, validar parámetros) y 308 líneas.
- Verificado (Python 3.13.18, Node 22.23.5):
  - `pytest`: 939 pasan en la rama de la sesión y 940 con la prueba nueva.
  - `generar-esperados.js` sin cambios en `git status`; `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112.
  - `git diff --stat origin/main -- legacy`: vacío.
  - INVENTARIO: 106 + 188 + 144 + 95 + 4 = 537.
- Sigue: fusionar la 14a con esta revisión (PR cuando lo pidan) y la 14b.
- Bloqueado: nada.

## 2026-12-14 · Felipe (Sesión 14a: predicción, paridad y núcleo)
- Hecho:
  - SPEC nuevo `specs/prediccion/SPEC.md` (plan aprobado en modo plan). Módulo nuevo `backend/motor/prediccion/` con `parametros.py` (valores por defecto, `cargar_parametros` sin estado global), `lectura.py` (MALLAS y ALUMNOS desde sus filas, `carrera_de`, `numero_` con `parseFloat` de JS), `incompatibles.py` (pares de servicio que chocan siempre; `Incompatibles` en vez de variables globales) y `simulacion.py` (alumno, ingreso, `cursando_en_malla`, `contar_max_real` y `simular_replica`). `mulberry32_` es idéntica a `pfRandom_`: se usa `azar.mulberry32`.
  - Datos inventados `fixtures/prediccion-a/` (MALLAS, ALUMNOS y HorariosYSalas con las rarezas de lectura). `tools/paridad/cargar-prediccion.js` carga `Prediccion.gs` sin modificarlo; `esperados-prediccion.js` genera **G-13…G-17** (parámetros guardados y generador; lectura y `carreraDe_`; incompatibles, `max_real` y `cursandoEnMalla_`; una réplica por defecto; dos réplicas seguidas con ingresos, período par, 2 optativos y tope 20).
  - Pruebas: `test_prediccion.py` (G-13…G-17 con igualdad estricta y orden) y `test_prediccion_vivo.py` (60 escenarios al azar en vivo con Node, `numero_` y `carreraDe_`), con los fixtures `legacy_prediccion` y `legacy_prediccion_expr` y el apoyo `apoyo_prediccion.py`.
  - **Encargo de Ignacio (V-20), [OBS] confirmado en el código:** el sufijo de `OPT_4CR_n` es un **índice desde 0**, no la cantidad que falta. `leerMallas_` (l. 289-297) crea `OPT_4CR_0 … OPT_4CR_(N_OPTATIVOS−1)` en cada malla (`_0…_3` con 4) y `simularAlumno_` (l. 400-403) agrega `_0 … _(n−1)` a quien le faltan n (recortado a 4, descontando los OII en curso). `_0` es «el primer optativo que falta». El máximo `_2` observado no viene del código: los optativos van al final por prioridad (semestre 13), ocupan 4 créditos cada uno y con el tope de 23 un `_3` solo entra si el resto suma 7 créditos o menos; en G-16, X12 y X13 toman hasta `_3`. No se corrigió: va como pregunta 1 del SPEC y en V-20 (HOJA-DE-RUTA, HANDOFF §13).
  - Rarezas que se reproducen (SPEC): `opt_faltantes` decimal agrega un optativo más, `%` de JS con semestres negativos o decimales, `numero_` cambia solo la primera coma, nivel calculado en la primera réplica y guardado en el alumno, `null` guardado que se copia, orden de `Object.keys` con carreras numéricas, `sort` de V8 con `NaN` en la prioridad (semestre «Infinity»).
  - INVENTARIO: 22 filas de `Prediccion.gs` cambian (16 a «con paridad», 6 a «no migrar»); quedan 4 para la 14b. Resumen: 106 / 188 / 144 / 95. ARQUITECTURA (fila `prediccion/`), HANDOFF V-20, HOJA-DE-RUTA (14a hecha, ficha de la 14b, V-20), `tools/paridad/README.md`, `fixtures/prediccion-a/README.md`, `backend/CLAUDE.md` (fixtures nuevos) y README (estado).
- Verificado (Linux, Python 3.13.18, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 939 pruebas pasan (905 + 34).
  - `node tools/paridad/generar-esperados.js`: 17 archivos; G-01…G-12 sin cambios en el diff. `run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112.
  - Una vez, fuera de la suite: 1 000 escenarios al azar en vivo con Node, 0 diferencias (184 con `OPT_4CR_3`, 141 con reemplazos HOM, 57 con el TimSort de V8).
  - `git diff --stat main -- legacy`: vacío.
- Sigue: **14b** (bucle de réplicas, salida A:B, totales, matriz y resumen, y predicción → fotografía con R). Revisión independiente de la 14a en otro chat antes de fusionar. RC1, 11b, RC3 y RC5 siguen listas.
- Bloqueado: nada para la 14b. Para Ignacio: V-20 (preguntas 1 a 3 del SPEC de predicción).

---

## 2026-12-14 · Felipe (revisión independiente de la Sesión RC1)
Revisión de `git diff origin/main...origin/sesion-rc1-normalizacion-corregida`. `legacy/`, `tools/paridad/esperados/` y `tests/test_catalogo.py` no cambian.
- Hecho:
  - Modo antiguo: las cuatro funciones de main, las de la rama (sin `modo` y con `"antiguo"`) y `PF_Todo.gs` en Node coinciden en 3070 entradas (70 casos límite a mano y 3000 al azar). Sin diferencias.
  - Modo `"v09"`: las tablas del SPEC recalculadas a mano coinciden con el código; fuera del SPEC solo difiere lo que piden B-01…B-03 o el [PROP] del último guion, salvo los casos de H4.
  - Hallazgos H1 a H7 en la sección «Revisión» de specs/normalizacion-corregida. Corregidos: H1 (E1 contaba «unos 30» llamados y omitía `normalizar_paralelo` y `normalizar_curso`: son 39; corregido en el SPEC, CLAUDE.md y la HOJA-DE-RUTA), H2 (marcas [PROP] en HANDOFF R-NOR-02 y 03), H3 (`es_externo` en `"v09"` rechaza un texto como `servicio`, con prueba), H5 (fila y prueba de paralelos de 4 o más caracteres), H6 (líneas de `normalizacion.py`). Pregunta nueva I5 para Ignacio (H4). H7 anotado sin cambio.
  - INVENTARIO y ARQUITECTURA: de acuerdo con el código; sin cambios.
- Verificado (Linux, Python 3.13, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 951 pruebas pasan (948 + 3 de la revisión).
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js`: sin cambios. `comparar-handoff.js`: 112/112. `git diff --stat origin/main -- legacy tools/paridad/esperados backend/tests/test_catalogo.py`: vacío.
- Sigue: **13a**, tras las respuestas del equipo a E1 (ahora con la lista completa de llamados), E2 y V-02. Para Ignacio: I1 a I5.
- Bloqueado: nada nuevo.

---

## 2026-12-14 · Felipe (Sesión RC1)
Regla confirmada (V-09), no de paridad: `legacy/`, `tools/paridad/esperados/` y `tests/test_catalogo.py` no cambian.
- Hecho:
  - SPEC `specs/normalizacion-corregida/SPEC.md`: resuelve los tres [PROP] de specs/catalogo-normalizacion: (1) lista `siglas_con_guion`, hoy `("FIN100-14",)`; (2) fuera de la lista, el último guion separa el paralelo (B-02: `IER010-100` → `IER010`); (3) `MAT1002-X` → `MAT1002-01` con la marca de servicio aparte (`servicio=True` y conjunto para `es_externo`). Casos calculados a mano para B-01, B-02 y B-03, con `FIN100-1401` como error de datos.
  - `motor/catalogo/normalizacion.py` (285 líneas; la entrega decía 283, corregido en la revisión): modo `"v09"` con `leer_paralelo`, `LecturaParalelo`, `ParaleloInvalido(ValueError)`, `MODOS_NORMALIZACION`, `SIGLAS_CON_GUION` y un parámetro `modo` (por defecto `"antiguo"`) en `normalizar_paralelo`, `curso_desde_paralelo`, `es_externo` y `normalizar_curso`. Modo desconocido → `ValueError`. Reexportado en `motor.catalogo`. Ningún otro módulo cambia.
  - Pruebas nuevas `tests/test_catalogo_v09.py` (43): tablas del SPEC, errores de datos, servicio, modo desconocido, lista mal escrita y G-03 con `modo="antiguo"` explícito.
  - **Decisión del equipo (2026-12-14), no de Ignacio:** la app usa el modo corregido; el antiguo queda solo para las pruebas de paridad y para comparar con la app antigua. En el motor el antiguo sigue por defecto y la 13a pide `"v09"` explícito. Anotada en HANDOFF §13 (V-09 pasa a «Resuelto») y quitada de «Para el equipo» de la HOJA-DE-RUTA.
  - HANDOFF R-NOR-01…03 y §10 B-01…B-03, specs/catalogo-normalizacion, INVENTARIO (nota en las 4 filas; estados sin cambio: 128 / 172 / 144 / 89), ARQUITECTURA (fila `catalogo/` y A10), CLAUDE.md («Trampas conocidas») y HOJA-DE-RUTA (RC1 «Hecha», 13a «Lista» con el modo que debe pedir, preguntas nuevas).
- Verificado (Linux, Python 3.13.18, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 948 pruebas pasan.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112. `generar-esperados.js`: sin cambios.
- Sigue: **13a** (importación), que pide `leer_paralelo` / `modo="v09"`. Antes, el equipo decide **E1**: `construir_catalogo` y unos 30 llamados del motor todavía usan el modo antiguo, y la huella de vigencia no registra el modo; ¿se propaga en la 13a o en una sesión aparte? También E2 (dónde se edita la lista de siglas con guion) y V-02. Para Ignacio, menores con propuesta: I1 a I4 del SPEC. Falta la revisión independiente de esta sesión.
- Bloqueado: nada nuevo.

---

## 2026-12-14 · Felipe (revisión de la Sesión 11b)
- Hecho: revisión independiente de la Sesión 11b contra `PF_App.html` (`alternarA3`, `eliminarFuera`, `aplicarCambioSala`, `cambiarSala`, `intercambiarSalas`, `cambiarTipo`, `eliminarClase`, `invertirProfesores`, `abrirCambioSala`, la condición del botón de `pintarDetalleClase` y `deshacerUltimo`), desde `origin/sesion-11b-otras-ediciones` (`3b20c49`), mirando solo `git diff 589bd9d...origin/sesion-11b-otras-ediciones`. **Sin errores de paridad en lo alcanzable.** Detalle en `specs/otras-ediciones/SPEC.md › Revisión`:
  - H1 (caso límite, corregido): con `"__proto__"` entre los marcados de «fuera de la planilla», `eliminar_varios` lanzaba `NotImplementedError`; en JS `marcadosFuera["__proto__"] = true` no crea clave y `eliminarFuera` la ignora. Ahora el motor también (1 línea en `ediciones.py`).
  - H2 (pruebas, corregido): 2 mutaciones vivas por huecos (respaldo `entrada.sala` cuando `salasInfo` no tiene la columna; `trim` de JS frente a `strip` al invertir profesores). Pruebas nuevas contra Node.
  - H3 ([OBS], aviso): `eliminar_varios` confía en los grupos que recibe; la API (13c) y la RC4 los calculan con la grilla del mismo trabajo. Anotado en sus fichas.
  - Decisiones [PROP] de la sesión juzgadas: las 4 de acuerdo (tipo inválido → `ValueError`; grupos como parámetro; `se_puede_invertir`; imports dentro de las funciones, ciclo comprobado).
  - Comparador al azar propio fuera del repositorio: 250 cadenas (9 912 pasos) que mezclan las 9 ediciones, mover, agregar y deshacer (también con la pila vacía), con filas cortas, réplicas 0/`None`/1-3, con y sin mejora local, salas con el mismo nombre, PISCIS, A3, réplica eliminada, laboratorio dividido, la última clase dos veces seguidas y fuera de la planilla con claves repetidas y ausentes: iguales a Node en cada paso (grilla, fotografía, estado, `bloquesFoto`, pendientes y la pila entera, con orden de claves).
  - 22 mutaciones de la revisión: 18 detectadas por las pruebas de la sesión, 2 huecos (ahora detectados) y 2 equivalentes.
  - `tests/test_ediciones_revision.py` (3 pruebas). INVENTARIO sin cambios de estado; HOJA-DE-RUTA: 11b revisada, avisos H3 en RC4 y 13c.
- Verificado (Linux, Python 3.13, Node 22.23.5): `cd backend && .venv/bin/python -m pytest`: **933 pruebas pasan** (930 + 3). La de H1 falla con el código anterior. `node tools/paridad/run-tests-pf.js`: 292/0. `comparar-handoff.js` 112/112; `generar-esperados.js` sin cambios; `legacy/` y `tools/paridad/esperados/` sin cambios.
- Sigue: **la 11b tiene visto bueno** (fusionar su PR con esta rama, si el equipo la acepta). Después, en el carril Edición, RC2 o RC4.
- Bloqueado: nada. Siguen abiertas las preguntas 1-3 del SPEC otras-ediciones.

---

## 2026-12-14 ·Felipe (Sesión 11b · otras ediciones)
- Hecho:
  - Rama `sesion-11b-otras-ediciones` desde `main` (`589bd9d`). `specs/otras-ediciones/SPEC.md` (plan aprobado en modo plan): reglas [OBS], rarezas, mapeo de las globales, decisiones [PROP] y 3 preguntas.
  - Módulo nuevo `backend/motor/cambios/ediciones.py` (296 líneas; `pendientes.py` ya tenía 307), reexportado en `motor.cambios`: `cambiar_tipo` (cambio `actividad`, con la réplica), `alternar_a3` (`a3`), `eliminar_clase` (`eliminar` con reparto completo y, si era la última clase, `foto`), `eliminar_varios`/`eliminar_fuera` (`eliminarVarios`), `intercambiar_salas` (`intercambio`), `aplicar_cambio_sala`/`cambiar_sala` con `salas_mismo_bloque` (movimiento sin `tipo`, `reubicar: false`), `invertir_profesores` (`profesores`) y `se_puede_invertir` (la condición del botón del panel). Todas con las `aplicar_cambio` y `deshacer` de la Sesión 11, sin cambiarlas; nada muta lo recibido. `pfIntercambiarCeldas_` sigue «no migrar».
  - `eliminar_varios` recibe los grupos ya calculados: la RC4 le pasa los de su modo `"v21"`.
  - Diferencias con el HANDOFF (manda el código; preguntas en el SPEC y en HOJA-DE-RUTA): R-EDI-05, la condición «cátedra y taller con profesores distintos» es del botón, no de la función (con 3 nombres solo invierte los dos primeros); R-EDI-04, «quitar A3 devuelve `=D$1`» pasa al guardar, y pedir A3 no marca la réplica.
  - `tools/paridad/cargar-cliente.js`: opción `ediciones` (sin tocar `legacy/` ni el contexto de las Sesiones 11 y 12) y fixture `legacy_ediciones`.
  - INVENTARIO: 9 filas de `PF_App.html` de «pendiente (UI)» a «con paridad (Sesión 11b …)» con destino `cambios/ediciones.py` (`alternarA3`, `eliminarFuera`, `aplicarCambioSala`, `cambiarSala`, `intercambiarSalas`, `cambiarTipo`, `eliminarClase`, `invertirProfesores`, `abrirCambioSala`); resumen 128 / 181 / 135 / 89. ARQUITECTURA (fila `cambios/`), HOJA-DE-RUTA (11b hecha; RC2 y RC4 listas; fichas de RC2, RC4 y 13c ajustadas; 3 preguntas nuevas), `backend/CLAUDE.md` y `tools/paridad/README.md` (fixture nueva).
- Verificado (Linux, Python 3.13.18, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: **930 pruebas pasan** (905 + 23 en `test_ediciones.py` y `test_ediciones_vivo.py` + 2 de `test_motor_puro.py` por el módulo nuevo). Ninguna prueba ni esperado anterior cambió.
  - En vivo con Node, igualdad exacta con orden de claves en cada paso (grilla, fotografía, estado, `bloquesFoto`, pendientes y la pila entera): 10 cadenas al azar de ediciones, movimientos y deshacer (réplica, A3, profesores dobles, excluidas, PISCIS, sobrecupo, filas cortas), con las sugerencias aplicadas como `aplicarDistribucion(k)` y `aplicarSugerenciaSala(k)`, y casos dirigidos (última clase, orden de marcado, tipo desconocido con R 0/`None`, botón de invertir). Cada cadena termina deshaciendo todo.
  - 17 mutaciones a mano: 16 detectadas y 1 equivalente.
  - `node tools/paridad/run-tests-pf.js`: 292/0. `comparar-handoff.js` 112/112. `generar-esperados.js` sin cambios; `legacy/` y `tools/paridad/esperados/` sin cambios (G-11 igual).
- Sigue: una revisión de la 11b en otro chat (solo el cambio, el original y el criterio de paridad); después, en el carril Edición, **RC2** (o RC4). La 13c ya tiene las funciones de edición que necesita.
- Bloqueado: nada. Preguntas nuevas: SPEC otras-ediciones 1 y 2 (Ignacio) y 3 (equipo).

---

## 2026-12-14 · Felipe (respuestas de Ignacio y nueva planificación)
Solo documentación: no se cambió código, pruebas, `legacy/` ni `tools/paridad/esperados/`.
- Hecho:
  - **Respuestas de Ignacio del 2026-12-14** al documento «Consultas Sobre el proyecto» (Drive del equipo), anotadas con [CONF Ignacio 2026-12-14]:
    - HANDOFF §13: V-03, V-10, V-18 y V-19 resueltas; V-07, V-09 y V-12 resueltas en lo de Ignacio (queda una parte del equipo); V-04, V-11 y V-21 ampliadas; V-20 sigue parcial; V-06 sigue esperando el archivo. Ids nuevos: V-23 (ventanas) y V-24 (laboratorio en dos salas).
    - Reglas editadas en su lugar, con «Antes [OBS]» como referencia de paridad: R-NOR-01 a 03, R-CAT-01, R-FOT-04, R-MET-01 y 02, R-PRO-02, R-PRO-07 (nueva: carga del profesor), R-MOV-04, 05, 09 y 11, R-DIA-07, §2.2, §7.1, §9.1 y §10 (B-01, B-02, B-03, B-05, B-06, B-15, B-22, B-23).
    - 8 SPEC con sus preguntas marcadas «Respondida (2026-12-14)»: cambios, catalogo-grilla, catalogo-normalizacion, diagnosticos-exportar, fotografia, metricas, movimientos y vigencia-recursos.
    - INVENTARIO: 23 filas con la nota «Decisión 2026-12-14». Ningún estado cambia (128 / 172 / 144 / 89).
    - Las dos sugerencias de Ignacio para decisiones del equipo (V-02 y D2/V-13) quedaron como [PROP], no como decisión.
  - **Lecturas del equipo, no palabra de Ignacio** (marcadas [PROP]): «el administrador» de V-07 es el rol de coordinación; en V-03 se sigue con la tabla de §9.1; en V-19 siguen como propuesta «sin ayudantías ni réplicas» y «el laboratorio dividido cuenta una vez».
  - **[OBS] Diferencia por confirmar en V-20:** Ignacio dice que el sufijo de `OPT_4CR_n` es la cantidad de optativos que faltan; una lectura rápida de `Prediccion.gs` (l. 289 y 400-403) sugiere que es un índice (a quien le faltan n se le agregan `_0` … `_(n−1)`) y que la cantidad es el parámetro `N_OPTATIVOS` (4). Lo confirma la Sesión 14a.
  - **HOJA-DE-RUTA reescrita** para trabajar con una sesión por chat: cómo se empieza y se cierra una sesión, tabla de sesiones con carril, dependencias y estado, y una ficha por sesión (alcance, qué decide el SPEC, qué leer antes y criterio de cierre). Cambios de plan:
    - La predicción (14a, 14b) pasa a ser requisito del flujo completo, porque la hoja PREDICCION no se importa (V-04).
    - La Sesión 13 se divide en 13a (importación), 13b (escenario y consultas), 13c (edición, guardar y exportar) y 13d (ingreso y roles).
    - Sesiones nuevas de «regla confirmada», como modo aparte: RC1 (normalización corregida), RC2 (movimientos: clave protegida y laboratorio en dos salas), RC3 (ventanas), RC4 (reservas), RC5 (profesor por actividad) y RC6 (carga del profesor). Además, «Rendimiento».
    - La interfaz queda en 16a a 16i, una pantalla por sesión.
  - ARQUITECTURA: A9 (la predicción la genera siempre la app y guarda R) y A10 (las reglas confirmadas entran como modo aparte); A3, A5, A7, A8, D2 y D5 al día; fila nueva `carga.py`.
  - `CLAUDE.md`: cómo empieza una sesión en un chat nuevo, qué se actualiza al cerrar, V-09 ya respondida y la regla del modo aparte. También `frontend/CLAUDE.md`, la skill `portar-funcion`, la plantilla de SPEC, el README (estado y comandos reales), `fixtures/README.md` y `tools/paridad/README.md`, que citaban secciones o pendientes que ya no existen.
  - `backend/CLAUDE.md`: el párrafo «Ya portado» (3,4 KB) repetía la tabla «Módulos del motor» de ARQUITECTURA. Ahora enlaza esa tabla y conserva solo lo que no estaba en ella: de dónde se importa cada subpaquete y sus dos excepciones, los escenarios de `tests/apoyo_*.py`, los equivalentes de JS y los ayudantes de ocupación. El archivo baja de 9,2 a 7,4 KB. Desde ahora, al cerrar una sesión se actualiza la tabla de ARQUITECTURA y no ese párrafo.
- Verificado (Linux, Python 3.13.18, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 905 pruebas pasan.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112. `generar-esperados.js`: sin cambios.
  - `git diff --stat main -- legacy backend tools/paridad/esperados`: solo `backend/CLAUDE.md`.
- Sigue: tres sesiones pueden empezar ya, una por carril: **11b** (otras ediciones), **RC1** (normalización corregida) y **14a** (predicción). RC3 y RC5 tampoco dependen de nada. Para el equipo, antes de la 13a: V-02; antes de la 13b: D3/V-14; para el despliegue: D5.
- Bloqueado: V-06 (falta el script de scraping) y lo que queda de V-20 (dónde se configura la cantidad de optativos por carrera). Ninguna frena las sesiones que siguen.

---

## 2026-12-13 · Felipe · resumen semanal (09-12 al 13-12)
Resumen ejecutivo de la semana para el documento del grupo. Solo documentación: no se cambió código ni se corrieron pruebas.
- **En qué estamos:**
  - Global: el motor en Python ya replica 172 de las 300 funciones del código antiguo, con 905 pruebas en verde. Faltan la interfaz y la importación.
  - Felipe: comparación con el código antiguo, vigencia y recursos, y movimientos (sesiones 1, 2, 9 y 10). Sigue: Proxima sesión.
  - Sofía: catálogo, grilla y métricas de choques (sesiones 5 y 6). Sigue: Proxima sesión.
  - Samuel: base del motor, resumen, cambios y diagnósticos (sesiones 3, 4, 8, 11 y 12). Sigue: otras ediciones (11b) o API e importación (13).
  - Bloqueado: respuestas de Ignacio (V-07, V-10, V-19) y datos del servidor.
- **Qué problema resuelve:** la coordinación de Ingeniería Informática (PUCV) arma los horarios: bloque, sala y profesor de cada paralelo. La app reemplaza la versión en Google Sheets. Estima cuántos alumnos tendrían choques y muestra el efecto de mover una clase antes de aplicarlo.
- **Cómo probarla** (por ahora solo el motor; Python 3.12 o más y Node 22 o más):
  1. Clonar el repositorio y entrar a `backend/`.
  2. Correr `pip install -e ".[dev]"`.
  3. Correr `pytest`, que compara el motor nuevo con el antiguo.
  4. Leer `specs/<funcionalidad>/SPEC.md` para ver qué hace cada parte.
- **Qué feedback buscamos:**
  - Si migran desde Apps Script, ¿cómo comprueban que el resultado es el mismo?
  - ¿Qué va en la primera pantalla: la semana con sus choques o mover una clase?
  - Verificar todos los destinos tarda unos 18 s. ¿Es aceptable?
- **Decisiones importantes:**
  - Angular + FastAPI, sin base de datos (Ignacio).
  - El motor corre en un servidor propio. Se descartan Pyodide y un motor en TypeScript.
  - Se migra todo (A–G), sin datos reales en el repositorio.
  - El motor es lógica pura y se valida contra el código antiguo.
  - Las rarezas antiguas se reproducen. Las correcciones van como modo aparte.
  - Se importa la planilla actual en XLSX, leída por encabezado y con informe de validación.
  - Al mover una clase se prueban las dos formas: repartir de nuevo y mover solo a los afectados.

---

## 2026-12-11 · Samuel Astudillo · revision-sesion-12 (revisión de la Sesión 12)
- Hecho: revisión independiente de `git diff 85b1bad...origin/sesion-12-diagnosticos` contra legacy/ y el criterio de paridad; rama `revision-sesion-12` desde `origin/sesion-12-diagnosticos` (`49ac619`). Hallazgos H1-H10 en la sección «Revisión» de specs/diagnosticos-exportar/SPEC.md:
  - **H1 (paridad, corregido):** `choques_de_malla_todos` lanzaba `NotImplementedError` con 64 choques de malla o más y un semestre que no es número (dos «Electivo» que chocan bastan). Módulo nuevo `motor/timsort_v8.py` (393 líneas), que porta el TimSort de V8: 456/456 listas iguales a Node 26. [OBS] Sin un orden, el resultado depende de la versión de V8: las pruebas usan valores escritos.
  - **H2 (paridad, corregido):** el `total` de `combinaciones` pasado 2^53 difería de JS (R2-H3).
  - **H3 (convención, corregido):** `seleccion["salas"]` con columnas `int` no marcaba ninguna sala.
  - **H4 (pruebas):** 5 huecos que las mutaciones dejaban vivos (tope 20, asignatura sin semestre, «OII» en medio, «cap» en medio del nombre, «RESERV» en medio en el modo `"v21"`).
  - H5: la afirmación del SPEC sobre `a < b ? -1 : 1` con repetidos es correcta; precisada en backend/CLAUDE.md. H6 y H9: [OBS] sin corregir. H7 y H8: documentación (los 22 ayudantes en el SPEC, las 3 preguntas, ARQUITECTURA, notas del INVENTARIO). H10: los modos `"v07"` y `"v21"` están bien y el antiguo sigue por defecto.
  - Los estados del INVENTARIO no cambian: 128 / 172 / 144 / 89 / 0.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: **905 pruebas pasan**, ninguna omitida (Python 3.13.14, Node 26.13.0 con V8 14.6, Windows). Nuevas: 19 en `test_diagnosticos_revision.py` (las de H1, H2 y H3 fallan con el código anterior) y 2 de `test_motor_puro.py`. Ningún esperado ni prueba anterior cambió.
  - Comparador al azar fuera del repositorio: 300 grillas chicas y 60 grandes (hasta 140 choques de malla), con semestres, textos y salas raros y R 0/1/3/20, sin diferencias con Node; antes de H1, 19 de las 60 grandes lanzaban.
  - 32 mutaciones propias: las pruebas de la sesión detectaban 23; con las de la revisión se detectan 31 (la que queda viva es equivalente).
  - `node tools/paridad/run-tests-pf.js`: 292/0. `generar-esperados.js` sin cambios de contenido (solo los fines de línea, restaurados); `comparar-handoff.js` 112/112; `legacy/` sin cambios.
- Sigue: PR de `revision-sesion-12` hacia `sesion-12-diagnosticos` cuando Samuel lo pida; luego la Sesión 11b o la 13. Para la API (13): marcar PROF en `campos` como `mostrarTabla` (H6) y validar los tipos al importar (H9).
- Bloqueado: lo mismo que en la Sesión 12 (V-07 nuevo, V-10, V-19 y HANDOFF §4.6 esperan a Ignacio).

---

## 2026-12-11 · Samuel Astudillo · sesion-12-diagnosticos (Sesión 12 · diagnósticos y exportar)
- Hecho:
  - Antes de empezar, `main` no tenía `backend/motor/cambios/`: con autorización de Samuel se fusionaron los PR #15 y #16 (CI en verde) y la rama salió de `main` (`85b1bad`). La 12 se adelanta a la 11b porque no depende de ella (anotado en la HOJA-DE-RUTA).
  - `specs/diagnosticos-exportar/SPEC.md` (plan aprobado en modo plan): reglas R-DIA y R-EXP [OBS], mapeo de las globales del navegador a parámetros (amplía el de specs/cambios; `salas_info` es el de la grilla cargada, aviso H5), decisiones [PROP], V-21 y V-07 como modos aparte, 3 preguntas y «Entrega».
  - Subpaquetes `backend/motor/diagnosticos/` (8 módulos) y `backend/motor/exportar/` (2), `cambios/guardado.py` y `catalogo.numero_columna`. **57 funciones con paridad**, partes A, B y C completas (no hace falta una 12b):
    - A: `pfCombinaciones_` (G-12 completo), `pfPorQueReparto_`, `pfDiagnosticoReparto_`, las 5 de horas y MALLAS y `pfColorPorSeveridad_` (al motor como `severidad`); `pfAjustarMatriz_` a «no migrar» (solo devuelve colores y notas a la hoja).
    - B: choques de malla (4), fuera de la planilla (2), `paralelosSinHorario` y `horasFaltantes` (no repiten `pfParalelosSinHorario_`), conflictos de profesores (3), A3, salas propias, distribución y sobrecupo; `celdasCambiadas` y `marcasA3Cambiadas` a `cambios/guardado.py` (paquete de «Guardar»).
    - C (V-16): textos de ResumenHorarios, la tabla de horarios, «una sola tabla» y la semana como filas de texto; el archivo es de la Sesión 13.
    - 22 ayudantes del navegador (semestre, carreras, `armarSalas` completo como `info_salas`, A3, siglas, selección…) pasan de interfaz al motor porque los diagnósticos y la tabla los necesitan.
    - Sin HTML en el motor: `texto_choque_malla` devuelve `{texto, resaltados}`.
    - Modos aparte, el antiguo por defecto: `"v21"` (las celdas «RESERV…» son bloqueos de sala: `bloqueos_de_sala`) y `"v07"` (conflictos con `codigo` y `tipo` duro/blando, sin cambiar el orden).
  - `tools/paridad/cargar-cliente.js`: `cargarCliente({ diagnosticos: true })` carga además las funciones y constantes de los diagnósticos y exportar, sin tocar el contexto de la Sesión 11; fixture `legacy_diagnosticos`.
  - INVENTARIO: 58 filas (57 con paridad, 1 «no migrar») con destino exacto; resumen 128 pendientes del motor o la API, 172 con paridad, 144 de interfaz, 89 «no migrar», 0 «revisar»; siguen las notas «Decisión 2026-12-10». De las 38 filas de PF_Io «(revisar destino)», solo `pfNumeroColumna_` era de exportar; las otras 37 quedan para la 13. HOJA-DE-RUTA (12 hecha, 11b siguiente, 13 ajustada, preguntas del SPEC), ARQUITECTURA, `backend/CLAUDE.md` y `tools/paridad/README.md` al día.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: **884 pruebas pasan**, ninguna omitida (Python 3.13.14, Node 26.13.0, Windows). Nuevas: 49 en `test_diagnosticos_pf.py`, `test_diagnosticos_vivo.py`, `test_diagnosticos_modos.py` y `test_exportar.py`, y 26 de `test_motor_puro.py`. Ninguna prueba ni esperado anterior cambió.
  - G-12 `combinaciones` con `==` y con el orden de las claves desde el catálogo de Python; `salasLibres` sigue pasando. Los asertos de runTestsPF de estas funciones, portados a pytest. En vivo con Node: 6 grillas inventadas y el escenario B (todos los diagnósticos, réplicas 1/3/20, reservas, A3 dobles, laboratorios en dos salas, profesores «A, B», salas propias y sobrecupo), 3 filtros de carreras, una grilla grande con 176 choques de malla y la exportación con 8 selecciones.
  - 16 mutaciones a mano: 15 detectadas; la viva llevó a una prueba nueva.
  - `node tools/paridad/run-tests-pf.js`: 292/0. `generar-esperados.js` sin cambios (solo los fines de línea de Windows, restaurados); `comparar-handoff.js` 112/112; `legacy/` sin cambios.
  - **Rendimiento** (D2/V-13, sin optimizar), Python / Node: escenario B en 1 ms o menos. Grilla grande (129 paralelos, 900 alumnos): `choques_de_malla_todos` 8 / 1 ms, `conflictos_de_profesores` 1 / 0 ms, reparto y frase de todas las asignaturas 54 / 14 ms.
  - GitHub Actions, push de `706b8e6`: ejecución 48878650188, los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
- Sigue: una revisión de la Sesión 12 en una sesión nueva (solo el cambio, el original y el criterio de paridad); luego la **Sesión 11b** (otras ediciones) o la 13. Preguntas nuevas en specs/diagnosticos-exportar (V-21: qué textos bloquean, y si el bloqueo se exporta o se borra en lote).
- Bloqueado: lo nuevo de V-07 (clave protegida, destino deshabilitado), V-10 y V-19 sigue esperando a Ignacio; también la pregunta de HANDOFF §4.6 (choques de profesor importados). La paridad no depende de ellas.

---

## 2026-12-11 · Samuel Astudillo · revision-sesion-11 (revisión de la Sesión 11)
- Hecho: revisión independiente de la Sesión 11 (PR #15) contra `PF_Todo.gs` y `PF_App.html`, desde `origin/sesion-11-cambios` (`94b5139`), mirando solo `git diff 0792744...origin/sesion-11-cambios`. **Sin errores de paridad.** Detalle en `specs/cambios/SPEC.md › Revisión`:
  - H1 (corregido): `mover_en_grilla` y `deshacer` escribían en la grilla recibida si el índice de fila llegaba decimal (`3.0`); el resultado ya era el de JS. `grilla.escribir_en_copia` y 2 pruebas.
  - H2 (documentación, corregido): el SPEC y HOJA-DE-RUTA decían que la disponibilidad aceptada va a «Disponibilidad Agregados»; el código la pone en la columna donde la sigla ya aparece o en «Disponibilidad». Firmas de `agregar_disponibilidad` y `contexto_de_trabajo` corregidas en el SPEC; pregunta 1 reformulada para el equipo.
  - H3 (pruebas, corregido): la prueba «en vivo» de `pfOpcionesSala` nunca lo llamaba, y los textos de `validar_mover` no se comparaban con `pfMoverParalelo`. Prueba nueva con la hoja simulada en Node (888 casos).
  - H4 (pruebas, corregido): 3 mutaciones vivas por huecos (réplicas 0 en el cambio `foto`, `ventanaIdeal` ≠ 4, salas con el mismo nombre). Pruebas nuevas contra Node.
  - H5 ([OBS], documentado): `destino` −1 llega a la fila de encabezados («… en undefined undefined …», igual que el original); `salasInfo` se arma una vez al cargar, así que `nombres_sala` es el de la grilla cargada (tras mover una A3 los nombres de la grilla nueva cambian).
  - Comparador al azar fuera del repositorio: 106 cadenas (740 pasos) de mover, agregar y deshacer con filas cortas, réplicas, A3, laboratorios divididos, salas PISCIS, réplicas 0/`None` y `ventanaIdeal` 2/4/6, iguales a Node con orden de claves; `validar_mover`/`opciones_sala` contra el panel en 3 729 casos, 0 diferencias.
  - 22 mutaciones de la revisión: 15 detectadas por las pruebas de la sesión, 4 huecos (ahora detectados) y 3 equivalentes.
  - `tests/test_cambios_revision.py` (9 pruebas). INVENTARIO: solo la nota de `pfOpcionesSala` (ningún estado cambia).
- Verificado: `cd backend && .venv/Scripts/python -m pytest -rs`: **809 pruebas pasan**, ninguna omitida (800 + 9 de `test_cambios_revision.py`; Python 3.13.14, Node 26.13.0, Windows). Las 2 de H1 fallan con el código anterior. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js` 112/112; `generar-esperados.js` sin cambios; `legacy/` y `tools/paridad/esperados/` sin cambios. PR #16 (`revision-sesion-11` → `sesion-11-cambios`): GitHub Actions, ejecución 48860819382, los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
- Sigue: **la Sesión 11 tiene visto bueno** (fusionar el PR #15 con esta rama, si el equipo la acepta). Avisos para la 11b y la 13: (1) la API pasa `nombres_sala` de la grilla cargada, no de la de ahora (H5); (2) la API convierte los ids con `int` y valida 0…34, también −1; (3) tras deshacer una regeneración, la configuración del escenario debe seguir a `trabajo["busquedaLocal"]` (la app cambia `cfg.usarBusquedaLocal`); (4) quien guarde la caché de «antes» (`simBase`) la invalida con cada cambio de la grilla; (5) las ediciones de la 11b escriben con `escribir_en_copia`/`aplicar_cambio`; si alguna crea `reubicados` en una entrada de deshacer, recuerda que en JS `aplicarMovimiento` guarda `ctx.fotografia` sin copiar y `deshacerUltimo` la muta (el motor copia).
- Bloqueado: lo nuevo de V-07, V-10 y V-19 sigue esperando a Ignacio; la pregunta 1 del SPEC (dónde va la disponibilidad aceptada) espera al equipo.

---

## 2026-12-11 · Samuel Astudillo · sesion-11-cambios (Sesión 11 · cambios)
- Hecho:
  - Carpeta al día con `origin/main` (`0792744`) y rama `sesion-11-cambios`. `specs/cambios/SPEC.md` (plan aprobado en modo plan): reglas [OBS], rarezas, mapeo de las variables globales del navegador a parámetros, decisiones de traducción [PROP], tipos de cambio ahora/después y 3 preguntas.
  - Subpaquete `backend/motor/cambios/` (`grilla`, `mover`, `simulacion`, `pendientes`, `nuevo`; de 125 a 311 líneas). **21 funciones con paridad:** PF_Mover (con `pfSalasLibres_`, que entra aquí con la parte `salasLibres` de G-12; `combinaciones` sigue en la 12), PF_Nuevo, `moverEnGrilla`, la verificación completa (`simularCompleto`, `simularDestino`, `simularAgregar`, `estimarAgregar`, `grillaConClase`), `repartirDeNuevo` y la lógica de `aplicarMovimiento`, `agregarClase` y `deshacerUltimo`. El «trabajo» (grilla, fotografía, estado, `bloquesFoto`, pendientes y pila de deshacer) es el estado de la app; `aplicar_cambio` y `deshacer` no mutan lo que reciben.
  - Avisos de la revisión de la Sesión 10: (1) `contexto_de_trabajo` vuelve a armar los recursos sobre la grilla nueva; (2) H2 inalcanzable (el catálogo deduplica), con prueba; (3) `recursos.conflictos_con_codigo`, que ahora usa `movimientos/detalle.py` (G-09/G-10 sin cambios); (4) ids numéricos, la conversión va a la API; (5) G-11 desde la verificación completa.
  - **Parte D (V-07 confirmado), modo `"v07"`; el antiguo sigue por defecto:** `validar_mover` con las validaciones duras de R-MOV-10 en el orden de `pfMoverParalelo` (su fila sigue «no migrar»); «ya hace clases ahí» bloquea y «no disponible» avisa; `agregar_disponibilidad` lo acepta como Cambio con deshacer. Sin la clave protegida ni el destino deshabilitado.
  - `tools/paridad/cargar-cliente.js` y el fixture `legacy_cliente`: ejecutan funciones de `PF_App.html` en Node con las globales inyectadas, sin tocar `legacy/`.
  - Rarezas nuevas [OBS]: −1 da la fila de encabezados; el orden de las claves de `bloquesPorParalelo` difiere entre las dos formas de A8; con un laboratorio dividido «solo a los afectados» quita el bloque y «repartir de nuevo» lo conserva (pregunta 3 para Ignacio).
  - INVENTARIO: 21 filas a «con paridad (Sesión 11: …)» con destino `cambios/<módulo>.py`; resumen 162 pendientes del motor o la API, 115 con paridad, 166 de interfaz; siguen las notas «Decisión 2026-12-10». HOJA-DE-RUTA (11 hecha, 11b siguiente, 12 y 13 ajustadas), ARQUITECTURA (`cambios/`, A8), `backend/CLAUDE.md` y `tools/paridad/README.md` al día.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: **800 pruebas pasan**, ninguna omitida (Python 3.13.14, Node 26.13.0, Windows). Nuevas: 52 en `test_cambios*.py` y 12 de `test_motor_puro.py`; ninguna prueba ni esperado anterior cambió.
  - G-11 con `==` y con el orden de las claves (con y sin mejora local) y G-12 `salasLibres`, desde el motor de Python. En vivo con Node: 35 destinos × salas en 3 grillas con réplica, A3 y destino ocupado; simulaciones en 4 configuraciones y el escenario B; 5 cadenas de movimientos y deshacer paso a paso; agregar clase existente y nueva; la entrada de una regeneración; PF_Mover y PF_Nuevo con filas raras, huecos y repetidos.
  - 17 mutaciones a mano: 16 detectadas (6 tras agregar pruebas) y 1 equivalente.
  - `node tools/paridad/run-tests-pf.js`: 292/0. `generar-esperados.js` sin cambios; `comparar-handoff.js` 112/112; `legacy/` sin cambios.
  - **Rendimiento** (D2/V-13, sin optimizar), una verificación completa: escenario B 1 ms en Python y menos de 1 ms en Node; 2 000 alumnos 0,53 s / 0,12 s (con / sin mejora local) en Python y 0,069 s / 0,015 s en Node. «Verificar todos» son hasta 34: unos 18 s en Python y 2,3 s en Node.
  - GitHub Actions: el primer push (`66b2537`) falló con Node 22 en `pfParalelosSinHorario_` con un número `NaN` (H8: el estándar no fija ese orden). Ese caso pasó a valor escrito (`f9ba705`); ejecución 48855248137: los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
- Sigue: una revisión de la Sesión 11 en una sesión nueva (solo el cambio, el original y el criterio de paridad); luego la **Sesión 11b** (otras ediciones, R-EDI) o la 12. Preguntas nuevas en specs/cambios (dónde va la disponibilidad aceptada, dónde corre «Verificar todos», laboratorio dividido).
- Bloqueado: lo nuevo de V-07 (clave protegida, destino deshabilitado), V-10 y V-19 sigue esperando a Ignacio. La paridad no depende de ellas.

---

## 2026-12-11 · Felipe · (revisión de la Sesión 10)
- Hecho: revisión independiente de la Sesión 10 contra `PF_Todo.gs` (desde `origin/sesion-10-movimientos`, `b59848a`; `main` ya la tenía fusionada en `373a2da`, mismo árbol). Sin errores de paridad. Detalle en `specs/movimientos/SPEC.md › Revisión`:
  - H1: la nota de HANDOFF §5.4 y la lista de diferencias del SPEC eran inexactas (la memoria por `firma` no es una diferencia; faltaban el orden UTF-16 de la firma y `limite || 10`). Corregidas.
  - H2 [OBS]: con un bloque repetido en la lista de un paralelo, el original rompe el invariante incremental == recálculo (el motor lo reproduce). Inalcanzable desde el catálogo; prueba que lo fija.
  - H3: 4 mutaciones nuevas vivas (mejor destino con todos los destinos en conflicto, cortes por defecto de 8 filas, orden UTF-16 de `cambios_desde_foto`): 3 pruebas nuevas contra Node en `tests/test_movimientos_revision.py`.
  - H4: 3 docstrings públicos no decían que un id en texto lanza `TypeError`. Agregado.
  - Comparador diferencial propio en `tools/paridad/diferencial-movimientos/` (con README): 160 escenarios inventados, 54 005 llamadas (383 192 sugerencias), 0 diferencias reales y 2 H8 (destino `NaN` reubicando); invariante en 3 273 pasos de cadenas, en Python y en Node.
  - Decisiones [PROP]: ids numéricos coherentes con las Sesiones 7-9 (solo la API podría entregar texto: convierte con `int`, como `Number(p.destino)`); `pfResumenTrasMovimiento_` bien en esta sesión; la parte B solo implementa lo confirmado.
  - 24 mutaciones de la revisión: 21 detectadas y 3 equivalentes. Rendimiento comprobado (2 000 alumnos: 0,148 s / 1,255 s en Python). INVENTARIO y HOJA-DE-RUTA sin cambios (ningún estado cambia).
- Verificado: `cd backend && .venv/bin/python -m pytest -rs`: 736 en verde, ninguna omitida (Python 3.13.18, Node 22.23.5, Linux). runTestsPF 292/0, `comparar-handoff.js` 112/112, `generar-esperados.js` sin cambios, `legacy/` y `tools/paridad/esperados/` sin cambios. GitHub Actions (ejecución 48734434410, `5ad8d58`): los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
- Sigue: **Sesión 11 (cambios, G-11) con visto bueno.** Avisos: (1) tras aplicar de verdad, volver a armar los recursos (`construir_recursos`); (2) si el paralelo nuevo o un cambio pueden dejar bloques repetidos en un paralelo, deduplicarlos al aplicar (H2); (3) para bloquear «ya hace clases ahí» en la validación (V-07 confirmado), mejor que `recursos` devuelva los conflictos con su código que mantener la copia de `detalle.py`; (4) la API convierte los ids de bloque con `int` y valida 0…34 antes de llamar al motor; (5) G-11 se arma con la verificación completa (R-MOV-06), no con la estimación incremental.
- Bloqueado: lo nuevo de V-07, V-10 y V-19 sigue esperando a Ignacio.

---

## 2026-12-11 · Felipe · (Sesión 10 · movimientos)
- Hecho:
  - `specs/movimientos/SPEC.md` (plan aprobado en modo plan). Reglas R-MOV-01…05 [OBS], rarezas, diferencias con el pseudocódigo de HANDOFF §5.4 (se agregó una nota en §5.4: manda el código), decisiones de traducción [PROP], los 6 avisos de la revisión de la Sesión 9 resueltos y 3 preguntas.
  - **Parte A (paridad):** subpaquete `backend/motor/movimientos/` (`estado`, `incremental`, `aplicar`, `sugerencias`, `analisis`; de 128 a 244 líneas). 19 funciones con paridad: las 12 del núcleo (las dos formas de `pfAplicarMovimiento_`), las 6 del análisis del paralelo y `pfResumenTrasMovimiento_`, que **entra aquí** [PROP] (aviso 6). Reutiliza sin cambiarlos `asignar_alumno`, `metricas`, `construir_recursos`/`conflictos` y `armar_resumen`.
  - Avisos de la revisión: la clave de configuración es `bloquesProtegidos` (no existe `clavesProtegidas`); `ordenar_v8` con `total=True` solo sin `NaN`; ids de bloque numéricos (un texto lanza `TypeError`, decisión [PROP]); rearmar los recursos tras aplicar de verdad queda para la Sesión 11.
  - **Parte B (opcional, hecha):** `motor/movimientos/detalle.py` con `conflictos_detallados` y `sugerencias_detalladas`: «ya hace clases ahí» duro, «no está disponible» y la clave protegida blandos (lo confirmado de V-07). No cambia `sugerencias` ni el orden; no se implementan los modos de la clave protegida ni el destino deshabilitado (esperan a Ignacio).
  - Hallazgo al comparar con Node: `bloques_con_movimiento` copiaba el dict en el orden de Python y JS pone primero las claves numéricas (inalcanzable desde el catálogo; corregido). [OBS] Un alumno que repite un paralelo cuenta dos veces en `choques_del_paralelo`.
  - INVENTARIO: 19 filas a «con paridad (Sesión 10: …)» con destino `movimientos/<módulo>.py`; resumen 180 pendientes del motor o la API y 94 con paridad; siguen las 27 notas «Decisión 2026-12-10». ARQUITECTURA, `backend/CLAUDE.md` y HOJA-DE-RUTA al día.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **732 pruebas pasan**, ninguna omitida (667 + 16 de `test_movimientos.py` + 27 de `test_movimientos_vivo.py` + 8 de `test_movimientos_detalle.py` + 14 de `test_motor_puro.py` sobre los módulos nuevos). Python 3.13.18, Node 22.23.5, Linux.
  - G-09 y G-10 iguales con `==` y con el orden de las claves, desde la fotografía, el catálogo y los recursos de Python. Los asertos de runTestsPF de estas funciones están en pytest (salvo l. 6258, que compara con la caché de Sheets: Sesión 13). Las pruebas de la Sesión 6 (`test_metricas_fo.py`) comparan ahora el incremental y `metricas_tras_mover` de Python con el recálculo de Python y con Node.
  - En vivo con Node: los 35 destinos de todos los paralelos del escenario B (3 configuraciones) y de 6 grillas inventadas (sin y con reubicar, profesor supuesto, claves protegidas distintas), una grilla de 2 000 alumnos, externos, sin alumnos, choques triples, destinos fuera de rango y orígenes ajenos. Fuera del repositorio, 25 grillas más: 3 364 llamadas a `pfSugerencias_`, 0 diferencias. Invariante incremental == recálculo en 8 × 60 movimientos al azar: se cumple siempre.
  - 22 mutaciones a mano: 21 detectadas (2 tras agregar pruebas) y 1 equivalente.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js` sin cambios; `comparar-handoff.js` 112/112; `legacy/` sin cambios.
  - También con Python 3.12.3 a mano: 732 en verde. GitHub Actions (ejecución 48725931372, `5129e08`): los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
  - **Rendimiento** (D2/V-13), sugerencias de 35 destinos: escenario B 3,2 ms / 8,7 ms (sin / con reubicar) en Python y 0,5 / 1,3 ms en Node; 2 000 alumnos (208 inscritos) 0,14 s / 1,24 s y 0,011 / 0,16 s; 6 000 alumnos 0,49 s / 3,3 s y 0,031 / 0,43 s. Reubicando, el 84 % está en `asignar_alumno` (Sesión 7). No se optimizó.
- Sigue: **Sesión 11 (cambios, G-11)**: aplicar, validar y deshacer; paralelo nuevo; verificación completa (la otra forma de A8); rearmar los recursos tras aplicar; de V-07, el bloqueo confirmado en la validación y la disponibilidad agregada como Cambio. Antes, una revisión de la Sesión 10 en una sesión nueva. Preguntas nuevas en el SPEC movimientos (orden de los bloqueados, rama `guardado`, D2).
- Bloqueado: lo nuevo de V-07 (clave protegida, destino deshabilitado), V-10 y V-19 sigue esperando a Ignacio. La paridad no depende de ellas.

---

## 2026-12-11 · Felipe · (revisión de la Sesión 9)
- Hecho: revisión independiente de la Sesión 9 sobre `main` (`c68146c`) contra `PF_Todo.gs`. Sin hallazgos; no se cambió código. Detalle y avisos para la Sesión 10 en `specs/vigencia-recursos/SPEC.md › Revisión`. INVENTARIO sin cambios.
- Verificado: `cd backend && .venv/bin/python -m pytest -rs`: 667 en verde (Python 3.13.18, Node 22.23.5). runTestsPF 292/0, `comparar-handoff.js` 112/112, `generar-esperados.js` sin cambios, CI en verde en las 4 combinaciones. Comparador al azar fuera del repositorio: 40 grillas inventadas idénticas a Node (recursos, conflictos a 35 destinos, profesores, disponibilidad, huellas y hashes).
- Sigue: **Sesión 10 (movimientos, G-09 y G-10)** con visto bueno. Su SPEC debe considerar los 6 avisos de la revisión (clave protegida en modo antiguo, `ordenar_v8`, ids `int`, reconstruir recursos tras un cambio real, medir rendimiento, `pfResumenTrasMovimiento_`).
- Bloqueado: nada nuevo.

---

## 2026-12-11 · Felipe ·  (Sesión 9 · vigencia y recursos)
- Hecho:
  - **Parte A (paridad)**, desde `main` con el PR #10 fusionado. `motor/recursos.py`: las 12 funciones de PF_Recursos (profesores con «A, B» por R-PRO-02, disponibilidad, `conflictos` como avisos en su orden, lista de profesores). `motor/vigencia.py`: `hash_filas`, `hash_texto`, `huella_paralelos`, `huella_config_foto`, `huella_estado`, `comparar_origen` y `revisar_fotografia` (la decisión pura). Ayudantes: `objeto_js.stringify_js` (`JSON.stringify` sin `json`, prohibido en el motor) e `igual_estricto`; `formato.base36_js` (sale de `fotografia/codificacion`) y `unidades_utf16`.
  - Destinos [PROP]: `pfRevisarFotografia_` se parte (decisión al motor, leer la meta a backend/app/); `pfHuellaPrediccion_` → backend/app/ (Sesión 13, sin la caché de 10 minutos); `pfClaveHuellaPrediccion_` y `pfOlvidarMeta_` → «no migrar». Decisiones de traducción: `construir_recursos` no muta el catálogo (el original escribe `it.profesores`) y `horasMallas` lo pasa quien llama (sin `PF_MEMO`). Todo en `specs/vigencia-recursos/SPEC.md`.
  - **Parte B (solo documentación)**: propuestas del equipo para V-07 (clave protegida configurable; destino deshabilitado; disponibilidad modificada como Cambio con `origen`; choque importado avisa), V-10 (R-PRO-02 «deducida» + hoja opcional ProfesoresPorActividad; B descartada) y V-19 (carga en bloques por actividad, con preguntas), enviadas a Ignacio el 2026-12-11. En el SPEC, «Pendiente de respuesta de Ignacio» con la opción por defecto y lo que habrá que implementar (función, módulo y sesión); en HANDOFF §13, al final de V-07, V-10 y V-19. Nada de eso está implementado.
  - INVENTARIO: 19 funciones pasan a «con paridad» (75 en total), 2 a «no migrar», `pfHuellaPrediccion_` cambia de destino. HOJA-DE-RUTA, ARQUITECTURA y `backend/CLAUDE.md` al día.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **667 pruebas pasan** (596 + 32 de `test_recursos.py` + 35 de `test_vigencia.py` + 4 de `test_motor_puro.py` sobre los módulos nuevos), sin omitidas. Python 3.13.18, Node 22.23.5. Las nuevas comparan en vivo con Node: asertos de runTestsPF, un barrido de conflictos en 9 grillas, los recursos completos con su orden y el escenario B (recursos y conflictos de CCC3003-01 desde el bloque 1 a los 35 destinos, que coinciden con G-09 y G-10 sin la clave protegida).
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js` sin diferencias; `comparar-handoff.js` 112/112; `legacy/` sin cambios. Módulos bajo 400 líneas (`recursos.py` 364).
  - Mutaciones a mano en los hashes, `stringify_js` y `conflictos`: 21, cada una revertida; 19 detectadas y 2 equivalentes (quitar un `| 0` intermedio de djb2 o sdbm no cambia el resultado módulo 2³²). Lista en el SPEC, «Entrega».
  - En GitHub Actions (ejecución 48715125033): los 4 trabajos (Python 3.12/3.13 × Node 22/26) en verde.
- Sigue: **Sesión 10 (movimientos, G-09 y G-10)**: ya tiene los recursos que necesita (`construir_recursos(HORARIO, cat)` y `conflictos` iguales a Node en el escenario B); no hace falta nada más de recursos. `pfResumenTrasMovimiento_` depende de `pfAplicarMovimiento_`: el SPEC de la Sesión 10 decide si entra ahí o en la 11. Se sugiere una revisión de la Sesión 9 en una sesión nueva que vea solo el cambio, el original y el criterio de paridad.
- Bloqueado: lo nuevo de V-07 (clave protegida y propuestas del equipo), V-10 y V-19 espera la respuesta de Ignacio. La paridad no depende de ellas.

---

## 2026-12-11 · Felipe ·  (pendientes heredados)
- Hecho: los 4 pendientes del checkpoint, uno por commit.
  - **R2-H4 en la fotografía** (`744c2e6`): 12 diferencias con Node en 6 funciones de `motor/fotografia/` con valores «array-like» (`fila[1]` de un dict, `crudos`, bloques, `cursosPorAlumno`, PF1 y `paralelosEnHoja` recorridos con `length`; `cursoParalelos[c]` dict con `length` lanza `TypeError`). Todas inalcanzables desde el catálogo: G-04, G-05 y G-08 no cambian. Ayudantes comunes en `objeto_js` (`recorrer_js`, `largo_valor_js`, `indice_js`), que también usa el resumen en lugar de sus copias. Decisión de traducción [PROP]: PF1 con una fotografía «array-like» de `length` no entero lanza `NotImplementedError`. Detalle en `specs/fotografia/SPEC.md › Pendiente R2-H4`.
  - **`httpx2`** (`ddc8d0a`): en el extra `dev` junto a `httpx`; desaparece el aviso de Starlette 1.10 y la prueba de `/salud` no se rompe cuando Starlette quite el respaldo.
  - **CI** (`3717d6f`): `.github/workflows/pruebas.yml`, en cada push, Python 3.12/3.13 × Node 22/26: pytest, runTestsPF, cifras de §11 y `esperados/` regenerados sin cambios.
  - **`CLAUDE.md`**: «Trampas conocidas» refleja que V-09 es parcial y que la corrección espera la sesión «Normalización corregida».
  - INVENTARIO sin cambios (ningún estado cambia). HOJA-DE-RUTA: quedan fuera las 3 tareas transversales hechas.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **596 pruebas pasan** (552 + 44 de `tests/test_fotografia_array_like.py`), sin avisos. Con el código anterior de `motor/fotografia/` fallan 16 de las 44.
  - A mano en Linux, las 4 combinaciones: Python 3.12.3 y 3.13.18 con Node 22.23.5 y 26.15.0 (descargado de nodejs.org en una carpeta temporal, SHA-256 verificado): 596 en verde en todas. `generar-esperados.js` y `comparar-handoff.js` con Node 26: sin cambios y 112/112.
  - En GitHub Actions (ejecución 48709951138, `3717d6f`): los 4 trabajos en verde, 596 pruebas, 292 afirmaciones y 112 cifras.
- Sigue: Sesión 9 (vigencia y recursos). Las preguntas abiertas para Ignacio y el equipo siguen en la HOJA-DE-RUTA.
- Bloqueado: nada nuevo.

---

## 2026-12-11 · Felipe ·  (checkpoint antes de la Sesión 9)
- Hecho: revisión del estado del repositorio, sin cambios de código. La rama de trabajo es igual a `main` (`9c98071`, PR #9 de la Sesión 8 fusionado). Solo documentación: esta entrada y la línea «Actualizado» de la HOJA-DE-RUTA.
- Verificado (Linux, Python 3.13.18, Node 22.23.5; antes solo se había probado en macOS):
  - `cd backend && .venv/bin/python -m pytest -rs`: **552 pruebas pasan**, ninguna omitida. Un aviso de Starlette (`httpx` → `httpx2`), ya anotado en las tareas transversales.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `node tools/paridad/comparar-handoff.js`: 112/112 cifras.
  - `node tools/paridad/generar-esperados.js` reescribe `esperados/` sin diferencias (determinista). `legacy/` sin cambios respecto de `main`.
  - Módulos de `backend/motor/` bajo 400 líneas (el mayor, `fotografia/asignacion.py`, 351) y sin E/S. INVENTARIO: el resumen (537 filas; 56 con paridad) coincide con las filas.
- Sigue: Sesión 9 (vigencia y recursos). La paridad con el código antiguo no depende de V-10 ni V-19; lo nuevo (profesor por actividad, carga del profesor, V-07) va como preguntas en su SPEC. Pendientes heredados: `fotografia._elementos` y dicts con `length` (R2-H4), CI en Linux, `httpx2`/`starlette`, «Trampas conocidas» de `CLAUDE.md` (V-09 ya es parcial).
- Bloqueado: nada nuevo.

## 2026-12-10 · Samuel Astudillo · sesion-8-resumen (segunda revisión)
- Hecho: segunda revisión independiente de la Sesión 8 (`4bdfab7..d334221`) contra `PF_Todo.gs` en Node, sin dar por buenos el SPEC, PROGRESO ni la primera revisión. Comparador diferencial nuevo en `tools/paridad/diferencial-resumen/` (marca `NaN`, `-0`, ±∞, `undefined` y los `int` de más de 2⁵³; compara con orden de claves y separa lo que es de la versión de V8): 12 000 casos por función en 10 funciones. Detalle con entradas y salidas en `specs/resumen/SPEC.md › Segunda revisión`.
  - **R2-H1 [corregido]** La condición de `total=True` de H1 no era exacta: lanzaba con cursos todos numéricos (un orden; Node los ordena) y declaraba orden con dos textos de Python que en UTF-16 son el mismo. Ahora `cifras._orden_total`.
  - **R2-H2 [corregido]** `histChoques` lista o texto: Python lanzaba `AttributeError`; JS lee el índice 0 (`[8, 1]` → `alumnosConChoque` 1).
  - **R2-H3 [corregido]** Enteros de hasta 2⁵³ en dos operaciones seguidas: `conCarga` 2⁵³ con `histChoques["0"]` −1 daba `porcentajeConChoque` 100.00000000000001 (Node: 100); `replicas` 2⁵³ + 1 salía tal cual (Node: 9007199254740992).
  - **R2-H4 [corregido]** La fotografía, sus filas y los bloques se recorren con `length`: una fotografía de texto con emoji, una fila dict con `length` y una fotografía `5` daban otro resultado o lanzaban. Ahora `choques._arreglo`; un hueco (undefined) lanza `NotImplementedError`.
  - **R2-H5 [pruebas]** 4 de 16 mutaciones nuevas sobrevivían (`ceil` del `length`, `menor_js` por puntos de código, «ambos de servicio» con `True`, estabilidad de `ordenar_v8`): 4 pruebas nuevas.
  - **R2-H6 [documentación]** De la primera revisión, corregido en su sitio: el ejemplo 44.5 / 23.5 no se puede reproducir y «hasta unas 140» se queda corto (sin diferencias hasta 2 000 asignaturas; en 30 de 30 desde 2 200); `sorted` coincide con V8 porque los dos son estables, no porque los dos usen TimSort; los ~48 000 casos no se pueden comprobar (aquel comparador no quedó en el repositorio).
  - Todo es inalcanzable desde el catálogo y la fotografía de Python: G-06 y G-07 no cambian. `backend/CLAUDE.md`: la regla de `total=True` y cómo recorrer con `length` y operar con enteros grandes. INVENTARIO sin cambios (ningún estado cambia y sus filas no contradicen nada de esto). Sin datos reales.
- Bien, sin cambios: H3 cubre todos los `undefined` concatenados; H5 no tiene otros sitios; revertir H1, H3 o H5 hace fallar sus pruebas; nada modifica lo que recibe (JS ni Python); `x − y < 0` ⇔ `x < y` con ±∞ es cierto; tamaño real (1 200 asignaturas, 12 000 alumnos) 0,53 s en Python y 0,054 s en Node, lineal.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **552 pruebas pasan**, ninguna omitida (516 + 36 en `tests/test_resumen_revision2.py`). Python 3.12.2 y Node 22.17.0 (V8 12.4), macOS.
  - Comparador: 0 diferencias reales en 120 000 casos; 96 de la versión de V8 (H8) y 1 440 `NotImplementedError` a propósito. Con el código de `d334221`: 259 reales.
  - Ninguna prueba en vivo depende de la versión de V8: con el `sort` de V8 12.4 simulado (`v8_12_plugin.py`) pasan todas las en vivo contra Node 22; fallan solo 5 de valor escrito y 4 de `NotImplementedError`.
  - 16 mutaciones nuevas; fallan las 16 y se revirtieron.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `git diff --stat 4bdfab7..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
  - Con Node 26.15.0 (V8 14.6) y Python 3.13.18, descargados en una carpeta temporal y verificados con su SHA-256 (sin instalar nada en el sistema): los 2 valores escritos de V8 14.6 coinciden con Node 26; el comparador da 0 diferencias en los 120 000 casos contra Node 26 (también con Python 3.13); pytest 552 en verde con 3.12 + Node 26, 3.13 + Node 22 y 3.13 + Node 26; `run-tests-pf.js` con Node 26: 292/0.
- Sigue: PR de `sesion-8-resumen` hacia `main` cuando el equipo lo pida; revisar si `fotografia._elementos` (Sesión 7) debe aceptar dicts con `length` como R2-H4; las 2 preguntas del SPEC resumen; la Sesión 9.
- Bloqueado: nada nuevo.

## 2026-12-10 · Samuel Astudillo · sesion-8-resumen (revisión)
- Hecho: revisión independiente de la Sesión 8 (`4bdfab7..67d7172`) contra `PF_Todo.gs` ejecutado en Node. Lectura línea por línea y un comparador diferencial con `NaN`, `-0`, ±∞ y `undefined` marcados, con unos 48 000 casos al azar de las 8 funciones y de `ordenar_v8`, `cortar_lista_js` y `etiqueta_bloque`. Detalle con entradas y salidas en `specs/resumen/SPEC.md › Revisión`.
  - **H1 [corregido]** `armar_resumen` declaraba orden total con cursos que no son texto (`1 < "a"` es falso en los dos sentidos). Con 64 asignaturas o más, Python y Node se separaban sin aviso (1 300 asignaturas mezcladas: `peores[1]` 44.5 en Node, 23.5 en Python). Ahora lanza `NotImplementedError`, como con σ `NaN` mezclada.
  - **H2 [documentación y prueba]** Los bloques de un par con un `NaN` seguido de una clave numérica que no es índice (`"03"`) dependen de la versión de V8 (Node 22: `[5, 20, NaN, 3]`; V8 14.6: `[3, 5, 20, NaN]`). El SPEC decía que todas las versiones los dejaban igual. Prueba con el valor escrito; antes, quitar el `sort` de los bloques no hacía fallar ninguna prueba.
  - **H3 [corregido]** `texto_resumen` con una clave ausente escribía `null` o lanzaba `KeyError`; JS escribe «undefined».
  - **H4 [documentación]** Un paralelo del prototipo en la fotografía lanza `NotImplementedError` (decisión de la Sesión 7); en JS da `[]`. Faltaba en el SPEC.
  - **H5 [corregido]** `estado.conCarga ? … : 0` mira el valor crudo: con el texto `"0"`, Node da `porcentajeConChoque` −∞ y Python daba 0.
  - **H6 [documentación]** El encabezado del SPEC decía «12 funciones (3 cambian de fila)»: son 13 [PROP], 4 cambian de estado y 1 de módulo.
  - **H7 [prueba]** El aserto de runTestsPF l. 6172 ahora usa `bloques_texto`, como el original.
  - H1, H3 y H5 son inalcanzables desde el catálogo y no cambian G-06 ni G-07. `backend/CLAUDE.md`: cuándo declarar `total=True` en `ordenar_v8`.
  - INVENTARIO sin cambios: ningún estado cambia. Los destinos [PROP] de las 14 funciones coinciden en el SPEC, el INVENTARIO y ARQUITECTURA; el resumen (220, 56, 169 y 86; 537 filas) cuadra con los cambios de fila respecto de `main`; siguen las 27 notas «Decisión 2026-12-10»; la HOJA-DE-RUTA tiene la Sesión 8 hecha, `pfResumenTrasMovimiento_` en la 10 y `pfChoquesPrincipales_` fuera de la 12. Sin datos reales.
- Bien, sin cambios:
  - Con `ordenar_v8` cambiado por el algoritmo de Node 22, 0 diferencias en 12 000 resúmenes y 16 000 choques: las diferencias de orden que quedan son solo las de la versión de V8 (H8).
  - `ordenar_v8` con menos de 64 elementos es el algoritmo de `ordenar_numeros`; de 8 a 63 coincide con Node 22 también con `NaN`; con 64 o más y un orden, `sorted` da lo mismo que V8.
  - La afirmación del SPEC de que una ocupación `NaN` vale 0 también en σ es correcta.
  - `R || 1`, `histChoques`, `sort()` por UTF-16, `numero`, `slice`, el `for…in` de `enBloque`, la clave con «|», `===`, `etiqueta_bloque` y los textos letra por letra.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **516 pruebas pasan**, ninguna omitida (503 + 13 nuevas en `tests/test_resumen_revision.py`). Python 3.12.2 y Node 22.17.0 (V8 12.4), macOS.
  - G-06 y G-07 usan las mismas llamadas que `generar-esperados.js` y comparan con `==`, sin tolerancia. Los asertos de runTestsPF sobre estas funciones están en pytest, salvo l. 6165-6167 (HTML) y 6245-6256 (movimientos); la l. 6079 va con `pfConflictosDelBloque_`.
  - 24 mutaciones nuevas; fallan las 24 y se revirtieron.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
  - `git diff --stat 4bdfab7..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
- Sigue: PR de `sesion-8-resumen` hacia `main` cuando el equipo lo pida; las 2 preguntas del SPEC resumen; la Sesión 9 (vigencia y recursos).
- Bloqueado: nada nuevo.

## 2026-12-10 · Samuel Astudillo · sesion-8-resumen
- Hecho:
  - `specs/resumen/SPEC.md` con la plantilla; el plan se aprobó en modo plan. Incluye R-MET-05 [OBS] (el % de alumnos con choque no se divide por R: es una razón; diferencia de redacción con el HANDOFF), V-12/V-16/V-22/V-11 [CONF], las diferencias JS/Python comprobadas en Node y 2 preguntas para el equipo.
  - `motor/resumen/` (subpaquete; todo desde `motor.resumen`): `cifras.py` (`armar_resumen`), `choques.py` (`choques_principales`) y `texto.py` (`filas_resumen`, `distribucion_texto`, `bloques_texto`, `texto_resumen`, `texto_modo`). Módulos de 18 a 123 líneas.
  - Ayudantes nuevos: `constantes.etiqueta_bloque`, `objeto_js.ordenar_v8` (el `sort` de V8 de `ordenar_numeros` con cualquier comparador) y `objeto_js.cortar_lista_js` (`slice(0, n)`), `formato.orden_utf16_js`. Lo anterior no cambia.
  - **Decisiones [PROP]** (SPEC, INVENTARIO, ARQUITECTURA):
    - `pfChoquesPrincipales_` se adelanta de `diagnosticos.py` a `resumen/`: solo la usa el resumen y forma `choquesTop` de G-06/G-07.
    - `pfEtiquetaBloque_` se reclasifica: era «no migrar (plataforma Sheets)», pero es pura; va a `constantes.py`.
    - Los 5 textos van al motor (exportar el resumen, V-16; línea de modo de regenerar, Sesión 13).
    - `pfHtmlResumen_` → interfaz; `pfEscaparHtml_` y `pfResumenEstimacion_` (V-22) → no migrar; `pfResumenDeContexto_` y `pfResumenFotografia` → `backend/app/` (Sesión 13, sin la caché de Sheets); `pfResumenTrasMovimiento_` → movimientos (Sesión 10 u 11).
  - V-12 confirmado: el resumen no trae la FO.
  - Hallazgos al comparar con Node, anotados en el SPEC: una ocupación `NaN` vale 0 también en σ (solo ±∞ da σ `NaN`); con una σ `NaN` mezclada el orden de `peores` depende de la versión de V8 (Node 22 da `C A B D E`, V8 14.6 `A B C D E`), como H8: valor escrito en la prueba. Un paralelo con «|» rompe la clave de `choques_principales`: se reproduce y se documenta.
  - INVENTARIO: 8 filas «con paridad (Sesión 8: …)» y 6 con destino nuevo; resumen: 220 pendientes del motor o la API, 56 con paridad, 169 de interfaz, 86 «no migrar» (537 filas). Las 27 notas «Decisión 2026-12-10» siguen. También ARQUITECTURA, `backend/CLAUDE.md` y HOJA-DE-RUTA.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **503 pruebas pasan**, ninguna omitida (444 + 51 nuevas + 8 de `test_motor_puro.py`). Python 3.12.2 y Node 22.17.0 (V8 12.4), macOS.
  - G-06 y G-07 de punta a punta desde la fotografía de Python: estado y resumen completos iguales (JSON con orden), con `porcentajeConChoque` 11.11111111111111 y `ventanasPorAlumno` 1.2222222222222223 / 1.3333333333333333 con `==`.
  - runTestsPF en pytest: l. 6151, 6154-6164, 6168-6186 y 6258. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
  - En vivo con Node: R 1, 3, 20, 0, `None`, `""`, `"2"` y `"x"`; asignaturas con 1, 2 y 5 paralelos; ocupaciones 0, ausentes y `NaN`; fotografías sin choques, con varios bloques, entre dos de servicio y con más de 10 pares; empates; paralelos con «|», emoji y de 1 carácter; bloques fuera de rango, decimales y `NaN`; los textos letra por letra.
  - 11 mutaciones a mano, todas detectadas (una, el límite por defecto, después de agregar un caso) y revertidas.
  - `legacy/`, `tools/paridad/esperados/`, `backend/app/`, `frontend/` y las pruebas de las Sesiones 3 a 7 sin cambios.
- Sigue:
  - Revisión independiente de la rama en una sesión nueva. PR hacia `main` cuando el equipo lo pida.
  - Llevar las 2 preguntas del SPEC resumen al equipo (`numero` del paralelo y el campo `servicio`).
  - Asertos de runTestsPF pendientes: l. 6165-6167 (HTML, interfaz) y l. 6245-6256 (`pfResumenTrasMovimiento_`, Sesión 10).
  - **Sesión 9 sugerida:** vigencia y recursos (`vigencia.py`, `recursos.py`): huellas de la fotografía (R-VIG) y profesores y disponibilidad (R-PRO), con V-10 (profesor por actividad), V-07 (dos clases a la vez bloquea; no disponible avisa) y V-19 (carga del profesor). Paridad con runTestsPF y Node.
- Bloqueado: nada nuevo. V-09 sigue con Ignacio; V-10 y V-19 pueden frenar parte de la Sesión 9.

## 2026-12-10 · Samuel Astudillo · sesion-7-fotografia (revisión)
- Hecho: revisión independiente de la Sesión 7 (`1f2c052..86febee`) contra `PF_Todo.gs` ejecutado en Node. Se usó un comparador diferencial con `NaN`, `-0` y ±∞ marcados, con unos 160 000 casos al azar de las 8 funciones. Detalle con entradas y salidas en `specs/fotografia/SPEC.md › Revisión`.
  - **H1 [corregido]** `backtrack`: `path` no tenía el orden de claves de JS con cursos de nombre de índice entero (`"10"`, `"5"`). Los valores eran iguales y la fotografía no cambiaba.
  - **H2 [corregido]** `asignar_alumno` con una ocupación de claves `int` las pasaba a texto sin el orden de JS. `{"A-01": 2, 10: 0, 5: 1}`: Node da `5, 10, A-01`, y Python daba `A-01, 10, 5`.
  - **H3 [corregido]** `backtrack` lanzaba `NotImplementedError` con un solo paralelo de ocupación no numérica o del prototipo. JS no compara si hay un solo elemento.
  - **H4 [corregido]** `bloquesPorParalelo[p]` que no es lista: con un número, Python lanzaba `TypeError`; con un dict, leía sus claves como el bloque 32. En JS no hay bloques.
  - **H5 [corregido]** `estimaciones_por_fila` con la clave propia `hasOwnProperty`: JS lanza `TypeError` y Python devolvía valores. Es inalcanzable desde el catálogo.
  - **H6, H7 y H8 [pruebas, corregido]** 3 de 20 mutaciones nuevas no fallaban: `hasOwnProperty` con el prototipo (sí se alcanza con la fila `constructor-`), `"03"` como índice en la mejora local y barajar sin mejora local. Ahora tienen pruebas en vivo.
  - **H9 [documentación, corregido]** El bloque `NaN` cuenta como **Vi 9-10** (bloque 32), no como Vi 13-14. Corregido en la pregunta 3 del SPEC y en la HOJA-DE-RUTA.
  - **H10 [documentación]** El texto de `pfSugerenciaReplicas_` también usa `pfMiles_`, que ya está portado. No cambia la propuesta.
  - Todas las diferencias de H1 a H5 quedan fuera de lo que da el catálogo, salvo H1, que solo afecta al dict que devuelve `backtrack`. Ninguna cambia G-04, G-05 ni G-08.
  - INVENTARIO sin cambios: ningún estado cambia.
- Bien, sin cambios:
  - Un solo generador de azar, que solo se consume con la mejora local.
  - La pila frente a la recursión: orden de visita, poda `>=`, cursos repetidos y alumnos sin cursos.
  - Las máscaras con todos los bloques raros, los órdenes estables, la mejora local y las claves del prototipo en los 8 puntos.
  - PF1: 65 000 casos, sin diferencias. Estimación: 20 000 casos, sin diferencias.
  - `catalogo/ocupacion.py` es una extracción literal.
  - G-04, G-05 y G-08 usan las llamadas de `generar-esperados.js`, y todos los asertos de runTestsPF sobre estas funciones están en pytest.
  - Las pruebas en vivo no dependen de V8.
  - El destino [PROP] de las 5 funciones es igual en SPEC, INVENTARIO y ARQUITECTURA, y siguen las 27 notas «Decisión 2026-12-10».
  - El resumen del INVENTARIO coincide con las filas (537). No hay datos reales.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **444 pruebas pasan**, ninguna omitida (426 + 18 nuevas). Python 3.12.2 y Node 22.17.0 (V8 12.4), en macOS.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
  - `git diff --stat 1f2c052..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
  - Mutaciones: 20 nuevas, distintas de las 13 de la sesión. Ahora fallan las 20 y todas se revirtieron. Las pruebas de H1 a H5 fallaban antes de la corrección.
  - Rendimiento (60 asignaturas y 2 000 alumnos inventados): Python 0,97 s y Node 0,15 s con mejora local; 0,14 s y 0,02 s sin ella. Coincide con la sesión.
- Sigue: PR hacia `main` cuando el equipo lo pida. Llevar las 4 preguntas del SPEC fotografia; la 3 ya dice Vi 9-10.
- Bloqueado: nada nuevo.

## 2026-12-10 · equipo · sesion-7-fotografia
- Hecho:
  - `specs/fotografia/SPEC.md` con la plantilla. El plan se aprobó en modo plan. El SPEC incluye:
    - las 8 funciones puras;
    - R-FOT-01…03 [OBS] y R-FOT-04 [CONF Ignacio 2026-12-10];
    - el algoritmo de §5.2 y la configuración de §7.4 (`semilla`, `usarBusquedaLocal`, `ventanaIdeal`, `corregirSiglasConGuion`);
    - V-02: el motor recibe la matriz de matrícula ya armada;
    - V-22: cómo se usa la estimación;
    - las diferencias JS/Python comprobadas en Node y 4 preguntas.
  - `motor/fotografia/`, un subpaquete con todo importable desde `motor.fotografia`:
    - `asignacion.py`: `cursos_por_alumno`, `construir_fotografia`, `asignar_alumno`, `backtrack` (pila explícita; las máscaras lo/hi como un `int`, con `NaN` como bloque 32 y los decimales truncados) y `busqueda_local`;
    - `codificacion.py`: PF1, con `parseInt(…, 36)` y `substr` de JS;
    - `estimacion.py`: `estimaciones_por_fila`.
    - Los módulos tienen entre 62 y 342 líneas.
  - `catalogo/ocupacion.py` gana `sumar_ocupacion` (antes `_sumar`) y `claves_texto` (sacado de `cambiar_ocupacion`). El comportamiento no cambia.
  - **Decisión [PROP] de las 5 funciones no puras** (SPEC, INVENTARIO y ARQUITECTURA):
    - `pfSugerenciaReplicas_` y `pfFijarMejoraLocal_` → `backend/app/` (Sesión 13). Con V-11, R sale de la predicción importada, y la mejora local es parte de la configuración del escenario.
    - `pfRegenerarFotografia`, `pfTextoReplicas` y `pfCambiarReplicas` → no migrar (son el menú y el panel de Sheets).
    - Se conservan las notas «Decisión 2026-12-10». La de `pfSugerenciaReplicas_` decía «se sigue portando por paridad»: queda como pregunta 2 para el equipo.
  - `test_metricas_fo.py`: la fotografía de G-08 sale de Python. Se quitó la marca «Sesión 7» de la prueba y del SPEC de métricas.
  - INVENTARIO: las 8 puras quedan «con paridad (Sesión 7: …)» y las 5 no puras, con su destino. Resumen: 230 pendientes del motor o la API, 48 con paridad y 85 «no migrar» (537 filas). También se actualizaron HOJA-DE-RUTA y `backend/CLAUDE.md`.
- Verificado:
  - `cd backend && .venv/bin/python -m pytest -rs`: **426 pruebas pasan**, ninguna omitida (322 + 104 nuevas). Python 3.13.18 y Node 22.23.5 (V8 12.4), en Linux. Es la primera corrida completa en Linux y con Python 3.13; las 322 anteriores también pasan aquí.
  - G-04 y G-05: el texto PF1 y la fotografía son iguales con `==`. G-08 es de punta a punta: las 5 cifras con `==`, y el estado de G-06/G-07 no cambia.
  - Los asertos de runTestsPF l. 5729-5740, 6049-6053, 6083-6086, 6099-6111 y 6147-6150 pasan en pytest.
  - En vivo con Node: 224 fotografías de catálogos inventados (bloques `NaN`, decimales, fuera de rango, de texto; alumnos `None`; cursos sin paralelos; choques), empates de ocupación, máscaras, claves del prototipo, 1 500 cursos, PF1 de ida y vuelta (hasta 46 660 paralelos), 48 textos malformados y la estimación. Detalle en el SPEC.
  - 13 mutaciones a mano, todas detectadas y revertidas. Una (el signo de `parseInt`) solo después de agregar un caso.
  - Rendimiento, con 2 000 alumnos y 60 asignaturas inventadas: Python 0,96 s y Node 0,13 s con mejora local; 0,18 s y 0,04 s sin ella. No se optimizó; queda anotado en D2/V-13 por la verificación completa.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `legacy/`, `tools/paridad/esperados/`, `backend/app/` y `frontend/` sin cambios. De las pruebas anteriores solo cambia `test_metricas_fo.py`.
- Sigue:
  - Revisión independiente de la rama en una sesión nueva.
  - Llevar las 4 preguntas del SPEC fotografia: R desde la predicción y el bloque `NaN` para Ignacio; `pfSugerenciaReplicas_` y el límite de PF1 para el equipo.
  - PR hacia main cuando el equipo lo pida.
  - **Sesión 8 sugerida:** estado y resumen en `motor/resumen.py` (`pfArmarResumen_`, `pfFilasResumen_`, `pfTextoResumen_` sin HTML, `pfResumenDeContexto_`…), con G-06 y G-07 de punta a punta sobre la fotografía de Python.
    - Se muestran choques y ventanas; la FO queda interna (V-12).
    - La estimación por paralelo es `redondear_js(ocupación / R)` (V-22).
    - El texto de cabecera de `pfRegenerarFotografia` (`pfTextoModo_`) va allí.
- Bloqueado: nada nuevo. V-09 sigue con Ignacio; el alcance de E (V-12), con el equipo; y falta el dato de la predicción del que sale R (pregunta 1).

## 2026-12-10 · Sofía · sesion-6-metricas (revisión)
- Hecho: revisión independiente de la Sesión 6 (`fde91a8..c02c5cd`) contra `PF_Todo.gs` ejecutado en Node. Detalle con entradas y salidas en `specs/metricas/SPEC.md › Revisión`.
  - **H1 [corregido]** `choques` con un bloque que es clave de `Object.prototype` (`"constructor"`, `"toString"`…): en JS `vistos[k]` ya es verdadero y cuenta un choque cada vez. `["constructor"]`: Node 1, Python 0. Inalcanzable desde el catálogo. Corregido con `en_objeto`; prueba en vivo nueva.
  - **H2 [corregido]** Enteros de Python pasado 2⁵³: `penalizar_ventana(10**9, 1)` daba 999999998000000002 (JS …000) y el `total` del desbalance con dos ocupaciones de 2⁵³ + 1 daba 18014398509481986 (JS …984). Inalcanzable con datos reales. `_cuadrado` y la ocupación pasan a double; 2 pruebas nuevas con `==` exacto (`_canon` en los dos lados escondía la diferencia).
  - **H3 [pruebas]** Invertir el orden de las sumas de σ en `razones` o en `desbalance_promedio` no hacía fallar nada. Prueba nueva con σ que cambian el último bit según el orden, comparada con Node.
  - **H4 [documentación]** La decisión de `Math.pow` quedó anotada para la sesión de E (ARQUITECTURA, fila `fo.py`; INVENTARIO, `_ejecutarCorridaEvaluacion_`, que usa ALFA editable). La pregunta 1 del SPEC, reescrita para Ignacio con un ejemplo (0,375 frente a 3 000 000).
  - Anotado sin cambio: `_max_js(-0.0, 0.0)` da `-0.0` (JS `+0`); sus dos usos comparan con `1e-6`. Nombre de variable `linea_5805` → `linea_5832` en `test_metricas_fo.py` (sin cambio de comportamiento).
  - INVENTARIO: notas de la revisión en `pfChoques_`, `pfPenalizarVentana_` y `pfDesbalanceAsignatura_` (siguen con paridad); el resumen no cambia (40 con paridad, 241 + 168 pendientes, 537 filas).
- Bien, sin cambios: alcance (las 13 de PF_Metricas + `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_`, nada de la fotografía ni del resumen); `test_motor_puro.py` recorre `motor/metricas/` (`rglob`); módulos de 44 a 159 líneas; `motor.metricas` exporta las 17 funciones del SPEC, sin importación circular (el catálogo no importa métricas); `backend/CLAUDE.md` coherente con el raíz; filas movidas iguales en SPEC, INVENTARIO y ARQUITECTURA; las 27 notas «Decisión 2026-12-10» siguen. Cada aserto de runTestsPF sobre estas funciones (l. 5711-5717, 5723, 5733-5735, 5763-5767, 5805, 5832-5833, 5942-5946, 5997-6002, 6020-6041, 6144, 6148-6150) está en pytest. G-08 usa las mismas llamadas que `generar-esperados.js` y compara con `==`; queda marcado para la Sesión 7. Los 5 000 casos al azar se comparan cifra por cifra. Las pruebas en vivo no dependen de la versión de V8 (los `NaN` en un `sort` están escritos; las demás ordenaciones son estables o sin empates; `pow` solo exacto con 1 y 2). V-12: el SPEC separa lo que se muestra (choques, ventanas, distribución) de lo interno (FO, `totVentana`).
- Verificado:
  - Casos límite Node = Python (JSON con orden) en ventanas, `pfVentanaDia_`, choques, estado, desbalance, razones y distribución: ver SPEC. `pow_js` = `Math.pow` bit a bit en 437 pares especiales; 40 000 pares al azar: 15 difieren, todos en 1 ulp (la sesión midió 20 con otra muestra); exponente 2: 0 de 20 000.
  - Mutaciones: 3 de la sesión (almuerzo `< 3`, traslape 6, varianza muestral) y 3 nuevas (almuerzo `+2`, ocupación sin `|| 0`, orden de `sumaReal`): las 6 fallan; la del orden solo después de H3. Más 2 sobre las correcciones (orden de la suma de `desbalance_promedio`, ocupación otra vez `int`): fallan. Todas revertidas.
  - `cd backend && .venv/Scripts/python -m pytest -rs`: **322 pruebas pasan**, ninguna omitida (318 + 4 nuevas). Node 26.15.0, Python 3.12.10, Windows. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `GET /salud` → 200. `git diff --stat fde91a8..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
- Sigue: PR hacia `main` cuando el equipo lo pida. Llevar las 2 preguntas del SPEC a Ignacio. `PR-sesion-5.md` sigue sin seguimiento en la raíz (no se tocó).
- Bloqueado: nada nuevo (V-09 con Ignacio; el alcance de E, V-12, con el equipo).

## 2026-12-10 · Sofía · sesion-6-metricas
- Hecho:
  - `specs/metricas/SPEC.md`: 15 funciones, R-MET-01…04 y 06 marcadas [OBS], qué cifras se muestran según V-12 (choques y ventanas con su distribución; la FO, `totVentana` y las razones quedan internas), configuración de §7.4, diferencias JS/Python y 2 preguntas para el equipo e Ignacio.
  - `motor/metricas/` (subpaquete: en un archivo eran 483 líneas): `numeros.py` (`pow_js`, `Math.max`, `/`), `ventanas.py`, `alumnos.py` (choques, estado, distribución) y `desbalance.py` (desbalance y FO). Se importa todo desde `motor.metricas`. Las salidas conservan las claves camelCase de JS.
  - **Decisión [PROP]:** `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_` van a `metricas/ventanas.py` (dependen de las ventanas; las usa `pfBusquedaLocal_`). Se movieron su fila del INVENTARIO y la tabla de ARQUITECTURA.
  - **Decisión [PROP] `Math.pow`:** 20 de 40 000 pares difieren en 1 ulp entre `Math.pow` de Node y `math.pow` de Python con exponente no entero (y con 3); con 2, ninguno. El cuadrado se hace con `x * x` y `alfa` con `pow_js`, que reproduce los casos especiales de JS. Exacto con `alfa` 1 (el de PF) y 2; con otro `alfa`, ≤ 1 ulp, documentado en el SPEC.
  - Diferencias código/HANDOFF anotadas en el SPEC [OBS]: `pfRazones_` usa `ventanaIdeal` tal cual, no el umbral (con `""` o 0 la razón de ventanas se multiplica por un millón); tres clases en un mismo bloque cobran 14 ventanas; dos `NaN` del catálogo cuentan como choque. Las dos rarezas del original (traslape = 7, almuerzo) están en el HANDOFF igual.
  - Pruebas: `tests/test_metricas.py` y `tests/test_metricas_fo.py`. G-08 usa la fotografía de Node (mismas llamadas que `generar-esperados.js`; se comprueba que es la de G-04/G-05) y calcula en Python el catálogo, la ocupación, el estado y las razones.
  - INVENTARIO: las 15 filas pasan a `con paridad (Sesión 6: …)`; la nota «Decisión 2026-12-10» de `pfRazones_` se conserva. Resumen: 241 pendientes del motor o la API y 40 con paridad. `backend/CLAUDE.md`: `motor/metricas/` en «Ya portado» y la regla de `Math.pow`.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: 318 pruebas pasan, ninguna omitida (280 + 28 nuevas + 10 de `test_motor_puro.py` sobre los 5 módulos nuevos), con Node 26.15.0 (V8 14.6.202.34) y Python 3.12.10 en Windows.
  - G-02 exacto. G-08: las 5 cifras con `==` en las dos variantes, y además el estado de G-06/G-07.
  - runTestsPF en pytest: l. 5711-5717, 5722-5723, 5733-5735, 6020-6031 (los 5 000 casos al azar con `mulberry32(99)`, cifra por cifra iguales a Node), 6143-6150; y las de movimientos (l. 5763, 5805, 5832, 5942, 5997, 6033-6041) comparando el recálculo de Python con el estado incremental y `pfMetricasTrasMover_` de Node.
  - En vivo con Node (JSON con orden): 20 listas de bloques × 13 `ventanaIdeal`, 15 conteos × 9 inicios, 4 fotografías, 5 ocupaciones × 6 listas × 4 `cvIdeal`, 220 combinaciones de `pfRazones_`, 12 histogramas y 25 casos especiales de `Math.pow`. Los casos con `NaN` en un `sort` van escritos en la prueba (H8).
  - 7 mutaciones a mano detectadas y revertidas. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `legacy/`, `tools/paridad/esperados/` y las pruebas de las Sesiones 3 a 5 sin cambios.
- Sigue:
  - Revisión independiente de la rama en una sesión nueva. Llevar las 2 preguntas del SPEC al equipo e Ignacio. PR hacia main cuando el equipo lo pida.
  - Sesión 7 sugerida: fotografía en `motor/fotografia.py` (`pfCursosPorAlumno_`, `pfConstruirFotografia_`, `pfAsignarAlumno_`, `pfBacktrack_`, `pfBusquedaLocal_` y la codificación PF1), con G-04, G-05 y G-08 de punta a punta (sin la fotografía de Node). Ojo con V-11: R se toma de la predicción y la interfaz no lo pide.
- Bloqueado: importación (V-01…V-03). V-09 sigue pendiente con Ignacio; el alcance de E (V-12) lo decide el equipo.

## 2026-12-10 · equipo · decisiones-ignacio-2026-12-10
- Hecho: se anotaron las respuestas de Ignacio del 2026-12-10, con la marca [CONF Ignacio 2026-12-10]. Solo documentación. La rama sale de `v01-contraste-planilla` y tiene `main` fusionado (el conflicto en PROGRESO se resolvió dejando la entrada de V-01 arriba).
  - HANDOFF §13: V-01, V-08, V-11, V-21 y V-22 quedan **Resueltos**; V-02, V-03, V-06, V-07, V-09, V-10, V-12, V-15, V-16, V-18, V-19 y V-20 quedan **Parciales**, cada uno con lo que falta. Ids nuevos: V-21 (reservas «RESERVADO …» = bloqueo de sala) y V-22 (columna Est.: la app calcula la estimación).
  - Reglas editadas en su lugar, con «Antes [OBS]» como referencia de paridad: R-NOR-01 (B-03), R-NOR-02 (B-01), R-CAT-01 (nada en silencio), R-FOT-04 (R automático), R-PRO-02 (profesor por actividad), R-PRO-04 y R-MOV-04/11 (no disponible = aviso que modifica la disponibilidad; dos clases a la vez = bloquea), R-MOV-09 (las dos formas), R-DIA-07 (reservas), R-GUA-04 (Est.) y §4.11 (exportar lo útil). También §0, §1 (C-03), §2.2 (E, I), §2.4 (roles), §7.1, §7.2, §9.1 (opción A del XLSX, informe de validación), §9.2, §9.4 y §10 (B-01, B-02, B-03, B-05, B-15, B-22, B-23).
  - ARQUITECTURA: A3 (XLSX por encabezado, informe con hoja y celda), A7 (antes D4: correo institucional y rol de coordinación) y A8 (dos formas de mover). D5 sigue abierta; A6 sin cambios.
  - INVENTARIO: 27 filas con la nota «Decisión 2026-12-10: …» (normalización, réplicas, conflictos de profesor, profesores por actividad, movimientos, reservas, estimación, exportación, FO y predicción). Ningún estado cambia.
  - SPEC catalogo-normalizacion: decisión V-09 y sesión futura «normalización corregida»; preguntas 1 (en parte) y 3 respondidas. SPEC catalogo-grilla: preguntas 1, 2 y 3 respondidas (la 3 por el principio general de V-03); el paso 0 [PROP] no cambia.
  - No se agregó ningún nombre de persona ni dominio de correo: el rol de coordinación va sin nombre.
- Verificado: `git diff --stat` contra `v01-contraste-planilla` + `main` solo muestra docs/ y specs/. Ninguna fila «Resuelto» de §13 tiene partes pendientes. El resumen del INVENTARIO sigue coincidiendo con las filas (537: 256 motor o API, 168 interfaz, 25 con paridad, 82 no migrar, 4 pruebas, 2 revisar). §11 no se tocó.
- Sigue:
  - Llevar a Ignacio: clave protegida (V-07); B-02 y si `MAT1002-X` = `MAT1002-01` y su relación con `-XX` (V-09); semilla de evaluar_fo (V-12); App_de_horarios.pdf (V-16); `Tabla horarios` (V-18); cómo se calcula la carga del profesor y la respuesta «la hoja es CursosYProfes» (V-19); origen del porcentaje de avance, la cantidad de optativos por carrera, el sufijo `_0/_1/_2` y el trato en la simulación (V-20); a qué tabla se refería en V-03 y si «saltar la fila» en HorariosYSalas es todo el bloque o solo la clase (V-03); cómo se lee del XLSX actual el profesor por actividad (V-10, con el equipo); el script de K1 (V-06), y si se puede importar una PREDICCION ya hecha (resto de V-04).
  - Decidir en el equipo: dónde se guarda la copia anonimizada 2027-1 con su resultado esperado y si la anonimización basta (V-02); si se conserva el modo antiguo de normalización para la paridad (V-09); si E (`fo.py`) sigue en el alcance (V-12); en V-07, si un destino que bloquea se quita o se muestra deshabilitado, cómo se guarda la disponibilidad modificada y si los choques de profesor importados se avisan; si se anota el nombre o el dominio del rol de coordinación (V-15); D5.
  - Sesión futura «normalización corregida» (después de las respuestas de V-09). CLAUDE.md («Trampas conocidas») todavía dice que V-09 está pendiente: actualizarlo en una sesión que pueda tocarlo.
  - PR hacia main cuando el equipo lo pida.
- Bloqueado: la importación ya tiene su forma (opción A), pero falta decidir el caso de prueba con datos reales (V-02) y la duda de la «fila» (V-03).

## 2026-12-10 · Samuel Astudillo · v01-contraste-planilla
- Hecho: V-01 contrastado con la copia anonimizada de la planilla 2027-1 del Drive del equipo. Solo se revisaron encabezados y fórmulas; ningún dato entró al repositorio. HANDOFF: etiqueta nueva [OBS-P], §7.1 con la estructura vista (CursosYProfes A–T, detalles de la grilla y de PREDICCION), V-01 parcial, B-22 anotado y preguntas nuevas V-18 (hojas no usadas por el código), V-19 (estimación en J y no en K; tabla de profesores en R y S) y V-20 (marcadores `OPT_…` en PREDICCION).
- Verificado: solo documentación; no se corrieron pruebas.
- Sigue: llevar V-01 a V-03 y V-18 a V-20 a Ignacio. No se abrieron los XLSX subidos el 2026-12-10, porque el conector de Sheets solo lee hojas nativas.
- Bloqueado: importación (V-01…V-03).

## 2026-12-10 · Sofía · sesion-5-catalogo-grilla (tercera revisión)
- Hecho: revisión independiente de `git diff 58b7c26..2de7a42` y de lo que ninguna revisión cubrió, contra `PF_Todo.gs` en Node 26.15.0 (V8 14.6.202.34) y Python 3.12.10, en Windows. Primero la lista de hallazgos con evidencia; después, las correcciones:
  - H8 [decisión del equipo, PROP]: `ordenar_numeros` con `NaN` depende de V8. En Linux con Node 22.23 fallaba `test_ordenar_numeros_igual_a_v8` (2 de 410 listas: `[1, 8, NaN, 1]` y `[NaN, 1, 6, NaN, 4, 1, NaN]`). Aquí no hay Node 22: se reprodujo con una simulación del TimSort de V8 12 (corrida inicial también con menos de 8 elementos), que da exactamente lo de Node 22. Decisión (a + b + c, SPEC «Diferencias JS/Python»): se fija V8 14.6; la prueba en vivo compara solo 405 listas sin `NaN`; 11 casos con `NaN` quedan escritos en la prueba; y se comprobó que en el catálogo la lista siempre llega como ids ascendentes seguidos de los `NaN`, forma en que Node 22, Node 26 y Python dan lo mismo (200 listas). Dato agregado a la pregunta 2 del SPEC. La prueba que fallaba en Node 22 ya no existe; las nuevas no dependen de la versión.
  - H9 [corregido]: `ordenar_claves` (y `pares_for_in`) no veía `5.0` ni `-0.0` como claves de índice: `{"b": 1, 5.0: 2, -0.0: 3}` → `["b", "5", "0"]`, Node `["0", "5", "b"]`; con `5` y `"5"` juntos, `TypeError`. Solo alcanzable desde Python (el JSON trae texto). Prueba: `test_orden_de_claves_float_como_node` (fallaba antes).
  - H10 [corregido]: `cambiar_ocupacion({5: 1, "x": 2}, [5, "x"], 1)` lanzaba `TypeError` (Node: `{"5": 2, "x": 3}`) y `({5: 1}, ["6"], 1)` dejaba `{5: 1, "6": 1}`, con lo que una consulta por `"5"` fallaba sin aviso. Ahora pasa las claves a texto y lanza `ValueError` si chocan. Pruebas: 2 en `test_catalogo_ocupacion.py` (fallaban antes).
  - H11 [documentación]: contrato para la Sesión 6. `Ocupacion` pasa a `dict[str, Any]` con comentario, `ocupacion_desde_fotografia` dice qué es una fotografía y los campos de `Catalogo` dicen qué guardan. Todas las funciones exportadas de `motor.catalogo` y `motor.azar` tienen «Origen:» (los ayudantes de `objeto_js` no son portes). Convención de claves con ejemplo en `backend/CLAUDE.md`, y sus fronteras en el SPEC: hoy solo `c in replicas` (int con int); quedan tres por portar (l. 1364, 4214, 5253) donde la clave puede llegar como texto desde la API.
  - Bien, sin cambios: `pares_for_in` igual a `for…in` de Node en 15 casos (huecos y propiedades extra en arreglos no se pueden representar en JSON ni en Python). Revertir H4 hace fallar solo las 2 pruebas de `test_apoyo.py`: ninguna otra pasaba por el cambio de comparador, y el `AssertionError` no salta en ninguna prueba con datos legítimos. Revertir H5 hace fallar 7. H7: ningún nombre ni capacidad de las grillas de l. 5963-5965 y 6465-6467 en la rama ni en los mensajes de commit (solo números de línea); `docs/HANDOFF.md`, anterior a la rama, usa «IBC 2-1» y «capac: 80» como ejemplo de formato. Las 3 preguntas del SPEC se pueden responder sin abrir el código.
  - Anotado, sin cambios: el aviso de Starlette 1.10 es solo un aviso hoy (usa `httpx` si no hay `httpx2`), pero una versión que quite ese respaldo haría fallar al importar `TestClient`, y `pyproject.toml` no tiene techo de versiones (`fastapi>=0.110`). Opciones para el equipo: agregar `httpx2` a `dev` o fijar `starlette<2`. `test_prototipo_igual_a_node` compara el orden de las propiedades de `Object.prototype`, que es de V8 (estable desde hace años).
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: 280 pruebas pasan, ninguna omitida (265 − 1 prueba de `sort` reemplazada + 1 sin `NaN` + 11 con `NaN` fijados + 1 de forma del catálogo + 1 de H9 + 2 de H10), con Node 26.15.0.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `GET /salud` responde 200.
  - `git diff --stat 0a8dfe4..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío. Módulos del motor de menos de 400 líneas (el mayor, `objeto_js.py`, 167).
  - No se pudo correr en Linux ni macOS ni con Python 3.13: esta máquina no tiene WSL, Docker ni otra versión de Python, y el repositorio no tiene CI.
- Sigue: CI en Linux con Python 3.12/3.13 y Node 22/26; decidir lo de `httpx2`; llevar las 3 preguntas del SPEC al equipo e Ignacio; PR hacia main cuando el equipo lo pida. Después, Sesión 6 (métricas).
- Bloqueado: importación (V-01…V-03). V-09 sigue pendiente con Ignacio.

## 2026-12-10 · Sofía · sesion-5-catalogo-grilla (segunda revisión)
- Hecho: revisión independiente de `git diff 0a8dfe4..58b7c26`, contra `PF_Todo.gs` en Node 26.15.0 (V8 14.6.202.34), sin dar por bueno el SPEC ni la primera revisión. Primero la lista de hallazgos con evidencia; después, las correcciones, cada una con una prueba que antes fallaba:
  - H4 [corregido]: `tests/apoyo.py › json_js` escribía las claves con `str()` de Python (`{True: 1}` → `{"True": 1}`, `{5.0: 1}` → `{"5.0": 1}`; Node da `"true"` y `"5"`) y fundía sin avisar dos claves que en JS son una (`{5: 1, "5": 2}` → `{"5": 2}`), lo que podía ocultar errores como H1. Ahora usa `texto_js` y lanza `AssertionError` si chocan. Prueba: `tests/test_apoyo.py` (2 de 3 fallaban antes).
  - H5 [corregido]: `columnas_replica` (y `construir_catalogo`) lanzaba `TypeError` si `salasReplica` no era un objeto. Node: `["1", "0"]` y `"10"` → `{replica: {3: 8, 8: 3}, real: {3: 8, 8: 3}}` (recorre índices); `5`, `true`, `["S2", "S1"]` → vacío. Nuevo `objeto_js.pares_for_in`. Prueba: 11 casos en `test_catalogo_salas.py` (7 fallaban antes).
  - H6 [documentación]: la convención «claves siempre texto, salvo ids de bloque y columnas» no estaba escrita como regla para quien porte después; tampoco la versión de V8, el alcance exacto del `NotImplementedError` de `__proto__` ni el objeto con `length` en los filtros. Las preguntas 1–3 del SPEC usaban términos del código (`str`, `None`, `salasReplica`): reescritas para Ignacio. SPEC y `backend/CLAUDE.md` actualizados.
  - H7 [corregido]: resto de H3. Tests y fixtures ya estaban limpios, pero el SPEC y el docstring de `salas` citaban las capacidades de la grilla de l. 5963, y el SPEC y la entrada anterior de PROGRESO, sus dos nombres. Ahora son inventados o no se nombran. La grilla inventada se sigue comparando con Node.
  - Ajeno a esta rama (desde fbdd7ad): el resumen del INVENTARIO no contaba las 2 filas «revisar (marcas en la hoja → capa visual)», así que sus filas sumaban 535 y no 537. Se agregó la fila.
  - Bien, sin cambios: H1 en todos sus usos (escritura y lectura con la misma forma de clave en catálogo, filtros, ocupación y réplicas; `ids_bloques` y `columnas_replica` devuelven `int` de verdad y se consultan con `int`); escenario B con 3 mapas de réplicas (entradas `replica` true y false) y ocupación con `5`, `"5"`, `"05"`, `5.0`, `-1`, `4294967295`, `"1e3"`, `0`, `-0`, `constructor` y `__proto__`: JSON igual a Node, orden incluido, y todas las claves de texto. H2 con emoji, sustituto suelto, tupla, `None`, `0`, `""`, `True` y lista mixta: igual (el dict con `length` ya estaba documentado). `ordenar_numeros`: 9 894 listas de largo 0 a 63 con `NaN` en cada posición y 6 listas sin `NaN` de 64 a 1000, sin diferencias; con `NaN` y 64 o más lanza, documentado. `PROTOTIPO` = las 12 claves de `Object.prototype` (Node y el vm) y su `String()`. `ESPACIO_JS` = `/\s/` en todo U+0000…U+10FFFF (25 caracteres) e igual a `trim()`; `cortar_js` = `slice` en 936 casos (negativos, fuera de rango, mitad de un par). `__proto__`: lanza solo con el paralelo que pasa los filtros; en los otros 7 caminos, igual a Node y sin contaminar. `azar.py`: `mulberry32` sin cambios (solo se agregó `barajar`). `legacy_js` falla (no se omite) con error de Node o salida vacía.
  - Mutaciones: revertir H1 hace fallar 5 pruebas; revertir H2, 3. Se dejaron como estaban.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest -rs`: 265 pruebas pasan, ninguna omitida (251 + 3 de `test_apoyo.py` + 11 de `salasReplica`).
  - Instalación limpia: clon nuevo de 58b7c26, venv nuevo con `pip install -e ".[dev]"` en Windows: 251 pasan. No se pudo probar en Linux ni macOS (esta máquina no tiene WSL); `conftest.py` usa `shutil.which("node")`, `pathlib` y UTF-8 explícito, sin rutas de Windows.
  - Rendimiento: catálogo de una grilla inventada de 35 filas × 60 salas llenas (2 100 entradas): ~20 ms, igual a Node.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `GET /salud` responde 200.
  - `git diff --stat 0a8dfe4..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
  - INVENTARIO: 25 con paridad y 256 pendientes del motor o la API, iguales a las filas; `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_` con destino por decidir en la Sesión 6.
- Sigue: probar `pytest` en Linux o macOS (CI); llevar las 3 preguntas del SPEC al equipo e Ignacio; PR hacia main cuando el equipo lo pida. Después, Sesión 6 (métricas).
- Bloqueado: importación (V-01…V-03). V-09 sigue pendiente con Ignacio.

## 2026-12-10 · Sofía · sesion-5-catalogo-grilla (revisión)
- Hecho: segunda mirada sobre `git diff 0a8dfe4..980cd34`, comparando contra `PF_Todo.gs` y Node 26, no contra el SPEC. Tres hallazgos, los tres corregidos con una prueba que antes fallaba:
  - H1: `objeto_js.clave_js` dejaba los `int` como `int`, así que `5` y `"5"` eran claves distintas. `asignaturasSemestre: [1234567]` excluía `1234567-01` (Node lo acepta) y la ocupación con `"5"` y `5` lanzaba `TypeError` (Node da `{"5": 2}`). Ahora la clave siempre es texto.
  - H2: `ids_bloques` recorría las claves de un dict y lanzaba `TypeError` con un número o un bool; Node da `{}` en los tres casos. Ahora solo recorre una lista o un texto.
  - H3: `test_catalogo_salas.py` copiaba dos nombres de sala de runTestsPF (l. 6465 y 6467), nombres de la grilla que el equipo decidió no copiar. Ahora son inventados (`ZZ 9-1`, `ORION`). No bloqueante: no hay datos de personas.
  - Sin diferencias en el resto: alcance (16 funciones, sin `pfVentanaDeConteos_` ni `pfBloquesDesdeConteos_`), importaciones de la Sesión 4, motor sin E/S y módulos de menos de 400 líneas (`test_motor_puro.py` recorre `motor/catalogo/` con `rglob`), fixtures inventados, decisiones movidas iguales en SPEC, INVENTARIO y ARQUITECTURA. Unos 170 casos comparados en vivo con Node: claves del prototipo, regex con espacios Unicode y dígitos no ASCII, avisos letra por letra, `letra_columna`, `leer_replicas`, `barajar`, ocupación, constantes y el escenario B entero (8 claves, en orden).
  - Todos los asertos de runTestsPF que tocan estas funciones están en pytest. Mutaciones a mano (orden de excluidas, orden de claves de una excluida, paso de 5, `>= 3` de `normalizar_dia`, `i + 1` de `barajar`, límite 35 de `sumar_bloques`, primera capacidad de `salas`): las 7 hacen fallar alguna prueba; se revirtieron.
  - SPEC: sección «Revisión», claves siempre texto e `ids_bloques` sin lista en «Diferencias JS/Python». INVENTARIO: notas de pfIdsBloques_, pfConstruirCatalogo_ y pfOcupacionDesdeFotografia_. El HANDOFF no difiere del original en estas reglas.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest`: 251 pruebas pasan, ninguna omitida (247 + 4 casos nuevos).
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
  - `uvicorn app.main:app`: `GET /salud` responde 200.
  - `legacy/`, `tools/paridad/esperados/`, `backend/app/` y `frontend/` sin cambios.
  - Diferencia que queda, ya documentada: `ceros` lanza `ValueError` donde JS lanza `RangeError`.
- Sigue: llevar las 3 preguntas abiertas del SPEC al equipo e Ignacio y abrir el PR de la rama. Después, Sesión 6 (métricas).
- Bloqueado: importación (V-01…V-03). V-09 sigue pendiente con Ignacio.

## 2026-12-10 · Sofía · sesion-5-catalogo-grilla
- Hecho:
  - Entorno: esta máquina no tenía Python ni Node. Se instalaron Python 3.12.10 y Node 26.15.0 (winget) y se creó `backend/.venv`.
  - `specs/catalogo-grilla/SPEC.md`: 16 funciones, constantes, R-CAT-01…04 y la configuración de §7.4 marcadas [OBS]/[PROP]. Paso 0 [PROP]: el motor recibe solo `str`, números, `bool` y `None`, y la importación convierte las fechas (falta decidir a qué texto). El código no cambia: `texto` sigue lanzando `TypeError`.
  - `motor/catalogo.py` pasa a ser el subpaquete `motor/catalogo/` (`normalizacion`, `grilla`, `salas`, `construccion`, `ocupacion`). `from motor.catalogo import …` sigue funcionando.
  - Nuevos: `motor/constantes.py` (PF_DIAS…PF_TOTAL_BLOQUES) y `motor/objeto_js.py` (claves del prototipo, orden de claves de JS, `sort` de V8 con `NaN`). En `formato.py`: `largo_js`, `cortar_js`, `ESPACIO_JS`, `colapsar_espacios_js`.
  - Portadas: pfNormalizarDia_, pfLeerReplicas_, pfColumnasDeSala_, pfValidarColumnas_, pfLetraColumna_, pfIdsBloques_, pfConstruirCatalogo_, pfColumnasReplica_, pfSalas_, pfEsMarcaA3_, las 5 de ocupación y pfBarajar_.
  - **Decisiones del equipo [PROP]:**
    - `pfSalas_` y `pfEsMarcaA3_` pasan de `cambios.py` a `catalogo/salas.py`, porque el catálogo las necesita.
    - `pfBarajar_` va a `azar.py` (pendiente desde la Sesión 3).
    - El catálogo es un `TypedDict` con las mismas 8 claves camelCase que JS.
    - Se movieron las filas del INVENTARIO y la tabla de ARQUITECTURA.
  - Rarezas reproducidas, comprobadas en Node (SPEC, P-01):
    - Una celda de bloque `constructor` da un id de texto y `NaN` en `bloquesPorParalelo`.
    - `constructor-01` lanza `TypeError`, como el original.
    - Las claves numéricas van primero en los objetos.
    - El `sort` de V8 con `NaN` se dedujo registrando sus comparaciones.
    - **No se reproduce** el paralelo `__proto__`, que en JS contamina `Object.prototype`: aquí lanza `NotImplementedError`.
  - La grilla «salas como en la planilla» de runTestsPF (l. 5963) parece usar salas reales. No se copió: la prueba usa una equivalente inventada y se compara con Node.
  - Apoyo: `tests/apoyo.py` (`pf_fixture`, `json_js` para comparar con orden). `legacy_js` pasa el programa a Node por la entrada estándar (límite de la línea de comandos de Windows). `fixtures/escenario-b/README.md`: «12 clases» → 13.
  - INVENTARIO: 16 filas pasan a `con paridad (Sesión 5: …)`. Resumen: 256 pendientes del motor o la API, 25 con paridad. `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_` quedan con destino por decidir en la Sesión 6.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest`: 247 pruebas pasan, ninguna omitida (162 anteriores, 71 nuevas y 14 de `test_motor_puro.py` por los módulos nuevos).
  - El catálogo del escenario B y 31 grillas límite dan el mismo JSON que Node, orden incluido.
  - `barajar` da la misma permutación que `pfBarajar_` con 5 semillas y 7 largos.
  - `ordenar_numeros` ordena igual que V8 en 405 listas con `NaN`.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `legacy/` y `tools/paridad/esperados/` sin cambios. Ningún G-xx cambia.
  - No existe `docs/hoja-de-ruta.html` en el repositorio, así que no se actualizó. El plan de sesiones no cambió.
- Sigue:
  - Sesión 6: métricas en `motor/metricas.py`, con G-02 y G-08. Incluye `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_`, que dependen de `pfVentanaDia_`, `pfUmbralVentana_` y `pfPenalizarVentana_`; se decide ahí si van a `metricas.py` o al catálogo.
  - Antes: una segunda mirada de esta sesión en una sesión nueva, y llevar 3 preguntas del SPEC al equipo e Ignacio (fechas en celdas, filas con bloque mal escrito y réplicas inexistentes). La cuarta (la grilla que parece real) quedó resuelta por el equipo: se usa la inventada.
- Bloqueado: importación (V-01…V-03). V-09 sigue pendiente con Ignacio.

## 2026-12-09 · Samuel · sesion-4-catalogo-normalizacion (revisión)
- Hecho: segunda mirada sobre el diff, el original y G-03. El código no cambia. Se corrigió el SPEC en tres puntos:
  - El `TypeError` con fechas es una diferencia con el original. `getValues()` entrega `Date`, y en la zona de Chile `String(fecha)` lleva `GMT-0300`, así que `pfNormalizarParalelo_` lo acepta como paralelo. Queda como decisión al portar la importación (V-01…V-03, B-22).
  - `corregirSiglasConGuion` corrige B-01 solo en parte: `FIN100-1401` se sigue perdiendo, y si `FIN100` existe el alumno queda en esa asignatura. Las dos llamadas comparan con conjuntos distintos (catálogo y lista del semestre).
  - Hay 3 preguntas nuevas para Ignacio en el SPEC. También se anotó en qué difiere el HANDOFF (§10 B-01 y §13 V-09); el HANDOFF no se editó.
- Verificado: `pytest`, 162 en verde. `run-tests-pf.js`, 292 afirmaciones y 0 fallas. El backend arranca y `GET /salud` responde 200. El diff no toca `backend/app/` ni `frontend/`.
- Sigue: llevar las preguntas a Ignacio y abrir el PR de la rama.
- Bloqueado: nada.

## 2026-12-09 · Samuel · sesion-4-catalogo-normalizacion
- Hecho:
  - `specs/catalogo-normalizacion/SPEC.md`: 5 funciones portadas y 1 que queda fuera con su motivo. Reglas R-NOR-01…03 y rarezas B-01…B-03 marcadas [OBS], con detalles del código que el HANDOFF no menciona (sigla sin número, número sin sigla, recortes). Decisiones [PROP]: `TypeError` con tipos no previstos y `asignaturas` como `Mapping[str, bool]`. Sin preguntas nuevas para Ignacio; V-09 sigue abierta.
  - `motor/catalogo.py` (147 líneas): `texto` ← pfTexto_, `normalizar_paralelo` ← pfNormalizarParalelo_, `curso_desde_paralelo` ← pfCursoDesdeParalelo_, `es_externo` ← pfEsExterno_, `normalizar_curso` ← pfNormalizarCurso_. Reproduce `length`/`slice` de JS en unidades UTF-16 y las expresiones `\d`/`$` de JS (solo ASCII, final exacto).
  - `corregirSiglasConGuion` sí cambia `pfNormalizarCurso_`: se porta como el parámetro `corregir` (por defecto `False`, que reproduce B-01), igual que el original.
  - `motor/formato.py`: + `recortar_js` (`trim()` de JS; `str.strip()` recorta otros espacios).
  - `pfNormalizarDia_` no entra: no la usa el núcleo ni la prueba runTestsPF. Se porta con `pfConstruirCatalogo_`.
  - INVENTARIO: pfTexto_, pfNormalizarParalelo_, pfCursoDesdeParalelo_, pfEsExterno_ y pfNormalizarCurso_ pasan a `con paridad`. Resumen: 272 pendientes del motor o la API, 9 con paridad.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest`: 162 pruebas pasan, ninguna omitida (92 anteriores + 70 nuevas). Cubren G-03 `paralelos` y `token`, los asertos de runTestsPF (l. 5701-5708 y 5796-5799) y 63 casos límite comparados en vivo con Node en las cinco funciones: espacios Unicode, números, `None`, `bool`, varios guiones, dígitos no ASCII, emoji, `-xx`, claves del prototipo de JS. `recortar_js` se comparó con `trim()` en los 65 536 caracteres del plano básico.
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
  - `legacy/` y `tools/paridad/esperados/` sin cambios.
- Sigue: Sesión 5, resto del catálogo en `motor/catalogo.py`: `pfNormalizarDia_`, `pfLeerReplicas_`, `pfColumnasDeSala_`, `pfValidarColumnas_` y `pfConstruirCatalogo_` (G-02, R-CAT). Si el módulo pasa de 400 líneas, dividirlo en `motor/catalogo/`. Antes, decidir con el equipo qué tipos de celda entrega la lectura de XLSX (fechas, por ejemplo), porque hoy lanzan `TypeError`.
- Bloqueado: importación (V-01…V-03). V-09 (corregir B-01…B-03) sigue pendiente con Ignacio.

## 2026-12-09 · Samuel · sesion-3-motor-base
- Hecho:
  - `specs/motor-base/SPEC.md`: 4 funciones, reglas marcadas [OBS]/[PROP], criterios de aceptación, sin preguntas para Ignacio.
  - `backend/` como proyecto Python: `pyproject.toml` (Python ≥3.12, como dice backend/CLAUDE.md; FastAPI y uvicorn; extra `dev` con pytest y httpx), `app/main.py` con `GET /salud`, `tests/conftest.py` con los fixtures `esperado` (lee `tools/paridad/esperados/`) y `legacy_js` (evalúa `PF_Todo.gs` en Node; sin `node` falla, salvo con `PARIDAD_SIN_NODE=1`).
  - Portadas: `pfRandom_` → `motor/azar.py` (`mulberry32`), `pfFmt_` y `pfMiles_` → `motor/formato.py` (`fmt`, `miles`, con `redondear_js` = Math.round y `texto_js` = String() de JS), `pfConfigPorDefecto` → `motor/config.py` (`config_por_defecto`, dict nuevo en cada llamada).
  - **Decisión del equipo:** `pfRandom_` va en un módulo propio, `motor/azar.py`, y no en `fotografia.py`. Lo usan la fotografía, los movimientos con reubicación y la verificación completa (§5.6.2). Se movieron la fila del INVENTARIO y la tabla de ARQUITECTURA. Además, ARQUITECTURA cita ahora §7.4 para `config.py` (antes decía §4.6).
  - INVENTARIO: las 4 filas pasan a `con paridad`. Resumen: 277 pendientes del motor o la API y 4 con paridad.
- Verificado:
  - `cd backend && .venv/Scripts/python -m pytest`: 90 pruebas pasan y ninguna se omite. Cubren G-01 (`==`), la parte `fmt` de G-03, los asertos de runTestsPF l. 5877-5894 y la comparación en vivo con Node:
    - 200 valores para 26 semillas: negativas, ≥2³², >2^53, decimales, texto, None, bool, NaN y ±Infinity.
    - 42 entradas de `pfFmt_`: texto, None, bool, 1e21, 10**400, ±Infinity y NaN.
    - 14 entradas de `pfMiles_`.
  - Segunda mirada en una sesión nueva: 0 diferencias en unas 104 000 entradas de `fmt`, `miles` y `texto_js`. Encontró 5 problemas y todos se corrigieron:
    - Los enteros enormes hacían caer el formato.
    - La semilla mayor que 2^53 daba otra secuencia, y las semillas no enteras se rechazaban. Ahora se aplica ToUint32 completo, así que 12345.0 ya no hace caer el motor.
    - Sin Node, las pruebas en vivo se omitían en silencio. Ahora fallan, salvo con `PARIDAD_SIN_NODE=1`.
    - Los tipos no previstos valían 0 sin avisar. Ahora lanzan `TypeError`; `numbers.Real` y numpy se aceptan. También comparan la configuración (claves, orden y valores) y comprueban que `motor/` no importa módulos de E/S y que sus módulos tienen menos de 400 líneas.
  - `uvicorn app.main:app` → `GET /salud` responde 200 `{"estado":"ok"}`.
  - `legacy/` y `tools/paridad/esperados/` sin cambios.
- Diferencia con el HANDOFF (manda el código): §5.6.3 recomendaba `floor(x + 0.5)` para `Math.round`. Con 0.49999999999999994 esa fórmula da 1 y `Math.round` da 0, así que se implementó `x − floor(x) ≥ 0.5`. No cambia ningún G-xx. §5.6.3 ya está corregido y apunta a `redondear_js`.
- Aviso: la prueba de `/salud` muestra una advertencia de Starlette porque `TestClient` usa `httpx`. No falla.
- Sigue: Sesión 4, catálogo y normalización en `motor/catalogo.py`. Portar `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_` y `pfNormalizarCurso_` contra la parte de paralelos y `token` de G-03. B-01…B-03 se reproducen tal cual (V-09 sigue pendiente con Ignacio). Al portar `pfBarajar_`, decidir si va a `azar.py`.
- Bloqueado: importación (V-01…V-03). Siguen abiertas V-06…V-12 y V-16; ninguna frena el motor.

## 2026-12-09 · Felipe · decisiones-ignacio-2026-12-09
- Hecho: se anotaron las respuestas de Ignacio del 2026-12-09.
  - **Despliegue (antes D1, HANDOFF V-15 parcial):** FastAPI en un servidor propio entregado al equipo; los datos de acceso están pendientes. ARQUITECTURA A5. Queda abierto D5 (dónde se publica el frontend).
  - **Alcance (V-05) y predicción (V-04): se migra todo, A–G.** C y F se migran como su equivalente web. G se migra como importación: los datos reales de `test.gs` nunca entran al repositorio. ARQUITECTURA A6, con `prediccion.py` y `fo.py` agregados a los módulos.
  - HANDOFF §2.2, §12 y §13 actualizados. ARQUITECTURA ahora cita §13 en vez de §9.
  - INVENTARIO: las 84 filas en «decisión pendiente» (Prediccion, ParametrosPrediccion, evaluar_fo, ConfiguracionFO, copiarCursosAProfes y test.gs) pasan a `pendiente` o `pendiente (UI)`. Resumen: 281 del motor o la API, 168 de interfaz, 0 por decidir. `tools/generar_inventario.py` cambió igual, para que regenerarlo no deshaga los estados.
- Verificado: no queda ninguna fila «decisión pendiente (HANDOFF …)» en el INVENTARIO y los conteos del resumen coinciden con las filas.
- Sigue: Sesión 3, esqueleto de `backend/` más `config.py`, `formato.py` y `mulberry32` (G-01, G-03). Cuando lleguen los datos del servidor, anotarlos fuera del repositorio y decidir D5.
- Bloqueado: importación (V-01…V-03). Siguen abiertas las preguntas de reglas V-06…V-12 y V-16; ninguna frena el motor.

## 2026-12-09 · Felipe · sesion-2-paridad
- Hecho:
  - `tools/paridad/`: `cargar-legacy.js` carga `PF_Todo.gs` sin modificarlo, en `vm` y con stubs vacíos de las APIs de Google. También se agregaron `run-tests-pf.js`, `generar-esperados.js`, `handoff-11.js` (cifras de §11 como datos) y `comparar-handoff.js`. Se reescribió el README.
  - `fixtures/escenario-b/`: escenario B de §11 (inventado) con la forma de la grilla antigua (`horario.json`, `prediccion.json`, `config.json`) y su README.
  - `tools/paridad/esperados/G-01.json … G-12.json`, generados con las funciones originales. G-11 reproduce `simularCompleto` (PF_App.html) con las mismas llamadas a `PF_Todo.gs`.
  - HANDOFF: V-17 cerrado con el recuento comprobado. §0 y §1 ya no hablan de anexos «por generar» y apuntan a `tools/paridad/`. §11 dice que fue reverificado.
  - `specs/paridad/SPEC.md`.
- Verificado:
  - `node tools/paridad/run-tests-pf.js` → «TODO OK (293 comprobaciones)», 0 fallas. Son 292 afirmaciones: runTestsPF cuenta una línea vacía (l. 6474-6475). V-17 resuelto: la cifra distinta de la bitácora venía de una ejecución cortada y se descarta.
  - `node tools/paridad/comparar-handoff.js` → 112/112 cifras de §11 coinciden con el código: ninguna diferencia.
  - `generar-esperados.js` es determinista: el md5 de los 12 archivos no cambió entre dos ejecuciones.
  - `legacy/` sin cambios.
  - INVENTARIO sin cambios de estado: no se portó ninguna función, y `runTestsPF`/`pfFixture_` siguen en «portar como pruebas».
- Sigue: portar `runTestsPF` a pytest (primera batería, sobre `pfFixture_`) y empezar el motor Python con `pfRandom_` → G-01 como primera prueba de paridad contra `esperados/`.
- Bloqueado: formato de importación (V-01…V-04, pendiente con Ignacio).

## 2026-12-09 · Felipe · sesion-1-higiene
- Hecho:
  - Hook de `legacy/` multiplataforma: usa `python3` si funciona y si no `python` (en Windows `python3` era el alias roto de la Store y el hook no bloqueaba nada). Mensaje en UTF-8.
  - Referencias al HANDOFF v2: el INVENTARIO y su generador citaban la numeración de la v1 (§3.x, §9.x). Ahora citan §4.x/§5.x y los vacíos V-xx. También se corrigieron ARQUITECTURA, CLAUDE.md y la skill (§5.6 para paridad; §10 B-01…B-03 para las rarezas).
  - HANDOFF §0, §5 y §11: los anexos `motor-referencia-pf.js` y `escenario-prueba-B.json` no se conservaron; ahora apuntan a `tools/paridad/` y `fixtures/escenario-b/`, que se rehacen en la Sesión 2.
  - `tools/paridad/README.md`: recuento de `runTestsPF` corregido a 293 comprobaciones, citando V-17. Python mínimo: 3.12 o superior.
- Verificado: el hook devuelve código 2 con una ruta en `legacy/` y 0 con una en `docs/`; un Write real en `legacy/` fue bloqueado. No quedan citas a §3.x ni a §9.x en INVENTARIO, ARQUITECTURA ni CLAUDE.md.
- Sigue: Sesión 2, harness de paridad. Cargar `PF_Todo.gs` en Node sin modificarlo, correr `runTestsPF` (resuelve V-17), crear `fixtures/escenario-b/` y generar `tools/paridad/esperados/` (G-01…G-12).
- Bloqueado: formato de importación (V-01…V-04, pendiente con Ignacio).

## 2026-12-09 · equipo · main
- Hecho: estructura inicial del repositorio; HANDOFF, INVENTARIO (borrador automático, 537 funciones), CLAUDE.md, plantilla de SPEC, hook que protege legacy/ y skill portar-funcion.
- Verificado: nada todavía (no hay código).
- Sigue:
  1. Crear el tablero en GitHub Projects y llevar a la revisión semanal la decisión de GitHub Pages frente a FastAPI (docs/ARQUITECTURA.md, D1).
  2. Revisar el INVENTARIO: las 42 filas «revisar destino» y las que mezclan lógica con lectura de hojas.
  3. Script de paridad (tools/paridad/) con los datos de prueba de `pfFixture_`.
  4. Prototipo de la semana 1: cargar datos inventados, mostrar la semana y las cifras globales.
- Bloqueado: formato de importación (HANDOFF §9.A, pendiente con Ignacio).
