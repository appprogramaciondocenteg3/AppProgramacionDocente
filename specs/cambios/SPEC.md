# SPEC · Cambios: mover en la grilla, verificación completa, deshacer y paralelo nuevo

## Encargo
- Funcionalidad y responsable: Sesión 11 del motor (equipo, 2026-12-11). Rama `sesion-11-cambios`.
- Tarjeta del tablero: «Motor · cambios (G-11)».
- Usuario, situación concreta y decisión que necesita tomar: la coordinación mueve CCC3003-01 de Lu 3-4 a Mi 1-2 en la sala S3 y quiere saber, con una simulación completa (todos los alumnos repartidos de nuevo), si el horario mejora; si lo aplica, puede deshacerlo. También agrega clases a un paralelo sin horario (paralelo nuevo) y ve en qué bloques le conviene.
- Estado: acordada en lo que reproduce el código antiguo (partes A, B y C). La parte D implementa solo lo confirmado por Ignacio el 2026-12-10 (V-07); lo demás de V-07 sigue esperando su respuesta.
- Fecha y resultado de la revisión: pendiente (revisión en una sesión nueva).

## Comportamiento actual y cambio solicitado
En la app de Sheets (`PF_App.html`), al pinchar un destino se verifica con una simulación completa (`simularDestino` → `simularCompleto`, R-MOV-06): «antes» y «después» son fotografías **nuevas** con la semilla y la mejora local vigentes. Al aplicar (`aplicarMovimiento`), la grilla de la app cambia (`moverEnGrilla`, R-MOV-08), se reparten de nuevo todos los alumnos (`repartirDeNuevo`, A8) y el cambio queda en `pendientes` con su entrada en `pilaDeshacer` (R-GUA-01). Nada se guarda hasta «Guardar» (Sesión 13).

Ejemplo observado (G-11, escenario B inventado, semilla 12345, V = 4, R = 1): mover CCC3003-01 de Lu 3-4 (id 1) a Mi 1-2 (id 14) en S3 deja 0 alumnos con choque (Δ −1) y 0,44 ventanas por alumno (Δ −0,78) con mejora local.

- **Se conserva:** todo el comportamiento antiguo de estas funciones, rarezas incluidas, con paridad en G-11, en G-12 (`salasLibres`) y en vivo con Node.
- **Se cambia [PROP]:** las funciones del navegador leen variables globales y mutan la grilla; en el motor reciben todo por parámetro y devuelven estructuras nuevas (ver «Estado global → parámetros»).
- **Se agrega (parte D, modo nuevo, no es el de por defecto):** lo confirmado de V-07 en la validación de un movimiento.
- **Fuera de esta entrega:** guardar (R-GUA-02…05, lock y huella: Sesión 13); diagnósticos, combinaciones, choques de malla y exportar (Sesión 12); clave protegida y destino deshabilitado (V-07), V-10, V-19; la API, el frontend y V-09; las otras ediciones de R-EDI (Sesión 11b).

## Datos e interfaces
Subpaquete `backend/motor/cambios/` (en un archivo pasaría de 400 líneas); todo se importa desde `motor.cambios`. Lógica pura: no lee archivos ni muta lo que recibe.

| Módulo | Funciones | Origen |
|---|---|---|
| `grilla.py` | `id_bloque_de_fila`, `fila_de_bloque`, `offsets_a_mover`, `offsets_a_limpiar`, `salas_libres`, `validar_origen`, `estudiantes_de_celda`, `opciones_sala`, `nombres_salas`, `copiar_grilla` | PF_Mover; `armarSalas` (solo los nombres) |
| `mover.py` | `mover_en_grilla`, `validar_mover` (parte D) | `moverEnGrilla`; validaciones de `pfMoverParalelo` (R-MOV-10) |
| `simulacion.py` | `simulacion_completa`, `simular_completo`, `repartir_de_nuevo`, `simular_destino`, `grilla_con_clase`, `simular_agregar`, `estimar_agregar` | `PF_App.html` |
| `pendientes.py` | `trabajo_inicial`, `contexto_de_trabajo`, `resumen_de_trabajo`, `entrada_deshacer`, `aplicar_cambio`, `deshacer`, `mover_clase`, `agregar_clase`, `agregar_disponibilidad` | `reconstruir`, `calcularResumen`, `deshacerUltimo`, `aplicarMovimiento`, `agregarClase` |
| `nuevo.py` | `siguiente_numero`, `propuesta_nuevo`, `paralelos_sin_horario` | PF_Nuevo |

