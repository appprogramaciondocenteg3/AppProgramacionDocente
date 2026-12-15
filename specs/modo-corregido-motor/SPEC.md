# SPEC — modo-corregido-motor: el modo `"v09"` de la normalización en todo el motor

## Encargo
- Funcionalidad y responsable: que la lectura corregida de paralelos y siglas (modo `"v09"` de la Sesión RC1) llegue de punta a punta: catálogo, fotografía, diagnósticos, movimientos, resumen, exportar, cambios, recursos y vigencia. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **RC1b · Modo corregido en todo el motor**, regla confirmada (V-09; decisión del equipo sobre E1, 2026-12-15). No es una sesión de paridad.
- Tarjeta del tablero: RC1b — Modo corregido en todo el motor.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación importa la planilla y mira la semana, los diagnósticos y las sugerencias. Si el catálogo lee `MAT1002-X` como `MAT1002-01` (corregido) pero un diagnóstico o un movimiento lo vuelve a leer como `MAT1002-0X` (antiguo), la clase «desaparece» de las comparaciones; si la fotografía corta `FIN100-14` a `FIN100`, esos alumnos pierden la asignatura (B-01). Con un solo modo en todo el motor, cada clase y cada alumno quedan en su asignatura.
- Estado: acordada en lo que confirmó Ignacio (V-09) y decidió el equipo (E1, E2); lo marcado [PROP] es propuesta de esta sesión y las preguntas del final siguen abiertas.
- Fecha y resultado de la revisión: 2026-12-14, Sesión RC1b. Revisión independiente el 2026-12-14: sin fallas de paridad ni de coherencia entre modos; hallazgos H1 a H6 en «Revisión independiente», al final. Los de código (H1, H2 y H5) se aplicaron con la aprobación del equipo.

## Comportamiento actual y cambio solicitado

**Se conserva** (modo antiguo, por defecto en cada función, ARQUITECTURA A10): todo lo portado con paridad. Sin las claves nuevas de la configuración, cada función da exactamente lo de antes; ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia.

**Cambia** (solo si la configuración pide `"v09"`): las cuatro funciones de `normalizacion.py` se llaman con el modo corregido en los 39 llamados fuera de ese archivo (lista de la pregunta E1 de specs/normalizacion-corregida) y en `construir_catalogo`. Lo que hace el modo `"v09"` no cambia (eso fue la RC1).

Ejemplo (datos inventados): una grilla con `MAT1002-X` en una sala. Hoy, con el catálogo en modo antiguo, el paralelo es `MAT1002-0X` y no es de servicio (B-03), así que `mejor_destino` propone moverlo. Con `"v09"` en la configuración, el catálogo lo lee `MAT1002-01` con la marca de servicio, y la fotografía, los diagnósticos, los movimientos y la exportación lo ven igual: `mejor_destino` no lo mueve.

**Fuera de esta entrega:**
- Cambiar lo que hace `"v09"` (RC1) y las preguntas I1 a I5 (esperan a Ignacio): se siguen sus propuestas.
- `backend/app/`: la configuración del escenario con `modoNormalizacion` y `siglasConGuion` la arma la 13b (E2); el aviso con hoja y celda, la 13a y la 13b.
- Funciones que leen el número de paralelo sin pasar por las cuatro (por ejemplo `cambios/nuevo._numero_final`, los 2 últimos caracteres; `diagnosticos/fuera.tipo_fuera` con su expresión `-XX`): no están en la lista de E1. Se anotan en «Preguntas para el equipo» (E4).

## Datos e interfaces

Lógica pura en `backend/motor/`, sin E/S.

**Configuración** (claves nuevas, camelCase como el resto; [PROP]):

| Clave | Valor | Si falta |
|---|---|---|
| `modoNormalizacion` | `"antiguo"` o `"v09"`; otro → `ValueError` | `"antiguo"` |
| `siglasConGuion` | lista de siglas con guion (E2) | `SIGLAS_CON_GUION` = `("FIN100-14",)` |

No entran en `config_por_defecto()`, que tiene paridad con `pfConfigPorDefecto` (E2, nota del equipo).

**Catálogo** (`construir_catalogo`): en modo antiguo, igual que hoy, sin claves nuevas. En `"v09"` suma dos:

