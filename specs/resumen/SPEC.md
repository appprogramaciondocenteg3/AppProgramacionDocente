# SPEC — resumen: cifras por semestre, asignaturas más desbalanceadas y choques más conflictivos

## Encargo
- Funcionalidad y responsable: el resumen de una fotografía (`backend/motor/resumen/`). Sesión 8, equipo con Claude Code.
- Tarjeta del tablero: Sesión 8 — estado y resumen.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación genera la fotografía del semestre (Sesión 7) y necesita ver, por semestre, cuántos alumnos quedan con choques, cuántas ventanas tienen, qué asignaturas reparten peor a sus alumnos entre paralelos y qué pares de paralelos chocan para más alumnos. Con eso decide qué clase mover (Sesiones 10 y 11).
- Estado: borrador del equipo. Reproduce el comportamiento observado y no cambia reglas. Propone el destino de 13 funciones [PROP]: 4 cambian de estado en el INVENTARIO (`pfEtiquetaBloque_` de «no migrar» al motor, `pfEscaparHtml_` y `pfResumenEstimacion_` a «no migrar», `pfHtmlResumen_` a la interfaz) y `pfChoquesPrincipales_` cambia de módulo (de `diagnosticos.py` a `resumen/`). Corregido en la revisión: decía «12 funciones (3 de ellas cambian de fila)». Las preguntas del final son para el equipo.
- Fecha y resultado de la revisión: 2026-12-10, Sesión 8. El plan se aprobó en modo plan.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs`, rarezas incluidas.

Ejemplo observado (escenario B, G-06: réplicas 1, semilla 12345, ventanaIdeal 4, con mejora local; datos inventados):
- 9 alumnos con carga; 1 con choque (11,1 %, exactamente `11.11111111111111`); 1 choque; 1,2222… ventanas por alumno (`1.2222222222222223`); desbalance 0,5.
- Más desbalanceadas: `AAA1001` (3 · 4, desv. 0,5) y `BBB2002` (3 · 2, desv. 0,5). Empatan en desviación y se ordenan por nombre.
- Choques más conflictivos: `AAA1001-02` con `CCC3003-01` en «Lu 3 - 4», 1 alumno.

En texto (`texto_resumen`):
```
Mejora local de ventanas: sí
Alumnos con carga: 9
Alumnos con choque: 1 (11,1%)
…
```

Fuera de esta entrega:
- el resumen tras un movimiento (`pfResumenTrasMovimiento_`, Sesión 10 u 11) y la vista previa;
- el resto de los diagnósticos (Sesión 12);
- la caché de Sheets, el HTML del diálogo y los puntos de entrada del panel y el menú (Sesión 13 o interfaz);
- la vigencia y los recursos (Sesión 9), la normalización corregida (V-09), el frontend y el servidor.

## Datos e interfaces
Lógica pura, sin E/S. Las salidas conservan las claves camelCase de JS y su orden. A diferencia de la fotografía y las métricas, **el resumen ya está por semestre**: divide por R (R-MET-05).

### Módulos [PROP]
Subpaquete `motor/resumen/` (en un solo archivo pasaba de 400 líneas); todo se importa desde `motor.resumen`.

| Módulo | Contenido |
|---|---|
| `resumen/cifras.py` | `armar_resumen` |
| `resumen/choques.py` | `choques_principales` |
| `resumen/texto.py` | `filas_resumen`, `distribucion_texto`, `bloques_texto`, `texto_resumen`, `texto_modo` |
| `motor/constantes.py` | + `etiqueta_bloque` |
| `motor/objeto_js.py` | + `ordenar_v8` (`sort` de V8 con comparador) y `cortar_lista_js` (`slice(0, n)`) |
| `motor/formato.py` | + `orden_utf16_js` (clave de `sort()` sin comparador; la misma que usa `estimaciones_por_fila`, que no se tocó) |

### Entradas y salidas
- `armar_resumen(catalogo, ocupacion, estado, replicas, busqueda_local, limite, fotografia=None)` →
  `{busquedaLocal, replicas, alumnos, alumnosConChoque, porcentajeConChoque, choques, ventanasPorAlumno, desbalance, asignaturasConVarios, peores, choquesTop}`.
  - `catalogo`: el de `construir_catalogo` (usa `asignaturas`, `cursoParalelos` y `bloquesPorParalelo`). `ocupacion`: `ocupacion_completa` (alumnos simulados). `estado`: `estado_desde_fotografia`.
  - `peores`: `[{curso, desviacion, promedio, paralelos: [{paralelo, numero, alumnos}]}]`.
  - `choquesTop`: `[{a, b, alumnos, servicio, bloques: [{idBloque, bloque, alumnos}]}]`. Vacío si no hay fotografía.
- `choques_principales(fotografia, bloques_por_paralelo, limite)` → `[{a, b, bloques: [{idBloque, alumnos, bloque}], alumnos, servicio}]` en alumnos simulados (sin dividir).
- `etiqueta_bloque(id)` → `"Lu 3 - 4"`.
- Textos: `filas_resumen(res)` → `[[rótulo, valor]]`; `texto_resumen(res)` → texto con saltos de línea; `distribucion_texto(p)` → `"15 · 5"`; `bloques_texto(p)` → `"Lu 7 - 8, Ma 3 - 4"`; `texto_modo(info)` con `info = {busquedaLocal, ventanasPorAlumno, desbalance, replicas}` (desbalance en alumnos simulados).

## Funciones antiguas que cubre

| Función | Origen | Destino | Estado |
|---|---|---|---|
| `pfArmarResumen_` | PF_Todo.gs:2669 | `resumen/cifras.py › armar_resumen` | se porta |
| `pfChoquesPrincipales_` | PF_Todo.gs:2617 | `resumen/choques.py › choques_principales` | se porta; **se adelanta** de `diagnosticos.py` (Sesión 12) [PROP] |
| `pfEtiquetaBloque_` | PF_Todo.gs:608 | `constantes.py › etiqueta_bloque` | se porta; **se reclasifica**: era «no migrar (plataforma Sheets)» [PROP] |
| `pfFilasResumen_` | PF_Todo.gs:2706 | `resumen/texto.py › filas_resumen` | se porta [PROP] |
| `pfDistribucionTexto_` | PF_Todo.gs:2717 | `resumen/texto.py › distribucion_texto` | se porta [PROP] |
| `pfBloquesTexto_` | PF_Todo.gs:2721 | `resumen/texto.py › bloques_texto` | se porta [PROP] |
| `pfTextoResumen_` | PF_Todo.gs:2726 | `resumen/texto.py › texto_resumen` | se porta [PROP] |
| `pfTextoModo_` | PF_Todo.gs:2884 | `resumen/texto.py › texto_modo` | se porta [PROP] |
| `pfEscaparHtml_` | PF_Todo.gs:2744 | no migrar | [PROP] |
| `pfHtmlResumen_` | PF_Todo.gs:2750 | pendiente (UI) | [PROP] |
| `pfResumenDeContexto_` | PF_Todo.gs:2821 | `backend/app/` (Sesión 13); la caché no se porta | [PROP] |
| `pfResumenFotografia` | PF_Todo.gs:2872 | `backend/app/` (Sesión 13) | [PROP] |
| `pfResumenEstimacion_` | PF_Todo.gs:3316 | no migrar (V-22) | [PROP] |
| `pfResumenTrasMovimiento_` | PF_Todo.gs:2836 | `movimientos.py` (Sesión 10 u 11) | [PROP] |

### Por qué [PROP]
- **`pfChoquesPrincipales_` aquí y no en `diagnosticos.py`.** Solo la llama `pfArmarResumen_` (l. 2698; en PF_App.html no aparece) y su salida forma `choquesTop`, que está en G-06 y G-07. Sin ella el resumen no tiene paridad. La Sesión 12 ya no la incluye.
- **`pfEtiquetaBloque_` es pura.** Es una línea sobre `PF_DIAS_TEXTO` y `PF_BLOQUES_TEXTO`, sin APIs de Sheets; el generador del INVENTARIO la clasificó mal. Da la etiqueta «Lu 3 - 4» de `choquesTop` y la usan más de 40 sitios (movimientos, cambios, diagnósticos y PF_App.html). Va junto a las tablas que lee, en `constantes.py`.
- **Los 5 textos se portan al motor.** Son puras (usan `pfFmt_`, ya portado, con coma decimal). Con V-16 la app exporta el resumen: el texto es la forma más simple de exportarlo (por ejemplo, para pegar en un correo), y `texto_modo` es la línea de modo que la respuesta del endpoint de regenerar puede devolver (Sesión 13). Además, 4 asertos de runTestsPF los usan. La interfaz Angular dibuja las tablas con las cifras de `armar_resumen`, no con estos textos.
- **`pfHtmlResumen_` → pendiente (UI).** Es el diálogo del menú de Sheets hecho con cadenas de HTML. Angular lo reemplaza con plantillas (sin `innerHTML`, CLAUDE.md). Sus barras (`max(2, round(28 · alumnos / máx))`) y las notas sirven de referencia para la pantalla.
- **`pfEscaparHtml_` → no migrar.** Angular escapa por defecto.
- **`pfResumenDeContexto_` → `backend/app/`.** Su parte pura es una llamada: `armar_resumen(cat, ocupacion_completa(cat, foto), estado, R, busquedaLocal, 8, foto)`. Lo demás es la caché de Apps Script (`CacheService`), que no se porta: el escenario vive en memoria (D3/V-14) y el resumen se recalcula o se guarda junto a él.
- **`pfResumenFotografia` → `backend/app/`.** Es el punto de entrada del panel y el menú (lee la hoja y la meta de la fotografía). Será el endpoint de la fotografía (HANDOFF §9.2).
- **`pfResumenEstimacion_` → no migrar.** Arma la frase «Estimación actualizada en CursosYProfes!K» del mensaje de mover. Con V-22 la columna Est. no se escribe; la app calcula la estimación por paralelo con `redondear_js(ocupación / R)`.
- **`pfResumenTrasMovimiento_` → movimientos (Sesión 10 u 11).** Necesita `pfAplicarMovimiento_`. Sus asertos (runTestsPF l. 6245-6256) quedan para esa sesión.

## Reglas y decisiones abiertas

### R-MET-05 Resumen global [OBS] (HANDOFF §4.3)
- Alumnos con carga, alumnos con choque y choques: divididos por R.
- **% de alumnos con choque** = `100 · conChoque / conCarga` (0 sin alumnos). No se divide por R porque es una razón; el HANDOFF lo pone en la lista de «divididos por R», pero da lo mismo. Diferencia de redacción anotada; manda el código.
- Ventanas por alumno = Σ crudas / alumnos con carga; **no** se divide por R.
- Desbalance = promedio de σ solo entre asignaturas con ≥ 2 paralelos, / R.
- Mayor desbalance: hasta 8 asignaturas con ≥ 2 paralelos, por σ de mayor a menor y, si empatan, por nombre. Incluye asignaturas con σ = 0.
- Choques más conflictivos: hasta 10 pares de paralelos que coinciden en un bloque, por alumnos que los tienen a la vez (y, si empatan, por cantidad de bloques y por nombre). Un alumno con tres cursos en un bloque aporta a los tres pares. Un par que coincide en varios bloques va en una fila, con su máximo. Se omiten los pares de dos cursos de servicio (`-XX`, R-NOR).

### Decisiones que aplican
- **V-12** [CONF Ignacio 2026-12-10]: la app muestra choques y ventanas; la FO queda interna. **Confirmado: el resumen no incluye la FO** (sus claves están arriba). La FO solo aparece en el aviso de regenerar (`pfRegenerarFotografia_`, no migrar), no en `texto_modo`.
- **V-22** [CONF Ignacio 2026-12-10]: la estimación por paralelo es `redondear_js(ocupación / R)`, como `estimaciones_por_fila`. El resumen da `alumnos = ocupación / R` **sin redondear** (G-06); el redondeo es de la estimación, no del resumen.
- **V-16** [CONF Ignacio 2026-12-10, parcial]: se exporta lo útil, incluido el resumen (Sesión 12). Por eso los textos van al motor.
- **V-11** [CONF Ignacio 2026-12-10]: R sale de la predicción. El motor la recibe como parámetro.

### Diferencias JS/Python resueltas en la traducción [OBS] (comprobadas en Node)
- **`R = replicas || 1`.** `0`, `None` y `""` valen 1. Un texto (`"2"`) se usa tal cual: la salida `replicas` es `"2"` y las divisiones lo convierten (`numero_js`), como la división de JS. Un texto no numérico da `NaN` en todas las cifras.
- **`estado.histChoques[0]`**: la clave es `"0"` (convención de claves); un histograma con claves `int` se pasa a texto antes de leer. Una lista da su primer elemento y un texto su primera unidad UTF-16; un número, nada (undefined → 0); `null` lanza `TypeError`, como JS (segunda revisión, R2-H2).
- **`sort()` sin comparador** (paralelos de una asignatura y de un bloque): por unidades UTF-16, no por puntos de código (`orden_utf16_js`, la misma clave que `estimaciones_por_fila`). Un emoji (U+1F600, sustitutos D83D…) va antes que U+FF21 en JS y después en Python.
- **`numero: p.slice(-2).replace(/^0/, "")`** con `cortar_js`: `"AAA1001-01"` → `"1"`, `"MAT1000-XX"` → `"XX"`, `"FIN100-14-06"` → `"6"`, `"IER010-100"` → `"0"`, `"A"` → `"A"`, y con emoji puede quedar un sustituto suelto (`"😀1"` → `"\ude001"`), como JS.
- **`(ocupacion[p] || 0) / R`**: ausente, `0`, `None` o `NaN` dan 0 (`NaN || 0` es 0). `desbalance_asignatura` hace lo mismo, así que una ocupación `NaN` cuenta como 0 también en σ (comprobado en Node). Solo una ocupación ±∞ da σ `NaN` (∞ − ∞), y un R no numérico la da en todas.
- **`peores.sort`** con `y.desviacion − x.desviacion || (x.curso < y.curso ? −1 : 1)`: la resta da `NaN` con una desviación `NaN`, y `NaN || …` pasa a comparar nombres. El comparador nunca devuelve 0 ni `NaN`. Es un orden total salvo en tres casos inalcanzables desde el catálogo: una desviación `NaN` junto a otras numéricas (solo con una ocupación ±∞ que llega de fuera), una asignatura repetida en `asignaturas` (también dos textos de Python con las mismas unidades UTF-16) y cursos de texto mezclados con números (`1 < "a"` es falso en los dos sentidos; revisión, H1). Cursos todos numéricos y distintos sí son un orden (segunda revisión, R2-H1). En esos casos el resultado depende de la versión de V8, como en H8 (SPEC catalogo-grilla): `ordenar_v8` reproduce el algoritmo de V8 14.6 (Node 26), el mismo de `ordenar_numeros` con cualquier comparador, hasta 63 elementos; con 64 o más lanza `NotImplementedError`. Ejemplo (prueba con valor escrito): σ `[B: NaN, A: 1, C: 2, D: 1, E: NaN]` → V8 14.6 `A B C D E`; Node 22.17 (V8 12.4) da `C A B D E`, porque arma una corrida también con menos de 8 elementos. Con un orden total, cualquier versión da lo mismo y la prueba en vivo compara con Node.
- **`slice(0, limite || 8)`** y `slice(0, limite || 10)`: `cortar_lista_js` (negativo cuenta desde el final, decimal se trunca, texto se convierte, `Infinity` da todo).
- **`choquesTop`**: con `fotografia` `None` es `[]`; con `[]` se calcula y también da `[]`.
- **`for…in` de `enBloque`** (`choques_principales`): las claves de índice entero (bloques 0–34) van de menor a mayor y `"NaN"`, `"1.5"` o `"-1"` al final, en orden de inserción (`ordenar_claves`). `pares` y `grupos` tienen claves con «|», que nunca son índices: orden de inserción.
- **`bloquesPorParalelo[p] || []`**, la fotografía y cada fila se recorren con `length` (`for (k = 0; k < x.length; k++)`): un número o un dict sin `length` no dan nada, un texto da sus unidades UTF-16 (una fotografía `"😀ab"` son 4 filas de 1 letra) y un dict con `length` da `x["0"]`, `x["1"]`… mientras `k < Number(length)`. El filtro `ps.length < 2` mira `length`, no los elementos (con 1,5 se salta). Un índice que falta (undefined) lanza `NotImplementedError` y una fotografía `null`, `TypeError` (segunda revisión, R2-H4).
- **Un bloque que es clave de `Object.prototype`** (`"constructor"`, `"toString"`…) en `enBloque`: JS lanza `TypeError` (`.push` no existe); Python también. Inalcanzable desde el catálogo.
- **Un paralelo de la fotografía que es clave de `Object.prototype`** y no es clave propia de `bloquesPorParalelo` (`"constructor"`, `"__proto__"`): JS lee una función (de largo 1) o un objeto y sigue; el motor lanza `NotImplementedError`, como `_bloques` desde la Sesión 7 (SPEC fotografia). Inalcanzable: el catálogo no tiene esos paralelos (revisión, H4).
- **`l[x] === l[y]`**: un paralelo repetido en un alumno no forma par consigo mismo.
- **La clave `a|b|bloque` se separa con `split("|")`.** Un paralelo que contiene «|» la rompe: `"P|1"` con `"Q"` en el bloque 3 da la clave `"P|1|Q|3"`, y JS arma el par `a = "P"`, `b = "1"`, bloque `Number("Q")` = `NaN`, que se etiqueta «undefined undefined». Se reproduce y se documenta, no se corrige: la normalización (R-NOR) nunca deja «|» en un paralelo.
- **`Number(t[2])`** con `numero_js`; un bloque decimal (`1.5`) queda `1.5`.
- **`bloques.sort((x, y) => x.idBloque − y.idBloque)`**: con `NaN` el comparador no es consistente; se usa `ordenar_v8`. Los bloques llegan con la forma del `for…in` (enteros ascendentes y después las demás claves). Si las demás son todas `NaN`, todas las versiones de V8 dejan la lista tal cual (H8, opción c): se comparó en vivo con un par que choca en 1, 3, 5 y dos bloques de texto. Si tras un `NaN` viene una clave numérica que no es índice (`"03"`, `"-1"`, `"1.5"`, `"-Infinity"`), el orden depende de la versión de V8 y se fija el de V8 14.6 con un valor escrito (revisión, H2).
- **`lista.sort`** con alumnos, cantidad de bloques y `(p.a < q.a ? −1 : p.a > q.a ? 1 : (p.b < q.b ? −1 : 1))`: los pares `(a, b)` son únicos (son las claves de `grupos`), así que es un orden total; la comparación de texto es por unidades UTF-16.
- **`servicio`** siempre es `false`: los pares de dos cursos de servicio se omiten antes.
- **`etiqueta_bloque`** con un id fuera de 0–34, decimal o `NaN`: `PF_DIAS_TEXTO[…]` es `undefined` y JS escribe «undefined». `NaN` → «undefined undefined»; 35 → «undefined 1 - 2»; −1 → «undefined undefined» (`−1 % 7` es −1 en JS); 1,5 → «Lu undefined»; `"3"` → «Lu 7 - 8»; `None` → «Lu 1 - 2».
- **Textos**: `fmt` (coma decimal, «≈0») y los rótulos letra por letra. `texto_modo` usa `R = info.replicas || 1`.

### Preguntas para el equipo
1. `numero` toma los 2 últimos caracteres del paralelo: `IER010-100` da «0» y `FIN100-14-06` da «6». El diálogo antiguo lo mostraba como «-0» y «-6». ¿La pantalla nueva muestra el sufijo real del paralelo (lo que va tras el último guion) o se conserva `numero` tal cual? El motor lo conserva por paridad. **Respondida (2026-12-15, equipo):** la pantalla muestra el número real del paralelo (`IER010-100` se ve como paralelo 100). No se calcula en la pantalla: la semana (16b) muestra el id completo que entrega la API, y `numero` se corrige en la API en la 13b2 (specs/interfaz-semana, pedido 1). El motor no cambia.
2. `servicio` en `choquesTop` siempre es `false` (el original filtra esos pares antes). ¿La API lo conserva por compatibilidad o lo quita? **Respondida (2026-12-15, equipo):** la API lo quita; el motor no cambia. Sesión 13b.

No hay preguntas nuevas para Ignacio: ninguna regla del resumen choca con el HANDOFF salvo la redacción del % (arriba).

## Criterios de aceptación
1. Dado el escenario B (réplicas 1, semilla 12345, ventanaIdeal 4), con y sin mejora local, cuando se arma el resumen a partir de la fotografía de Python con las llamadas de `generar-esperados.js`, entonces el estado y el resumen completos (`peores` y `choquesTop` incluidos) son iguales a G-06 y G-07, con los decimales exactos (`11.11111111111111`, `1.2222222222222223`).
2. Dados los asertos de runTestsPF del resumen y los choques principales (l. 6151, 6154-6164 y 6168-6186) y el del resumen de contexto (l. 6258), entonces se cumplen en pytest.
3. Caso límite: dadas R 1, 3, 20, 0, `None`, `""` y `"2"`; asignaturas con 1, 2 y 5 paralelos; ocupaciones con 0, ausentes y `NaN`; fotografías sin choques, con choques en varios bloques, entre dos de servicio y con más de 10 pares; empates; paralelos con «|», emoji y de 1 carácter; y bloques fuera de rango, decimales y `NaN`; entonces el JSON (con orden) y los textos son los de Node.
4. `motor/` sigue sin E/S y cada módulo tiene menos de 400 líneas. Ningún G-xx ni ninguna prueba de las Sesiones 3 a 7 cambia.

## Verificación de punta a punta
- `cd backend && .venv/bin/python -m pytest -rs`: todo en verde y nada omitido. Las comparaciones en vivo necesitan `node`.
- `node tools/paridad/run-tests-pf.js` sigue en 292 afirmaciones, 0 fallas.
- G-06 y G-07 son de punta a punta: catálogo, cursos por alumno, fotografía, estado, ocupación y resumen salen de Python.

### Asertos de runTestsPF que no entran en esta sesión
- l. 6165-6167 (`pfHtmlResumen_` escapa el HTML): el HTML no se porta (pendiente UI).
- l. 6245-6256 (`pfResumenTrasMovimiento_` y la vista previa): sesión de movimientos (10 u 11).

## Entrega
- 2026-12-10, Sesión 8: `cd backend && .venv/bin/python -m pytest -rs` dio **503 pruebas en verde**, ninguna omitida: 444 anteriores, 51 nuevas (`tests/test_resumen.py`, `tests/test_resumen_texto.py`) y 8 de `test_motor_puro.py` sobre los 4 módulos nuevos. Python 3.12.2 y Node 22.17.0 (V8 12.4), macOS. Se cumplen los criterios 1 a 4.
- G-06 y G-07: estado y resumen completos iguales (JSON con orden) y las 6 cifras con `==`.
- runTestsPF en pytest: l. 6151, 6154-6164, 6168-6186 y 6258 (esta, comparando con `pfResumenDeContexto_` en Node sobre la fotografía de `pfFixture_`). `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- En vivo con Node: 8 valores de R (1, 3, 20, 0, `None`, `""`, `"2"`, `"x"`) × 96 combinaciones de ocupación, estado, fotografía y límite; 4 fotografías de choques × 8 límites; ocupación `NaN`; los `numero` pedidos; 52 ids de `etiqueta_bloque`; 15 límites de `slice`; los 5 textos letra por letra (32 resúmenes y 5 `info`).
- Mutaciones a mano (11): desempate por nombre invertido, `numero` con `lstrip`, límite por defecto 10, porcentaje dividido por R, `sort` por puntos de código, `for…in` sin ordenar, sin el criterio de cantidad de bloques, `or` en el filtro de servicio, sin `===`, `%` de Python en la etiqueta. Fallan las 11; el límite por defecto solo después de agregar `test_resumen_limite_de_peores_igual_a_node`. Todas revertidas.
- `legacy/`, `tools/paridad/esperados/`, `backend/app/`, `frontend/` y las pruebas de las Sesiones 3 a 7 sin cambios.
- Diferencias pendientes con el código antiguo: solo los casos inalcanzables que dependen de la versión de V8 (σ `NaN` mezclada, asignatura repetida) o que lanzan (`TypeError` con claves del prototipo, `NotImplementedError` con 64 o más elementos y un comparador no consistente).

