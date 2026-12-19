# SPEC · Agregar una clase (modo Asignar)

## Encargo
- Funcionalidad y responsable: el modo Asignar de la página del horario: agregar a un paralelo una clase que le falta. Sofía, con Claude Code.
- Sesión: 16e2 (`docs/sesiones/16e2.md`). Tipo: Interfaz.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación ve en «Horas que faltan» que a un paralelo le falta una cátedra (o que no tiene ninguna clase). Quiere ver, en toda la semana, en qué bloques sus alumnos quedarían con menos choques y qué salas hay libres; verificar uno con la simulación completa, elegir la sala y agregar la clase, sabiendo que se puede deshacer.
- Estado: plan de la sesión (2026-12-19). Lo marcado [PROP] lo decidió la sesión.
- Fecha y resultado de la revisión: 2026-12-19, sin errores en el cálculo ni en las respuestas tardías; una corrección de accesibilidad (O1) y tres observaciones abiertas (ver «Revisión»).

## Comportamiento actual y cambio solicitado
**App antigua [OBS]:** en la lista lateral, «Sin horario» y «Les faltan horas» (`pintarLateral`, R-ASG-02); al pinchar uno se entra al modo asignar (`iniciarAsignacion`). La barra dice lo que falta según MALLAS y deja elegir el tipo (`elegirTipoAsig`); cada bloque se tiñe con la estimación (`estimarAgregar`, R-ASG-03) si el paralelo ya tiene alumnos, y si no dice «pincha para simular». Al pinchar un bloque se simula completo (`tocarBloqueAsig` → `simularAgregar`), se elige la sala (`elegirSalaAsig`) y se agrega (`agregarClase`, R-ASG-04): un paralelo que ya tenía clases reparte a todos; uno nuevo regenera la fotografía, y los dos pendientes se deshacen en un paso. Después sigue en el modo para la siguiente hora que falte.

**V4 (`docs/mockup/index.html`, modo Asignar):** «Horas que faltan» en el panel de diagnóstico, con «Asignar» en cada línea. La semana pasa a destinos como al mover (cifra, «≈ estimado», salas libres, «Bloqueado» donde ya tiene clase); el panel derecho muestra «Falta 1 ayudantía de …», los destinos sugeridos y, con uno elegido, «Vista previa: agregar en …», la tabla antes y después, «Verificado», la sala de destino con la nota de capacidad, «Agregar la clase» y «Elegir otro bloque». Arriba de la semana: «Modo asignar: X, ayudantía.», «Verificar todos» y «Cancelar».

**Ahora:** lo del V4, con las cifras de la API:
1. **Entrada.** «Horas que faltan» del panel de diagnóstico lista los candidatos de `GET …/agregar/candidatos` (R-ASG-02): primero los que no tienen clases, después a los que les faltan horas y, plegados aparte, los de prestación sin horario. Cada línea dice qué le falta («faltan 2 h de cátedra · 2 h de ayudantía», «sin clases», «MALLAS no trae sus horas») y tiene «Asignar». Sin la fotografía al día el botón no hace nada y dice por qué.
2. **La semana** usa `app-semana` con `destinos` y `app-destino`, como mover. La estimación de toda la semana es **un** pedido, `GET …/agregar/estimacion?paralelo=<id>`, ya dividida por R: cada bloque dice «≈ +0,6 con choque» (los que pasarían a tener choque). Con `bloques: null` **no se estima** y se dice así en cada bloque («Sin estimar · elige para simular») y en la barra, nunca como cero. Los bloques donde el paralelo ya tiene clase salen «Bloqueado: X ya tiene clase aquí»; los que no tienen salas libres, o que la grilla no trae (422 de `salas-libres`), también, con el mensaje de la API.
3. **Elegir un bloque** lo verifica con `POST …/agregar/simular` (`{paralelo, actividad, destino}`), de a una simulación a la vez y con el elegido primero, como mover. La celda pasa a «1 (=) ✓ verificado». El panel muestra la tabla antes y después de la simulación (ya dividida por R).
4. **El tipo** (cátedra, ayudantía, taller, laboratorio) se elige en el panel, con «(faltan n h)» junto a los que faltan. Parte con el primero que falta [PROP 1]. Cambiarlo vuelve a verificar: la simulación depende del tipo.
5. **La sala**: `GET …/salas-libres?bloque&estudiantes=<Est.>`, en el orden de la API (R-MOV-07), con «(no cabe)» y la nota «Cabe / No cabe: Est. n, capacidad m». Se propone la primera si cabe y tiene capacidad conocida, como en mover (specs/interfaz-mover-consultas, propuesta 4). Est. es la de una clase del paralelo en la grilla; uno sin clases no la tiene, y se dice.
6. **Aplicar** con el cambio `agregar` (`{paralelo, actividad, destino, salaDestino}`) a través de `CambiosService`, con la versión, la espera («Agregando la clase y repartiendo a los alumnos…») y los conflictos de siempre. Al terminar se sale del modo y arriba de la semana se lee «Cambio aplicado. <texto de los pendientes nuevos>. Alumnos con choque: a → b (Δ).» [PROP 2]. Se deshace con «Deshacer» o Ctrl + Z: un paralelo nuevo deja dos pendientes (`agregar` y `foto`) y **un** paso de deshacer.
7. Un 422 se muestra con el `mensaje` de la API. Una respuesta que llega tarde (de otro paralelo, otro tipo u otra versión) no pisa a la más nueva: cambiar de paralelo o de tipo corta los pedidos en curso, y una respuesta con otra `version` marca «el horario cambió».
8. **Clave protegida**: si el bloque elegido está en `bloquesProtegidos`, el panel lo avisa en una caja ocre sin bloquear, como hace la API (specs/escenario-edicion, O1).

