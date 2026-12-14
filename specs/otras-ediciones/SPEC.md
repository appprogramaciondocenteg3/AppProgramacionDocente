# SPEC · Otras ediciones: tipo, A3, eliminar, intercambiar salas, cambiar sala y profesores

## Encargo
- Funcionalidad y responsable: Sesión 11b del motor (equipo, 2026-12-14). Rama `sesion-11b-otras-ediciones`.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **11b · Otras ediciones**, paridad.
- Tarjeta del tablero: «Motor · otras ediciones (R-EDI)».
- Usuario, situación concreta y decisión que necesita tomar: la coordinación abre una clase de la grilla y la corrige sin moverla de bloque: le cambia el tipo (cátedra → taller), pide o quita la sala A3, la cambia de sala en el mismo bloque, la elimina, intercambia las salas de dos clases del mismo bloque para bajar el sobrecupo, invierte el orden de los profesores (cátedra ↔ taller) o borra de una vez los cursos que no están en la planilla. Cada edición queda como cambio pendiente y se puede deshacer de a una.
- Estado: acordada en lo que reproduce el código antiguo (paridad). Las diferencias con el HANDOFF están en «Preguntas».
- Fecha y resultado de la revisión: pendiente (revisión en otro chat).

## Comportamiento actual y cambio solicitado
En la app de Sheets (`PF_App.html`), el panel de la clase elegida (`pintarDetalleClase`) ofrece «cambiar sala», «pedir/quitar A3», «cambiar a …» (tipo), «eliminar esta clase» e «invertir cátedra ↔ taller»; el panel de diagnósticos ofrece «Aplicar» en las sugerencias de distribución (mover a una sala libre o intercambiar) y de salas propias, y «Eliminar los marcados» en los cursos fuera de la planilla. Cada acción escribe en la grilla de la app, agrega un Cambio a `pendientes` y su entrada a `pilaDeshacer` (R-GUA-01), y rearma el catálogo (`reconstruir`). Solo `eliminarClase` cambia la fotografía.

Ejemplo (datos inventados): en Lu 3-4, `ZAB1001-1` (cátedra, sala IBC 2-1) pasa a taller. La grilla cambia la celda Actividad de esa sala y de su réplica; queda el Cambio `{tipo: "actividad", paralelo: "ZAB1001-01", fila: 4, columna: 4, actividad: "TALLER", verificado: 0, texto: "ZAB1001-01 en Lu 3 - 4: cátedra → taller"}`. Deshacer devuelve la grilla y el estado anteriores.

- **Se conserva:** el comportamiento de las 9 funciones, con sus rarezas, con igualdad exacta en vivo con Node.
- **Se cambia [PROP]:** como en la Sesión 11, sin globales ni mutación: reciben el «trabajo» y devuelven uno nuevo (`aplicar_cambio`, `deshacer` de `cambios/pendientes.py`).
- **Fuera de esta entrega:** reglas nuevas (clave protegida y laboratorio en dos salas, V-07/V-24: RC2; reservas como bloqueo, V-21: RC4); `pfIntercambiarCeldas_` sigue «no migrar» (escribe en la hoja); los bucles de la interfaz «Aplicar los n cambios» (`aplicarDistribucionTodas`, `aplicarTodasSalas`) y lo que pinta; la API (13c) y la pantalla (16e).

## Datos e interfaces
Módulo nuevo `backend/motor/cambios/ediciones.py` (`pendientes.py` ya tiene 307 líneas); todo se importa desde `motor.cambios`. Lógica pura: no lee archivos ni muta lo que recibe.

Parámetros comunes (mapeo de globales como en specs/cambios):