### El «trabajo» (estado de la app) y la entrada de deshacer
`trabajo` es un dict con las claves de JS: `grilla`, `fotografia`, `estado`, `bloquesFoto`, `replicas`, `busquedaLocal`, `pendientes` (lista de Cambios) y `pila` (entradas de deshacer). Lo derivado (`catalogo`, `recursos`, `indice`, `ocupacion`) no se guarda: lo arma `contexto_de_trabajo(trabajo, config, horas_mallas=None)`, que es `reconstruir()` y **vuelve a armar los recursos** con `construir_recursos` sobre la grilla de ese momento (aviso 1 de la revisión de la Sesión 10).

Entrada de deshacer (mismas claves que JS): `{"nPendientes"?: n, "celdas": [{"fila", "columna", "valores": [5 valores]}], "fotografia"?, "bloquesFoto"?, "estado", "reubicados"?, "regeneracion"?, …}`. Cambio `mover` (ejemplo inventado, sin `tipo`, como el original):

```json
{"paralelo": "CCC3003-01", "fila": 4, "columna": 14, "destino": 14, "columnaDestino": 14, "reubicar": true,
 "texto": "CCC3003-01: Lu 3 - 4 → Mi 1 - 2 (S3)", "reubicados": 3, "formatos": [[4, 14, 9, 14]], "verificado": -1}
```

`aplicar_cambio(trabajo, cambios, deshacer, **reemplazos)` agrega los Cambios a `pendientes`, la entrada a `pila` y reemplaza `grilla`, `fotografia`, `estado`… según `reemplazos`; `deshacer(trabajo)` es `deshacerUltimo`. Las dos devuelven un trabajo nuevo. Las cifras están en **alumnos simulados**; el resumen (`armar_resumen`) ya viene dividido por R. Produce el motor; consumirán la API (Sesión 13) y la pantalla de la grilla (16+).

### Estado global → parámetros [PROP]
| Global del navegador | Parámetro en el motor |
|---|---|
| `cfg` | `config` (el `for…in` que lo copia es `dict(config)`) |
| `ctx.busquedaLocal` | `busqueda_local` (o `trabajo["busquedaLocal"]`) |
| `ctx.replicas` (vía `R()`) | `replicas`; se usa `replicas \|\| 1` |
| `filasPrediccion()` | `prediccion`: las filas ya decodificadas (`[["", ""], ["", "A,B"], …]`). Decodificar `D.prediccion` es transporte (Sesión 13) |
| `catalogo`, `recursos` | `catalogo`; los recursos los arma `contexto_de_trabajo` |
| `grilla` | `grilla` (o `trabajo["grilla"]`) |
| `ctx.fotografia`, `ctx.estado`, `ctx.bloquesFoto`, `ctx.indice` | `trabajo` / `fotografia` |
| `salasInfo[c].nombre` | `nombres_sala`: `{columna: nombre}`; `nombres_salas(grilla)` lo arma como `armarSalas` (columnas con el mismo nombre se numeran) |
| `mov.entrada`, `mov.paralelo`, `mov.idBloque`, `mov.destino`, `mov.sala.columna`, `mov.sala.nombre` | `entrada` (`{"fila", "columna"}`, base 0), `paralelo`, `id_origen`, `id_destino`, `columna_sala` (base 1), `nombre_sala` |
| `asig.id`, `asig.texto`, `asig.tipo`, `asig.destino`/`asig.sala` | `paralelo`, `texto`, `tipo`, `columna_sala` |
| `simBase`, `versionHorario` (caché de «antes») | `antes`: el resumen de «antes» si quien llama lo tiene; si no, se recalcula |
| `t0`, `segundos` | fuera del motor: el tiempo lo mide la API o la interfaz (no entra en la paridad) |
| `resumen.alumnosConChoque` (para `verificado`) | se recalcula con `resumen_de_trabajo` |

