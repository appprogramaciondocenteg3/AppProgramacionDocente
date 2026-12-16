# SPEC · Movimientos: estimación incremental y sugerencias de destino

## Encargo
- Funcionalidad y responsable: Sesión 10 del motor (equipo, 2026-12-11). Rama `sesion-10-movimientos`.
- Tarjeta del tablero: «Motor · movimientos (G-09, G-10)».
- Usuario, situación concreta y decisión que necesita tomar: la coordinación pincha una clase en la grilla (por ejemplo CCC3003-01 en Lu 3-4) y quiere saber a qué bloque moverla: cuántos alumnos quedarían con choque, cuántas ventanas cambian y qué profesor no puede. Las sugerencias ordenan los 34 destinos posibles; «mejor destino» propone el mejor de todos los bloques del paralelo.
- Estado: acordada en lo que reproduce el código antiguo (parte A). La parte B (tipos de conflicto) implementa solo lo confirmado por Ignacio; lo demás de V-07 sigue en revisión con Ignacio.
- Fecha y resultado de la revisión: 2026-12-11, revisión independiente (ver «Revisión»): sin errores de paridad; 2 correcciones de documentación, 4 pruebas nuevas y visto bueno para la Sesión 11.

## Comportamiento actual y cambio solicitado
En la app de Sheets, el panel de análisis (`pfArmarAnalisis_` → `pfSugerencias_`, `PF_Todo.gs` l. 1348) y la vista previa (`pfVistaPrevia` → `pfResumenTrasMovimiento_`, l. 2836) estiman un movimiento sin regenerar la fotografía: solo cambian las cifras de los inscritos del paralelo (R-MOV-02). Con «estimar reubicando» (R-MOV-03), el inscrito que queda peor vuelve a elegir paralelos sobre el horario nuevo.

Ejemplo observado (G-09, escenario B inventado, semilla 12345, V = 4, con mejora local): mover CCC3003-01 desde Lu 3-4 (id 1) a Ma 5-6 (id 9) deja `deltaAlumnosConChoque` −1, `deltaVentanaCruda` −7 y ningún conflicto; Ma 1-2 da las mismas cifras pero con «EVA no está disponible en ese bloque», así que va después.

- **Se conserva** (parte A): todo el comportamiento de PF_Delta, rarezas incluidas, con paridad en G-09 y G-10 y en vivo con Node. Todos los conflictos son avisos (V-07 antes [OBS]).
- **Se agrega** (parte B, opcional, no cambia lo anterior): conflictos con tipo (`duro`/`blando`) y sugerencias con `bloqueado` y `motivo`, para lo confirmado por Ignacio el 2026-12-10 (dos clases a la vez del mismo profesor es duro).
- **Fuera de esta entrega:** aplicar un cambio de verdad, validar, deshacer, el paralelo nuevo y la verificación completa (Sesión 11, G-11); diagnósticos y exportación (Sesión 12); los modos de la clave protegida y lo demás de V-07, V-10 y V-19 que espera a Ignacio; API, frontend y servidor.

## Datos e interfaces
Subpaquete `backend/motor/movimientos/` (en un archivo pasaría de 400 líneas); todo se importa desde `motor.movimientos`. Lógica pura: no lee archivos ni muta lo que recibe (salvo `mover_en_histograma`, que como el original trabaja en el sitio sobre el dict que se le pasa).

| Módulo | Funciones | Líneas |
|---|---|---|
| `estado.py` | `indice_inverso`, `clonar_estado`, `mover_en_histograma`, `bloques_con_movimiento`, `contexto` | 154 |
| `incremental.py` | `preparar_movimiento`, `metricas_tras_mover` | 128 |
| `aplicar.py` | `aplicar_movimiento` (sin reubicar y reubicando), `resumen_tras_movimiento` | 197 |
| `sugerencias.py` | `sugerencias`, `comparar_sugerencias`, `ordenar_sugerencias`, `sugerencia_mejora`, `mejor_destino` | 145 |
| `analisis.py` | `choques_del_paralelo`, `conflictos_del_paralelo`, `choques_por_bloque`, `conflictos_del_bloque`, `bloques_del_paralelo`, `cambios_desde_foto` | 244 |
| `detalle.py` (parte B) | `conflictos_detallados`, `sugerencias_detalladas` | 107 |