| Clave | Contenido |
|---|---|
| `normalizacion` | `{"modo": "v09", "siglasConGuion": [...], "servicio": [ids]}`: con qué se armó el catálogo; `servicio` son los paralelos que `leer_paralelo` marcó de servicio (`MAT1002-X` → `MAT1002-01`), en orden de lectura y sin repetir |
| `invalidas` | `[{texto, motivo, bloque, fila, columna}]`: celdas de sala con `ParaleloInvalido` (`FIN100-1401`), en orden de lectura. `motivo` es el de la excepción |

**Módulo nuevo `motor/catalogo/modo.py`** (se reexporta en `motor.catalogo`):

| Nombre | Entrada → salida |
|---|---|
| `Normalizacion` | `dataclass` inmutable: `modo`, `siglas_con_guion` (tupla), `servicio` (`frozenset`). Métodos `paralelo(celda)` (`normalizar_paralelo`), `paralelo_comparable(celda)` (igual, pero una celda inválida da `None`), `curso(id)` (`curso_desde_paralelo`), `externo(id)` (`es_externo` con `servicio`) y `curso_matricula(materia, asignaturas, corregir)` (`normalizar_curso`) |
| `NORMALIZACION_ANTIGUA` | `Normalizacion()`: el modo antiguo, valor por defecto de los parámetros |
| `normalizacion_de_config(config)` | `Normalizacion` con `modoNormalizacion` y `siglasConGuion` (sin `servicio`); `None` o sin claves → antigua |
| `normalizacion_de(catalogo)` | la que registró el catálogo; sin `normalizacion` → antigua |

**Fotografía**: función nueva `siglas_invalidas(datos_matricula, catalogo) -> [{fila, texto, motivo}]` (`fila` = índice en `datos_matricula`; `texto` = la sigla recortada). Vacía en modo antiguo.

**Parámetro nuevo** `normalizacion=` (solo por palabra clave; por defecto `NORMALIZACION_ANTIGUA`) en las funciones que no reciben catálogo ni configuración: `cambios.validar_origen`, `cambios.mover.columna_replica`, `diagnosticos.texto_paralelo`, `exportar.tablas.codigo_tabla`, `fotografia.estimaciones_por_fila`, `recursos.paralelos_con_taller` y `resumen.choques_principales`. Sus llamadores del motor se lo pasan; la API (13b) se lo pasa con `normalizacion_de(catalogo)`. `recursos.profesor_del_paralelo` también lo tenía y se quitó en la revisión (H5): no cambiaba el resultado.

**Vigencia**: `huella_config_foto(config)`: en modo antiguo, la misma huella que hoy (paridad con `pfHuellaConfigFoto_`); en `"v09"`, la fila suma el modo y la lista de siglas.

Quién produce y quién consume: la 13b guarda `modoNormalizacion: "v09"` y `siglasConGuion` en la configuración del escenario; el motor arma el catálogo con ella y todo lo demás lee el modo del catálogo. La 13a, que no construye el catálogo, sigue con `leer_paralelo` para su informe; ya no tiene que armar el conjunto `servicio` (lo arma el catálogo).

## Funciones antiguas que cubre

No porta funciones nuevas. Cambian, solo en `"v09"`, funciones que ya tienen paridad; sus estados en el INVENTARIO no cambian («con paridad»: el modo antiguo, por defecto, es el mismo) y se anota la Sesión RC1b en las cuatro de la normalización y en `pfConstruirCatalogo_`.

| Llamados (39) | Archivos |
|---|---|
| `normalizar_paralelo` (8) | `catalogo/construccion.py` (2), `fotografia/estimacion.py`, `diagnosticos/salas.py`, `cambios/grilla.py`, `cambios/mover.py` (2), `cambios/nuevo.py` |
| `normalizar_curso` (1) | `fotografia/asignacion.py` |
| `curso_desde_paralelo` (23) | `catalogo/construccion.py`, `cambios/nuevo.py`, `diagnosticos/` (`comun`, `horas` ×4, `malla` ×5, `profesores`, `reparto`, `salas` ×2), `exportar/tablas.py` ×4, `movimientos/aplicar.py`, `recursos.py` ×2 |
| `es_externo` (7) | `diagnosticos/horas.py`, `diagnosticos/salas.py` ×2, `movimientos/analisis.py`, `movimientos/sugerencias.py`, `resumen/choques.py` ×2 |

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio · [EQUIPO] decisión del equipo.

### Lo que decide este SPEC (ficha, «Decide el SPEC»)

