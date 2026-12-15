# SPEC — normalizacion-corregida: B-01, B-02 y B-03 como pide Ignacio (modo `"v09"`)

## Encargo
- Funcionalidad y responsable: lectura corregida de paralelos y siglas, como modo aparte de `backend/motor/catalogo/normalizacion.py`. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **RC1 · Normalización corregida**, regla confirmada (V-09). No es una sesión de paridad.
- Tarjeta del tablero: RC1 — Normalización corregida.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación importa la planilla (13a). Con la lectura antigua, los alumnos de `FIN100-14` pierden la asignatura (B-01), el paralelo `IER010-100` queda en una asignatura `IER010-` que no existe (B-02) y `MAT1002-X` deja de contar como curso de servicio (B-03). Con la lectura corregida, cada clase queda en su asignatura y la que viene mal escrita (`FIN100-1401`) se informa en lugar de cargarse en otra asignatura sin aviso.
- Estado: acordada en lo que confirmó Ignacio (2026-12-10 y 2026-12-14); lo marcado [PROP] es propuesta del equipo y las preguntas del final siguen abiertas.
- Fecha y resultado de la revisión: 2026-12-14, Sesión RC1. Revisión independiente el 2026-12-14 (rama revision-sesion-rc1): sin fallas de paridad ni de reglas confirmadas; hallazgos H1 a H7 en «Revisión», al final.

## Comportamiento actual y cambio solicitado

**Se conserva** (modo `"antiguo"`, por defecto): `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_`, `pfEsExterno_` y `pfNormalizarCurso_` de `legacy/apps-script-2026-12-07/PF_Todo.gs` (l. 169-215), rarezas incluidas, tal como los portó la Sesión 4 (specs/catalogo-normalizacion). G-03, runTestsPF y sus pruebas no cambian (ARQUITECTURA A10).

**Cambia** (modo `"v09"`, nuevo): lo que Ignacio confirmó en V-09 (HANDOFF §10 y §13):
- [CONF Ignacio 2026-12-10 y 2026-12-14] **B-01:** `FIN100-14` es una asignatura (el número tras el guion es parte del nombre del ramo) y es la única de ese tipo en la carrera. Su paralelo se escribe `FIN100-14-01`. `FIN100-1401` es un error de datos: se salta esa clase y se avisa (V-03).
- [CONF Ignacio 2026-12-14] **B-02:** `IER010-100` es la asignatura `IER010`, paralelo 100.
- [CONF Ignacio 2026-12-10 y 2026-12-14] **B-03:** `MAT1002-X` es el paralelo 01 y conserva la marca «de servicio».

**Decisión del equipo (2026-12-14, no de Ignacio):** la app usa el modo corregido; el modo antiguo se conserva solo para las pruebas de paridad y para comparar con la app antigua. En el motor el modo antiguo sigue por defecto y la importación (13a) pide `"v09"` de forma explícita. Anotada en HANDOFF §13 (V-09).

**Fuera de esta entrega:**
- Propagar el modo al resto del motor: `construir_catalogo` y 39 llamados a estas cuatro funciones en `catalogo/construccion.py`, `fotografia/`, `diagnosticos/`, `movimientos/`, `resumen/`, `exportar/`, `cambios/` y `recursos.py` siguen en modo antiguo (cuenta de la revisión, H1). La ficha de la RC1 solo toca `normalizacion.py`. Ver la pregunta E1. **Hecho en la Sesión RC1b (2026-12-14)**: specs/modo-corregido-motor.
- Dónde se edita la lista de siglas con guion: en la configuración del escenario, Sesión 13b (pregunta E2, respondida el 2026-12-15).
- El aviso al usuario con hoja y celda: lo arma la importación (13a) con la excepción que lanza el motor.

## Datos e interfaces

Lógica pura en `backend/motor/catalogo/normalizacion.py`, sin E/S. Todo lo nuevo se reexporta en `motor.catalogo`.

