# Rendimiento · Mover y verificar más rápido (motor)

## Encargo
- Funcionalidad y responsable: que mover una clase, verificar un destino y las sugerencias tarden menos, sin cambiar ningún resultado. Sesión de Claude Code a pedido del equipo.
- Sesión (id; su ficha está en `docs/sesiones/rendimiento.md`) y tipo: Rendimiento, operación.
- Tarjeta de GitHub Projects: no se usa.
- Usuario, situación concreta y decisión que necesita tomar: quien arma el horario mueve una clase y compara destinos. Con todos los alumnos simulados (unos 26 000), mover tardaba unos 5 s y verificar un destino 11-12 s (specs/consultas-mover, specs/escenario-consultas H4). El equipo decidió (ARQUITECTURA A17, 2026-12-21) **no duplicar la estimación en TypeScript**: el cálculo sigue en Python y se optimiza.
- Estado: hecha y revisada (2026-12-21).
- Fecha y resultado de la revisión: 2026-12-21, revisión independiente con Claude Code: ninguna vía rápida cambia un resultado; sin correcciones, tres observaciones menores (ver «Revisión»).

## Comportamiento actual y cambio solicitado
No cambia nada de lo que se calcula ni de cuándo se pide (fuera de alcance: `frontend/`, `backend/app/` y responder antes y avisar al terminar, specs/despliegue pregunta 4). Solo cambia cuánto tarda el motor en `backend/motor/fotografia/`, `movimientos/` y `cambios/`. El recorrido, la aritmética y los desempates son los mismos en el modo antiguo y en los corregidos (`modoNormalizacion: "v09"`, `modoVentanas: "v23"` y V-07 en `"v07"`), que siguen dando, cada uno, lo mismo que antes. Ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia (ARQUITECTURA A10).

## Datos e interfaces
- **Escenario de medición** (inventado): `grilla_inventada(1, salas=8, asignaturas=30, alumnos=2600)` de `backend/tests/apoyo_movimientos.py`, con cada fila de la predicción repetida 10 veces: **26 000 alumnos simulados**, R = 10, 62 paralelos. Se mueve el paralelo con más inscritos, `ZPB1015-01` (2 590 alumnos simulados), desde Ma 11-12 (12) a Lu 3-4 (1), sala 9: el primer destino que `validar_simulacion` deja pasar sin bloqueo, para que `mover_clase(modo="v07")` lo acepte. Mismo escenario que la revisión de la 13e2.
- **Script:** `specs/rendimiento/medir.py` (desde `backend/`: `.venv/bin/python ../specs/rendimiento/medir.py --veces 3`; `--perfil` agrega cProfile; `--modo antiguo|corregido`, `--solo <caso>`). Mide seis casos en los dos modos e imprime una **huella** (sha256 del JSON del resultado) de cada uno: la huella de antes y la de después tienen que ser la misma.
  - `fotografia`: un reparto completo (`construir_fotografia`).
  - `mover`: `cambios.mover_clase(modo="v07")`: reparte de nuevo a todos y guarda el Cambio.
  - `verificar`: `cambios.verificar_destino` (`/simular` con «repartir»): el reparto de la grilla de ahora («antes») y el de la grilla movida.
  - `sugerencias`: `sugerencias_detalladas` reubicando, los 34 destinos, modo `"v07"` (`/sugerencias`).
  - `sug_antiguo`: lo mismo en el modo antiguo de V-07, sin reubicar y reubicando.
  - `afectados`: `resumen_tras_movimiento` reubicando (`/simular` con «afectados»).
  - `verif_antes` (después): `verificar` con el `antes` ya calculado (`antes=`, nuevo).
- **Máquina:** contenedor de Claude Code en la nube, Linux 6.18, Intel Xeon @ 2,30 GHz, 4 núcleos, Python 3.13.18, Node 22.23.5. Un proceso, sin otra carga; el mejor de 3.

