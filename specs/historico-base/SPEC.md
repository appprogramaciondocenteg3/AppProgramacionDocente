# SPEC — base histórica: archivo, esquema y archivar un escenario

## Encargo
- Funcionalidad y responsable: guardar en una base de datos el escenario de un periodo, para consultarlo después con SQL. Sofía, con Claude Code.
- Sesión: **BD1 · Base histórica: archivo, esquema y archivar un escenario** (`docs/sesiones/BD1.md`). Tipo: API (`backend/app/historico/`). El motor no se toca.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un administrador cierra la programación de un periodo y la archiva. Después compara periodos: quién dictó qué, qué salas se usan y qué se predijo.
- Estado: **implementado.** Sofía aprobó el plan el 2026-12-23.
- Revisada el 2026-12-23: ver «Revisión», al final.

Marcas: **[CONF]** lo confirmó Ignacio; **[OBS]** se ve en el código; **[PROP]** es propuesta de esta sesión, no decisión de Ignacio.

## Comportamiento actual y cambio solicitado

**App antigua [OBS]:** no guarda periodos anteriores. **App nueva [OBS]:** cada escenario es un archivo JSON (A11) y no se puede consultar uno contra otro.

**Cambia:** Ignacio pidió una base para consultar por semestre, con SQL [CONF, V-25]. Es SQLite, en un archivo aparte [equipo, A19]. Esta sesión crea `datos.db` y la ruta para archivar un escenario.

## 1. Esquema de `datos.db`

17 tablas, cada una con su vista. **La tabla lleva el prefijo `t_` y la vista el nombre limpio** [PROP]: `t_salas` tiene todas las cargas y `salas`, solo la vigente de cada periodo. Así, quien escribe el nombre natural no duplica cifras por olvidar el filtro. En la vista, la columna `periodo` reemplaza a `carga`; las demás son iguales.

- Todas las tablas son `STRICT`. En todas, salvo `t_cargas`, `carga` es la primera parte de la clave y apunta a `t_cargas.id`, directamente o a través de otra tabla.
- «Sí/no» es 1 o 0. Una cifra que no existe queda en `NULL` o sin fila, nunca en 0.
- «Por réplica» quiere decir ya dividido por R: son alumnos esperados, con decimales. Se divide una sola vez, al volcar.

### La carga

**`t_cargas`** — una por cada vez que se archiva. Clave: `id`. Un índice único deja **una sola vigente por periodo**.

| Columna | Qué es | Unidad |
|---|---|---|
| `id` | Número de la carga; no se reutiliza | |
| `periodo` | `AAAA-N` | |
| `vigente` | sí/no (la vista no la trae: siempre es 1) | |
| `archivada` | Cuándo se archivó | fecha y hora UTC |
| `escenario`, `version_escenario` | De qué escenario salió, y su versión | |
| `importado` | Cuándo se importó la planilla | fecha y hora UTC |
| `huella_archivo` | sha256 del XLSX; `NULL` en los escenarios anteriores a esta sesión | |
| `hoja_asignaturas` | «Asignaturas2027-1»; `NULL` si no vino | |
| `replicas` | R; `NULL` si no hay predicción | réplicas de la simulación |
| `horas_por_bloque` | De la configuración; `NULL` si no se fijó | horas por bloque |

**`t_parametros`** — con qué se calculó. Clave: (`carga`, `grupo`, `clave`). `grupo` es `configuracion` o `prediccion`; `valor` es texto (JSON si no era texto). Los ingresos van uno por fila: `INGRESOS.ICI`. La unidad de cada parámetro es la de HANDOFF §7.4 y la pantalla Predicción.

### El horario

**`t_bloques`** — los bloques que tiene la grilla. Clave: (`carga`, `bloque`).

| Columna | Qué es | Unidad |
|---|---|---|
| `bloque` | 0 a 34 (`día·7 + bloque`) | identificador |
| `etiqueta`, `dia` | «Lu 1 - 2», «Lu» | |
| `protegido` | sí/no: clave protegida | |

**`t_salas`** — clave: (`carga`, `columna`).

