# SPEC · Profesores: actividad y carga

## Encargo
- Funcionalidad y responsable: el profesor de cada actividad y la carga de cada profesor en la pantalla. Sofía, con Claude Code.
- Sesión: 16i (`docs/sesiones/16i.md`). Tipo: Interfaz.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación revisa quién dicta cada clase. En la semana marca a los profesores de planta (o a los agregados) para ver sus clases y los bloques donde no pueden; en el detalle de una clase ve quién dicta cada actividad y de dónde sale (deducido de la planilla, de la hoja «ProfesoresPorActividad» o corregido en la app) y, si está mal, lo corrige y lo puede deshacer. En la pantalla Profesores ve la carga de cada uno en bloques y horas y los casos dudosos de la importación.
- Estado: plan de la sesión (2026-12-19). Lo marcado [PROP] lo decidió la sesión.
- Fecha y resultado de la revisión: pendiente.

## Comportamiento actual y cambio solicitado
**App antigua [OBS]** (`PF_App.html › pintarLateral`, `marcarTipoProfesores`, `pintarGrilla`): la pestaña Profesores dice «Marca uno o varios: la semana destaca sus clases (con su sigla) y raya los bloques donde no pueden: fuerte si no puede ninguno, suave si no pueden algunos.», tiene «Marcar planta (n)» y «Marcar agregados (n)» (deshabilitados sin ninguno), «Desmarcar todos (n)» y la lista con «n clases · sigla · planta». Marcar planta **agrega** a lo marcado los de ese tipo. Con más de un profesor marcado, el bloque donde no pueden algunos dice «no pueden: siglas». El profesor de un paralelo se edita en CursosYProfes!H (R-PRO-05): un solo texto por paralelo. No hay tabla de carga (V-19 la pide).

**V4** (`docs/mockup/index.html`): la pestaña Profesores tiene «Buscar profesor», la lista con «n clases» y la etiqueta Planta o Agregado a la derecha, y la nota «La semana muestra las clases del profesor elegido; los bloques rayados son los que no tiene disponibles.». La leyenda de la semana dice «Profesor no disponible (rayado)». La ficha de la clase muestra «Profesor» como texto. La pantalla «Profesores» de la cabecera está «pendiente de diseño».

**Ahora:**
1. **Pestaña Profesores** (lista lateral): «Buscar profesor», «Marcar planta (n)» y «Marcar agregados (n)» (como la app antigua: agregan a lo marcado; con aria-disabled si no hay ninguno), «Desmarcar todos (n)» y la lista con «n clases · sigla» y la etiqueta planta o agregado a la derecha, como el V4. Un marcado no desaparece de la lista por la búsqueda. La nota del V4, adaptada a varios marcados.
2. **Bloques rayados en la semana**: con profesores marcados, el bloque donde no puede ninguno de ellos va rayado fuerte; donde no pueden algunos, suave, y con más de uno marcado dice «no pueden: siglas» (o «no puede: sigla»). Sale de `profesores[].noPuede` de la API: un profesor sin sigla o sin datos de disponibilidad no raya nada (R-PRO-04, B-10). No se raya en los modos mover y asignar, que ya marcan sus destinos.
3. **Detalle de la clase**: «Profesor por actividad» con una línea por actividad del paralelo (`GET …/profesores`): «Cátedra: ANA · deducido de la planilla», «· de la hoja ProfesoresPorActividad» o «· corregido en la app». Cada línea tiene «Corregir»: abre en el mismo lugar un campo de texto con los nombres separados por coma, «Guardar» y «Cancelar». Se aplica con el cambio `{tipo: "profesor", paralelo, actividad, profesores}` a través de `CambiosService`; queda en pendientes y se deshace con «Deshacer» o Ctrl + Z como los demás. Un 422 (`ocupado`, `profesor_invalido`) se muestra con el `mensaje` de la API, sin cerrar el campo. Las ayudantías de la hoja (R1 de specs/escenario-profesores) no se muestran: no atan al profesor (R-PRO-01) y la API no deja corregirlas [PROP 1]. Sin la predicción no se puede corregir (409 `sin_fotografia` de la API): se dice por qué, como en las otras ediciones.
4. **Pantalla Profesores** (`/profesores?escenario=<id>`, enlace en la cabecera): el V4 no la diseña; sigue el patrón de Diagnósticos (16f): índice con cifras y secciones en tarjetas [PROP 2].
   - **Carga** (`GET …/profesores/carga`): tabla con profesor (sigla y tipo), cátedra, taller, laboratorio, bloques, horas y paralelos (cada uno lleva a su clase en el horario). Ordenada como la entrega la API (por nombre).
   - **Horas por bloque**: sin `horasPorBloque` la columna Horas dice «—» y una caja avisa «Falta saber cuántas horas vale un bloque (lo tiene que decir Ignacio): la carga se ve en bloques.» con el campo para fijarlo; con el valor, «Un bloque vale 1,5 h» y «Cambiar». Se guarda con `PATCH …/configuracion` (`{version, horasPorBloque}`) y se vuelve a pedir la carga.
   - **Casos dudosos** (`dudosos` de `GET …/profesores`): el texto de la API y el enlace al paralelo.