1. **Cómo viaja el modo** [PROP]. En la **configuración del escenario** (`modoNormalizacion`, `siglasConGuion`), que ya llega a `construir_catalogo` y es donde el equipo puso la lista de siglas (E2). El catálogo **registra con qué se armó** (`catalogo["normalizacion"]`) y cada función lo lee de ahí:
   - con catálogo o con un contexto que lo trae (`contexto["catalogo"]`): `normalizacion_de(catalogo)`. Así usa el mismo modo que produjo los ids que compara, que es lo que pide la ficha («los que comparan un id leído de la grilla con un id guardado usan todos el mismo modo»);
   - solo con la configuración (`validar_mover`, `opciones_sala`): `normalizacion_de_config(config)`;
   - sin ninguno de los dos: el parámetro `normalizacion=`, que les pasa quien las llama.

   Se descartó un parámetro `modo` en cada función: el nombre `modo` ya lo usan `"v07"` y `"v21"` (`validar_mover`, `fuera_de_planilla`…), habría que cambiar decenas de firmas y nada impediría mezclar modos entre el catálogo y quien lo lee.
2. **Quién captura `ParaleloInvalido` de la matrícula** [PROP]. La **fotografía**, porque es la única que llama a `normalizar_curso` (la predicción genera los tokens desde MALLAS y no normaliza). En `"v09"`, `cursos_por_alumno` salta ese token: el alumno no toma esa asignatura, igual que con una sigla que no está en el catálogo. Para que no se pierda en silencio (V-03), `siglas_invalidas(datos_matricula, catalogo)` lista cada token con su fila y su motivo, y la 13b lo muestra como aviso. Si además se valida MALLAS al importar o en la predicción es la pregunta E3.

### Otras reglas de esta sesión
3. **Celdas inválidas en la grilla** [PROP]. En `"v09"`, una celda de sala con `ParaleloInvalido` no detiene `construir_catalogo`: va a `catalogo["invalidas"]` (no a `excluidas`, para no cambiar «fuera de planilla», `tipo_fuera`, `siguiente_numero` ni la tabla de horarios, que leen `excluidas`). En las comparaciones de una celda con un id guardado (réplica, origen de un movimiento, CursosYProfes), una celda inválida no es ningún paralelo (`paralelo_comparable` → `None`). Normalmente la grilla ya llega sin esas celdas, porque la 13a las salta.
4. **Conjunto `servicio`** [PROP]. Lo arma `construir_catalogo` con lo que marca `leer_paralelo` en las celdas leídas (también réplicas y excluidas). Con la propuesta de I3, basta que una celda del paralelo diga `MAT1002-X` para que sea de servicio.
5. **Huella** [PROP]. En modo antiguo (clave ausente o `"antiguo"` explícito) no cambia. En `"v09"`, la fila de `huella_config_foto` suma `"v09"` y la lista de siglas (como `String(lista)` de JS): cambiar de modo o de lista deja la fotografía «no al día» con el motivo de siempre, «cambió la configuración de la simulación».
6. **`"antiguo"` explícito = ausente.** Un catálogo armado con `modoNormalizacion: "antiguo"` es idéntico al de hoy (sin `normalizacion` ni `invalidas`).

### Casos calculados a mano

Grilla inventada (`tests/test_modo_corregido_motor.py › grilla`), tres salas (S1, S2 y S3: «Curso» en las columnas 3, 8 y 13), cuatro filas de clases:

| Fila | Bloque (id) | S1 | S2 | S3 |
|---|---|---|---|---|
| 2 | Lu 1 - 2 (0) | `FIN100-14-01` CATEDRA | `IER010-100` CATEDRA | — |
| 3 | Lu 3 - 4 (1) | `MAT1002-X` CATEDRA | `FIN100-1401` CATEDRA | `FIN100-14-01` TALLER |
| 4 | Ma 1 - 2 (7) | `IER010-100` TALLER | `IER010-1` CATEDRA | — |
| 5 | Mi 1 - 2 (14) | `ICI1241-1` CATEDRA | `MAT1002-X` CATEDRA | `MAT1003-X` CATEDRA |

Catálogo:

| | Antiguo (sin la clave) | `"v09"` |
|---|---|---|
| `asignaturas` | `FIN100-14`, `IER010-`, `MAT1002`, `FIN100-1`, `IER010`, `ICI1241`, `MAT1003` | `FIN100-14`, `IER010`, `MAT1002`, `ICI1241`, `MAT1003` |
| `paralelos` | `FIN100-14-01`, `IER010-100`, `MAT1002-0X`, `FIN100-1401`, `IER010-01`, `ICI1241-01`, `MAT1003-0X` | `FIN100-14-01`, `IER010-100`, `MAT1002-01`, `IER010-01`, `ICI1241-01`, `MAT1003-01` |
| `bloquesPorParalelo` (v09) | — | `FIN100-14-01` `[0, 1]`, `IER010-100` `[0, 7]`, `MAT1002-01` `[1, 14]`, `IER010-01` `[7]`, `ICI1241-01` `[14]`, `MAT1003-01` `[14]` |
| `cursoParalelos["IER010"]` | `["IER010-01"]` (`IER010-100` queda en `IER010-`) | `["IER010-100", "IER010-01"]` |
| `normalizacion` | — | `{modo: "v09", siglasConGuion: ["FIN100-14"], servicio: ["MAT1002-01", "MAT1003-01"]}` |
| `invalidas` | — | `[{texto: "FIN100-1401", motivo: "FIN100-14 es una asignatura con guion: …", bloque: 1, fila: 3, columna: 8}]` |

Paso a paso de `FIN100-1401` en `"v09"`: `leer_paralelo` corta en el último guion (`FIN100` / `1401`); `FIN100` es la base de `FIN100-14` y `1401` empieza por `14` → `ParaleloInvalido`; `construir_catalogo` lo anota en `invalidas` y sigue con la celda siguiente. En antiguo es el paralelo `FIN100-1401` de una asignatura `FIN100-1` que no existe.

Matrícula (fila 0, encabezado; las siglas en la columna 1):

| Fila | Siglas | Antiguo (`corregir` falso) | `"v09"` |
|---|---|---|---|
| 1 (A1) | `FIN100-14, IER010, MAT1002` | `IER010`, `MAT1002` (`FIN100` no está en el catálogo) | `FIN100-14`, `IER010`, `MAT1002` |
| 2 (A2) | `FIN100-1401, ICI1241` | `ICI1241` (`FIN100` no está) | `ICI1241`; `siglas_invalidas` → `[{fila: 2, texto: "FIN100-1401", motivo: …}]` |
| 3 (A3) | `FIN100-14-01, MAT1002` | `MAT1002` (`FIN100`) | `FIN100-14`, `MAT1002` |
| 4 (A4) | `MAT1002, MAT1003` | `MAT1002`, `MAT1003` | `MAT1002`, `MAT1003` |
| 5 (A5) | `IER010` | `IER010` | `IER010` |

Fotografía en `"v09"` (un alumno simulado por alumno con R = 1): `[FIN100-14-01, MAT1002-01, IER010-01]`, `[ICI1241-01]`, `[FIN100-14-01, MAT1002-01]`, `[MAT1002-01, MAT1003-01]`, `[IER010-100]`. Ninguna salida del motor en `"v09"` contiene `IER010-`, `FIN100-1`, `MAT1002-0X` ni `MAT1003-0X` (prueba `test_v09_no_ve_los_ids_antiguos`).

Consecuencias en `"v09"` (mismos ids en todo el motor):
- `es_externo` vía `Normalizacion.externo("MAT1002-01")` → `True`; `mejor_destino(…, "MAT1002-01")` → `None` (no se sugiere mover un curso de servicio). En antiguo, `MAT1002-0X` no es externo.
- `curso("IER010-100")` → `IER010` en horas, malla, salas, recursos y la tabla de horarios; en antiguo, `IER010-`.
- `validar_origen` del paralelo `MAT1002-01` en la fila 3, columna S1 → válido (la celda `MAT1002-X` se lee `MAT1002-01`); con el catálogo en `"v09"` y la comparación en antiguo daría «no está en el origen».
- `huella_config_foto` cambia al pasar de antiguo a `"v09"` y al cambiar `siglasConGuion`; con la clave ausente o `"antiguo"` es la de hoy.
- `armar_resumen`: el único choque principal es `(FIN100-14-01, MAT1002-01)` (A1 y A3 en el bloque 1); el de A4, `(MAT1002-01, MAT1003-01)`, no se muestra porque los dos son de servicio. En antiguo es `(MAT1002-0X, MAT1003-0X)`: no son de servicio, y `FIN100-14-01` no tiene alumnos.
- `texto_paralelo` / `codigo_tabla`: `IER010-100` → `IER010-100` / `IER 010-100`; en antiguo, `IER010--0` (la asignatura `IER010-`). `MAT1002-01` → `MAT1002-1` (I6).
- Réplica (grilla aparte con `IBC 2-C` / `IBC 2-B`): `columna_replica`, `mover_en_grilla`, `validar_mover`, `mover_clase` y `eliminar_clase` encuentran la réplica `IER010-100` en `"v09"` igual que en antiguo.
- Una celda inválida de CursosYProfes (`paralelos_sin_horario`) o de la columna de estimación (`estimaciones_por_fila`) no es ningún paralelo: no coincide con ninguno ni detiene la función.