| Columna | Qué es | Unidad |
|---|---|---|
| `columna` | La columna «Curso» de la sala en la planilla, **contando desde 1** (D = 4) | identificador |
| `nombre` | Como viene. Puede repetirse; sin nombre, el que le pone el motor («Sala 3») | |
| `nombre_visible` | El que muestra la app: numerado si se repite («PISCIS 2») | |
| `nombre_busqueda` | En mayúsculas y con espacios simples. Sirve para buscar, no es clave | |
| `capacidad` | `NULL` si no se conoce | alumnos |
| `genesis`, `tipo_de_sala` | sí/no; `tipo_de_sala`: es un tipo («Tipo Sala») y no una sala concreta | |
| `replica_de` | La `columna` de la sala real, si es réplica. Apunta a `t_salas` | |

**`t_celdas`** — todo lo que ocupa una sala en un bloque. Clave: (`carga`, `bloque`, `columna`). Apunta a `t_bloques` y `t_salas`. Una sala está libre si no tiene fila aquí.

| `tipo` | Qué es |
|---|---|
| `clase` | Tiene su fila en `t_clases` |
| `reserva` | «RESERV…» (V-21) |
| `fuera_de_listas` | Asignatura o paralelo que no está en las listas del semestre |
| `invalida` | Paralelo mal escrito. La importación ya lo salta con aviso y deja la celda vacía: solo aparece en un escenario guardado de otra forma |
| `otra` | Lo demás, como la clave protegida |

Ningún tipo guarda el texto de la celda.

**`t_clases`** — clave: (`carga`, `bloque`, `columna`), que apunta a `t_celdas`. Columnas: `paralelo` (apunta a `t_paralelos`), `actividad`, `replica` (sí/no: copia de la clase de la sala real) y `pide_a3` (sí/no: se hace en A3, no en esa sala).

### Asignaturas y paralelos

**`t_asignaturas`** — clave: (`carga`, `asignatura`). Todas las que nombra la carga: listas, horario, tabla de profesores y predicción. Columnas: `nombre`, `semestre_malla` (texto, como viene), `tipo` y `en_lista` (sí/no: está en las asignaturas del semestre).

**`t_mallas`** — clave: (`carga`, `malla`). `malla` es el código (`ICI_`) y `carrera`, la carrera a la que pertenece (`ICI`).

**`t_asignatura_mallas`** — clave: (`carga`, `asignatura`, `malla`). Las carreras que declara la hoja de asignaturas. Apunta a las dos anteriores.

**`t_paralelos`** — clave: (`carga`, `paralelo`), con el id completo (`AAA1001-01`). Columnas: `asignatura` (apunta a `t_asignaturas`), `numero` (el que se muestra: «1»), `de_servicio` y `en_horario` (sí/no; un paralelo puede estar en CursosYProfes y no tener clases).

### Profesores

**`t_profesores`** — clave: (`carga`, `profesor`), con el nombre comparable. Columnas: `nombre` (la primera escritura que aparece) y `tipo` (`PLANTA`, `AGREGADO` o `NULL`).

**`t_profesor_siglas`** — clave: (`carga`, `sigla`). Apunta a `t_profesores`. Un profesor puede tener dos.

**`t_clase_profesores`** — quién dicta **cada clase**. Clave: (`carga`, `bloque`, `columna`, `profesor`). Apunta a `t_clases` y `t_profesores`. **Los bloques se cuentan con esta tabla.** Sin filas para réplicas ni ayudantías (R-PRO-01, R-CAT-04).

**`t_actividad_profesores`** — la tabla de V-10. Clave: (`carga`, `paralelo`, `actividad`, `profesor`). `origen`: `deducida`, `hoja` o `editada`. Apunta a `t_paralelos` y `t_profesores`. No sirve para contar bloques: con dos cátedras de profesores distintos, nombra a los dos para la actividad.

### Predicción

Sin predicción, estas tres tablas no tienen filas para esa carga.

**`t_prediccion_asignaturas`** — clave: (`carga`, `asignatura`). Una fila por asignatura, aunque esté en varias mallas.

| Columna | Qué es | Unidad |
|---|---|---|
| `sin_homologar` | La toman con su propia sigla («Total sin HOM») | alumnos por réplica |
| `homologando` | La toman como reemplazo de otra («HOM») | alumnos por réplica |
| `reprueban` | La reprueban | alumnos por réplica |
| `maximo_real` | `max_real`: cuántos podrían tomarla | **alumnos reales; nunca se dividió por R** |