Entradas: el **contexto** (`contexto(catalogo, fotografia, config=None, recursos=None)`) es un dict con las claves de JS: `catalogo`, `fotografia`, `indice` (paralelo → índices de alumnos), `ocupacion`, `bloquesPorParalelo` (el mismo dict del catálogo), `recursos` (de `construir_recursos`, o `None`) y `config`. `resumen_tras_movimiento` usa además `estado`, `replicas` y `busquedaLocal`. El estado es el de `estado_desde_fotografia`.

Salida de una sugerencia (ejemplo de G-09, datos inventados), mismas claves y orden que JS:

```json
{"paralelo": "CCC3003-01", "desde": "Lu 3 - 4", "hacia": "Ma 5 - 6", "idDesde": 1, "idHasta": 9,
 "alumnosEnParalelo": 4, "alumnosQueCambian": 1, "deltaChoques": -1, "deltaVentanaCruda": -7,
 "deltaAlumnosConChoque": -1, "deltaAlumnosConChoqueSinReubicar": -1, "deltaChoquesSinReubicar": -1,
 "deltaVentanaCrudaSinReubicar": -7, "reubicados": 0, "salenDelParalelo": 0, "choquesNuevos": 0,
 "peorEmpeoramientoVentana": 0, "conflictos": []}
```

Las cifras están en **alumnos simulados** (sin dividir por R); `resumen_tras_movimiento` devuelve el resumen de `armar_resumen` (ya dividido por R) y `reubicados / (R || 1)`. Produce el motor; consumirá la API (Sesión 13) y la pantalla de la grilla (16+).

Parte B: `sugerencias_detalladas(...)` devuelve lo mismo que `sugerencias`, en el mismo orden, con tres claves al final: `conflictosDetallados` (`[{codigo: "no_disponible" | "ocupado" | "clave_protegida", tipo: "blando" | "duro", texto, profesor?, paralelos?}]`, con los mismos textos y orden que `conflictos`), `bloqueado` (algún conflicto duro) y `motivo` (texto del primero duro, o `None`).

## Funciones antiguas que cubre
19 filas del INVENTARIO, todas «con paridad (Sesión 10: …)»:
- Núcleo: `pfIndiceInverso_` (l. 1110), `pfClonarEstado_` (1122), `pfMoverEnHistograma_` (1136), `pfBloquesConMovimiento_` (1143), `pfPrepararMovimiento_` (1165), `pfMetricasTrasMover_` (1201), `pfAplicarMovimiento_` (1228), `pfSugerencias_` (1348), `pfCompararSugerencias_` (1379), `pfSugerenciaMejora_` (1388), `pfMejorDestino_` (1398), `pfContexto_` (1877).
- Análisis del paralelo (todas entran en esta sesión): `pfChoquesDelParalelo_` (1415), `pfConflictosDelParalelo_` (1442), `pfChoquesPorBloque_` (1486), `pfConflictosDelBloque_` (1508), `pfBloquesDelParalelo_` (1535, con la tabla `PF_NOMBRE_ACTIVIDAD`), `pfCambiosDesdeFoto_` (1640).
- `pfResumenTrasMovimiento_` (PF_Io, l. 2836) [PROP, Sesión 10]: **entra aquí** (aviso 6 de la revisión de la Sesión 9). Solo depende de `pfAplicarMovimiento_` y de `armar_resumen` (Sesión 8); sus asertos (runTestsPF l. 6245-6256) pasan. Va en `aplicar.py`. `pfResumenDeContexto_` (con caché de Sheets) sigue en la Sesión 13.

Quedan fuera: `pfPorQueReparto_` y `pfDiagnosticoReparto_` (diagnósticos, Sesión 12; usan `cambios_desde_foto`, ya portada).

## Reglas y decisiones abiertas