| Nombre | Entrada → salida |
|---|---|
| `MODOS_NORMALIZACION` | `("antiguo", "v09")`. Otro valor → `ValueError`, como `MODOS_FUERA` (`diagnosticos/fuera.py`) |
| `SIGLAS_CON_GUION` | `("FIN100-14",)`: asignaturas cuyo nombre lleva guion. Valor por defecto del parámetro `siglas_con_guion` |
| `ParaleloInvalido(ValueError)` | error de datos; atributos `texto` (la celda recortada) y `motivo` (frase para el aviso) |
| `LecturaParalelo` | `dataclass` inmutable: `id`, `asignatura`, `numero`, `servicio` |
| `leer_paralelo(materia, siglas_con_guion=SIGLAS_CON_GUION) -> LecturaParalelo \| None` | celda de sala → lectura completa en modo `"v09"`; `None` si la celda se ignora; `ParaleloInvalido` si es un error de datos |
| `normalizar_paralelo(materia, modo="antiguo", siglas_con_guion=…)` | como antes; con `"v09"`, el `id` de `leer_paralelo` |
| `curso_desde_paralelo(id, modo="antiguo")` | como antes; con `"v09"`, lo anterior al **último** guion |
| `es_externo(id, modo="antiguo", servicio=())` | como antes; con `"v09"`, también es de servicio un id que está en `servicio` |
| `normalizar_curso(materia, asignaturas, corregir=False, modo="antiguo", siglas_con_guion=…)` | como antes; con `"v09"`, B-01 corregido y `ParaleloInvalido` para `FIN100-1401` |

Las firmas posicionales existentes no cambian: quien llama hoy sin `modo` obtiene exactamente lo mismo.

Quién produce y quién consume: la importación (13a) llama `leer_paralelo` por cada celda «Curso»; con `ParaleloInvalido` salta esa clase y agrega un aviso con hoja, celda y `motivo`; con `servicio=True` agrega el `id` al conjunto de paralelos de servicio que luego recibe `es_externo(…, modo="v09", servicio=…)`.

Ejemplo (datos inventados): `leer_paralelo("MAT1002-X")` → `LecturaParalelo(id="MAT1002-01", asignatura="MAT1002", numero="01", servicio=True)`; `es_externo("MAT1002-01", "v09", {"MAT1002-01"})` → `True`; `leer_paralelo("FIN100-1401")` → `ParaleloInvalido`.

## Funciones antiguas que cubre

No porta funciones nuevas: agrega un modo a cuatro que ya tienen paridad. Sus estados en el INVENTARIO no cambian («con paridad»); se anota el modo `"v09"`.

| Función | Origen | Destino | HANDOFF | Fila de INVENTARIO |
|---|---|---|---|---|
| `pfNormalizarParalelo_` | PF_Todo.gs:169 | `normalizar_paralelo`, `leer_paralelo` | R-NOR-01, B-01…B-03 | `pfNormalizarParalelo_` |
| `pfCursoDesdeParalelo_` | PF_Todo.gs:184 | `curso_desde_paralelo` | R-NOR-03, B-02 | `pfCursoDesdeParalelo_` |
| `pfEsExterno_` | PF_Todo.gs:193 | `es_externo` | B-03 | `pfEsExterno_` |
| `pfNormalizarCurso_` | PF_Todo.gs:202 | `normalizar_curso` | R-NOR-02, B-01 | `pfNormalizarCurso_` |

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio · [EQUIPO] decisión del equipo.

### Los tres puntos [PROP] de specs/catalogo-normalizacion (decisión del 2026-12-14)