## Revisión
2026-12-10, revisión independiente de `4bdfab7..67d7172` contra `PF_Todo.gs` ejecutado en Node (`tools/paridad/cargar-legacy.js`), sin dar por buenos el SPEC ni PROGRESO. Python 3.12.2 y Node 22.17.0 (V8 12.4), en macOS.

**Método.** Lectura línea por línea de las 8 funciones y de los ayudantes nuevos frente al original, y un comparador diferencial que llama a cada función en Node y en Python con los mismos datos y compara el resultado con orden de claves. `NaN`, `-0`, `±Infinity` y `undefined` van marcados, así que no se confunden con `null` ni con `0`. Lotes al azar, con datos inventados:
- 12 000 resúmenes: R `0`, `None`, `""`, `"2"`, `"x"`, `"0x2"`, `" 4 "`, 2,5, −1, `-0`, `true`, ±∞, `NaN`, 1e−320 y `undefined`; ocupaciones `NaN`, ±∞, `None`, `true`, `false`, `-0`, decimales, negativos, 1e308 y ausentes; `histChoques` con claves `int` y de texto, y sin la clave `"0"`; asignaturas repetidas; paralelos con emoji, U+FF21, «|», de 1 carácter, `-XX`/`-xx` y `-14-06`; límites raros; fotografías `None`, `undefined` y `[]`.
- 16 000 llamadas a `choques_principales`: bloques `NaN`, ±∞, `-0`, 1,5, −1, 35, 2³² − 2 y 2³² − 1, `"03"`, `"a"`, `"NaN"`, `"1e1"`, `" 2"`, `"Infinity"`, `"+Infinity"`, `null` y `true`; `bloquesPorParalelo` con números, textos, dicts, `[]` y ausentes; filas `None`, de texto y numéricas; paralelos `5` y `"5"`; 30 fotografías de más de 64 pares.
- 17 600 textos (`filas_resumen`, `texto_resumen`, `distribucion_texto`, `bloques_texto`, `texto_modo`) con `fmt` en sus bordes (0,05; 0,049999; −0,05; 999,95; 1e21; 5e−324; 2⁵³), `null` en `join` y claves ausentes.
- 2 242 llamadas directas a `ordenar_v8` (de 8 a 63 elementos con `NaN` y ±∞; de 64 a 300 con un comparador consistente), 28 límites raros de `slice` y 33 ids de `etiqueta_bloque` (−36, −35, 1e300, 2⁵³ + 2, `"0x1F"`, `"1e1"`, `-0`…).
- *Segunda revisión (R2-H6):* estas cifras no se pueden comprobar: el comparador de esta revisión no quedó en el repositorio. El de la segunda revisión sí (`tools/paridad/diferencial-resumen/`).