## Funciones antiguas que cubre
Ninguna nueva: no se porta nada. Las funciones optimizadas ya estaban portadas y conservan su fila de `docs/INVENTARIO.md` (`pfAsignarAlumno_`, `pfBusquedaLocal_`, `pfBacktrack_`, `pfConstruirFotografia_`, `pfAplicarMovimiento_`, `pfMetricasTrasMover_`, `pfMoverEnHistograma_`, `aplicarMovimiento`, `simularDestino`). No cambia ningún estado del inventario.

## Medición antes de cambiar nada
Tiempos (el mejor de 3, en segundos):

| Caso | Antiguo | Corregido |
|---|---|---|
| `fotografia` (un reparto) | 6,66 | 6,54 |
| `mover` | 7,77 | 7,58 |
| `verificar` | 14,55 | 14,65 |
| `sugerencias` (`"v07"`, reubicando) | 3,69 | 3,71 |
| `sug_antiguo` (sin y con reubicar) | 5,82 | 5,49 |
| `afectados` | 0,44 | 0,43 |

En esta máquina todo es algo más lento que en la de la 13e2 (mover 5 s, verificar 11 s); la proporción es la misma.

**Dónde se va el tiempo** (cProfile, tiempo acumulado en % del caso, modo antiguo; el perfilador infla las funciones pequeñas, así que las cifras son de orden):

| Caso | Desglose |
|---|---|
| `fotografia` | `asignar_alumno` 99 %: mejora local (`busqueda_local`) 82 %, de eso `ventana_de_conteos` 52 % y `sumar_bloques` 22 %; `backtrack` 6 % |
| `mover` | un reparto 85 %; los dos `resumen_de_trabajo` completos, solo para «alumnos con choque», 7 %; `estado_desde_fotografia` 6 % |
| `verificar` | dos repartos completos (el de antes y el de después) 89 %; `estado_desde_fotografia` 6 %; `armar_resumen` 3 % |
| `sugerencias` | 34 × `aplicar_movimiento`: reubicar (`asignar_alumno`) 41 %, `metricas_tras_mover` 21 %, `mover_en_histograma` (reordena el histograma en cada alumno) 20 %, sumar a la ocupación 7 % |

Lo común: la mejora local de cada alumno recalcula la ventana de los 5 días en cada paralelo que prueba, y cada lectura de una casilla pasa por las comprobaciones de tipos de JS (`verdadero`, `_veces`, `numero_js`…) pensadas para valores raros que en la fotografía nunca aparecen (los conteos son siempre `int`).

## Ideas: cuáles valen la pena (decisión con la medición)
1. **Evitar trabajo repetido en `asignar_alumno`: sí, y es lo que más rinde.** Es el 80-90 % de todo.
   - *Vía rápida para conteos `int`* (`fotografia/enteros.py`): `dia_enteros` calcula `ventana_dia` sin comprobar tipos (`k` clases en un bloque suman el hueco con el anterior y `k − 1` traslapes, como las `k` vueltas del original), y si encuentra una casilla que no es `int` usa la general. `VentanaRapida` calcula el umbral una vez, en el mismo punto donde el original lo calcula por primera vez (en `"v23"` la ventana ideal inválida lanza ahí).
   - *Solo los días tocados:* la mejora local guarda la ventana de cada día y rehace solo los días de las casillas que suma o resta. La suma de `int` es exacta en cualquier orden, así que `penalizar_ventana(suma)` es la misma.
   - *Memo por reparto* (`nuevo_memo`): las ranuras de `backtrack` y las casillas de cada paralelo dependen solo de `bloques_por_paralelo`, que no cambia mientras se reparte; se calculan una vez por paralelo. Un paralelo cuyos bloques lanzan al leerlos (claves del prototipo, valores raros) queda marcado y va siempre por la vía general, que lanza en el mismo punto que antes. `construir_fotografia` crea uno; `aplicar_movimiento`, uno por llamada (sus bloques nuevos).
   - *Sumar a la ocupación* (`sumar_ocupacion_rapida`) y `_carga` de `backtrack`: con clave de texto y valor `int`, la suma directa; si no, la general.