1. **Cómo sabe el motor que `FIN100-14` es una asignatura con guion.** [PROP] Por una lista explícita, `siglas_con_guion`, cuyo valor por defecto tiene un solo elemento: `("FIN100-14",)`, porque es la única asignatura de ese tipo [CONF Ignacio 2026-12-14]. Una regla general («si tras el guion hay 2 dígitos, es parte del nombre») chocaría con los paralelos `ABC123-14` de toda la vida. La lista es un parámetro y no entra en `config_por_defecto()` en esta sesión (pregunta E2). Cada sigla de la lista debe tener un guion con algo a cada lado; si no, `ValueError`.
2. **Cómo se distingue un paralelo de 3 dígitos (`IER010-100`) de una sigla con guion.** [PROP] Por la misma lista: fuera de ella, el **último** guion siempre separa el paralelo, tenga los caracteres que tenga, y la asignatura es todo lo anterior a ese guion. Ya no se «quitan los 3 últimos caracteres» (R-NOR-03 antiguo). Para los ids normales (`SIGLA-NN`) las dos reglas dan lo mismo; difieren cuando el número tiene 3 o más caracteres (B-02) o 1 (no ocurre: se completa con 0).
3. **Cómo se guarda la marca de servicio de `MAT1002-01`.** [PROP] El id pasa a ser `MAT1002-01` (paralelo 01, [CONF]) y la marca viaja aparte: `leer_paralelo` devuelve `servicio=True` y quien arma el catálogo guarda ese id en un conjunto `servicio`. `es_externo(id, "v09", servicio)` es verdadero si el id termina en `-XX` (como en el modo antiguo) o si está en ese conjunto. No se inventa un id nuevo (por ejemplo `MAT1002-01X`) porque Ignacio dijo «paralelo 01».

### Reglas del modo `"v09"` (`leer_paralelo`)
Sobre la celda recortada (`texto`), en este orden:
1. Vacía, de ≤ 6 unidades UTF-16 o `CLAVE PROTEGIDA` → `None` (celda ignorada), como el antiguo [OBS].
2. Sin guion: los 2 últimos caracteres son el número, como el antiguo (`ICI124101` → `ICI1241-01`). `servicio` si el número es `XX` (mayúsculas o minúsculas).
3. Con guion: `curso` = lo anterior al último guion, `p` = lo posterior, ambos recortados (como el antiguo).
4. **Error de datos (B-01)** [CONF para `FIN100-1401`; PROP la regla]: para cada sigla de la lista, con `base` = lo anterior a su último guion (`FIN100`) y `sufijo` = lo posterior (`14`): si `curso == base` y `p` empieza por `sufijo` → `ParaleloInvalido`. Cubre `FIN100-1401` (paralelo pegado al nombre), `FIN100-14` (falta el paralelo) y `FIN100-140`. También es error una sigla de la lista sin número (`FIN100-14-`).
5. Sin `curso` (`-123456`) o sin `p` (`ICI1241-`): como el antiguo (devuelve la celda o la sigla sola); ver la pregunta I4.
6. **B-03** [CONF]: si `p` es `X` → número `01` y `servicio=True`. [PROP] Sin distinguir mayúsculas (`-x` también), igual que `es_externo` con `-xx` (pregunta I1).
7. Si no, un número de 1 unidad se completa con 0; uno de 2 o más queda igual (`IER010-100`, B-02).
8. `id` = `curso + "-" + número`; `asignatura` = `curso` (B-01 y B-02: `FIN100-14`, `IER010`); `servicio` también si el número es `XX`.

`curso_desde_paralelo(id, "v09")`: lo anterior al último guion. Si no hay guion o no hay nada antes (casos del punto 5), como el antiguo.

`normalizar_curso(…, modo="v09")` (siglas de matrícula, B-01): si la sigla es una de la lista, queda igual; si lo anterior a su último guion es una de la lista (`FIN100-14-01`), da esa sigla; si cumple la regla de error del punto 4 (`FIN100-1401`) → `ParaleloInvalido`; si no, como el antiguo, con `corregir` incluido. Ya no depende de `corregirSiglasConGuion` ni de que la sigla esté en el catálogo.

### Casos calculados a mano

Paralelos (celda de sala). Antiguo: `normalizar_paralelo` → `curso_desde_paralelo` → `es_externo`. Las cifras del modo antiguo salen de las reglas [OBS] de specs/catalogo-normalizacion y, donde existe, de G-03.

