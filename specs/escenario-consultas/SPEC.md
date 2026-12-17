# SPEC — escenario-consultas: vigencia, diagnósticos, sugerencias y simulación

## Encargo
- Funcionalidad y responsable: las consultas de la API sobre un escenario guardado. Ninguna guarda nada. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **13b2 · Vigencia, diagnósticos y sugerencias**. API (`backend/app/escenarios/`) y paridad (5 funciones puras de PF_Io en `backend/motor/`).
- Tarjeta del tablero: [completar].
- Usuario, situación concreta y decisión que necesita tomar: la coordinación tiene el semestre cargado y fotografiado. Quiere saber qué clase conviene mover, a qué bloque y con qué efecto, y qué problemas tiene el horario, antes de cambiar nada.
- Estado: acordada (plan aprobado el 2026-12-15). Lo marcado [PROP] es propuesta.
- Fecha y resultado de la revisión: 2026-12-15, revisión independiente (sección «Revisión» al final): 7 hallazgos, ninguno alto; H1, H2, H5, H6 y H7 corregidos, H3 y H4 esperan al equipo.

## Comportamiento actual y cambio solicitado

**Hoy [OBS]:** el panel analiza la celda elegida (`pfAnalizarCelda_`) y muestra choques, reparto y destinos; la app estima los 35 bloques (`pfSugerencias_`) y los verifica repartiendo de nuevo (`simularDestino`). Los diagnósticos se calculan en el navegador. Si la fotografía no está al día, el panel pide regenerarla (`pfRevisarFotografia_`). En la web, el motor ya calcula casi todo y la API no lo entrega.

**Cambia:**
- `GET /escenarios/{id}` suma los datos que pidieron la 16b y la 16c.
- Rutas nuevas de vigencia, diagnósticos, choques por bloque, análisis, sugerencias, simulación y salas libres.
- La API muestra el número real del paralelo (`IER010-100` → «100») [EQUIPO, 2026-12-15]. El motor conserva el suyo.

**Fuera de esta entrega:** editar, deshacer, regenerar y guardar (13c); destinos bloqueados al final y clave protegida que bloquea (RC2); reservas en lo exportado y borrado en lote (RC4); rendimiento (D2); `frontend/`.

## Datos e interfaces

### Campos nuevos de `GET /escenarios/{id}`
También en la respuesta de `POST /escenarios/importar`. Ningún campo anterior cambia de forma ni de valor, salvo `numero`.

| Campo | Qué es |
|---|---|
| `asignaturas` | `[{asignatura, nombre, semestre, carreras, tipo}]`, ordenadas por sigla: las que tienen clases y las de la lista del semestre. `nombre`, `semestre` y `tipo` son texto (`""` si no se sabe); `carreras`, una lista (`[]` si no se sabe) |
| `profesores` | `[{sigla, nombre}]`: la tabla sigla/profesor, ordenada por nombre |
| `bloquesProtegidos` | Ids de bloque de la clave protegida: `[24]` |
| `salas[].nombreVisible` | El nombre, numerado si se repite («PISCIS 1», «PISCIS 2») |
| `catalogo.entradas[].texto` | El texto original de la celda Curso |
| `catalogo.entradas[].pideA3` | La clase pide la sala A3 (una réplica, nunca) |
| `catalogo.entradas[].salaVisible` | «A3★» si la pide; si no, el `nombreVisible` de su sala |
| `catalogo.entradas[].columnaReal` | En una réplica, la `columna` (desde 0) de su sala real; si no, `null` |
| `catalogo.entradas[].profesores` | Quiénes dictan esa clase (R-PRO-01 y 02). `[]` en ayudantías, réplicas y clases sin profesor |
| `fotografia.resumen.peores[].paralelos[].numero` | **Corregido:** el número real. `IER010-100` → «100» (antes «0»), `FIN100-14-06` → «6» |

### Rutas
Todas las respuestas traen `escenarioId` y `version`.

**Unidades** (corregido en la revisión, H1). Solo se divide por `replicas` lo de la primera fila:

| Unidad | Dónde |
|---|---|
| **Alumnos simulados: la interfaz divide por `replicas`** | `/sugerencias`: `alumnos…`, `delta…`, `reubicados`, `salenDelParalelo` y `choquesNuevos`. `/choques`: `alumnosConChoque`. `/analisis`: todas las cifras de alumnos, choques y ventanas, salvo las de las otras filas. `/diagnosticos/reparto`: `total` y, en `filas`, `alumnos`, `chocarian`, `leConviene` y `causas[].alumnos`. `filtro.sinParalelo[].pedidos` |
| **Ya dividido por R: no se divide otra vez** | `/simular`: `antes`, `despues`, `delta` y `reubicados`. `/analisis`: `resumenFoto`. Las frases: `diagnosticoReparto`, `diagnosticos` de `/reparto` y `texto` de `/malla` |
| **No depende de R** | Promedios por alumno y porcentajes (`deltaVentanas`, `reparto.filas[].ventanas`, `distribucion…[].porcentaje`) y `deltaDesbalance` |
| **Matrícula de la planilla (Est.), no simulada** | `distribucion.sobrecupo.alumnos` y los `est` de `salasPropias` y `distribucion` |

Ejemplo (escenario B, R = 10, `CCC3003-01` a Ma 5-6, solo los afectados): la sugerencia dice `deltaAlumnosConChoque: -9` y la simulación, `delta: -0.9`.

| Ruta | Entrada | Respuesta |
|---|---|---|
| `GET …/vigencia` | — | `{alDia, motivo, marca, cambiosDesdeFoto}` |
| `POST …/choques` | `{clases?: [{fila, columna}]}` (índices de `entradas`; sin `clases`, todas) | `{replicas, bloques: [{bloque, alumnosConChoque, malla}]}`, solo los bloques con algo que mostrar. Sin una fotografía al día, `replicas` y `alumnosConChoque` son `null` y quedan los de malla |
| `GET …/diagnosticos` | `carreras` (repetible, opcional: filtra la malla) | `{replicas, malla, profesores, a3, salasPropias, distribucion, fuera, horas, paralelosSinClases, filtro, avisosForma}` |
| `GET …/diagnosticos/combinaciones` | `asignaturas` (repetible, 2 o más) | `{combinaciones}` (R-DIA-01). Una asignatura desconocida no es un error: va a `combinaciones.sinParalelos` y no cuenta, también si es una palabra de JS |
| `GET …/diagnosticos/malla` | `a`, `b` (paralelos) | `{choque, texto, resaltados}` |
| `GET …/diagnosticos/reparto` | `asignatura` | `{replicas, reparto, diagnosticos: {paralelo: frase}}`; `reparto: null` con un solo paralelo |
| `POST …/sugerencias` | `{paralelo, bloqueDesde, reubicar?, profesorSupuesto?}` | `{replicas, externo, sugerencias}`, hasta 34: los bloques donde el paralelo no está |
| `POST …/analisis` | `{paralelo, bloque?, fila?, columna?, reubicar?, profesorSupuesto?}` | `{replicas, analisis}` (`pfArmarAnalisis_` con `origen`) |
| `POST …/simular` | `{paralelo, bloqueDesde, columna?, destino, salaDestino?, forma?, reubicar?}` | `{forma, antes, despues, delta, deltaVentanas, deltaDesbalance, reubicados, salaDestino, segundos}` |
| `GET …/salas-libres` | `bloque`, `estudiantes?`, `columna?` | `{bloque, salas}` (R-MOV-07) |

- `fila` y `columna`: índices desde 0, como en `catalogo.entradas`. `salaDestino` y `salas[].columna`: desde 1, como en `salas`.
- `reubicar` es `true` por defecto (`reubicarAfectados`, R-MOV-03).
- `forma` (A8): `"repartir"` (por defecto) reparte de nuevo a todos; `"afectados"` mueve solo a los inscritos del paralelo. `reubicar` y `reubicados` solo cuentan en la segunda; en la primera `reubicados` es `null`.

Ejemplo (escenario B, G-09): `{"paralelo": "CCC3003-01", "bloqueDesde": 1, "reubicar": false}` → la primera sugerencia es `{"hacia": "Ma 5 - 6", "idHasta": 9, "deltaAlumnosConChoque": -1, "conflictos": [], "bloqueado": false, …}`.

**`diagnosticos.filtro`** (los datos de `pfTextoFiltroAsignaturas_`, no su texto): `{hoja, asignaturas, fuera, dudosos: [{curso, paralelos}], sinParalelo: [{curso, pedidos, paralelosFuera}]}`. `null` si no hay lista del semestre. `sinParalelo` es `null` sin predicción.

`fuera` (de `filtro`) incluye las reservas, como el original: quien lo muestre puede quitar las de `diagnosticos.fuera.reservas`.