2. **No repartir dos veces: sí donde se puede sin tocar `backend/app/`.**
   - `mover_clase` repartía una vez, pero armaba dos resúmenes completos (choques principales, desbalance…) y un contexto con recursos solo para leer «alumnos con choque» antes y después. `_con_choque` hace la misma cuenta que `armar_resumen` (`conCarga − histChoques[0]`, en double, ÷ R con `_dividir`) sin el resto. Lo que se deja de calcular son cifras que `mover_clase` nunca usó; las excepciones que ahí podían salir son de datos que no llegan desde el catálogo (claves del prototipo como bloque).
   - `verificar_destino` reparte dos veces: la grilla de ahora («antes») y la movida. El «antes» es el mismo para todos los destinos de una clase mientras la grilla no cambie, pero guardarlo es de la API (el motor no guarda estado). Se agrega `antes=` (como ya tenía `simular_destino`): con él, `verificar` baja de 5,1 a 2,5 s. **Que la API lo use queda para una sesión de `backend/app/`** (ver la ficha).
3. **Repartir la verificación de varios destinos en paralelo: no por ahora.** Con `antes=`, cada destino cuesta un reparto (≈ 2,5 s): «Verificar todos» con 34 destinos serían ≈ 85 s en un núcleo, ≈ 25 s en los 4 de esta máquina en el mejor caso. Hacerlo pide procesos (el GIL no deja usar hilos), copiar la grilla y las 26 000 filas a cada uno y que la API los orqueste en un servidor de un solo proceso (`backend/CLAUDE.md`): es de `backend/app/` y del despliegue, fuera de esta sesión. Con lo de arriba, una verificación ya tarda la mitad que antes de la sesión una sola; se deja como propuesta medida para el equipo.
4. **Lo que queda y no es de los módulos de esta sesión:** con el reparto ya rápido, `estado_desde_fotografia` (0,44 s por reparto) y `armar_resumen` (0,30 s, sobre todo `choques_principales`) son el 25-35 % de `mover` y `verificar`. Están en `motor/metricas/` y `motor/resumen/`; la misma técnica (vía rápida para `int` con la general de respaldo) los bajaría. Propuesta para otra sesión.

Lo que se descartó: memorizar alumnos repetidos (las réplicas de un alumno ven otra ocupación y otros números del `mulberry32`, así que su reparto puede ser otro); cambiar funciones comunes de `objeto_js.py`, `formato.py` o `metricas/` (fuera de los módulos de la ficha: las vías rápidas son locales y caen en esas funciones).

## Reglas y decisiones abiertas
- **Obligatoria (ficha):** mismo resultado, en el mismo orden y tipo, en todos los modos. Cada vía rápida solo se toma cuando los datos son los que la fotografía produce (`int` exactos, claves de texto, histogramas ya ordenados por `clonar_estado`); en cualquier otro caso se usa la función de antes, tal cual.
- `asignar_alumno(memo=…)`, `backtrack(memo=…)` y `busqueda_local(memo=…)` son nuevos y opcionales (por palabra clave). Un memo vale para un solo `bloques_por_paralelo` y una `ocupacion` a la que entre llamadas solo se le suman claves de texto. Sin memo, todo es como antes.
- `mover_en_histograma_ordenado` es interna de `aplicar_movimiento`: supone el histograma en el orden de JS; `mover_en_histograma` (la portada) no cambia.
- Módulos nuevos: `fotografia/enteros.py` (vía rápida) y `fotografia/lectura.py` (las lecturas al estilo JS que estaban en `asignacion.py`, que pasaba de 400 líneas; `asignacion.py` las sigue importando, y `_es_propia_o_falta` se importa desde ahí como antes).
- Sin preguntas para Ignacio. Para el equipo: pregunta 1 abajo.

### Preguntas para el equipo
1. ¿La API guarda el «antes» de la verificación (el resumen de repartir la grilla vigente) y lo pasa con `antes=`? Baja `/simular` «repartir» a la mitad. Es de una sesión de `backend/app/`; no frena.
2. ¿Vale la pena «Verificar todos» en paralelo (idea 3), una vez guardado el «antes»? Necesita procesos y decidir cuántos núcleos tiene el servidor. No frena.