### Reglas portadas (obligatorias, [OBS])
- **R-MOV-01** destinos: 0…34 salvo el origen (`===`) y los bloques que el paralelo ya tiene; `slice(0, limite || 10)` (0 o `None` → 10; negativo cuenta desde el final, como JS).
- **R-MOV-02** incremental: solo los inscritos (`indice[paralelo]`). La preparación se arma una vez por (paralelo, origen) y se reutiliza en los 34 destinos (`opciones.prep`, solo si coincide paralelo y origen con `===`).
- **R-MOV-03** reubicación: vuelve a elegir quien empeora (más choques o más ventana **penalizada**); acepta si `m.choques < despues.choques || (== && m.ventana < despues.ventana)`. Ocupación: `contexto.ocupacion` (o la de la fotografía) copiada; `pfCambiarOcupacion_` con −1/+1. `salen`: la elección nueva ya no contiene el paralelo (`indexOf`).
- **R-MOV-04** conflictos: `recursos.conflictos` (Sesión 9, sin cambios) y, al final, «{Ju 7 - 8} es clave protegida de la Escuela» si el destino está en `config["bloquesProtegidos"]`. **La clave de configuración es `bloquesProtegidos`** (así en `PF_Todo.gs` l. 1352 y en `config.py`); la revisión de la Sesión 9 la llamó `clavesProtegidas`, nombre que no existe. Sin recursos en el contexto, solo la clave protegida.
- **R-MOV-05** orden: sin conflictos antes; luego `deltaAlumnosConChoque`, `deltaVentanaCruda` (cruda, no penalizada) y `deltaChoques`, ascendentes; estable sobre 0…34 (`ordenar_v8`). `mejor_destino`: `None` si es externo (`-XX`); recorre cada bloque del paralelo como origen y se queda con el primero salvo que otro sea estrictamente menor.
- **Azar** (§5.6): reubicando, cada llamada a `aplicar_movimiento` (cada destino) crea un `mulberry32(config.semilla)` nuevo. La elección se recuerda por `firma` = asignaturas ordenadas con `sort()` sin comparador (UTF-16) y unidas con «,»: un alumno con la misma combinación reutiliza la elección guardada (rama `guardado`) **aunque la ocupación haya cambiado** y no consume azar; la ocupación se ajusta con `+1` sobre la elección guardada.

### Rarezas que se reproducen [OBS]
- `pfPrepararMovimiento_` cuenta en `fuera` los bloques fuera de 0…34 y **nunca usa la cifra**: no se porta.
- `pfMetricasTrasMover_`: con `hasta === desde` el destino se agrega aunque el origen no sea del paralelo (como `pfBloquesConMovimiento_`); un destino fuera de 0…34 queda en los bloques nuevos pero no cuenta en las cifras; si origen y destino caen el mismo día, el día se recalcula una vez. Muta `al.conteos` y lo deja igual (runTestsPF l. 6044 lo comprueba).
- `pfMoverEnHistograma_`: si la casilla de origen queda en 0 o menos, **se borra la clave** (si vuelve, entra al final; con claves numéricas el orden de JS las pone de menor a mayor igual).
- Un alumno que repite un paralelo en su lista aparece dos veces en el índice y cuenta dos veces en `choques_del_paralelo` (comprobado en Node: 9 choques y 4 «alumnos» con un alumno repetido). Una fotografía armada por el motor nunca repite paralelos.
- `pfConflictosDelParalelo_` arma la clave del par con `otro + "|" + bloque` y la vuelve a partir con `split("|")`.
- `pfCambiosDesdeFoto_` ordena con `a < b ? -1 : 1` (UTF-16, nunca 0); `{}` como fotografía guardada es verdadero en JS (lista todo lo de ahora).
- El incremental es igual al recálculo completo (`estado_desde_fotografia` con los bloques nuevos y la fotografía con las reubicaciones) en todos los casos alcanzables probados, también con destinos fuera de rango, orígenes ajenos y cadenas de movimientos. La revisión encontró una excepción inalcanzable desde el catálogo: un bloque repetido en la lista del paralelo (H2).

### Diferencias con el pseudocódigo de HANDOFF §5.4 (manda el código)
- `antes` no se recalcula por alumno: sale de la preparación.
- Los bloques nuevos no se arman con `set`: se quitan todas las copias del origen y se agrega el destino si falta, conservando otros repetidos.
- La `firma` se ordena con `sort()` de JS (UTF-16), no con `sorted` por punto de código; el corte es `slice(0, limite || 10)`, no `[:limite]`.
- (Corregido en la revisión: la memoria por `firma`, la rama `guardado` y el destino fuera de 0…34 en los bloques nuevos **no** son diferencias; el pseudocódigo ya los hace así.)

