# Editar desde Diagnósticos

## Encargo
- Funcionalidad y responsable: los botones de edición de la pantalla `/diagnosticos`. Felipe Aguilera, con Claude.
- Sesión: 16f3 (`docs/sesiones/16f3.md`). Tipo: interfaz.
- Usuario, situación y decisión: la coordinación revisa todo el horario en Diagnósticos y quiere arreglar ahí mismo lo que la pantalla ya le sugiere: pasar un curso de PISCIS a una sala propia libre, aplicar un cambio de sala que baja el sobrecupo y borrar de una vez lo que no está en la planilla y las reservas. Si se equivoca, deshace.
- Estado: hecho (2026-12-18). Lo marcado [PROP] es propuesta de esta sesión.

## Comportamiento actual y cambio solicitado
- [OBS] En la app antigua (`PF_App.html`):
  - **Salas propias** (`htmlSalasPropias`): cada sugerencia tiene un botón «→ <sala>» (`aplicarSugerenciaSala`, que llama a `aplicarCambioSala`), y hay un «Cambiar las n cátedras y talleres» (`aplicarTodasSalas`).
  - **Distribución** (`htmlDistribucion`): cada sugerencia tiene «Aplicar» (`aplicarDistribucion`: un cambio de sala o `intercambiarSalas`), y hay un «Aplicar los n cambios» (`aplicarDistribucionTodas`). Antes de aplicar la k-ésima, la lista se calcula de nuevo.
  - **Fuera de la planilla** (`htmlFueraDePlanilla`): una casilla por grupo, «marcar todos» por tipo y «Eliminar los n marcados» (`eliminarFuera`: un cambio `eliminarVarios`, sin confirmación).
  - **Profesores** (`htmlConflictosProfesores`): cada clase tiene «¿otro tipo?» (`corregirTipo`). **No edita:** abre la clase en el detalle y resalta su línea «Tipo:»; el cambio de tipo se hace ahí.
- [OBS] La web, desde la 16f, mostraba estas listas sin botones (specs/interfaz-diagnosticos, pedido 2).
- **Cambia:** salas propias y distribución tienen su botón por sugerencia; fuera de la planilla y reservas se marcan y se borran juntas. Una barra al pie de la pantalla dice qué se aplicó y tiene «Deshacer (n)». Tras cada cambio se piden de nuevo los diagnósticos.
- **Fuera:** «Aplicar los n cambios» y «Cambiar las n cátedras y talleres» (esperan specs/otras-ediciones, pregunta 3); mover una clase (16d); cambiar el tipo (16e, en el detalle del horario); guardar y exportar (16g). `backend/` y la página del horario no cambian.

## Datos e interfaces
Solo `frontend/` y una planilla inventada nueva, `fixtures/diagnosticos-edicion/`. Consume las rutas de la 13c (specs/escenario-edicion).

| Botón | Cambio (`POST …/cambios`) | De dónde salen los datos |
|---|---|---|
| Salas propias: «Cambiar a <sala>» | `{tipo: 'sala', paralelo, bloque, columna, salaDestino}` | `s.e` (columna desde 0) y `s.sala.columna` (ya desde 1) |
| Distribución, a una sala libre: «Aplicar» | `{tipo: 'sala', …}` | `o.a.e.paralelo`, `o.id`, `o.a.de` y `o.a.a + 1` |
| Distribución, intercambio: «Aplicar» | `{tipo: 'intercambio', bloque, a: {paralelo, columna}, b: {…}}` | `o.id`, `o.a.e.paralelo`/`o.a.de`, `o.b.e.paralelo`/`o.b.de` |
| Fuera y reservas: «Eliminar los n marcados» | `{tipo: 'eliminarVarios', fuera: [texto…], reservas: [texto…]}` | `fuera.grupos[].texto` y `fuera.reservas[].texto` (agrupadas por texto) |
| «Deshacer (n)» | `POST …/deshacer` | `edicion.porDeshacer` |

Ejemplo (`fixtures/diagnosticos-edicion`, con la predicción, versión 2): «Cambiar a IBC 2-C» de `BBB2002-02` envía `{version: 2, cambio: {tipo: 'sala', paralelo: 'BBB2002-02', bloque: 28, columna: 18, salaDestino: 4}}` y la respuesta trae `version: 3` y el pendiente «BBB2002-02: Vi 1 - 2, sala Sala grande → IBC 2-C».

| Pieza | Archivo |
|---|---|
| Los tres pedidos nuevos | `escenario/services/ediciones.service.ts`: `cambiarSala`, `intercambiar` y `eliminarVarios` (junto a `mover`, `disponibilidad` y `deshacer` de la 16d) |
| Aplicar, deshacer, conflicto y aviso | `diagnosticos/pages/diagnosticos-page/` (`editar`, `deshacer`) y la barra `diagnosticos/components/barra-edicion/` |
| Botones de salas | `diagnosticos/components/salas/` (salidas `aplicarPropia` y `aplicarDistribucion`) |
| Marcar y borrar | `diagnosticos/components/fuera/` (salida `eliminar`) |
| Reservas agrupadas por texto | `diagnosticos/utils/diagnosticos.ts › reservasPorTexto` |