## Criterios de aceptación
1. Dado el escenario de medición, cuando se corre `medir.py` antes y después, entonces las huellas de los seis casos son iguales en el modo antiguo y en el corregido.
2. Dado cualquier conteo `int` de 35 casillas (también negativos) y los dos modos de ventanas, cuando se calcula la ventana de un día o de la semana por la vía rápida, entonces es igual, en valor y tipo, a `ventana_dia` y `ventana_de_conteos`.
3. Dada una casilla que no es `int` (`None`, `1.5`, `True`, `"1"`) o bloques raros (`"05"`, `NaN`, `40`, `-1`, texto), cuando se reparte, entonces se usa la vía general y el resultado es el de antes.
4. Dada la grilla de ahora, cuando se verifica un destino con `antes=` (el resumen de esa grilla), entonces el resultado es el mismo que sin él.
5. `pytest` completo, con las pruebas de paridad, pasa sin cambiar ninguna; `node tools/paridad/generar-esperados.js` no cambia ningún archivo.

## Verificación de punta a punta
- `cd backend && pytest`: todas. `tests/test_rendimiento.py` (35 nuevas) compara cada vía rápida con la general: días y semana en los dos modos (3 000 conteos al azar con `mulberry32`), claves y ocupación, histograma ordenado, fotografía completa con y sin vía rápida y memo (3 grillas × antiguo, corregido y ventana ideal 1), `busqueda_local` por las dos vías, bloques raros, `aplicar_movimiento` reubicando en los 35 destinos con y sin las optimizaciones (antiguo y corregido), `_con_choque` contra el resumen (R = 1, 3, `None`, 0 y sin histograma) y `verificar_destino` con y sin `antes`.
- Se comprobó que las pruebas detectan un error: rompiendo a propósito qué días se rehacen, la mejora local no termina; dejando el histograma sin reordenar, fallan 3.
- `tools/paridad/diferencial-movimientos/comparar.py "$PWD" 30 1` (revisión de la Sesión 10, contra el original en Node): 11 301 llamadas iguales y 1 «H8» (la diferencia conocida del orden de V8 en Node 22); el invariante «incremental == recálculo» se cumple.
- `medir.py --veces 3`: tabla de «Entrega».

## Entrega
Tiempos después (el mismo escenario, la misma máquina, el mejor de 3, en segundos). Todas las huellas iguales a las de antes:

| Caso | Antiguo antes → después | Corregido antes → después | Huella (antiguo / corregido) |
|---|---|---|---|
| `fotografia` (un reparto) | 6,66 → **1,75** | 6,54 → **1,63** | `8966c205` / `8966c205` |
| `mover` | 7,77 → **2,34** | 7,58 → **2,14** | `df1e756e` / `3d1e7a24` |
| `verificar` | 14,55 → **5,11** | 14,65 → **4,74** | `df27aa0e` / `77cb78a5` |
| `verificar` con `antes=` | — → **2,55** | — → **2,39** | igual a `verificar` |
| `sugerencias` (`"v07"`, reubicando) | 3,69 → **1,12** | 3,71 → **1,13** | `b82239e5` / `b225623f` |
| `sug_antiguo` | 5,82 → **1,62** | 5,49 → **1,62** | `9b0363aa` / `43350c1c` |
| `afectados` | 0,44 → **0,36** | 0,43 → **0,36** | `0bbda7ba` / `5e0cb047` |

Mover tarda un 30 % de lo que tardaba, verificar un 35 % (un 17 % si la API pasa `antes=`) y las sugerencias un 30 %. Desglose después: en `fotografia`, la mejora local es la mitad y `backtrack` el 17 %; en `mover` y `verificar`, `estado_desde_fotografia` y `armar_resumen` son ya la cuarta parte o más (idea 4).