### Decisiones de traducción [PROP, Sesión 10]
- **Ids de bloque numéricos** (aviso 3): `aplicar_movimiento`, `preparar_movimiento`, `metricas_tras_mover`, `sugerencias` y `conflictos_detallados` lanzan `TypeError` con un id que no es número (`"4"`, `True`, `None`). En JS `"4"` no es `===` a `4` (no encuentra el origen ni sus conflictos) y a la vez `conteos["4"]` sí lee el bloque 4: esa mezcla no se reproduce. La API convierte con `int` (convención de `backend/CLAUDE.md`). `NaN` y fuera de rango sí se aceptan, como en JS.
- Claves de `Object.prototype` (`constructor`…) como paralelo, firma o casilla, y bloques no enteros dentro de 0…34 → `NotImplementedError` (inalcanzables desde el catálogo).
- `choques_por_bloque` y `bloques_del_paralelo` usan los ids de bloque `int` como claves (convención de ids de bloque); el JSON es el de JS.
- La ocupación interna del modo reubicando se suma sin reordenar sus claves (nunca se devuelve y el orden no influye en `asignar_alumno`).
- `bloques_del_paralelo` pasa a minúsculas con `str.lower` (en Unicode raro puede diferir de `toLowerCase`; las actividades del catálogo son mayúsculas ASCII).

### Avisos de la revisión de la Sesión 9
1. Clave protegida: se agrega después de los conflictos de recursos, en modo antiguo, con la clave `bloquesProtegidos` (ver R-MOV-04).
2. `pfCompararSugerencias_` con `ordenar_v8` (`total=True` solo si ninguna cifra es `NaN` ni falta). Con `NaN` y menos de 64 sugerencias se reproduce el algoritmo de V8 (H8; prueba con valor escrito).
3. Ids `int`: ver decisiones de traducción.
4. **Para la Sesión 11:** al aplicar un movimiento de verdad hay que volver a armar los recursos (`construir_recursos` sobre la grilla nueva), como el original tras escribir la hoja. Aquí no se aplica nada: las sugerencias usan los recursos del contexto.
5. Rendimiento: ver «Entrega».
6. `pfResumenTrasMovimiento_` entra en esta sesión.

### Parte B: lo confirmado de V-07 [CONF Ignacio 2026-12-10]
Desde la Sesión RC2 (2026-12-16) esto describe el modo `"antiguo"`, el de por defecto; el modo `"v07"` completo está en specs/movimientos-confirmados.
- «{P} ya hace clases ahí (…)» → `ocupado`, **duro**; «{P} no está disponible en ese bloque» → `no_disponible`, blando; la clave protegida → `clave_protegida`, blando (sigue abierta en V-07: no se implementa ningún modo nuevo).
- `sugerencias_detalladas` no quita ni reordena destinos: el orden antiguo ya deja al final todo lo que tiene conflictos. `sugerencias` (modo antiguo) no cambia.
- No se implementa lo que espera a Ignacio: modos de la clave protegida, destino deshabilitado al final (propuesta del equipo), disponibilidad modificada como Cambio (Sesión 11).

### Preguntas para Ignacio o el equipo
1. (Ignacio, V-07, ya enviada como propuesta) Un destino **bloqueado** (dos clases a la vez), ¿va después de los que solo tienen avisos, o basta con el orden actual (todo lo que tiene conflictos al final)? Hoy `sugerencias_detalladas` conserva el orden antiguo. **Respondida (2026-12-14, HANDOFF V-07):** los destinos bloqueados van al final de la lista, deshabilitados y con su motivo; y la clave protegida deja de ser blanda: bloquea, salvo que el administrador lo confirme, y el cambio queda registrado [CONF Ignacio 2026-12-14]. Hecho en la Sesión RC2 (specs/movimientos-confirmados); `sugerencias` (modo antiguo, G-09 y G-10) no cambia.
2. (Equipo) Reubicando, la rama `guardado` reutiliza la elección de un alumno anterior con la misma combinación aunque la ocupación ya haya cambiado. Es una aproximación del original para ir rápido. ¿La versión nueva la conserva fuera del modo antiguo, o vuelve a elegir para cada alumno (más lento, ver «Entrega»)? **Respondida (2026-12-16, equipo):** se conserva la elección guardada por combinación, igual que en el código antiguo. Ignacio no pidió cambiarla y volver a elegir por alumno es más lento.
3. (Equipo, D2/V-13) Con las mediciones de abajo, ¿se duplica la estimación en TypeScript o basta Python en el servidor? **Sugerencia de Ignacio (2026-12-14), no es una decisión** [PROP]: mantener todo en Python y optimizar antes de duplicar código. Decide el equipo (sesión «Rendimiento»).

