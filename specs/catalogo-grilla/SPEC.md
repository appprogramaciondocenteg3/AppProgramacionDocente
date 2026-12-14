# SPEC — catalogo-grilla: lectura de la grilla bloque × sala y construcción del catálogo

## Encargo
- Funcionalidad y responsable: lectura de la grilla HorariosYSalas y construcción del catálogo (`backend/motor/catalogo/`), más la ocupación por paralelo y `barajar`. Sesión 5, equipo con Claude Code.
- Tarjeta del tablero: Sesión 5 — catálogo: lectura de la grilla y construcción del catálogo.
- Usuario, situación concreta y decisión que necesita tomar: ninguna directa. El catálogo decide qué clases existen, en qué bloque y sala, qué paralelos tiene cada asignatura y qué queda fuera de la simulación (y se informa). Todo lo demás (fotografía, métricas, movimientos) parte de él, y su orden cambia el resultado de la fotografía (R-CAT-03, §5.6).
- Estado: borrador del equipo. Reproduce el comportamiento observado; no cambia reglas. Las preguntas del final son para el equipo e Ignacio.
- Fecha y resultado de la revisión: 2026-12-10, tres revisiones sobre el diff y el original. Primera: H1–H3 corregidos. Segunda: H4 y H5 corregidos, H6 (documentación) y H7 (resto de H3) aplicados. Tercera: H8 decidido [PROP], H9 y H10 corregidos, H11 (contrato) documentado (ver «Revisión», «Segunda revisión» y «Tercera revisión»). El resto coincide con Node.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs` sin cambios, rarezas incluidas.

Ejemplo observado (grilla de `pfFixture_`, datos inventados): la fila `Lu 1 - 2` con `ICI1111-1` en la sala S1 (columna D, índice 3) da la entrada `{paralelo: "ICI1111-01", bloque: 0, actividad: "CATEDRA", profesor: "ANA", sala: "S1", fila: 2, columna: 3, replica: false}`; `Vi 13 - 14` da el bloque 34. El catálogo tiene 4 asignaturas y `ICI2222` dos paralelos (`ICI2222-01`, `ICI2222-02`), en orden de lectura.

Fuera de esta entrega:
- `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_`: dependen de `pfVentanaDia_`, `pfUmbralVentana_` y `pfPenalizarVentana_` (métricas). Van en la Sesión 6.
- `pfCursosPorAlumno_`, la fotografía, `pfRecursos_`, `pfEtiquetaBloque_`, la importación de archivos (V-01…V-03), la API y el frontend.

### Paso 0 — qué tipos de celda recibe el motor [PROP], pregunta abierta
Hoy `texto` lanza `TypeError` con una fecha; en el original una celda de fecha pasa como `String(fecha)` (SPEC catalogo-normalizacion, pregunta 3; HANDOFF §10 B-22, §13 V-01).
- [PROP] **El motor recibe solo `str`, números (`int`, `float`), `bool` y `None`.** La importación (backend/app/) convierte cualquier otro tipo antes de llamar al motor. HANDOFF B-22 ya propone «importar todo como texto», pero falta decidir **a qué texto** pasa una fecha (la fecha leída de XLSX no tiene la forma de `String(fecha)` de Apps Script, que además depende de la zona horaria) y si la celda se excluye con aviso.
- No se resuelve en el código: `texto` sigue lanzando `TypeError` (decisión de la Sesión 4). Pregunta para el equipo/Ignacio al final.
- **Efecto de V-03 (2026-12-10):** [CONF Ignacio 2026-12-10] una celda que Sheets convirtió en fecha → se salta la fila y se avisa. Ya no hace falta decidir «a qué texto» pasa la fecha: la importación la detecta y salta la fila con aviso. El [PROP] (el motor recibe solo `str`, números, `bool` y `None`) es compatible y no cambia. Ver la pregunta 1.

## Datos e interfaces
Lógica pura, sin E/S. La grilla es la matriz de valores de HorariosYSalas (`list[list[celda]]`, una fila por lista; las filas pueden ser cortas o `None`). La configuración es el dict de `config_por_defecto()` más, opcionalmente, `asignaturasSemestre` y `paralelosCursos` (listas que hoy arma `pfListasSemestre_` desde las hojas, l. 2386-2392).

### Módulos
`catalogo.py` pasaba de 400 líneas, así que es un subpaquete. `from motor.catalogo import normalizar_paralelo` sigue funcionando (el `__init__` reexporta todo).

| Módulo | Contenido |
|---|---|
| `motor/constantes.py` | `DIAS`, `DIAS_TEXTO`, `BLOQUES`, `BLOQUES_TEXTO`, `TOTAL_DIAS`, `BLOQUES_POR_DIA`, `TOTAL_BLOQUES` (PF_Todo.gs:28-37). `DIAS` acepta `Lu` y `lu`; `BLOQUES` acepta `1 - 2` y `1-2`. |
| `motor/objeto_js.py` | Semántica de los objetos de JS que cambia resultados: claves del prototipo, orden de claves y `sort` de V8 con `NaN` (ver «Diferencias JS/Python»). |
| `motor/formato.py` | + `largo_js`, `cortar_js` (antes privados de `catalogo.py`; ahora los usan dos módulos), `ESPACIO_JS` (el `\s` de JS) y `colapsar_espacios_js`. |
| `motor/azar.py` | + `barajar`. |
| `motor/catalogo/normalizacion.py` | Lo de la Sesión 4 + `normalizar_dia`, `leer_replicas`. |
| `motor/catalogo/salas.py` | `salas`, `es_marca_a3`, `columnas_replica`. |
| `motor/catalogo/grilla.py` | `columnas_de_sala`, `validar_columnas`, `letra_columna`, `ids_bloques` y los auxiliares de celda. |
| `motor/catalogo/construccion.py` | `construir_catalogo` y los tipos `Catalogo`, `Entrada`, `Excluida`. Va aparte de `grilla.py` porque usa `salas.py`, que a su vez usa `grilla.py`. |
| `motor/catalogo/ocupacion.py` | `ocupacion_desde_fotografia`, `ocupacion_completa`, `cambiar_ocupacion`, `ceros`, `sumar_bloques`. |

### Forma del catálogo [PROP]
`construir_catalogo` devuelve un `dict` tipado (`TypedDict` `Catalogo`) con las **mismas 8 claves que JS**, en camelCase y en el mismo orden: `asignaturas`, `paralelos`, `bloquesPorParalelo`, `cursoParalelos`, `setAsignaturas`, `entradas`, `excluidas`, `columnasDeSala`. Así se compara con Node sin traducir y el código que se porte después lee las mismas claves. Las entradas y excluidas también son `TypedDict` (`Entrada`, `Excluida`), igual que `Sala`. Se prefirió a `dataclass` porque la comparación con Node es directa y el resto del motor antiguo trata el catálogo como objeto.

- Los ids de bloque son `int` 0–34. Excepción (rareza P-01, abajo): un texto.
- `columnas_replica` devuelve `{"replica": {col_replica: col_real}, "real": {col_real: col_replica}}` con claves `int`, ordenadas de menor a mayor (en JS son claves numéricas).
- **Convención de claves [PROP]** (segunda revisión, H6). Un objeto de JS usado como diccionario se representa con un `dict` cuyas claves son **siempre texto** (`objeto_js.clave_js`: `5`, `5.0` y `"5"` → `"5"`), en el orden de `ordenar_claves`. Así lo hacen `bloquesPorParalelo`, `cursoParalelos`, `setAsignaturas`, los filtros y la ocupación; quien escribe y quien lee usan `clave_js`, y un dict de ocupación que llega de fuera debe traer claves de texto. **Única excepción:** los dicts de ids de bloque y de columnas (`ids_bloques`, `columnas_replica`), con claves `int` (o el texto de P-01 en `ids_bloques`), porque el motor los arma y los consulta siempre con enteros. Quien porte código que llegue a esos ids por `for…in` (en JS, texto) debe convertirlos con `int` antes de consultar. El JSON es el mismo en los dos casos. **Frontera (tercera revisión):** hoy la única consulta cruzada es `c in replicas` en `construir_catalogo`, con `int` en los dos lados. Quedan tres para portar, donde la clave puede llegar como texto desde la API: `protegidos[destino]` (l. 1364), `pfIdsBloques_(…)[bloqueActual]` (l. 4214) y `cd in rep.replica` (l. 5253). En Python, `"8" in {8: 3}` es `False` sin aviso: convertir con `int` en la API, antes de llamar al motor, y no pasar estos dicts por JSON y de vuelta sin convertir sus claves.
- `ids_bloques` devuelve `{id: True}` con claves `int` ascendentes.

Ejemplo (datos inventados): `ids_bloques(["Ju 7 - 8", "Ju 7-8", "Xx 1 - 2", "Lu 99"])` da `{24: True}`; `letra_columna(122)` da `"DS"`; `leer_replicas("  ", 20)` da `20`.

## Funciones antiguas que cubre

| Función | Origen | Destino | HANDOFF | Fila de INVENTARIO |
|---|---|---|---|---|
| `pfNormalizarDia_` | PF_Todo.gs:163 | `catalogo/normalizacion.py › normalizar_dia` | §4.1 R-CAT-01 | línea 46 |
| `pfLeerReplicas_` | PF_Todo.gs:131 | `catalogo/normalizacion.py › leer_replicas` | §4.2 R-FOT-04 | línea 42 |
| `pfColumnasDeSala_` | PF_Todo.gs:213 | `catalogo/grilla.py › columnas_de_sala` | §4.1 R-CAT-01 | línea 51 |
| `pfValidarColumnas_` | PF_Todo.gs:229 | `catalogo/grilla.py › validar_columnas` | §4.1 R-CAT-01 | línea 52 |
| `pfLetraColumna_` | PF_Todo.gs:254 | `catalogo/grilla.py › letra_columna` | — | línea 53 |
| `pfConstruirCatalogo_` | PF_Todo.gs:272 | `catalogo/construccion.py › construir_catalogo` | §4.1 R-CAT-01…04 | línea 54 |
| `pfIdsBloques_` | PF_Todo.gs:597 | `catalogo/grilla.py › ids_bloques` | §4.6 R-MOV-04, §7.4 | línea 68 |
| `pfColumnasReplica_` | PF_Todo.gs:580 | `catalogo/salas.py › columnas_replica` | §4.1 R-CAT-04 | línea 67 |
| `pfSalas_` | PF_Todo.gs:4333 | `catalogo/salas.py › salas` (**antes** `cambios.py`) | §4.6, B-09 | línea 266 |
| `pfEsMarcaA3_` | PF_Todo.gs:4358 | `catalogo/salas.py › es_marca_a3` (**antes** `cambios.py`) | §4.6, B-19 | línea 267 |
| `pfOcupacionDesdeFotografia_` | PF_Todo.gs:436 | `catalogo/ocupacion.py › ocupacion_desde_fotografia` | §4.2 | línea 58 |
| `pfOcupacionCompleta_` | PF_Todo.gs:450 | `catalogo/ocupacion.py › ocupacion_completa` | §4.2 | línea 59 |
| `pfCambiarOcupacion_` | PF_Todo.gs:458 | `catalogo/ocupacion.py › cambiar_ocupacion` | §4.2 | línea 60 |
| `pfCeros_` | PF_Todo.gs:464 | `catalogo/ocupacion.py › ceros` | — | línea 61 |
| `pfSumarBloques_` | PF_Todo.gs:470 | `catalogo/ocupacion.py › sumar_bloques` | §5.2 | línea 62 |
| `pfBarajar_` | PF_Todo.gs:155 | `azar.py › barajar` (**antes** `catalogo.py`) | §5.2, §5.6.2 | línea 45 |

Cambios de destino [PROP], como el de `azar.py` en la Sesión 3:
- `pfSalas_` y `pfEsMarcaA3_` (INVENTARIO las ponía en `cambios.py`): las necesita `pfColumnasReplica_`, y por ella `pfConstruirCatalogo_`. Leen la grilla, igual que el catálogo; `cambios.py` las importará de aquí.
- `pfBarajar_` va a `azar.py` (pendiente desde la Sesión 3): solo consume el generador y es el único consumidor en la fotografía (§5.6.2).

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado en el código antiguo · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio.

### R-CAT-01 Grilla [OBS]
- Fila 2 de la hoja (índice 1) = encabezado. Las salas empiezan en la columna D (índice 3) y van de 5 en 5 mientras el encabezado diga `Curso` (sin distinguir mayúsculas, recortado). El primer bloque de 5 que no dice `Curso` corta la lectura: las salas siguientes desaparecen sin aviso; `validar_columnas` es quien avisa.
- `validar_columnas` [OBS] da dos tipos de aviso, con estos textos exactos: «Hay columnas 'Curso' fuera del paso de cinco (…)…» (letras de columna separadas por coma) y «La sala en la columna X no tiene 'Actividad' en su segunda columna.» (solo si esa celda no está vacía y no dice `Actividad`).
- Se recorren **todas** las filas desde el índice 1 (incluida la del encabezado, que nunca calza). Día: `normalizar_dia(columna A)` = los 2 primeros caracteres si el texto tiene 3 o más (`Lu 1 - 2` → `Lu`), o el texto entero si es más corto. Bloque: columna C recortada, exacta (`1 - 2` o `1-2`; `1 -2` no calza). Una fila que no calza se ignora sin aviso. Id = día·7 + bloque.
- Por cada sala: celda de curso → `normalizar_paralelo`; sin paralelo o con asignatura vacía, se salta.
- [OBS] Detalles que el HANDOFF no menciona: `actividad` va en mayúsculas; `profesor` y `sala` recortados; `fila` y `columna` son índices 0-based de la matriz (fila de la hoja = `fila + 1`); los días en minúscula (`lu`) se aceptan, pero `LU` no.

### R-CAT-02 Filtros [OBS]
- `asignaturasSemestre` (lista): si existe y no está vacía, una asignatura que no está queda en `excluidas` con motivo `asignatura`.
- `paralelosCursos` (lista) **y** `exigirParaleloEnCursos` verdadero: si la lista existe y no está vacía, un paralelo que no está queda en `excluidas` con motivo `paralelo`. Se revisa después del filtro por asignatura.
- Cada excluida guarda `paralelo`, `texto` (la celda recortada), `curso`, `bloque`, `fila`, `columna`, `motivo`, en ese orden, una por celda (no por paralelo).
- Sin configuración (`None`) se usa `config_por_defecto()`, que no trae ninguna de las dos listas: no se filtra nada.

### R-CAT-03 Orden canónico [OBS]
- `asignaturas`, `paralelos`, `entradas`, `excluidas` y `cursoParalelos[asig]` siguen el orden de lectura: por filas y, dentro de cada fila, por salas.
- `bloquesPorParalelo[p]`: sin repetidos y de menor a mayor.
- [OBS] Las claves de `bloquesPorParalelo`, `cursoParalelos` y `setAsignaturas` siguen el orden de inserción, **salvo** las que JS trata como índice entero (`"1234567"`), que van primero y en orden numérico. Solo un paralelo o una asignatura sin guion ni letras puede serlo (celda `1234567-`). Se reproduce. Esto matiza HANDOFF §5.6.1 («nada más depende del orden de iteración de los objetos»): no cambia la fotografía, pero sí el JSON.

### R-CAT-04 Réplicas [OBS]
- `salasReplica` (`{"sala réplica": "sala real"}`, por defecto `{"IBC 2-B": "IBC 2-C"}`) se cruza con los nombres de `salas()` en mayúsculas y con los espacios colapsados (`\s` de JS). Si alguna de las dos no está, el par se ignora sin aviso. Si dos salas tienen el mismo nombre, gana la última; si dos pares chocan, gana el último (orden de JS: primero las claves numéricas).
- [OBS] Si `salasReplica` no es un objeto, `for…in` recorre los índices (`"0"`, `"1"`…) de una lista o de un texto, y nada en un número o un bool; se reproduce (segunda revisión, H5).
- Una entrada es `replica = true` si su columna es réplica **y** la celda de la sala real (misma fila) se normaliza al mismo paralelo. La entrada igual se agrega y su bloque igual se suma (no duplica: `bloquesPorParalelo` no repite).
- [OBS] Una sala declarada réplica de sí misma marca todas sus clases como réplica.

### Salas (`salas`) [OBS]
- Por sala, las 5 celdas de la fila 1 (índice 0): la primera que calza con `/^cap[a-z]*\.?\s*:?\s*(\d+)/i` da la capacidad (`capac: 41`, `capc: 17`, `CAP.:5`); la primera que no, el nombre; las demás, marcas en mayúsculas (`GENESIS` → `genesis: true`).
- Sin nombre en la fila 1: el primer texto no vacío de la columna Sala (índice +3) desde la fila de índice 2 que no sea marca A3. Si no hay: `Sala k` (k desde 1).
- `es_marca_a3`: contiene `*`, o empieza con `A3` seguido de algo que no sea letra ASCII, dígito o `_` (`A3*`, `a3`, `A3 grande`, `A3é` sí; `A30`, `A3_` no).

### Configuración usada (HANDOFF §7.4)
| Clave | Valor por defecto | Estado | Efecto aquí |
|---|---|---|---|
| `salasReplica` | `{"IBC 2-B": "IBC 2-C"}` | [OBS] | R-CAT-04 |
| `exigirParaleloEnCursos` | `true` | [OBS] | R-CAT-02, solo con `paralelosCursos` |
| `asignaturasSemestre` | no existe (la agrega `pfListasSemestre_`) | [OBS] | R-CAT-02 |
| `paralelosCursos` | no existe (la agrega `pfListasSemestre_`) | [OBS] | R-CAT-02 |
| `bloquesProtegidos` | `["Ju 7 - 8"]` | [OBS] | entrada de `ids_bloques` (R-MOV-04) |

[OBS] §7.4 no lista `asignaturasSemestre` ni `paralelosCursos`: no son configuración del usuario, sino listas que se leen de las hojas en cada ejecución y viajan con la configuración (no se guardan, l. 2408). En la versión web las entregará la importación.

### Ocupación y réplicas [OBS]
- `ocupacion_desde_fotografia`: alumnos por paralelo, en orden de primera aparición (salvo claves de índice entero, primero). `ocupacion_completa`: todos los paralelos del catálogo, los sin alumnos en 0, y luego los de la fotografía que no están en el catálogo.
- `cambiar_ocupacion` suma `signo` en el sitio; `sumar_bloques` suma `signo` en los bloques 0–34 y salta los demás (`None` no hace nada).
- `leer_replicas(texto, sugerido)`: vacío → `sugerido`; solo dígitos ASCII y entre 1 y 1000 → el número (`"0010"` → 10); lo demás → `None` (R-FOT-04).
- `barajar(lista, rnd)`: Fisher-Yates desde el final con `floor(rnd()·(i+1))`, en el sitio, y devuelve la misma lista.

### Diferencias JS/Python resueltas en la traducción [OBS] (comprobadas en Node)
- **P-01, claves del prototipo en `x in obj`.** Las 12 claves de `Object.prototype` (`constructor`, `__proto__`, `toString`, `valueOf`, `hasOwnProperty`…) «están» en cualquier objeto de JS. Se reproduce lo que hace el original:
  - Celda de bloque `constructor` (columna C): **no se ignora**. El id sale como texto (`día·7 + función` → `"0function Object() { [native code] }"`; `__proto__` → `"7[object Object]"`). Entra en `entradas`/`excluidas` con ese id, y en `bloquesPorParalelo` queda `NaN` (JSON `null`), ordenado como lo ordena V8. Igual en `ids_bloques` (`"Lu constructor"`).
  - Paralelo con asignatura del prototipo (`constructor-01`): el original lanza `TypeError: cursoParalelos[curso].push is not a function`; aquí también (`TypeError`).
  - Paralelo que es clave del prototipo (`constructor-`): entra en `entradas`, su asignatura (`construc`) en `asignaturas`, pero no entra en `paralelos`, `bloquesPorParalelo` ni `cursoParalelos`.
  - **No se reproduce:** el paralelo `__proto__` (celda `__proto__-`). En JS, `bloquesSet["__proto__"][id] = true` escribe en `Object.prototype`, y desde ahí **todos** los paralelos heredan ese bloque y aparece un paralelo `"0"` (comprobado en Node). Aquí lanza `NotImplementedError`, solo cuando el original contaminaría: un paralelo `__proto__` que pasa los filtros (su asignatura es `__prot`, así que `asignaturasSemestre` sin ella lo excluye y no se lanza nada). Asignaturas, listas de filtros, nombres de sala, claves de `salasReplica` y de ocupación `__proto__` no contaminan en JS (asignar un valor que no es objeto a `__proto__` se ignora) y aquí no lanzan; comprobado en Node en la segunda revisión.
  - Asignatura o paralelo del prototipo con filtros activos: pasan siempre el filtro.
  - Ocupación de `constructor`: `(x || 0) + 1` sobre una función da el texto `"function Object() { [native code] }1"`. Se reproduce.
  - Días (≤ 2 caracteres) y nombres de sala (en mayúsculas) no pueden ser claves del prototipo.
- **Orden de claves**: las de índice entero van primero y en orden numérico (ver R-CAT-03). `objeto_js.ordenar_claves`.
- **Claves siempre texto** (revisión, H1): en JS `5` y `"5"` son la misma clave. `objeto_js.clave_js` devuelve siempre texto, así que `asignaturasSemestre: [1234567]` deja pasar la asignatura `1234567` y la ocupación suma `5` y `"5"` juntos. Las únicas claves `int` del motor son los ids de bloque (`ids_bloques`, `columnas_replica`), que el código arma directamente.
- **`ids_bloques` sin lista** (revisión, H2): `(etiquetas || []).length` solo existe en una lista o un texto (un texto se recorre carácter por carácter, en unidades UTF-16). Un objeto, un número o un bool dan `{}`. No se reproduce un objeto con una clave `length` (JS lo recorre como lista), ni aquí ni en `asignaturasSemestre`/`paralelosCursos` (Python no filtra; Node sí): la configuración nunca lo trae.
- **`sort` con `NaN`**: el comparador `x - y` da `NaN` y el resultado depende del algoritmo de V8. Se dedujo registrando en Node las comparaciones que hace: hasta 7 elementos, inserción binaria desde el segundo; de 8 a 63, una corrida inicial (si baja se invierte, y una corrida bajante se corta también en un `NaN`; una subiente no) y luego inserción binaria. `objeto_js.ordenar_numeros` lo reproduce y coincide con Node 26.15.0 (V8 14.6.202.34) en 405 listas al azar y, en la segunda revisión, en 9 894 listas de largo 0 a 63 con `NaN` en cada posición, y sin `NaN` de largo 64, 100, 511, 512, 513 y 1000. Con `NaN` y 64 o más no se comparó (aquí lanza). Con `NaN` y 64 o más elementos lanza `NotImplementedError` (un paralelo tiene a lo sumo 35 bloques más 60 ids raros). Sin `NaN`, `sorted()`. [OBS] Es el V8 de Node 26; no se sabe si el de Apps Script ordena igual.
  - **Decisión del equipo [PROP] (tercera revisión, H8):** con `NaN` el comparador no es consistente y el estándar deja el orden a la implementación; Node 22 (V8 12.4) ordena distinto que Node 26 (V8 14.6) en listas de hasta 7 elementos, porque V8 12 arma primero una corrida también en ellas. «Igual al original» no está definido. Se combinan las opciones a, b y c: (a) `ordenar_numeros` se queda como está y fija el comportamiento de V8 14.6, como comportamiento no especificado; (b) la prueba en vivo compara con Node solo listas sin `NaN`, y los casos con `NaN` quedan como valores esperados escritos en `tests/test_objeto_js.py`; (c) en `construir_catalogo` la lista siempre llega como ids enteros ascendentes seguidos de los `NaN` (las claves de índice van primero en `for…in`), y con esa forma todas las versiones de V8 devuelven la lista tal cual: la diferencia no llega al catálogo. Se lleva como dato a la pregunta 2.
- **Expresiones regulares**: `\s` de JS = el conjunto de `trim()` (`_ESPACIOS_JS`); `\d` y `[a-z]` con `/i` y `\b` son solo ASCII (en Python, `[a-z]` con `IGNORECASE` acepta `ſ` y `K`, y `\b` cuenta `é` como letra). `/\s*-\s*/` sin `g` reemplaza solo el primer guion.
- **`toUpperCase`**: se usa `str.upper()`. Difiere de Node 26 (Unicode 17) en 55 caracteres agregados a Unicode después de la 15 (la de Python 3.12). No se sabe qué versión usa Apps Script; no afecta a texto latino.
- **`length`/`slice`** en unidades UTF-16: `largo_js`/`cortar_js`.
- **Números**: `Number("0080")` → 80; una capacidad de más de 15 dígitos da un flotante, como en JS.
- **`ceros(n)`**: `new Array(n)` con `n` negativo o no entero lanza `RangeError`; aquí `ValueError`.
- **`sumar_bloques`** con un bloque no entero (`2.5`) en JS crea una propiedad en el arreglo que `JSON.stringify` no muestra; aquí se salta (mismo JSON).

### Preguntas para el equipo e Ignacio
1. (Paso 0, equipo + Ignacio, con V-01/V-02 y B-22) Si en la hoja HorariosYSalas una celda tiene formato de fecha (por ejemplo, un bloque «1-2» que la planilla convirtió en 1 de febrero), ¿la importación la pasa a texto, y con qué forma? ¿O deja fuera la celda y avisa? Hoy Apps Script la lee como un texto largo de fecha que depende de la zona horaria. Propuesta: la versión web recibe solo texto, números, verdadero/falso o celdas vacías. **Respondida (2026-12-10, HANDOFF V-03):** se salta la fila y se avisa [CONF Ignacio 2026-12-10]. Queda abierto (V-03) si «fila» es todo el bloque (todas las salas) o solo la clase de esa sala. **Respondida (2026-12-14, HANDOFF V-03):** regla mixta [CONF Ignacio 2026-12-14]: si el error está en el bloque horario, se salta la fila completa; si está en una sola celda, solo esa clase. En ambos casos se avisa. La aplica la importación (Sesión 13a). (El encargo del 2026-12-10 citaba «pregunta 3»: la de fechas es esta, la 1; la 3 de fechas es la de specs/catalogo-normalizacion.)
2. (Ignacio) Si la columna Bloque de una fila está mal escrita (`1 -2`, `1 a 2`) o el día está en mayúsculas (`LU 1 - 2`), **todas las clases de esa fila** quedan fuera del catálogo y de la simulación, sin ningún aviso. ¿Debe avisarse al importar? Dato: hay 12 palabras técnicas de JavaScript (por ejemplo «constructor» o «toString») que, escritas en la columna Bloque, no dejan la fila fuera sino que la meten con un bloque sin sentido. En una planilla real no debería pasar; si se decide avisar de los bloques mal escritos, el aviso cubriría también este caso. **Respondida (2026-12-10, HANDOFF V-03):** sí, se avisa: la app no ignora nada en silencio [CONF Ignacio 2026-12-10]. Hoy el motor (`catalogo/grilla.py`, R-CAT-01) las ignora sin aviso, lo que contradice la decisión. Se resuelve al portar la importación; el motor conserva el comportamiento antiguo por paridad.
3. (Ignacio) En la lista de salas réplica de la configuración (por defecto «IBC 2-B es réplica de IBC 2-C»), si una de las dos salas no aparece en la grilla, por ejemplo por un nombre mal escrito, el par se ignora sin aviso y las clases de la sala réplica se cuentan como clases distintas. ¿Debe avisarse? **Respondida por el principio general (2026-12-10, HANDOFF V-03):** «carga lo que puede y avisa de todo lo demás, sin ignorar nada en silencio» [CONF Ignacio 2026-12-10]. Ignacio no habló de este caso en particular: el aviso se deduce de la regla general. Va en la importación, no en el motor.
4. (Equipo) La grilla de runTestsPF «salas como en la planilla» (l. 5963) usa nombres y capacidades que parecen de salas reales. No se copió: la prueba usa nombres inventados con la misma forma (`capc:`, marca, nombre ausente) y se compara en vivo con Node. **Resuelta (2026-12-10, decisión del equipo):** se deja así, con la grilla inventada. En la revisión se aplicó lo mismo a los asertos de l. 6465 y 6467, que usan dos nombres de esa grilla: la prueba usa `ZZ 9-1` y `ORION`. En la segunda revisión se quitaron del SPEC y del motor las capacidades de esa grilla que quedaban como ejemplo.

## Criterios de aceptación
1. Dado `pfFixture_`, cuando se construye el catálogo con la configuración por defecto, entonces se cumplen los asertos de runTestsPF: `ICI4444-01` → `[34]`, 4 asignaturas, `ICI2222` con 2 paralelos, sin excluidas.
2. Dados los asertos de runTestsPF de grilla, salas, réplicas, filtros, `ids_bloques`, `leer_replicas` y ocupación (l. 5720-5728, 5826-5829, 5840-5845, 5885-5889, 5961, 6088-6090, 6100-6131, 6262, 6386-6402, 6465-6467), entonces se cumplen tal cual.
3. Dado el escenario B (`fixtures/escenario-b/horario.json` y `config.json` sobre la configuración por defecto), cuando se construye el catálogo, entonces su JSON es **idéntico, orden incluido**, al de `pfConstruirCatalogo_` en Node.
4. Caso límite: dadas grillas vacías, de una fila, con filas cortas o `None`, sala sin «Actividad», columnas «Curso» sueltas, bloques no reconocidos o del prototipo, días en minúsculas, réplicas, filtros y paralelos numéricos, entonces el resultado (o el error) es igual al de Node.
5. `barajar` con `mulberry32(s)` da la misma permutación que `pfBarajar_` con `pfRandom_(s)` para varias semillas y largos.
6. `motor/` sigue sin E/S y cada módulo, también los del subpaquete, tiene menos de 400 líneas. Ningún G-xx cambia.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest`: todo en verde, incluidas las Sesiones 3 y 4. Las comparaciones en vivo necesitan `node`.
- `node tools/paridad/run-tests-pf.js` sigue en 292 afirmaciones, 0 fallas. `legacy/` y `tools/paridad/esperados/` sin cambios.

