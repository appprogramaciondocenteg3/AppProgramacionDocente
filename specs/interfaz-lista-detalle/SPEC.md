# SPEC — interfaz-lista-detalle: la lista lateral y el detalle de una clase

## Encargo
- Funcionalidad y responsable: elegir qué se ve en la semana (asignaturas, profesores, salas) y ver el detalle de una clase. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md`: **16c** · tipo interfaz.
- Tarjeta del tablero: [completar].
- Usuario, situación concreta y decisión que necesita tomar: la coordinación tiene la semana cargada, con cientos de clases. Quiere mirar un semestre, un profesor o una sala, saber en qué bloques chocan los alumnos y por qué una clase es un problema, para decidir cuál conviene mover.
- Estado: acordada (plan aprobado el 2026-12-16). Lo marcado [PROP] es propuesta.
- Fecha y resultado de la revisión: 2026-12-16, revisión independiente (sección «Revisión»): 7 hallazgos, ninguno grave; H1 a H6 corregidos, H7 anotado en el pedido 4. El mismo día, segunda revisión independiente: 10 hallazgos, ninguno alto, todos corregidos o declarados.

## Comportamiento actual y cambio solicitado
- [OBS] `pintarLateral` (PF_App.html:1055) muestra tres pestañas. `aplicarFiltros` (PF_App.html:628) combina carrera, tipo y semestre y rehace las marcas (R-UI-02). Al cargar se marca el primer semestre.
- [OBS] `clasesVisibles` (PF_App.html:1392): se ve una clase si está marcada su asignatura, su profesor o su sala.
- [OBS] `pintarGrilla` (PF_App.html:1446): cada clase es un botón; su asignatura aparece en un `title`. El bloque muestra los alumnos con choque entre las clases visibles, los pares del mismo semestre y la clave protegida.
- [OBS] `pintarDetalleClase` (PF_App.html:2705): bloques del paralelo, horas, profesor, choques del bloque y reparto.
- **Se conserva:** esas reglas, la unión de las tres pestañas, los colores y el orden.
- **Cambia:**
  - El nombre de la asignatura se lee también con teclado y en pantalla táctil. Un `title` solo aparece con puntero.
  - Los pares del mismo semestre se abren en el bloque, en lugar de ir en un `title`.
  - El detalle es de solo lectura: no calcula destinos ni edita.
  - «Les chocaría» se muestra en alumnos y no en porcentaje, para no calcular aquí [PROP].
  - La sigla del profesor marcado se ve siempre; antes, solo con más de uno marcado [PROP].
  - De cada sala se dice su capacidad, como antes, y cuántas clases tiene; antes, cuántos de los 35 bloques ocupa [PROP].
  - El detalle dice quién dicta el paralelo, también en una ayudantía, como antes. Si a una actividad le falta profesor, dice a cuál; antes no lo decía [PROP].
  - Las secciones de la lista se pliegan, pero al cambiar de pestaña vuelven abiertas; antes se recordaban. Carrera, Tipo y Semestre ya no se pliegan [PROP].
  - Un profesor marcado que no tiene sigla sale con su nombre completo; antes, con sus iniciales [PROP].
  - Con Propias y Prestación marcadas, la descripción nombra las dos; antes, ninguna [PROP].
  - Los profesores y las salas se desmarcan en su pestaña; antes había además un «× quitar» sobre la semana [PROP].
- **No está todavía:** en el detalle, los choques de malla de la clase con cuántos alumnos llevan ambas (`textoChoqueMalla`, 16f: los entrega `GET …/diagnosticos/malla`); en la semana, Génesis libres, «Alumnos con clase» (`alumnosConClase`) y la combinación (16f). El detalle de un curso de servicio no trae reparto: la API responde `reparto: null`.
  - La réplica se anota junto a su sala siempre; la app antigua no la anotaba si la clase se veía solo por su sala [PROP].
- **Fuera de esta entrega:** mover, sugerencias y salas del bloque (16d); editar y asignar paralelos sin horario (16e); diagnósticos, combinaciones, «A3 pedida n veces» y malla de todo el horario (16f); tabla de horarios y copiar la semana (16g); parámetros (16h).

## Datos e interfaces
Produce: `backend/app/escenarios/` (specs/escenario-consultas). Consume: `frontend/src/app/escenario/` y `frontend/src/app/horario/`.

| Ruta | Cuándo se pide | Qué se usa |
|---|---|---|
| `GET /escenarios/{id}` | Al abrir | Además de lo de la 16b: `asignaturas`, `profesores`, `bloquesProtegidos`, `salas[].nombreVisible`, `capacidad` y `pool`, y `texto`, `pideA3`, `salaVisible`, `columnaReal` y `profesores` de cada entrada |
| `POST …/choques` | Al cambiar las clases visibles o la versión | `{clases: [{fila, columna}]}` sin réplicas → `replicas`, `bloques` |
| `POST …/analisis` | Al elegir una clase, con predicción | `{paralelo, bloque, fila, columna}` → `replicas`, `analisis` |

**Unidades.** La interfaz divide por `replicas` y solo da formato:

| Se divide por `replicas` | Se muestra tal cual |
|---|---|
| `bloques[].alumnosConChoque` | `fotografia.resumen` (ya dividido) |
| `analisis.inscritos`, `alumnosConChoque`, `bloquesParalelo[].alumnosConChoque`, `conflictos.filas[].alumnos` | `diagnosticoReparto` (frase ya dividida) |
| `reparto.total` y `filas[].alumnos`, `chocarian`, `leConviene`, `causas[].alumnos` | `reparto.filas[].ventanas` (promedio), `horasMalla` (horas) |

Ejemplo (`fixtures/importacion-a`, R = 20): `CCC3003-01` trae `inscritos: 60` y `alumnosConChoque: 20`; se ve «3 alumnos esperados» y «1» con choque. El bloque Martes 3 - 4 trae `alumnosConChoque: 20`; se ve «1».

**Errores**

| Respuesta | Qué ve la persona |
|---|---|
| Sin predicción | Los datos básicos de la clase y un aviso para generarla. No se pide el análisis. Los choques de malla sí se ven |
| 409, 404, 500, 503, sin conexión u otra forma, en los choques | El mensaje sobre la semana y «Reintentar». La semana sigue |
| Los mismos, en el análisis | El mensaje en el detalle y «Reintentar». Los datos básicos siguen |
| Otra `version`, o 422 porque la clase ya no está | «El horario o su predicción cambiaron» y «Cargar de nuevo», fijo arriba, y lo mismo en el detalle. La respuesta se descarta |
| La predicción no está al día (`replicas: null` con fotografía) | Lo dice en las cifras y sobre la semana, y vuelve a ofrecer «Generar predicción». El aviso de las cifras se mantiene al cambiar lo visible. Se sabe con los primeros choques: si se abre sin ninguna clase a la vista, todavía no se avisa |

### Pedidos a la 13c (no se cambió el backend)
1. **`salas[].genesis`.** Sin él no se separan Génesis y Propias (R-UI-02). La lista usa dos grupos: «Salas» y «Salas que se piden» (`pool`, PISCIS en la app antigua). `GET …/salas-libres` ya trae `genesis`, pero solo de las salas libres de un bloque.
2. **Tipo de cada profesor** (planta o agregado, `tipoProfesor`). Sin él no hay «Marcar planta» ni «Marcar agregados» (R-UI-02).
3. **Bloques donde un profesor no puede** (`pfPuedeEnBloque_`). Sin ellos no se rayan los bloques del profesor marcado (R-UI-01).
4. **Análisis sin destinos.** `POST …/analisis` siempre calcula las sugerencias y esta pantalla no las usa. Con 1800 alumnos simulados (escenario B, 200 réplicas, en un PC) tarda cerca de 0,45 s, y 0,02 s si se omiten (0,35 y 0,02 s en la segunda revisión). Con 25 740, las sugerencias solas tardaron 11,8 s (revisión de la 13b2). Mientras tanto, la pantalla muestra primero los datos básicos y avisa que está calculando. Cancelar el pedido no detiene el cálculo en el servidor, así que recorrer varias clases seguidas encola análisis (revisión, H7). Pedido: una opción para omitirlas.

## Funciones antiguas que cubre

| Función | Origen | Destino | Estado al cerrar |
|---|---|---|---|
| `asignaturasConHorario`, `asignaturasDelSemestre`, `semestresDisponibles` | PF_App.html:541 | `horario/filtros.ts` | portada (UI) |
| `carrerasDisponibles`, `deLasCarreras`, `esDeOtrasEscuelas`, `grupoTipo`, `delTipo`, `aplicarFiltros` | PF_App.html:608 | `horario/filtros.ts` | portada (UI) |
| `alternarTipo`, `alternarSemestre`, `alternarCarrera`, `alternarAsignatura`, `limpiarAsignaturas`, `buscarAsignatura`, `plegar`, `tituloPlegable`, `pestana` | PF_App.html:593 | `horario/lista-lateral` | portada (UI) |
| `elegirProfesor`, `ningunProfesor`, `estaMarcado`, `alternarSala`, `ningunaSala`, `profesores` | PF_App.html:938 | `horario/filtros.ts` y `lista-lateral` | portada (UI) |
| `descripcionVista`, `salaVisible`, `enlaceClase`, `irAClase`, `htmlReparto` | PF_App.html:1355 | `horario/` | portada (UI) |
| `cargar` | PF_App.html:343 | `horario.ts` | en parte: el primer semestre marcado; faltan los cambios desde la última vez |
| `pintarLateral` | PF_App.html:1055 | `lista-lateral` | en parte: faltan los paralelos sin horario (16e), la tabla (16g), Génesis y planta o agregados (pedidos 1 y 2) |
| `pintarGrilla` | PF_App.html:1446 | `semana` | en parte: faltan los bloques rayados (pedido 3); Génesis libres, «Alumnos con clase», la combinación y la A3 repetida (16f); y los modos mover y asignar |
| `pintarDetalle`, `pintarDetalleClase`, `elegirClase` | PF_App.html:2556 | `detalle-clase` | en parte: lo que entrega `POST …/analisis`. Faltan los choques de malla de la clase (16f), los destinos (16d) y las ediciones (16e) |

## Reglas y decisiones abiertas
Obligatorias:
- Sin cálculo en el navegador. Filtrar y contar las clases de una lista es de la interfaz; contar alumnos o choques, no.
- Textos del archivo importado, solo con interpolación.
- Una respuesta que ya no corresponde a lo visible no se muestra.

Propuestas [PROP]:
- **Disposición.** Desde 1280 px, tres columnas (con menos, el id de cada clase se parte en varias líneas; uno de tres partes, como `FIN100-14-01`, recién cabe cerca de 1340 px): lista, semana y detalle. Con menos ancho, la lista va arriba, plegada tras «Elegir qué se ve», y el detalle es una hoja fija abajo que deja ver la semana. En celular, cada botón de día dice cuántas clases tiene.
- **Foco.** Al elegir una clase pasa al título del detalle; al cerrar (botón o Esc) vuelve a la clase. Esc lo cierra desde cualquier parte, menos desde la caja de buscar; si el foco estaba fuera del detalle, se queda ahí.
- **Clase elegida.** Con el detalle abierto, las clases de ese paralelo siguen en la semana aunque no pasen los filtros, como `clasesVisibles` (PF_App.html:1396) [OBS]. La descripción lo dice: «además, CCC3003-01» [PROP].
- **Nombre de la asignatura.** Va dentro del botón de la clase: siempre lo lee un lector de pantalla. Con puntero o foco aparece en un recuadro, que Esc cierra. En pantalla táctil y en celular se ve siempre. Si no hay nombre, va el texto original de la celda.
- **Semestres que no son un número** (pueden venir así en CursosYProfes): van después de los números, y el primero al abrir es siempre el número menor.
- **Sin semestres en la planilla**, al iniciar se marcan todas las asignaturas: si no, la semana partiría vacía. «Todas» marca las del semestre completo.
- **«Cargar de nuevo»** conserva los filtros. Abrir otro escenario los reinicia.
- **Salas.** La lista omite una sala cuyas clases son todas réplicas: va con su sala real.
- **Enlaces del detalle.** Si la clase enlazada no está a la vista, se marca su asignatura, como `irAClase` [OBS].
- **Celdas excluidas.** La lista plegada se mantiene bajo la semana hasta la 16f. Aclara que no depende de los filtros, numera las salas repetidas y separa los dos motivos.
- **Espera de los choques:** 300 ms sin cambios antes de pedirlos. Las cifras anteriores se borran de inmediato.

Textos de la API que adelantan la 16d: la advertencia de un paralelo sin profesor dice «Elige quién lo dicta para revisarlo», y aquí no se puede elegir. Se muestra tal cual; la 16d agrega la opción. Esa advertencia sale también si solo a una actividad le falta profesor (regla del motor): por eso el detalle dice a cuál.

Preguntas nuevas: ninguna para Ignacio.

## Criterios de aceptación
1. Dado `fixtures/importacion-a/planilla.xlsx` importado, cuando se abre `/horario`, entonces está marcado el semestre 1 y se ven solo las clases de `AAA1001`.
2. Dado ese escenario, cuando se marca además el semestre 3, entonces se ven también las de `CCC3003`; cuando se marca la carrera INF, quedan solo las asignaturas de INF de esos semestres.
3. Dado ese escenario con predicción y los semestres 3 y 5 a la vista, entonces Martes 3 - 4 dice 1 alumno con choque.
4. Dado ese escenario con predicción, cuando se elige `CCC3003-01` en Martes 3 - 4, entonces el detalle dice «Cálculo Inventado», 3 alumnos esperados y 1 con choque, con `EEE5005-01`.
5. Dado ese escenario sin predicción, cuando se elige una clase, entonces se ven sus datos básicos y el aviso de generar la predicción, sin pedir el análisis.
6. Dados varios cambios de filtro seguidos, entonces sale un solo pedido de choques, y una respuesta atrasada no se muestra.
7. Dado solo el teclado, cuando se llega a una clase, entonces se lee el nombre de su asignatura; Enter abre el detalle y Esc vuelve a la clase.
8. **Caso límite:** dado un profesor, una sala y un texto de celda con `<img src=x onerror=…>`, entonces se lee ese texto y no se crea ninguna imagen.
9. Dado un ancho de 375 px, entonces la página no se desplaza hacia el lado, la lista parte plegada y el detalle se abre sobre la parte baja.

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` en una carpeta fuera del repositorio, levantar el backend (`backend/CLAUDE.md`) y `npm start` en `frontend/`.
2. En `http://localhost:4200`, importar `fixtures/importacion-a/planilla.xlsx`, elegir «Ver la semana» y generar la predicción.
3. Marcar los semestres 3 y 5 y comparar Martes 3 - 4 con `POST …/choques`. Elegir `CCC3003-01` ahí y comparar con `POST …/analisis`, dividiendo por `replicas`.
4. Repetir en 375 px de ancho.