**`diagnosticos.a3`:** `[{bloque, clases}]`; hay error si un bloque tiene más de una clase. **`distribucion`:** `{sugerencias, sobrecupo: {clases, alumnos}}`. **`malla[].combinaciones`:** `{sinChoque, total}`, o `null` si una de las dos asignaturas tiene un solo paralelo.

**`POST …/analisis`:** usa la celda indicada si el paralelo sigue ahí; si no, su clase del `bloque`; si no, la primera (`pfUbicarParalelo_`). La respuesta dice cuál fue (`analisis.idBloque` y `origen`).

**`diagnosticos.fuera`:** `{grupos: [{tipo, texto, motivo, curso, celdas}], reservas: [{fila, columna, bloque, sala, texto}]}`.

### Errores
Además de los de specs/escenario. Un id de bloque fuera de 0…34, o una fila, columna o Est. mayor que 1 000 000, da el 422 de FastAPI, `{"detail": […]}`. Un cuerpo que no se puede leer (JSON muy anidado o un entero de miles de cifras) da su 400, `{"detail": "There was an error parsing the body"}`.

| Estado | `codigo` | Cuándo |
|---|---|---|
| 409 | `sin_fotografia` | La consulta necesita la fotografía y no hay predicción |
| 409 | `fotografia_desactualizada` | `vigencia` dice que no está al día; el mensaje trae el motivo |
| 422 | `paralelo_desconocido` | El paralelo no está en el horario |
| 422 | `paralelo_excluido` | Está en la grilla, pero fuera de las listas: el mensaje es `pfNotaExcluida_` |
| 422 | `sin_clase_en_bloque` | El paralelo no tiene clase en ese bloque (o en esa columna) |
| 422 | `clase_desconocida` | `clases` trae una celda que no es una clase, o la de `analisis` no está en una sala |
| 422 | `asignatura_desconocida` | La asignatura no tiene paralelos en el horario |
| 422 | `pocas_asignaturas` | Menos de dos asignaturas distintas en las combinaciones |
| 422 | `sin_choque_de_malla` | Los dos paralelos no chocan en la malla |
| 422 | `fila_sin_bloque` | La fila indicada no es un bloque |
| 422 | `sin_sala_libre` | No hay sala libre en el destino |
| 422 | `movimiento_invalido` | Una validación dura de R-MOV-10, con su mensaje (también si el bloque no está en la grilla) |
| 422 | `dato_no_admitido` | Un nombre de la planilla que el motor no reproduce (una sala llamada «constructor»). También en `POST /escenarios/importar`, si es un paralelo: el mensaje dice la celda y no se guarda nada |

### Módulos
`backend/app/escenarios/`: `vistas.py` (campos nuevos y número real), `consultas.py` (vigencia, choques, sugerencias, análisis, simular, salas libres), `diagnosticos.py` y `rutas_consultas.py`. Produce la API; consumen la 16c, la 16d y la 16f.

## Funciones antiguas que cubre

| Función | Destino | Estado al cerrar |
|---|---|---|
| `pfNotaExcluida_` | `motor/catalogo/filtro.py › nota_excluida` | con paridad |
| `pfDemandaSinParalelo_` | `motor/catalogo/filtro.py › demanda_sin_paralelo` | con paridad |
| `pfTextoFiltroAsignaturas_` | `motor/catalogo/filtro.py › datos_filtro_asignaturas` (los datos) | con paridad: el texto armado con ellos es el del original |
| `pfUbicarParalelo_` | `motor/movimientos/ubicacion.py › ubicar_paralelo` | con paridad |
| `pfArmarAnalisis_` | `motor/diagnosticos/analisis.py › armar_analisis` | con paridad |
| `pfAnalizarCelda_` | `POST …/analisis` (sin caché, celda activa ni vistas) | probada |
| `pfVistaPrevia` | `POST …/simular` con `forma: "afectados"` | probada |
| `pfListaProfesores` | `profesores` de `GET /escenarios/{id}` | probada |
| `pfContextoDesdeHorario_` | `consultas.py › contexto_vigente` | probada |

## Reglas y decisiones abiertas

### Obligatorias
- Ids de bloque por HTTP: se convierten a entero y se exigen en 0…34 antes del motor.
- Las consultas no usan el candado, no cambian la versión ni el archivo, y no modifican `contexto`, `catalogo` ni `config_motor`.
- Los datos de alumnos no salen por la API: solo conteos.
- Número real del paralelo [EQUIPO, 2026-12-15]: lo entrega la API. También en el reparto y en su frase.

