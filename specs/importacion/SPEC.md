# SPEC — importacion: la planilla descargada como XLSX

## Encargo
- Funcionalidad y responsable: importación de la planilla de horarios desde un XLSX, con informe de validación. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **13a · Importación del XLSX**, API (`backend/app/`). No toca `backend/motor/` ni construye el catálogo: llevar el modo `"v09"` al motor es la Sesión RC1b (decisión del equipo sobre E1, 2026-12-15).
- Tarjeta del tablero: 13a — Importación del XLSX.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación descarga la planilla de Sheets como XLSX y la sube a la app (V-02, opción A). Necesita saber qué se cargó, qué se saltó y por qué, con hoja y celda, para corregir la planilla o seguir con lo cargado.
- Estado: acordada en lo confirmado por Ignacio (V-02, V-03, V-04, V-09, V-10, V-18) y decidido por el equipo (2026-12-15: V-02, V-07, E1, E2). Lo marcado [PROP] es propuesta del equipo; las preguntas del final siguen abiertas.
- Fecha y resultado de la revisión: 2026-12-15, revisión independiente (sección «Revisión» al final): 11 hallazgos; H1 a H3 corregidos con prueba, el resto como preguntas o propuestas.

## Comportamiento actual y cambio solicitado

**Hoy [OBS]:** no hay importación. El código antiguo lee las hojas de la planilla abierta con `getValues()`, por **posición** de columna (`pfConfigPorDefecto`: clave en A, paralelo en D…), y se traga los errores con `try/catch` vacíos (`pfListasSemestre_`, `pfSumarCursosFueraDeLista_`, `pfLeerHorasMallas_`). Las filas de la grilla con bloque mal escrito se ignoran sin aviso (R-CAT-01, B-22) y una celda con fecha se lee como un texto largo que depende de la zona horaria (specs/catalogo-normalizacion, pregunta 3). La aprobación por sigla y los paralelos del semestre anterior (componente G) se escriben en MALLAS y en Asignaturas⟨año⟩ desde constantes del código (`test.gs`).

**Cambia:**
- [CONF Ignacio 2026-12-10] (V-02, A3) Se sube el XLSX de la planilla actual. Las columnas se leen por su **encabezado**; si falta un encabezado obligatorio, la carga se detiene e indica cuál. Al final, un informe de validación con filas cargadas y saltadas y advertencias, con hoja y celda.
- [CONF Ignacio 2026-12-10 y 2026-12-14] (V-03) La app carga lo que puede y avisa de todo lo demás, sin ignorar nada en silencio. Regla mixta en HorariosYSalas: un error en el bloque horario salta la fila completa; un error en una celda salta solo esa clase (las 5 columnas de esa sala).
- [CONF Ignacio 2026-12-14] (V-04, V-18) No se leen PREDICCION ni «Tabla horarios»; tampoco HORARIOS, CalendarioProgramación, ProgramacionEnNavegador ni Hoja 31 [CONF 2026-12-10]. Se listan en el informe como «no leídas».
- [CONF Ignacio 2026-12-14] (V-10) Si viene la hoja «ProfesoresPorActividad» (paralelo, actividad, profesor), se lee; manda sobre la regla «A, B» (eso lo aplica la RC5).
- [EQUIPO 2026-12-14] (V-09) La importación lee los paralelos en modo `"v09"` de forma explícita: `leer_paralelo(celda, siglas_con_guion)` de `motor.catalogo`, nunca el modo por defecto. `ParaleloInvalido` (`FIN100-1401`) salta esa clase con aviso (hoja, celda y `motivo`).
- [EQUIPO 2026-12-15] (E2) `siglas_con_guion` llega como parámetro de la importación, `("FIN100-14",)` por defecto; dónde se edita es de la 13b (configuración del escenario).
- [EQUIPO 2026-12-15] (V-07) Un choque de profesor que ya viene en la planilla se avisa en el informe y no bloquea la carga.
- [EQUIPO 2026-12-15] (V-02) El caso de prueba del repositorio es un XLSX inventado con la forma de la planilla (`fixtures/importacion-a/`). La copia real queda solo en local; su prueba se activa con una ruta local y no corre en el CI.

**Fuera de esta entrega:** construir el catálogo, la predicción y la fotografía (13b, que depende de la RC1b y la 14b); guardar el escenario (13b, D3); la deducción «corregible» de profesor por actividad (RC5); el componente F `copiarCursosAProfes` (13c). Las preguntas I1 a I5 de specs/normalizacion-corregida esperan a Ignacio: se sigue su propuesta, que ya implementa `leer_paralelo`.

## Datos e interfaces

