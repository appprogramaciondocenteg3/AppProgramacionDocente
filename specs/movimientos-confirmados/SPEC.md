# SPEC · Movimientos con las reglas confirmadas (V-07 y V-24)

## Encargo
- Funcionalidad y responsable: completar el modo `"v07"` de los movimientos y pedirlo desde la API. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **RC2 · Movimientos con las reglas confirmadas**. Regla confirmada (V-07, V-24).
- Tarjeta del tablero: [completar].
- Usuario, situación concreta y decisión que necesita tomar: la coordinación quiere mover una clase. Necesita ver qué destinos no se permiten y por qué, autorizar una excepción en la clave protegida cuando corresponde, y mover entero un laboratorio que usa dos salas.
- Estado: acordada (plan aprobado el 2026-12-16). Lo marcado [PROP] es propuesta del equipo.
- Fecha y resultado de la revisión: 2026-12-16, revisión independiente en otro chat; 5 hallazgos, 3 corregidos y 2 con decisión pendiente (ver «Revisión»).

## Comportamiento actual y cambio solicitado

**Antes [OBS]:** todo conflicto es un aviso y el botón dice «Mover de todos modos». Con un laboratorio en dos salas del mismo bloque, la app mueve una sola, y las dos formas de simular dan cifras distintas: «repartir» conserva el bloque de origen y «afectados» lo quita.

**Cambia, solo en el modo `"v07"`:**

| Regla | Origen |
|---|---|
| La clave protegida **bloquea**, salvo que la coordinación lo confirme; la excepción queda registrada | [CONF Ignacio 2026-12-14] V-07. «El administrador» se lee como el rol de coordinación: es una lectura del equipo [PROP], no palabra de Ignacio |
| Un profesor con dos clases a la vez **bloquea** (ya estaba) | [CONF Ignacio 2026-12-10] V-07 |
| Los destinos bloqueados van al final de la lista, con su motivo | [CONF Ignacio 2026-12-14] V-07 |
| Un laboratorio en dos salas del mismo bloque se mueve con las dos juntas | [CONF Ignacio 2026-12-14] V-24 |
| «No está disponible» sigue como aviso que se puede aceptar | [CONF Ignacio 2026-12-10] V-07 |

**Se conserva:** el modo antiguo, que sigue por defecto en el motor (ARQUITECTURA A10). G-09, G-10, G-11 y el resto de `tools/paridad/esperados/` no cambian.

**Fuera de esta entrega:** comprobar el rol de quien confirma (13d); aplicar por la API (13c); reservas (RC4); rendimiento; `frontend/`.

## Datos e interfaces

### Motor
| Función | Qué cambia |
|---|---|
| `movimientos.conflictos_detallados(..., modo="antiguo")` | En `"v07"`, `clave_protegida` es `duro` |
| `movimientos.sugerencias_detalladas(..., modo="antiguo")` | En `"v07"`, los bloqueados van al final. El límite se corta después de ordenar |
| `cambios.validar_mover(..., modo="antiguo", excepcion=None)` | En `"v07"`, la clave protegida da `{"error", "codigo": "clave_protegida"}`. Con `excepcion`, el movimiento es válido y devuelve `excepcion`. Agrega `clases` |
| `cambios.validar_simulacion(grilla, config, recursos, p)` | Nueva. Las mismas reglas de `"v07"`, pero un bloqueo no es un error: agrega `bloqueado` y `motivo` |
| `cambios.mover_juntas(grilla, clases, fila_destino, paralelo, config, nombres_sala)` | Nueva. `mover_en_grilla` para cada clase |
| `cambios.simular_destino(..., clases=None)` | Con `clases`, mueve todas |
| `cambios.mover_clase(..., modo="antiguo", excepcion=None)` | En `"v07"` valida antes de mover y lanza `MovimientoBloqueado` (un `ValueError` con `codigo`) si no se puede |

`clases`: `[{fila, columna, columnaDestino, columnaReplica}]`, índices desde 0; la primera es la elegida. Los demás movimientos traen una sola.