### Propuestas [PROP]
- **Orden de las sugerencias:** el de R-MOV-05 [OBS]. `bloqueado` y `motivo` ya vienen en cada una. Desde la Sesión RC2 (2026-12-16), los bloqueados van al final y la clave protegida bloquea (specs/movimientos-confirmados).
- **Simular valida como mover** (`validar_mover`, R-MOV-10), en las dos formas. `pfVistaPrevia` solo revisaba el origen: aquí también falla sin sala libre o si el paralelo ya tiene clase en el destino, porque ese movimiento no se podría aplicar. Los conflictos de profesor y la clave protegida no impiden simular; desde la RC2 la respuesta agrega `bloqueado`, `motivo` y `salasDestino`.
- **Fotografía desactualizada:** 409, como el panel. La app antigua la regeneraba sola al cargar (R-VIG-03). Hoy no ocurre: la API la regenera con cada cambio. La 13c decide qué pasa con las ediciones.
- **`marca`** es la fecha en que se generó la fotografía: se guarda como `fotografia.generada`. Un archivo anterior no la tiene y usa `actualizado`; `FORMATO` no sube.
- **Profesores** en modo `"v07"` y **fuera** en modo `"v21"`: son las reglas confirmadas que ya existen como modo aparte. La primera solo agrega `codigo`, `tipo` y `bloqueado`; la segunda saca las reservas a su lista. `catalogo.excluidas` no cambia.
- **`nombreVisible`** con una sala llamada como una palabra de JS: el nombre sin numerar, para que el escenario se pueda leer.
- **`dudosos`** entrega ids completos: el original mostraba las dos últimas cifras.

### Preguntas para el equipo
1. Un laboratorio en dos salas del mismo bloque da resultados distintos en las dos formas de simular, hasta la RC2 (V-24; specs/cambios, pregunta 3). ¿La 16d lo avisa mientras tanto? Propuesta: sí. **Ya no hace falta (Sesión RC2, 2026-12-16):** las dos salas se mueven juntas en las dos formas.
2. (Revisión, H3) Con un bloque en dos filas de la grilla, `salas-libres` y `simular` miran solo la primera, como el original: una sala ocupada en la segunda sale libre. ¿Se miran todas las filas, se impide mover a ese bloque o solo se avisa? Hay que decidirlo antes de que la 13c aplique movimientos. **Decidido por el equipo (2026-12-17):** ninguna de las tres: **la importación une en una las filas de un bloque repetido** (ARQUITECTURA A14), y así el motor no cambia. Lo hace la 13c.
3. (Revisión, H4) ¿Se pone un tope de asignaturas o de tiempo a las combinaciones? Con muchas y sin ninguna combinación libre tardan más de 10 s.
4. (Revisión) `/simular` acepta como destino el mismo bloque (equivale a cambiar de sala). ¿Se permite?
5. (Revisión) `/simular` acepta un curso de servicio, que no tiene sugerencias. ¿Se permite?

Para Ignacio no hay preguntas nuevas.

