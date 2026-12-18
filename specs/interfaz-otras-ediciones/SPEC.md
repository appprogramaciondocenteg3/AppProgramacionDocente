# Otras ediciones de una clase

## Encargo
- Funcionalidad y responsable: las ediciones de una clase que no son moverla, desde su detalle en `/horario`. Samuel Astudillo, con Claude.
- Sesión: 16e (`docs/sesiones/16e.md`). Tipo: interfaz.
- Usuario, situación y decisión: la coordinación mira una clase en el detalle y quiere corregirla ahí mismo: cambiarla a otra sala libre del mismo bloque, cambiar su tipo, pedir o quitar la A3, invertir quién hace cátedra y quién taller, o eliminarla. Si se equivoca, deshace.
- Estado: hecho (2026-12-18). Lo marcado [PROP] es propuesta de esta sesión; [OBS], comportamiento observado en la app antigua.

## Comportamiento actual y cambio solicitado
- [OBS] En la app antigua (`PF_App.html › pintarDetalle`, l. 2733-2770), bajo «Mover», el detalle tiene una línea de sala («cambiar sala», «pedir sala A3» / «quitar A3» y el aviso «A3 ya pedida en este bloque por …»), una de tipo («Tipo: Cátedra · cambiar a ayudantía, taller, laboratorio») con «eliminar esta clase» y su confirmación en el mismo lugar («¿Eliminar esta clase? sí, eliminar / no»), y en la línea de profesores «invertir cátedra ↔ taller» cuando el paralelo tiene cátedra y taller con profesores distintos. «Cambiar sala» despliega las salas libres del bloque, cada una con capacidad y «Génesis», y la nota «Mismo bloque: no cambian los choques». HANDOFF §4.7 (R-EDI-01 a 05).
- [OBS] La web, desde la 16d, solo ofrecía «Mover esta clase».
- **Cambia:** bajo «Mover esta clase» hay una sección «Otras ediciones» con esas cinco ediciones; cada una se aplica con la versión que se ve, queda en «Deshacer (n)» y en Ctrl + Z, y el detalle dice «Aplicado: <texto>». Eliminar, como mover, cierra el detalle y lo dice arriba de la semana.
- **También:** lo común de aplicar un cambio sube a `escenario/` (pregunta 1 de specs/interfaz-diagnosticos-edicion; ver «Reglas») y se corrigen dos hallazgos de la revisión de la 16f3 en Diagnósticos.
- **Fuera:** `backend/`; agregar una clase (16e2); lo que agrega la 16d2 al modo mover; «Aplicar los n cambios»; corregir el profesor de una actividad (16i); guardar y exportar (16g).

## Datos e interfaces
Solo `frontend/`. Consume las rutas de la 13c (specs/escenario-edicion).

| Botón | Pedido | Datos |
|---|---|---|
| (al elegir la clase) | `GET …/ediciones?paralelo&bloque&columna` | `{version, salasMismoBloque: [{columna, nombre, capacidad, genesis, misma, cabe}], puedeInvertir}`; `columna` desde 1 |
| Una sala de «Cambiar de sala» | `{tipo: 'sala', paralelo, bloque, columna, salaDestino}` | `columna` de la clase (desde 0) y la de la sala (desde 1) |
| «Pedir la sala A3» / «Quitar la A3» | `{tipo: 'a3', paralelo, bloque, columna}` | la API alterna según la celda |
| «Cátedra · cambiar a» un tipo | `{tipo: 'actividad', paralelo, bloque, columna, actividad}` | `CATEDRA`, `AYUDANTIA`, `TALLER` o `LABORATORIO` |
| «Invertir cátedra ↔ taller» | `{tipo: 'profesores', paralelo}` | solo si `puedeInvertir` |
| «Eliminar esta clase» → «Sí, eliminar» | `{tipo: 'eliminar', paralelo, bloque, columna}` | reparte a todos: exige la fotografía al día |

Todos van en `POST …/cambios {version, cambio}`; un campo de más da 422, por eso los pedidos mandan solo esos campos (`EdicionesService › deClase`). Ejemplo (`fixtures/importacion-a`, con la predicción): cambiar `BBB2002-01` de LAB 1 a IBC 2-C en Lu 7 - 8 responde la versión siguiente con el pendiente «BBB2002-01: Lu 7 - 8, sala LAB 1 → IBC 2-C».