| Global del navegador | Parámetro |
|---|---|
| `mov.entrada` | `entrada`: la entrada del catálogo (`fila`, `columna` base 0, `bloque`, `sala`) |
| `mov.paralelo` | `paralelo` (id normalizado, «ZAB1001-01») |
| `mov.idBloque` | `entrada["bloque"]` (la app los iguala al elegir la clase) |
| `salasInfo[c].nombre` | `nombres_sala` de la grilla **cargada** (H5 de la revisión 11) |
| `mov.salasMismoBloque` | `salas_mismo_bloque(grilla, entrada, config)` |
| `marcadosFuera` | `marcados`: lista de claves marcadas |
| `filasPrediccion()`, `cfg`, `ctx.busquedaLocal`, `R()` | `prediccion`, `config`, `trabajo["busquedaLocal"]`, `trabajo["replicas"] \|\| 1` |

| Función | Origen | Cambio (claves en el orden de JS) | Entrada de deshacer |
|---|---|---|---|
| `cambiar_tipo(trabajo, config, entrada, paralelo, tipo)` | `cambiarTipo` | `{tipo: "actividad", paralelo, fila, columna, actividad, verificado: 0, texto}` | `{celdas (clase y réplica), estado}` |
| `alternar_a3(trabajo, entrada, paralelo, nombres_sala)` | `alternarA3` | `{tipo: "a3", paralelo, verificado: 0, texto}` | `{celdas (la clase), estado}` |
| `eliminar_clase(trabajo, config, prediccion, entrada, paralelo)` | `eliminarClase` | `{tipo: "eliminar", paralelo, fila, columna, verificado: null, limpiar, texto}` y, si era la última clase, `{tipo: "foto", codificada, replicas, busquedaLocal, texto}` | `{nPendientes: 1 o 2, celdas, estado, fotografia (copia), bloquesFoto}` |
| `eliminar_varios(trabajo, grupos, marcados)`; `eliminar_fuera(trabajo, config, marcados)` | `eliminarFuera` | `{tipo: "eliminarVarios", verificado: null, celdas: [{fila, columna, paralelo}], limpiar, texto}` | `{nPendientes: 1, celdas, estado}` |
| `intercambiar_salas(trabajo, op, nombres_sala)` | `intercambiarSalas` | `{tipo: "intercambio", verificado: 0, formatos, texto}` | `{celdas (las dos salas), estado}` |
| `aplicar_cambio_sala(trabajo, config, entrada, paralelo, columna, nombres_sala)` | `aplicarCambioSala` | sin `tipo`: `{paralelo, fila, columna, destino, columnaDestino, reubicar: false, formatos, reubicados: 0, verificado: 0, texto}` | `{celdas (origen, destino y réplica), estado}` |
| `salas_mismo_bloque(grilla, entrada, config)`; `cambiar_sala(trabajo, config, entrada, paralelo, sala, nombres_sala)` | `abrirCambioSala`, `cambiarSala` | el de `aplicar_cambio_sala` con `sala["columna"] − 1` | ídem |
| `invertir_profesores(trabajo, config, paralelo)` | `invertirProfesores` | `{tipo: "profesores", paralelo: textoParalelo(p), texto: nuevo, verificado: 0, descripcion}` | `{celdas (todas las clases del paralelo), estado}` |
| `se_puede_invertir(recursos, paralelo)` | condición del botón en `pintarDetalleClase` | — | — |

`grupos` es la salida de `diagnosticos.fuera_de_planilla` (en el modo que use quien llama: así la RC4 borra en lote con los grupos de su modo `"v21"`); `eliminar_fuera` la arma con el catálogo de la grilla del trabajo en el modo `"antiguo"`. `op` es una operación `intercambio` con la forma de `diagnosticos.sugerencias_distribucion` (`{id, a: {e, de}, b: {e, de}}`). Fila y columna de los Cambios van en base 1, como en el original. Produce el motor; consumen la API (13c) y las pantallas 16e y 16f.

