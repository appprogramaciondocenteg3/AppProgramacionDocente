# SPEC — consultas-interfaz: los datos que las pantallas pidieron a la API

## Encargo
- Funcionalidad y responsable: quince datos de solo lectura que las pantallas ya hechas pidieron a la API y que hoy reemplazan con un texto de «mientras tanto». Equipo con Claude Code.
- Sesión: **13e · Consultas que pide la interfaz** (`docs/sesiones/13e.md`). Tipo: API (`backend/app/escenarios/`), con funciones puras nuevas en `backend/motor/diagnosticos/` y tres funciones del navegador portadas con paridad.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación mira el panel de diagnóstico, el detalle de una clase, la predicción y Diagnósticos. Hoy ve un 0 que puede ser falta de datos, solo 10 pares de choques y el total del sobrecupo, sin saber qué clases son. Necesita los datos completos para decidir qué corregir.
- Estado: acordada (plan aprobado el 2026-12-17). La forma de cada campo la decide este SPEC; las de los pedidos eran propuestas.
- Fecha y resultado de la revisión: 2026-12-17, sin nada grave; una corrección (H1) y cinco pruebas más. Ver «Revisión».

## Comportamiento actual y cambio solicitado

**Hoy [OBS]:** la app antigua calcula en el navegador los choques por par, el sobrecupo, el tipo de profesor (`tipoProfesor`), «alumnos con clase» (`alumnosConClase`), las Génesis libres de la semana, el aviso de carreras distintas (`htmlCombinaciones`) y los candidatos para agregar (`pintarLateral`, R-ASG-02). La API de la 13b2 y la 13c entrega casi todo lo demás, pero no esto.

**Cambia:** solo se agrega. Ningún campo que ya existe cambia de nombre, de forma ni de valor, y la interfaz de `main` sigue funcionando sin tocarla. Toda consulta nueva lee `e.grilla` (la editada); la grilla importada solo da los nombres y las marcas de las salas, como en la app antigua (`salasInfo`).

**Fuera de esta entrega:** `frontend/` (lo usan la 16c4, la 16f2 y la 16e); cambios, guardar y exportar (13c, 13c2); el avance por réplica de la predicción (specs/interfaz-prediccion, pedido 2) y el nombre del escenario (P-16b3-1); ingreso y roles (13d).

## Datos e interfaces

### Unidades
Como «Unidades» de specs/escenario-consultas:

| Unidad | Campos nuevos |
|---|---|
| **Alumnos simulados: la interfaz divide por `replicas`** | `GET …/choques/pares`: `pares[].alumnos` y `pares[].bloques[].alumnos`. `GET …/alumnos-con-clase`: `total` y `porBloque[].alumnos` (el original divide por R; aquí no, como `/choques`) |
| **Ya dividido por R** | `POST …/agregar/simular`: `antes`, `despues`, `delta` |
| **No depende de R** | `deltaVentanas`, `deltaDesbalance` de `/agregar/simular`; horas de `/agregar/candidatos` |
| **Matrícula de la planilla (Est.), no simulada** | `catalogo.entradas[].est`; en `distribucion.sobrecupoPorClase`, `est` y `faltan` (los alumnos de más). `capacidad` son los cupos de la sala (fila 1 de la grilla). Ninguno se divide |

### Los quince puntos

