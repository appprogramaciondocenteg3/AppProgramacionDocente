# SPEC — consultas-mover: los datos que pidieron mover y agregar

## Encargo
- Funcionalidad y responsable: cuatro datos de solo lectura que pidieron la pantalla de mover (16d) y la 13e, y que todavía no tenían ruta. Equipo con Claude Code.
- Sesión: **13e2 · Consultas para mover y agregar** (`docs/sesiones/13e2.md`). Tipo: API (`backend/app/escenarios/`), con funciones puras nuevas en `backend/motor/`.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación mueve una clase y quiere ver cuántos alumnos con choque quedarían en cada destino (no solo la diferencia), qué otras clases comparten alumnos con la que mueve, y al verificar con «repartir», a cuántos alumnos les cambia el horario y cuánto cambian los choques. Al agregar una clase, quiere ver antes de pinchar qué bloques dejarían a sus alumnos con choque.
- Estado: acordada (plan aprobado el 2026-12-18). La forma de cada campo la decide este SPEC; las de los pedidos eran propuestas.
- Fecha y resultado de la revisión: 2026-12-18, revisión independiente en otro chat: sin hallazgos que frenen; se agrega una prueba (ver «Revisión»).

## Comportamiento actual y cambio solicitado

**App antigua [OBS]:** al elegir una clase para moverla, `elegirClase` (PF_App.html) cuenta, para cada otro paralelo, los alumnos que comparte con ella (`mov.comunes`), y `pintarGrilla` marca esas clases en rojo con «⚠ n» (÷ R). En el modo asignar, cada bloque sin verificar muestra `estimarAgregar` (R-ASG-03): cuántos inscritos del paralelo pasarían a tener choque. Las cifras de los destinos son la diferencia (`deltaAlumnosConChoque`), y la verificación completa (`simularDestino`) da antes, después y la diferencia.

**Antes de esta sesión:** `/sugerencias` daba solo la diferencia; ninguna ruta daba los alumnos en común ni la estimación de agregar; `/simular` con «repartir» daba `reubicados: null` y ninguna forma daba la diferencia de choques.

**Cambia:** solo se agrega. Ningún campo que ya existe cambia de nombre, de forma ni de valor: tampoco `reubicados`, que sigue en `null` con «repartir» (ver «Propuestas»). Toda consulta lee `e.grilla`, la editada.

**Fuera de esta entrega:** `frontend/` (lo usan la 16d2 y la 16e); aplicar un movimiento «solo a los afectados» (specs/interfaz-mover, pregunta 1).

## Datos e interfaces

### Unidades
Como «Unidades» de specs/escenario-consultas:

| Unidad | Campos nuevos |
|---|---|
| **Alumnos simulados: la interfaz divide por `replicas`** | `POST …/sugerencias`: `alumnosConChoqueAhora` y `sugerencias[].alumnosConChoqueDespues`. `GET …/alumnos-en-comun`: `comunes[].alumnos` |
| **Ya dividido por R: no se divide otra vez** | `POST …/simular`: `deltaChoques` y `cambianDeParalelo`. `GET …/agregar/estimacion`: `bloques[].alumnos` |

### Los cuatro puntos

