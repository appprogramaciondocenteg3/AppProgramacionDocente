# Ajustes de pantalla con los pedidos cortos

## Encargo
- Funcionalidad y responsable: que las pantallas usen lo que entregó la 13h y cerrar lo menor anotado en las revisiones. Sofía, con Claude Code.
- Sesión: 16j (`docs/sesiones/16j.md`), interfaz.
- Usuario, situación y decisión: quien arma el horario agrega una clase (modo Asignar) y necesita saber, antes de elegir el bloque, quién la dictaría y dónde no puede o ya hace clases; quien revisa la carga fija o quita las horas por bloque.
- Estado: borrador (2026-12-21).

## Comportamiento actual y cambio solicitado

Diseño de referencia: el modo Asignar del V4 (`docs/mockup/index.html`, `detalleModo` con `asignar`). Código antiguo: `PF_App.html › pintarGrilla` (modo asignar, :1549) y `pintarDetalleAsig` (:2640).

### Con lo de la 13h (specs/pedidos-pantallas, «Los seis pedidos»)

1. **Agregar: el profesor de la clase.** Hoy el panel no lo dice (pedido 1 de specs/interfaz-agregar). Ahora, bajo «Falta según MALLAS», una línea como la app antigua: «Profesor de la cátedra: ANA PEREZ · en la semana: 3 bloques donde no puede (rayados), 2 donde ya hace clases». Ayudantía: «Ayudantía: no se revisa la disponibilidad del profesor.» Sin profesor: «Sin profesor en CursosYProfes: no se revisa su disponibilidad.» Sale de `profesorDeLaClase[actividad]` de la estimación: cambiar el tipo no pide nada nuevo. Las cuentas son filas de la respuesta (bloques con un impedimento de ese código), no una cifra calculada.
2. **Agregar: los impedimentos por bloque.** Cada destino lleva los impedimentos de su bloque (`Destino.avisos`); la celda dice «⚠ Profesor no disponible» o «⚠ Profesor ya hace clases», la semana raya «no puede» los bloques con `no_disponible` (como `pintarGrilla`, `cls.push('no-puede')`), los sugeridos van primero sin avisos (como el V4: «Primero los que no tienen avisos…») y, con un bloque elegido, cada texto va en una caja ocre. **No bloquean** [PROP 1]: el cambio `agregar` no revisa al profesor (specs/movimientos-confirmados, pregunta 4) y la app antigua tampoco bloquea; el V4 bloquea el ocupado. Tampoco se ofrece «Acepto: … agregar a su disponibilidad», porque el cambio `agregar` no la modifica.
3. **Agregar: la diferencia de choques.** La fila «Choques» de la tabla muestra `deltaChoques` de `agregar/simular` (pedido 2).
4. **Agregar: las salas sin un pedido por bloque.** La estimación se pide con `estudiantes` = la matrícula del paralelo y trae `salasLibres` de cada bloque: se quitan los hasta 35 pedidos a `salas-libres`, «Leer las salas de nuevo» y su falla. Un bloque que no está en la grilla de la planilla no viene en `salasLibres` y no es destino (antes salía bloqueado con el 422 de `salas-libres`).
5. **Horas por bloque: el error es el de la API.** `leerHoras` deja de revisar: lo que se lee como número (coma o punto) se envía como número y el resto se envía tal como se escribió; el mensaje es el `mensaje` del 422 (pedido 4). [PROP 3] de interfaz-profesores deja de valer.
6. **Horas por bloque: quitar el valor.** Con el valor fijado, «Quitar» envía `quitarHorasPorBloque: true` (pedido 5); la carga vuelve a bloques y el aviso de que falta.
7. **Marcar planta y agregados con todos.** La lista de profesores toma el tipo de `profesores[]` y, para quien no tiene sigla, de `profesoresSinSigla` (pedido 6), cruzando por nombre comparable: «Marcar planta (n)» cuenta también a quien no tiene sigla, y su etiqueta sale (P1 de la revisión de planificación de interfaz-profesores).

### Menores de las revisiones