## Funciones antiguas que cubre
Filas de `docs/INVENTARIO.md`:
- PF_Mover: `pfIdBloqueDeFila_` (l. 4314), `pfFilaDeBloque_` (4322), `pfOffsetsAMover_` (4364), `pfOffsetsALimpiar_` (4377), `pfSalasLibres_` (4387), `pfValidarOrigen_` (4415), `pfEstudiantesDeCelda_` (4426), `pfOpcionesSala` (4432, sin la lectura de la hoja).
- Navegador: `moverEnGrilla` (1867), `simularCompleto` (1890), `repartirDeNuevo` (1907), `simularDestino` (1929), `grillaConClase` (1741), `deshacerUltimo` (2422) y la lógica de `aplicarMovimiento` (1992).
- Parte C: `pfSiguienteNumero_` (4657), `pfPropuestaNuevo_` (4681), `pfParalelosSinHorario_` (4709); navegador: `estimarAgregar` (1703), `simularAgregar` (1748) y la lógica de `agregarClase` (1798).
- **`pfSalasLibres_` entra aquí con G-12 parcial** [PROP]: la usan `simularDestino`, `grillaConClase`, `pfPropuestaNuevo_` y `pfOpcionesSala`, es pura y su esperado (la parte `salasLibres` de G-12) ya existe. `combinaciones` (la otra parte de G-12) sigue en la Sesión 12.
- Quedan fuera, con su fila tal cual: `pfMoverParalelo`, `pfIntercambiarCeldas_`, `pfAplicarReubicaciones_`, `pfEscribirColumnaFotografia_`, `pfCrearParalelo`, `aplicarCambioSala`, la pila global de la UI, `pfGuardarCambiosApp` y `pfGuardarTodoApp` (Sesión 13).

## Reglas y decisiones abiertas

### Reglas portadas (obligatorias, [OBS])
- **R-MOV-06** verificación completa: «antes» y «después» son fotografías nuevas (`simularCompleto`) con una copia de la configuración y `usarBusquedaLocal = ctx.busquedaLocal`; el catálogo se **reconstruye desde la grilla movida**; Δ = después − antes en alumnos con choque, ventanas por alumno y desbalance. La sala: la elegida si el destino es el elegido; si no, la primera de `salas_libres(copia, fd, -1, None, config)`; sin salas libres, `None`.
- **R-MOV-07** `salas_libres`: salas vacías del bloque que no son réplica (`columna in replica`); orden: la misma sala, las que caben (capacidad ≥ Est., o alguna desconocida), de menor a mayor capacidad (desconocida = ∞), y las que no caben de mayor a menor. `columna` sale en base 1. El comparador es un orden consistente (∞ − ∞ = `NaN` cuenta como 0): `ordenar_v8(total=True)`.
- **R-MOV-08** `mover_en_grilla`: mueve los desplazamientos 0, 1, 2 y 4 (la Sala, 3, se queda) y deja `''` en el origen; si la celda Sala del origen pide A3 (`es_marca_a3`), el destino recibe `A3*` y el origen vuelve a mostrar `nombres_sala[c1]` (o `''`). Réplica: si `e.columna in rep.real` y la réplica del origen tiene el mismo paralelo, va con la clase si `rep.real[cd]` es su columna y la celda está libre (« + su réplica»); si no, se borran sus desplazamientos 0, 1, 2 y 4 (« · se quita su réplica»). `formatos` recibe `[f1+1, c1+1, f2+1, c2+1]` (base 1) por cada traslado. Las réplicas se calculan con la grilla **antes** de mover.
- **R-MOV-09 / A8** repartir de nuevo a todos: `repartir_de_nuevo` arma la fotografía con el catálogo actual y cuenta `cambian` comparando `join(",")` por alumno (`|| []` en los huecos; solo hasta el largo de la fotografía nueva); `bloquesFoto` es una copia (`slice`) de `bloquesPorParalelo` en el orden del `for…in`.
- **R-GUA-01** `deshacer`: restaura las celdas en orden inverso (5 valores por sala), luego la fotografía y `bloquesFoto` (si la entrada los tiene), lo de la regeneración (réplicas, mejora local y los datos de la fotografía pendiente), los reubicados (`fotografia[r.alumno] = r.antes`) y el estado; quita `nPendientes === 0 ? 0 : (nPendientes || 1)` cambios. Con la pila vacía no hace nada.
- **R-ASG-03** `estimar_agregar`: entre los inscritos del paralelo, cuántos pasan a tener choque al agregar el bloque, dividido por R; `simular_agregar`: la simulación completa con la clase puesta (`grilla_con_clase`: escribe el texto en Curso y el tipo en Actividad de la sala elegida o la primera libre).
- **R-ASG-04** al agregar: si el paralelo ya tenía clases, reparto completo (`nPendientes` 1); si es nuevo, fotografía nueva (cambio `foto` con la fotografía codificada; `nPendientes` 2).
- **R-ASG-05** paralelo nuevo: número = 1 + el mayor de CursosYProfes, del catálogo (`slice(-2)`) y de las excluidas; `propuesta_nuevo` sugiere para cada clase del original (sin réplicas, por bloque y columna) la primera sala libre del bloque que no se haya sugerido ya en ese bloque; `paralelos_sin_horario` ordena por `numero` (`Number(id.slice(-2)) || id.slice(-2)`).