## Entrega
- **Dónde:** `frontend/src/app/horario/` (`filtros.ts`, `lista-lateral`, `detalle-clase`, y cambios en `horario` y `semana`) y `frontend/src/app/escenario/`. `backend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- **Pruebas:** 202 (104 nuevas, casi todas en `lista-detalle.spec.ts`), con respuestas simuladas. `pytest`, sin cambios: 1492 pasan y 1 se salta. Compilación y Prettier, bien.
- **Contra la app antigua:** los filtros, las clases visibles y los profesores coinciden con las funciones originales de `PF_App.html` ejecutadas en Node, en 39 000 comparaciones con datos al azar.
- **De punta a punta** (Edge sin ventana, `fixtures/importacion-a`): importar, predecir y comparar con la API. Iguales el semestre inicial, los choques por bloque y el detalle de las 15 clases. `CCC3003-01` en Martes 3 - 4: 60 y 20 alumnos simulados, entre 20 réplicas, 3 y 1. Cinco clics seguidos en los filtros hacen un pedido. Sin desplazamiento lateral a 375 px ni errores en la consola.
- **Capturas** (`capturas/`): escritorio a 1280 px (al abrir, el nombre al pasar el puntero y el detalle) y celular a 375 px (la semana, la lista y el detalle).
- **Sin comprobar:** la planilla real, un lector de pantalla real y un celular real. `fixtures/importacion-a` no tiene choques de malla ni réplicas que den decimales: se miraron con una respuesta simulada en el navegador.

## Revisión

**2026-12-16, revisión independiente** (un agente sin el contexto de la sesión, sobre la copia de trabajo, con 52 errores a propósito en una copia aparte). Las divisiones por réplicas se contrastaron campo a campo con el backend: bien. Ningún texto importado sale de la interpolación.

| # | Gravedad | Hallazgo | Resultado |
|---|---|---|---|
| H1 | Media | Si el horario cambió, el aviso quedaba fuera de la vista y la semana parecía no tener choques | **Corregido:** el aviso queda fijo arriba y también sale en el detalle |
| H2 | Baja-media | «Desmarcar todos» perdía el foco del teclado, y también una asignatura que sale de la lista al desmarcarla | **Corregido** |
| H3 | Baja-media | Un semestre que no es un número desordenaba los demás y podía quedar marcado al abrir | **Corregido** |
| H4 | Baja | Si los choques respondían antes que la predicción, quedaba un «El horario cambió» falso | **Corregido** |
| H5 | Baja | Pulsar de nuevo la clase elegida no llevaba al detalle | **Corregido** |
| H6 | Baja | Con la predicción desactualizada no había cómo generarla otra vez | **Corregido**. Hoy la API regenera sola; importará con la 13c |
| H7 | Baja | Cada clase que se pulsa pide su análisis, aunque se pase a otra | **Anotado** en el pedido 4 a la 13c |

También encontró diferencias con la app antigua sin declarar («Comportamiento actual», corregidas o anotadas) y 29 errores a propósito que las pruebas no detectaban, algunos sin efecto visible. Se agregaron pruebas para los que importan: cifras y errores de la clase anterior, réplicas distintas de 20, orden de los semestres, nombres con Ñ y «la primera clase» de un paralelo.

**2026-12-16, segunda revisión independiente** (otra sesión, sin dar por bueno lo anterior; unos 90 errores a propósito en una copia, 264 cifras del detalle contra la API con dos planillas inventadas y 51 396 comparaciones de los filtros con `PF_App.html`). Las réplicas, los filtros, los pedidos, los errores de la API, el teclado, 375 px y el HTML inyectado: bien.

| # | Gravedad | Hallazgo | Resultado |
|---|---|---|---|
| R1 | Media | Este SPEC decía que la API no entrega la capacidad de las salas, y sí la entrega: faltaba en la lista y en el detalle | **Corregido** |
| R2 | Media | El detalle de una ayudantía no decía quién dicta el paralelo | **Corregido:** sale del `profesores` de cada clase del paralelo, así que se ve también sin predicción |
| R3 | Media | 26 errores a propósito sin detectar, dos de ellos dividir por 20 fijo | **Corregido:** de unos 115 errores a propósito (28 sobre el código nuevo) queda uno sin detectar, sin efecto visible: comparar el id del escenario en `pedidoChoques`, porque al cambiar de escenario los datos pasan antes por `null` |
| R4 | Media | Entre 1100 y 1280 px el id de las clases se partía en dos o tres líneas | **Corregido:** tres columnas desde 1280 px |
| R5 | Baja | HOJA-DE-RUTA decía 98 pruebas y que faltaban la lista y el detalle | **Corregido** |
| R6 | Baja | Diferencias con la app antigua sin declarar | La clase elegida vuelve a quedar en la semana al filtrar. Las demás, **declaradas** en «Comportamiento actual» |
| R7 | Baja | «Profesor X» junto a «Este paralelo no tiene profesor asignado» | **Corregido:** dice a qué actividad le falta. La frase es del motor y no cambia |
| R8 | Baja | El aviso de predicción desactualizada desaparecía con cada filtro, y el detalle quedaba sin cifras ni mensaje si respondía antes que la predicción | **Corregido** |
| R9 | Baja | Unos choques con otra forma rompían la semana o daban «NaN» | **Corregido:** se validan y sale el error |
| R10 | Baja | Esc solo cerraba el detalle con el foco dentro, y el aviso decía que el horario cambió aunque solo cambiara la predicción | **Corregido** |