| Celda | Antiguo: id / asignatura / servicio | `"v09"`: id / asignatura / servicio | Regla |
|---|---|---|---|
| `FIN100-14-01` | `FIN100-14-01` / `FIN100-14` / no | igual | B-01, formato correcto |
| `FIN100-14-6` | `FIN100-14-06` / `FIN100-14` / no (G-03) | igual | R-NOR-01 |
| `FIN100-1401` | `FIN100-1401` / `FIN100-1` / no | **error de datos** | B-01 [CONF] |
| `FIN100-14` | `FIN100-14` / `FIN100` / no | **error de datos** (falta el paralelo) | B-01 [PROP], pregunta I2 |
| `FIN100-14-` | `FIN100-14` / `FIN100` / no | **error de datos** (falta el paralelo) | B-01 [PROP] |
| `IER010-100` | `IER010-100` / `IER010-` / no (G-03) | `IER010-100` / `IER010` / no | B-02 [CONF] |
| `MAT1002-X` | `MAT1002-0X` / `MAT1002` / no (G-03) | `MAT1002-01` / `MAT1002` / **sí** | B-03 [CONF] |
| `MAT1002-x` | `MAT1002-0x` / `MAT1002` / no | `MAT1002-01` / `MAT1002` / sí | B-03 [PROP], pregunta I1 |
| `MAT1002-XX` | `MAT1002-XX` / `MAT1002` / sí | igual | sin cambio |
| `ICI1241-1`, `ICI124101` | `ICI1241-01` / `ICI1241` / no (G-03) | igual | R-NOR-01 |
| `ICI1241-01` | `ICI1241-01` / `ICI1241` / no | igual | — |
| `FIN100-1` | `FIN100-01` / `FIN100` / no | igual (`1` no empieza por `14`) | — |
| `ABC123-1234`, `MAT1002-XXX` | id igual / `ABC123-1`, `MAT1002-` / no | id igual / `ABC123`, `MAT1002` / no | [PROP] punto 2: el último guion separa el paralelo de cualquier largo (añadida en la revisión, H5) |
| ` FIN100-14 - 3 ` | `FIN100-14-03` / `FIN100-14` / no | igual | recorte, como el antiguo |
| `ABC12`, `CLAVE PROTEGIDA`, vacía | se ignoran (`None`) | igual | R-NOR-01 |

Paso a paso de dos casos:
- `IER010-100`: tiene guion; `curso` = `IER010`, `p` = `100`. `IER010` no es `FIN100`: no hay error. `p` no es `X` y tiene 3 caracteres: queda igual. id `IER010-100`, asignatura `IER010` (antes: el id sin 3 caracteres, `IER010-`).
- `FIN100-1401`: `curso` = `FIN100`, `p` = `1401`. La sigla `FIN100-14` tiene `base` `FIN100` y `sufijo` `14`; `curso == base` y `1401` empieza por `14` → error de datos, motivo «`FIN100-14` es una asignatura con guion: el paralelo se escribe `FIN100-14-NN`».

Siglas de matrícula (`normalizar_curso`, catálogo `{FIN100-14}`):

| Sigla | Antiguo sin corregir | Antiguo corrigiendo | `"v09"` |
|---|---|---|---|
| `FIN100-14` | `FIN100` (G-03) | `FIN100-14` (G-03) | `FIN100-14` (también con catálogo vacío) |
| `FIN100-14-01` | `FIN100` | `FIN100` | `FIN100-14` |
| `FIN100-1401` | `FIN100` | `FIN100` | **error de datos** |
| `IER010-100` | `IER010` | `IER010` | `IER010` |
| `ICI124101` | `ICI1241` | `ICI1241` | `ICI1241` |

### Qué ve el usuario
- Con `"v09"`, una clase `FIN100-1401` no se carga y aparece en el informe de importación con su hoja, su celda y el motivo (V-03; lo muestra la 13a). Las demás clases se cargan.
- Con el modo antiguo (pruebas de paridad, comparación con la app antigua) todo sigue como antes.

### Preguntas para Ignacio
- **I1.** ¿`-x` en minúscula es lo mismo que `-X` (paralelo 01, de servicio)? Propuesta [PROP]: sí, como `-xx`, que el código antiguo ya trata igual que `-XX`.
- **I2.** ¿`FIN100-14` sola en una celda de sala (sin paralelo) y `FIN100-140` son también errores de datos? Propuesta [PROP]: sí; hoy el código antiguo las lee como `FIN100`, paralelo 14 o 140.
- **I3.** Si el mismo paralelo aparece una vez como `MAT1002-X` y otra como `MAT1002-01`, ¿es de servicio? Propuesta [PROP]: sí, la marca es del paralelo; la importación avisa de la mezcla.
- **I4.** Fuera de B-01…B-03, el modo `"v09"` conserva dos lecturas antiguas raras: `ICI1241-` (guion sin número) da el paralelo `ICI1241` y `-123456` (sin sigla) queda tal cual. Por V-03 («no se ignora nada en silencio»), ¿deberían ser errores de datos con aviso? No se cambia hasta que responda.