### Rarezas que se reproducen [OBS]
- `mover_en_grilla` con origen = destino deja la celda vacía (primero copia y después borra el origen).
- Escribir más allá del largo de una fila la alarga con huecos (`None` en Python, `null` en el JSON de JS). Restaurar con `valores` de un `slice` corto escribe `undefined` en las 5 posiciones: **aplicar y deshacer no devuelve exactamente la misma grilla si la fila era más corta que la sala**; con filas completas (las de la importación) sí.
- `undo.reubicados` no lo crea ningún código actual (`aplicarMovimiento` guarda `reubicados` en el Cambio, como número): `deshacer` lo restaura igual.
- `repartirDeNuevo` usa el catálogo global: todos los que la llaman (`aplicarMovimiento`, `agregarClase`, `eliminarClase`) hacen `reconstruir()` antes, así que ese catálogo ya es el de la grilla nueva. No es una rareza alcanzable; `mover_clase` lo reproduce en el mismo orden.
- `verificado` de un movimiento es `alumnosConChoque` después − antes en alumnos **por semestre** (el resumen ya divide por R).
- `pfSalasLibres_` con `estudiantes` `undefined` (sin argumento) da `cabe: false` salvo capacidad desconocida; en Python no hay `undefined`: se acepta `None` o un número.
- `pfEstudiantesDeCelda_` usa `Number()`: `true` da 1, `" 25 "` da 25, `"0x10"` da 16 (`formato.numero_js`).
- `pfOffsetsAMover_`/`pfOffsetsALimpiar_` leen las fórmulas con la verdad de JS (`""`, `undefined` o `0` no son fórmula); la Sala (3) nunca está en la lista, así que una marca A3 no influye. En la versión web no hay fórmulas (la importación lee valores): siempre `[0, 1, 2, 4]` y `[]`.
- `pfIdBloqueDeFila_`: fila `null`, corta o con un día o bloque desconocido → −1; un bloque que es clave del prototipo da el id de texto de P-01 (como el catálogo). `pfFilaDeBloque_` busca desde la fila 1 con `===`: un id fuera de rango, `NaN` o de texto → −1, **salvo −1**, que da la fila 1 (la de encabezados también tiene id −1); ningún llamador pide −1.
- Las dos formas de A8 dejan `bloquesPorParalelo` igual con `==`, pero el **orden de las claves** puede diferir: el catálogo rearmado lee los paralelos en el orden nuevo de la grilla y el incremental conserva el de antes. No cambia ninguna cifra.
- **Laboratorio dividido** (el mismo paralelo en dos salas del bloque de origen): mover una de las clases deja la otra en el origen. `repartir_de_nuevo` (catálogo rearmado) conserva el bloque; `movimientos.aplicar_movimiento` lo quita entero (`pfBloquesConMovimiento_` quita todas las copias). Se reproducen las dos (pregunta 3).
- `pfParalelosSinHorario_` con un número que no es número («-X» → `NaN`): el comparador no es un orden y el estándar no fija el resultado (H8; Node 22 da otro). Se fija el de V8 14.6 (Node 26) como valor escrito en `test_cambios.py`; la comparación en vivo no incluye ese caso.
- `deshacer` restaura las celdas en orden inverso: si dos celdas de una entrada se pisan, gana la primera. Las entradas que arma el motor nunca se pisan.

### Decisiones de traducción [PROP, Sesión 11]
- Inmutabilidad: las funciones del navegador mutan la grilla y `ctx`; en el motor devuelven estructuras nuevas (`mover_en_grilla` → `(grilla, nota, formatos)`). Copiar la grilla es `copiar_grilla` (`map(f => f.slice())`; una fila `None` sigue `None`).
- Una fila inexistente (`g[fd]` con `fd` −1 o fuera de rango) lanza `TypeError`, como JS («Cannot set properties of undefined»), en vez de leer `g[-1]` de Python.
- Ids de bloque, filas y columnas son números (aviso 4): un texto lanza `TypeError`. Convertirlos con `int` y validar 0…34 es de la API (Sesión 13).
- Aviso 2 (H2 de la revisión de la Sesión 10): mover o agregar no puede dejar bloques repetidos en `bloquesPorParalelo`, porque se rearma con `construir_catalogo`, que los deduplica (una prueba lo fija). No se deduplica nada más.
- Aviso 3: `recursos.conflictos_con_codigo` devuelve `[{codigo, texto, profesor, paralelos?}]` y `conflictos` son sus textos (mismo orden); `movimientos/detalle.py` la usa en vez de su copia. La paridad de las Sesiones 9 y 10 no cambia.
- Aviso 5: G-11 se arma con la verificación completa (R-MOV-06), no con la estimación incremental.