**`t_prediccion_mallas`** — clave: (`carga`, `asignatura`, `malla`). `semestre_malla` es el número de semestre; `alumnos`, los de esa malla que la toman, en **alumnos por réplica**.

**`t_prediccion_paralelos`** — clave: (`carga`, `paralelo`). `alumnos`: ocupación de la fotografía dividida por R, sin redondear, en **alumnos por réplica**. Un paralelo del horario al que no llega nadie tiene 0. Si su asignatura no se predijo (no tiene fila en `t_prediccion_asignaturas`), el paralelo tampoco tiene fila: no hay cifra con qué comparar. En eso difiere de la app, que ahí muestra 0.

## 2. Los seis ejemplos de consulta de Ignacio (V-25, punto 10)

Las pruebas leen estas consultas de aquí y las corren con `fixtures/importacion-a` archivada dos veces en el mismo periodo.

| # | Ejemplo | Quién lo responde | Qué falta |
|---|---|---|---|
| 1 | Quién cursa una asignatura por segunda vez o más | **BD2** | Los alumnos por periodo, con su RUT y lo que cursan. Se une por `periodo` y `asignatura` |
| 2 | Quién cursaba el semestre pasado, no aparece en este y no ha egresado | **BD2** | Lo mismo, en dos periodos, y cómo se sabe que alguien egresó (Histórico 6) |
| 3 | Cuántos alumnos tuvo cada asignatura y paralelo, y cuánto se alejó de la predicción | **BD1 la predicción** (3a, 3b); **BD2 los reales** | Los alumnos que tuvo cada paralelo (Histórico 7). Se unen por `periodo`, `asignatura` y `paralelo` |
| 4 | Qué asignaturas y cuántas horas dictó cada profesor | **BD1** (4) | Nada. Las horas salen en `NULL` si no se fijó `horasPorBloque` |
| 5 | Qué salas y bloques se usan más y cuáles quedan libres | **BD1** (5a, 5b, 5c) | Nada |
| 6 | Quién está por egresar y qué le falta | **BD2** | Las asignaturas no aprobadas y los optativos que faltan de cada alumno, y la regla de egreso (Histórico 6) |

**3a. Predicción por asignatura**

```sql
SELECT a.periodo, a.asignatura, a.nombre, p.sin_homologar + p.homologando AS alumnos_predichos
FROM prediccion_asignaturas p JOIN asignaturas a USING (periodo, asignatura)
ORDER BY a.periodo, a.asignatura;
```

**3b. Predicción por paralelo**

```sql
SELECT q.periodo, q.asignatura, q.paralelo, p.alumnos AS alumnos_predichos
FROM prediccion_paralelos p JOIN paralelos q USING (periodo, paralelo)
ORDER BY q.periodo, q.paralelo;
```

**4. Asignaturas y horas de cada profesor.** Un laboratorio en dos salas del mismo bloque cuenta una vez (B-07). Son horas **semanales** (pregunta 1). No cuenta las clases fuera de las listas del semestre, igual que la carga de la app.

```sql
SELECT r.periodo, r.nombre AS profesor, a.asignatura, a.nombre AS asignatura_nombre,
       COUNT(DISTINCT c.paralelo || '|' || c.actividad || '|' || c.bloque) AS bloques_semanales,
       COUNT(DISTINCT c.paralelo || '|' || c.actividad || '|' || c.bloque) * g.horas_por_bloque AS horas_semanales
FROM clase_profesores cp
JOIN clases c USING (periodo, bloque, columna)
JOIN paralelos q USING (periodo, paralelo)
JOIN asignaturas a USING (periodo, asignatura)
JOIN profesores r USING (periodo, profesor)
JOIN cargas g USING (periodo)
GROUP BY r.periodo, r.profesor, a.asignatura
ORDER BY r.periodo, r.profesor, a.asignatura;
```

**5a. Salas más usadas.** Sin las réplicas. `bloques_con_clase` descuenta las reservas y las clases que se hacen en A3.