Unidades: nada nuevo que dividir. La matrícula (Est.) de salas y distribución es la de la planilla.

## Funciones antiguas que cubre
`aplicarSugerenciaSala`, `aplicarDistribucion` (con `aplicarOpDistribucion` e `intercambiarSalas`), `alternarFuera`, `marcarFuera` y `eliminarFuera`, en la interfaz. El cálculo de cada cambio ya estaba en el motor y la API (13c). No cubre `aplicarTodasSalas` ni `aplicarDistribucionTodas`. `corregirTipo` queda cubierta por el enlace a la clase (abajo, propuesta 6).

## Reglas y decisiones abiertas

### Obligatorias
- **A11 y R-GUA-01:** cada cambio va con la `version` que se ve; la respuesta es el escenario nuevo y queda en «Deshacer». Un 409 `version_desactualizada` no pisa nada: se dice que el horario cambió y se ofrece «Cargar de nuevo».
- **Sin cálculo (A12):** el navegador no decide si un cambio vale; lo dice la API (`sala_no_disponible`, `no_intercambiable`, `grupo_desconocido`), y se muestra su `mensaje`. Agrupar las reservas por texto es solo para mostrar: es la misma clave que usa la API.
- Tras un cambio o un deshacer, se piden los diagnósticos con la versión nueva: no sale «El horario o su predicción cambiaron». Las consultas abiertas (alumnos de un choque, combinaciones, reparto) se cierran porque eran de la versión anterior.
- Los cambios exigen la fotografía (`409 sin_fotografia`). Sin predicción, los botones se ven deshabilitados y la barra dice por qué, con el enlace a generarla.
- Textos importados, solo con interpolación.

### Propuestas de la sesión [PROP]
1. **Sin `CambiosService`.** La regla de `frontend/CLAUDE.md` dice que se cambia el horario con él, pero vive en `horario/`, depende de `PanelService` (la clase elegida en la semana) y A12 no deja importarlo desde `diagnosticos/`. Los pedidos van por `EdicionesService` (`escenario/`), como los de la 16d, y la página repite su forma de leer la respuesta: versión, conflicto `'version'` o `'incierto'` y falla. Subirlo a `escenario/` es la pregunta 1.
2. **En la distribución, solo la primera sugerencia de cada bloque tiene «Aplicar».** Las siguientes del mismo bloque suponen aplicada la anterior (la API las calcula en cadena, como la app antigua): aplicadas solas podrían pedir una sala que todavía no está libre. Se ven con «Después del cambio anterior de este bloque». Tras aplicar, la lista llega de nuevo y la siguiente queda primera.
3. **Sin confirmación al borrar,** como la app antigua: se puede deshacer y el botón dice cuántos borra.
4. **Las reservas se marcan por texto,** porque así las borra la API: una casilla por texto, con todos sus bloques y salas.
5. **Una barra al pie** (fija al bajar) dice lo que pasó con el último cambio: «Aplicado: <texto del pendiente>», «Se deshizo: <texto>», el error de la API, o que se perdió la respuesta. Ahí está «Deshacer (n)» y la cifra de cambios aplicados. Al aplicar, el foco pasa a ese aviso, porque el botón pulsado desaparece al llegar la lista nueva.
6. **«¿Otro tipo?» no tiene botón aquí.** La ficha dice que la 13c no entregó ese cambio, pero sí lo entregó (`actividad`). En la app antigua ese enlace no cambia nada: lleva a la clase en el detalle. Aquí ya lo hace el paralelo subrayado, y cambiar el tipo desde el detalle es de la 16e.
7. **Si se pierde la respuesta** (sin código), no se sabe si el cambio quedó: se dice eso y se ofrece cargar de nuevo, en vez de reintentar (propuesta 10 de la 16d).

### Preguntas para el equipo
1. ¿Se sube a `escenario/` la parte de `CambiosService` que no depende de la semana (pedir con la versión, distinguir conflicto y falla), para que Diagnósticos y el horario usen la misma? Toca `horario/`, por eso no entró aquí. Mientras tanto, `frontend/CLAUDE.md` dice que se cambia el horario solo con `CambiosService`, y Diagnósticos no lo cumple.
2. (Ya abierta) specs/otras-ediciones, pregunta 3: los bucles «Aplicar los n cambios» y «Cambiar las n cátedras y talleres».

