# SPEC — resumen: cifras por semestre, asignaturas más desbalanceadas y choques más conflictivos

## Encargo
- Funcionalidad y responsable: el resumen de una fotografía (`backend/motor/resumen/`). Sesión 8, equipo con Claude Code.
- Tarjeta del tablero: Sesión 8 — estado y resumen.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación genera la fotografía del semestre (Sesión 7) y necesita ver, por semestre, cuántos alumnos quedan con choques, cuántas ventanas tienen, qué asignaturas reparten peor a sus alumnos entre paralelos y qué pares de paralelos chocan para más alumnos. Con eso decide qué clase mover (Sesiones 10 y 11).
- Estado: borrador del equipo. Reproduce el comportamiento observado y no cambia reglas. Propone el destino de 12 funciones (3 de ellas cambian de fila en el INVENTARIO). Las preguntas del final son para el equipo.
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
- **`estado.histChoques[0]`**: la clave es `"0"` (convención de claves); un histograma con claves `int` se pasa a texto antes de leer.
- **`sort()` sin comparador** (paralelos de una asignatura y de un bloque): por unidades UTF-16, no por puntos de código (`orden_utf16_js`, la misma clave que `estimaciones_por_fila`). Un emoji (U+1F600, sustitutos D83D…) va antes que U+FF21 en JS y después en Python.
- **`numero: p.slice(-2).replace(/^0/, "")`** con `cortar_js`: `"AAA1001-01"` → `"1"`, `"MAT1000-XX"` → `"XX"`, `"FIN100-14-06"` → `"6"`, `"IER010-100"` → `"0"`, `"A"` → `"A"`, y con emoji puede quedar un sustituto suelto (`"😀1"` → `"\ude001"`), como JS.
- **`(ocupacion[p] || 0) / R`**: ausente, `0`, `None` o `NaN` dan 0 (`NaN || 0` es 0). `desbalance_asignatura` hace lo mismo, así que una ocupación `NaN` cuenta como 0 también en σ (comprobado en Node). Solo una ocupación ±∞ da σ `NaN` (∞ − ∞), y un R no numérico la da en todas.
- **`peores.sort`** con `y.desviacion − x.desviacion || (x.curso < y.curso ? −1 : 1)`: la resta da `NaN` con una desviación `NaN`, y `NaN || …` pasa a comparar nombres. El comparador nunca devuelve 0 ni `NaN`. Es un orden total salvo en dos casos inalcanzables desde el catálogo: una desviación `NaN` junto a otras numéricas (solo con una ocupación ±∞ que llega de fuera) y una asignatura repetida en `asignaturas`. En esos casos el resultado depende de la versión de V8, como en H8 (SPEC catalogo-grilla): `ordenar_v8` reproduce el algoritmo de V8 14.6 (Node 26), el mismo de `ordenar_numeros` con cualquier comparador, hasta 63 elementos; con 64 o más lanza `NotImplementedError`. Ejemplo (prueba con valor escrito): σ `[B: NaN, A: 1, C: 2, D: 1, E: NaN]` → V8 14.6 `A B C D E`; Node 22.17 (V8 12.4) da `C A B D E`, porque arma una corrida también con menos de 8 elementos. Con un orden total, cualquier versión da lo mismo y la prueba en vivo compara con Node.
- **`slice(0, limite || 8)`** y `slice(0, limite || 10)`: `cortar_lista_js` (negativo cuenta desde el final, decimal se trunca, texto se convierte, `Infinity` da todo).
- **`choquesTop`**: con `fotografia` `None` es `[]`; con `[]` se calcula y también da `[]`.
- **`for…in` de `enBloque`** (`choques_principales`): las claves de índice entero (bloques 0–34) van de menor a mayor y `"NaN"`, `"1.5"` o `"-1"` al final, en orden de inserción (`ordenar_claves`). `pares` y `grupos` tienen claves con «|», que nunca son índices: orden de inserción.
- **`bloquesPorParalelo[p] || []`** se recorre con `length`, como en la fotografía (`_bloques`): un número o un dict no dan bloques y un texto da sus letras.
- **Un bloque que es clave de `Object.prototype`** (`"constructor"`, `"toString"`…) en `enBloque`: JS lanza `TypeError` (`.push` no existe); Python también. Inalcanzable desde el catálogo.
- **`l[x] === l[y]`**: un paralelo repetido en un alumno no forma par consigo mismo.
- **La clave `a|b|bloque` se separa con `split("|")`.** Un paralelo que contiene «|» la rompe: `"P|1"` con `"Q"` en el bloque 3 da la clave `"P|1|Q|3"`, y JS arma el par `a = "P"`, `b = "1"`, bloque `Number("Q")` = `NaN`, que se etiqueta «undefined undefined». Se reproduce y se documenta, no se corrige: la normalización (R-NOR) nunca deja «|» en un paralelo.
- **`Number(t[2])`** con `numero_js`; un bloque decimal (`1.5`) queda `1.5`.
- **`bloques.sort((x, y) => x.idBloque − y.idBloque)`**: con `NaN` el comparador no es consistente; se usa `ordenar_v8`. Los bloques llegan con la forma del `for…in` (enteros ascendentes y después los `NaN`), que todas las versiones de V8 dejan tal cual (H8, opción c): se comparó en vivo con un par que choca en 1, 3, 5 y dos bloques de texto.
- **`lista.sort`** con alumnos, cantidad de bloques y `(p.a < q.a ? −1 : p.a > q.a ? 1 : (p.b < q.b ? −1 : 1))`: los pares `(a, b)` son únicos (son las claves de `grupos`), así que es un orden total; la comparación de texto es por unidades UTF-16.
- **`servicio`** siempre es `false`: los pares de dos cursos de servicio se omiten antes.
- **`etiqueta_bloque`** con un id fuera de 0–34, decimal o `NaN`: `PF_DIAS_TEXTO[…]` es `undefined` y JS escribe «undefined». `NaN` → «undefined undefined»; 35 → «undefined 1 - 2»; −1 → «undefined undefined» (`−1 % 7` es −1 en JS); 1,5 → «Lu undefined»; `"3"` → «Lu 7 - 8»; `None` → «Lu 1 - 2».
- **Textos**: `fmt` (coma decimal, «≈0») y los rótulos letra por letra. `texto_modo` usa `R = info.replicas || 1`.

### Preguntas para el equipo
1. `numero` toma los 2 últimos caracteres del paralelo: `IER010-100` da «0» y `FIN100-14-06` da «6». El diálogo antiguo lo mostraba como «-0» y «-6». ¿La pantalla nueva muestra el sufijo real del paralelo (lo que va tras el último guion) o se conserva `numero` tal cual? El motor lo conserva por paridad.
2. `servicio` en `choquesTop` siempre es `false` (el original filtra esos pares antes). ¿La API lo conserva por compatibilidad o lo quita?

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
