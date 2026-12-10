# SPEC — metricas: ventanas, choques, desbalance y FO

## Encargo
- Funcionalidad y responsable: métricas del horario (`backend/motor/metricas/`). Sesión 6, equipo con Claude Code.
- Tarjeta del tablero: Sesión 6 — métricas: ventanas, choques, desbalance y FO.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación compara horarios por cuántos alumnos quedan con choques y cuántas ventanas tienen. Estas cifras alimentan el resumen (Sesión 8), las sugerencias de movimiento y la mejora local de la fotografía (Sesión 7).
- Estado: borrador del equipo. Reproduce el comportamiento observado; no cambia reglas. Las preguntas del final son para el equipo e Ignacio.
- Fecha y resultado de la revisión: 2026-12-10, sin revisión independiente todavía (se sugiere una en una sesión nueva).

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs` sin cambios, rarezas incluidas.

Ejemplo observado (G-02, ventanaIdeal 4, datos inventados): un alumno con clases en los bloques `[0, 2, 4]` (Lu 1-2, Lu 5-6, Lu 9-10) tiene 3 ventanas: 1 + 1 entre clases y 1 de almuerzo, porque tiene clases en la mañana y en la tarde. Con `[0, 6]` tiene 6 ventanas crudas (5 + almuerzo), que penalizadas son 4 + (6 − 4)² = 8. Con `[0, 0]` (dos clases a la vez) tiene 1 choque y 7 ventanas crudas: el traslape se cobra como un día entero. Penalizadas son 4 + 3² = 13.

**V-12 [CONF Ignacio 2026-12-10]: qué se muestra.**
- Se mostrarán en la app: los choques (`totChoques`, alumnos con choque a partir de `histChoques`) y las ventanas (`totVentanaCruda`, `histVentanaCruda`), con su distribución acumulada (`distribucion`, pfDistribucion_).
- Quedan internas: la FO (`razones`: `ratioDesbalance`, `ratioVentana`, `foTotal`) y la ventana penalizada (`totVentana`), que solo entra en la FO y en la mejora local. Se portan completas igual: `pfRazones_` alimenta la paridad de G-08 y el componente E.
- El alcance de E (`fo.py`, ARQUITECTURA A6) sigue abierto (V-12, equipo). Esta sesión no lo cambia.

Fuera de esta entrega: la fotografía (Sesión 7), el resumen y su texto o HTML (`pfArmarResumen_`, Sesión 8), recursos y profesores, la «normalización corregida» de V-09, la importación, la API y el frontend.

## Datos e interfaces
Lógica pura, sin E/S. Las estructuras devueltas conservan las claves camelCase de JS y su orden (`totVentana`, `conCarga`, `ratioDesbalance`, `foTotal`…), como el catálogo, para compararlas con Node sin traducir. Las cifras están en **alumnos simulados**: la interfaz las divide por las réplicas (R) para mostrarlas.

### Módulos [PROP]
`metricas.py` pasaba de 400 líneas (483), así que es un subpaquete, como `catalogo/`. Todo se importa desde `motor.metricas`.

| Módulo | Contenido |
|---|---|
| `metricas/numeros.py` | `pow_js` (`Math.pow`) y los ayudantes `Math.max`, `/` y `x * x` de JS. |
| `metricas/ventanas.py` | `umbral_ventana`, `penalizar_ventana`, `ventana_cruda`, `ventana`, `ventana_dia`, `ventana_de_conteos`, `bloques_desde_conteos`. |
| `metricas/alumnos.py` | `bloques_de_alumno`, `choques`, `metricas_alumno`, `estado_desde_fotografia`, `distribucion`. |
| `metricas/desbalance.py` | `desbalance_asignatura`, `desbalance_promedio`, `razones`. |

### Entradas y salidas
- `bloques`: ids 0–34 con repeticiones (un traslape aparece dos veces). Vienen de `catalogo["bloquesPorParalelo"]` (enteros ascendentes y, en la rareza P-01 del catálogo, `NaN`).
- `fotografia`: una lista de paralelos por alumno simulado (`[["AAA1001-01", "BBB2002-02"], …]`). Un alumno `None` o con la lista vacía no tiene carga y no cuenta. Hoy la entrega el código antiguo; desde la Sesión 7, `motor/fotografia.py`.
- `ocupacion`: `{paralelo: alumnos}` de `motor.catalogo.ocupacion_completa`.
- `estado_desde_fotografia` → `{totVentana, totVentanaCruda, totChoques, conCarga, histVentanaCruda, histChoques}`. Los histogramas son objetos de JS: claves de texto (`clave_js`) en el orden de JS. Ejemplo (G-06): `histVentanaCruda = {"0": 7, "4": 1, "7": 1}`.
- `desbalance_asignatura` → con 2 o más paralelos `{sigma, media, total, paralelos, cv, ideal}`; con 0 o 1, `{sigma, media, cv, total, ideal, paralelos}` en 0 (el orden de las claves cambia, como en JS).
- `razones` → `{ratioDesbalance, ratioVentana, foTotal, choques, conCarga}`.
- `distribucion` → filas `{valor, alumnos, acumulado, porcentaje}`.

## Funciones antiguas que cubre
`PF_Todo.gs`: pfVentana_ (628), pfVentanaCruda_ (657), pfVentanaDia_ (686), pfUmbralVentana_ (708), pfPenalizarVentana_ (712), pfBloquesDeAlumno_ (716), pfChoques_ (726), pfMetricasAlumno_ (736), pfEstadoDesdeFotografia_ (750), pfDesbalanceAsignatura_ (773), pfDesbalancePromedio_ (798), pfRazones_ (810), pfDistribucion_ (834).

Además, pfVentanaDeConteos_ (562) y pfBloquesDesdeConteos_ (568), que la Sesión 5 dejó con destino por decidir. **Decisión [PROP] de esta sesión:** van a `metricas/ventanas.py`, porque dependen de `pfVentanaDia_`, `pfUmbralVentana_` y `pfPenalizarVentana_`. Las usa `pfBusquedaLocal_` (l. 530 y 547) de la fotografía, que las importará desde `motor.metricas`. Se movieron su fila del INVENTARIO y la tabla de ARQUITECTURA.

## Reglas y decisiones abiertas
Todas son obligatorias por paridad. Las marcas son las de HANDOFF §4.3.

### R-MET-01 Ventana cruda [OBS]
Por día, los índices 0–6 con repeticiones y ordenados: cada par consecutivo suma `b2 − b1 − 1`, y si da negativo (traslape) suma **7**. Si el primero es ≤ 3 y el último ≥ 4, suma **1** (almuerzo). Un día con menos de 2 clases suma 0. Unidad: ventanas (bloques libres entre clases). Población: un alumno simulado.
- Las dos rarezas que documenta el original (l. 622-626) están en el HANDOFF igual (R-MET-01 y §5.3): el traslape como 7 ventanas y la ventana de almuerzo. Sin diferencias.
- [OBS] Consecuencias que el HANDOFF no dice explícitamente: tres clases en el mismo bloque cobran 7 + 7 = 14 (comprobado en Node); el almuerzo se suma aunque el alumno tenga clase en todos los bloques intermedios (`[3, 4]` → 0 + 1 = 1).
- `pfVentanaDia_` y `pfVentanaDeConteos_` calculan lo mismo desde los conteos por bloque (§5.3). runTestsPF lo comprueba en 3 000 y 2 000 casos al azar; aquí también, con las mismas cifras que Node.

### R-MET-02 Ventana penalizada [OBS]
Cruda si cruda ≤ V; si no, `V + (cruda − V)²`. V = `ventanaIdeal` tras `Number()` si es finito y positivo; si no, 4 (`""`, `null`, 0, −1, `Infinity`, `"abc"` → 4; `"4"` → 4; `true` → 1).

### R-MET-03 Choques [OBS]
Choques de un alumno = Σ por bloque de (clases en el bloque − 1). Alumno con choque = choques > 0. El bloque se compara como clave de JS: `5`, `5.0` y `"5"` son el mismo bloque.

### R-MET-04 Desbalance [OBS]
σ poblacional (divide por n) de los inscritos entre los paralelos de una asignatura con n ≥ 2; con n ≤ 1 vale 0. `desbalance_promedio` promedia solo las asignaturas con 2 o más paralelos (runTestsPF: ICI2222 con 10 y 0 → σ = 5). Unidad: alumnos simulados.

### R-MET-06 FO [OBS]
- `razónDesbalance = (Σσ / N ÷ Σ(media·cvIdeal) / N)^α`, con N = **todas** las asignaturas del catálogo (o 1 si no hay ninguna) y el divisor con un mínimo de 1e-6.
- `razónVentana = Σ penalizadas / max(conCarga × V, 1e-6)`.
- FO = producto. Ejemplo calculado (G-08, con mejora local): 1,6666… × 0,47222… = 0,787037…
- [OBS] Diferencia con el texto de R-MET-06: aquí V es `cfg.ventanaIdeal` **tal cual**, no el umbral de R-MET-02. Con `""`, 0 o un negativo, el divisor queda en 1e-6 y `razónVentana` se dispara (3 ventanas, 2 alumnos y `""` → 3 000 000). Con `"4"` funciona (JS multiplica el texto). Ver la pregunta 1.

### Distribución [OBS]
`pfDistribucion_` recorre el histograma con `for…in`, pasa cada clave por `Number()`, la ordena con `a - b` y lee cada fila con `String(Number(clave))`. Porcentaje = `Math.round(acumulado / total · 1000) / 10` (`redondear_js`), y 0 si `total` ≤ 0. Con los histogramas de `estado_desde_fotografia` las claves siempre son números escritos de forma canónica, así que esto no cambia nada. Con un histograma armado a mano sí (comprobado en Node):
- `"05"` lee la casilla `"5"` (puede contarse dos veces); `"-0"` lee la `"0"`.
- Una clave que no vuelve a sí misma (`"1e3"` → `"1000"`) o que no es un número (`"x"` → `NaN`) da `alumnos` undefined (aquí `None`; `JSON.stringify` omite la clave) y deja `acumulado` en `NaN` desde ahí. Una casilla `null` suma 0.
- Con `NaN` el orden depende de V8: se fija V8 14.6 (H8, SPEC catalogo-grilla).

### Configuración usada (HANDOFF §7.4)
| Clave | Valor por defecto | Estado | Efecto aquí |
|---|---|---|---|
| `ventanaIdeal` | 4 | [OBS] | R-MET-02 (como umbral) y R-MET-06 (tal cual) |
| `cvIdeal` | 0,1 | [OBS] | R-MET-06 (`ideal = media · cvIdeal`) |
| `alfa` | 1 | [OBS] | R-MET-06 (exponente) |

`razones(…, config)`: sin configuración (`None`) usa `config_por_defecto()`. Una clave ausente vale `NaN` (undefined en JS) y una `None` vale 0 (null en JS): no es lo mismo. En PF, `alfa` solo cambia con `pfGuardarConfig` (la app no lo muestra); en `evaluar_fo.gs` (componente E) sí es configurable (celda I3, `ConfiguracionFO.html`).

### Diferencias JS/Python resueltas en la traducción [OBS] (comprobadas en Node 26.15.0)
- **`Math.pow` [PROP, decisión de esta sesión].** Se midió `Math.pow` de Node contra `math.pow` de Python 3.12 en Windows: **20 de 40 000 pares difieren en 1 ulp** con exponente no entero, y también con exponente 3. Con exponente 2, ninguno: V8 usa el `pow` de fdlibm, que con y = 2 devuelve `x * x`. Decisión:
  - el cuadrado (R-MET-02 y la varianza) se calcula con `x * x`;
  - `pow_js` reproduce los casos especiales de JS en los que Python difiere: `1 ** NaN` y `(±1) ** ±∞` dan `NaN`; `0 ** negativo` da ±∞; una base negativa con exponente no entero da `NaN`; el desborde da ±∞;
  - con `alfa` = 1 (el valor de PF) y con 2 es exacto. Con otro `alfa`, la FO puede diferir en 1 ulp de la del código antiguo (también entre Windows y Linux). Se acepta porque la FO no se muestra (V-12) y PF siempre usa `alfa` = 1. Si E entra al alcance con ALFA configurable, habrá que portar el `pow` de fdlibm (`e_pow.c`). La prueba lo deja escrito: ≤ 1 ulp en 3 000 pares, exacto con 1 y 2.
- **`Math.max(x, 1e-6)`** con `NaN` da `NaN` en JS; `max()` de Python depende del orden. `_max_js`.
- **División por 0** (`desbalanceReal / …` nunca llega, pero los ayudantes la cubren): ±∞ o `NaN` como en JS; Python lanzaría.
- **`Math.floor` y `%` con bloques raros.** Un bloque negativo, ≥ 35, `NaN` o ±∞ cae fuera de los días 0–4: `porDia[dia]` es undefined y se ignora (Python: `math.floor(NaN)` lanza, y `lista[-1]` no es undefined). Dentro de 0–34 el bloque es ≥ 0 y el `%` de JS y de Python coinciden. Un bloque decimal (`1.5`) se trata como en JS. `-0` cae en el lunes, como en JS.
- **`Number()` de los bloques**: `"5"` y `null` se convierten como en JS (`numero_js`). Un `int` mayor que 2⁵³ pasa a double.
- **`for (j = 0; j < k; j++)`** con `k` decimal (1,5 → 2 vueltas), negativo, `null` o `NaN` (0 vueltas): `_veces`. Con `k` = ∞ el bucle de JS no termina; aquí lanza `NotImplementedError`.
- **`conteos[desde + b]`** fuera de la lista o con índice decimal es undefined; Python no debe envolver un índice negativo.
- **`sort` con `NaN`**: `ordenar_numeros` (V8 14.6). Un alumno junta los bloques de varios paralelos, así que un `NaN` del catálogo puede quedar en medio. Esos casos van como valores escritos en la prueba, no comparados en vivo (H8). Dos `NaN` cuentan como choque entre sí (clave `"NaN"`) [OBS].
- **Claves de JS**: `vistos`, los histogramas y la ocupación usan `clave_js` (siempre texto). Un histograma con `5` y `"5"` a la vez lanza `ValueError` (en JS son una sola clave).
- **Claves del prototipo** (inalcanzable desde el catálogo, que nunca tiene esos paralelos): en `bloques_de_alumno`, `toString`, `valueOf`, `toLocaleString` y `__proto__` no aportan bloques, como en JS. `constructor` y las otras 7 lanzan `NotImplementedError` (en JS agregarían `undefined`).
- **Ocupación de texto**: `ocupacion[p] || 0` con un texto concatenaría en JS. Aquí lanza `TypeError`. Es inalcanzable: la única ocupación de texto es la del paralelo `constructor` (P-01), que no entra en `cursoParalelos`.

### Preguntas para el equipo e Ignacio
1. (Equipo, con V-12) La FO usa la ventana ideal tal como está en la configuración, sin pasarla a 4 si no es válida. Con una ventana ideal vacía o 0, la razón de ventanas se multiplica por un millón. Hoy la configuración siempre trae 4, así que no ocurre. Si E (evaluación de la FO) sigue en el alcance y la ventana ideal se puede editar, ¿se valida al guardarla o se reproduce el comportamiento actual?
2. (Ignacio) Un alumno con tres clases en el mismo bloque suma 14 ventanas (7 por cada traslape), además de sus 2 choques. ¿Es lo esperado o debería contar una sola vez? Hoy se reproduce tal cual. Solo cambia las ventanas (que sí se muestran) cuando hay choques triples.

## Criterios de aceptación
1. Dado `ventanaIdeal` 4 y las listas de G-02, entonces la cruda, la penalizada y los choques son exactamente los de `tools/paridad/esperados/G-02.json`.
2. Dado el escenario B con y sin mejora local, la fotografía del código antiguo y el catálogo y la ocupación de Python, cuando se calculan el estado y las razones, entonces las 5 cifras de G-08 son iguales con `==` y el estado es el de G-06/G-07.
3. Dados los asertos de runTestsPF de estas funciones (l. 5711-5717, 5722-5723, 5733-5735, 5763-5767, 5805, 5832-5833, 5942-5946, 5997-6002, 6020-6041, 6143-6150), entonces se cumplen; donde necesitan una fotografía o un movimiento, con las entradas que da Node.
4. Caso límite: dadas listas vacías, un bloque, traslapes, bloques fuera de 0–34, negativos, decimales, `-0`, ±∞, `ventanaIdeal` `""`, `null`, `"4"`, 0, −1, `Infinity`, `true`; asignaturas con 0, 1, 2 y 3 paralelos; ocupación ausente, 0, `NaN`, `null`, `true`; configuraciones con claves ausentes, `null` o texto; e histogramas con claves mezcladas, entonces el JSON (con orden) es el de Node.
5. `motor/` sigue sin E/S y cada módulo tiene menos de 400 líneas. Ningún G-xx ni ninguna prueba de las Sesiones 3 a 5 cambia.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest -rs`: todo en verde y nada omitido. Las comparaciones en vivo necesitan `node`.
- `node tools/paridad/run-tests-pf.js` sigue en 292 afirmaciones, 0 fallas.
- **G-08 todavía no es de punta a punta:** la fotografía sale de Node (`legacy_js`, las mismas llamadas que `generar-esperados.js`) y se comprueba que es la de G-04/G-05. Se completará en la Sesión 7, cuando `motor/fotografia.py` genere la fotografía en Python.

## Entrega
- 2026-12-10, Sesión 6: `cd backend && .venv/Scripts/python -m pytest -rs` dio **318 pruebas en verde**, ninguna omitida: 280 anteriores, 28 nuevas (`tests/test_metricas.py`, `tests/test_metricas_fo.py`) y 10 más de `test_motor_puro.py`, que revisa los 5 módulos nuevos. Node 26.15.0 (V8 14.6.202.34), Python 3.12.10, Windows. Se cumplen los criterios 1 a 5.
- Mutaciones a mano (almuerzo `< 3`, traslape 6, umbral por defecto 5, sin ordenar `histChoques`, varianza muestral, N = 1, `acumulado` sin `NaN`): cada una hace fallar al menos una prueba; se revirtieron.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `legacy/` y `tools/paridad/esperados/` sin cambios.
- Diferencias pendientes con el código antiguo: `Math.pow` con `alfa` distinto de 1 y 2 (≤ 1 ulp) y los casos inalcanzables que lanzan (`NotImplementedError` o `TypeError`) descritos arriba.
- Revisión: pendiente (sugerida en una sesión nueva que vea solo el diff, el original y este criterio).