- Cambian `backend/motor/fotografia/` (`asignacion.py`; nuevos `enteros.py` y `lectura.py`), `backend/motor/movimientos/` (`aplicar.py`, `estado.py`, `incremental.py`), `backend/motor/cambios/` (`pendientes.py`, `verificacion.py`), `backend/tests/test_rendimiento.py` y este SPEC con `medir.py`. No cambian `backend/app/`, `frontend/`, `legacy/` ni `tools/paridad/esperados/`.
- `pytest`: 1 959 pasan y 1 se salta (la copia real); antes de la sesión, 1 918 y 1. Las 41 nuevas: 35 de `test_rendimiento.py` y 6 de las pruebas por módulo (`test_motor_puro.py`, `test_llamados_con_modo.py`) sobre los dos módulos nuevos.
- Revisión independiente: 2026-12-21, sin correcciones (ver «Revisión»).

## Revisión
2026-12-21, con Claude Code: revisión independiente sobre `origin/claude/determined-newton-1skpoz` (`244e10b`; cambio revisado: `git diff origin/main...244e10b`). Se leyeron las funciones optimizadas contra su original (`PF_Todo.gs › pfVentanaDia_`, `pfVentanaDeConteos_`, `pfBusquedaLocal_`, `pfSumarBloques_`, `pfAsignarAlumno_`, `pfMoverEnHistograma_`, `pfArmarResumen_`) y contra la versión portada que reemplazan, y se buscó un caso que rompiera la equivalencia.

- **`dia_enteros` contra `ventana_dia`: iguales.** Con `k > 0` clases en un bloque, las `k` vueltas del original suman el hueco con el bloque anterior (nunca negativo entre bloques distintos) y `k − 1` traslapes; con `k < 0` el bloque es verdadero (marca primero y último) y no da vueltas ni suma a `n`. El traslape sale del mismo `comprobar_modo` (7 en el antiguo, 0 en `"v23"`) y lanza en el mismo punto con un modo desconocido, también en `metricas_tras_mover`. Una casilla que no es `int` (o `bool`) y una lista corta van a la general.
- **Solo los días tocados en `busqueda_enteros`: correcto.** Los conteos solo cambian en las casillas que devuelve `sumar` (las mismas que toca `sumar_bloques`: `_indice_conteo` aplica el mismo filtro), y después de cada suma o resta se rehacen sus días; con `_GENERAL`, los cinco. La suma de `int` es exacta en cualquier orden. Mutante de prueba: rehaciendo solo el primer día tocado, la mejora local no termina (lo mismo que anotó la sesión).
- **Umbral y excepciones: en el mismo punto.** `VentanaRapida.dias` calcula el umbral (y, en `"v23"`, `VentanaIdealInvalida`) en el primer curso con paralelo, antes de restar sus bloques: es donde la versión portada llama por primera vez a `ventana_de_conteos`, que también calcula el umbral antes que los días. Sin cursos con paralelo, no se calcula, como antes. El orden de lecturas que pueden lanzar (`_identicos`, después los bloques del candidato) es el mismo.
- **Memo y `_GENERAL`: correctos.** Ranuras y casillas dependen solo de `clave_js(p)` y de `bloques_por_paralelo`; las listas guardadas no se modifican (`backtrack` y `sumar` solo las recorren). Un paralelo cuyos bloques lanzan queda en `_GENERAL` y `sumar_bloques` o la comprobación de choque general lanzan en el mismo elemento y con los mismos cambios parciales que antes; las ranuras que lanzan no se guardan y vuelven a lanzar.
- **Atajo de claves de la ocupación en `asignar_alumno`: correcto para quien lo usa.** `construir_fotografia` y `aplicar_movimiento` solo le suman claves de texto entre alumnos (`sumar_ocupacion_rapida` y `sumar_ocupacion` pasan por `clave_js`), así que `claves_texto` no haría nada y `convertidas` sería falso. `_carga` y `sumar_ocupacion_rapida` solo atajan con un `int` propio (`type(v) is int`, `"__proto__"` excluido), que es lo que la general devolvería.
- **`mover_en_histograma_ordenado`: igual a la general con el histograma ordenado.** `clonar_estado` lo ordena y `aplicar_movimiento` no lo toca de otra forma; si ninguna clave se va ni llega, `ordenar_claves` de la general devolvería el mismo orden. Con `desde == hacia` y valor 1 se borra y vuelve a entrar al final, y se reordena, como la general. `clave_rapida` escribe un `int` de hasta 2⁵³ igual que `clave_js`.
- **`_con_choque` contra `armar_resumen`: la misma cuenta** (`replicas_o_uno` y luego `r || 1`, `conCarga − (histChoques[0] || 0)` en double y `_dividir`). Ver la observación 1.
- **`verificar_destino(antes=…)` y `_curso`:** sin `antes` es la función de antes; `norm.curso` es pura en `p` y en el modo del catálogo, y si lanza no se guarda.