Con `ordenar_v8` cambiado por el algoritmo de Node 22 (la corrida inicial también con menos de 8 elementos), el comparador da **0 diferencias** en los 12 000 resúmenes y en los 16 000 choques: todas las diferencias de orden que quedan con el `ordenar_v8` real son las de la versión de V8 (H8), ya documentadas. Entre 8 y 63 elementos, `ordenar_v8` es el mismo código que `ordenar_numeros` con el comparador en lugar de la resta (corrida inicial, corte de la bajante con `not order < 0` e inserción binaria) y coincide con Node 22 en los 2 242 casos, con `NaN` incluidos. Con 64 o más y un comparador consistente, `sorted` da lo mismo que V8: CPython y V8 usan TimSort y solo preguntan «¿menor que 0?»; con un comparador inconsistente pueden diferir (H1). *Corregido en la segunda revisión (R2-H6): la conclusión es cierta, pero no porque los dos usen TimSort (sus TimSort no son iguales: mezclan las corridas distinto, y CPython 3.13 cambió `count_run`). Lo que la garantiza es que los dos son estables y el comparador es un orden (con empates como iguales): entonces solo hay un resultado posible, sea cual sea el algoritmo.*

### Hallazgos
- **H1 [corregido]** `armar_resumen` declaraba `total=True` con cursos que no son texto. `x.curso < y.curso` entre un número y un texto es falso en los dos sentidos, así que el comparador no es un orden. Con 64 asignaturas o más, `sorted` y V8 se separan sin aviso.
  - Entrada: 1 300 asignaturas `"1"`…`"3000"` y otras tantas `n + 0.5` (números), barajadas, con σ 1 o 2.
  - Node: `peores[1].curso` = 44.5. Python: 23.5. En 8 de 30 casos así hubo diferencias. Hasta unas 140 asignaturas no aparecieron (las dos implementaciones de TimSort solo difieren en cómo mezclan las corridas).
  - *Corregido en la segunda revisión (R2-H6):* el 44.5 / 23.5 no se puede reproducir (no dice la semilla ni qué 1 300 textos se tomaron de 1…3000). El fenómeno sí: con los textos `"1"`…`"n"` y los números 0,5…n − 0,5, σ 1 o 2 y 30 barajadas por tamaño, no hubo ninguna diferencia hasta 2 000 asignaturas y hubo diferencias en las 30 desde 2 200 (con 2 600, las 30, no 8). Con textos y números tomados al azar de 1…3000, ninguna hasta 1 300. «Hasta unas 140» se queda muy corto.
  - Inalcanzable desde el catálogo (las asignaturas son texto).
  - Corrección: `total` exige además que todos los cursos sean texto; si no, con 64 o más se lanza `NotImplementedError`, como ya se hacía con σ `NaN` mezclada o cursos repetidos. *La condición no era exacta: ver R2-H1.* Pruebas: `test_h1_peores_con_cursos_numericos_y_64_o_mas_lanza` (fallaba) y `test_h1_cursos_de_texto_siguen_con_orden_total`.