### Qué ve el usuario
- Nada todavía: no hay pantalla. Desde la 13b, con el escenario en `"v09"`, cada clase y cada alumno quedan en su asignatura, los cursos de servicio `-X` no se sugieren para mover, y las celdas y siglas inválidas aparecen como avisos (de `invalidas` y `siglas_invalidas`).

### Preguntas para Ignacio
- **I6** (nueva). En `"v09"`, `texto_paralelo` y la tabla de horarios escriben el paralelo de servicio `MAT1002-01` como `MAT1002-1` y `MAT 1002-1` (antes, `MAT1002-0X` daba `MAT1002-0X`). Propuesta [PROP]: así, porque es el paralelo 01; la marca de servicio no se escribe en el código. No frena nada.
- I1 a I5 (specs/normalizacion-corregida) siguen abiertas; esta sesión usa sus propuestas.

### Preguntas para el equipo
- **E3.** `siglas_invalidas` informa las siglas mal escritas de la matrícula al armar la fotografía. ¿Se valida además MALLAS al importar (13a) o en la predicción (14b), que es de donde salen esas siglas? Propuesta [PROP]: sí, en la 13a, con la regla de V-03; la fotografía queda como segunda red.
- **E4.** Quedan lecturas del número de paralelo que no pasan por las cuatro funciones: `cambios/nuevo._numero_final` (2 últimos caracteres: `IER010-100` → `00`), `diagnosticos/fuera.tipo_fuera` (`-XX` en el texto de la celda). ¿Se revisan en la RC2 o en una sesión propia? No cambian el id ni la asignatura de ninguna clase. (Revisión, H3) La lista tiene más lecturas, y en `"v09"` sí se ven: `resumen/cifras._numero_paralelo` y `diagnosticos/reparto._numero` (`IER010-100` sale como paralelo «0» en el resumen y en «por qué este reparto»; la del resumen ya es la pregunta 1 de specs/resumen, que en `"v09"` deja de ser un caso raro), `exportar/tablas.tabla_horarios › num` (ordena `IER 010-100` antes que `IER 010-1`), `cambios/nuevo.paralelos_sin_horario` (`IER010-101` da `numero` 1, como `IER010-01`) y `prediccion/incompatibles.pares_incompatibles` (con `solo_servicio`, `MAT1002-X` no cuenta como de servicio porque no termina en `-XX`; es código de la predicción, con paridad).
- **E5.** (Revisión, H4.) La regla 3 [PROP] deja la celda inválida en la grilla: no está en el catálogo (ni en `entradas` ni en `excluidas`), así que no aparece en la semana, en «fuera de planilla» ni en `eliminar_fuera`, pero la sala sigue ocupada para `salas_libres` y `validar_mover` («Esa sala se ocupó…»). ¿La 13a deja vacía la celda en la grilla que entrega al motor (y entonces esto no ocurre), o la celda inválida debe poder verse y borrarse desde la app? Propuesta [PROP]: que la 13a la deje vacía en la grilla del escenario y la informe con hoja y celda; el motor no cambia. **Respondida (2026-12-15, equipo):** así, y se da por cumplida: la importación ya lo hace (specs/escenario, pregunta 2).

