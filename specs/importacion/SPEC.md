# SPEC — Importación de datos del semestre

## Encargo
- **Funcionalidad y responsable:** importar los datos del semestre desde CSV o XLSX. Samuel Astudillo, con Claude Code.
- **Tarjeta del tablero:** pendiente (el tablero aún no existe).
- **Usuario, situación y decisión:** quien programa los horarios carga los datos del semestre (horario actual, demanda simulada, cursos, profesores y disponibilidad) para evaluar y mover clases. Necesita saber de inmediato qué filas no se pudieron leer y por qué, sin que la carga se caiga.
- **Estado:** borrador — pendiente de revisión con Ignacio.
- **Fecha y resultado de la revisión:** —

> **Todo el formato de este SPEC es una propuesta [PROP].** Ignacio no lo ha revisado (V-01 a V-04).
> - Mientras tanto, solo se implementa como un **adaptador provisional y aislado** (`backend/app/importacion/` y `backend/app/exportacion/`), que convierte los archivos en las estructuras del motor y nada más.
> - Ningún otro módulo depende del formato de archivo: si Ignacio lo cambia, solo se reescribe el adaptador.
> - Ninguna tarea de importación se marca como terminada hasta que este SPEC quede revisado.

## Comportamiento actual y cambio solicitado

**Hoy [OBS, NV]** (HANDOFF v2, «Fuentes actuales»; nada está contrastado con la planilla real, V-01):
- La app lee la hoja `HorariosYSalas` como una grilla:
  - una fila por bloque;
  - 5 columnas por sala (`Curso, Actividad, Profesores, Sala, Est.`);
  - en la fila 1, el nombre, la capacidad y las marcas de cada sala;
  - columnas de disponibilidad por bloque y un diccionario sigla ↔ profesor.
- Además lee:
  - `PREDICCION` (A:B, alumnos simulados × réplicas);
  - `Asignaturas<año>-<n>`;
  - `CursosYProfes`;
  - `MALLAS`.
- El catálogo se arma recorriendo la grilla por filas y luego por columnas de sala (R-CAT-01, R-CAT-03).

**Cambio [PROP]:** en lugar de leer la forma de la planilla, la web importa **tablas normalizadas**. Cada tabla puede venir como un archivo CSV o como una hoja de un mismo XLSX. La forma está basada en HANDOFF v2, «Importación», con estos cambios:
- **Orden explícito:** `bloques.fila_planilla` y `salas.columna_planilla` copian el orden de filas y de columnas de sala de la planilla original. El motor recorre las clases por (fila de su bloque, columna de su sala). Así reproduce R-CAT-03 sin depender del orden de las filas del archivo [PROP, decisión del equipo].
- **Réplicas de sala y bloques protegidos:** son columnas de `salas` y `bloques`. Hoy están en la configuración (`salasReplica`, `bloquesProtegidos`).
- **Estimación (Est.):** no se importa. Se calcula desde la fotografía como `Math.round(ocupación / R)` (R-GUA-04), igual que la app cuando regenera. En la planilla, la columna Est. de la grilla lee CursosYProfes!K, que la app escribe con ese cálculo [OBS: `pfEstimacionesPorFila_`, portada con paridad]. La vista previa de mover la usa para las salas libres.
- **Profesores:** van por paralelo en `paralelos.profesores`, como en CursosYProfes!H. La columna Profesores de la grilla lee ese valor [OBS: comentario de `pfAsignarProfesor`]. Por eso la importación lo copia en cada clase del paralelo.
- **Réplicas (R):** se indican al importar. El valor por defecto es 20 (V-11). No se validan contra PREDICCION (R-FOT-04, B-15).

**Fuera de esta entrega:**
- importar el XLSX con la forma actual de la planilla (V-02);
- generar PREDICCION en la web (V-04);
- leer `MALLAS` completa (solo se usan las horas de taller, para R-PRO-02);
- los correos de DIRECTORIO.

## Datos e interfaces

### Tablas del formato provisional [PROP]

Generalidades:
- Cada tabla llega como un CSV con su nombre (`clases.csv`), como una hoja de un XLSX (`clases`), o como un CSV dentro de un ZIP (el que produce la exportación).
- **CSV:**
  - Codificación UTF-8, con o sin BOM. Si no es UTF-8, se lee como Windows-1252 con un aviso.
  - Separador: coma, punto y coma o tabulador; se deduce del encabezado.