- **H2 [documentación y prueba]** El SPEC decía que los bloques de un par llegan con una forma que todas las versiones de V8 dejan tal cual. Solo es así si las claves que no son índice son todas `NaN`.
  - Entrada: `choques_principales([["A-01", "B-01"]], {"A-01": [5, 20, "x", "03"], "B-01": [5, 20, "x", "03"]}, 10)`. El `for…in` da `[5, 20, NaN, 3]` (`"03"` no es índice).
  - Node 22: `idBloque` `[5, 20, NaN, 3]`. Python (V8 14.6, como `ordenar_numeros`): `[3, 5, 20, NaN]`.
  - Python sigue la regla H8 (catalogo-grilla). Se corrigió la frase y se agregó `test_h2_bloques_nan_y_clave_no_indice_valor_escrito`, con el valor escrito. Antes, ninguna prueba se daba cuenta de que se quitara el `sort` de los bloques (mutación 15, abajo).
- **H3 [corregido]** Textos con una clave ausente: JS concatena `undefined` y Python escribía `null` o lanzaba `KeyError`.
  - Entrada: `texto_resumen` de `{"busquedaLocal": true, "alumnos": 3, "peores": [{"desviacion": 1, "paralelos": []}], "choquesTop": [{"alumnos": 2, "bloques": [{"bloque": "Lu 1 - 2"}]}]}`.
  - Node: `…, undefined asignaturas con 2 o más)` y `  undefined con undefined (Lu 1 - 2): 2 alumnos`. Python: `KeyError: 'a'` (y `null asignaturas` sin `choquesTop`).
  - Solo con un resumen armado a mano: `armar_resumen` siempre pone todas las claves.
  - Corrección: `texto._campo` escribe «undefined» si falta la clave (`asignaturasConVarios`, `a`, `b`, `curso`). Prueba: `test_h3_texto_con_claves_ausentes_igual_a_node` (fallaba).