```sql
SELECT s.periodo, s.columna, s.nombre_visible AS sala,
       COUNT(x.bloque) AS bloques_ocupados,
       COUNT(c.bloque) FILTER (WHERE c.pide_a3 = 0) AS bloques_con_clase,
       (SELECT COUNT(*) FROM bloques b WHERE b.periodo = s.periodo) AS bloques_de_la_semana
FROM salas s
LEFT JOIN celdas x USING (periodo, columna)
LEFT JOIN clases c USING (periodo, bloque, columna)
WHERE s.replica_de IS NULL
GROUP BY s.periodo, s.columna
ORDER BY s.periodo, bloques_ocupados DESC, s.columna;
```

**5b. Bloques más usados**

```sql
SELECT b.periodo, b.bloque, b.etiqueta, COUNT(x.columna) AS salas_ocupadas
FROM bloques b
LEFT JOIN (SELECT x.* FROM celdas x JOIN salas s USING (periodo, columna) WHERE s.replica_de IS NULL) x
  USING (periodo, bloque)
GROUP BY b.periodo, b.bloque
ORDER BY b.periodo, salas_ocupadas DESC, b.bloque;
```

**5c. Salas y bloques libres.** Sin la clave protegida. Con ella, da lo mismo que «salas libres» de la app.

```sql
SELECT b.periodo, b.etiqueta, s.nombre_visible AS sala, s.capacidad
FROM bloques b JOIN salas s USING (periodo)
WHERE s.replica_de IS NULL AND b.protegido = 0
  AND NOT EXISTS (SELECT 1 FROM celdas x
                  WHERE x.periodo = b.periodo AND x.bloque = b.bloque AND x.columna = s.columna)
ORDER BY b.periodo, b.bloque, s.columna;
```

Resultado con `importacion-a` (4 réplicas y 1,5 horas por bloque), que las pruebas exigen: ANA PEREZ, 2 bloques y 3 horas de AAA1001, y 1 bloque y 1,5 horas de BBB2002; IBC 2-C, 10 bloques ocupados de 32 y 8 con clase; 73 combinaciones libres (76 con la clave protegida).

## 3. Decisiones de esta sesión

Todas son **[PROP]** de la BD1. Ninguna es decisión de Ignacio.

| Tema | Propuesta | Por qué |
|---|---|---|
| **Histórico 1:** qué es «lo histórico» | El escenario tal como está (con las ediciones), cuando un administrador lo archiva para un periodo. Se puede archivar el actual y volver a archivarlo | Cada importación crea un escenario y nada los borra: archivarlas todas llenaría el histórico de pruebas |
| **Histórico 2:** con qué se habla con SQLite | `sqlite3` de Python, con `PRAGMA user_version` | Es lo que ya usa `app.db`, no agrega dependencias y la consola (BD3) necesita el autorizador de `sqlite3` |
| **Histórico 3:** qué entra del DIRECTORIO | Solo el tipo, y solo de quienes ya aparecen en el horario, en la tabla de profesores o en la de siglas. Ni el correo ni la gente que solo está en el DIRECTORIO | El correo es un dato personal y la consola muestra todo lo que hay |
| **Clave del profesor** | (`carga`, `nombre_comparable(nombre)`): sin tildes, en mayúsculas y con espacios simples. Las siglas, en su tabla | Une «PÉREZ» con «PEREZ» y a quien tiene dos siglas. **Costo:** dos personas con el mismo nombre quedan juntas. La pantalla Profesores sí separa por tilde, así que ahí las cifras pueden diferir |
| **Numeración de la sala** | La que cuenta **desde 1**, la de `datos["salas"]` | Es la columna que se ve en la planilla (D = 4) y la que la API ya usa para la sala de destino. La del catálogo, desde 0, se convierte en un solo lugar, al volcar |
| **Fotografía desactualizada** | **Se rechaza** con 409 `fotografia_desactualizada`, y se pide regenerarla | Se arregla con un botón que ya existe. Volcar sin ocupación dejaría un hueco en el histórico que nadie vería hasta años después |
| Escenario sin predicción | Se archiva, sin cifras y con `replicas` en `NULL` | Un periodo antiguo puede tener solo horario |
| Periodo que no calza con «AsignaturasAAAA-N» | 422 `periodo_no_calza`. Sin esa hoja, vale el que se da | Archivar en el periodo equivocado reemplaza al vigente |
| Forma del periodo | `AAAA-1` o `AAAA-2` | Un «2027-7» por error quedaría para siempre: no hay cómo borrar una carga (pregunta 2) |
| Quién archivó | No se guarda | En `datos.db` no van cuentas ni correos (pregunta 3) |
| Malla y carrera | `ICI_` pertenece a `ICI`, e `INF_` a `INF`; cualquier otro código es su propia carrera | Una consulta por carrera no los separa sin avisar (pregunta 4) |
| Cuándo se abre `datos.db` | Al primer uso, no al arrancar. La carpeta sí se revisa al arrancar | `actualizar.sh` vuelve a la versión anterior si algo falla. Con un esquema ya más nuevo, esa versión no arrancaría y caería toda la app por el histórico |