| # | Pedido | Dónde | Forma |
|---|---|---|---|
| 1 | Cuántos alumnos con choque quedarían en cada destino, ya sumado (interfaz-mover, pedido 1) | `POST …/sugerencias` | `alumnosConChoqueAhora`: los alumnos simulados con algún choque hoy (`conCarga − histChoques[0]` del estado de la fotografía; ÷ R es el `alumnosConChoque` del resumen). En cada sugerencia, al final, `alumnosConChoqueDespues = alumnosConChoqueAhora + deltaAlumnosConChoque`. Es una estimación, con la forma «afectados» y la opción `reubicar` del pedido; un curso de servicio no tiene sugerencias, pero sí `alumnosConChoqueAhora` |
| 2 | Los alumnos en común de un paralelo con cada otro (interfaz-mover, pedido 3) | **`GET …/alumnos-en-comun?paralelo=X`** (ruta nueva) | `{replicas, paralelo, comunes: [{paralelo, alumnos}]}`: para cada otro paralelo, cuántos de sus alumnos simulados también toman `X` (con repetición, como el índice: un alumno que repite un paralelo cuenta dos veces, igual que `mov.comunes`). Solo los que tienen alguno, en el orden de `catalogo.paralelos`. 409 sin una fotografía al día |
| 3 | Cuántos cambian de paralelo con «repartir» y la diferencia de choques (interfaz-mover, pedido 4) | `POST …/simular` | `deltaChoques = despues.choques − antes.choques` en las dos formas. `cambianDeParalelo` con «repartir»: los alumnos cuya lista de paralelos cambia respecto de la fotografía vigente, ÷ R (la cuenta de `repartirDeNuevo`; ×R es el `reubicados` que guarda el Cambio de `mover` al aplicarlo); `null` con «afectados», que ya trae `reubicados` |
| 4 | La estimación por bloque al agregar (`estimarAgregar`; consultas-interfaz, pregunta 1) | **`GET …/agregar/estimacion?paralelo=X`** (ruta nueva) | `{replicas, paralelo, existente, bloques}`. `bloques`: `[{bloque, alumnos}]` con cada bloque de la grilla donde `X` no tiene clase, en orden; `alumnos` es `estimarAgregar` (cuántos inscritos pasarían a tener choque; los demás no cambian), ÷ R. `existente`: `X` tiene alguna clase (no réplica) en la grilla. `bloques` es `null` si no tiene clases o no tiene inscritos en la fotografía: la app antigua no estima y dice «pincha para simular». 409 sin una fotografía al día |

Todas las respuestas traen `escenarioId` y `version`. Ninguna sube la versión ni usa el candado. Los campos nuevos van **al final** de cada objeto.

Ejemplo (escenario B, R = 1): `POST …/sugerencias` con `{"paralelo": "CCC3003-01", "bloqueDesde": 1}` da `alumnosConChoqueAhora: 1` y la primera sugerencia, a «Ma 5 - 6», `deltaAlumnosConChoque: -1` y `alumnosConChoqueDespues: 0`. `GET …/alumnos-en-comun?paralelo=CCC3003-01` da `[{AAA1001-01, 1}, {BBB2002-01, 2}, {AAA1001-02, 1}]`. Mover `AAA1001-01` de Lu 1-2 a Lu 5-6 (sala 14) con «repartir» da `cambianDeParalelo: 4` y `reubicados: null`. `GET …/agregar/estimacion?paralelo=CCC3003-01` da `{"bloque": 0, "alumnos": 2}` primero (en Lu 1-2 están AAA1001-01 y BBB2002-01) y no trae los bloques 1 ni 28, donde ya tiene clase.

### Errores
Los de specs/escenario-consultas. `alumnos-en-comun`: `paralelo_desconocido` y `paralelo_excluido` (422), y `sin_fotografia` o `fotografia_desactualizada` (409). `agregar/estimacion`: `paralelo_excluido` (422) si el paralelo solo está en la grilla fuera de las listas, y los dos 409. Un paralelo desconocido no es un error en la estimación: da `existente: false` y `bloques: null`, como un candidato sin horario (`agregar/simular` lo rechaza si se intenta). Sin `paralelo`, el 422 de FastAPI. Un nombre de la planilla que el motor no reproduce («constructor»): `dato_no_admitido`.

### Módulos
- `backend/motor/movimientos/consultas.py` (nuevo): `alumnos_con_choque`, `con_quedarian`, `alumnos_en_comun`.
- `backend/motor/cambios/verificacion.py` (nuevo): `contar_cambian` (la regla de `repartir_de_nuevo`), `verificar_destino` (las cifras de `simular_destino(clases=…)` más `cambian` y `deltaChoques`, repartiendo una sola vez) y `estimar_por_bloque` (sobre `estimar_agregar`).
- `backend/app/escenarios/`: `consultas.py` (1, 2, 3), `agregar.py` (4), `rutas_consultas.py` (las dos rutas nuevas).
- Nada portado cambió: `simular_destino`, `repartir_de_nuevo`, `estimar_agregar` y `sugerencias_detalladas` siguen igual. `/simular` con «repartir» llama ahora a `verificar_destino`, que da exactamente lo mismo que `simular_destino` (`tests/test_consultas_mover_motor.py`).

Producen la API; consumen la 16d2 (1, 2 y 3) y la 16e (4).

## Funciones antiguas que cubre