- **H4 [documentación]** Un paralelo de la fotografía que es clave de `Object.prototype` y no es clave propia de `bloquesPorParalelo`: JS da `[]` (`bloquesPorParalelo["constructor"]` es una función de largo 1 y su `[0]` no existe); el motor lanza `NotImplementedError`. Es la decisión de `_bloques` de la Sesión 7 (SPEC fotografia), que el SPEC del resumen no mencionaba. Inalcanzable desde el catálogo. Se anota en las diferencias y se fija con `test_h4_paralelo_del_prototipo_lanza`.
- **H5 [corregido]** `estado.conCarga ? … : 0` mira el valor crudo. Python lo miraba ya convertido a número, así que el texto `"0"` (verdadero en JS) daba 0.
  - Entrada: estado `{"conCarga": "0", "histChoques": {"0": 2}, "totChoques": 0, "totVentanaCruda": 3}`, R 1.
  - Node: `porcentajeConChoque` `-Infinity`, `ventanasPorAlumno` `Infinity`. Python: `0` y `0`. Con `"x"`, `" 0 "`, `"0.0"` y `"-0"` también.
  - Inalcanzable: `estado_desde_fotografia` da un número.
  - Corrección: `hay_carga = verdadero(estado["conCarga"])`. Prueba: `test_h5_con_carga_texto_igual_a_node` (8 valores; fallaban 4).
- **H6 [documentación]** El encabezado decía «12 funciones (3 cambian de fila)». Son 13 con [PROP]; 4 cambian de estado y 1 de módulo. Corregido. Los destinos de las 14 funciones son los mismos en el SPEC, el INVENTARIO y ARQUITECTURA, y la Sesión 10 de la HOJA-DE-RUTA tiene `pfResumenTrasMovimiento_`.
- **H7 [prueba]** El aserto de runTestsPF l. 6172 usa `pfBloquesTexto_(p)`; la prueba de Python leía `p["bloques"][0]["bloque"]`. Da lo mismo con un bloque por par, pero ahora usa `bloques_texto`, como el original.

### Bien, sin cambios
- `R = replicas || 1` con los 19 valores del lote; la salida `replicas` conserva el tipo (`"2"`, `true`, `-0` → 1).
- `histChoques[0]` con claves `int` o de texto y sin la clave; `NaN`, `"3"` y `true` como valor.
- `sort()` sin comparador por unidades UTF-16 (emoji, U+FF21, sustitutos sueltos, U+FFFF, U+10000); `numero` con `cortar_js` (`"\ud83d"`, `"a\ude00"`, `"00"`, `"0"`, `"-0"`, `""`).
- `(ocupacion[p] || 0) / R` y `desbalance_asignatura` con `NaN`, ±∞, `None`, `true`, `false` y `-0`. **La afirmación del SPEC es correcta**: una ocupación `NaN` vale 0 también en σ (`pfDesbalanceAsignatura_` en Node: `[NaN, 2]` da σ 1, igual que `[0, 2]`). Una ocupación de texto lanza `TypeError` en σ (decisión de la Sesión 6).
- El comparador de `peores` nunca devuelve 0 ni `NaN`; con σ ±∞ sigue siendo un orden (∞ − ∞ pasa a comparar nombres). El comparador de los bloques sin `NaN` también lo es, aunque haya dos infinitos (`"Infinity"` y `"+Infinity"`): ∞ − ∞ da `NaN`, que actúa como «igual», y `x − y < 0` equivale a `x < y`.
- `slice(0, limite || 8/10)` con `"0x10"`, `" 3 "`, `"1e1"`, ±0,5, 2⁵³, 2⁶⁴, `"-2"`, `"Infinity"`, `"5px"`, `" 5"`, `"﻿6"`, `-0`, `true` y `NaN`.
- El `for…in` de `enBloque` (índices hasta 2³² − 2 primero, luego `"4294967295"`, `"NaN"`, `"1.5"`, `"-1"` en orden de inserción), la clave `a|b|bloque` con «|», `===` entre `5` y `"5"`, `Number(t[2])`, el filtro de servicio y los tres criterios del orden.
- `etiqueta_bloque` en los 33 ids del lote y en `-0` (`floor(-0)` y `-0 % 7` son `-0` y la tabla los lee como 0).
- Los textos letra por letra, `fmt` con «≈0» y miles, y `null` en `join`.