| # | Pedido | Dónde | Forma |
|---|---|---|---|
| 1 | Todos los choques por par (16c2, pedido 1) | **`GET …/choques/pares`** (ruta nueva) | `{replicas, pares: [{a, b, alumnos, servicio, bloques: [{idBloque, bloque, alumnos}]}]}`. Todos los pares, también los de dos cursos de servicio (`servicio: true`), que `choquesTop` omite. `a < b` (UTF-16); `alumnos` es el mayor de sus bloques; el orden es el de `choquesTop` (más alumnos, más bloques, `a`, `b`). Sin los de servicio, los 10 primeros son `choquesTop` multiplicado por R. 409 sin una fotografía al día |
| 2 | Qué clases tienen sobrecupo (16c2, pedido 2; 16f, pedido 3) | `GET …/diagnosticos` → `distribucion.sobrecupoPorClase` | `[{paralelo, bloque, fila, columna, est, capacidad, faltan}]` en el orden de `catalogo.entradas` (`fila` y `columna` desde 0). Su suma de `faltan` es `sobrecupo.alumnos`, que no cambia |
| 3 | `est` de cada clase (16c2, pedido 3) | `catalogo.entradas[].est` | Número, o `null` si la celda Est. no es un número positivo (`estudiantes_de_celda`). En una réplica, el Est. de su propia celda |
| 4 | Qué salas son réplica (16c2, pedido 4) | `salas[].replicaDe` | La `columna` (desde 1, como `salas`) de la sala real; `null` si no es réplica |
| 5 | Si hay datos para cada control (16c2, pedido 5; 16f, pedido 4) | `GET …/diagnosticos` → `hayDatos` | `{disponibilidad, horasMallas, capacidades, semestres, carreras, listaSemestre, paralelosCursos}`, booleanos. Ver «Qué dato usa cada control» |
| 6 | `salas[].genesis` (16c, pedido 1) | `salas[].genesis` | La marca «GENESIS» en la fila 1 de la grilla importada (sin distinguir mayúsculas, como `pfSalas_`) |
| 7 | Tipo de cada profesor (16c, pedido 2) | `profesores[].tipo` | `"PLANTA"`, `"AGREGADO"` o `""` (`tipoProfesor`): primero el TIPO de DIRECTORIO; si no, la columna de disponibilidad donde está su sigla |
| 8 | Bloques donde un profesor no puede (16c, pedido 3) | `profesores[].noPuede` | Ids de bloque (0–34) de la grilla donde `pfPuedeEnBloque_` da falso; `[]` sin columnas de disponibilidad (`hayDatos.disponibilidad` lo dice) o para quien no tiene sigla (se toma como disponible) |
| 9 | Análisis sin destinos (16c, pedido 4) | `POST …/analisis` `{destinos?: bool = true}` | Con `false`, `analisis.sugerencias` es `null` y todo lo demás es igual |
| 10 | Valores por defecto de la predicción (16h, pedido 1) | `GET …/prediccion` → `parametrosPorDefecto` | Los parámetros editables por defecto, con o sin predicción. Desde el 2026-12-18 viene también en `POST …/prediccion` (revisión de planificación de la 16c4): la pantalla lee las dos respuestas igual |
| 11 | Asignaturas sin carrera en común (16f, pedido 1) | `GET …/diagnosticos/combinaciones` → `combinaciones.sinCarreraComun` | `true` si las asignaturas conocidas con carrera no comparten ninguna. Las que no tienen carrera no cuentan; si ninguna tiene, `false` (la app antigua no avisa) |
| 12 | Salas Génesis libres de cada bloque | **`GET …/genesis-libres`** (ruta nueva) | `{bloques: [{bloque, salas}]}`: cada bloque de la grilla, con sus salas Génesis libres en la forma de `GET …/salas-libres` |
| 13 | Alumnos de unas asignaturas que ya tienen clase en cada bloque | **`GET …/alumnos-con-clase?asignaturas=…`** (ruta nueva, `asignaturas` repetible) | `{replicas, total, porBloque: [{bloque, alumnos}], sinParalelos}`. `total`: alumnos simulados que llevan alguna de las asignaturas; `porBloque`: de ellos, cuántos tienen alguna clase en el bloque (solo los bloques con alguno). Una asignatura sin paralelos no suma y va a `sinParalelos`. 409 sin una fotografía al día |
| 14 | Candidatos de R-ASG-02 (16e) | **`GET …/agregar/candidatos`** (ruta nueva) | `{sinHorario, faltanHoras, prestacionSinHorario}`, cada uno `[{paralelo, texto, asignatura, faltan: {TIPO: horas}, totalFaltante, mallas}]`. `mallas`: `"ausente"` (MALLAS no tiene sus horas), `"cero"` (le asigna 0) o `"presente"`. Funciona sin predicción |
| 15 | Verificación previa de agregar (16e) | **`POST …/agregar/simular`** (ruta nueva) `{paralelo, actividad, destino, salaDestino?}` | `{paralelo, actividad, existente, antes, despues, delta, deltaVentanas, deltaDesbalance, salaDestino, segundos}`. Valida como el cambio `agregar` de la 13c; sin `salaDestino`, la primera de `salas-libres`. No guarda |