Código en `backend/app/importacion/` (lee el archivo y valida) y `backend/app/main.py` (HTTP). Del motor solo se **llaman** funciones puras ya portadas, sin cambiarlas: `catalogo.leer_paralelo`, `ParaleloInvalido`, `SIGLAS_CON_GUION`, `normalizar_dia`, `texto`, `columnas_de_sala`, `validar_columnas`, `salas`, `columnas_replica`, `letra_columna`; `recursos.profesores_de_clase`, `paralelos_con_taller`, `nombre_comparable`, `buscar_columna`; `diagnosticos.horas_de_mallas` y `TIPOS_HORAS`; `prediccion.lectura.indice_columnas`, `MALLAS_COLUMNAS` y `ALUMNOS_COLUMNAS`; `formato.orden_utf16_js` y `redondear_js`.

### Hojas

| Hoja | ¿Obligatoria? | Encabezados (fila) | Qué se toma |
|---|---|---|---|
| `HorariosYSalas` | Sí | Fila 2: `Bloque` en C; grupos de 5 desde D que empiezan con `Curso` (`columnas_de_sala`); opcionales `Disponibilidad`, `Disponibilidad Agregados`, `sigla`, `profesor` | La grilla entera, limpia |
| `MALLAS` | Sí (sin ella no hay predicción, V-04) | Fila 1: `MALLAS_COLUMNAS` exactos, como `indice_columnas` de la predicción; opcionales `CATEDRA`, `AYUDANTIA`, `TALLER`, `LABORATORIO` (sin tildes ni mayúsculas, como `horas_de_mallas`) | Esas columnas |
| `ALUMNOS` | Sí (entrada de la predicción) | Fila 1: `ALUMNOS_COLUMNAS` exactos | Solo esas 5 columnas: el RUT no se lee |
| `Asignaturas⟨año⟩-⟨n⟩` | No; si falta, aviso (sin ella no hay filtro de asignaturas) | Fila 1: `Clave` obligatorio; opcionales `Nombre…`, `Tipo`, `Sem…`, `Carrera…`, `Audiencia…` [PROP] | Hoja entera, limpia, y las listas del semestre |
| `CursosYProfes` | No; si falta, aviso (sin ella no hay filtro de paralelos) | Fila 1: `Clave` y `Paralelo` obligatorios [OBS-P]; opcionales `…Nombre…`, `Carrera…`, `Sem…`, `Profesores` | Paralelos, cursos de otras escuelas y profesores por paralelo |
| `DIRECTORIO` | No | Fila 1: `PROFESOR` o `NOMBRE`, `CORREO` o `MAIL`, `TIPO` (como `pfLeerDirectorio_`) | Nombre, correo y tipo |
| `ProfesoresPorActividad` | No (V-10) | Fila 1: `Paralelo`, `Actividad`, `Profesor` | Una fila por actividad |
| `AprobacionAnterior` | No (componente G) [PROP] | Fila 1: `Sigla` obligatorio; `Aprobación` (0 a 1), `Secciones`, `Paralelos` | Aprobación por sigla y paralelos del semestre anterior |

- Los nombres de hoja se comparan recortados y sin distinguir mayúsculas [PROP]. Los encabezados «sin tildes ni mayúsculas» se comparan en mayúsculas, sin tildes y con los espacios colapsados [PROP].
- Hoja de asignaturas: como `pfNombreHojaAsignaturas_` con «auto» [OBS]: entre las que calzan con `^Asignaturas\s*\d{4}-\d$`, la de nombre mayor sin espacios (orden UTF-16); con empate, la primera.
- Tipos de celda: el motor recibe solo `str`, `int`, `float`, `bool` y `None` (specs/catalogo-grilla, paso 0). Fecha, hora o duración son **dato del tipo equivocado** (B-22). Los errores de fórmula (`#REF!`) llegan como texto. Se lee con `data_only`: de una fórmula se toma el último valor calculado que guardó Sheets.

### Salida

`importar_xlsx(contenido: bytes, siglas_con_guion=SIGLAS_CON_GUION) -> ResultadoImportacion`, con `informe` y `datos` (`None` si la carga se detuvo).

`datos` (lo guarda la 13b en el escenario; no viaja por HTTP):
- `horarios`: la grilla limpia (misma forma que la hoja). Las clases saltadas quedan con sus 5 celdas vacías (`""`); en una fila saltada, todos los grupos de sala, Día y Bloque quedan vacíos (R4, equipo 2026-12-15; las columnas `sigla` y `profesor`, que son un diccionario independiente de la fila, se conservan). Una celda de fecha fuera de las salas queda vacía, con aviso.
- `mallas`, `alumnos`: encabezado y filas válidas, solo con las columnas leídas.
- `asignaturas` (y `hoja_asignaturas`), `cursos`, `directorio`, `profesores_por_actividad`: `None` si no viene la hoja.
- `clases`: una por clase cargada: `fila` y `columna` (de la hoja, desde 1), `celda` («D7»), `bloque` (0–34), `sala`, `texto`, `paralelo`, `asignatura`, `numero`, `servicio` (lectura `"v09"`), `actividad`, `profesores`, `replica`.
- `servicio`: los ids con la marca de servicio (`MAT1002-X` → `MAT1002-01`), ordenados; es el conjunto que recibe `es_externo(…, "v09", servicio)`.
- `listas`: las de `pfListasSemestre_` (`asignaturas`, `hoja`, `nombres`, `semestres`, `carreras`, `tipos`, `audiencias`, `horas`, `paralelos`) más `profesoresCursos` (`pfProfesoresDeCursos_`). Van en modo `"v09"`.
- `aprobacion`: el resultado de G (ver abajo) o `None`.