8. **Pantalla Profesores, P2:** si las horas se guardaron y falla la relectura de la carga, dice «Las horas por bloque se guardaron, pero no se pudo leer la carga de nuevo.» con «Reintentar», no «no se pudieron guardar».
9. **Pantalla Profesores, P5:** al pulsar «Cargar de nuevo» o «Reintentar», que desaparecen, el foco pasa al título de la página.
10. **Profesor por actividad, P4:** mientras se relee `…/profesores` tras corregir o deshacer (se ve la lista anterior), «Corregir» queda con `aria-disabled` y dice por qué («Leyendo quién dicta cada actividad…»).
11. **Diagnósticos, O1:** el enlace de una clase con sobrecupo lleva también la sala (`&columna=<índice desde 0>`); el horario elige la clase del paralelo en ese bloque y esa columna y, si ya no está, la del bloque, y si no, la primera.
12. **Diagnósticos, O2:** un 409 (`sin_fotografia`, `fotografia_desactualizada`) de `/malla` o de `alumnos-con-clase` marca la predicción como vencida y queda así para esa versión del escenario, aunque los choques de la misma versión digan que está al día.
13. **«Ver al profesor»:** en el detalle de la clase, bajo los datos, cada profesor de la clase lleva «Ver a NOMBRE en la semana» (fuera de la lista `<dl>`, para no cambiar el texto de sus `<dd>`): lo marca y abre la pestaña Profesores de la lista (y la lista plegada, bajo 1280 px). Origen: `PF_App.html › verProfesor`. `ListaLateral.pestana` pasa a `model()`.
14. **Dos planillas inventadas:** `fixtures/ajustes-genesis/` (dos salas con la marca GENESIS: «Génesis» en la lista de salas y en las salas libres) y `fixtures/ajustes-invertir/` (EEE5005-01 con «CARLA ROJAS, EVA LUNA» en su cátedra y su taller: el detalle ofrece «Invertir cátedra ↔ taller»), cada una con `generar.py` y README.

Fuera de alcance: `backend/`, exportar (16g), el ingreso.

## Datos e interfaces
- `EstimacionAgregar` suma `salasLibres: {bloque, salas: SalaLibre[]}[]` y `profesorDeLaClase: Record<actividad, {profesores: string[], conflictos: {bloque, conflictos: Conflicto[]}[]}>`; `Conflicto` suma `tipo?` y `paralelos?`. `SimulacionAgregar` suma `deltaChoques`. La guarda exige `salasLibres` (se usa para los destinos).
- `Escenario.profesoresSinSigla?: {nombre, tipo}[]` (opcional en el tipo: las respuestas de prueba anteriores a la 13h no lo traen).
- `EscenarioService.estimacionAgregar(id, paralelo, estudiantes)`, `fijarHorasPorBloque(id, version, horas: number | string)`, `quitarHorasPorBloque(id, version)`.
- `app-enlace-clase` suma `columna`; `HorarioPage` lee `?columna=`.

## Funciones antiguas que cubre
`PF_App.html › profesoresAsig`, `conflictosProfesorAsig` (las calcula la API), `pintarDetalleAsig` (línea del profesor), `verProfesor`. Sin filas nuevas de `INVENTARIO.md` que cambien de estado: son de interfaz.

## Reglas y decisiones abiertas
- [PROP 1] Los impedimentos del profesor al agregar son avisos, no bloqueos (ver punto 2). Para el equipo: ¿se bloquea el «ya hace clases», como el V4?
- [PROP 2] «Ver en la semana» suma al profesor a los marcados (no desmarca a los demás), como `verProfesor`.
- [PROP 3] Con `?columna=`, si la clase ya no está en esa sala se abre la del bloque, sin aviso.

## Criterios de aceptación
1. Dada la estimación con `profesorDeLaClase.CATEDRA` con un `no_disponible` en el bloque 17 y un `ocupado` en el 0, cuando se entra al modo con cátedra, entonces el panel nombra al profesor y cuenta 1 y 1, el bloque 17 sale rayado y con «⚠ Profesor no disponible», y el 0 con «⚠ Profesor ya hace clases»; los dos se pueden elegir.
2. Dado el mismo paralelo, cuando se cambia a ayudantía, entonces no hay avisos ni rayado y no sale otro pedido de estimación.
3. Dada una simulación con `deltaChoques: -1,5`, entonces la fila «Choques» muestra «−1,5».
4. Al entrar al modo sale un solo `GET …/agregar/estimacion` con `estudiantes` y ningún `salas-libres`.
5. Dado «abc» en las horas, cuando se guarda, entonces se envía `"abc"` y se muestra el `mensaje` del 422. Con «1,5» se envía `1.5`. «Quitar» envía `quitarHorasPorBloque: true`.
6. Dado un profesor sin sigla con tipo PLANTA en `profesoresSinSigla`, entonces «Marcar planta» lo cuenta y lo marca.
7. Los puntos 8 a 13, cada uno con su prueba.