Todas las respuestas traen `escenarioId` y `version`. Ninguna sube la versión ni usa el candado.

Ejemplo (planilla A de `fixtures/importacion-a`, con predicción): `GET …/agregar/candidatos` da `sinHorario[0] = {"paralelo": "BBB2002-02", "texto": "BBB2002-2", "asignatura": "BBB2002", "faltan": {"CATEDRA": 4, "LABORATORIO": 2}, "totalFaltante": 6, "mallas": "presente"}`, y `salas` da `IBC 2-B` con `replicaDe: 4` (la réplica de `IBC 2-C`).

### Qué dato usa cada control (`hayDatos`)

| Campo | Qué falta si es `false` | Controles que dan 0 o `[]` por eso |
|---|---|---|
| `disponibilidad` | Las columnas «Disponibilidad» y «Disponibilidad Agregados» | `profesores` (no disponibles), `profesores[].noPuede` |
| `horasMallas` | Horas en MALLAS | `horas`, candidatos `faltanHoras` |
| `capacidades` | Capacidad de alguna sala en la fila 1 | `salasPropias`, `distribucion` (sugerencias y sobrecupo) |
| `semestres` y `carreras` | Semestre o carreras de las asignaturas | `malla` |
| `listaSemestre` | La hoja de asignaturas del semestre | `filtro` (`null`) |
| `paralelosCursos` | CursosYProfes | `paralelosSinClases`, candidatos `sinHorario` |

### Errores
Los de specs/escenario-consultas: `sin_fotografia` y `fotografia_desactualizada` (409) en `choques/pares`, `alumnos-con-clase` y `agregar/simular`; en `agregar/simular`, los códigos de `validar_agregar` (`paralelo_invalido`, `paralelo_excluido`, `movimiento_invalido`, `sala_no_disponible`) y `sin_sala_libre` si no se indica sala y el bloque no tiene ninguna libre. Un bloque fuera de 0…34 da el 422 de FastAPI, y también una actividad que no sea `CATEDRA`, `AYUDANTIA`, `TALLER` o `LABORATORIO`, escrita así: es el mismo tipo del cambio `agregar` (revisión, H1).

### Módulos
- `backend/motor/diagnosticos/pares.py` (nuevo): `choques_por_par`.
- `backend/motor/diagnosticos/consultas.py` (nuevo): `clases_con_sobrecupo`, `hay_capacidades`, `siglas_por_tipo`, `directorio_por_nombre`, `tipo_profesor`, `alumnos_con_clase`, `sin_carrera_comun`, `candidatos_agregar`.
- `backend/motor/diagnosticos/analisis.py`: `armar_analisis` recibe `destinos` (solo por palabra clave, `True` por defecto: el comportamiento portado no cambia y su paridad tampoco).
- `backend/app/escenarios/`: `vistas.py` (3, 4, 6, 7, 8), `diagnosticos.py` (2, 5, 11), `consultas.py` (1, 9, 12, 13), `agregar.py` (nuevo: 14, 15), `rutas_consultas.py` y `rutas.py` (10).
- `tools/paridad/cargar-cliente.js`: opción `{consultas: true}` (fixture `legacy_consultas`), que carga además `siglasPorTipo`, `tipoProfesor` y `alumnosConClase`. Los contextos anteriores no cambian.