`informe`:
```json
{"cargada": true,
 "errores": [],
 "avisos": [{"nivel": "salto_clase", "codigo": "paralelo_invalido", "hoja": "HorariosYSalas",
             "celda": "D5", "texto": "FIN100-1401",
             "mensaje": "Paralelo mal escrito: «FIN100-14» es una asignatura con guion: el paralelo se escribe «FIN100-14-NN». Se saltó esa clase."}],
 "hojas": [{"hoja": "HorariosYSalas", "filasCargadas": 35, "filasSaltadas": 1, "clasesCargadas": 20, "clasesSaltadas": 6}],
 "hojasNoLeidas": ["PREDICCION", "Tabla horarios"],
 "aprobacion": null}
```
`nivel`: `error` (bloquea; va en `errores`), `salto_fila`, `salto_clase` o `advertencia`. Los avisos van en el orden de lectura (hoja por hoja, fila por fila).

### API
- `POST /importar`, `multipart/form-data`: `archivo` (el XLSX) y, opcional, `siglas_con_guion` (texto separado por comas; sin ninguna sigla, la lista por defecto). `texto` de un aviso es el valor leído, con las fechas como `03-02-2026`; va vacío si falta la hoja o el encabezado. Respuestas:
  - 200 `{"cargada": true, "informe": …, "resumen": {…}}`. El resumen cuenta bloques, salas, clases, paralelos, asignaturas, ids de servicio, reservas, filas de MALLAS y de ALUMNOS.
  - 422 `{"cargada": false, "informe": …}` si hay un error que bloquea (hoja o encabezado obligatorio que falta, archivo que no es XLSX, `siglas_con_guion` mal escrita).
  - 413 si el archivo pasa de 15 MB [PROP]; también, con `error` `archivo_demasiado_grande`, si las hojas leídas pasan de 2 000 000 de celdas [PROP].
- `POST /escenarios/importar` (HANDOFF §9.2), que además devuelve `escenarioId` y guarda `datos`, lo arma la 13b sobre `importar_xlsx`.

Quién produce y quién consume: la 16a sube el archivo y muestra el informe; la 13b guarda `datos` y arma con ellos el catálogo (con la RC1b), la predicción y la fotografía.

## Funciones antiguas que cubre

| Función | Origen | Destino | Estado al cerrar |
|---|---|---|---|
| `pfNombreHojaAsignaturas_` | PF_Todo.gs:2209 | `app/importacion/hojas.py › elegir_hoja_asignaturas` | portada, probada con casos a mano (sin paridad en vivo: lee `getSheets()`) |
| `pfLeerAsignaturasSemestre_`, `pfSumarCursosFueraDeLista_`, `pfLeerParalelosCursos_`, `pfLeerHorasMallas_`, `pfListasSemestre_` | PF_Todo.gs:2338, 2275, 2222, 2307, 2244 | `app/importacion/listas.py`, por encabezado y en `"v09"` | probada (reglas [OBS] reproducidas: primera fila de cada clave, `sort` UTF-16, tipo «OTRAS ESCUELAS»; sin la caché) |
| `pfProfesoresDeCursos_`, `pfLeerDirectorio_` | PF_Todo.gs:5144, 5163 | `app/importacion/listas.py` | probada |
| `calcularProbAprobacion_`, `calcularParalelos_` | test.gs:92, 138 | `app/importacion/aprobacion.py` | con paridad (en vivo con Node, `test.gs` sin modificar, datos inventados) |
| `actualizarProbAprobacion`, `actualizarParalelos2026` | test.gs:73, 123 | — | no migrar (diálogo y escritura de Sheets; los reemplaza la importación) |

Además se asigna destino a las 37 funciones de PF_Io marcadas «(revisar destino)» en el INVENTARIO (la mayoría «no migrar»: caché, vistas y selección de Sheets; las del panel van a la 13b; ver la entrada de la sesión en `docs/PROGRESO.md`). Las seis lecturas que pasan de «no migrar» a «probada» son 4 de PF_Io y 2 de PF_App (`pfProfesoresDeCursos_`, `pfLeerDirectorio_`).

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio · [EQUIPO] decisión del equipo.

### Tabla de HANDOFF §9.1 → informe