**Fuera de esta entrega:** `backend/`; guardar y exportar (16g); profesor y «no disponible» en el modo Asignar (pedido 1 de specs/interfaz-agregar: la API no los entrega para agregar); corregir la disponibilidad de un profesor fuera de mover; corregir desde la pantalla Profesores (se corrige en el detalle de la clase).

## Datos e interfaces

| Qué se ve | Ruta | Unidad |
|---|---|---|
| Tipo y bloques donde no puede | `GET …/escenarios/{id}` › `profesores[].tipo`, `noPuede` | — |
| Profesor por actividad y su origen; dudosos | `GET …/profesores` › `actividades`, `dudosos` | — |
| Carga | `GET …/profesores/carga` › `horasPorBloque`, `carga[]` | Bloques semanales; horas = bloques × `horasPorBloque`, de la API. Nada se divide por R |
| Corregir | `POST …/cambios` con `{tipo: "profesor", paralelo, actividad, profesores: [texto]}` | — |
| Fijar las horas | `PATCH …/configuracion` con `{version, horasPorBloque}` | Número > 0 |

Formas (specs/escenario-profesores, «Datos e interfaces»): `actividades: [{paralelo, actividad, profesores, origen: "deducida" | "hoja" | "editada"}]`; `dudosos: [{codigo, paralelo, actividad?, nombres?, texto}]`; `carga: [{profesor, sigla, tipo, catedra, taller, laboratorio, bloques, horas, paralelos}]`. Ejemplo inventado: `{profesor: "ANA", sigla: "A", tipo: "PLANTA", catedra: 3, taller: 0, laboratorio: 0, bloques: 3, horas: 4.5, paralelos: ["AAA1001-01", "DDD4004-01"]}`.

- **Tipos** (`escenario/interfaces/escenario.ts`): `ActividadProfesor`, `CasoDudoso`, `ProfesoresEscenario`, `FilaCarga`, `CargaProfesores`, `ConfiguracionGuardada`.
- **`EscenarioService`:** `profesores(id)` y `cargaProfesores(id)` (los dos fijan `ultimo`, nota de la 16h), `configurar(id, version, {horasPorBloque})`. **`EdicionesService`:** `corregirProfesor(base, paralelo, actividad, profesores)`.
- **Horario:** `ProfesorConClases` (`horario/utils/filtros.ts`) suma `tipo` y `noPuede`; `marcarTipo` y `noPuedenEn` (puras, con prueba). `PanelService.actividades` pide `GET …/profesores` con una clase elegida, una vez por versión. Componente nuevo `app-profesor-actividad` (`horario/components/profesor-actividad/`), dentro del detalle. `CambiosService`: acción `'profesor'`.
- **Pantalla:** funcionalidad nueva `profesores/` con `ProfesoresPage` (`pages/profesores-page/`), `app-carga-profesores` y `app-horas-bloque` (`components/`). Ruta en `app.routes.ts`, enlace en `app.html`.
- **El número de las horas** se escribe en `type="text"` con `inputmode="decimal"`. La API lo pide como número (`strict`): la pantalla acepta «1,5» o «1.5» y lo envía como 1.5; si no es un número mayor que 0 lo dice sin enviarlo, porque el 422 de validación de FastAPI no trae `{codigo, mensaje}` y la pantalla no lo podría explicar [PROP 3] (pedido 1).

