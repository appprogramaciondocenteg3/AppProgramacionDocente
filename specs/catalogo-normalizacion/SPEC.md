# SPEC — catalogo-normalizacion: paralelos, asignaturas y cursos de servicio

## Encargo
- Funcionalidad y responsable: normalización de identificadores del catálogo (`backend/motor/catalogo.py`). Sesión 4, equipo con Claude Code.
- Tarjeta del tablero: Sesión 4 — catálogo: normalización de paralelos y cursos.
- Usuario, situación concreta y decisión que necesita tomar: ninguna directa. Toda lectura del horario (celdas de sala) y de PREDICCION (siglas de matrícula) pasa por estas funciones antes de cruzar alumnos con paralelos. Si la normalización cambia, cambia quién queda en qué asignatura.
- Estado: entregado (Sesión 4, 2026-12-09). No requiere revisión de Ignacio para esta entrega: reproduce el comportamiento observado. La corrección de las rarezas B-01…B-03 sí es decisión de Ignacio (V-09) y no se toca. Desde el 2026-12-10, V-09 está parcial: Ignacio pide otro comportamiento para B-01 y B-03 (ver «Decisión de Ignacio del 2026-12-10»). Esta entrega no cambia.
- Fecha y resultado de la revisión: 2026-12-09, segunda mirada sobre el diff, el original y G-03. El código no cambia. Se corrigieron dos afirmaciones de este SPEC: el `TypeError` con fechas es una diferencia con el original, y `corregirSiglasConGuion` corrige B-01 solo en parte. Quedan preguntas nuevas para Ignacio.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs` sin cambios, rarezas incluidas. No se propone ningún cambio de reglas.

Ejemplo observado (G-03, `tools/paridad/esperados/G-03.json`):

| Celda | Paralelo | Asignatura |
|---|---|---|
| `ICI1241-1` | `ICI1241-01` | `ICI1241` |
| `ICI124101` | `ICI1241-01` | `ICI1241` |
| `FIN100-14-6` | `FIN100-14-06` | `FIN100-14` |
| `MAT1002-X` | `MAT1002-0X` (B-03) | `MAT1002` |
| `IER010-100` | `IER010-100` | `IER010-` (B-02) |
| `ABC12`, `CLAVE PROTEGIDA` | se ignoran | — |

Sigla de PREDICCION `FIN100-14` con el catálogo `{FIN100-14}`: sin corregir da `FIN100` (B-01, los alumnos pierden la asignatura); corrigiendo da `FIN100-14`.

Fuera de esta entrega:
- `pfNormalizarDia_` (l. 163): no la usa el núcleo ni la prueba runTestsPF directamente. La usa la construcción del catálogo (l. 292); se porta con `pfConstruirCatalogo_`.
- `pfBarajar_` (se decide si va a `azar.py` al portar la fotografía), `pfConstruirCatalogo_` y el resto del catálogo, la importación (V-01…V-03), la API y el frontend.
- La parte `fmt` de G-03, ya cubierta en la Sesión 3 (`specs/motor-base/`).

## Datos e interfaces
Lógica pura en `backend/motor/catalogo.py`, sin E/S. Las pruebas leen los JSON; el motor no.

| Función Python | Entrada → salida |
|---|---|
| `texto(v) -> str` | celda (`str`, número, `bool`, `None`) → texto recortado como `String(v).trim()`; `None` → `""` |
| `normalizar_paralelo(materia) -> str \| None` | celda de sala → id de paralelo `SIGLA-NN`, o `None` si no parece paralelo |
| `curso_desde_paralelo(id_paralelo) -> str` | id de paralelo → asignatura (sin los 3 últimos caracteres); vacío o `None` → `""` |
| `es_externo(id_paralelo) -> bool` | id → `True` si termina en `-XX` (mayúsculas o minúsculas) |
| `normalizar_curso(materia, asignaturas, corregir=False) -> str` | sigla de PREDICCION, catálogo de asignaturas (`{sigla: True}`) y `corregirSiglasConGuion` → sigla del catálogo |

Se añade a `motor/formato.py` `recortar_js(s) -> str`, el `String.prototype.trim()` de JS.

Ejemplo (datos inventados): `normalizar_paralelo(" ICI1241-1 ")` da `"ICI1241-01"`; `curso_desde_paralelo("ICI1241-01")` da `"ICI1241"`; `normalizar_curso("ICI124101", {"ICI1241": True})` da `"ICI1241"`.

## Funciones antiguas que cubre

| Función | Origen | Destino | HANDOFF | Fila de INVENTARIO | Por qué entra |
|---|---|---|---|---|---|
| `pfNormalizarParalelo_` | PF_Todo.gs:169 | `motor/catalogo.py › normalizar_paralelo` | §4.1 R-NOR-01, §10 B-02/B-03 | línea 47 | núcleo, G-03 |
| `pfCursoDesdeParalelo_` | PF_Todo.gs:184 | `motor/catalogo.py › curso_desde_paralelo` | §4.1 R-NOR-03, §10 B-02 | línea 48 | núcleo, G-03 |
| `pfNormalizarCurso_` | PF_Todo.gs:202 | `motor/catalogo.py › normalizar_curso` | §4.1 R-NOR-02, §10 B-01 | línea 50 | núcleo, G-03 |
| `pfTexto_` | PF_Todo.gs:139 | `motor/catalogo.py › texto` | §4.1 | línea 43 | la usan las tres del núcleo |
| `pfEsExterno_` | PF_Todo.gs:193 | `motor/catalogo.py › es_externo` | §10 B-03 | línea 49 | runTestsPF la prueba (l. 5796-5799) |
| `pfNormalizarDia_` | PF_Todo.gs:163 | — (pendiente) | §4.1 | línea 46 | **fuera**: ver arriba |

`catalogo.py` queda en unas 150 líneas. El resto del catálogo cabe en el mismo módulo; si al portar `pfConstruirCatalogo_` pasa de 400 líneas, se divide en un subpaquete `motor/catalogo/` (normalización / construcción).

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado en el código antiguo · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio.

### Reglas portadas (obligatorias mientras no se decida V-09)
- **R-NOR-01** [OBS] Paralelo (`normalizar_paralelo`): se ignoran (dan `None`) las celdas vacías, las de ≤ 6 caracteres y `CLAVE PROTEGIDA`. Sin guion, se separan los 2 últimos caracteres. Con guion, el **último** separa el número; un número de 1 carácter se completa con 0. Detalles del código que el HANDOFF no menciona [OBS]:
  - El número y la sigla se recortan (`ICI1241- 5` → `ICI1241-05`).
  - Sin número tras el guion, devuelve solo la sigla (`ICI1241-` → `ICI1241`, sin guion).
  - Sin sigla antes del guion, devuelve la celda tal cual (`-123456` → `-123456`).
  - Un número de 3 o más caracteres se deja igual (`IER010-100`, B-02).
- **R-NOR-02** [OBS] Sigla de PREDICCION (`normalizar_curso`), con `corregirSiglasConGuion = false`: con guion, lo anterior al **primer** guion; si no, ≤ 7 caracteres queda igual; si no, y termina en 2 dígitos ASCII, se quitan. Con `true`, una sigla que ya está en el conjunto recibido se respeta tal cual. Ese conjunto es el catálogo o la lista del semestre, según quién llame (ver `corregirSiglasConGuion`).
- **R-NOR-03** [OBS] Asignatura de un paralelo (`curso_desde_paralelo`): el id sin sus 3 últimos caracteres.
- [OBS] Curso de servicio (`es_externo`): id que termina en `-XX`, sin distinguir mayúsculas (`-xx` también).

### Rarezas que se reproducen (HANDOFF §10) → V-09, parcial (2026-12-10)
- **B-01** [OBS] `FIN100-14` en PREDICCION se corta a `FIN100`. Si `FIN100` no está en el catálogo, esos alumnos pierden la asignatura. Si está, quedan asignados a `FIN100` sin aviso (ver «Preguntas para Ignacio»).
- **B-02** [OBS] `IER010-100` da la asignatura `IER010-`.
- **B-03** [OBS] `MAT1002-X` se normaliza a `MAT1002-0X` y no es de servicio (solo `-XX` lo es).

### Decisión de Ignacio del 2026-12-10 (V-09, parcial)
- [CONF Ignacio 2026-12-10] **B-01:** en `FIN100-14`, el número tras el guion es parte del nombre del ramo, no el paralelo: la asignatura es `FIN100-14`.
- [CONF Ignacio 2026-12-10] **B-03:** `MAT1002-X` se lee como paralelo 1.
- **B-02** (`IER010-100`): sin respuesta, sigue abierta.
- **Choque con el código ya portado (no se resuelve aquí):** la Sesión 4 portó B-01…B-03 tal cual, con paridad en G-03, y `corregirSiglasConGuion = true` corrige B-01 solo en parte (tabla de «Preguntas para Ignacio»). La decisión pide otro comportamiento. El código, sus pruebas y `tools/paridad/esperados/G-03.json` **no cambian**: G-03 sigue siendo la referencia del comportamiento antiguo.
- **Sesión futura «normalización corregida»** (con su propio SPEC): implementar B-01 y B-03 como pide Ignacio y B-02 cuando responda.
  - Pregunta para el equipo: ¿se conserva el modo antiguo (por ejemplo, una opción de configuración) para que las pruebas de paridad G-03 y runTestsPF sigan pasando, o se separan las pruebas de paridad de las del comportamiento nuevo?

### Decisión de Ignacio del 2026-12-14 (V-09, resuelta en lo de Ignacio)
- [CONF Ignacio 2026-12-14] **B-02:** `IER010-100` se lee como asignatura `IER010`, paralelo 100.
- [CONF Ignacio 2026-12-14] **B-03:** `MAT1002-X` se lee como paralelo 01 y **conserva la marca «de servicio»**.
- [CONF Ignacio 2026-12-14] **B-01:** `FIN100-14` es la única asignatura de ese tipo en la carrera. El formato correcto del paralelo es `FIN100-14-01` (asignatura `FIN100-14`, paralelo 01). `FIN100-1401` es un error de datos: se trata con la regla de V-03 (se salta esa clase y se avisa).
- Ya no falta nada de Ignacio: la sesión «Normalización corregida» es la **Sesión RC1** de la HOJA-DE-RUTA. **Hecha el 2026-12-14** como modo `"v09"` (specs/normalizacion-corregida). La pregunta del equipo de arriba quedó **respondida (2026-12-14, decisión del equipo):** el modo antiguo se conserva solo para las pruebas de paridad y para comparar con la app antigua; sigue por defecto en el motor y la importación (13a) pide `"v09"`.
- **Resueltos en specs/normalizacion-corregida (Sesión RC1)** [PROP]: (1) una lista `siglas_con_guion`, hoy `("FIN100-14",)`; (2) fuera de esa lista, el último guion separa el paralelo, tenga los dígitos que tenga; (3) el id pasa a `MAT1002-01` y la marca de servicio viaja aparte (`servicio=True`, conjunto que recibe `es_externo`). Puntos que el SPEC de RC1 debía definir [PROP], porque la respuesta no los detalla: cómo sabe el motor que `FIN100-14` es una asignatura con guion (por ejemplo, una lista configurable de siglas con guion, hoy con ese único elemento); cómo se distingue un paralelo de 3 dígitos (`IER010-100`) de una sigla con guion; y cómo se guarda la marca de servicio de `MAT1002-01` si el id ya no termina en `-XX`. El código, sus pruebas y G-03 no cambian hasta entonces.
  - Pregunta para Ignacio: ¿«paralelo 1» significa `MAT1002-01`? Y entonces, ¿qué pasa con «`-XX` = de servicio» (`es_externo`, `pfEsExterno_`)? ¿`-X` es otra cosa que `-XX`? **Respondida (2026-12-14):** paralelo 01 y conserva la marca de servicio [CONF Ignacio 2026-12-14]; `-XX` sigue siendo de servicio. Las dudas que quedan (minúsculas, mezcla de `-X` y `-01`) están en specs/normalizacion-corregida, I1 a I5.
  - [OBS] Para el diseño: `pfEsExterno_` y los choques principales (R-MET-05) dependen de `-XX`; cambiar `-X` puede cambiar qué es de servicio.

### `corregirSiglasConGuion` (HANDOFF §7.4)
- [OBS] Solo lo leen las dos llamadas a `pfNormalizarCurso_`, la huella de vigencia (l. 2473) y la configuración que se envía a la app (l. 5210). La llamada de `pfCursosPorAlumno_` (l. 365) compara con el **catálogo**. La de `pfDemandaSinParalelo_` (l. 3098) compara con la **lista del semestre**.
- [OBS] Con `true` rescata `FIN100-14` (B-01), pero solo si la sigla completa está en el conjunto con que se compara.
- [PROP] Se porta como en el original: la función recibe el booleano `corregir` (quien llama pasa `config["corregirSiglasConGuion"]`), no la configuración entera. Su valor por defecto es `False`, que reproduce B-01 y es el vigente (`config_por_defecto()`).

### Diferencias JS/Python resueltas en la traducción [OBS]
- `trim()` de JS recorta un conjunto fijo de espacios (incluido `﻿`, excluidos `\x1c`–`\x1f` y `\x85`); `str.strip()` de Python no es igual. Se usa `recortar_js`.
- `String(v)`: los números se escriben como JS (`1234567` → `"1234567"`, no `"1234567.0"`), con `texto_js` de la Sesión 3.
- `length` y `slice` cuentan unidades UTF-16: un carácter fuera del plano básico (emoji) cuenta 2. Se reproduce, aunque parta un par sustituto.
- `\d` y `$` de las expresiones: solo dígitos ASCII y final exacto del texto.
- `setAsignaturas[raw]` en JS también encuentra claves del prototipo (`constructor`, `toString`…). No cambia ningún resultado: esas siglas igual se devuelven tal cual por las reglas siguientes. Comprobado en vivo con Node.

### Decisiones del equipo [PROP]
- Un tipo de celda no previsto (`datetime`, `time`, `Decimal`, lista) lanza `TypeError`, como en `formato.py`, en vez de convertirse en un texto raro.
  - [OBS] **Esto es una diferencia con el original.** El código antiguo lee las hojas con `getValues()` (nunca `getDisplayValues`), que entrega `Date` para las celdas de fecha u hora, además de `number`, `boolean` y `""`. `pfTexto_` hace `String(fecha)`, que en la zona horaria de Chile contiene un guion (`"Thu Mar 12 2026 00:00:00 GMT-0300 (hora de verano de Chile)"`). Por eso `pfNormalizarParalelo_` **no** da `null`: devuelve ese texto como paralelo y su asignatura es el texto sin los 3 últimos caracteres. En UTC no hay guion, pero también sale un paralelo basura (`…coordinad-o`). El resultado depende de la zona horaria del script. En `pfConstruirCatalogo_`, esa celda queda excluida con motivo `asignatura` si existe la lista del semestre (R-CAT-02); si no existe, entra al catálogo. Comprobado en Node.
  - [OBS] Con números, booleanos, `""` y `None`, `texto` y las funciones portadas dan lo mismo que JS (`1241101` → `12411-01`; `1241.5`, `1e21`, `true` → `None`).
  - [OBS] Hoy el `TypeError` es inofensivo: fuera de `tests/`, nadie importa `motor/catalogo.py`. Cuando exista el importador, una sola celda con fecha haría fallar la importación entera, donde el código antiguo la aceptaba o la excluía con aviso.
  - [PROP] Al portar la importación (V-01…V-03, HANDOFF §10 B-22) hay que decidir una de tres opciones: (a) convertir en el lector (fecha → texto, o excluir la celda con aviso); (b) reproducir `String(fecha)` de JS, que depende de la zona horaria; (c) mantener el error como bloqueo de importación. No se resuelve aquí.
- `asignaturas` es un `Mapping[str, bool]` (como `setAsignaturas` del original, que siempre guarda `true`) o `None`.

### Preguntas para Ignacio
V-09 (corregir B-01…B-03) ya está registrada en HANDOFF §13 y no se resuelve aquí. Datos para esa conversación:

- [OBS] B-02 y B-03 no dependen de ninguna opción: `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_` y `pfEsExterno_` reciben un solo argumento, sin `cfg`.
- [OBS] Con `corregirSiglasConGuion = true`, B-01 se corrige **solo en parte**. Comprobado en Node con `pfNormalizarCurso_` y `pfCursosPorAlumno_`:

  | Sigla | Catálogo | Sin corregir | Corrigiendo |
  |---|---|---|---|
  | `FIN100-14` | `{FIN100-14}` | `FIN100` | `FIN100-14` |
  | `FIN100-14` | `{FIN100}` | `FIN100` | `FIN100`: el alumno queda en **otra** asignatura, sin aviso |
  | `FIN100-1401` | `{FIN100-14}` | `FIN100` | `FIN100`: se pierde (`ICI124101`, sin guion, sí se rescata) |
  | `FIN100-14-01` | `{FIN100-14}` | `FIN100` | `FIN100`: se pierde |
  | `FIN100 -14` | `{FIN100-14}` | `FIN100` | `FIN100`: se pierde |

- [OBS] B-02 también afecta a la matrícula: el catálogo guarda `IER010-`, así que la sigla `IER010` de PREDICCION queda sin asignatura, con la opción o sin ella.
- Diferencia con el HANDOFF (no se edita aquí): §10 B-01 dice que `FIN100` «no existe en el catálogo». Si existe, el alumno queda asignado a `FIN100` sin aviso, y el HANDOFF no menciona ese caso. §13 V-09 trata las tres rarezas como equivalentes: no dice que B-01 ya tiene una opción que lo corrige en parte ni que B-02 y B-03 no tienen ninguna.

Preguntas nuevas:
1. ¿`FIN100` y `FIN100-14` pueden ser asignaturas distintas? (Hoy un alumno de `FIN100-14` puede quedar en `FIN100`.) **Respondida en parte (2026-12-10, V-09):** `FIN100-14` es el nombre del ramo [CONF Ignacio 2026-12-10]. No se dijo si además existe una `FIN100` aparte; sigue abierta esa parte. **Respondida (2026-12-14):** `FIN100-14` es la única asignatura de ese tipo en la carrera [CONF Ignacio 2026-12-14].
2. ¿PREDICCION trae siglas con guion más número de paralelo, como `FIN100-1401`? **Respondida (2026-12-14):** `FIN100-1401` es un error de datos; el formato correcto es `FIN100-14-01`. Se salta esa clase y se avisa, como en V-03 [CONF Ignacio 2026-12-14].
3. ¿Alguna celda de la grilla real queda guardada como fecha, por ejemplo los bloques `1-2` de la columna C, que Sheets suele convertir? Va con V-01 y B-22. Afecta a `pfConstruirCatalogo_`: la fila se ignoraría sin aviso. **Respondida (2026-12-10, V-03):** una celda que Sheets convirtió en fecha → se salta la fila y se avisa [CONF Ignacio 2026-12-10]. En la copia 2027-1 la columna Bloque no tiene fechas [OBS-P]. Efecto: de las tres opciones del [PROP] de fechas (arriba), la decisión coincide con (a) «excluir con aviso», aplicada en el lector. El [PROP] del equipo (el motor lanza `TypeError`) no se cambia aquí: se decide al portar la importación. Queda la duda de qué es «fila» en HorariosYSalas (todo el bloque o solo la clase): HANDOFF V-03. **Respondida (2026-12-14):** regla mixta [CONF Ignacio 2026-12-14]: error en el bloque horario, la fila completa; error en una celda, solo esa clase.

## Criterios de aceptación
1. Dadas las celdas de G-03, cuando se normalizan, entonces el paralelo y la asignatura son exactamente los de `G-03.json › resultado.paralelos` (`null` → `None`).
2. Dada la sigla `FIN100-14` y el catálogo `{FIN100-14}`, cuando se normaliza sin corregir y corrigiendo, entonces da `FIN100` y `FIN100-14` (`G-03.json › resultado.token`).
3. Dados los asertos de `runTestsPF` (l. 5701-5708 y 5796-5799), entonces se cumplen tal cual: `ICI1241-1` → `ICI1241-01`; `FIN100-14-6` → `FIN100-14-06`; curso de `FIN100-14-06` → `FIN100-14`; `CLAVE PROTEGIDA` → `None`; `FIN100-14` sin corregir → `FIN100`, corrigiendo → `FIN100-14`; `MAT1002-XX` → `MAT1002-XX`, curso `MAT1002`, externo; `ICI1241-01` no externo.
4. Caso límite: dadas celdas con espacios Unicode, números, `None`, `bool`, varios guiones, guion sin número o sin sigla, dígitos no ASCII, emoji, `-xx` en minúsculas y claves del prototipo, cuando se normalizan con las cinco funciones, entonces el resultado es igual al de `PF_Todo.gs` ejecutado en Node con la misma entrada.
5. Dado un tipo no previsto (lista), `texto` lanza `TypeError`. [OBS] `datetime`, `time` y `Decimal` también lo lanzan (comprobado a mano en la revisión, sin prueba automática). Es una diferencia conocida con el original (ver «Decisiones del equipo»).
6. `motor/` sigue sin E/S (prueba `test_motor_puro.py`).

## Verificación de punta a punta
- `cd backend && pytest`: pasan G-03 (paralelos y token), los asertos de runTestsPF y las comparaciones en vivo con Node (`legacy_js`). Sin `node`, fallan; `PARIDAD_SIN_NODE=1` las omite a propósito.
- `node tools/paridad/run-tests-pf.js` sigue en «TODO OK» (legacy no cambia).

## Entrega
- 2026-12-09, Sesión 4: `cd backend && .venv/Scripts/python -m pytest` dio 162 pruebas en verde, ninguna omitida (70 nuevas). Se cumplen los criterios 1 a 6: G-03 `paralelos` y `token`, runTestsPF, 63 casos límite iguales a Node en las cinco funciones, `TypeError` con tipos no previstos y motor sin E/S. `recortar_js` coincide con `trim()` en los 65 536 caracteres del plano básico. `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas.
- Diferencias pendientes con el código antiguo: ninguna.
- Revisión (2026-12-09): segunda mirada hecha. Sin cambios de código. Se confirmó que el diff no toca `backend/app/` ni `frontend/` y que `GET /salud` responde 200. `pytest`: 162 en verde. `run-tests-pf.js`: 292 afirmaciones, 0 fallas. Se corrigió este SPEC: diferencia con fechas, alcance de `corregirSiglasConGuion` y preguntas nuevas.