Producen la API; consumen la 16c4 (1 a 9), la 16f2 (11 a 13) y la 16e (14 y 15). La 16h usa el 10.

## Funciones antiguas que cubre

| Función | Destino | Estado al cerrar |
|---|---|---|
| `siglasPorTipo` | `motor/diagnosticos/consultas.py › siglas_por_tipo` | con paridad (en vivo con Node, 3 grillas inventadas) |
| `tipoProfesor` | `motor/diagnosticos/consultas.py › tipo_profesor` | con paridad (en vivo con Node, 3 grillas inventadas con DIRECTORIO) |
| `alumnosConClase` | `motor/diagnosticos/consultas.py › alumnos_con_clase` | con paridad (en vivo con Node, 3 grillas, 4 selecciones; sin caché ni división por R) |
| `htmlCombinaciones` (el aviso de carreras) | `motor/diagnosticos/consultas.py › sin_carrera_comun` | probada (la fila sigue siendo de la 16f: solo el aviso pasa al motor) |

`directorio` ya estaba portada (en `exportar/tablas.py`); `directorio_por_nombre` es la misma cuenta, separada para no depender del módulo de exportar.

## Reglas y decisiones abiertas

### Obligatorias
- Solo se agrega: ningún campo existente cambia. `test_consultas.py › test_los_campos_anteriores_no_cambian` lo comprueba también con los campos de esta sesión.
- El cálculo es del motor; la API lo traduce.
- Ningún dato de alumnos sale por la API: solo conteos.

### Propuestas [PROP]
- **`choques/pares` es una ruta aparte** y no una opción de `POST …/choques`: la lista es del horario entero, no de una selección de clases, y no cambia lo que hace `POST …/choques`.
- **Un paralelo repetido en un alumno** cuenta una vez por cada copia en `choques/pares`, como `pfChoquesPrincipales_`: así los 10 primeros coinciden con `choquesTop`.
- **`alumnos-con-clase` en alumnos simulados**: el original divide por R; aquí la interfaz divide, como en `/choques`.
- **Candidatos sin el filtro de carreras** (`deLasCarreras`): la interfaz ya lo tiene (16c) y lo aplica.
- **`noPuede` solo con los bloques de la grilla**: un bloque que no está en la grilla no es «no puede».
- **`agregar/simular` exige la fotografía al día** como `/simular`; los candidatos no la necesitan.

### Tiempos
Medido el 2026-12-17 en el contenedor de la sesión:

| Caso | `GET …/choques/pares` | `POST …/analisis` con destinos | sin destinos |
|---|---|---|---|
| Escenario B, 200 réplicas (1 800 alumnos simulados, 3 pares) | 0,006 s | 0,56 s | 0,07 s |
| Planilla A, 200 réplicas (600 alumnos simulados) | 0,005 s | 0,016 s | 0,017 s |
| Inventado: 25 740 alumnos simulados con 5 paralelos al azar, 86 paralelos (293 pares; solo el motor) | 0,06 s (y 41 KiB de JSON) | — | — |

La lista completa no pasa de 1 s: no se recorta.

### Preguntas para el equipo
1. La estimación por bloque de agregar (R-ASG-03, `estimarAgregar`, ya portada en `cambios.estimar_agregar`) tampoco tiene ruta, y la 16e la necesitará para pintar la semana antes de pinchar un bloque. ¿Se agrega en la 13e2 o en la misma 16e? No estaba en los quince puntos.
2. ¿`choques/pares` debería poder limitarse a una selección de clases, como `POST …/choques`? Hoy es el horario entero.
3. `tipoProfesor` lee el TIPO de DIRECTORIO por expresión regular, sin distinguir mayúsculas: «agregado» en minúsculas no es AGREGADO y cae a la columna de disponibilidad (comportamiento observado, se conserva). ¿Se corrige en una RC? **Revisión (2026-12-17): no hace falta.** El caso no llega a la función: la importación deja el TIPO en mayúsculas (`leer_directorio`), igual que `pfLeerDirectorio_` en la app antigua, y con «agregado» en DIRECTORIO la API responde `AGREGADO` (ver «Revisión», O1).