| Situación (§9.1) | Código | Nivel | Qué se salta |
|---|---|---|---|
| Faltan columnas requeridas | `encabezado_faltante`, `hoja_faltante` | error | Todo: no se carga nada |
| Archivo que no es XLSX | `archivo_ilegible` | error | Todo |
| Bloque desconocido o ilegible (día o bloque mal escrito, `LU 1 - 2`, `1 a 2`, palabras de JS como `constructor`) | `bloque_invalido` | salto_fila | La fila completa (todas las salas) [CONF V-03] |
| Fecha u otro tipo en la columna Día o Bloque | `fecha_en_celda`, `tipo_invalido` | salto_fila | La fila completa [CONF V-03, B-22] |
| Actividad desconocida (no es CATEDRA, AYUDANTIA, TALLER ni LABORATORIO tras pasar a mayúsculas, como la lee el catálogo; también vacía) | `actividad_desconocida` | salto_clase | Esa clase [CONF V-03] |
| Paralelo mal escrito (`FIN100-1401`) | `paralelo_invalido` | salto_clase | Esa clase [CONF V-09, V-03] |
| Fecha u otro tipo en una celda de la clase (Curso con número o fecha; Actividad, Profesores o Sala con fecha; Profesores con número) | `fecha_en_celda`, `tipo_invalido` | salto_clase | Esa clase [CONF V-03] |
| Dos clases en la misma sala y bloque (un bloque escrito en dos filas) | `sala_doble` | salto_clase | La de la segunda fila [PROP] |
| El mismo bloque en dos filas | `bloque_repetido` | advertencia | Nada: las clases de salas distintas se cargan [PROP] |
| Falta la fila de algún bloque | `bloque_faltante` | advertencia | — (B-13 [PROP]: en la web los 35 bloques existen) |
| Paralelo o asignatura fuera de las listas | `fuera_de_listas` | advertencia | Nada; el catálogo los excluye como R-CAT-02 |
| Profesor sin sigla | `profesor_sin_sigla` | advertencia | — (B-10) |
| Paralelo sin profesor | `paralelo_sin_profesor` | advertencia | — (B-11; no se avisa en los de servicio) |
| Sala sin capacidad | `sala_sin_capacidad` | advertencia | — (B-09; no en las salas del pool, con `Tipo Sala` en la cuarta columna) |
| Un campo con un valor de otro tipo en MALLAS, ALUMNOS, Asignaturas, CursosYProfes, DIRECTORIO, ProfesoresPorActividad o AprobacionAnterior | `fecha_en_celda`, `tipo_invalido` | salto_fila | Esa fila de esa hoja [CONF V-03] |

Además:
- `choque_profesor` (advertencia) [EQUIPO V-07]: el mismo profesor (`nombre_comparable`) en dos paralelos distintos del mismo bloque, según `profesores_de_clase` (sin ayudantías ni réplicas, R-PRO-01). Un mismo paralelo en dos salas (laboratorio dividido, B-07) no es choque.
- `columnas_sala` (advertencia): los avisos de `validar_columnas` (columnas `Curso` fuera del paso de cinco, sala sin `Actividad`).
- `replica_sin_sala` (advertencia): un par de `salasReplica` (por defecto `IBC 2-B` → `IBC 2-C`) con una sala que no está en la grilla (specs/catalogo-grilla, pregunta 3; por el principio de V-03).
- `servicio_mezclado` (advertencia) [PROP, pregunta I3]: el mismo paralelo escrito una vez `MAT1002-X` y otra `MAT1002-01`; queda de servicio.
- `sin_hoja` (advertencia): falta Asignaturas⟨año⟩ o CursosYProfes; `sin_diccionario` (advertencia): la grilla no tiene las columnas `sigla` y `profesor` (no se pueden revisar las siglas).
- `paralelo_sin_clases` (advertencia): ProfesoresPorActividad nombra un paralelo que no tiene clases cargadas.
- `fecha_en_celda` (advertencia) fuera de las salas (Disponibilidad, `sigla`, encabezados): la celda queda vacía.
- Sin aviso [OBS]: las celdas de Curso que la normalización ignora (vacías, de 6 caracteres o menos, `CLAVE PROTEGIDA`, B-04) y las filas totalmente vacías. Las reservas (texto que empieza por «RESERV», V-21) no son clases: se cuentan en el resumen y las trata la RC4.