**Fuera de esta entrega:** `backend/`; crear un paralelo que no está en CursosYProfes (R-ASG-05; specs/escenario-edicion, pregunta 2); las ediciones del detalle (16e); guardar y exportar (16g); el enlace profundo `?asignar=<paralelo>` de HANDOFF §9.3 [PROP 3]; las clases con alumnos en común en rojo, que R-UI-01 no pide en este modo.

## Datos e interfaces

| Qué se ve | Ruta | Unidad |
|---|---|---|
| Candidatos y lo que les falta | `GET …/agregar/candidatos` | Horas: no dependen de R |
| Estimación por bloque | `GET …/agregar/estimacion?paralelo=<id>`, `bloques[].alumnos` | **Ya dividido por R** |
| Verificación de un bloque | `POST …/agregar/simular` | `antes`, `despues` y `delta`, **ya divididos por R** |
| Salas libres | `GET …/salas-libres?bloque&estudiantes` | `est` y `capacidad`: matrícula y cupos, no se dividen |
| Aplicar | `POST …/cambios` con `{tipo: "agregar", paralelo, actividad, destino, salaDestino}` | — |

En este modo nada se divide por R en la pantalla. El paralelo va con el id de `agregar/candidatos` (`AAA1001-02`): con otra escritura la estimación responde `bloques: null` sin error.

- **Tipos** (`escenario/interfaces/escenario.ts`): `Candidato`, `CandidatosAgregar`, `EstimacionAgregar` y `SimulacionAgregar`.
- **`EscenarioService`:** `candidatosAgregar(id)`, `estimacionAgregar(id, paralelo)` y `simularAgregar(id, paralelo, actividad, destino)`.
- **`EdicionesService`:** `agregar(base, paralelo, actividad, destino, salaDestino)`. **`CambiosService`:** `agregar(…)`, acción `'agregar'`.
- **`PanelService`:** pide los candidatos con el diagnóstico a la vista (`candidatos`), una vez por versión.
- **`AgregarService`** (`horario/services/`, provisto en la página): el candidato, el tipo, la estimación, las salas, las simulaciones, el destino y la sala; `destinos` como `Destino[]` (`horario/utils/agregar.ts › armarDestinosAgregar`, función pura con su prueba).
- **`Destino`** (`horario/utils/destinos.ts`): `estimado` puede ser `null` («no se estima») y el tipo de `verificado` es genérico, para servir a mover y a agregar.
- **Componentes:** `horario/components/agregar/` con `app-barra-agregar` (sobre la semana) y `app-panel-agregar` (panel derecho). `app-panel-diagnostico` lista los candidatos y avisa `asignar`.

## Funciones antiguas que cubre
`iniciarAsignacion`, `terminarAsignacion`, `elegirTipoAsig`, `bloquesPosiblesAsig`, `claveAsig`, `tocarBloqueAsig`, `elegirSalaAsig`, `verificarTodosAsig`, `pintarDetalleAsig` y `textoFaltantes` (la interfaz; el cálculo ya estaba en el motor). `pintarLateral`: los paralelos sin horario y a los que les faltan horas, en el panel de diagnóstico como el V4.