## Funciones antiguas que cubre
Filas de `docs/INVENTARIO.md` (todas de `PF_App.html`, hoy «pendiente (UI)»; el panel sigue siendo interfaz): `alternarA3` (l. 965), `eliminarFuera` (1259), `aplicarCambioSala` (2024), `cambiarSala` (2038), `intercambiarSalas` (2262), `cambiarTipo` (2334), `eliminarClase` (2358), `invertirProfesores` (2396), `abrirCambioSala` (2415). Quedan como están: `pfIntercambiarCeldas_` («no migrar»), `aplicarOpDistribucion`, `aplicarDistribucion`, `aplicarDistribucionTodas`, `aplicarSugerenciaSala`, `aplicarTodasSalas` (interfaz: llaman a las de arriba y rearman; las pruebas en vivo las usan como referencia).

## Reglas y decisiones abiertas

### Reglas portadas (obligatorias, [OBS])
- **R-EDI-01** cambiar de sala: `salas_mismo_bloque` = `salas_libres(grilla, fila, −1, Est. de la clase, config)` (R-MOV-07); `aplicar_cambio_sala` mueve con `mover_en_grilla` en la misma fila (R-MOV-08: la A3 viaja, la réplica acompaña o se quita); no reparte alumnos ni cambia la fotografía; `reubicados` 0. Texto: «P: Lu 3 - 4, sala A → B» + nota de la réplica, con `A = nombres_sala[c] || entrada.sala` y `B = nombres_sala[cd] || ''`.
- **R-EDI-02** cambiar tipo: escribe `tipo` en Actividad de la clase y de su réplica (`columna_replica`); no cambia la fotografía. Texto: «P en Lu 3 - 4: antes → después» con los nombres de `PF_NOMBRE_ACTIVIDAD` en minúsculas; si el tipo anterior no es uno de los 4, su texto en mayúsculas en minúsculas, o «sin tipo».
- **R-EDI-03** eliminar: borra Curso, Actividad, Profesores y Est. (la Sala queda) de la clase y de su réplica; rearma el catálogo y reparte de nuevo a todos (`repartir_de_nuevo`). Si al paralelo no le quedan clases agrega el cambio `foto` y la entrada quita 2 pendientes. `limpiar` = `[[fila+1, columna+1], …]`.
- **R-EDI-04** A3: si la celda Sala pide A3 (`es_a3_celda`), escribe `nombres_sala[c] || ''`; si no, `A3*`. Solo la clase (la réplica no). Texto «P en Lu 3 - 4: pide la sala A3» / «ya no pide la sala A3».
- **R-EDI-05** invertir: la primera clase del paralelo (en el orden del catálogo, réplicas incluidas) que no es ayudantía y tiene profesor da los nombres (`split(",")`, `trim`, sin vacíos); con menos de 2 no hace nada. `nuevo` = segundo, primero y el resto; se escribe en Profesores de **todas** las clases del paralelo (en las ayudantías, entre paréntesis). El botón (`se_puede_invertir`) aparece solo si `pfProfesorDelParalelo_` tiene cátedra y taller y algún tipo con otra lista de profesores.
- **Intercambio de salas** (R-DIA, distribución): cambia los desplazamientos 0, 1, 2 y 4 de las dos salas de la fila (la Sala y su marca A3 se quedan); `formatos` `[[f+1, c1+1, f+1, c2+1]]`; texto «Lu 3 - 4: P y Q intercambian sala (A ↔ B)».
- **Eliminar varios** (R-DIA-07): las claves marcadas que siguen en `grupos`, en el orden de `Object.keys` (el de marcado: las claves son textos de Curso que se normalizan como paralelo, nunca números; el motor igual ordena como JS); limpia 0, 1, 2 y 4 de cada celda; la fotografía no cambia (no estaban en la simulación). Texto «Se eliminan de la grilla n curso(s) que no están en la planilla (k1, k2, k3, k4…)». Sin claves, no hace nada.
- **R-GUA-01**: todas usan `aplicar_cambio` y se deshacen con `deshacer` (sin cambios en esa función).