### Pruebas
- G-06 y G-07 usan las mismas llamadas que `generar-esperados.js` (l. 23-29 y 38-48: `config(busquedaLocal)`, catálogo, cursos, fotografía, estado, `ocupacion_completa` y `armar_resumen(…, PARAM.replicas, busquedaLocal, 8, foto)`; l. 111-116) y comparan el JSON entero con orden y las 6 cifras con `==`, sin tolerancia.
- runTestsPF desde la l. 5696: los asertos sobre estas funciones están en pytest (l. 6151, 6157-6164, 6168-6186 y 6258), salvo l. 6165-6167 (HTML) y l. 6245-6256 (movimientos). La l. 6079 usa `pfEtiquetaBloque_(10)` dentro de un aserto de `pfConflictosDelBloque_` (diagnósticos, Sesión 12): se porta con esa función.
- Ninguna prueba en vivo depende de la versión de V8: las de `peores` tienen σ numéricas o todas `NaN` y nombres únicos, y las de choques no mezclan un `NaN` con una clave numérica que no sea índice. Lo que depende de V8 está escrito (`test_resumen_nan_mezclado_valor_escrito`, `test_h2_…`).
- 24 mutaciones nuevas, distintas de las 11 de la entrega; fallan las 24 (`-x` sobre las pruebas del resumen, `test_objeto_js.py` y `test_catalogo_grilla.py`) y se revirtieron: (1) `R = replicas ?? 1`; (2) `histChoques[1]`; (3) ≥ 3 paralelos; (4) `asignaturasConVarios` sin contar; (5) promedio = σ; (6) alumnos del paralelo sin dividir por R; (7) `slice(-2)` por puntos de código; (8) ventanas por alumno divididas por R; (9) `choquesTop` cortado en 8; (10) H5 revertido; (11) H1 revertido; (12) pares sin contar alumnos; (13) `alumnos` = el mínimo; (14) filtro de servicio solo con `b`; (15) bloques sin ordenar (**solo la detecta la prueba nueva de H2**); (16) desempate por `b` antes que `a`; (17) alumno con 2 cursos ignorado; (18) `trunc` en vez de `floor` en la etiqueta; (19) `null` en `join` escrito «null»; (20) distribución sin `fmt`; (21) `texto_modo` sin `|| 1`; (22) `slice` con `floor`; (23) `ordenar_v8` como V8 12.4; (24) H3 revertido.