### Otras reglas
- **Orden de las revisiones de una clase** [PROP]: tipos de las 5 celdas → paralelo (`leer_paralelo`) → actividad. Se informa el primer problema.
- **Réplica** [OBS, R-CAT-04]: una clase en la columna de la sala réplica con el mismo paralelo que la sala real es réplica: no se revisan sus profesores ni entra en los choques.
- **Listas en `"v09"`.** Las listas del semestre se arman con `leer_paralelo`. El catálogo del modo antiguo no debe recibirlas (con `MAT1002-X` daría `MAT1002-0X`, que no calza con `MAT1002-01`): la 13b las usa solo después de la RC1b, de la que depende. Aviso del subagente que revisó PF_Io; anotado también en la ficha de la 13b.
- **Encabezados de MALLAS y ALUMNOS:** exactos (recortados), como `indice_columnas`, para que la predicción no falle después. El mensaje de error es el de la predicción.
- **Tipos en MALLAS** [PROP]: `Clave` texto; `Cr.`, `Semestre`, `prob_aprob` y las horas, número, vacío o texto con número (con coma decimal). En ALUMNOS, `opt_faltantes` igual. En Asignaturas, `Sem…` igual: el caso límite de la plantilla («el campo semestre contiene el nombre de un profesor») salta esa fila con aviso.
- **Componente G** [OBS en test.gs; PROP la hoja]: con la hoja `AprobacionAnterior`, se aplica `calcularProbAprobacion_` a la MALLAS importada (por fila, promedio de la aprobación de la clave y sus equivalentes de `Homologaciones` y `Se Dicta Homologable?` que tengan dato, con `Math.round(x·100)/100`; las filas sin dato no cambian) y `calcularParalelos_` a la hoja de asignaturas (columna `Paralelos ⟨año⟩`; si no está, aviso y no se escribe). Los cambios van a `informe.aprobacion`. El código antiguo pedía confirmación antes de escribir: aquí se aplican sobre la copia importada (pregunta 3).
- **Límites** [PROP]: 15 MB por archivo y 2 000 000 de celdas leídas (contadas antes de quitar las vacías; una fila vacía cuenta 1). Desde la revisión (H1), antes de abrir el archivo: 256 MiB de XML descomprimido (lo que declara el zip), 5 000 000 de elementos XML en total, 16 384 celdas por fila (las columnas de Excel) y nada de DTD ni entidades. Todo da `archivo_demasiado_grande` (413) o `archivo_ilegible` (422).

### Preguntas para Ignacio
1. ¿Se acepta la actividad con tilde o en otra forma («Cátedra», «Lab.»)? Hoy el catálogo solo reconoce las 4 palabras exactas en mayúsculas; propuesta [PROP]: no, se salta la clase con aviso, para no inventar equivalencias.
2. ¿De dónde salen la aprobación y los paralelos del semestre anterior? Propuesta [PROP]: una hoja `AprobacionAnterior` (`Sigla`, `Aprobación`, `Secciones`, `Paralelos`) en el mismo XLSX, que la coordinación arma con los datos del Navegador Académico.
3. G hoy pide confirmación antes de escribir en MALLAS. ¿Basta con mostrar los cambios en el informe (propuesta), o la interfaz debe pedir confirmación antes de usarlos?
4. Un bloque escrito en dos filas: ¿se cargan las dos (propuesta, con aviso) o se salta la segunda entera? **Decidido por el equipo (2026-12-17):** se cargan las dos y la grilla queda con **una sola fila para ese bloque** (ARQUITECTURA A14; lo hace la 13c). El aviso `bloque_repetido` sigue. Una reserva y una clase en la misma sala y bloque chocan al unir, con su aviso (H9).
5. (V-03, menor) Se sigue con la tabla de §9.1 como «su tabla».

### Preguntas para el equipo
- **P1.** Los encabezados reales de `Asignaturas⟨año⟩-⟨n⟩` no se vieron (HANDOFF §7.1 los da por letra). Propuesta: `Clave`, `Tipo`, `Nombre`, `Semestre`, `Carreras`, `Audiencias`. Confirmar con la copia local corriendo la prueba de la copia real.
- **P2.** ¿El límite de 15 MB y 2 000 000 de celdas sirve para la planilla real? (ALUMNOS trae unas 900 filas por réplica de PREDICCION; la grilla, 35 filas.)

## Criterios de aceptación
1. Dado `fixtures/importacion-a/planilla.xlsx`, cuando se importa, entonces la carga termina (`cargada`), el informe trae exactamente los avisos de la tabla del README del fixture (código, hoja y celda) y las hojas PREDICCION y «Tabla horarios» aparecen como no leídas.
2. Dado el mismo archivo, cuando se mira la grilla limpia, entonces no tiene fechas ni otros tipos, las clases saltadas tienen sus 5 celdas vacías y la fila con la fecha en Bloque no tiene clases; `construir_catalogo`, `leer_mallas`, `leer_alumnos` y `horas_de_mallas` la leen sin error.
3. Dado `FIN100-14-01`, `IER010-100` y `MAT1002-X` en la grilla, cuando se importa, entonces `clases` trae `FIN100-14`, `IER010` y `MAT1002-01` (de servicio) y `servicio` contiene `MAT1002-01`; `FIN100-1401` se salta con `paralelo_invalido` en su celda.
4. **Caso límite (V-03):** dado un semestre con el nombre de un profesor en Asignaturas2027-1, cuando se importa, entonces esa fila se salta con `tipo_invalido` en su celda y las demás asignaturas se cargan.
5. Dado un XLSX sin la hoja MALLAS o sin el encabezado `Bloque`, cuando se importa, entonces no se carga nada, la respuesta es 422 y el error dice qué hoja o encabezado falta.
6. Dado `AprobacionAnterior`, cuando se importa, entonces `prob_aprob` de MALLAS queda como lo calcula `calcularProbAprobacion_` en Node con los mismos datos.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest` (`test_importacion*.py`).
- Con el servidor (`.venv/Scripts/python -m uvicorn app.main:app`): `curl -F archivo=@../fixtures/importacion-a/planilla.xlsx http://127.0.0.1:8000/importar` → 200 con el informe del README del fixture.
- Copia real, solo en local (V-02): `IMPORTACION_COPIA_REAL=<ruta al XLSX> .venv/Scripts/python -m pytest tests/test_importacion_copia_local.py` → la carga termina sin errores que bloqueen. No se guarda ni se sube ningún resultado.