## Criterios de aceptación
- Dado el escenario B con mejora local, cuando se piden las 5 primeras sugerencias de CCC3003-01 desde el id 1 sin reubicar y reubicando, entonces son iguales (`==` y orden de claves) a G-09 y G-10.
- Dado cualquier paralelo del escenario B o de una grilla inventada, cuando se piden los 35 destinos sin y con reubicar (con o sin profesor supuesto y claves protegidas), entonces coinciden con `pfSugerencias_` en Node; igual `mejor_destino`, el análisis del paralelo y `aplicar_movimiento` a destinos fuera de rango.
- Dado un movimiento al azar, cuando se aplica, entonces el estado incremental es el del recálculo completo.
- Caso límite: dado un id de bloque `"1"`, cuando se piden sugerencias, entonces lanza `TypeError` (no devuelve una lista silenciosamente distinta).

## Verificación de punta a punta
Sin interfaz todavía: `cd backend && pytest tests/test_movimientos.py` reproduce G-09/G-10 desde `fixtures/escenario-b/` (datos inventados) y los asertos de runTestsPF; `tests/test_movimientos_vivo.py` compara con `PF_Todo.gs` en Node. Cuando exista la pantalla (16+), la coordinación abre el escenario B, pincha CCC3003-01 en Lu 3-4 y ve Ma 5-6 primero, con −1 alumno con choque y −7 ventanas.

## Entrega
2026-12-11, rama `sesion-10-movimientos` desde `main` (`74f75d7`).
- Pruebas nuevas: `tests/test_movimientos.py` (16: G-09, G-10 y runTestsPF l. 5761-5837, 5899-5909, 5933-5957, 5996-6015, 6034-6046, 6057-6079, 6245-6258, 6263-6273, 6276-6286, 6312-6317), `tests/test_movimientos_vivo.py` (27, en vivo con Node: escenario B con 3 configuraciones, 6 grillas inventadas, una de 2 000 alumnos, invariante en 8 × 60 movimientos, fixture de runTestsPF con orígenes y destinos raros, choques triples, histogramas, bloques tras mover, cambios desde la fotografía, `NaN` (H8), firma por UTF-16, entradas raras, ids de texto), `tests/test_movimientos_detalle.py` (8, parte B) y `tests/apoyo_movimientos.py` (grillas inventadas).
- `tests/test_metricas_fo.py`: el incremental y `metricas_tras_mover` de runTestsPF pasan a ser los de Python, comparados con el recálculo de Python **y** con Node (sin perder la comparación de la Sesión 6).
- runTestsPF que no se convierte: l. 6258 compara el resumen de `pfResumenDeContexto_` con su caché de Sheets (Sesión 13).
- Comparador fuera del repositorio (`vivo.py` en el scratchpad): 25 grillas inventadas, 3 364 llamadas a `pfSugerencias_` (cada paralelo desde cada bloque, sin y con reubicar, con y sin profesor supuesto; 35 destinos cada una), más `pfMejorDestino_`, el análisis y `pfAplicarMovimiento_` a destinos raros de cada paralelo: 0 diferencias; en esas grillas hubo 9 888 sugerencias con reubicaciones, 4 710 con conflictos y 425 con clave protegida.
- Mutaciones a mano: 22 en el código nuevo, cada una revertida. La primera tanda dejó 2 vivas (la `firma` sin ordenar y no saltar las réplicas en `bloques_del_paralelo`): se agregaron dos pruebas y ahora fallan. Total: 21 detectadas y 1 equivalente (ordenar la `firma` por punto de código en vez de UTF-16: la firma solo agrupa, y cualquier orden fijo da los mismos grupos).
- **Rendimiento** (aviso 5, para D2/V-13; Linux, Python 3.13.18, Node 22.23.5; `sugerencias` con 35 destinos del paralelo con más inscritos, mejor de 3-5):

| Escenario | Inscritos | Python sin / con reubicar | Node sin / con reubicar |
|---|---|---|---|
| B (9 alumnos) | 4 | 3,2 ms / 8,7 ms | 0,5 ms / 1,3 ms |
| Inventada, 2 000 alumnos | 208 | 0,14 s / 1,24 s | 0,011 s / 0,16 s |
| Inventada, 6 000 alumnos | 589 | 0,49 s / 3,3 s | 0,031 s / 0,43 s |

  Reubicando, el 84 % del tiempo está en `asignar_alumno` (mejora local de la Sesión 7, sobre todo `ventana_dia`), no en el código de esta sesión. Sin reubicar es razonable; reubicando, 1-3 s por clic es lento para una pantalla interactiva. No se optimizó (pedido: no optimizar si es razonable): queda para D2/V-13.