## Verificación de punta a punta
Con el servidor real y `fixtures/importacion-a` (R = 20), generar la predicción; asignar `AAA1001-02` (cátedra de ANA PEREZ): ver el profesor, el rayado y los avisos; cambiar a ayudantía; agregar en un bloque con aviso y deshacer. En Profesores: fijar «abc» (mensaje de la API), «1,5», y quitar. «Ver en la semana» desde el detalle. Diagnósticos: el enlace de sobrecupo. Con `fixtures/ajustes-genesis`: Génesis en las salas libres; con `fixtures/ajustes-invertir`: «Invertir cátedra ↔ taller» y deshacer. Capturas a 1440×900, 1366×768 y 390 px junto al V4.

## Entrega
Hecha el 2026-12-21 (Sesión 16j, Sofía). Solo `frontend/` y dos planillas nuevas en `fixtures/`; `backend/` no cambia.

**Verificado:**
- `npm test -- --watch=false`: 22 archivos, 463 pruebas en verde. `npm run build` sin advertencias. Prettier sin cambios.
- De punta a punta, con el servidor real (FastAPI) y Chromium, sin errores en la consola (salvo el 422 esperado de «abc»):
  - **Asignar** (`fixtures/importacion-a`, AAA1001-02) a 1440×900, 1366×768 y 390 px: «Profesor de la cátedra: ANA PEREZ · en la semana: 1 bloque donde no puede (rayados), 1 donde ya hace clases»; Mi 7 - 8 rayado con «⚠ Profesor no disponible»; Ayudantía dice que no se revisa y quita el rayado, sin pedir la estimación de nuevo; elegir Mi 7 - 8 muestra la caja ocre y la fila Choques con `deltaChoques`; «Agregar la clase» aplica («Alumnos con choque: 1 → 1 (0)») y «Deshacer» lo deshace. Una sola estimación (con `estudiantes=20`) y ningún pedido de salas libres por bloque.
  - **Profesores:** «abc» → «Pedido mal formado: horasPorBloque tiene que ser un número.» (el mensaje de la API); «1,5» → «Un bloque vale 1,5 horas», foco en «Cambiar»; «Quitar» → vuelve la caja ocre, foco en «Fijar las horas por bloque».
  - **Invertir** (`fixtures/ajustes-invertir`, EEE5005-01): «Aplicado: … (cátedra EVA LUNA, taller CARLA ROJAS)»; «Deshacer» vuelve a cátedra CARLA ROJAS, taller EVA LUNA.
  - **Corregir** y deshacer: mientras se relee la lista, «Corregir» queda con `aria-disabled` y se lee «Leyendo quién dicta cada actividad…».
  - **Ver al profesor:** «Ver a CARLA ROJAS en la semana» marca a CARLA ROJAS y abre la pestaña Profesores; la lista muestra Planta o Agregado de cada uno.
  - **Génesis** (`fixtures/ajustes-genesis`): en Mi 7 - 8 la sala «LAB 1 · sin capacidad en la planilla · Génesis».
  - **Diagnósticos (O1)** (`fixtures/diagnosticos-edicion`): el sobrecupo de AAA1001-02 enlaza a `…&clase=AAA1001-02&bloque=6&columna=3` y abre la clase en IBC 2-C (la sala de la columna 3).
  - Las guardas cambiadas se comprobaron con cada ruta real: `GET …/agregar/estimacion`, `POST …/agregar/simular`, `PATCH …/configuracion` (con número, con texto y con `quitarHorasPorBloque`).
- **Sin comprobar en el navegador** (solo con pruebas): P2 (se guardaron las horas y falló la relectura), O2 (409 de `/malla` o `alumnos-con-clase`) y un profesor de `profesoresSinSigla` en «Marcar planta»: el servidor real no los produce con estas planillas sin forzar una falla.

**Capturas** (`capturas/`, datos inventados): `<ancho>-asignar.png` (modo Asignar recién abierto) y `<ancho>-elegido.png` (destino con aviso elegido y verificado), a 1440, 1366 y 390 px.

**Diferencias con el V4 (modo Asignar):**
- La diferencia nula se escribe «0»; el V4 escribe «=».
- No está el grupo «Cómo se reasignan» del V4 (sigue la propuesta de specs/interfaz-agregar).
- El V4 dice «Falta 1 ayudantía de PROFESOR 8»; aquí la línea del profesor resume su semana (punto 1).
- El V4 bloquea el destino donde el profesor ya hace clases; aquí es un aviso [PROP 1].
- «1 donde ya hace clases» cuenta los bloques de `salasLibres` con conflicto `ocupado`; en la planilla A ese bloque (Lu 1 - 2) se ve «Bloqueado · No hay salas libres» (la API lo entrega sin salas) y el aviso no se ve ahí. Queda para el equipo si la cuenta debe omitir los bloques bloqueados.