## Criterios de aceptación
1. Dada una sugerencia de sala propia con predicción, cuando se pulsa «Cambiar a IBC 2-C», entonces va un cambio `sala` con la versión, la barra dice «Aplicado: …» y los diagnósticos se piden de nuevo con la versión nueva, sin «El horario cambió».
2. Dado un intercambio de distribución, cuando se pulsa «Aplicar», entonces va un `intercambio` con las dos clases y sus columnas.
3. Dados dos grupos fuera de la planilla y una reserva marcados, cuando se pulsa «Eliminar los 3 marcados», entonces va un solo `eliminarVarios` con los textos de los dos y de la reserva.
4. Dado un cambio aplicado, cuando se pulsa «Deshacer (1)», entonces va `…/deshacer` con la versión nueva y los diagnósticos se piden otra vez.
5. Dado un 409 de versión, entonces no cambia nada y se ofrece «Cargar de nuevo»; dado un 422 de la API, se ve su mensaje y los botones siguen.
6. Sin predicción, los botones no envían nada y la barra lleva a generarla.
7. **Caso límite:** la segunda sugerencia de distribución de un mismo bloque no tiene «Aplicar».

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` fuera del repositorio, levantar el backend y `npm start`. Generar `fixtures/diagnosticos-edicion/generar.py` e importarla; generar la predicción; abrir «Diagnósticos».
2. «Cambiar a IBC 2-C» de `BBB2002-02`: la sugerencia desaparece y la barra dice «Aplicado: BBB2002-02: Vi 1 - 2, sala Sala grande → IBC 2-C». En el horario, la clase está en IBC 2-C.
3. «Aplicar» del intercambio en Lu 13 - 14: el sobrecupo pasa a 0.
4. Marcar `ZZZ9999-1`, `AAA1001-3` y la reserva; «Eliminar los 3 marcados»: la sección queda vacía.
5. «Deshacer» tres veces: todo vuelve, y los diagnósticos están al día cada vez.
6. Con `fixtures/diagnosticos-demo` (la de la 16f): borrar fuera de la planilla y reservas, y deshacer.
7. Repetir a 1366×768 y a 390 px, y con el teclado.

## Entrega
- `npm test -- --watch=false`: 343 pruebas en verde (12 nuevas). `npm run build` sin avisos de tamaño.
- De punta a punta con el backend real (pasos 1 a 7), y capturas en `capturas/`.
- Revisión independiente: hecha (2026-12-18), abajo.

## Revisión
Revisión independiente (2026-12-18, Felipe Aguilera), sobre el cambio y el criterio de cierre de la ficha 16f3.

- **Se cumple:** tras aplicar y tras deshacer se piden los diagnósticos con la versión nueva y no queda «El horario cambió» (criterios 1 y 4); deshacer manda la versión vigente y dice qué se quitó; un 409 `version_desactualizada` deja todo como estaba y lo explica con el aviso fijo «El horario o su predicción cambiaron…» y «Cargar de nuevo»; un 422 muestra el `mensaje` de la API. Nada se calcula en el navegador: `primerasDelBloque` y `reservasPorTexto` solo agrupan lo que llega, y el texto de la barra es el `texto` del pendiente. Las columnas cuadran con la API: la sala propia ya viene en base 1 (`salas_libres`) y el destino de la distribución (`a`, base 0) se suma 1, como pide `salaDestino`.
- **H1 (corregido):** si mientras se aplicaba un cambio se abría una consulta (p. ej. «¿Qué pasa con los alumnos?») y el servidor la respondía con la versión nueva antes que al propio cambio, la página marcaba `cambiado`, y la respuesta del cambio no lo quitaba: quedaba «El horario cambió» y todos los botones bloqueados. `ponerEscenario` ahora pone `cambiado` en falso: la respuesta del cambio es la versión vigente. Prueba nueva, que falla sin la corrección.
- **H2 (corregido, menor):** «Deshacer» se veía activo mientras llegaban los diagnósticos nuevos, pero `editar` lo ignoraba sin decir nada. La barra recibe ahora `edicionBloqueada()`, como los botones de las secciones; la prueba de deshacer lo comprueba.
- **H3 (corregido, en el recorrido):** con un 409 de versión, el aviso «El horario o su predicción cambiaron…» sale arriba de la página, fuera de la vista de quien pulsó un botón más abajo, y la barra del pie (donde queda el foco) seguía con su texto neutro: los botones se ponían grises sin que se viera por qué. La barra recibe `cambiado` y dice «El horario cambió en otra ventana: no se aplicó nada…», con «Cargar de nuevo». La prueba del 409 lo comprueba.
- **Recorrido de punta a punta (revisión):** backend real y `ng serve`, con Playwright, a 1440×900, 1366×768 y 390 px: pasos 1 a 5 y 6 de «Verificación de punta a punta», «Cambiar a IBC 2-C» con el teclado. Cada `POST …/cambios` o `…/deshacer` sube la versión (3 a 8) y le sigue un `GET …/diagnosticos` con esa misma versión; nunca sale «El horario cambió»; tras tres «Deshacer» vuelven la sala propia, el intercambio (15 → 0) y los tres de fuera, y «Deshacer» queda sin envío. En el horario, `BBB2002-02` queda en IBC 2-C. Con dos pestañas, la segunda recibe el 409 y, tras «Cargar de nuevo», ve «Deshacer (1)». Con `diagnosticos-demo` sin predicción, «Eliminar» no envía y la barra lleva a generarla; con ella, borrar los 3 y deshacer. Sin errores en la consola.
- **Sin comprobar en la revisión:** los lectores de pantalla.