## 4. Lo que queda fuera de la base, y por qué

| Qué | Por qué |
|---|---|
| Correos (DIRECTORIO, cuentas, `autorizadoPor`) | Dato personal; la consola muestra todo (A19, regla 1) |
| Cuentas, sesiones y consultas guardadas | Son de `app.db`, que esta sesión no abre |
| El informe y los avisos de importación | Copian el texto de las celdas (specs/escenario, pregunta 8) |
| El texto de las celdas ocupadas que no son clases | Es texto libre: puede traer cualquier cosa. Queda el tipo |
| RUT, promedio, año de ingreso y la hoja ALUMNOS | Son de la BD2. El RUT vive solo en su tabla (V-26) |
| Las asignaciones y la fotografía por alumno simulado | No son personas y pesan mucho; queda la ocupación por paralelo |
| La hoja AprobacionAnterior y `datos["aprobacion"]` | La importación ya la aplicó sobre MALLAS y no conserva la hoja |
| La hoja MALLAS (prerrequisitos, créditos, aprobación) | Ningún ejemplo la pide. Queda la malla de lo que se predice |
| La hoja `ProgramacionEnNavegador` | La importación no la lee (V-18, Histórico 7) |
| Los cambios aplicados, sus excepciones y la pila de deshacer | Es el camino, no el resultado, y nombra a quien autorizó |
| La disponibilidad de los profesores | Ningún ejemplo la pide y es sensible |
| La matriz de co-ocurrencia y el texto de la predicción | Ningún ejemplo los pide |
| La celda «Est.», las audiencias y las horas por tipo de MALLAS | La primera es derivada (V-22); las otras no las pide ningún ejemplo |
| El origen de una actividad que se corrigió para dejarla sin profesor | La tabla es por profesor: sin profesor no hay fila |

**Límites conocidos.** Lo que la importación saltó con aviso (una celda mal escrita, una fila sin bloque) no está en el escenario: en el histórico esa sala figura libre, como en la app. Y el nombre de un profesor es lo que diga la celda Profesores. Si alguien escribe ahí un correo, se guarda como nombre.

## Datos e interfaces

Dos rutas, solo para administradores: nacen cerradas para el lector (13d). En el servidor llevan delante `/api`.

`POST /historico/cargas`, con `{"escenarioId": "…", "version": 3, "periodo": "2027-1"}`, responde 201:

```json
{"carga": 2, "periodo": "2027-1", "reemplaza": 1, "conPrediccion": true, "filas": {"salas": 4, "clases": 16}}
```

`GET /historico/cargas` responde `{"cargas": [{"carga": 2, "periodo": "2027-1", "vigente": true, "archivada": "…", "escenarioId": "…", "version": 3, "conPrediccion": true}]}`. No estaba en la ficha [PROP]: sin ella, no hay cómo ver qué se archivó hasta la consola.

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401, 403 | los de la 13d | Sin sesión; con una cuenta de lector |
| 404 | `escenario_no_encontrado` | |
| 409 | `version_desactualizada`, `escenario_ocupado` | Los de siempre: se archiva lo que se vio |
| 409 | `fotografia_desactualizada` | |
| 422 | `periodo_invalido`, `periodo_no_calza` | |
| 422 | `bloque_repetido` | Un escenario anterior a A14 con dos clases en la misma sala y bloque: hay que importarlo de nuevo |
| 500 | `historico_ilegible` | `datos.db` no se puede leer o escribir, o es de una versión más nueva |
| 503 | `sin_base` | Falta `BD_RUTA`. **Ya lo responde la guardia de la 13d** para toda la API: no hace falta otro código |
| 503 | `sin_carpeta` | Falta `ESCENARIOS_DIR` |