- **I5.** (Revisión, H4.) Casos que el SPEC no listaba y que hoy siguen la regla 4 [PROP]: `FIN100-14X` y `FIN100-14 01` (espacio en lugar del guion) son error de datos; en una sigla de matrícula, `FIN100 - 14` (espacios alrededor del guion) es error de datos, aunque `FIN100-14` no lo es; y `fin100-1401` en minúsculas no es error (las siglas distinguen mayúsculas, como en el código antiguo) y queda en la asignatura `fin100`. ¿Está bien así, o se comparan sin espacios y sin distinguir mayúsculas? No se cambia hasta que responda.

### Preguntas para el equipo
- **E1.** El modo `"v09"` cambia quién queda en qué asignatura, pero `construir_catalogo` y los demás módulos del motor llaman a estas funciones en modo antiguo. Para que la app use la lectura corregida de punta a punta hay que pasar el modo (y el conjunto `servicio` y la lista `siglas_con_guion`) a los 39 llamados de las cuatro funciones fuera de `normalizacion.py` (cuenta de la revisión, H1):
  - `normalizar_paralelo` (8): `catalogo/construccion.py` (2), `fotografia/estimacion.py`, `diagnosticos/salas.py`, `cambios/grilla.py`, `cambios/mover.py` (2) y `cambios/nuevo.py`. Estos comparan el id leído de la grilla con el id guardado: si el catálogo se arma en `"v09"` (`MAT1002-01`) y la comparación sigue en antiguo (`MAT1002-0X`), dejan de coincidir. Todos tienen que usar el mismo modo.
  - `normalizar_curso` (1): `fotografia/asignacion.py`, que hoy recibe `corregirSiglasConGuion`. Es donde B-01 hace perder la asignatura a los alumnos. En `"v09"` puede lanzar `ParaleloInvalido` con un token de la matrícula (`FIN100-1401`), y nadie lo captura todavía: falta decidir si lo informa la predicción (14a/14b) o la fotografía.
  - `curso_desde_paralelo` (23) y `es_externo` (7): `catalogo/construccion.py`, `recursos.py`, `diagnosticos/` (`horas`, `comun`, `malla`, `salas`, `profesores`, `reparto`), `exportar/tablas.py`, `cambios/nuevo.py`, `resumen/choques.py` y `movimientos/` (`aplicar`, `analisis`, `sugerencias`).
  - Sumar el modo a la huella de vigencia (`huella_config_foto`, que ya incluye `corregirSiglasConGuion`).

  ¿Va dentro de la 13a o en una sesión aparte antes de la 13b? **Respondida (2026-12-15, equipo):** en una sesión aparte, la RC1b «Modo corregido en todo el motor» de la HOJA-DE-RUTA, antes de la 13b. No se hace en paralelo con la RC2, la RC4 ni la RC5, que tocan los mismos archivos. **Hecha (2026-12-14):** specs/modo-corregido-motor; el `ParaleloInvalido` de la matrícula lo captura la fotografía (`siglas_invalidas`).
- **E2.** ¿Dónde se edita la lista de siglas con guion: configuración del escenario, una hoja de la planilla o una constante del servidor? **Respondida (2026-12-15, equipo):** configuración del escenario (Sesión 13b), con `("FIN100-14",)` por defecto. En el motor sigue siendo un parámetro y no entra en `config_por_defecto()`, que tiene paridad con el código antiguo.