- **XLSX:** los números y los booleanos de las celdas se convierten a texto como se verían escritos (`3`, `true`).
- **Sí/no:** `true`, `verdadero`, `sí`, `si`, `x`, `1` o `false`, `falso`, `no`, `0`. Una celda vacía es «no».
- Los encabezados no distinguen mayúsculas.
- Todos los campos se leen como texto (B-22).
- Los ids de bloque se escriben como en la planilla («Lu 1 - 2»). También se acepta «Lu 1-2».
- La columna «Req.» indica si el campo es obligatorio: «Sí» = obligatorio, «—» = opcional.

**`bloques`** — los 35 bloques (5 días × 7)

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `bloque` | Sí | `Lu 1 - 2` | Día (Lu–Vi) + bloque (1 - 2 … 13 - 14) |
| `fila_planilla` | Sí | `3` | Entero. Orden de la fila en la planilla. Define el recorrido de R-CAT-03 |
| `protegido` | — | `false` | `true` = clave protegida de la Escuela (R-MOV-04). Hoy: `Ju 7 - 8` |

**`salas`**

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `sala` | Sí | `IBC 2-1` | Nombre único |
| `columna_planilla` | Sí | `3` | Entero. Orden de la columna «Curso» de la sala en la planilla |
| `capacidad` | — | `40` | Vacía = desconocida: siempre «cabe» y va al final de las que caben (B-09, R-MOV-07) |
| `genesis` | — | `false` | Marca GENESIS de la fila 1 |
| `tipo` | — | `PROPIA` | `PROPIA`, `POOL` (PISCIS) u otra. Informativo en v1 |
| `replica_de` | — | `IBC 2-C` | La sala es réplica de esa otra (R-CAT-04). Hoy: `IBC 2-B` → `IBC 2-C` |

**`asignaturas`** — lista del semestre (filtro de R-CAT-02)

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `clave` | Sí | `ICI1241` | |
| `nombre` | — | `Programación` | |
| `semestre` | — | `3` | Entero o vacío (V-03, caso límite) |
| `tipo` | — | `PROPIA` | |
| `carreras` | — | `ICI, INF` | |
| `horas_taller` | — | `2` | Horas de taller de MALLAS. Si es > 0, el paralelo «tiene taller» (R-PRO-02) |

**`paralelos`** — equivalente a CursosYProfes (filtro de R-CAT-02 y profesores)

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `paralelo` | Sí | `ICI1241-01` | Se normaliza con R-NOR-01 |
| `profesores` | — | `ANA, BETO` | Convención «A, B» de R-PRO-02 (V-10) |

**`clases`** — el horario: una fila por clase

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `paralelo` | Sí | `ICI1241-01` | Texto como en la celda Curso; se normaliza con R-NOR-01 (B-01 a B-03 tal cual, V-09) |
| `bloque` | Sí | `Lu 1 - 2` | Debe existir en `bloques` |
| `sala` | Sí | `IBC 2-1` | Debe existir en `salas` |
| `actividad` | Sí | `CATEDRA` | `CATEDRA`, `AYUDANTIA`, `TALLER` o `LABORATORIO` |
| `pide_a3` | — | `false` | Marca A3 de la celda Sala (R-EDI-04) |

**`profesores`** — diccionario sigla ↔ nombre (R-PRO-03)

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `sigla` | Sí | `A` | |
| `nombre` | Sí | `ANA` | Se compara con R-NOR-04 |
| `tipo` | — | `PLANTA` | `PLANTA` o `AGREGADO` (R-PRO-06) |

**`disponibilidad`** — una fila por sigla y bloque disponible

| Columna | Req. | Ejemplo |
|---|---|---|
| `sigla` | Sí | `A` |
| `bloque` | Sí | `Lu 1 - 2` |

Si no hay ninguna fila de disponibilidad, la disponibilidad no se valida (R-PRO-04, B-12).

**`prediccion`** — demanda simulada, ya calculada (V-04)

| Columna | Req. | Ejemplo | Notas |
|---|---|---|---|
| `alumno` | Sí | `1` | Correlativo; el orden de las filas es el de PREDICCION (HANDOFF v2, «Requisitos de paridad Python ↔ JS») |
| `asignaturas` | Sí | `ICI1241, MAT1002` | Se normaliza con R-NOR-02 (B-01 tal cual) |

### Qué produce el adaptador

- Un `DatosSemestre`, la estructura del motor (`backend/motor/dominio/modelo.py`), que no conoce columnas ni archivos.
- Un **informe de importación**: una lista de `{archivo, fila, columna, motivo, gravedad}`, con `gravedad` = `bloquea`, `rechaza fila` o `aviso`. La fila se cuenta como en una planilla: la 1 es el encabezado. En un XLSX, el archivo se informa como «libro.xlsx › hoja».

Ejemplo de informe (datos inventados):