## Entrega
- 2026-12-10, Sesión 5: `cd backend && .venv/Scripts/python -m pytest` dio **247 pruebas en verde**, ninguna omitida: 162 anteriores, 71 nuevas y 14 más de `test_motor_puro.py`, que ahora también revisa los 7 módulos nuevos. Se cumplen los criterios 1 a 6:
  - runTestsPF de grilla, catálogo, filtros, réplicas, salas, `ids_bloques`, `leer_replicas` y ocupación.
  - Escenario B: JSON idéntico a Node, orden incluido, con su config y sin config.
  - 31 grillas límite iguales a Node, incluidos el `TypeError` de `constructor-01` y los `NaN`.
  - `barajar` igual a `pfBarajar_` en 5 semillas × 7 largos; `ordenar_numeros` igual a V8 en 405 listas.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `legacy/` y `tools/paridad/esperados/` sin cambios.
- Cambios de apoyo: `legacy_js` (conftest) pasa el programa a Node por la entrada estándar, porque con `node -e` una grilla grande pasaba el límite de la línea de comandos de Windows. `fixtures/escenario-b/README.md` decía «12 clases» y su tabla suma 13: se corrigió el número.
- Diferencias pendientes con el código antiguo: el paralelo `__proto__` (no se reproduce, lanza `NotImplementedError`) y `toUpperCase` en 55 caracteres de Unicode 16-17 (ver arriba).
- Revisión: hecha el mismo día (ver abajo).