| Pieza | Archivo |
|---|---|
| Lo común de aplicar un cambio | `escenario/utils/cambio.ts`: `leerCambio` (bien, conflicto `version` o `incierto`, falla), `enviarCambio` (manda y descarta la respuesta si ya se ve otro escenario), `textoPendiente` |
| Los pedidos nuevos | `escenario/services/ediciones.service.ts`: `cambiarActividad`, `alternarA3`, `eliminar`, `invertirProfesores` (`cambiarSala` es de la 16f3); `EscenarioService.opcionesEdicion` |
| Tipos | `escenario/interfaces/escenario.ts`: `OpcionesEdicion`, `SalaMismoBloque`; `Edicion.pendientes[].descripcion` |
| Las opciones de la clase elegida | `horario/services/panel.service.ts › opciones` (una vez por versión y clase; otra versión cuenta en `cambiado`) |
| Aplicar y conservar la clase elegida | `horario/services/cambios.service.ts › editar` (acciones `editar` y `eliminar`) |
| La sección | `horario/components/editar-clase/` (`app-editar-clase`), proyectada con `<ng-content />` en `app-detalle-clase` |
| Diagnósticos | `diagnosticos-page.ts › editar` usa `enviarCambio`; `barra-edicion` recibe `listaVieja`; nombres accesibles en `salas` y `fuera` |

Unidades: nada nuevo que dividir. La capacidad de las salas es en cupos.

## Funciones antiguas que cubre
En la interfaz: `alternarA3`, `cambiarSala`, `cambiarTipo`, `eliminarClase`, `invertirProfesores` y `abrirCambioSala`. Su lógica ya estaba en el motor con paridad (Sesión 11b) y en la API (13c).

## Reglas y decisiones abiertas

### Obligatorias
- **A11 y R-GUA-01:** cada cambio va con la `version` que se ve y queda en «Deshacer». Un 409 `version_desactualizada` no pisa nada: el aviso fijo «El horario o su predicción cambiaron…» con «Cargar de nuevo», como al mover. Si se pierde la respuesta, se dice y no se deja repetir.
- **Sin cálculo (A12):** qué salas están libres, si cabe, si se puede invertir y si la edición vale lo dice la API. Un 422 se muestra con su `mensaje`. La única lectura local es el aviso de A3 (filtrar las entradas del bloque que piden A3), que solo muestra lo que ya llegó.
- **R-EDI-03:** eliminar pide confirmación. Como reparte a todos, muestra la espera («Eliminando la clase y repartiendo de nuevo a los alumnos. Puede tardar varios segundos.»).
- **R-EDI-04:** si otra clase del bloque ya pide la A3, se dice quién, sin bloquear.
- **R-EDI-05:** «Invertir» solo aparece si `puedeInvertir`.
- Los cambios exigen la fotografía (`409 sin_fotografia`): sin predicción, los botones no envían (`aria-disabled`) y se dice «Para editar una clase hace falta la predicción.». Textos importados, solo con interpolación.
- **Lo común sube a `escenario/`** (propuesta de la planificación, PREGUNTAS «SPEC interfaz-diagnosticos-edicion 1»; el equipo no decidió otra cosa): `CambiosService` y Diagnósticos usan `enviarCambio`; se quitó la excepción de `frontend/CLAUDE.md`.

### Propuestas de la sesión [PROP]
1. **Un componente aparte, proyectado.** `app-editar-clase` va dentro de `app-detalle-clase` con `<ng-content />`, para que sus `output` lleguen a la página sin pasar por el detalle y sin hacer crecer `detalle-clase.css`.
2. **Confirmación en el mismo lugar, no un diálogo,** como la app antigua: «¿Eliminar la cátedra de X en <bloque>? Sus alumnos se reparten de nuevo; se puede deshacer.» El foco va a «No» al abrir y vuelve a «Eliminar esta clase» al cancelar.
3. **Eliminar se bloquea con la fotografía vencida** («Regenera la fotografía para poder eliminar clases.»), como mover, porque la API la exige al día para repartir. Las demás ediciones no reparten y siguen disponibles.
4. **La clase elegida sigue tras la edición:** tras cambiar de sala, el detalle pasa a la celda nueva; al deshacer ese cambio vuelve a la sala anterior (si el paralelo tiene una sola clase en ese bloque, es esa). Tras eliminar, se cierra el detalle y arriba dice «Cambio aplicado. <texto>».
5. **El texto del pendiente:** en `profesores`, `texto` son los nombres que se escriben en la planilla y la frase está en `descripcion`. Se muestra `descripcion` si viene, si no `texto` (`textoPendiente`), en el detalle, en el panel de diagnóstico y en la barra de Diagnósticos.
6. **Las salas libres se piden al elegir la clase,** no al abrir «Cambiar de sala»: así una respuesta de otra versión se nota enseguida, y el botón «Invertir» aparece sin esperar. Si no llegan, se dice y hay «Reintentar».
7. **Diagnósticos con la lista vieja:** si falla el pedido de los diagnósticos que sigue a un cambio, los botones no envían (`edicionBloqueada` compara la versión de los diagnósticos con la del escenario) y la barra dice «No llegó la lista nueva: los botones no envían nada hasta que pulses «Reintentar», arriba.».
8. **Nombres accesibles distintos en Diagnósticos:** «Cambiar a IBC 2-C: BBB2002-02 en Viernes 1 - 2», «Aplicar en Lunes 13 - 14: intercambiar AAA1001-02 con KKK1101-01», «Marcar todos: <tipo>» y «Marcar todas las reservas».