### Rarezas que se reproducen [OBS]
- `alternarA3` no toca la réplica: la réplica conserva su marca. `cambiarTipo` y `eliminarClase` sí la tocan.
- `eliminarClase`: las dos ramas dejan la misma fotografía, el mismo estado y los mismos `bloquesFoto` (las dos reparten con el catálogo rearmado, la misma semilla y la misma configuración); solo cambia el Cambio `foto` y `nPendientes`. `verificado` es `null` (no se calcula). La entrada guarda una **copia** de la fotografía.
- `eliminarClase` de una clase réplica (si `mov.entrada` es la réplica) borra solo esa sala: `columna_replica` mira `rep.real` desde la columna elegida.
- `eliminarVarios`: el `paralelo` de cada celda es el texto de Curso de la **primera** celda de deshacer con su fila y columna (si una celda se repite, la primera). Una clave de `marcados` que es clave del prototipo y no está en `grupos` haría fallar a JS (`grupos[k].celdas`): inalcanzable, `NotImplementedError`.
- `aplicarCambioSala` toca la réplica una sola vez (misma fila) y no rearma el catálogo: el rearme es de `cambiarSala` y de la interfaz (`contexto_de_trabajo` en el motor).
- `invertirProfesores` no mira el tipo de profesor ni la condición del botón: con «A, B, C» da «B, A, C».
- `intercambiarSalas` intercambia también Est.; con una celda corta (fila más corta que la sala) escribe `undefined` (`None`) y alarga la fila.
- Textos con `pfEtiquetaBloque_` y `toLowerCase`/`toUpperCase` de JS (iguales a los de Python para estos textos).

### Decisiones de traducción [PROP, Sesión 11b]
- `cambiar_tipo` con un tipo que no es uno de los 4 lanza `ValueError` antes de escribir. En JS la grilla queda escrita y luego `PF_NOMBRE_ACTIVIDAD[t].toLowerCase()` lanza `TypeError`; la interfaz nunca lo ofrece. Como el motor no muta, el trabajo queda igual.
- `eliminar_varios` recibe los grupos ya calculados para que la RC4 elija el modo; `eliminar_fuera` es el atajo del modo antiguo.
- `se_puede_invertir` es la condición de la interfaz, extraída porque la API (13c) la necesita para no ofrecer una edición que la app no ofrecía.

### Preguntas para Ignacio o el equipo
1. (Ignacio, R-EDI-05) El HANDOFF dice que invertir se puede «solo si el paralelo tiene taller y cátedra y taller tienen profesores distintos». En el código esa condición solo decide si se muestra el botón; la función invierte cualquier lista de 2 o más nombres, también con 3 («A, B, C» → «B, A, C»). ¿Con 3 profesores es correcto mover solo los dos primeros? Se conserva el comportamiento actual.
2. (Ignacio, R-EDI-04) El HANDOFF dice que quitar A3 devuelve la fórmula `=D$1` o el texto del tipo: eso pasa al **guardar** (`marcasA3Cambiadas`); dentro de la app se escribe el nombre de la sala (o nada). Además, pedir A3 no marca la réplica, aunque cambiar el tipo o eliminar sí la tocan. ¿La réplica debería pedir A3 junto con su clase? Se conserva el comportamiento actual.
3. (Equipo, 13c) Los bucles «Aplicar los n cambios» (`aplicarDistribucionTodas`, hasta 300, y `aplicarTodasSalas`, hasta 500) se quedan en la interfaz o la API; ¿se ofrecen en la versión web? No cambia la paridad.

## Criterios de aceptación
- Dada una grilla inventada con réplica S4 → S3 y marcas A3, cuando se aplica una cadena al azar de las ediciones (y movimientos) y después se deshace todo, entonces en cada paso la grilla, la fotografía, el estado, `bloquesFoto`, los pendientes y la pila completa son iguales a los de `PF_App.html` en Node (`json_js`, con orden de claves), y al final el trabajo es el inicial.
- Dada la grilla de diagnósticos (excluidas, PISCIS, sobrecupo), cuando se aplica la primera sugerencia de distribución de tipo intercambio, la primera de sala propia y se eliminan los cursos fuera de la planilla, entonces el resultado es el de `aplicarDistribucion(k)`, `aplicarSugerenciaSala(k)` y `eliminarFuera()`.
- Caso límite: dada la última clase de un paralelo, cuando se elimina, entonces quedan los cambios `eliminar` y `foto`, y deshacer quita los dos.
- Caso límite: dado un paralelo con un solo profesor, `invertir_profesores` no cambia nada.