## Revisión (2026-12-10, segunda mirada)
Comparada contra `PF_Todo.gs` y Node 26, no contra este SPEC. Hallazgos:
- **H1 [corregido]** `clave_js` dejaba los `int` como `int`: `construir_catalogo(g, {asignaturasSemestre: [1234567]})` excluía `1234567-01`, que Node acepta; `ocupacion_desde_fotografia([["5", 5]])` lanzaba `TypeError` donde Node da `{"5": 2}`; `cambiar_ocupacion` también. Ahora la clave siempre es texto.
- **H2 [corregido]** `ids_bloques({"Ju 7 - 8": 1})` daba `{24: True}` y Node `{}`; con `5` o `True` lanzaba `TypeError` y Node da `{}`. `bloquesProtegidos` viene de la configuración del usuario.
- **H3 [corregido]** `tests/test_catalogo_salas.py` copiaba dos nombres de sala de runTestsPF (l. 6465 y 6467), nombres de la grilla que el equipo decidió no copiar (pregunta 4). Ahora son inventados. No bloqueante: no hay datos de personas y los nombres ya están en `legacy/`.
- Sin diferencias: claves del prototipo en bloque, día y paralelo; regex con NBSP, U+2003, U+FEFF, tabuladores, dígitos no ASCII y `A3x`/`A3 x`; avisos de `validar_columnas` letra por letra; `letra_columna` 0…18278; `leer_replicas`; `barajar` (5 semillas × largos 0, 1, 2, 3, 10, 50, misma lista devuelta); ocupación y `sumar_bloques`; constantes; escenario B completo. Única diferencia que queda, ya documentada: `ceros` lanza `ValueError` donde JS lanza `RangeError`.