## Criterios de aceptación
1. Dada la grilla de los casos y `modoNormalizacion: "v09"`, cuando se arma el catálogo, entonces asignaturas, paralelos, bloques, `normalizacion` e `invalidas` son los de la tabla.
2. Dada la misma grilla sin la clave (o con `"antiguo"`), el catálogo es exactamente el de hoy, sin claves nuevas, y es igual con la clave ausente y con `"antiguo"` explícito.
3. Dada la matrícula de los casos, `cursos_por_alumno` da las listas de la tabla en cada modo y `siglas_invalidas` lista `FIN100-1401` solo en `"v09"`.
4. En `"v09"`, la fotografía, los diagnósticos (horas, malla, salas, profesores, reparto), los movimientos (análisis, sugerencias, aplicar), el resumen, la exportación y los cambios (`validar_origen`, `validar_mover`, `columna_replica`) usan `FIN100-14`, `IER010`, `MAT1002` y `MAT1002-01` de servicio; ninguno ve `IER010-`, `FIN100-1` ni `MAT1002-0X`.
5. `huella_config_foto` es la de hoy sin la clave y con `"antiguo"`, y cambia con `"v09"` y con otra lista de siglas.
6. Caso límite: `modoNormalizacion: "V09"` o `"nuevo"` → `ValueError` al armar el catálogo; con `"v09"`, `siglasConGuion` como texto → `ValueError` (con la clave ausente o `"antiguo"`, la lista no se lee ni se valida: revisión, H6).
7. Una prueba recorre `motor/` y falla si queda un llamado a las cuatro funciones sin `modo` fuera de `normalizacion.py` (o si una se pasa como valor), también con un alias de import o con `getattr`, y si un llamado a una función con `normalizacion=` lo omite (revisión, H2).
8. Las pruebas de paridad y `tools/paridad/esperados/` no cambian; `motor/` sigue sin E/S y con módulos de menos de 400 líneas.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest`: las de siempre y las nuevas (`tests/test_modo_corregido_motor.py`, `tests/test_llamados_con_modo.py`).
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `node tools/paridad/generar-esperados.js` no cambia ningún archivo. `comparar-handoff.js`: 112/112.
- `git diff --stat origin/main -- legacy tools/paridad/esperados backend/app`: vacío.
- Todavía no hay pantalla: la coordinación lo verá desde la 13b.

## Entrega
- Hecha el 2026-12-14, en la rama `sesion-rc1b-modo-corregido-motor`. La ficha venía del commit `bd298cb` (sin fusionar); la rama es `main` + ese commit.
- Código: `motor/catalogo/modo.py` (nuevo, 108 líneas: `Normalizacion`, `NORMALIZACION_ANTIGUA`, `normalizacion_de`, `normalizacion_de_config`); `construir_catalogo` con la rama `"v09"`, `normalizacion` e `invalidas`; `fotografia.siglas_invalidas` (nueva); los 39 llamados pasan por `Normalizacion`, en 21 módulos; parámetro `normalizacion=` en las 8 funciones de la tabla (7 tras la revisión, H5); `huella_config_foto` con el modo. Ningún módulo pasa de 400 líneas (`recursos.py` 386, 388 tras la revisión, `fotografia/asignacion.py` 374, `exportar/tablas.py` 359). `backend/app/`, `legacy/` y `tools/paridad/esperados/` sin cambios.
- Pruebas: `tests/test_modo_corregido_motor.py` (36, los casos de esta página) y `tests/test_llamados_con_modo.py` (63: el escaneo de `motor/` y el detector, con fragmentos malos y buenos; sobre el `horas.py` de `main` marca sus 5 llamados). Suite: **1115 pruebas en verde**. `run-tests-pf.js` 292/0; `comparar-handoff.js` 112/112; `generar-esperados.js` no cambia ningún contenido (solo los fines de línea de Windows, restaurados, como en la Sesión 12).
- Mutaciones a mano: cada lectura del modo vuelta a la antigua, una por una. Las pruebas nuevas detectan todas salvo una, equivalente con estos datos: `movimientos/aplicar.py` (`reubicar`), donde el modo solo cambia la clave de memo `firma`, no el resultado. **Corrección de la revisión (H1):** no es así; sobreviven también tres mutaciones que sí cambian el resultado (`diagnosticos/horas.py:108`, `exportar/tablas.py:187` y `:244`) y tres equivalentes con estos datos (`diagnosticos/salas.py:125`, `diagnosticos/horas.py:203`, `recursos.py:251`). Las tres con efecto ya tienen prueba (revisión, H1 aplicado).
- Quedan abiertas: I1–I5 (de la RC1), I6, E3 y E4 de esta página (E5, respondida el 2026-12-15).

## Revisión independiente

2026-12-14, sobre el worktree `sesion-rc1b-modo-corregido-motor` sin commit (`main` + `bd298cb`). Sesión de regla confirmada, no de paridad.

**Comprobado.**
- `cd backend && D:/AppProgramacionDocente/backend/.venv/Scripts/python -m pytest` (importa el motor del worktree): **1115 pruebas pasan**.
- `node tools/paridad/run-tests-pf.js`: 292 afirmaciones, 0 fallas. `comparar-handoff.js`: 112/112. `generar-esperados.js`: G-01 a G-17 cambian solo en los fines de línea (`git diff --ignore-cr-at-eol` vacío); restaurados con `git checkout`.
- `git diff HEAD` de `legacy/`, `backend/app/`, `tools/` y `backend/motor/catalogo/normalizacion.py`: vacío (el modo `"v09"` no cambió).
- Paridad del modo antiguo: sin la clave o con `"antiguo"` no hay claves nuevas en el catálogo y el JSON es idéntico, con el orden (`test_antiguo_explicito_es_igual_que_ausente`); la huella no cambia (`test_huella_config_foto`); cada `Normalizacion.*` en modo antiguo llama a la misma función con `"antiguo"`.
- Coherencia: quien tiene catálogo (o `contexto["catalogo"]`) lee el modo de ahí; `cambios/` lo lee de la configuración, pero ahí el catálogo se vuelve a armar con esa misma configuración (`config_de_simulacion` la copia entera), así que el modo coincide. No queda ningún llamado directo a las cuatro funciones fuera de `normalizacion.py` y `modo.py`.
- `motor/` sin E/S; el módulo más largo tiene 393 líneas (`timsort_v8.py`); `recursos.py` 386.
- Decisiones del SPEC: cómo viaja el modo, `invalidas`, `siglas_invalidas`, `servicio` y la huella están marcados [PROP] y siguen las propuestas de I1 a I5 sin resolverlas (por ejemplo I3: basta una celda `MAT1002-X` para que el paralelo sea de servicio).

**Hallazgos.**

| # | Gravedad | Dónde | Hallazgo y caso concreto | Corrección propuesta | Estado |
|---|---|---|---|---|---|
| H1 | riesgo | `backend/motor/diagnosticos/horas.py:108`, `backend/motor/exportar/tablas.py:187` y `:244` | Tres lecturas del modo que las pruebas nuevas no cubren: si se vuelven a la antigua, las 36 siguen en verde. Caso (grilla de los casos, `"v09"`, `paralelosCursos` con `IER010-101`): `revisar_horas(cat, {"IER010": …}, ["IER010-101"])` da `IER010-100, IER010-101, IER010-01` y con la mutación pierde `IER010-101`; `tabla_horarios` con `{"asignaturas": {"IER010": True}}` lista `IER 010-101` y con la mutación no; con `{"fuentes": {"PROF": True}, "profesores": {"BETO": True}}` da `("IER010", ["IER 010-100"])` y con la mutación `("IER010-", [])`. Además son equivalentes con estos datos `diagnosticos/salas.py:125` (la réplica de un paralelo que solo cambia entre modos, de servicio, ya se descarta antes), `horas.py:203` y `recursos.py:251` (H5). La «Entrega» decía que solo sobrevivía una | Sumar a `tests/test_modo_corregido_motor.py` los tres casos de arriba | **Aplicado** (aprobado por el equipo): `test_revisar_horas_con_paralelos_de_cursos`, `test_tabla_horarios_con_paralelos_sin_horario` y `test_tabla_horarios_por_profesor`; con cada una de las tres mutaciones, ahora falla una prueba. La afirmación de la «Entrega» y de PROGRESO, corregida |
| H2 | riesgo | `backend/tests/test_llamados_con_modo.py:21-47` | El detector no ve (1) un alias: `from motor.catalogo import curso_desde_paralelo as cdp; cdp(p)` → `[]`; (2) `getattr(cat, "es_externo")(p)` → `[]`; (3) las 8 funciones con `normalizacion=` (`texto_paralelo`, `codigo_tabla`, `choques_principales`, `estimaciones_por_fila`, `paralelos_con_taller`, `profesor_del_paralelo`, `validar_origen`, `columna_replica`): un llamado nuevo `texto_paralelo(p)` usa el modo antiguo en silencio y la prueba sigue en verde. Ejemplo que ya existe: `cambios/ediciones.py:289` (`se_puede_invertir`) no lo pasa (inocuo, H5). `CLAUDE.md`, la HOJA-DE-RUTA (RC2, RC4, RC5) y el INVENTARIO dicen que la prueba «falla si queda un llamado sin modo» | En `llamados_sin_modo`: resolver los `ImportFrom` con `asname`, marcar `getattr(…, "<una de las cuatro>")` y revisar también las 8 funciones (sin `normalizacion=` fuera de su `def`, salvo una lista explícita de excepciones) | **Aplicado**: el detector resuelve los alias, marca `getattr` y revisa las 7 funciones con `normalizacion=` (`CON_NORMALIZACION`; una prueba exige que la lista coincida con las firmas del motor). No confunde un parámetro o una variable del mismo nombre (`texto_paralelo` de texto en `cambios/pendientes.py` y `simulacion.py`) y exceptúa `cambios/grilla.texto_paralelo`, que es otra función (`OTRA_FUNCION`). Quitar un `normalizacion=` del motor ahora hace fallar la prueba |
| H3 | riesgo (pregunta) | `backend/motor/resumen/cifras.py:36`, `diagnosticos/reparto.py:30`, `exportar/tablas.py:236`, `cambios/nuevo.py:113`, `prediccion/incompatibles.py:79` | E4 nombraba solo `_numero_final` y `tipo_fuera`, y decía que no cambian nada visible. En `"v09"` sí se ve: `armar_resumen` y `por_que_reparto` muestran `IER010-100` como paralelo «0»; `tabla_horarios` ordena `IER 010-100` antes que `IER 010-1`; `paralelos_sin_horario` da a `IER010-101` el `numero` 1, igual que `IER010-01`; `pares_incompatibles` con `solo_servicio` no cuenta `MAT1002-X` como de servicio. No es un error de la RC1b (no están en E1) | Ampliar E4 con la lista completa; decidir en la RC2 o en una sesión propia | Documentación corregida (E4 aquí y en la HOJA-DE-RUTA) |
| H4 | riesgo (pregunta) | `backend/motor/catalogo/construccion.py:139`; regla 3 | La celda inválida queda en la grilla: ocupa la sala para `salas_libres` y `validar_mover`, pero no está en `entradas` ni en `excluidas`, así que no se ve en la semana ni en «fuera de planilla» y `eliminar_fuera` no la puede borrar. Caso: grilla de los casos en `"v09"`, `FIN100-1401` en S2, Lu 3-4: `validar_mover` hacia esa celda responde «Esa sala se ocupó…» y ninguna vista muestra qué la ocupa. La regla 3 supone que la 13a deja la grilla sin esas celdas, pero la ficha de la 13a dice «se salta esa clase», sin decir si se vacía la celda | Pregunta nueva E5; no se inventa la regla | Documentación: E5 aquí y en la HOJA-DE-RUTA |
| H5 | menor | `backend/motor/recursos.py:237-251`, `backend/motor/cambios/ediciones.py:289` | El parámetro `normalizacion=` de `profesor_del_paralelo` no tiene efecto: solo se usa sin `conTaller`, y entonces `paralelos_con_taller` recibe las entradas de un único paralelo, cuya asignatura sale igual en cualquier modo (la mutación no cambia nada). `se_puede_invertir` no lo pasa | Quitar el parámetro o dejarlo y decir en el docstring que no cambia el resultado; ajustar la nota «Ojo (RC1b)» de la RC5 | **Aplicado**: se quitó el parámetro; `profesor_del_paralelo` pasa `NORMALIZACION_ANTIGUA` explícito a `paralelos_con_taller`, con el porqué en el docstring. Nota de la RC5 ajustada |
| H6 | documentación | `specs/modo-corregido-motor/SPEC.md` (criterio 6 y «Encargo»); `backend/motor/catalogo/modo.py:92-93` | El criterio 6 decía que `siglasConGuion` como texto da `ValueError` sin condiciones, pero con la clave ausente o `"antiguo"` la lista ni se lee (la prueba solo lo cubre con `"v09"`), lo que es coherente con la regla 6. Y el «Encargo» fechaba la sesión el 2026-12-15, cuando la entrega es del 2026-12-14 | Precisar el criterio y la fecha | Corregido |

Sin hallazgos de paridad ni de llamados que lean el modo de un lugar distinto del que corresponde.