## Criterios de aceptación
1. Dado cada caso de la tabla de paralelos, cuando se lee con `"v09"`, entonces el id, la asignatura y el servicio son los de la tabla, y los errores lanzan `ParaleloInvalido` con la celda en `texto` y un `motivo` no vacío.
2. Dado cada caso de la tabla de siglas, cuando se normaliza con `"v09"`, entonces da la sigla de la tabla o `ParaleloInvalido`.
3. Dado `MAT1002-01` y el conjunto `{"MAT1002-01"}`, `es_externo(…, "v09", conjunto)` es `True`; sin el conjunto, `False`; con el modo antiguo, `False` aunque se pase el conjunto.
4. Dadas las celdas de G-03 y los asertos de runTestsPF, sin `modo` y con `modo="antiguo"` explícito el resultado es el de siempre: `test_catalogo.py` y `tools/paridad/esperados/` no cambian.
5. Caso límite: un `modo` desconocido (`"V09"`, `"nuevo"`) lanza `ValueError` en las cuatro funciones; una sigla sin guion en `siglas_con_guion` lanza `ValueError`.
6. Caso límite: con `siglas_con_guion=()`, `FIN100-1401` en `"v09"` es el paralelo `FIN100-1401` de la asignatura `FIN100` (sin la lista no hay error).
7. `motor/` sigue sin E/S (`test_motor_puro.py`) y `normalizacion.py` queda bajo 400 líneas.

## Verificación de punta a punta
- `cd backend && .venv/bin/python -m pytest`: pasan las pruebas de siempre y las nuevas (`tests/test_catalogo_v09.py`).
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `node tools/paridad/generar-esperados.js` no cambia ningún archivo.
- `git diff --stat main -- legacy tools/paridad/esperados backend/tests/test_catalogo.py` vacío.
- Todavía no hay una pantalla donde verlo: la coordinación lo verá en el informe de importación de la 13a.