### Cierre
- `cd backend && .venv/bin/python -m pytest -rs`: **516 pruebas pasan**, ninguna omitida (503 + 13 de `tests/test_resumen_revision.py`). Python 3.12.2, Node 22.17.0. El único aviso es la deprecación de `httpx` en `starlette.testclient`, anterior a esta rama.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- `git diff --stat 4bdfab7..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío.
- Diferencias que siguen con el código antiguo, todas inalcanzables desde el catálogo: las que dependen de la versión de V8 (σ `NaN` mezclada, H2) y las que lanzan (`TypeError` con un bloque del prototipo; `NotImplementedError` con un paralelo del prototipo, H4, y con 64 o más elementos y un comparador que no es un orden, H1).

## Segunda revisión
2026-12-10, revisión independiente de `4bdfab7..d334221` contra `PF_Todo.gs` ejecutado en Node, sin dar por buenos el SPEC, PROGRESO ni la primera revisión. Python 3.12.2 y Node 22.17.0 (V8 12.4.254.21), en macOS. Después, a pedido del equipo, se repitió con Node 26 y Python 3.13 (ver «Comprobación con Node 26 y Python 3.13»).

**Método.** Lectura del diff de la primera revisión frente al original y un comparador diferencial nuevo, que queda en `tools/paridad/diferencial-resumen/` (README allí). Llama a cada función en Node y en Python con los mismos datos inventados y compara con orden de claves; marca `NaN`, `-0`, ±∞, `undefined` y los `int` de Python de más de 2⁵³ que no son un double. Mira también si alguna de las dos implementaciones modifica lo que recibe. Cada diferencia se vuelve a correr con `ordenar_v8` cambiado por el algoritmo de V8 12.4 (la corrida inicial también con menos de 8 elementos): si así coincide con Node 22, es de la versión de V8 (H8), no real.

Lotes, 4 semillas × 3 000 casos = **12 000 por función, 120 000 en total**: `armar_resumen` (R raros, ocupaciones con `NaN`, ±∞, `None`, bools, `-0`, 1e308 y enteros de 2⁵³ − 1 a 2⁶⁰ + 3, claves `int`; `conCarga`, `totChoques` y `totVentanaCruda` con enteros grandes; `histChoques` como dict, con claves `int`, sin `"0"`, lista, texto y emoji; asignaturas repetidas y algunas numéricas; fotografías `None`, `[]`, de texto con emoji y con filas `None`, de texto, dicts con `length` y elementos `null`, 5 y `true`; `bloquesPorParalelo` «array-like»; límites 2⁵³ + 1, 2⁶⁴ e `Infinity`), `choques_principales`, los 5 textos (resúmenes armados a mano con claves ausentes), `ordenar_v8` (0 a 199 elementos con los comparadores de `peores`, de bloques y la resta, con ±∞ y `-0`), `cortar_lista_js` y `etiqueta_bloque`.

Resultado con el código corregido: **0 diferencias reales** en las 10 funciones. Quedan 96 diferencias de `armar_resumen` que son de la versión de V8 (σ `NaN` mezclada, asignatura repetida o cursos de texto con números, con menos de 64; H8) y 1 440 casos (730 + 710) en que el motor lanza `NotImplementedError` a propósito (un dict con `length` y un índice que falta; R2-H4). Ninguna función modifica lo que recibe, ni en JS ni en Python. Con el código de `d334221` (1 000 casos por función, otra semilla): 240 diferencias reales en `armar_resumen` y 19 en `choques_principales`, todas de R2-H2 a R2-H4.

### Hallazgos
- **R2-H1 [corregido]** La condición de `total=True` en `armar_resumen` (H1) no era exactamente «el comparador de `peores` es un orden». Fallaba en los dos sentidos:
  - Lanzaba sin necesidad: con cursos todos numéricos y distintos, `x.curso < y.curso` compara números y es un orden. Entrada: 102 asignaturas numéricas (1…99, 0,5, −3 y 2,5) barajadas, con σ 0, 1 o 2. Node: el orden por σ y número. Python: `NotImplementedError`.
  - Declaraba un orden que no lo es: dos textos de Python distintos con las mismas unidades UTF-16 (`chr(0xD83D) + chr(0xDE00)` y `"\U0001F600"`) son el mismo texto en JS (`x < y` falso en los dos sentidos), pero `set` los veía distintos. Con 64 o más, `sorted` podía dar otro orden que V8 sin aviso. Solo con textos armados en Python: `json.loads` siempre junta el par.
  - σ ±∞ mezcladas con finitas, σ negativas (R negativo) y `-0` no rompen el orden (∞ − ∞ y 0 − (−0) pasan a comparar nombres, que es tratarlas como iguales), como decía la primera revisión. Un texto y un número iguales (`"1"` y 1) sí lo rompen y lanzan.
  - Corrección: `cifras._orden_total`: σ sin `NaN` mezclados y cursos todos texto distintos por `orden_utf16_js`, o todos números distintos sin `NaN`. Pruebas: `test_r2h1_cursos_numericos_64_o_mas_igual_a_node` (en vivo; fallaba) y `test_r2h1_cursos_iguales_en_utf16_lanza` (fallaba). `backend/CLAUDE.md` tiene la regla nueva.
- **R2-H2 [corregido]** `estado.histChoques[0]` con un histograma que no es un dict: Python llamaba a `.items()` y lanzaba `AttributeError`.
  - Entrada: estado `{conCarga: 9, histChoques: [8, 1], …}` (o `"80"`), catálogo vacío, R 1. Node: `alumnosConChoque` 1. Python: `AttributeError`.
  - JS lee el índice 0 de cualquier cosa: una lista da su primer elemento, un texto su primera unidad UTF-16 (`"😀"` → `"\ud83d"` → `NaN`), un número o un bool nada (undefined → 0) y `null` lanza `TypeError`.
  - Inalcanzable: `estado_desde_fotografia` da un dict. Corrección: `cifras._indice_cero`. Prueba: `test_r2h2_…` (8 valores en vivo, fallaban 7, y `null`).
- **R2-H3 [corregido]** Enteros de Python de hasta 2⁵³ que pasan por dos operaciones: Python hacía la segunda en exacto.
  - Entrada: `conCarga` 2⁵³ y `histChoques["0"]` −1. JS redondea `conChoque` a 2⁵³ y después `100 · 2⁵³ / 2⁵³` = 100. Python: `100 · (2⁵³ + 1)` exacto, pasado a double, da `porcentajeConChoque` 100.00000000000001.
  - Y la salida `replicas` con R = 2⁵³ + 1: Node 9007199254740992, Python 9007199254740993 (el `int` tal cual).
  - Corrección: `conChoque` en double tras la resta y `replicas` como double si es un número. `desbalance_asignatura` ya sumaba en double (Sesión 6, H2). Prueba: `test_r2h3_enteros_grandes_igual_a_node` (4 casos en vivo; fallaban 3).
- **R2-H4 [corregido]** La fotografía, sus filas y los bloques se recorren con `length`; el motor no lo hacía igual.
  - Fotografía de texto `"😀ab"` con `bloquesPorParalelo {"\ud83d": [2], "\ude00": [2]}`: JS ve 4 filas de una unidad UTF-16 y da `[]`. Python recorría puntos de código y armaba el par `\ud83d` con `\ude00` en «Lu 5 - 6».
  - Fila `{"0": "A-01", "1": "B-01", "length": 2}`: Node da el par en «Lu 3 - 4»; Python, `[]`. Con `length` `"3"` hay 3 elementos, con 2,5 también (k < 2,5), con 1,5 la fila se salta (1,5 < 2) y con `"x"` no se salta ni da elementos.
  - Fotografía `5` o `true`: Node `[]`; Python `TypeError`.
  - Corrección: `choques._largo` y `choques._arreglo` (dicts «array-like», textos por unidades UTF-16) para la fotografía, las filas y `bloquesPorParalelo[p]`; el filtro `< 2` mira `length`. Un dict con un índice que falta lanza `NotImplementedError` (sería `undefined`, inalcanzable) y una fotografía `null`, `TypeError`, como JS. Pruebas: `test_r2h4_…` (13 casos en vivo, fallaban 9; y la del hueco). `fotografia._elementos` (Sesión 7) sigue sin aceptar dicts con `length`: puede tener la misma diferencia en la fotografía; no se revisó (fuera de alcance). **Cerrado el 2026-12-11**: tenía 12 diferencias en 6 funciones; ver specs/fotografia/SPEC.md › «Pendiente R2-H4». `_largo`, `_arreglo` e `_indice_cero` pasaron a `objeto_js` (`largo_valor_js`, `recorrer_js`, `indice_js`).
- **R2-H5 [pruebas]** De 16 mutaciones nuevas, 4 no hacían fallar ninguna prueba: (8) `int(length)` en vez de `ceil`, (10) `menor_js` por puntos de código, (12) «ambos de servicio» solo con `True` y (15) la corrida inicial de `ordenar_v8` bajante con `<= 0` (rompe la estabilidad cuando los dos primeros empatan). Se agregaron un caso con `length` 2,5, `test_r2h5_desempates_por_unidades_utf16_igual_a_node` (cursos y pares que empatan y se ordenan por nombre: «ab», «😀X», «ＡB», U+FFFF), `test_r2h5_ambos_de_servicio_con_veracidad_de_js` (`"x"`, 0, `""`, 1, `None`) y `test_r2h5_ordenar_v8_estable_con_empate_al_inicio_igual_a_node` (8, 12, 40 y 70 elementos). Ahora fallan las 16.
- **R2-H6 [documentación]** Afirmaciones de la primera revisión, corregidas en su sitio: el ejemplo de H1 (44.5 / 23.5) no se puede reproducir, y «hasta unas 140 asignaturas» se queda corto (sin diferencias hasta 2 000; en las 30 desde 2 200); la razón de que `sorted` coincida con V8 con un orden no es que los dos usen TimSort, sino que los dos son estables; y el número de casos (unos 48 000) no se puede comprobar porque aquel comparador no quedó en el repositorio.

### Comprobado, sin cambios
- **H3** (`_campo`): cubre todos los sitios donde JS concatena algo que puede ser `undefined` (`asignaturasConVarios`, `a`, `b`, `curso`). En los demás, `pfFmt_(undefined)` y `pfFmt_(null)` dan «0», `join` escribe vacío con los dos y `info.desbalance / R` da `NaN` con undefined y 0 con null, que `fmt` escriben igual. 12 000 textos por función con claves ausentes en cada nivel: 0 diferencias.
- **H5**: no quedan sitios que conviertan antes de mirar la veracidad: `histChoques[0] || 0`, `busquedaLocal`, `replicas`, `limite`, `fotografia`, `servicio` y `info.replicas` miran el valor crudo.
- Revertir H1, H3 o H5 hace fallar sus pruebas (`test_h1_…_lanza`, `test_h3_…`, `test_h5_…[0_0]`).
- **Entradas que se modifican:** ninguna, en JS ni en Python. En JS, `l.sort()` ordena una lista de `enBloque` (interna), `grupos[g].bloques.sort` y `x.bloque = …` tocan objetos creados en la función, y `cursoParalelos[a].slice()` copia antes del `sort()`. En Python, la ocupación se copia antes de `claves_texto`.
- **`x − y < 0` ⇔ `x < y`** con ±∞ y sin `NaN`: cierto. ∞ − ∞ y −∞ − (−∞) dan `NaN` (no menor) y `∞ < ∞` es falso; ∞ − (−∞) = ∞ y −∞ − ∞ = −∞ tienen el signo de la comparación; dos doubles finitos distintos nunca restan 0 (subdesborde gradual) y un desborde da ±∞ con el signo correcto; 0 − (−0) = 0. 12 000 llamadas a `ordenar_v8` con ±∞ y `-0`: 0 diferencias.
- **64 o más elementos y Python 3.13 o superior:** comprobado después en 3.13.18 (abajo). Razonado desde CPython: con `total=True` el comparador es un orden y, con empates (bloques con el mismo id, o dos ∞), `sorted` es estable en todas las versiones, igual que V8 desde ES2019. Un orden y un algoritmo estable tienen un solo resultado posible, así que el cambio de `count_run` en 3.13 (corridas bajantes que incluyen iguales, invertidas sin romper la estabilidad) no lo cambia. Con un comparador que no es un orden sí podría cambiar entre versiones de CPython: por eso se lanza.
- **Valores escritos que dependen de V8** (`test_resumen_nan_mezclado_valor_escrito`, `test_h2_bloques_nan_y_clave_no_indice_valor_escrito`): comprobados después en Node 26 (abajo).
- **Ninguna prueba en vivo depende de la versión de V8**: con `ordenar_v8` y `ordenar_numeros` cambiados por el algoritmo de V8 12.4 (`v8_12_plugin.py`), las 552 pruebas dan 543 en verde contra Node 22 y fallan 9, ninguna en vivo: 5 de valor escrito en V8 14.6 (2 del resumen, 2 de `test_objeto_js.py` y 1 de `test_metricas.py`) y 4 que esperan `NotImplementedError` (el plugin no lanza). Incluye `tests/test_resumen_revision.py` y las de esta revisión.
- **Tamaño real:** catálogo de 300, 600 y 1 200 asignaturas (1 a 5 paralelos, 1 a 3 bloques) y fotografía de 3 000, 6 000 y 12 000 alumnos con 3 a 7 cursos: Python 0,12, 0,25 y 0,53 s; Node 0,016, 0,029 y 0,054 s; resultado igual (JSON con orden). Crece lineal; nada cuadrático. El tiempo se va en ordenar los pares (`_comparar_pares` con `menor_js`), que es n log n.
- Ocupación con claves `int` (`claves_texto`) y enteros de más de 2⁵³ en ocupación, `totChoques`, `totVentanaCruda` y límites: iguales a Node (los de `conCarga` y R, en R2-H3).

### Comprobación con Node 26 y Python 3.13
Hecha al final, en la misma máquina, con binarios descargados en una carpeta temporal (no se instaló nada en el sistema ni cambió el `node` ni el `.venv` del proyecto): Node 26.15.0 (V8 14.6.202.34) de nodejs.org y CPython 3.13.18 de `python-build-standalone` (astral-sh, 20261210), los dos verificados con su SHA-256 publicado; con 3.13, las mismas versiones de fastapi, uvicorn, pytest y httpx que el `.venv`.
- **Valores escritos de V8 14.6: correctos.** Node 26 da `peores` `A B C D E` con σ `NaN` en la segunda (`test_resumen_nan_mezclado_valor_escrito`) y los bloques `[3, 5, 20, NaN]` con «Lu 7 - 8, Lu 11 - 12, Mi 13 - 14, undefined undefined» (`test_h2_…`), exactamente lo escrito. Node 22 da `C A B D E` y `[5, 20, NaN, 3]`, como dicen el SPEC y las pruebas.
- **Comparador contra Node 26: 0 diferencias** en los 120 000 casos (las mismas 4 semillas). Las 96 que contra Node 22 eran de la versión de V8 desaparecen: `ordenar_v8` reproduce V8 14.6 también con σ `NaN` mezclada, asignaturas repetidas y cursos de texto con números. Siguen los 1 440 `NotImplementedError` a propósito.
- **pytest:** 552 en verde, ninguna omitida, con Python 3.12.2 + Node 26, Python 3.13.18 + Node 22 y Python 3.13.18 + Node 26. `run-tests-pf.js` con Node 26: 292 afirmaciones, 0 fallas.
- **Python 3.13 y 64 o más elementos:** el comparador con Python 3.13.18 y Node 26 también da 0 diferencias en los 120 000 casos; un tercio de las 12 000 llamadas a `ordenar_v8` tiene de 64 a 199 elementos, con empates, ±∞ y `-0`. Confirma lo razonado: con un orden, el cambio de `count_run` no cambia el resultado.

### Mutaciones
16 nuevas, distintas de las 11 de la entrega y de las 24 de la primera revisión, sobre `cifras.py`, `choques.py`, `texto.py`, `ordenar_v8` y `cortar_lista_js`; fallan las 16 (las 4 de R2-H5 después de agregar sus pruebas) y se revirtieron: (1) `_orden_total` sin la clave UTF-16; (2) cursos numéricos nunca son orden; (3) `histChoques` lista sin índice 0; (4) `conChoque` en `int` exacto; (5) `replicas` de salida sin convertir; (6) fotografía recorrida por puntos de código; (7) filtro `< 2` sobre los elementos y no sobre `length`; (8) `int(length)` en vez de `ceil`; (9) `peores` por σ ascendente; (10) `menor_js` por puntos de código; (11) pares sin el caso «a mayor»; (12) «ambos de servicio» solo con `True`; (13) `texto_modo` divide las ventanas por R; (14) «sí» solo con `True`; (15) corrida bajante con `<= 0`; (16) `slice` con `NaN` da todo.

### Cierre
- `cd backend && .venv/bin/python -m pytest -rs`: **552 pruebas pasan**, ninguna omitida (516 + 36 de `tests/test_resumen_revision2.py`). Python 3.12.2, Node 22.17.0. El único aviso es la deprecación de `httpx` en `starlette.testclient`, anterior a esta rama.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- `git diff --stat 4bdfab7..HEAD -- legacy tools/paridad/esperados backend/app frontend`: vacío. G-06 y G-07 no cambian.
- `motor/resumen/`: `choques.py` 170 líneas, `cifras.py` 157; sin E/S.
- Diferencias que siguen con el código antiguo, todas inalcanzables desde el catálogo: las que dependen de la versión de V8 (σ `NaN` mezclada, asignatura repetida o cursos de texto con números, con menos de 64, H8; bloques con `NaN` y una clave que no es índice, H2) y las que lanzan (`TypeError` con un bloque del prototipo; `NotImplementedError` con un paralelo del prototipo, H4, con 64 o más elementos y un comparador que no es un orden, H1/R2-H1, y con un dict «array-like» con huecos, R2-H4).