**Comprobado:**
- `pytest`: 1 959 pasan y 1 se salta. `node tools/paridad/generar-esperados.js`: 21 archivos, `git status` sin cambios.
- `tools/paridad/diferencial-movimientos/comparar.py "$PWD" 40 77` (semilla distinta de la de la sesión): 13 580 llamadas `IGUAL`, ninguna `REAL`; el invariante incremental == recálculo se cumple.
- `medir.py` con el código de **antes** (un worktree en la base, `7f88b4d`) y con el de la rama: las doce huellas son iguales entre sí y a las de «Entrega» (antiguo `8966c205`, `df1e756e`, `df27aa0e`, `b82239e5`, `9b0363aa`, `0bbda7ba`; corregido `8966c205`, `3d1e7a24`, `77cb78a5`, `b225623f`, `43350c1c`, `5e0cb047`). Tiempos en esta máquina (Xeon, Python 3.13.18, una vez): mover 8,0 → 2,2 s y verificar 15,2 → 5,0 s en el antiguo.
- Un comparador propio al azar (fuera del repositorio, dos semillas): 120 000 días (`int` de −2 a 50, listas de 7, 20, 35 y 40, los dos modos) contra `ventana_dia`, en valor y tipo; 5 000 escenarios de `busqueda_local` por la vía rápida (con y sin memo) contra la general forzada, con bloques raros (`"05"`, `2.5`, `NaN`, `40`, `-1`, `"7"`, `True`, `None`, `-0.0`, dicts con `length`, bloque repetido en el paralelo), conteos iniciales negativos, ids no texto, ventana ideal inválida en `"v23"` y en el antiguo (compara asignación, conteos, ocupación con su orden y la excepción); 5 000 repartos de varios alumnos con y sin memo, también con una clave no texto en la ocupación inicial; y 40 000 cadenas de `mover_en_histograma_ordenado` contra la general, con claves `"1.5"`, decimales y negativos. **Cero diferencias.**

### Hallazgos
Ningún bug; nada corregido. Tres observaciones, que no cambian resultados:
- **O1 (aceptado por la sesión).** `mover_clase` ya no arma los dos resúmenes ni el contexto de la grilla movida, así que deja de lanzar lo que `armar_resumen` o `contexto_de_trabajo(nuevo)` lanzaran con una fotografía o un catálogo raros. Desde la grilla y `repartir_de_nuevo` no se llega ahí; el SPEC ya lo dice en la idea 2.
- **O2 (contrato del memo).** El atajo de `asignar_alumno(memo=…)` confía en que entre llamadas a la ocupación solo se le sumen claves de texto; no se comprueba. Si alguien le agrega una clave `int` entre dos alumnos, se saltaría `claves_texto` y `_carga` no la vería. Lo dice el docstring; quien agregue un llamador nuevo con memo debe respetarlo.
- **O3 (medición).** `verif_antes` calcula el «antes» en su primera vuelta: con `--veces 1` mide lo mismo que `verificar` (4,9 s aquí); la cifra de 2,5 s de «Entrega» es la del mejor de 3, que ya no lo incluye. Para medirlo, `--veces 2` o más. En este escenario la fotografía da la misma huella en los dos modos, así que la vía rápida con traslape 0 (`"v23"`) la cubren las pruebas de `test_rendimiento.py` y el comparador de esta revisión, no `medir.py`.