## Reglas y decisiones abiertas
- [OBS] R-ASG-02 a R-ASG-04: la API los aplica; la pantalla solo muestra y envía.
- [PROP 1] El tipo parte con el primero que falta según `faltan` (en el orden de la API); si no falta ninguno (MALLAS no trae sus horas), cátedra. Como `iniciarAsignacion`.
- [PROP 2] Después de agregar se sale del modo, como el V4 (la app antigua seguía en él). Para la siguiente hora se pulsa «Asignar» de nuevo: la lista ya viene al día.
- [PROP 3] Sin enlace profundo: ninguna otra pantalla lleva a agregar todavía.
- [PROP 4] Los sugeridos: los bloques libres con sala, ordenados por la estimación de menor a mayor (en empate, por bloque) y con el aviso de sala que no alcanza al final. Es ordenar para mostrar; sin estimación no hay sugeridos y se dice que se elija un bloque en la semana.

**Pedidos a la API (no frenan):**
1. El profesor de la clase que se agrega y si no está disponible o ya hace clases en cada bloque (`profesoresAsig` y `conflictosProfesorAsig`, portados en `motor/diagnosticos/profesores.py`): ninguna ruta los entrega para agregar, y el V4 los muestra. Tampoco el cambio `agregar` acepta disponibilidades como mover.
2. `deltaChoques` en `agregar/simular`, como en `/simular`: sin él, la fila «Choques» de la tabla queda sin diferencia.
3. Las salas libres en `agregar/estimacion` (specs/consultas-mover, pregunta 2): hoy son un pedido por bloque.

## Criterios de aceptación
1. Dado el escenario de `fixtures/importacion-a` con predicción, cuando se abre «Horas que faltan», entonces se ven `BBB2002-02` (sin clases, faltan 4 h de cátedra y 2 h de laboratorio) y `AAA1001-02` (faltan 2 h de cátedra y 2 h de ayudantía), cada uno con «Asignar».
2. Dado `AAA1001-02`, cuando se pulsa «Asignar», entonces se pide una sola vez `agregar/estimacion?paralelo=AAA1001-02`, la semana muestra «≈ +0,6» en Martes 9 - 10 (bloque 11; 0,55 ya dividido; Martes 3 - 4 también estima 0,55 pero sale bloqueado, sin salas libres) y «Bloqueado» en su propio bloque, Martes 7 - 8, y el panel dice que le faltan cátedra y ayudantía.
3. Dado `BBB2002-02` (sin clases), cuando se entra, entonces cada bloque dice «Sin estimar» y la barra explica que no se estima; ninguno dice «0».
4. Dado un bloque elegido, cuando llega `agregar/simular`, entonces la celda dice «✓ verificado» con la cifra de la API; si antes llega la respuesta de otro tipo o de otro paralelo, no se muestra.
5. Dado un bloque verificado y una sala, cuando se pulsa «Agregar la clase», entonces se envía el cambio `agregar` con la versión, se espera con el indicador, se sale del modo y se lee el texto del pendiente; «Deshacer (1)» lo deshace en un paso aunque haya dos pendientes.
6. Dado que la API responde 422 al agregar, entonces se ve su `mensaje` y se sigue en el modo.

## Verificación de punta a punta
Backend real con `fixtures/importacion-a` (R = 20): importar, generar la predicción, abrir «Horas que faltan», «Asignar» en `BBB2002-02`, elegir un bloque, esperar «✓ verificado», elegir sala, «Agregar la clase», comprobar los dos pendientes y «Deshacer (1)»; deshacer y comprobar que vuelve a faltar. Lo mismo con `AAA1001-02` (con estimación). Capturas a 1440×900, 1366×768 y 390 px junto a las del V4 en `capturas/`.

## Entrega
2026-12-19, Sofía, rama `claude/trusting-faraday-sr1k64`.