## Criterios de aceptación
1. Dado el escenario B con predicción, cuando se piden sugerencias de `CCC3003-01` desde Lu 3-4, entonces las 5 primeras son las de G-09 (sin reubicar) y G-10 (reubicando).
2. Dado ese escenario, cuando se simula moverlo a Mi 1-2 en S3 con `"repartir"`, entonces `despues` y los deltas son los de G-11, con y sin mejora local.
3. Dado ese escenario, cuando se piden las combinaciones y las salas libres de Ju 7-8 para 25 alumnos, entonces son las de G-12.
4. Dada una fotografía a la que le cambia la predicción, los paralelos o la configuración, o que no registra su origen, o que no existe, cuando se pide la vigencia, entonces `alDia` es falso con el motivo de cada caso.
5. Dado un escenario sin predicción, cuando se piden los diagnósticos, entonces responden los que no dependen de los alumnos; las sugerencias dan 409 `sin_fotografia`.
6. **Caso límite:** dado un id de bloque −1, 35, 1,5, `true` o «lunes», cuando llega a cualquier ruta, entonces la respuesta es 422 y el motor no se llama.
7. Dado `IER010-100`, cuando está entre las asignaturas más desbalanceadas, entonces su `numero` es «100».
8. Dada cualquier consulta, cuando termina, entonces la versión, el archivo y los datos compartidos del escenario quedan iguales.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest tests/test_consultas.py tests/test_consultas_diagnosticos.py tests/test_filtro_analisis.py`.
- Con uvicorn: importar `fixtures/importacion-a/planilla.xlsx`, predecir y llamar a cada ruta (comandos en `backend/CLAUDE.md`).

## Entrega
Hecha el 2026-12-15, completa (sin 13b3).
- **Motor:** las 5 funciones, con paridad exacta en vivo con Node (`tests/test_filtro_analisis.py`, 36 pruebas). El código ya portado no cambió: solo suman exportaciones tres `__init__.py`.
- **API:** 72 pruebas nuevas (`tests/test_consultas.py` y `tests/test_consultas_diagnosticos.py`); criterios 1 a 3 iguales a G-09, G-10, G-11 y G-12; un caso por motivo de vigencia; ids de bloque inválidos sin llamar al motor; ninguna consulta cambia el archivo, la versión ni los datos compartidos, y responden con el candado tomado.
- **Tiempos:** en `docs/PROGRESO.md`.
- **Limitación:** las pruebas de la API usan datos inventados y pequeños. No se probó con la planilla real ni con la interfaz, que todavía no usa estas rutas.
- **Revisión:** abajo. Suma 45 pruebas.

## Revisión

**2026-12-15, revisión independiente (otro chat, sin memoria de la sesión),** del commit `e485df7` contra `main`.

| # | Gravedad | Hallazgo | Estado |
|---|---|---|---|
| H1 | Media | Este SPEC decía que solo `antes`, `despues` y `resumenFoto` venían divididos por R. También vienen divididos `delta` y `reubicados` de `/simular`, y las frases; el sobrecupo es matrícula. La 16d habría dividido dos veces | **Corregido** aquí (tabla «Unidades») y en la ficha 16d, con una prueba con R = 10. El código estaba bien |
| H2 | Media | De 143 errores puestos a propósito en el código nuevo, 57 no los detectaba ninguna prueba; entre ellos, la sala por defecto de `/simular`, `deltaDesbalance`, la frase del reparto y el modo `"v09"` de `ubicar_paralelo` | **Corregido:** `tests/test_consultas_revision.py` y más casos en `tests/test_filtro_analisis.py`. Quedan 24, que no cambian ningún resultado o exigen datos que no llegan al código |
| H3 | Media | Con el mismo bloque en dos filas, una sala ocupada en la segunda sale libre (`fixtures/importacion-a`, bloque 8, «Sala grande»). Viene del original (`pfFilaDeBloque_`) | **Abierto:** pregunta 2 |
| H4 | Media | Tiempos sin documentar: con 25 740 alumnos simulados, sugerencias 11,8 s y simular 11,1 s; combinaciones sin ninguna libre, 34,8 s con 10 asignaturas de 10 paralelos (en el motor) y 13,6 s con 12 de 4 (por HTTP) | **Abierto:** pregunta 3 y D2. Anotados aquí y en las fichas 16d y 16f; no se optimizó nada |
| H5 | Baja | `combinaciones?asignaturas=constructor` culpaba a la planilla por una palabra del pedido | **Corregido** con prueba: va a `sinParalelos`, como cualquier desconocida |
| H6 | Baja | (Anterior a esta sesión) Importar una celda `constructor-01` daba un 500 y dejaba guardado un archivo que nadie podía abrir | **Corregido** con prueba: 422 `dato_no_admitido` con la celda, antes de guardar (`servicio.crear`) |
| H7 | Baja | Detalles de documentos: «hasta 35» sugerencias, el 400 de un cuerpo ilegible, `recursos` en HANDOFF §9.2, `pfContextoDesdeHorario_` en specs/escenario y una coma en ARQUITECTURA | **Corregido** |

**Comprobado sin problemas:** paridad de las 5 funciones con casos propios en Node (480 de filtro, 28 800 de ubicación, unos 9 200 de análisis); la única diferencia exige una asignatura llamada «undefined». Simular da lo mismo que mover la clase en la planilla e importarla de nuevo (87 de 87). Unos 4 400 pedidos sobre 12 planillas inventadas, sin ningún 500 y sin cambiar el archivo, la versión ni los datos compartidos. `GET /escenarios/{id}` solo suma campos. Consultas durante una predicción: cada una responde con la versión anterior o con la nueva, completas. Ningún dato de alumnos en las respuestas, los errores ni el registro.

**Sin comprobar:** la planilla real, la interfaz usando estas rutas, Linux y el CI.