| Función | Destino | Estado al cerrar |
|---|---|---|
| `elegirClase` (el cálculo de `mov.comunes`) | `motor/movimientos/consultas.py › alumnos_en_comun` | con paridad: en vivo con Node, el bucle tomado de PF_App.html sobre 3 grillas inventadas. La fila sigue siendo de la interfaz (portada (UI)) |
| `estimarAgregar` | ya portada (Sesión 11); ruta `GET …/agregar/estimacion` | sin cambio de estado (con paridad) |

## Reglas y decisiones abiertas

### Obligatorias
- Solo se agrega: ningún campo existente cambia. `test_simular_del_escenario_b` sigue exigiendo `reubicados: null` con «repartir»; `test_simular_conserva_los_campos_anteriores` suma solo los dos campos nuevos.
- El cálculo es del motor; la API lo traduce.
- Ningún dato de alumnos sale por la API: solo conteos.

### Propuestas [PROP]
1. **`cambianDeParalelo` y no `reubicados`.** La ficha pedía llenar `reubicados`, que hoy es `null` con «repartir». Pero ese `null` es parte de la forma acordada (specs/escenario-consultas) y una prueba de la 13b2 lo fija; el encargo dice que ningún campo cambia. La cifra va en un campo nuevo. Si el equipo prefiere `reubicados`, es cambiar una línea (pregunta 1).
2. **`alumnosConChoqueDespues` es una estimación**, de la misma forma y opción `reubicar` que el resto de la sugerencia («afectados»). Sin reubicar es exacto para esa forma (`/simular` «afectados» da lo mismo, probado); con «repartir» la cifra verificada puede ser otra.
3. **`alumnos-en-comun` es una ruta aparte** y no un campo de `/sugerencias`: sirve también para un curso de servicio (que no tiene sugerencias, pero en la app antigua sí marca sus clases) y cuesta milisegundos.
4. **La estimación trae todos los bloques de la grilla donde el paralelo no tiene clase,** también los que no tienen sala libre: la app antigua no pinta la estimación ahí («sin salas libres»), pero la cifra no depende de la sala. La interfaz decide qué mostrar.
5. **La estimación exige la fotografía al día** aunque el paralelo no tenga clases, como `alumnos-con-clase`.

### Tiempos
Medido el 2026-12-18 en el contenedor de la sesión. Por HTTP (el mejor de 3; `/sugerencias` y `/simular`, una vez), con la clase del primer par de choques:

| Caso | `/sugerencias` | `alumnos-en-comun` | `/simular` repartir | `/simular` afectados | `agregar/estimacion` |
|---|---|---|---|---|---|
| Escenario B, 200 réplicas (1 800 alumnos simulados) | 0,51 s | 0,005 s | 0,61 s | 0,08 s | 0,19 s |
| Planilla A (R = 20, 60 alumnos simulados) | 0,07 s | 0,004 s | 0,04 s | 0,02 s | 0,03 s |
| `diagnosticos-demo` (R = 20, 140 alumnos simulados) | 0,12 s | 0,006 s | 0,06 s | 0,02 s | 0,04 s |

Solo el motor, con una grilla inventada grande (`grilla_inventada`, 8 salas, 30 asignaturas, 69 paralelos; 2 600 alumnos × 10 réplicas = **26 000 alumnos simulados**), sobre el paralelo con más inscritos (2 600):

| Cálculo | Tiempo |
|---|---|
| `sugerencias_detalladas` (lo que ya hacía `/sugerencias`, 34 destinos, reubicando) | 4,67 s |
| Lo nuevo del punto 1 (`alumnos_con_choque` + `con_quedarian`) | < 0,001 s |
| `alumnos_en_comun` (66 paralelos con alguno) | 0,002 s |
| `simular_destino` (lo de antes) / `verificar_destino` (lo de ahora, con `cambian`) | 5,29 s / 5,32 s |
| `estimar_por_bloque` (34 bloques) | 0,90 s |

Lo nuevo no hace más lentas a `/sugerencias` ni a `/simular`: `cambian` sale de la misma fotografía que ya se calculaba. La estimación es una sola llamada para toda la semana.

### Preguntas para el equipo
1. ¿`cambianDeParalelo` debería ir en `reubicados` (que con «repartir» hoy es `null`)? Se dejó aparte para no cambiar un campo existente (propuesta 1). No frena.
2. La 16e, al pintar el modo asignar, necesita también las salas libres de cada bloque (la app antigua muestra «N salas · Génesis» junto a la estimación). Hoy son 35 pedidos a `salas-libres` o uno a `genesis-libres` (solo las Génesis). ¿Se agregan a `agregar/estimacion`? No frena: se puede pedir en la 16e.