Para Ignacio no hay preguntas nuevas.

## Criterios de aceptación
1. Dado el escenario B con predicción, cuando se pide `GET …/choques/pares`, entonces los pares que no son de servicio empiezan con los de `choquesTop`; y si dos cursos de servicio chocan, el par aparece con `servicio: true` y no está en `choquesTop`.
2. Dado B con dos clases sobre la capacidad (S1 con 41 y S3 con 26), cuando se piden los diagnósticos, entonces `sobrecupoPorClase` las lista con `faltan` 1 y 6, y `sobrecupo` sigue siendo `{clases: 2, alumnos: 7}`.
3. Dada una grilla sin columnas de disponibilidad ni capacidades, cuando se piden los diagnósticos, entonces `hayDatos.disponibilidad` y `hayDatos.capacidades` son falsos y `noPuede` es `[]` para todos.
4. Dada la planilla A, cuando se pide el escenario, entonces `IBC 2-B` tiene `replicaDe: 4` y los profesores tienen su tipo (B, AGREGADO; los demás, PLANTA).
5. Dado B, cuando se analiza `CCC3003-01` con `destinos: false`, entonces `sugerencias` es `null` y lo demás es idéntico al análisis completo.
6. Dado B, cuando se simula agregar una ayudantía de `DDD4004-1` en Mi 13-14, S1, y después se aplica el cambio `agregar`, entonces el `despues` de la simulación es el resumen de la fotografía que queda.
7. Dado un escenario sin predicción, cuando se piden los pares, alumnos con clase o la simulación de agregar, entonces responden 409 `sin_fotografia`; los candidatos y las Génesis libres responden igual.

## Verificación de punta a punta
- `cd backend && pytest`: `tests/test_consultas_interfaz.py` (los quince puntos por HTTP, con el escenario B y la planilla A) y `tests/test_consultas_interfaz_motor.py` (funciones nuevas y paridad en vivo con `PF_App.html`).
- `git diff --exit-code -- tools/paridad/esperados` tras `node tools/paridad/generar-esperados.js`: sin cambios.
- La interfaz de `main` contra esta API: `npm test -- --watch=false` sin cambios y el sitio completo (`app.sitio`) con la planilla A importada, en un navegador, sin errores en la consola.