## Segunda revisión (2026-12-10)
Independiente de la primera, contra `PF_Todo.gs` en Node 26.15.0 (V8 14.6.202.34). Hallazgos:
- **H4 [corregido]** `tests/apoyo.py › json_js` pasaba las claves con `str()` de Python: `{True: 1}` daba `{"True": 1}` y `{5.0: 1}` `{"5.0": 1}` (Node: `"true"`, `"5"`); y fundía en silencio dos claves que en JS son una (`{5: 1, "5": 2}` → `{"5": 2}`), justo el tipo de error de H1. Ahora usa `texto_js` y lanza `AssertionError` si chocan (`tests/test_apoyo.py`).
- **H5 [corregido]** `columnas_replica` (y por ella `construir_catalogo`) lanzaba `TypeError` si `salasReplica` no era un objeto: con `["1", "0"]` o `"10"` Node da `{replica: {3: 8, 8: 3}, …}` (recorre índices) y con `5` o `true`, `{replica: {}, real: {}}`. Ahora usa `objeto_js.pares_for_in` (11 casos comparados con Node).
- **H6 [documentación]** La convención de claves (texto salvo ids de bloque y columnas) no estaba escrita como regla para quien porte después; tampoco la versión de V8, el alcance exacto del `NotImplementedError` de `__proto__` ni el objeto con `length` en los filtros. Las preguntas 1–3 usaban términos del código. Corregido arriba y en `backend/CLAUDE.md`.
- **H7 [corregido]** Resto de H3: el SPEC y el docstring de `salas` citaban las capacidades de la grilla de l. 5963; el SPEC y PROGRESO, los dos nombres. Ahora son inventados o no se nombran.
- Sin diferencias: H1 en todos sus usos (catálogo del escenario B con 3 mapas de réplicas, entradas `replica` true y false; ocupación con `5`, `"5"`, `"05"`, `5.0`, `-1`, `4294967295`, `"1e3"`, `0`, `-0`, `constructor`, `__proto__`); H2 con emoji, sustituto suelto, tupla, `None`, `0`, `""`, `True`, lista mixta; `PROTOTIPO` = las 12 claves de `Object.prototype` y su `String()`; `ESPACIO_JS` = `/\s/` en todo U+0000…U+10FFFF; `cortar_js` = `slice` en 936 casos; `__proto__` en 8 caminos. Revertir H1 hace fallar 5 pruebas y revertir H2, 3. Grilla de 35 × 60 salas llenas: ~20 ms, igual a Node.