**Excepción.** Entra como dato; el motor no sabe quién es el usuario ni qué hora es. Los tres valores son textos: otra cosa (`false`, un número, una lista) es un `ValueError`. El motor no revisa que la fecha sea una fecha: la pone el servidor (13c y 13d).

```json
{"autorizadoPor": "coordinacion", "fecha": "2026-12-16T10:30:00-03:00", "motivo": "Única sala con proyector"}
```

y queda en el Cambio (ejemplo inventado):

```json
{"paralelo": "CCC3003-01", "texto": "CCC3003-01: Lu 3 - 4 → Ju 7 - 8 (S3)", "…": "…",
 "excepcion": {"regla": "clave_protegida", "bloque": 24, "texto": "Ju 7 - 8 es clave protegida de la Escuela",
               "autorizadoPor": "coordinacion", "fecha": "2026-12-16T10:30:00-03:00", "motivo": "Única sala con proyector"}}
```

### API
Solo se agregan campos; ninguno se quita ni cambia de nombre.
- `POST …/sugerencias`: la clave protegida trae `bloqueado: true` y su `motivo`, y los bloqueados van al final.
- `POST …/simular`: suma `bloqueado`, `motivo` (`null` si no lo está) y `salasDestino`: `[{columna, salaDestino}]`, una por clase que se mueve. Como en el resto de la ruta, `columna` va desde 0 y `salaDestino` desde 1.
- `POST …/analisis` no cambia: sus 8 sugerencias siguen en el orden antiguo, sin `bloqueado`. Para mover se usa `/sugerencias`.

## Funciones antiguas que cubre
Ninguna nueva: es una regla confirmada, sin equivalente en el código antiguo.

## Reglas y decisiones abiertas

### Decisiones de este SPEC [PROP]
1. **Qué guarda la excepción:** la regla, el bloque, el texto del bloqueo, quién autorizó, cuándo y el motivo. Quién y cuándo son obligatorios (`ValueError` si faltan); el motivo es opcional. Ignacio pidió confirmar y registrar, no un motivo.
2. **La excepción solo levanta la clave protegida.** Dos clases a la vez del mismo profesor bloquea siempre. Si el destino no es clave protegida, la excepción no se usa ni se registra.
3. **Simular un destino bloqueado se permite**, en las dos formas: no guarda nada y la coordinación necesita ver el efecto antes de autorizar. La respuesta dice que está bloqueado. Lo que se impide es aplicarlo.
4. **Orden:** primero los no bloqueados y después los bloqueados; dentro de cada grupo, el orden de R-MOV-05.
5. **Van juntas** todas las clases del paralelo en ese bloque que no son réplica, sean del tipo que sean: el catálogo las cuenta como una sola (B-07) y, si una se queda, las dos formas vuelven a dar distinto.
6. **Salas:** la clase elegida va a la sala pedida. Cada una de las otras va a su misma sala si está libre en el destino; si no, a la primera de R-MOV-07 con su Est. Si no alcanzan las salas, no se mueve ninguna: «No hay salas libres en Mi 13 - 14 para las 2 salas de DDD4004-01.» (`sin_sala_libre`). Después se puede cambiar la sala de cada una.
7. **Deshacer:** es un solo Cambio; deshacer devuelve las dos salas y quita el Cambio con su excepción.
8. **Cambio de sala en el mismo bloque:** no entra en el modo nuevo. Mueve solo la clase elegida: no cambia ningún bloque y las dos formas ya coinciden. Tampoco pide excepción si la clase ya está en clave protegida.
9. **Eliminar una clase:** no entra. Elimina solo la elegida; la otra sala sigue en el bloque. Ignacio habló de mover.

### Decisión del equipo
- (2026-12-16) Al reubicar **se conserva la elección guardada por combinación de asignaturas**, igual que en el código antiguo: Ignacio no pidió cambiarla y volver a elegir por alumno es más lento (specs/movimientos, pregunta 2). No requiere código.