- Pendiente: revisión en una sesión nueva que vea solo el cambio, el original y el criterio de paridad (skill `portar-funcion`, paso 8).

## Revisión
2026-12-11, revisión independiente en la rama `claude/intelligent-goldberg-5l2nl1` (desde `origin/sesion-10-movimientos`, `b59848a`; `main` ya la había fusionado en `373a2da` con el mismo árbol). Se leyó cada función contra `PF_Todo.gs` (l. 1096-1660, 1877 y 2836) y se comparó con Node con un comparador propio (`tools/paridad/diferencial-movimientos/`), sin reutilizar el de la sesión ni `tests/apoyo_movimientos.py`.

### Hallazgos
- **H1 (documentación, corregido).** La nota agregada a HANDOFF §5.4 y la lista «Diferencias con el pseudocódigo» decían que la memoria por `firma` (rama `guardado`) y el destino fuera de 0…34 en los bloques nuevos eran diferencias; el pseudocódigo ya hace las dos cosas (`if firma in memo: …`, `… | {hasta}`). Faltaban dos diferencias reales: la `firma` se ordena con `sort()` de JS (UTF-16; `sorted` de Python va por punto de código) y el corte es `slice(0, limite || 10)` (`[:0]` del pseudocódigo daría `[]`; JS da 10). No es alcanzable como error de código (el motor ya hace lo correcto); se corrigieron la nota de §5.4 y la lista del SPEC.
- **H2 ([OBS], rareza del original, inalcanzable).** Entrada: `bloquesPorParalelo = {"C-01": [3, 3], "A-01": [3, 8]}`, fotografía `[["C-01", "A-01"], ["A-01"]]`, `pfAplicarMovimiento_(est, ctx, "C-01", 3, 5)`. Node: estado incremental con `totChoques` 1 (resta una sola clase del bloque 3) y bloques nuevos `[5]` (quita las dos copias); el recálculo con esos bloques da `totChoques` 0. Python: lo mismo (igual a Node con orden de claves). El SPEC decía que no se había encontrado un caso en que el original rompiera el invariante; este lo rompe, pero `pfConstruirCatalogo_` arma los bloques con un conjunto (l. 322 y 337-342), así que no se alcanza desde el catálogo. Se corrigió la frase del SPEC y se agregó una prueba que fija el comportamiento (`test_movimientos_revision.py`). **Para la Sesión 11:** si el paralelo nuevo o un cambio pueden dejar bloques repetidos, deduplicarlos al aplicar.
- **H3 (pruebas, corregido).** Cuatro mutaciones nuevas sobrevivían a las 732 pruebas y al comparador, aunque el código es correcto: M14 (`mejor_destino` sin saltar un primer destino con conflictos; alcanzable si todos los destinos tienen alguno, p. ej. todo protegido), M19 y M19b (corte por defecto 8 → 10 en `conflictos_del_bloque` y `conflictos_del_paralelo` sin `limite`) y M22 (orden de `cambios_desde_foto` por punto de código en vez de UTF-16). Se agregaron tres pruebas contra Node que las detectan (`test_movimientos_revision.py`).
- **H4 (documentación, corregido).** Tres firmas públicas que lanzan `TypeError` con un id que no es número no lo decían: `metricas_tras_mover`, `resumen_tras_movimiento` y `conflictos_detallados`. Se agregó una línea a cada docstring.

No se encontró ninguna entrada en que Python y Node den resultados distintos (fuera de H8): no se cambió código del motor salvo los docstrings.

### Comparador diferencial
160 escenarios inventados (semillas 11, 22, 33 y 44; 40 cada una): **54 005 llamadas**, con 383 192 sugerencias (86 073 con reubicaciones, 65 736 con conflictos y 19 338 con clave protegida), 3 273 pasos de cadenas de movimientos, `profesorSupuesto`, paralelos con dos y tres bloques, externos, sin alumnos y con choques triples, destinos fuera de rango (`-1`, `35`, `40`, `NaN`, `Infinity`, `-0`, `2³¹`), orígenes ajenos y límites `0`, negativo, `NaN`, `2.7`, `50` y `null`. Resultado: 54 003 iguales con `==` y con orden de claves, 0 reales y **2 H8** (las dos: `pfAplicarMovimiento_` reubicando a destino `NaN`; con `ordenar_numeros` de V8 12.4 en todo el motor coinciden con Node 22, porque el `NaN` queda en otro lugar de los bloques nuevos y cambia la elección). Las salidas de Node tenían `NaN`, `Infinity` y `-0`, todos iguales en Python. Python no modificó lo que recibe en ninguna llamada. **Invariante:** el incremental fue igual al recálculo en los 3 273 pasos de las cadenas, en Python y en Node.