Para Ignacio no hay preguntas nuevas.

## Criterios de aceptación
1. Dado el escenario B con predicción, cuando se piden las sugerencias de `CCC3003-01` desde Lu 3-4, entonces `alumnosConChoqueAhora` es 1 y cada destino trae `alumnosConChoqueDespues = 1 + deltaAlumnosConChoque` (a Ma 5-6, 0).
2. Dado B, cuando se piden los alumnos en común de `CCC3003-01`, entonces son AAA1001-01 (1), BBB2002-01 (2) y AAA1001-02 (1), en ese orden, y la relación es simétrica.
3. Dado B, cuando se simula mover `AAA1001-01` de Lu 1-2 a Lu 5-6 con «repartir» y después se aplica, entonces `cambianDeParalelo` es 4, `reubicados` sigue en `null`, el `despues` es el resumen de la fotografía que queda y el Cambio guarda `reubicados: 4`.
4. Dado B, cuando se pide la estimación de `CCC3003-01`, entonces Lu 1-2 da 2, no aparecen los bloques donde ya tiene clase, y en Mi 1-2 la estimación (1) es lo que da `agregar/simular` de una ayudantía ahí.
5. Dada la planilla A, cuando se pide la estimación de `BBB2002-02` (sin horario), entonces `existente` es falso y `bloques` es `null`; y un paralelo fuera de las listas da 422 `paralelo_excluido`.
6. Dado un escenario sin predicción, cuando se piden los alumnos en común o la estimación, entonces responden 409 `sin_fotografia`.

## Verificación de punta a punta
- `cd backend && pytest`: `tests/test_consultas_mover.py` (los cuatro puntos por HTTP, con el escenario B y la planilla A) y `tests/test_consultas_mover_motor.py` (funciones nuevas, paridad en vivo de `alumnos_en_comun` y equivalencias con lo portado).
- `git diff --exit-code -- tools/paridad/esperados` tras `node tools/paridad/generar-esperados.js`: sin cambios.
- La interfaz de `main` contra esta API: compilada y servida con `app.sitio`, con `diagnosticos-demo` importada y su predicción, recorrida en Chromium (horario, mover, verificar un destino) sin errores en la consola.

## Revisión
Revisión independiente (2026-12-18), en otro chat, desde la rama de la sesión (`944b740`). Miró solo el cambio (`git diff origin/main...`) y el criterio de cierre de la ficha; el original solo para `alumnos_en_comun` y `estimarAgregar`, que ya tienen su paridad.