- **Código:** `horario/utils/agregar.ts` (funciones puras: bloques posibles, destinos, lista de candidatos, matrícula), `horario/services/agregar.service.ts` (estado del modo, con el patrón de `MoverService`), `horario/components/agregar/` (`app-barra-agregar` y `app-panel-agregar`), «Horas que faltan» de `app-panel-diagnostico` con los candidatos de la API, y en `escenario/` los tipos, las guardas y los pedidos de `agregar/candidatos`, `agregar/estimacion`, `agregar/simular` y el cambio `agregar`. `Destino` pasó a ser genérico en la verificación y suma `sinEstimar`; `app-destino` dice «Sin estimar» (chico, en gris) y nunca «0».
- **Pruebas:** `npm test -- --watch=false`, 426 en verde en 19 archivos (14 nuevas: `utils/agregar.spec.ts` y `pages/horario-page/agregar.spec.ts`, que cubren los criterios 2 a 6, la tanda de salas de a 4, la respuesta de otra versión y el botón sin predicción). Los 8 `*.spec.ts` de la página descartan `agregar/candidatos` en su `afterEach`; tres pruebas de `panel-derecho.spec.ts` cambiaron sus expectativas de «Horas que faltan». `npm run build` sin avisos.
- **Punta a punta** con el servidor real y `fixtures/importacion-a` (R = 20): `BBB2002-02` agregada en Ma 1 - 2 (IBC 2-C), con el texto de los dos pendientes y «Deshacer (1)», y deshecha; `AAA1001-02` agregada y deshecha a 1440, 1366 y 390 px, sin errores en la consola. Con `BBB2002-02` salen tres 422 de `salas-libres` en la consola: son los bloques 2, 4 y 5, que no están en la grilla del fixture («No encontré el bloque de destino en la hoja.»), igual que en mover; la pantalla los muestra como bloqueados con ese mensaje.
- **Capturas** en `capturas/` (1440 y 390 con `AAA1001-02`, 1366 con `BBB2002-02`), junto a las del V4 (`v4-*`). Diferencias con el V4: no hay profesor ni «profesor no disponible» por bloque (pedido 1), «Choques» va sin diferencia (pedido 2), se sale del modo al agregar [PROP 2], y a 390 px el panel es la hoja fija de abajo, como el detalle.
- **Sin comprobar:** el texto oculto «Asignar a PARALELO» con un lector de pantalla real (solo jsdom y Chromium); O2 de specs/interfaz-diagnosticos-semana sigue abierta: esta sesión solo sumó a `PanelService` el pedido de candidatos.

## Revisión
Revisión independiente (2026-12-19, Sofía, con Claude en otro chat), sobre el cambio (`git diff origin/main...HEAD`), el original (`PF_App.html`: `iniciarAsignacion`, `terminarAsignacion`, `elegirTipoAsig`, `bloquesPosiblesAsig`, `claveAsig`, `tocarBloqueAsig`, `elegirSalaAsig`, `verificarTodosAsig`, `pintarDetalleAsig` y `textoFaltantes`), el modo Asignar del V4 y el criterio de cierre de la ficha 16e2.

- **Se cumple:** `npm test -- --watch=false`, 427 en verde (426 más la prueba de O1); `npm run build` sin avisos; Prettier y `tools/revisar_documentos.py`.
  - **Respuestas tardías:** la estimación y la tanda de salas viven en `consultas`, que `cortar()` cierra al salir (Cancelar, Esc, elegir una clase, regenerar, generar, leer) y al volver a pedir; el tipo corta solo las simulaciones (`cortarSimulaciones`), que son lo único que depende de él: la estimación y las salas siguen, y está bien. Cambiar de paralelo pasa siempre por salir (el panel se reemplaza). Una respuesta con otra `version` marca `cambiado` y no se muestra; una simulación de otra versión corta todo. Una respuesta en curso al aplicar que llegue con la versión nueva antes que la del cambio marcaría `cambiado` un instante, pero `avisarHecho` lo limpia y `cerrar` corta el resto: no se ve.
  - **«Sin estimar»:** con `bloques: null`, `sinEstimar` hace que `app-destino` diga «Sin estimar · elige para simular», `efecto` dé 'igual', el panel no muestre «Estimado» y no haya sugeridos; en ningún lugar sale «0». La estimación y `agregar/simular` no se dividen en el navegador (ya vienen divididos); `est` y `capacidad` tampoco. Mover sigue igual con `Destino` genérico (`sinEstimar: false`; sus pruebas, sin cambios de expectativas).
  - **Aplicar:** el cambio `agregar` va con la versión y la espera; con el servidor real, `BBB2002-02` deja los dos pendientes («cátedra nueva…» y «Fotografía regenerada…») y «Deshacer (1)»; un 422 muestra el `mensaje` y deja el modo abierto (prueba).
  - **Reglas de `frontend/CLAUDE.md`:** sin cálculo (ordenar los sugeridos es para mostrar), componentes sin HTTP, señales, `@if`/`@for`, horas con `| cifra` (Est., capacidad y cuentas de salas son enteros, como en mover), sin `innerHTML`. «Asignar a PARALELO» es el nombre accesible del botón en Chromium (Playwright lo encuentra por rol y nombre).
  - **Pruebas contra la API real:** una respuesta de cada ruta comparada con el servidor (`fixtures/importacion-a`, R = 20): `agregar/candidatos` (`faltan` como `{"CATEDRA": 4.0, …}`, `{}` con MALLAS ausente), `agregar/estimacion` (`AAA1001-02` con 31 bloques, 0,55 en el 8 y el 11; `BBB2002-02` con `existente: false, bloques: null`), `agregar/simular` (mismas claves que `SimulacionAgregar`, más `segundos`), `salas-libres` (con y sin `estudiantes`), el 422 de `salas-libres`, `agregar/simular` y `cambios` (`movimiento_invalido`, «No encontré el bloque de destino en la hoja.»). Las guardas de `escenario.service.ts` aceptan las respuestas reales y las de las pruebas tienen su forma.