### Preguntas para el equipo
1. **Cursos de servicio.** La app antigua no ofrece estas ediciones (salvo invertir) en los cursos de servicio (`-XX`, `pfEsExterno_`), pero `GET …/ediciones` no dice si la clase lo es, y la API tampoco las rechaza. Aquí se ofrecen siempre. Pedido a la API: un campo `externo` en `…/ediciones` (o que el cambio responda 422). ¿Se ocultan para esos cursos?
2. (Ya abierta) specs/otras-ediciones, pregunta 3: «Aplicar los n cambios».

## Criterios de aceptación
1. Dada una clase elegida con predicción, entonces se pide `…/ediciones` una sola vez para esa versión, con su paralelo, bloque y columna.
2. Cuando se abre «Cambiar de sala» y se pulsa una sala, entonces va `{tipo: 'sala', …, salaDestino}` con la versión, el detalle dice «Aplicado: …» y sigue en la clase, ahora en su sala nueva; «Deshacer» la devuelve y el detalle la sigue.
3. Cada uno de tipo, A3 e invertir manda su cambio con los campos exactos; «Invertir» no aparece sin `puedeInvertir`.
4. «Eliminar esta clase» pide confirmación; «Sí, eliminar» muestra la espera, al llegar cierra el detalle y arriba dice «Cambio aplicado. Se elimina …».
5. Un 422 muestra el `mensaje` de la API y se borra al elegir otra clase; un 409 deja todo como estaba con «Cargar de nuevo».
6. Sin predicción no se pide nada ni se envía; con la fotografía vencida solo eliminar queda bloqueado.
7. **Caso límite:** si `…/ediciones` responde otra versión, se avisa que el horario cambió.
8. En Diagnósticos, si tras un cambio falla el pedido de los diagnósticos, los botones no envían hasta «Reintentar».

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` fuera del repositorio, levantar el backend y `npm start`. Importar `fixtures/importacion-a` y generar la predicción.
2. En el horario, elegir `BBB2002-01` (Lu 7 - 8, LAB 1): «Cambiar de sala» → IBC 2-C. Dice «Aplicado: …» y el detalle sigue en IBC 2-C. «Deshacer»: vuelve a LAB 1 con el detalle abierto.
3. «Pedir la sala A3» y cambiar el tipo a taller: las horas de malla cambian. Ctrl + Z dos veces: todo vuelve.
4. «Eliminar esta clase» → el foco queda en «No»; «Sí, eliminar»: se cierra el detalle y arriba dice «Cambio aplicado. Se elimina cátedra de BBB2002-01 en Lu 7 - 8». «Deshacer»: vuelve.
5. **Invertir:** ningún fixture tiene un paralelo con cátedra y taller de profesores distintos. Se probó con una copia de `importacion-a` (fuera del repositorio) con «CARLA ROJAS, DANIEL SOTO» en las celdas de `EEE5005-01` y en CursosYProfes: «Invertir cátedra ↔ taller» aparece, aplica (los profesores del detalle quedan al revés) y se deshace.
6. Con `fixtures/diagnosticos-edicion` y su predicción, en Diagnósticos: «Cambiar a IBC 2-C» de `BBB2002-02` dice «Aplicado: BBB2002-02: Vi 1 - 2, sala Sala grande → IBC 2-C»; «Deshacer» la devuelve (versión 4, sin pendientes).
7. Capturas a 1440×900, 1366×768 y 390 px.

## Comparación con el V4
El V4 no dibuja estas ediciones: su detalle termina en «Mover esta clase» y «Cerrar» (`capturas/*-v4-detalle.png`). Se siguen su letra, sus botones (`.boton`) y su orden (rótulo y valor), con el contenido de la app antigua. Las capturas propias: `*-detalle.png` (la sección), `*-salas.png` (salas libres abiertas), `*-eliminar.png` (la confirmación) y `*-aplicado.png` (tras pedir la A3). A 390 px todo va en la hoja inferior, como el resto del detalle.

## Entrega
- `npm test -- --watch=false`: 369 pruebas en verde (19 nuevas: 13 en `otras-ediciones.spec.ts`, 4 en `escenario/utils/cambio.spec.ts` y 2 en `diagnosticos-page.spec.ts`; las del horario que ya estaban responden ahora `…/ediciones`). `npm run build` sin avisos.
- De punta a punta con el backend real (pasos 1 a 7), sin errores en la consola. No se alcanzó a ver la espera de eliminar: con la planilla pequeña la respuesta llega enseguida (la prueba sí la comprueba).
- Revisión independiente: hecha (2026-12-18); ver «Revisión».

## Revisión
Revisión independiente (2026-12-18, Samuel Astudillo, con Claude en otro chat), sobre el cambio, el original (`PF_App.html › pintarDetalle`, l. 2733-2770) y el criterio de cierre de la ficha 16e.

- **Se cumple:** las cinco ediciones mandan solo los campos de su cambio, con la versión que se ve, y se deshacen con «Deshacer» y con Ctrl + Z; `…/ediciones` se pide una vez por versión y clase, y solo con la fotografía; un 422 muestra el `mensaje` de la API y se borra al elegir otra clase; un 409 deja todo como estaba con el aviso fijo y «Cargar la versión actual»; con la fotografía vencida solo «Eliminar» queda bloqueado; Diagnósticos usa `enviarCambio` y no envía con la lista vieja. Del original quedan la confirmación en el mismo lugar, el aviso de A3 (mismo filtro: no cuenta la propia celda) y los tipos en su orden. Nada se calcula en el navegador: el aviso de A3 solo filtra lo que llegó.
- **H1 (corregido):** mientras se eliminaba una clase (reparte: segundos), se podía elegir otra. Su detalle mostraba «Eliminando la clase y repartiendo…» como si fuera ella, y al llegar la respuesta se cerraba. Visto en el navegador con la respuesta atrasada 2,5 s. Ahora `HorarioPage.elegir` no hace nada mientras se elimina, como al mover, que también reparte. La prueba de eliminar lo comprueba y falla sin la corrección.
- **O1 (sin corregir, menor):** si falla `GET …/ediciones`, solo se dice al abrir «Cambiar de sala», e «Invertir» no aparece hasta «Reintentar». Las demás ediciones siguen funcionando.
- **O2 (no es de este cambio):** con la fotografía vencida, `POST …/analisis` responde 409 y la consola lo registra. Ya pasaba antes.
- **Recorrido de punta a punta (revisión):** sitio compilado y backend real (`app.sitio`), con Playwright a 1440×900, 1366×768 y 390 px. Con `fixtures/importacion-a`: `BBB2002-01` a IBC 2-C y de vuelta con «Deshacer», con el detalle siguiéndola; A3 y tipo taller, y Ctrl + Z dos veces; eliminar (foco en «No», foco de vuelta al cancelar, espera, aviso arriba, deshacer); aviso de A3 en `MAT1002-01` tras pedirla para `AAA1001-01`; un 422 real (`sala_no_disponible`; el cuerpo se cambió en el navegador a la sala propia); un 409 y una respuesta de `…/ediciones` con otra versión, con otra pestaña. Eliminar la única clase de `IER010-100` agrega dos pendientes y regenera la fotografía. Invertir, con una copia de la planilla fuera del repositorio: los profesores quedan al revés y el panel del diagnóstico muestra la `descripcion` del pendiente. Sin predicción, nada se pide ni se envía. Con la fotografía vencida (el origen se alteró en el archivo del escenario, fuera del repositorio), eliminar no envía y el tipo sí. Con `fixtures/diagnosticos-edicion`: «Cambiar a IBC 2-C» y «Deshacer»; con el `GET …/diagnosticos` cortado tras el cambio, los botones no envían hasta «Reintentar»; los nombres accesibles no se repiten. Sin errores en la consola fuera de los 409, 422 y cortes provocados.
- **Sin comprobar en la revisión:** los lectores de pantalla y la espera con una planilla grande (se vio atrasando la respuesta).