## Entrega
- **Código:** `backend/app/importacion/` (`libro.py`, `informe.py`, `horarios.py`, `hojas.py`, `listas.py`, `aprobacion.py`, `importar.py`; todos de menos de 400 líneas) y `POST /importar` en `backend/app/main.py`. `backend/motor/` no cambió.
- **Dependencias nuevas** (`backend/pyproject.toml`): `openpyxl`, `defusedxml` y `python-multipart`. El CI las instala con `pip install -e ".[dev]"`; `pruebas.yml` no cambió.
- **Datos inventados:** `fixtures/importacion-a/` (`generar.py`, `planilla.xlsx` reproducible, README con el informe esperado).
- **Pruebas:** `test_importacion.py` (informe exacto del fixture, grilla limpia, modo `"v09"`, listas, casos que bloquean; el motor lee las matrices), `test_importacion_aprobacion.py` (G a mano y en vivo con Node: `tools/paridad/cargar-test-gs.js` carga `test.gs` sin modificarlo), `test_importacion_api.py` (200, 422, 413) y `test_importacion_copia_local.py` (solo con `IMPORTACION_COPIA_REAL`). Criterios de aceptación 1 a 6 cubiertos.
- **INVENTARIO:** las 37 funciones de PF_Io «(revisar destino)» tienen destino (26 no migrar, 2 probadas aquí, 7 pendientes para la 13b o sin sesión, 2 con decisión pendiente); 6 lecturas (4 de PF_Io y 2 de PF_App) pasan de «no migrar» a «probada sin paridad en vivo»; `calcularProbAprobacion_` y `calcularParalelos_`, con paridad; los dos `actualizar…` de `test.gs`, no migrar.
- **Abierto:** preguntas 1 a 4 para Ignacio y P1, P2 para el equipo (arriba, y en HOJA-DE-RUTA). Las listas del semestre salen en `"v09"`: el catálogo del motor, todavía en modo antiguo, no debe usarlas hasta la RC1b.

## Revisión

**2026-12-15, revisión independiente (otro chat, sin memoria de la sesión).** Se revisó `git diff bd298cb` y los archivos nuevos de la rama `sesion-13a-importacion-xlsx`, contra la ficha de la 13a y de la 13b, este SPEC, HANDOFF §7.1, §9.1 y §10 y los originales (`pfListasSemestre_` y sus lecturas en PF_Todo.gs; `calcularProbAprobacion_` y `calcularParalelos_` en test.gs).