## Tercera revisión (2026-12-10)
Independiente de las dos anteriores, contra `PF_Todo.gs` en Node 26.15.0 (V8 14.6.202.34) y Python 3.12.10, en Windows. No hay Node 22 en la máquina: H8 se tomó de la evidencia de Linux (Node 22.23, Python 3.13) y se reprodujo con una simulación del TimSort de V8 12, que da exactamente los dos resultados de Node 22. Hallazgos:
- **H8 [decisión del equipo, PROP]** `ordenar_numeros` con `NaN` depende de la versión de V8: `[1, 8, NaN, 1]` → Node 22 `[1, 8, NaN, 1]`, Node 26 y Python `[1, 1, 8, NaN]`; `[NaN, 1, 6, NaN, 4, 1, NaN]` → Node 22 `[NaN, 1, 1, 6, NaN, 4, NaN]`, Node 26 y Python `[NaN, 1, 1, 4, 6, NaN, NaN]`. Decidido en «Diferencias JS/Python» (opciones a + b + c). La prueba en vivo ahora usa 405 listas sin `NaN`; 11 casos con `NaN` quedan fijados en V8 14.6; 200 listas con la forma del catálogo dan lo mismo en Node 26, en Python y en la simulación de V8 12.
- **H9 [corregido]** `objeto_js.ordenar_claves` (y `pares_for_in`) no veía como clave de índice un `float`: `{"b": 1, 5.0: 2, -0.0: 3}` daba `["b", "5", "0"]` y Node `["0", "5", "b"]`; con `5` y `"5"` juntos lanzaba `TypeError` al ordenar. Solo con claves `float` puestas desde Python (el JSON siempre trae texto). Prueba: `test_orden_de_claves_float_como_node`.
- **H10 [corregido]** `cambiar_ocupacion` con un dict de ocupación con claves `int`: `({5: 1, "x": 2}, [5, "x"], 1)` lanzaba `TypeError`, donde Node da `{"5": 2, "x": 3}`; con `({5: 1}, ["6"], 1)` dejaba `{5: 1, "6": 1}` y una consulta posterior por `"5"` fallaba sin aviso. Ahora pasa las claves a texto y lanza `ValueError` si dos chocan. Pruebas en `test_catalogo_ocupacion.py`.
- **H11 [documentación]** Contrato para la Sesión 6: `Ocupacion` era `dict[Any, Any]` y no decía qué es una fotografía; los campos de `Catalogo` no decían qué guardan. Documentados en el código. La convención de claves tiene ejemplo en `backend/CLAUDE.md` y sus fronteras, arriba.
- Sin diferencias: `pares_for_in` igual a `for…in` de Node en 15 casos (lista con `null`, texto con emoji, claves numéricas y de texto mezcladas, `null`, `undefined`, `5`, `0`, `NaN`, `true`, `false`, `""`, `__proto__` y `constructor` desde `JSON.parse`); los arreglos con huecos o con propiedades extra no se pueden representar en JSON ni en Python. `columnas_replica` lo usa como el original (una pasada, gana el último par). Revertir H4 hace fallar solo las 2 pruebas de `test_apoyo.py` (ninguna otra dependía del comparador); revertir H5, 7. H7: no queda en la rama ningún nombre ni capacidad de las grillas de l. 5963-5965 y 6465-6467, tampoco en los mensajes de commit (solo citan números de línea). `docs/HANDOFF.md` (anterior a la rama) usa «IBC 2-1» y «capac: 80» como ejemplo de formato.
- Otras pruebas en vivo que podrían depender de la versión de Node: `test_prototipo_igual_a_node` compara el orden de `Object.getOwnPropertyNames(Object.prototype)` (estable desde hace años, pero es de V8). No hay pruebas en vivo con `toUpperCase`, `Intl` ni `toLocaleString`. Corridas solo con Node 26.15.0.