### Pedidos a la API (no frenan)
1. Que `PATCH …/configuracion` responda un `horasPorBloque` inválido con `{codigo, mensaje}` en español, como las demás validaciones, o acepte el texto como los parámetros de la predicción.
2. Una forma de quitar `horasPorBloque` una vez fijado (revisión de la 13f: `null` es «no cambiar»).

## Funciones antiguas que cubre
`pintarLateral` (pestaña Profesores), `marcarTipoProfesores`, el rayado `no-puede` / `no-pueden-algunos` de `pintarGrilla`. El profesor por actividad y la carga son reglas confirmadas (V-10, V-19) sin función antigua.

## Reglas y decisiones abiertas
- Obligatoria: sin cálculo en el navegador. La carga, las horas, el origen y los bloqueos son de la API; la pantalla filtra, ordena para mostrar y da formato.
- Obligatoria: los nombres llegan del archivo importado: se interpolan, nunca `innerHTML`.
- [OBS] Marcar planta o agregados agrega a lo marcado (no reemplaza).
- [PROP 1] Las ayudantías de la hoja no se muestran en el detalle.
- [PROP 2] La pantalla Profesores sigue el patrón de Diagnósticos, porque el V4 no la diseña.
- [PROP 3] Las horas por bloque se revisan como número antes de enviarlas.
- [PROP 4] Los nombres al corregir se separan por coma (la API rechaza una coma dentro de un nombre); vacío deja la actividad sin profesor.

### Preguntas
1. **Para el equipo:** ¿la pantalla Profesores debería dejar corregir también (hoy se corrige desde el detalle de la clase)?
2. **Para Ignacio** (heredada, specs/carga-profesor, pregunta 1): ¿cuántas horas vale un bloque? La pantalla deja fijarlo por escenario.

## Criterios de aceptación
1. Dado un escenario con profesores de planta y agregados, cuando se pulsa «Marcar planta (n)», entonces quedan marcados los n de planta además de los que ya estaban, y la semana muestra sus clases.
2. Dado un profesor marcado con `noPuede: [0]`, cuando se ve la semana, entonces Lu 1-2 va rayado fuerte; con otro marcado que sí puede, rayado suave y «no puede: sigla».
3. Dado «Buscar profesor» con «ana», entonces la lista muestra solo los que contienen «ana» (sin tildes ni mayúsculas) y los marcados.
4. Dada una clase elegida, cuando llega `GET …/profesores`, entonces el detalle muestra una línea por actividad del paralelo con su origen; sin las ayudantías.
5. Dado el detalle con la predicción, cuando se corrige la cátedra a «ANA, EVA» y se guarda, entonces sale `POST …/cambios` con `profesores: ["ANA", "EVA"]` y la versión, el detalle dice lo aplicado y la línea pasa a «corregido en la app»; «Deshacer» la devuelve.
6. Dado un 422 `ocupado`, entonces el detalle muestra el `mensaje` de la API y el campo sigue abierto con lo escrito.
7. Dada la pantalla Profesores sin `horasPorBloque`, entonces la tabla muestra los bloques, «—» en Horas y el aviso con el campo; al guardar «1,5» sale `PATCH …/configuracion` con `horasPorBloque: 1.5` y se vuelve a pedir la carga. Con «abc» o «0» no se envía nada y se dice por qué.
8. Dado un caso dudoso, entonces la pantalla muestra su texto y el enlace a su paralelo en el horario.