**Lo que se comprobó y está bien:**
- **Alcance:** `git diff --stat bd298cb -- backend/motor legacy tools/paridad/esperados` vacío. No arma el catálogo (solo las pruebas lo llaman). Los paralelos se leen siempre con `leer_paralelo(…, siglas)` (grilla, CursosYProfes y ProfesoresPorActividad); en `app/importacion/` no hay ningún llamado al modo por defecto.
- **Regla mixta de V-03:** se probaron, además de los casos del fixture, `__proto__`, `toString`, `hasOwnProperty` y `constructor` en Bloque (salto de la fila; el catálogo lee la grilla limpia sin error), un número en Bloque (`bloque_invalido`), un booleano en Día (`tipo_invalido`), un bloque repetido con la sala doble, `ParaleloInvalido`, `MAT1002-X` y siglas con guion pasadas como parámetro (también por el formulario de la API).
- **Tabla de §9.1:** cada fila tiene su caso en el fixture y en `AVISOS_A`, salvo las que bloquean, que tienen prueba aparte (`hoja_faltante`, `encabezado_faltante`, `archivo_ilegible`, `siglas_con_guion_invalida`). Se abrió el XLSX con openpyxl y las 28 celdas de `AVISOS_A` tienen el valor que dice el README del fixture (por ejemplo, MALLAS!E8 es una fecha, HorariosYSalas!C8 dice `constructor`, D38 `BBB2002-2` sobre D11 `CCC3003-1` en Ma 3 - 4, P13 `ANA PEREZ`, AprobacionAnterior!B5 1,5).
- **V-07:** el choque de ANA PEREZ (P13) es una advertencia y la carga termina.
- **Componente G:** `aprobacion.py` sigue a test.gs línea a línea (orden de `new Set`, `Math.round` con `redondear_js`, `trim` y `\s` de JS, `/^OII$/`, `!==`). Se comparó en vivo con Node, fuera de las pruebas, con entradas que ellas no cubren: booleanos en `prob_aprob` y en Carrera, una clave numérica (`123`), NBSP y BOM alrededor de la clave, homologaciones repetidas, `" 0.5abc"`, `"Infinity"`, `"1e-3"`, `-0`, `1e21`, un promedio que termina en ,5 y el encabezado con NBSP en «Paralelos 2026». Todo da igual, salvo dos diferencias del JSON y no del cálculo: `-0` frente a `0` y `Infinity` frente a `null`; FastAPI también escribe `null`. Las pruebas en vivo no pueden mandar `NaN` ni fechas por JSON, pero después de la validación no llegan a G.
- **Listas:** coinciden con `pfListasSemestre_` y sus lecturas (primera fila de cada clave, `sort()` en UTF-16, «OTRAS ESCUELAS» con la clave del paralelo o de `Clave`, semestre solo si tiene texto, `profesoresCursos` con la última fila). La hoja `Asignaturas⟨año⟩-⟨n⟩` se elige como `pfNombreHojaAsignaturas_` («>» estricto: con empate, la primera). El aviso de la ficha 13b es correcto; se completó (H11).
- **Seguridad:** openpyxl usa defusedxml (`openpyxl.DEFUSEDXML` es `True`; ahora lo exige una prueba); ALUMNOS sale sin RUT; el fixture solo tiene datos inventados (`ejemplo.invalid`); la prueba de la copia local imprime solo códigos y conteos; el backend no arma HTML, y la ficha 16a ya pide mostrar los textos sin `innerHTML`.
- **API:** 200, 422 y 413; multipart con `archivo` y `siglas_con_guion`; `datos` no viaja en la respuesta.
- **CI:** `pruebas.yml` instala con `pip install -e ".[dev]"`, que trae `openpyxl`, `defusedxml` y `python-multipart` desde `pyproject.toml`.
- **INVENTARIO:** el Resumen suma 537 y las transiciones cuadran (pendiente −34, con paridad +2, probada +8, no migrar +22, decisión pendiente +2). Las 8 «probada» tienen pruebas (`test_listas_del_semestre`, `test_hojas_opcionales`, `test_elegir_hoja_asignaturas`, `test_el_motor_lee_lo_importado`); las 2 «con paridad» de test.gs se comparan en vivo con Node.
- **Preguntas:** 1 a 4 y P1, P2 están marcadas [PROP] en el SPEC y como «con propuesta» en la HOJA-DE-RUTA; en el código no aparece ninguna como confirmada.

**Hallazgos**