- **Recorrido de punta a punta (revisión):** backend real con `ESCENARIOS_DIR` fuera del repositorio, `npm start` y Chromium con Playwright. `BBB2002-02` a 1440 px: los 35 bloques preguntan sus salas sin matrícula, Lunes 3 - 4 dice «Sin estimar · elige para simular · 2 salas libres», ningún «≈» en la semana; verificado, IBC 2-C, «Cambio aplicado. BBB2002-02: cátedra nueva en Lu 3 - 4 (IBC 2-C). Fotografía regenerada para repartir alumnos a BBB2002-02. Alumnos con choque: 1 → 1 (0).», «Deshacer (1)», deshecho y de vuelta en «Horas que faltan». `AAA1001-02` a 390 px: Martes 9 - 10 «≈ +0,6», verificado, «Sala grande» sin proponer (sin capacidad) con «La planilla no trae la capacidad de esa sala. Est. 20.», agregada en Ma 9 - 10 y deshecha; se ve como `capturas/390-verificado.png`. Con `salas-libres` demorado 400 ms, Cancelar a mitad de la tanda corta los 4 en curso y no pide más; cambiar el tipo no la corta (no depende del tipo) y termina los 35. En la consola, solo los 422 de los bloques que la grilla no trae, ya anotados.
- **O1 (corregido):** al salir del modo con «Cancelar» o Esc, sus botones desaparecen y el foco quedaba en `body`; además «Horas que faltan» volvía plegada. Ahora un `effect` de `HorarioPage` lo nota (salir sin `hecho`) y, con `devolverFoco`, lleva el foco a «Asignar» de ese paralelo con sus `details` abiertos (`PanelDiagnostico.enfocarAsignar`, botón con `data-asignar`) o, con la hoja del diagnóstico cerrada (bajo 1280 px), a «Diagnóstico». Al agregar sigue yendo al mensaje. Prueba nueva en `agregar.spec.ts` («salir corta la tanda de salas…»), que además cubre los puntos 1 y 4 del encargo: Cancelar con salas en curso las cancela y no pide más, y Esc con la estimación en curso la cancela; falla sin la corrección. En el navegador: a 1440 px el foco vuelve a «Asignar a BBB2002-02» y «Asignar a AAA1001-02»; a 390 px, a «Diagnóstico».
- **O2 (sin corregir, menor, también en mover):** «Verificar todos» se reemplaza por «Detener» al pulsarlo (y al revés al terminar), y el foco se pierde. Lo mismo pasa en `app-barra-mover`; conviene corregirlo en las dos a la vez.
- **O3 (sin corregir, para el equipo):** bajo 1280 px, al salir del modo la hoja del diagnóstico no vuelve: hay que pulsar «Diagnóstico» y abrir «Horas que faltan» otra vez para asignar la hora siguiente. Con [PROP 2] (salir al agregar) pasa en cada clase agregada. ¿Se reabre la hoja al cancelar?
- **O4 (sin corregir, menor):** el `select` del tipo lleva `disabled` y `aria-disabled` a la vez; el segundo sobra. No cambia lo que se ve ni lo que se oye.
- **Sin comprobar en la revisión:** un lector de pantalla real, los tiempos con todos los alumnos y otros navegadores.