**Cómo se escribe:** el candado del escenario impide que cambie mientras se vuelca. Todo va en una transacción: se marca la anterior como no vigente, se insertan las filas, se corre `foreign_key_check` y se confirma. Con cualquier error no queda nada escrito y el escenario no cambia: archivar solo lo lee.

**La huella:** `main._importar` calcula el sha256 y viaja en `importacion["huella"]`, una clave opcional que no cambia el formato del escenario ni sale en ninguna respuesta.

**Archivos nuevos**, en `backend/app/historico/`: `esquema.py` (tablas y vistas), `descripcion.py` (qué es cada columna y su unidad; la usará la BD3), `base.py` (conexión y versiones), `volcado.py` (del escenario a las filas), `servicio.py` y `rutas.py`.

**Archivos que cambian fuera de esa carpeta:** `app/main.py` (la huella e instalar las rutas), `app/importacion/importar.py` (un campo opcional en el resultado) y `app/escenarios/servicio.py` (guardar la huella al crear). `deploy/` y `.gitignore` no cambian: `BD_RUTA` ya está.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas

- **Obligatorias:** todo cuelga de una carga; una vigente por periodo; cada cifra con su unidad y dividida una sola vez; nada que un administrador no pueda ver entero (A19).
- **Preguntas que deja.** Ninguna frena la sesión:
  1. (Ignacio) «Cuántas horas dictó por semestre»: ¿sirven las horas semanales, como la carga de V-19, o quiere el total del semestre? Para el total falta el número de semanas.
  2. (Equipo) ¿Cómo se quita una carga archivada por error en un periodo? Hoy solo se reemplaza. Y si hay un tercer periodo en el año (verano), ¿cómo se escribe?
  3. (Equipo) ¿Hay que registrar quién archivó? Iría en `app.db`.
  4. (Ignacio) ¿`INF_` es la misma carrera que `INF`, con un plan anterior, como `ICI_` e `ICI`?

## Criterios de aceptación

Las trampas de la ficha, una prueba cada una:

| # | Dado… | Entonces… |
|---|---|---|
| T1 | dos salas con el mismo nombre y una sin nombre | son tres filas, con `nombre_visible` distinto |
| T2 | una clase en la columna D | `columna` es 4 en `salas`, `celdas` y `clases`; la réplica apunta a la columna de su sala real |
| T3 | una fila que apunta a una sala que no existe | la transacción se rechaza y no queda nada |
| T4 | una clase movida después de importar | se archiva donde está ahora |
| T5 | una reserva, una clase fuera de listas, una celda inválida (puesta en el archivo guardado) y una clave protegida | ocupan la sala con su tipo, y su texto no está en ninguna columna |
| T6 | una réplica y una clase que pide A3 | van marcadas, y las consultas 4 y 5a no las cuentan de más |
| T7 | un profesor con dos siglas, escrito con y sin tilde | un profesor, dos siglas |
| T8 | dos nombres que solo difieren en la tilde en una actividad | una fila |
| T9 | la misma asignatura dos veces en una malla | se archiva, con una fila en `prediccion_mallas` |
| T10 | dos cátedras de un paralelo con profesores distintos | un bloque para cada uno en la consulta 4 |
| T11 | actividades de los tres orígenes | cada una con su `origen` |
| T12 | alumnos y ramos de `ICI` e `ICI_` | dos mallas, una carrera |
| T13 | la misma predicción con R = 1 y con R = 4, sin ruido | las cifras coinciden con la pantalla; `maximo_real` no se divide |
| T14 | una asignatura en dos mallas | una fila en `prediccion_asignaturas` y dos en `prediccion_mallas` |
| T15 | un escenario sin predicción / con la fotografía desactualizada | se archiva sin cifras / 409 y nada escrito |
| T16 | una carga | todos los parámetros y la configuración están en `parametros` |
| T17 | el mismo periodo archivado dos veces | cada vista da las mismas filas que con una sola carga |