```json
[{"archivo": "clases.csv", "fila": 7, "columna": "bloque", "motivo": "Bloque desconocido: «Sa 1 - 2»", "gravedad": "rechaza fila"},
 {"archivo": "salas.csv", "fila": 4, "columna": "capacidad", "motivo": "Sala sin capacidad: se trata como «cabe siempre» (B-09)", "gravedad": "aviso"}]
```

### Quién produce y quién consume

- Produce: `backend/app/importacion/`:
  - `lectores.py`: CSV, XLSX y ZIP, registrados por extensión; no conocen las columnas.
  - `formato_prop.py`: las columnas y la conversión.
  - `fuente.py`: implementa el puerto.
- Consume: el caso de uso `ImportarDatos` de `backend/motor/aplicacion/`, a través del puerto `FuenteDatosSemestre`.
- La exportación (`backend/app/exportacion/`) escribe las mismas tablas, de modo que un horario exportado se puede volver a importar.

## Funciones antiguas que cubre

El adaptador **reemplaza** la lectura de la grilla de la planilla; estas funciones no se portan tal cual [PROP]:
- `pfColumnasDeSala_`, `pfValidarColumnas_`, `pfLetraColumna_`: la forma de 5 columnas por sala.
- `pfColumnasReplica_`: pasa a `salas.replica_de`.
- `pfIdsBloques_`: pasa a `bloques.protegido`.
- `pfSalas_`, solo su lectura de la fila 1: nombre, capacidad y marcas.
- `pfBuscarColumna_`, `pfSepararIniciales_`: columnas de disponibilidad.
- `pfDatosApp`, solo su lectura de las hojas.

La lógica que sí se porta al motor (normalización, filtros de R-CAT-02, réplica de R-CAT-04, orden de R-CAT-03) está en `specs/prototipo-v1/SPEC.md`.

## Reglas y decisiones abiertas

### Preguntas para Ignacio, con el supuesto que usamos mientras tanto

| Id | Pregunta | Supuesto por defecto [PROP] |
|---|---|---|
| V-01 | Contrastar las fuentes de HANDOFF v2, «Fuentes actuales», con la planilla real; significado de CursosYProfes!I, R, S y T | No se importan I, R, S ni T. Todo lo demás se basa en lo deducido del código [NV] |
| V-02 | ¿Archivos normalizados, XLSX con la forma actual de la planilla, o ambos? | Solo las tablas normalizadas de este SPEC, en CSV o como hojas de un XLSX |
| V-03 | ¿Qué errores bloquean y cuáles avisan? (incluye «semestre con el nombre de un profesor») | La tabla de clasificación de abajo |
| V-04 | ¿PREDICCION se importa ya hecha, o la web también la genera? | Se importa ya calculada (tabla `prediccion`) |
| Orden | ¿Está bien que el orden de R-CAT-03 venga explícito en `bloques.fila_planilla` y `salas.columna_planilla`, en vez de depender del orden de las filas del archivo? | Sí. Una clase movida toma el orden de su nuevo lugar (bloque y sala) |
| R | ¿R se indica al importar o se calcula desde la predicción? (V-11) | Se indica al importar; por defecto 20 |
| Est. | ¿La estimación por paralelo se calcula siempre desde la fotografía, o se importa? | Se calcula (`Math.round(ocupación / R)`, R-GUA-04) |

### Clasificación propuesta de problemas [PROP] (basada en HANDOFF v2, «Importación»; V-03)

| Situación | Gravedad | Qué ve el usuario | Qué sigue disponible |
|---|---|---|---|
| Falta una tabla obligatoria (`bloques`, `salas`, `clases`, `prediccion`) o una columna obligatoria | **Bloquea** | El archivo y la columna que faltan | Nada: no se crea el escenario |
| Bloque, sala o actividad desconocidos en `clases` | Rechaza la fila | Archivo, fila, columna y valor | El resto de la carga |
| Dos clases en la misma sala y bloque | Rechaza la segunda fila | Las dos filas | El resto (se conserva la primera) |
| Paralelo o asignatura fuera de `paralelos` o `asignaturas` | Aviso | Queda excluido de la simulación, como en R-CAT-02 | Todo |
| Profesor sin sigla en `profesores` | Aviso | «Disponible siempre» (R-PRO-04, B-10) | Todo |
| Sala sin capacidad | Aviso | «Cabe siempre» (B-09) | Todo |
| Un número con texto (por ejemplo, el nombre de un profesor en `semestre` o `capacidad`) | Rechaza la fila, con aviso | Archivo, fila, columna y valor | El resto de la carga |
| Fila de `prediccion` sin ninguna asignatura del catálogo | Aviso agregado (cuántas) | El alumno queda sin carga y no cuenta (R-FOT-02) | Todo |
| Valor repetido donde debe ser único (bloque, sala, clave, paralelo, sigla) | Rechaza la fila repetida | La fila donde ya estaba | El resto (se conserva la primera) |
| `replica_de` que no nombra otra sala de la tabla | Rechaza la fila | Archivo, fila y valor | El resto |
| Faltan bloques de los 35 | Aviso | Cuáles faltan | Todo |
| Tabla o columna desconocida, archivo con otra extensión | Aviso | Se ignora | Todo |
| Sigla de `disponibilidad` que no está en `profesores` | Aviso | Archivo, fila y sigla | Todo |
| Archivo XLSX o ZIP dañado, o ZIP de más de 50 MB descomprimido | **Bloquea** | El archivo | Nada |