### Tipos de cambio (R-GUA-01): ahora o después
| Tipo | Cuándo |
|---|---|
| `mover` (sin `tipo`, como el original) | Ahora: `mover_clase` |
| `agregar` | Ahora (parte C): `agregar_clase` |
| `foto` (al agregar un paralelo nuevo) | Ahora, dentro de `agregar_clase`; la `foto` final de «Guardar» va con el guardado (Sesión 13) |
| `regeneracion` (entrada de deshacer de `generarFotografia`) | `deshacer` ya la restaura; crearla es del endpoint de regenerar (Sesión 13) |
| `actividad`, `a3`, `eliminar`, `eliminarVarios`, `intercambio`, `profesores` | Sesión 11b (otras ediciones, R-EDI); usan las mismas `aplicar_cambio` y `deshacer` |
| `marcasA3` | Sesión 13 (se arma al guardar) |
| `disponibilidad` | Ahora [PROP], parte D |

### Parte D: lo confirmado de V-07 [CONF Ignacio 2026-12-10]
- `validar_mover(grilla, config, recursos, p, modo="antiguo")`: las validaciones duras de R-MOV-10 en el orden de `pfMoverParalelo` (lógica pura extraída; la fila de `pfMoverParalelo` sigue «no migrar»), después los conflictos de `conflictos_con_codigo` y la clave protegida. Modo `"antiguo"` (por defecto, paridad): todo conflicto es aviso. Modo `"v07"`: «{P} ya hace clases ahí (…)» da `error` (bloquea, R-MOV-11); «no está disponible» sigue en `avisos` con `aceptable: True`. La clave protegida sigue como aviso (V-07 abierta).
- `agregar_disponibilidad(trabajo, config, sigla, id_bloque)` [PROP]: al aceptar el aviso, agrega la sigla en «Disponibilidad Agregados» (o en «Disponibilidad» si la otra no existe) de la fila del bloque. Es un Cambio `{tipo: "disponibilidad", sigla, bloque, texto}` con su entrada de deshacer por celdas; `contexto_de_trabajo` vuelve a leer la disponibilidad de la grilla. `motivo`, `fecha` y `origen` esperan la respuesta (propuesta del equipo, specs/vigencia-recursos).
- No se implementa: los modos de la clave protegida ni el destino deshabilitado.

### Preguntas para Ignacio o el equipo
1. (Equipo) La disponibilidad agregada se escribe en «Disponibilidad Agregados» de la grilla para que el deshacer y la exportación la traten como cualquier celda. ¿Se confirma ese lugar, o va en una tabla aparte con `origen` (propuesta de la Sesión 9)?
2. (Equipo, D2/V-13) Con las mediciones de «Entrega», ¿la verificación completa de los 34 destinos («Verificar todos») se hace en el servidor o en el navegador?
3. (Ignacio, A8) Con un laboratorio dividido, «solo a los afectados» quita el bloque entero del paralelo y «repartir de nuevo» lo conserva. ¿Cuál es el comportamiento correcto? Hoy se reproducen las dos tal cual.

## Criterios de aceptación
- Dado el escenario B, cuando se mueve CCC3003-01 de Lu 3-4 a Mi 1-2 en S3 con `mover_en_grilla` y se recalcula todo con el motor de Python, entonces `conMejoraLocal` y `sinMejoraLocal` son iguales a G-11 (`==` y orden de claves), incluida la fotografía codificada.
- Dado el escenario B, cuando se piden las salas libres de Ju 7-8 para 25 alumnos, entonces coinciden con la parte `salasLibres` de G-12.
- Dada una grilla inventada, cuando se aplica una cadena de movimientos y luego se deshace cada uno, entonces la grilla, la fotografía, el estado, `bloquesFoto` y los pendientes coinciden con `aplicarMovimiento`/`deshacerUltimo` de Node en cada paso, y al final el trabajo es el inicial.
- Caso límite: dado un destino sin salas libres, cuando se verifica, entonces `simular_destino` devuelve `None`, como `simularDestino`.