Además:
- Las seis consultas de la sección 2 (3a, 3b, 4, 5a, 5b y 5c) dan el resultado esperado. 4 y 5c se comparan también con la carga y las salas libres de la app.
- Archivar dos veces deja una sola vigente. Un fallo a mitad de camino deja la anterior vigente y el escenario igual.
- 401 sin sesión, 403 para el lector y 503 sin `BD_RUTA`. El servidor no arranca con la carpeta dentro del repositorio.
- La huella es el sha256 del archivo. Un escenario guardado sin huella se archiva con `NULL`.
- Ningún correo, aviso ni RUT de los fixtures aparece en ninguna celda de la base. `app.db` queda igual, byte a byte, después de archivar.
- Toda columna de toda vista tiene descripción y toda cifra, unidad.
- Una `datos.db` de una versión más nueva da 500 en `/historico`, y el resto de la app funciona.

## Verificación de punta a punta
Con el servidor levantado y datos inventados: importar `fixtures/importacion-a/planilla.xlsx`, generar la predicción, archivar en `2027-1`, mover una clase, archivar de nuevo y correr las consultas de la sección 2 sobre `datos.db`.

## Entrega
- Pruebas: `tests/test_historico_base.py`, `test_historico_volcado.py` (T1 a T17, una prueba cada una) y `test_historico_consultas.py`. Eran 49 al cerrar la sesión; la revisión agregó 3. `pytest` completo: 2106 pasan y 1 se salta (la copia real); antes, 2057.
- A mano (2026-12-23), con el servidor levantado, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta». Tras mover una clase y archivar de nuevo, `t_clases` tiene la posición de antes en la carga 1 y la nueva en la 2; las seis consultas responden y `integrity_check` y `foreign_key_check` salen limpios.
- `backend/motor/`, `deploy/` y `.gitignore` no cambian. Ninguna prueba de paridad ni esperado cambia.
- Archivar una planilla inventada de 60 salas y 1400 clases toma unos 0,2 s y suma unos 250 KB por carga.
- Sin comprobar: el servidor publicado y una planilla real.
- Revisión independiente: hecha el 2026-12-23.

## Revisión

Hecha el 2026-12-23 en otro chat (`docs/progreso/2026-12-23-BD1-revision.md`), con datos inventados. **Un fallo a mitad de archivar no dejó nada escrito en ningún caso, y las consultas 3a, 4, 5a, 5b y 5c dan lo correcto.** La 3b tenía un error, ya corregido.

**Corregido**
- **H1 (media). La 3b decía «0 alumnos predichos» donde no hubo predicción.** Con `importacion-a` pasaba en FIN100-14, IER010 y MAT1002: están en el horario, pero no se predicen. Al compararlos con los alumnos reales (BD2), todo el curso habría parecido un error de la predicción. Además chocaba con la regla de la sección 1: una cifra que no existe nunca es 0. Ahora esos paralelos no tienen fila.
- **H2 (baja, de las pruebas). `homologando` solo se probaba en 0:** si se guardaba mal, ninguna prueba fallaba. Tiene su prueba, con la 3a y la 3b.
- **H3 (baja, de las pruebas). El fallo a mitad se probaba en un solo punto.** Ahora se corta cada orden SQL del archivado, de la primera al `COMMIT`.

**Comprobado, sin cambios**
- **Consultas:** la 3a, 4, 5a, 5b y 5c, contra un cálculo aparte hecho desde los datos de entrada y no desde el motor, en 120 horarios al azar repartidos en tres periodos que se archivan de nuevo. Con reservas, A3, laboratorios, ayudantías, nombres con y sin tilde, dos mallas y homologaciones: sin diferencias. En la 3b, la suma de los paralelos calza con la 3a. Las réplicas se miraron solo en `importacion-a`.
- **Fallo a mitad:** un error en cada una de las 190 órdenes SQL del pedido, de SQLite y de memoria; el primer archivado, con la base sin crear (67 cortes); el proceso muerto con `SIGKILL` en 8 puntos, también justo antes del `COMMIT`, y la base sin espacio. La base queda igual, el escenario no cambia y se puede archivar de nuevo.
- Ocho pedidos a la vez: uno archiva, siete reciben 409 y queda una sola vigente.
- El esquema de la ficha es el real, columna por columna. Los demás puntos del cierre tienen su prueba.

**Límite que conviene saber.** Quien solo dicta clases fuera de las listas no sale en la consulta 4. En `importacion-a`, a BRUNO DIAZ no se le cuenta AAA1001-03. La app hace lo mismo.