## Verificación de punta a punta
Sin interfaz todavía: `cd backend && pytest tests/test_ediciones.py tests/test_ediciones_vivo.py`. Las pruebas en vivo cargan `PF_App.html` con `tools/paridad/cargar-cliente.js` (opción `ediciones`, fixture `legacy_ediciones`) sin tocar `legacy/`. Cuando exista la pantalla (16e), la coordinación abre el escenario B, cambia una cátedra a taller, pide A3, la elimina y deshace los tres cambios.

## Entrega
Sesión 11b, 2026-12-14, rama `sesion-11b-otras-ediciones`.

- **Código:** `backend/motor/cambios/ediciones.py` (296 líneas), reexportado en `motor.cambios`: `cambiar_tipo`, `alternar_a3`, `eliminar_clase`, `eliminar_varios`, `eliminar_fuera`, `intercambiar_salas`, `aplicar_cambio_sala`, `salas_mismo_bloque`, `cambiar_sala`, `invertir_profesores` y `se_puede_invertir`. Usa las `aplicar_cambio` y `deshacer` de la Sesión 11 sin cambiarlas; ningún otro módulo del motor cambió. Los diagnósticos se importan dentro de las funciones (import circular con `cambios.grilla`).
- **Paridad (en vivo con Node, `json_js` con orden de claves):** `tools/paridad/cargar-cliente.js` con la opción `ediciones` (fixture `legacy_ediciones`). En `test_ediciones_vivo.py`: 5 cadenas de 14 ediciones al azar sobre grillas con réplica S4 → S3, A3 y profesores dobles (tipo, A3, eliminar, cambiar sala, invertir, mover, deshacer), 3 cadenas de 16 sobre las grillas de diagnósticos (además eliminar los de fuera, `aplicarDistribucion(k)` con mover e intercambio y `aplicarSugerenciaSala(k)`), 2 con filas cortas, y casos dirigidos: eliminar la última clase (cambios `eliminar` + `foto`, deshacer quita 2), eliminar fuera en el orden de marcado con «…», una clave que ya no está y un solo curso, tipo anterior desconocido o vacío con R 0 y `None`, y la condición del botón de invertir. Cada cadena termina deshaciendo todo; en cada paso grilla, fotografía, estado, `bloquesFoto`, pendientes y **la pila entera** son iguales a los de `PF_App.html`; con filas completas el último paso es el inicial. Una prueba cuenta que las cadenas pasan por los 9 tipos de cambio y los casos raros (réplica eliminada, tipo de la réplica, A3 quitada, invertir sin cambio).
- **Sin Node (`test_ediciones.py`):** nada muta lo recibido y deshacer devuelve el trabajo anterior; tipo inválido; `eliminar_varios` sin marcados, con claves que no están, con clave del prototipo y con los grupos de otro modo; invertir con un nombre, con un paralelo inexistente y con 3 nombres (y espacios y vacíos); el cambio de sala no toca la fotografía.
- **Mutaciones a mano:** 17; 16 detectadas (2 tras agregar el caso del tipo desconocido y R 0) y 1 equivalente (el paralelo de `eliminarVarios` desde la última celda de deshacer en vez de la primera: las celdas de los grupos no se repiten).
- **Verificado:** `pytest` 930 en verde (905 + 23 nuevas + 2 de `test_motor_puro` por el módulo nuevo; Linux, Python 3.13.18, Node 22.23.5); runTestsPF 292/0; `comparar-handoff.js` 112/112; `generar-esperados.js` sin cambios; `legacy/` y `tools/paridad/esperados/` sin cambios (G-11 igual).
- **Revisión:** pendiente, en otro chat (solo el cambio, el original y el criterio de paridad).