## Verificación de punta a punta
Sin interfaz todavía: `cd backend && pytest tests/test_cambios.py` reproduce G-11 y G-12 (`salasLibres`) desde `fixtures/escenario-b/` (datos inventados); `tests/test_cambios_vivo.py` compara con `PF_App.html` y `PF_Todo.gs` en Node (`tools/paridad/cargar-cliente.js`). Cuando exista la pantalla (16+), la coordinación abre el escenario B, mueve CCC3003-01 a Mi 1-2 (S3), ve Δ −1 alumno con choque en la verificación, aplica y deshace.

## Entrega
Sesión 11, 2026-12-11, rama `sesion-11-cambios`.

- **Código:** subpaquete `backend/motor/cambios/` (`grilla.py` 274 líneas, `mover.py` 155, `simulacion.py` 192, `pendientes.py` 311, `nuevo.py` 125; todo desde `motor.cambios`). Avisos de la revisión de la Sesión 10: (1) `contexto_de_trabajo` vuelve a armar los recursos sobre la grilla nueva; (2) H2 inalcanzable, con prueba; (3) `recursos.conflictos_con_codigo`, que usa `movimientos/detalle.py`; (4) ids numéricos, la conversión va a la API (Sesión 13); (5) G-11 desde la verificación completa.
- **Paridad:** G-11 con `==` y con el orden de las claves (con y sin mejora local, fotografía codificada incluida) y la parte `salasLibres` de G-12, desde el motor de Python. Los asertos de runTestsPF de PF_Mover y PF_Nuevo, en pytest. En vivo con Node (`tools/paridad/cargar-cliente.js`, fixture `legacy_cliente`): mover a los 35 destinos × salas en 3 grillas (réplica que viaja, réplica que se quita, A3, destino ocupado); simulaciones completas, `simularDestino`, `simularAgregar`, `estimarAgregar` y `repartirDeNuevo` en 4 configuraciones y el escenario B; 5 cadenas de 4 movimientos con 5 deshacer, comparadas paso a paso (grilla, fotografía, estado, `bloquesFoto`, pendientes con `verificado` distinto de 0 y la pila); agregar una clase existente y un paralelo nuevo en los dos órdenes, con deshacer; la entrada de una regeneración; PF_Mover y PF_Nuevo contra `PF_Todo.gs` con filas raras, números con huecos y paralelos repetidos.
- **Consistencia:** tras un cambio, `repartir_de_nuevo` es igual a la simulación completa de la misma grilla; `aplicar_movimiento` (sin y con reubicar) y repartir de nuevo dan los mismos bloques por paralelo, salvo el laboratorio dividido (pregunta 3) y el orden de las claves (rarezas). Aplicar y deshacer devuelve el trabajo anterior exacto y nada muta lo recibido.
- **Pruebas:** `test_cambios.py`, `test_cambios_vivo.py` y `test_cambios_pendientes.py` (52 pruebas) y 12 de `test_motor_puro.py` sobre los módulos nuevos. Ninguna prueba ni esperado de las Sesiones 3-10 cambió.
- **Mutaciones a mano:** 17; 16 detectadas (6 tras agregar pruebas: orden inverso al deshacer, `verificado`, `nPendientes` del paralelo existente, paralelos repetidos, la columna del bloque y la disponibilidad en la última columna) y 1 equivalente (la sala por defecto de `simular_destino`: la primera o la última libre no cambia la simulación).
- **Rendimiento** (D2/V-13; sin optimizar; Windows, Python 3.13.14, Node 26.13.0), una `simular_completo`: escenario B 1 ms en Python y 0,2-0,5 ms en Node; una grilla inventada de 6 salas, 20 asignaturas y 2 000 alumnos, 0,53 s / 0,12 s (con / sin mejora local) en Python y 0,069 s / 0,015 s en Node. «Verificar todos» hace una por destino (hasta 34): unos 18 s en Python y 2,3 s en Node con mejora local, para 2 000 alumnos.
- **Verificado:** `pytest -rs` 800 en verde, ninguna omitida (736 de las Sesiones 3-10 + 64 nuevas); runTestsPF 292/0; `generar-esperados.js` sin cambios; `comparar-handoff.js` 112/112; `legacy/` sin cambios.