## Verificación de punta a punta
Con el servidor real y `fixtures/importacion-a/planilla.xlsx` (datos inventados): importar, generar la predicción, en el horario marcar planta y ver el rayado; elegir una clase, corregir el profesor de su cátedra, ver «corregido en la app» y deshacerlo; en Profesores fijar las horas por bloque y ver la columna Horas. Capturas a 1440×900, 1366×768 y 390 px junto a las del V4.

## Entrega
2026-12-19, Sofía, rama `claude/vibrant-dirac-uqtkxl`.

- **Código:** en `escenario/`, los tipos (`ActividadProfesor`, `CasoDudoso`, `ProfesoresEscenario`, `FilaCarga`, `CargaProfesores`, `ConfiguracionGuardada`), sus guardas y los pedidos `profesores`, `cargaProfesores` y `fijarHorasPorBloque` (`EscenarioService`) y `corregirProfesor` (`EdicionesService`). En `horario/`: `filtros.ts` (`tipo` y `noPuede` en `ProfesorConClases`, `marcarTipo`, `buscarProfesores`, `noPuedenEn`), la pestaña Profesores de `app-lista-lateral`, el rayado de `app-semana` (`td.no-puede`, `td.no-pueden-algunos` y «no pueden: siglas», en `marcas.css`), `PanelService.actividades` y el componente nuevo `app-profesor-actividad`; acción `'profesor'` en `CambiosService`. Funcionalidad nueva `profesores/` (`ProfesoresPage`, `app-carga-profesores`, `app-horas-bloque`, `utils/horas.ts`) con su ruta y su enlace en la cabecera. `app-enlace-clase` subió de `diagnosticos/` a `shared/components/`: es su segundo uso.
- **Pruebas:** `npm test -- --watch=false`, 451 en verde en 22 archivos (17 nuevas: `horario-page/profesores.spec.ts`, `profesores-page.spec.ts`, `profesores/utils/horas.spec.ts` y tres de funciones en `lista-detalle.spec.ts`). Los 8 `*.spec.ts` de la página del horario descartan `…/profesores` en su `afterEach`; la prueba de la cabecera (`prediccion-page.spec.ts`) suma el enlace nuevo. `npm run build` sin avisos.
- **Punta a punta** con el servidor real y `fixtures/importacion-a` (R = 20), en Chromium a 1440 px: «Marcar planta (4)» marca a cuatro y raya Mi 7 - 8, donde ninguno puede («no pueden: A, C, D, E»); en CCC3003-01, la cátedra se corrigió a «EVA LUNA, ZOE NUEVA» (pendiente «CCC3003-01, cátedra: EVA LUNA → EVA LUNA, ZOE NUEVA», línea «corregido en la app» y la ficha con los dos) y «Deshacer (1)» la devolvió a «deducido de la planilla», con el escenario sin pendientes; en MAT1002-01, BRUNO DIAZ da el 422 `ocupado` con el mensaje del motor; en Profesores, sin horas se ve el aviso y «—», y al fijar «1,5» la columna Horas muestra 4,5, 3, 3, 1,5 y 3. Sin desborde horizontal a 1366 ni a 390 px; sin errores de página fuera del 422 esperado.
- **Capturas** en `capturas/` (1440, 1366 y 390: la pestaña con planta marcada, el detalle corrigiendo y la pantalla Profesores; a 1440 además corregido, el bloqueo y la pantalla sin horas), junto a las del V4 (`v4-*-pestana`, `v4-*-ficha`). Diferencias con el V4: «Mostrar Planta / Agregado» del V4 son aquí «Marcar planta» y «Marcar agregados» (la ficha y la app antigua; se pueden marcar varios); la leyenda «Profesor no disponible (rayado)» va como «rayado donde no pueden» en la línea «Se ve», y con más de un marcado el bloque dice quiénes no pueden; la ficha suma «Profesor por actividad». La pantalla Profesores no tiene diseño en el V4.
- **Sin comprobar:** un lector de pantalla real (solo jsdom y Chromium). El foco tras corregir queda en el título del detalle, como tras las otras ediciones: el detalle lo pone ahí cada vez que su clase se actualiza.