## Entrega
- 2026-12-14, Sesión RC1 (Linux, Python 3.13.18, Node 22.23.5):
  - `cd backend && .venv/bin/python -m pytest`: 948 pruebas pasan (905 de antes y 43 nuevas en `tests/test_catalogo_v09.py`). Se cumplen los criterios 1 a 7. `normalizacion.py` queda en 285 líneas (283 en la entrega original: cuenta corregida en la revisión, H6; 287 tras la revisión).
  - `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112. `generar-esperados.js`: ningún archivo de `tools/paridad/esperados/` cambia.
  - `git diff --stat main -- legacy tools/paridad/esperados backend/tests/test_catalogo.py`: vacío.
- Diferencias pendientes: el resto del motor no recibe el modo (E1; hecho después en la Sesión RC1b, 2026-12-14); preguntas I1 a I5 y E2.
- Revisión independiente: pendiente (HOJA-DE-RUTA, paso 4).

## Revisión

Revisión independiente, 2026-12-14, rama `revision-sesion-rc1` (desde `sesion-rc1-normalizacion-corregida`). Linux, Python 3.13, Node 22.23.5.

Qué se comprobó:
- **Modo antiguo sin cambios.** Un script compara las cuatro funciones de `origin/main` (antes de la RC1), las de la rama sin `modo` y con `modo="antiguo"`, y `PF_Todo.gs` en Node (el mismo cargador que `legacy_js`) sobre 3070 entradas: 70 casos límite escritos a mano (espacios Unicode `\u00a0`, `\u3000`, `\ufeff`, `\u2028`, `\x1c`, `\x85`; números, `NaN`, `1e21`, `None`, `True`/`False`; varios guiones, guiones con espacios; emoji y sustitutos sueltos; `-xx`, `-xX`, `-x` en minúsculas; dígitos no ASCII; `CLAVE PROTEGIDA` en minúsculas) y 3000 al azar con semilla fija. **Cero diferencias** entre main y la rama, y cero entre Python y JS. El `ValueError` de un modo desconocido no afecta a ningún llamado existente: los 39 llamados del motor pasan solo los argumentos de antes (ninguno da un segundo argumento posicional a `normalizar_paralelo`, `curso_desde_paralelo` o `es_externo`, ni un cuarto a `normalizar_curso`).
- **Modo `"v09"`.** Recalculadas a mano las 14 filas de la tabla de paralelos y las 5 de la de siglas: todas coinciden con el código. Explorados casos fuera del SPEC (paralelos de 4 o más caracteres o no numéricos, guiones con espacios, `--`, guion final, sustitutos sueltos, siglas en minúsculas, `FIN100-14-X`): solo difieren del antiguo los que pide B-01, B-02 o B-03 o el punto [PROP] 2 (último guion), salvo los de H4.
- **Reglas.** Lo marcado [CONF] coincide con HANDOFF V-09 (2026-12-10 y 2026-12-14). La decisión de usar el modo corregido en la app figura como del equipo en HANDOFF §13, este SPEC, ARQUITECTURA A10 y PROGRESO.
- **Arquitectura.** `motor/` sigue sin E/S (`test_motor_puro.py`); `normalizacion.py` tiene 287 líneas; ningún otro módulo del motor cambia (el diff solo toca `catalogo/normalizacion.py` y `catalogo/__init__.py`).
- **Cierre.** `pytest`: 951 pruebas pasan (948 + 3 nuevas de la revisión). `run-tests-pf.js`: 292 afirmaciones, 0 fallas. `generar-esperados.js`: ningún cambio. `comparar-handoff.js`: 112/112. `git diff --stat origin/main -- legacy tools/paridad/esperados backend/tests/test_catalogo.py`: vacío.

Hallazgos:

| Id | Gravedad | Hallazgo | Estado |
|---|---|---|---|
| H1 | documentación | La pregunta E1 (y CLAUDE.md y la fila E1 de la HOJA-DE-RUTA) hablaba de «unos 30 llamados» y solo de `curso_desde_paralelo` y `es_externo`. Son 39 llamados fuera de `normalizacion.py`, y faltaban los 6 de `normalizar_paralelo` fuera de `construccion.py` (`fotografia/estimacion`, `diagnosticos/salas`, `cambios/grilla`, `cambios/mover` ×2, `cambios/nuevo`), que comparan ids y fallarían con modos mezclados, y el de `normalizar_curso` en `fotografia/asignacion.py`, que es donde B-01 hace perder la asignatura y donde `ParaleloInvalido` no tiene quien lo capture. Los módulos nombrados eran correctos | Corregido: E1 detallada aquí, en CLAUDE.md y en la HOJA-DE-RUTA |
| H2 | documentación | HANDOFF R-NOR-02 y R-NOR-03 describían como implementación, sin marca, decisiones que son [PROP] del equipo: «lo anterior al último guion» (Ignacio confirmó `IER010-100`, no la regla general), `FIN100-14-01` como sigla de matrícula → `FIN100-14` y `ParaleloInvalido` también en `normalizar_curso` | Corregido: marcadas [PROP] |
| H3 | pruebas | `es_externo(…, "v09", servicio)` con un texto en `servicio` lo comparaba por subcadena (`es_externo("MAT", "v09", "MAT1002-01")` → `True`), mientras `siglas_con_guion` ya rechaza un texto. No afecta a ningún llamado actual | Corregido: `ValueError` solo en `"v09"` (el modo antiguo sigue ignorando `servicio`), con prueba |
| H4 | corrige regla (pregunta) | Casos no listados en el SPEC que la regla 4 [PROP] resuelve como error de datos o no: `FIN100-14X`, `FIN100-14 01`, `FIN100 - 14` en la matrícula (error, aunque `FIN100-14` no lo es) y `fin100-1401` (no es error). No se cambió nada | Pregunta I5 para Ignacio |
| H5 | pruebas | La tabla no mostraba que, por el punto [PROP] 2, la asignatura de un paralelo de 4 o más caracteres o no numérico cambia respecto del antiguo (`ABC123-1234` → `ABC123`, antes `ABC123-1`; `MAT1002-XXX` → `MAT1002`) | Corregido: fila en la tabla y prueba |
| H6 | documentación | La entrega decía 283 líneas para `normalizacion.py`; eran 285 (287 tras H3) | Corregido aquí y en PROGRESO |
| H7 | documentación | `LecturaParalelo.servicio` es `False` en las lecturas «como el antiguo» del punto 5 aunque el id termine en `-XX` (`ICI1241-XX-` → id `ICI1241-XX`); `es_externo` igual da `True` por el sufijo, así que el resultado final no cambia. Se anota para la 13a: el conjunto `servicio` no es la única fuente de la marca | Sin cambio (anotado) |