| # | Gravedad | Dónde | Caso que falla | Qué se hizo / propuesta |
|---|---|---|---|---|
| H1 | Alta (seguridad) | `libro.py › abrir_libro` | El límite de celdas no protegía: (a) un XLSX de 7,6 KB con `<dimension ref="A1:XFD8000"/>` en MALLAS tardaba 6,8 s, y el tiempo crece con las filas (con 1 048 576 filas serían ~15 min por hoja), porque openpyxl rellena cada fila hasta la dimensión declarada y las celdas vacías no se contaban; (b) un XLSX de 95 KB con una fila de 3 000 000 de celdas en MALLAS tardaba 30 s, usaba 1,26 GB y **se cargaba**, porque openpyxl arma la fila entera en memoria y después la recorta; (c) con una parte que no es hoja (estilos, cadenas), openpyxl arma el árbol completo antes de cualquier límite | **Corregido** con prueba previa (`test_importacion_revision.py`): `revisar_paquete` revisa el zip antes de abrirlo (tope de lo descomprimido, expat sin árbol, sin DTD, tope de elementos y 16 384 celdas por fila), `reset_dimensions()` en cada hoja leída y las celdas se cuentan antes de recortar. Ahora (b) se rechaza en 0,0 s con 2 MiB y (a) tarda 0,02 s. Los topes nuevos son [PROP] (ver «Límites»): se suman a P2 |
| H2 | Media-baja | `libro.py › es_numero_o_vacio`, `tipo_permitido`; `horarios.py:194` | `float()` de Python aceptaba como número `"nan"`, `"inf"`, `"Infinity"`, `"1_000"`, `"١٢"` y `"1e999"`: con `"nan"` en `Cr.` la fila de MALLAS se cargaba sin aviso y la predicción la leía con el valor por defecto (`numero_` de JS da `NaN`). Un `1e999` en el XML (un `float` infinito) pasaba como tipo válido, también en Sala y Est. de la grilla | **Corregido** con prueba previa: texto numérico con dígitos ASCII (regla de `parseFloat` tras la coma) y finito; un `float` no finito es `tipo_invalido` |
| H3 | Menor | `listas.py:21` | `\d` de Python acepta dígitos de otros alfabetos y `$` calza antes de un salto de línea final: `"Asignaturas２０２７-１"` y `"Asignaturas2027-1\n"` se elegían; en JS no | **Corregido** con prueba previa (`[0-9]` y `\Z`) |
| H4 | Media (seguridad) | `main.py › importar` | El tope de 15 MB se mide cuando Starlette ya recibió el cuerpo entero y lo guardó en un archivo temporal: no impide subir 10 GB | Sin cambio en el código. Para la sesión de **Despliegue**: tope en el proxy (por ejemplo, `client_max_body_size 16m`) o un middleware que corte por `Content-Length` y por bytes leídos, y un tope de memoria por proceso |
| H5 | Media | `hojas.py › leer_mallas` (horas) | El SPEC acepta `"1,5"` en CATEDRA, AYUDANTIA, TALLER y LABORATORIO, pero `horas_de_mallas` lo lee con `Number` (JS) → 0, sin aviso (choca con V-03) | Pregunta **R1** para el equipo. Propuesta: una advertencia en esa celda, sin saltar la fila de MALLAS (que la predicción necesita) |
| H6 | Media | `listas.py › leer_asignaturas` (`Semestre`, tipo número) | Un semestre que no es número salta la asignatura entera: sus clases quedan `fuera_de_listas` y fuera de la simulación. Es lo que pide el criterio 4 con el nombre de un profesor, pero si la planilla real trae textos legítimos («Optativo», «5-6»), se pierden asignaturas enteras | Pregunta **R2** (junto con P1): mirarlo en la copia local. Propuesta: si hay textos legítimos, avisar sin saltar la fila |
| H7 | Baja | `importar.py › _aplicar_g`, `listas.py:23` | Con dos columnas «Paralelos 2025» y «Paralelos 2026», G escribe en la primera; test.gs fijaba «Paralelos 2026» | Pregunta **R3**. Propuesta: la de año mayor, o el año como parámetro |
| H8 | Baja | `horarios.py:111-115` | Una fila saltada conserva Día y Bloque. Con `constructor`, `toString` o `__proto__` en Bloque, `construir_recursos` sigue leyendo la Disponibilidad de esa fila con un id del prototipo (`"0function Object() { [native code] }"`), como el código antiguo (P-01). Hoy no rompe nada, pero para los recursos la fila no queda «saltada entera» | **R4**, **Respondida (2026-12-15, equipo):** sí, se vacían también Día y Bloque en la grilla limpia. Corregido en la 13b con prueba |
| H9 | Baja | `horarios.py › _leer_clase` | `sala_doble` no mira las reservas: una reserva en la primera fila y una clase en la fila repetida, en la misma sala y bloque, se cargan las dos sin aviso | Para la **RC4** (reservas, V-21) |
| H10 | Menor | `main.py › _siglas` | `siglas_con_guion=""` (el campo enviado vacío) deja la lista vacía y desactiva `FIN100-14` sin aviso | **R5**, **Respondida (2026-12-15, equipo):** sí, sin ninguna sigla vale la lista por defecto. Corregido en la 13b con prueba (el campo exactamente vacío ya lo resolvía FastAPI; fallaban los espacios y las comas) |
| H11 | Documentación | Ficha 13b, este SPEC | El aviso de la 13b solo nombraba las listas; también traen ids `"v09"` `clases`, `servicio`, `profesoresCursos` y `profesores_por_actividad`. El SPEC decía «6 lecturas de PF_Io», pero son 4 de PF_Io y 2 de PF_App | Corregido en la ficha 13b y en este SPEC |

**Preguntas nuevas para el equipo (con propuesta, nada resuelto en el código):** R1 (H5), R2 (H6), R3 (H7), R4 (H8), R5 (H10). R4 y R5 se respondieron y se implementaron el 2026-12-15 (Sesión 13b). P2 incluye ahora los topes de H1: confirmarlos con la copia local (`IMPORTACION_COPIA_REAL`), que debe seguir cargándose.

**Verificado al cerrar la revisión (Windows, Python 3.13, Node 26):** `cd backend && .venv/Scripts/python -m pytest`: 1085 pasan y 1 se salta (antes 1056; 29 pruebas nuevas en `test_importacion_revision.py`); `run-tests-pf.js` 292/0; `comparar-handoff.js` 112 cifras; `generar-esperados.js` sin cambios en `tools/paridad/esperados/`; `git diff --stat bd298cb -- backend/motor legacy tools/paridad/esperados` vacío.