### Decisiones [PROP] juzgadas
- **Ids que no son números → `TypeError`.** Coherente con las Sesiones 7 a 9 (`NotImplementedError`/`TypeError` en lo inalcanzable o lo que en JS da otro resultado sin avisar). En el original los ids siempre son números: `pfAnalizarCelda_` calcula el origen desde el día y el bloque de la celda (l. 4126), `pfValidarOrigen_` usa `pfIdBloqueDeFila_` y `pfVistaPrevia` convierte el destino con `Number(p.destino)` (l. 2863); el catálogo los arma con `Number(b)` y `ids_bloques` da `int`. Ningún camino del catálogo ni de la fotografía entrega un id en texto; solo la futura API podría (un JSON con `"4"`). Se mantiene: la API convierte con `int` (como `Number(p.destino)` del original) y valida 0…34 antes de llamar. Con H4 queda documentado en todas las firmas públicas. Comprobado en Node: con `bloqueDesde = "1"`, `pfSugerencias_` devuelve 34 destinos sin quitar el origen de los inscritos (cifras distintas, sin aviso).
- **`pfResumenTrasMovimiento_` en esta sesión:** bien. Solo depende de `aplicar_movimiento` y `armar_resumen`; sus 5 asertos de runTestsPF (l. 6250-6257) están en pytest; el de l. 6258 compara con la caché de Sheets (Sesión 13).
- **Parte B (`detalle.py`):** implementa solo lo confirmado el 2026-12-10 («ya hace clases ahí» duro; «no está disponible» blando, R-MOV-11; la clave protegida blanda porque sigue abierta), no cambia `sugerencias` ni su orden (lo comprueba al armar cada sugerencia: los textos deben coincidir con `conflictos`) y no adelanta los modos de la clave protegida ni el destino deshabilitado. Observación: copia la lógica de `recursos.conflictos` e importa tres funciones privadas de `recursos.py` (`_propia`, `_con_profesor`, `_de_bloque`); si la Sesión 11 necesita los tipos en la validación, conviene que `recursos` devuelva los conflictos con su código y que el texto se derive de ellos, en vez de mantener dos copias.
- **Preguntas del SPEC:** la 1 está bien dirigida a Ignacio (es la de V-07 ya enviada) y la 3 al equipo (D2/V-13, técnica). La 2 es del equipo mientras el modo antiguo sea el que se muestra; si el equipo decide volver a elegir por alumno fuera del modo antiguo, las cifras que ve la coordinación cambian y habría que contárselo a Ignacio como propuesta.
- **Nota de HANDOFF §5.4:** inexacta (H1); corregida.

### Mutaciones de la revisión (distintas de las 22 de la sesión)
24 mutaciones, cada una revertida: rama `guardado` (nunca reutilizar; sin `+1` a la ocupación), `firma` (por paralelos; sin repetidos), ocupación (sin copiar), rechazo sin devolver al alumno, aceptación con `<=`, `salen` con la lista vieja, reubicar solo si hay más choques, `<= 0` en `mejor_destino`, `limite is not None` en vez de `|| 10`, la clave `clavesProtegidas`, la clave protegida antes de los recursos, `mejor_destino` sin saltar conflictos, `total=True` siempre, histograma con `< 0` y sin reordenar, el mismo día dos veces, `agregar` sin `hasta === desde`, cortes por defecto 8 → 10, `bloques_con_movimiento` sin el orden de JS, `cambios_desde_foto` por punto de código. Con las pruebas de la Sesión 10: 17 detectadas y 7 vivas. De las vivas, 4 eran huecos de prueba (H3, ahora detectadas) y 3 son equivalentes: «ocupación sin copiar» tal como se escribió (`ordenar_claves` ya devuelve un dict nuevo; la versión que de verdad no copia se detecta), `total=True` siempre (`ordenar_v8` solo mira `total` con 64 elementos o más y nunca hay más de 34 sugerencias) y la `firma` sin repetidos (solo cambia algo si un alumno repite asignatura, cosa que la fotografía no produce). Total: 21 detectadas y 3 equivalentes.