### Preguntas para Ignacio
Menores; mientras tanto se sigue la propuesta.
1. Al autorizar una clase en clave protegida, ¿el motivo es obligatorio? Propuesta: opcional.
2. Al eliminar un laboratorio en dos salas, ¿se eliminan las dos? Propuesta: solo la elegida.
3. Si lo que ocupa dos salas en el mismo bloque es una cátedra u otro tipo, ¿también se mueven juntas? Propuesta: sí.
4. Al **agregar** una clase nueva (no moverla), ¿también bloquean la clave protegida y el profesor con dos clases a la vez? Propuesta: sí, con la misma excepción. **No está hecho:** hoy agregar no revisa conflictos.

### Preguntas para el equipo
De la revisión; las dos hay que responderlas antes de que la 13c aplique movimientos.
5. (H3) Si una clase no tiene profesor y se pide `/sugerencias` con `profesorSupuesto`, un destino puede salir bloqueado porque el profesor supuesto ya hace clases ahí. `/simular` y `mover_clase` no reciben ese dato y lo dejan pasar. ¿El supuesto bloquea o solo avisa? Propuesta [PROP]: bloquea, y `/simular` y la ruta de mover también lo reciben. **Decidido por el equipo (2026-12-17):** bloquea en las consultas y no al mover. `/sugerencias` y `/simular` reciben `profesorSupuesto` y responden lo mismo. La ruta de mover no lo recibe: es una hipótesis de quien consulta, no un dato del horario, y un bloqueo que se evita con no enviar el campo no protege nada. La regla de las dos clases a la vez se aplica cuando el profesor se asigne de verdad (RC5).
6. (H4) ¿Se puede mover una clase que no entra en la simulación (asignatura o paralelo excluido)? `/simular` la rechaza (422 `paralelo_excluido`), pero el motor la mueve sin las reglas de `"v07"`. Propuesta [PROP]: no; la 13c la rechaza igual que `/simular`. **Decidido por el equipo (2026-12-17):** no; la 13c la rechaza con 422 `paralelo_excluido`, como `/simular`. Es una restricción nueva frente a la app antigua, que sí las mueve [OBS]: queda avisado a Ignacio en `docs/PREGUNTAS.md`.

## Casos calculados a mano
Escenario B (`fixtures/escenario-b`, 9 alumnos, 1 réplica, V = 4, con mejora local). Antes de mover: 1 alumno con choque y 11 bloques de ventana (11/9 = 1,22 por alumno).

**A. Clave protegida.** `CCC3003-01` de Lu 3-4 a Ju 7-8, en S3.
- Sin excepción: error «Ju 7 - 8 es clave protegida de la Escuela», código `clave_protegida`. No se mueve nada.
- Con excepción: se mueve, el Cambio la registra y queda el aviso aceptable «EVA no está disponible en ese bloque».
- Cifras de «afectados»: el alumno 2 tenía `AAA1001-02` y `CCC3003-01` en Lu 3-4: un choque y 7 de ventana (la ventana antigua suma 7 por traslape). Al salir, pierde los dos. Los otros tres inscritos quedan igual: Ju 7-8 está al lado de Ju 5-6 o solo en el día. Resultado: 0 alumnos con choque (Δ −1) y 4/9 = 0,44 ventanas (Δ −7/9).

**B. Dos clases a la vez.** `AAA1001-01` de Lu 1-2 a Mi 5-6: ANA dicta ahí `DDD4004-01`. Error «ANA ya hace clases ahí (DDD4004-01)», código `ocupado`, con o sin excepción, también si Mi 5-6 fuera clave protegida.

**C. Bloqueados al final.**
- `CCC3003-01` desde Lu 3-4, 33 destinos: Ju 7-8 estaba noveno (Δ −1 y −7, con avisos); pasa a ser el último. Los otros 32 conservan su orden.
- `AAA1001-01` desde Lu 1-2: los dos últimos son Ju 7-8 (clave protegida, Δ ventana 0) y Mi 5-6 (ANA ocupada, Δ ventana +3), en ese orden.