Ninguna fila inválida hace caer la importación: el adaptador nunca lanza una excepción por el contenido de un archivo.

### Preguntas nuevas, surgidas al implementar [PROP]

| Pregunta | Supuesto que usamos |
|---|---|
| ¿Los profesores de un paralelo pueden ser distintos en cada clase (por ejemplo, otra persona en la ayudantía)? La grilla lo permite si alguien escribe sobre la fórmula | Son por paralelo (`paralelos.profesores`), como CursosYProfes!H |
| Al exportar a CSV, un texto que empieza con `=`, `+`, `-` o `@` podría ejecutarse como fórmula al abrirlo en Excel | En el XLSX se escribe siempre como texto. En el CSV se escribe tal cual, para que vuelva a importarse igual; los datos son del propio usuario |
| Si no se importaron `asignaturas` ni `paralelos`, ¿la exportación debe escribirlas? | No: una tabla vacía activaría los filtros de R-CAT-02 al volver a importar |

## Criterios de aceptación

1. **Normal.** Dado `fixtures/escenario-demo/` en CSV, cuando se importa con R = 20, entonces:
   - se crea el escenario;
   - el informe solo trae el aviso de la sala sin capacidad («Lab D-1», B-09);
   - el `DatosSemestre` es idéntico al de `fixtures/escenario-demo/escenario.json`.
2. **XLSX.** Dado el mismo escenario como un XLSX con una hoja por tabla, cuando se importa, entonces el resultado es idéntico al del caso 1.
3. **Fila inválida.** Dado un `clases.csv` cuya fila 7 tiene el bloque «Sa 1 - 2», cuando se importa, entonces el informe dice `clases.csv, fila 7, bloque, Bloque desconocido` con gravedad «rechaza fila», y el resto se importa.
4. **Caso límite (V-03).** Dado un `asignaturas.csv` cuyo campo `semestre` contiene «ANA PÉREZ» en la fila 5, cuando se importa, entonces la fila 5 se rechaza con el aviso «semestre no es un número: «ANA PÉREZ»», y la importación sigue [PROP, pendiente de V-03].
5. **Falta una columna.** Dado un `clases.csv` sin la columna `sala`, cuando se importa, entonces no se crea el escenario y se informa «clases.csv: falta la columna sala».
6. **Orden independiente del archivo.** Dado el escenario B con las filas de `clases.csv` desordenadas, cuando se importa, entonces el catálogo (orden de `paralelos` y `cursoParalelos`) y la fotografía PF1 son los mismos que con las filas en orden.
7. **Ida y vuelta.** Dado un escenario importado y con una clase movida, cuando se exporta y se vuelve a importar, entonces se obtienen los mismos datos.

## Verificación de punta a punta

1. Iniciar el backend y el frontend («Cómo correrla en local» en el README).
2. En la pantalla de importación, elegir los archivos de `fixtures/escenario-demo/` y R = 20.
3. Comprobar que el informe está vacío y que la grilla muestra las mismas cifras que la prueba de paridad del demo.
4. Repetir con un archivo con la fila 7 dañada y comprobar el informe del criterio 3.

## Entrega

- **Comprobaciones (2026-12-09):**
  - `backend/tests/test_importacion.py` cubre los criterios 1 a 6, además de CSV con punto y coma en Windows-1252, clase repetida, paralelo fuera de la lista, archivos ilegibles, bloque sin espacios y celdas de XLSX.
  - `backend/tests/test_exportacion.py` cubre el criterio 7 en CSV (ZIP) y XLSX.
  - La paridad del demo contra legacy/ está en `backend/tests/test_demo.py`.
- **Estado:** provisional. Pendiente de esta revisión; no se marca como terminada (punto 2d del encargo).
- Diferencias pendientes: todo el formato, hasta la revisión con Ignacio.
- Revisó: —