- **Ningún campo existente cambió.** En `/sugerencias`, `con_quedarian` copia cada sugerencia (`dict(s, …)`) y agrega `alumnosConChoqueDespues` al final; `alumnosConChoqueAhora` va al final de la respuesta. En `/simular`, `reubicados` sigue en `null` con «repartir» y con su valor con «afectados»; `antes`, `despues`, `delta`, `deltaVentanas` y `deltaDesbalance` con «repartir» salen ahora de `verificar_destino`, que hace los mismos pasos que `simular_destino(clases=…)` (`simular_completo` es `simulacion_completa(…)["resumen"]`, y la misma `mover_juntas`): mismas cifras, y la prueba de la sesión lo compara. La única prueba anterior que cambió (`test_simular_conserva_los_campos_anteriores`) solo suma los dos campos nuevos al conjunto. La interfaz de `main` no compara claves exactas de estas respuestas ni la rama toca `frontend/`.
- **Toda consulta lee la grilla editada.** `catalogo`, `contexto` y `trabajo` del `Escenario` se arman desde `Escenario.grilla`, la editada; las cuatro consultas usan solo eso (`contexto_vigente`, `e.catalogo["bloquesPorParalelo"]`, `e.grilla`). Las pruebas de la sesión no consultaban después de editar: se agrega `test_revision_las_consultas_nuevas_leen_la_grilla_editada` (mueve `AAA1001-01` de Lu 1-2 a Lu 5-6 y comprueba que la estimación, las sugerencias, `/simular` y los alumnos en común ven el movimiento).
- **Cada cifra dice su unidad.** La tabla «Unidades» cubre los seis campos nuevos y coincide con el código: `alumnosConChoqueAhora`, `alumnosConChoqueDespues` y `comunes[].alumnos` en alumnos simulados; `deltaChoques` (diferencia de dos resúmenes ya divididos), `cambianDeParalelo` (`cambian / replicas_o_uno`) y `bloques[].alumnos` (`estimar_agregar` divide) ya divididos por R. Lo mismo en los docstrings, en «Para las siguientes» de la ficha y en `backend/CLAUDE.md`.
- **`tools/paridad/esperados/`:** la rama no toca ningún archivo de `tools/`, `legacy/` ni `frontend/`. Lo portado (`simular_destino`, `repartir_de_nuevo`, `estimar_agregar`, `sugerencias_detalladas`) no cambia; `contar_cambian` repite el bucle de `repartir_de_nuevo` en vez de llamarlo, para no tocar lo portado.
- **Observaciones, sin corregir (no frenan):** R1. `cambianDeParalelo` y `deltaChoques` salen como decimales en el JSON (`4.0`) por la división; para la interfaz es el mismo número. R2. Con R > 1, `cambianDeParalelo` no se redondea, igual que las demás cifras ya divididas del resumen.
- `pytest`: 1 796 pasan y 1 se salta (la copia real; 1 795 antes de la revisión). `tools/revisar_documentos.py`, sin nada por corregir.
- **Tiempos, medidos de nuevo** (2026-12-18, otro contenedor, Python 3.13; scripts propios fuera del repositorio). Confirman los de «Tiempos»: lo nuevo no hace más lentas a `/sugerencias` ni a `/simular`.
  - Solo el motor, `grilla_inventada(1, salas=8, asignaturas=30, alumnos=2600)` con cada alumno repetido 10 veces (**26 000 alumnos simulados**, 62 paralelos), sobre el paralelo con más inscritos (`ZPB1015-01`, 2 590): `sugerencias_detalladas` reubicando, 34 destinos, 4,01 s; punto 1 (`alumnos_con_choque` + `con_quedarian`), < 0,001 s; `alumnos_en_comun` (60 paralelos con alguno), 0,002 s; `simular_destino(clases=…)` 4,44 s y `verificar_destino` 4,39 s, con las mismas cifras (`cambian` 1 341); `estimar_por_bloque` (34 bloques), 0,87 s. Los rápidos, el mejor de 3; los lentos, una vez.
  - Por HTTP (`TestClient`), con la primera clase del primer par de `choques/pares`:

    | Caso | `/sugerencias` | `alumnos-en-comun` | `/simular` repartir | `/simular` afectados | `agregar/estimacion` |
    |---|---|---|---|---|---|
    | Escenario B, 200 réplicas | 0,44 s | 0,003 s | 0,54 s | 0,07 s | 0,17 s |
    | Planilla A (R = 20) | 0,06 s | 0,002 s | 0,02 s | 0,01 s | 0,02 s |
    | `diagnosticos-demo` (R = 20) | 0,07 s | 0,002 s | 0,05 s | 0,01 s | 0,04 s |
- **La interfaz de `main` contra esta API** (`fa54728`, compilada con `npm ci` y `npm run build`, servida con `app.sitio`), recorrida en Chromium con Playwright: importar `diagnosticos-demo`, generar la predicción, abrir `CCC3003-01` (Mi 7-8), mover (sugerencias), elegir Ma 5-6 y verificar, alternar «afectados» y «repartir», elegir la sala, aplicar (alumnos con choque 3 → 1, lo que dijo la verificación), deshacer, y las pantallas Predicción y Diagnósticos. Sin errores de la app en la consola. Las únicas respuestas con error son tres 422 de `salas-libres` en bloques que esa planilla no trae (Lu 3-4, 5-6 y 7-8), que la interfaz muestra como «Bloqueado»; esa ruta no cambia en esta rama y la sesión ya lo había anotado. Las rutas nuevas, sobre el mismo escenario después de deshacer, dan cifras coherentes: en `/sugerencias`, R = 20, `alumnosConChoqueAhora` 60 (÷ R = 3, el resumen) y a Ma 5-6 `alumnosConChoqueDespues` 20; `/simular` «repartir» a Ma 5-6, `delta` −2 y `deltaChoques` −2, `cambianDeParalelo` 0, `reubicados` `null`.

## Entrega
Ver la entrada de progreso del 2026-12-18 (Sesión 13e2).