**D. Laboratorio en dos salas.** Se cambia `DDD4004-1` a LABORATORIO y se agrega en S3 del mismo bloque, Mi 5-6, con BETO. Se mueve a Mi 13-14. Solo lo toma el alumno 9, que tiene además `AAA1001-02` en Mi 3-4.
- Antes: Mi 3-4 y Mi 5-6, sin ventana.
- Las dos salas juntas: Mi 3-4 y Mi 13-14. Son 4 bloques libres más 1 por cruzar el almuerzo: 5. Total 16/9 = 1,78. **Lo mismo en las dos formas.** (Lo que V-24 asegura son los mismos bloques. Con otros datos las cifras pueden diferir, porque «repartir» vuelve a elegir paralelos para todos.) Al repartir de nuevo no le conviene `AAA1001-01`: desde Mi 1-2 serían 6.
- Modo antiguo: «afectados» da 16/9, pero «repartir» deja la otra sala en Mi 5-6: 3 + 1 = 4, total 15/9 = 1,67.
- Salas: se elige la clase de S2 y va a S3 (la primera libre). La otra no puede ir a S3 y va a S2 (30 cupos, la más justa de las que quedan).

**E. Faltan salas.** El mismo laboratorio a Ju 5-6, con S3 reservada: solo queda S1. Error `sin_sala_libre` y ninguna de las dos se mueve.

## Criterios de aceptación
1. Dado el escenario B, cuando se hacen los movimientos A a E en `"v07"`, entonces los resultados son los calculados arriba.
2. Dado el caso A con excepción, cuando se deshace, entonces el trabajo vuelve a ser el de antes, sin Cambio ni excepción.
3. Dado el caso D, cuando se simula por la API con `"repartir"` y con `"afectados"`, entonces las cifras son las mismas en las dos. Dada cualquier clase de una grilla inventada, entonces las dos formas dejan los mismos bloques.
4. Dado un destino bloqueado, cuando se simula por la API, entonces responde 200 con `bloqueado: true`, su `motivo` y las cifras.
5. Dado el modo por defecto, cuando se llama a cualquiera de estas funciones, entonces el resultado es el de antes de esta sesión.
6. **Caso límite:** dada una excepción sin quién, sin fecha o con un valor que no es texto, cuando se valida el movimiento, entonces `ValueError`: no se registra una excepción incompleta.

## Verificación de punta a punta
`cd backend && .venv/Scripts/python -m pytest tests/test_movimientos_confirmados.py tests/test_consultas_confirmados.py`. Con uvicorn y `fixtures/importacion-a/planilla.xlsx`: importar, predecir, pedir `/sugerencias` (Ju 7-8 al final, con su motivo) y `/simular` hacia el bloque 24 (`bloqueado: true`).

## Entrega
Hecha el 2026-12-16, completa.
- **Pruebas:** `tests/test_movimientos_confirmados.py` (31) y `tests/test_consultas_confirmados.py` (7). Suite completa: 1530 pasan y 1 se salta (la copia real). En 8 grillas inventadas, cada clase a cada bloque: las dos formas dejan los mismos bloques, no se pierde ni se duplica ninguna clase, y con una sola sala el resultado es el del modo antiguo.
- **Errores puestos a propósito:** 23, todos detectados (4 de ellos tras agregar pruebas).
- **Prueba anterior que cambió:** una afirmación de `test_cambios_pendientes.py` sobre el modo `"v07"` (la clave protegida era un aviso). Ninguna de paridad.
- **Limitaciones:** no se probó con la planilla real. Con un bloque en dos filas de la grilla, la sala de destino se busca solo en la primera, como antes (specs/escenario-consultas, pregunta 2).
- Las cifras de esta sección son las de la entrega; las de después de la revisión están abajo.

## Revisión

**2026-12-16, revisión independiente (otro chat, sin memoria de la sesión),** de los cambios sin commit sobre `8792a49`.