## Entrega
- `pytest`: 1 729 pruebas pasan (1 omitida: la copia real, solo en local), con las 46 nuevas de esta sesión. Tras la revisión: 1 736 pasan y 1 se salta (la copia real).
- `run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112 cifras. Esperados regenerados sin cambios.
- Pruebas de la interfaz y su verificación contra la API: ver la entrada de progreso.
- Revisión independiente: hecha el 2026-12-17 (ver «Revisión»).

## Revisión

Hecha el 2026-12-17 en otro chat (`docs/progreso/2026-12-17-13e-revision.md`). Miró solo el cambio, los originales (`siglasPorTipo`, `tipoProfesor`, `alumnosConClase`, `htmlCombinaciones`, `pintarLateral`, `pfLeerDirectorio_` y `pfChoquesPrincipales_`) y el criterio de cierre de la ficha. No encontró nada grave.

**Corregido**
- **H1 (leve). `agregar/simular` aceptaba una actividad que el cambio `agregar` rechaza.** El pedido recibía la actividad como texto libre y `validar_agregar` la pasa a mayúsculas: «ayudantia» se simulaba (200) y el mismo pedido en `POST …/cambios` daba 422. Ahora los dos usan el mismo tipo (`Actividad`, que pasó de `rutas_ediciones.py` a `rutas_consultas.py`): lo que se simula se puede aplicar tal cual. Una actividad desconocida ya no da `movimiento_invalido` sino el 422 de FastAPI, como en `/cambios`. Prueba: `test_revision_simular_agregar_acepta_lo_mismo_que_el_cambio`, que falla sin el arreglo.

**Comprobado, sin cambios**
- **Ningún campo anterior cambió.** La misma secuencia de 133 pedidos (escenario B y planilla A; sin predicción, con ella, tras mover, tras agregar y tras deshacer; las rutas de la 13b, la 13b2 y la 13c) contra el código de `main` y el de la rama: los mismos estados HTTP y los mismos valores, con las claves en el mismo orden. Lo único distinto son las nueve claves nuevas de «Los quince puntos». La interfaz de `main`: `npm test -- --watch=false`, 301 pasan; compilada y servida con esta API (`app.sitio`), recorrida en Chromium con la planilla A (importar, predicción, horario, detalle de una clase, salas y Diagnósticos): 10 llamadas a la API, ninguna con error, y la consola sin errores.
- **Toda consulta nueva lee la grilla editada.** En el código, todas parten de `e.grilla`, `e.catalogo` y `e.recursos`, que salen de la grilla editada. `e.datos["horarios"]` solo se usa para `salas[].genesis` y `hayDatos.capacidades`: la fila 1 de la grilla importada, de donde los diagnósticos ya leían las salas (`info_salas`) y que ningún cambio edita. La sesión lo probó en `genesis-libres`; la revisión lo probó por HTTP en `est`, `sobrecupoPorClase`, `noPuede`, `choques/pares`, `alumnos-con-clase`, `agregar/candidatos` y `agregar/simular`, tras mover, cambiar de sala, agregar una disponibilidad y agregar una clase (dos pruebas nuevas).
- **Cada cifra nueva dice su unidad, y la unidad es la que dice.** Las pruebas de la sesión usan una réplica, y con R = 1 un alumno simulado y uno ya dividido son el mismo número. Con R = 4 y R = 5: `choques/pares` dividido por R es `choquesTop` par por par; `alumnos-con-clase` da 4 × R para una asignatura que piden 4 alumnos; el `antes` de `agregar/simular` es el resumen de la fotografía (ya dividido), y `est` no cambia. Prueba nueva con R = 4. En la tabla de unidades, `capacidad` estaba como matrícula: son los cupos de la sala; se aclaró.
- **Paridad:** `tools/paridad/esperados/`, `legacy/`, `fixtures/` y `frontend/` no cambian en la rama, y los esperados se regeneran sin diferencias. `run-tests-pf.js` y `comparar-handoff.js` (112 cifras) pasan. `armar_analisis` sin `destinos` es el original. Las tres funciones portadas calzan con su original, leídas línea por línea; `genesis-libres` es la misma cuenta que la app antigua hace en la semana (`pfSalasLibres_` filtrado por Génesis).
- **Tiempos**, por HTTP con el escenario B a 200 réplicas: `choques/pares` 0,009 s, `analisis` 0,70 s y 0,05 s sin destinos, `agregar/simular` 0,66 s. Coinciden con los de la sesión.

**Observaciones, sin corrección**
- O1. La pregunta 3 no aplica (está anotado en la pregunta): el TIPO de DIRECTORIO llega siempre en mayúsculas. Prueba: `test_revision_el_tipo_de_directorio_llega_en_mayusculas`.
- O2. Las horas de `agregar/candidatos` salen en JSON como `4.0` y no `4`, igual que las del diagnóstico `horas`: para la interfaz es el mismo número.
- O3. La entrada de progreso de la sesión (`docs/progreso/2026-12-17-13e.md`) tenía «<tu nombre>» donde va quien la hizo. A pedido de Felipe Aguilera, la revisión puso su nombre en esa primera línea; el resto de la entrada no cambia.