### Revisado y correcto
- `aplicar_movimiento` reubicando: un `mulberry32(config.semilla)` nuevo por llamada (por destino); `firma` con `sort()` UTF-16 unida con «,»; rama `guardado` sin consumir azar y con `+1` sobre la elección guardada; alumnos en el orden del índice inverso; ocupación copiada (el orden de sus claves no influye: `asignar_alumno` solo la lee); `−1`/`+1` de `pfCambiarOcupacion_`; criterio de aceptación; `salen` con `indexOf` estricto; cifras «sin reubicar» y deltas; resumen con las claves en el orden de JS.
- `preparar_movimiento` y `metricas_tras_mover`: `hasta === desde` agrega el destino aunque el origen no sea del paralelo; un destino fuera de 0…34 no cuenta; un origen ajeno no se quita; el día repetido se recalcula una vez; `al.conteos` se muta y se restaura; `fuera` no se porta (sin uso).
- `mover_en_histograma`: borra la casilla en 0 o menos (también si no existía: queda en −1 y se borra) y deja las claves en el orden de JS.
- `sugerencias`, `comparar_sugerencias`, `mejor_destino`: saltan el origen y los bloques propios con `===`; la clave protegida se lee de `bloquesProtegidos`, va después de los conflictos de recursos y con el texto exacto; `slice(0, limite || 10)` con 0, negativo, `NaN`, decimales y más de 35; `ordenar_v8` con `total` solo sin `NaN` (irrelevante con menos de 64); `mejor_destino` devuelve `None` con un externo y usa `< 0`.
- Análisis del paralelo: `a.paralelo < b.paralelo ? -1 : 1` (nunca 0, con claves distintas es un orden); `etiqueta_bloque` y `join(",")`; la rareza del alumno que repite un paralelo (comprobada otra vez en Node con una fotografía inventada en que un alumno lleva dos veces A-01: Python y Node dan 8 choques y 3 alumnos); la clave `otro|bloque` partida con `split`.
- Orden de claves: se revisaron todos los dicts que se copian o arman en `movimientos/` (índice, ocupación, estado clonado, histogramas, bloques tras mover, `choques_por_bloque`, pares, filas, `bloques_del_paralelo`, cambios, resumen): todos en el orden de JS; también con paralelos de nombre numérico (`"7"`, `"3"`), comparados con Node.
- `resumen_tras_movimiento`: asertos de runTestsPF l. 6250-6257 en pytest.
- G-09 y G-10: se calculan desde el catálogo, la fotografía y los recursos de Python con las mismas llamadas que `generar-esperados.js` (l. 120-129) y se comparan con `==` y con el orden de las claves, sin tolerancia.
- `test_metricas_fo.py`: con `git diff 74f75d7..origin/sesion-10-movimientos` no se perdió ninguna comparación con Node (el incremental de Node sigue comparándose con el recálculo, y ahora también con el de Python).
- runTestsPF: todos los asertos de estas 19 funciones desde l. 5696 están en pytest, salvo l. 6258 (caché de Sheets). Los de l. 6288-6318 que quedan fuera son de `pfPorQueReparto_` (Sesión 12).
- Rendimiento: 2 000 alumnos (`grilla_inventada(99, salas=8, asignaturas=30)`, 208 inscritos), 35 destinos: Python 0,148 s sin reubicar y 1,255 s reubicando; Node 0,010 s y 0,161 s (PROGRESO: 0,14 / 1,24 y 0,011 / 0,16). No se optimizó.
- INVENTARIO: 19 filas «con paridad (Sesión 10: …)» con destino `movimientos/<módulo>.py`; el resumen cuadra con las 537 filas (180 pendientes del motor o la API, 169 de interfaz, 94 con paridad, 88 no migrar, 4 como pruebas, 2 por revisar); siguen las 27 notas «Decisión 2026-12-10». ARQUITECTURA, `backend/CLAUDE.md` y HOJA-DE-RUTA dicen Sesión 10 hecha y la 11 con rearmar los recursos tras aplicar, V-07 en la validación y G-11.
- Sin datos reales en ningún archivo; módulos de 34 a 244 líneas; `motor/movimientos/` no importa nada de E/S.

### Verificación de la revisión
`cd backend && .venv/bin/python -m pytest -rs`: **736 pruebas pasan**, ninguna omitida (732 + 4 de `test_movimientos_revision.py`), Python 3.13.18, Node 22.23.5, Linux. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js` sin cambios; `comparar-handoff.js` 112/112; `legacy/` sin cambios.