| # | Gravedad | Hallazgo | Estado |
|---|---|---|---|
| H1 | Media | `cambios/mover.py`, `validar_mover`: una excepción mal formada levantaba la clave protegida. `{"autorizadoPor": false, "fecha": "…"}` movía `CCC3003-01` a Ju 7-8 y el Cambio decía `autorizadoPor: "false"`; igual con `true`, `0` o una fecha `1`. Una lista o un texto en lugar del dict daba `AttributeError` | **Corregido** con prueba (14 casos): `ValueError` y no se mueve nada |
| H2 | Media | De 72 errores nuevos puestos a propósito, 13 no los detectaba ninguna prueba y 11 de ellos cambian un resultado: deshacer no devolvía la réplica de la segunda clase, la réplica se quedaba en el origen al simular o al mover, la segunda clase podía ir a una sala réplica, y quedaba atrás la clase de la segunda fila de un mismo bloque. El código estaba bien | **Corregido:** 5 pruebas (`test_revision_*`). Quedan 2: uno es equivalente (la columna 0 nunca es una sala) y el otro no mostró ningún efecto (el nombre de la sala que deja una clase A3 al simular) |
| H3 | Baja | `/sugerencias` con `profesorSupuesto` y `/simular` no dicen lo mismo: `AAA1001-01` sin profesor en Lu 1-2, suponiendo a ANA, sale bloqueado hacia Mi 5-6; `/simular` responde `bloqueado: false` | **Abierto:** pregunta 5 |
| H4 | Media | `mover_clase(..., modo="v07")` con una clase excluida de la simulación no aplica V-24 ni el bloqueo por profesor, porque esas clases no están en el catálogo. Con `DDD4004` fuera de `asignaturasSemestre`, el laboratorio del caso D deja una sala en Mi 5-6, y se puede llevar a Lu 1-2, donde ANA ya hace clases. La API de hoy no lo permite (`/simular` da 422) | **Abierto:** pregunta 6 y ficha 13c |
| H5 | Baja | Documentos: specs/cambios (Parte D) aún decía que en `"v07"` la clave protegida es un aviso; specs/vigencia-recursos, que nada estaba hecho; INVENTARIO, que son 6 las filas que tocan V-07 y V-24 (son más) | **Corregido** |

**Comprobado sin problemas:**
- **Casos a mano:** recalculados con un cálculo propio de ventanas, sin el motor. Antes 11/9; caso A, 4/9 y 0 choques; caso D, 16/9 con las dos salas (Mi 3-4 y Mi 13-14: 4 bloques libres más el almuerzo) y 15/9 en el modo antiguo; con `AAA1001-01` el alumno 9 tendría 6.
- **Barrido propio:** 60 grillas inventadas con 7 salas, réplicas, A3, celdas reservadas, bloques en dos filas y los dos modos de normalización. De 59 430 pedidos, unos 17 400 son válidos (contando cambios de sala en el mismo bloque, que no se siguieron) y 11 608 mueven clases en dos salas o más. Siempre los mismos bloques en las dos formas, ninguna clase perdida, duplicada ni encima de otra, deshacer deja todo igual, simular da lo mismo que mover, y la excepción queda solo en Ju 7-8.
- **API:** 279 pedidos, la mayoría inválidos, sin ningún 500. Los errores de forma del pedido son el 422 de FastAPI, sin `codigo`, como desde la 13b2. `/simular` solo suma `bloqueado`, `motivo` y `salasDestino`.
- **Uvicorn y `fixtures/importacion-a`** (20 réplicas): las 14 clases, 4 destinos cada una. Los bloqueados van al final, `/simular` dice lo mismo que `/sugerencias`, y `CCC3003-01`, en dos salas, da las mismas cifras en las dos formas.
- **Modo antiguo:** `git diff` vacío en `tools/`, `legacy/`, `fixtures/` y `frontend/`; G-09, G-10 y G-11 en verde.
- **`test_validar_mover_v07_bloquea_dos_clases_a_la_vez`:** el cambio es correcto. La afirmación anterior era de cuando V-07 seguía abierta; la respuesta del 2026-12-14 la reemplaza, y la parte del modo antiguo se conserva.

**Suite completa tras la revisión:** 1549 pasan y 1 se salta (19 nuevas). **Sin comprobar:** la planilla real, Linux, el CI y la interfaz con estas rutas.
