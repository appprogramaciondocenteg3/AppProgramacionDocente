# BD1 · Base histórica: archivo, esquema y archivar un escenario

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/` (nuevo).
- **Depende de:** 13c2, hecha. No va a la vez que la 13d (tocan los mismos archivos).
- **Lee antes:** ARQUITECTURA A19 y su sección «Base histórica (A19)», A2, A11 y A15; `backend/app/escenarios/almacen.py` y `modelo.py`; `vistas.py`, `profesores.py` y `exportar.py` de la misma carpeta (de ahí sale lo que se archiva); HANDOFF §13, V-25 (los seis ejemplos de consulta); `docs/PREGUNTAS.md`, Histórico 1 a 3 y 7.

## Encargo

**Por qué existe.** Ignacio pidió el 2026-12-22 una base de datos para consultar por semestre, de distintos años o el actual, con código SQL y la ayuda de una IA que lo escribe (V-25, [CONF]). El equipo eligió SQLite (A19). Esta sesión crea la base y lo primero que guarda. Se trabaja solo con datos inventados hasta la 13d y Respaldo (A15).

**Los ejemplos de Ignacio llegaron el 2026-12-22** (HANDOFF V-25, punto 10). Tu SPEC dice, para cada uno, con qué tablas se responde o qué le falta:

- De esta sesión: qué asignaturas y cuántas horas dictó cada profesor por semestre; qué salas y bloques se usan más y cuáles quedan libres; y la predicción por asignatura y paralelo, que es una mitad de «cuánto se alejó de la predicción».
- Esperan a la BD2 (alumnos por periodo): quién cursa una asignatura por segunda vez o más; quién cursaba el semestre pasado y no aparece en este; quién está por egresar y qué le falta, y los alumnos que tuvo de verdad cada paralelo (Histórico 7). Deja las claves de periodo, asignatura y paralelo de modo que la BD2 pueda unirse a ellas.

**Qué hace.**

1. **La carpeta de las bases, `BD_RUTA`** (si la 13d ya la creó para `app.db`, se reutiliza), con el precedente de `ESCENARIOS_DIR`: sin la variable, las rutas nuevas responden 503 con un código propio, como `sin_carpeta` (specs/escenario); si apunta dentro del repositorio, el servidor no arranca (`almacen.py › Almacen.__init__`); se pasa por `crear_app` y `crear_sitio`; las pruebas usan `tmp_path`. En `deploy/`: su línea en `comun.sh` con `chmod 700` y su línea en `config.env.ejemplo`. Si Respaldo ya está hecha, agrega `datos.db` a su script, con la copia de SQLite. En `.gitignore`: `*.db`, `*-wal` y `*-shm`, que hoy no están.
2. **Con qué se habla con SQLite** (Histórico 2, la decides tú en el SPEC): `sqlite3` de la biblioteca estándar con `PRAGMA user_version` para las versiones del esquema, o SQLAlchemy con Alembic, que no están en `backend/pyproject.toml`. Una conexión por pedido, WAL, `busy_timeout`, un solo escritor protegido con un `Lock` y rutas `def`: el servidor es un solo proceso (A11, A15).
3. **El esquema de `datos.db`**, escrito en tu SPEC. Las reglas están en «Base histórica (A19)»: todo cuelga de una carga con su periodo; cada columna de cifras dice su unidad; nada que un administrador no pueda ver entero.
4. **Archivar un escenario para un periodo**, también el actual: se archiva de nuevo cuando cambia [PROP planificación, Histórico 1]: se vuelca el escenario tal como está (grilla vigente, con las ediciones), no cada importación. Ruta propuesta, bajo `/historico`; el periodo (`AAAA-N`) lo da quien archiva y se valida contra la hoja «AsignaturasAAAA-N» si vino (`listas.py › _HOJA_ASIGNATURAS`). Archivar de nuevo el mismo periodo deja la carga anterior como no vigente, en la misma transacción. Si el volcado falla, el escenario no cambia.
5. **La huella del archivo** (sha256): se calcula al importar, en `main._importar`, que es el único lugar donde existen los bytes, y se guarda en el escenario como clave opcional. Los escenarios ya guardados quedan sin huella.

**Trampas ya comprobadas** (verificador del 2026-12-22, con datos inventados; cada una necesita su prueba):

- La sala se identifica por (carga, columna). Su nombre no es único: hay columnas con el mismo nombre, que la app numera (`motor/cambios/grilla.py › nombres_salas`), y salas sin nombre. El nombre normalizado sirve para buscar, no como clave.
- La columna de una sala tiene tres numeraciones en el código: la entrada del catálogo cuenta desde 0, `datos["salas"]` desde 1 (`importacion/horarios.py`) y el orden visible es otro. El esquema fija una. SQLite no revisa claves foráneas si no se le pide: `PRAGMA foreign_keys=ON` al escribir y `foreign_key_check` antes de confirmar.
- Las clases vigentes salen del catálogo de `Escenario.grilla`, no de `datos["clases"]`, que no sigue las ediciones. El catálogo deja fuera las reservas, las clases fuera de las listas y las celdas inválidas, que sí ocupan la sala: se guardan como celdas ocupadas con su tipo, sin el texto de la celda. La réplica se marca para no contarla dos veces, y también la clase que pide A3.
- Claves que se repiten con datos que la importación acepta: un profesor con dos siglas o escrito con y sin tilde (`motor/recursos.py`), la misma clave dos veces en una malla (`motor/prediccion/lectura.py › leer_mallas`) y dos nombres que solo difieren en la tilde dentro de una actividad (`motor/profesor_actividad.py › limpiar_nombres` compara en mayúsculas).
- Profesores: la tabla de V-10 es por (paralelo, actividad) y sale de `motor.profesor_actividad.profesores_por_actividad`, que trae los tres orígenes (`deducida`, `hoja`, `editada`). Para contar bloques por profesor hace falta el profesor de cada clase: con dos cátedras de profesores distintos, la tabla por actividad le cuenta a cada uno las dos.
- La clave de un profesor no existe hoy: fíjala en el SPEC y prueba los dos casos de arriba. Propuesta [PROP]: (carga, `motor/recursos.py › nombre_comparable`), con las siglas en una tabla aparte; dos personas con el mismo nombre quedarían juntas.
- `ICI_` e `INF_` son códigos de malla, no carreras: ICI_ es Civil Informática con el plan 101-1 (`motor/prediccion/parametros.py › CARRERAS`). MALLAS trae el código y ALUMNOS, el nombre de la carrera y el plan (`lectura.py › carrera_de`). Guarda el código de malla y, aparte, la carrera, para que una consulta por carrera no separe ICI de ICI_ sin avisar.
- Cifras: los totales de la predicción ya vienen divididos por R, salvo `max_real` (`motor/prediccion/salida.py`), y son por asignatura repetidos en cada malla; la fotografía está en alumnos simulados (`motor/fotografia`). Se divide una sola vez, al volcar. Sin predicción no se escriben cifras; con la fotografía desactualizada, decide entre rechazar y volcar sin ocupación.
- Los parámetros de la predicción y la configuración del escenario se guardan con la carga: sin ellos una cifra no se puede explicar.
- Una vista por tabla ya unida con la carga vigente: una consulta que olvide ese filtro duplica.

**Fuera de alcance.** Los alumnos (BD2), la consola (BD3), `app.db` (BD4), la hoja AprobacionAnterior (la importación la aplica sobre MALLAS y la hoja de asignaturas y no conserva la hoja; el resumen de esos cambios queda en `datos["aprobacion"]` y tampoco se vuelca), la hoja `ProgramacionEnNavegador`, que la importación no lee (V-18; Histórico 7), el informe de avisos (copia el texto de las celdas: specs/escenario, pregunta 8), el correo del DIRECTORIO (Histórico 3), las asignaciones por alumno simulado, y borrar escenarios (lo decide Respaldo). El motor no se toca: no puede hacer E/S. **Tampoco tienen tabla** [PROP planificación; los ejemplos de V-25 no los piden]: los cambios aplicados y sus excepciones (`edicion.pendientes`), la pila de deshacer, la disponibilidad de los profesores y la matriz de co-ocurrencia de la predicción. De las listas del semestre se guarda lo que describe a la asignatura (nombre, semestre, carreras y tipo). El SPEC lleva la lista completa de lo que queda fuera.

**Cierre.** Pruebas de la API con los fixtures inventados: se archiva un escenario, las claves foráneas calzan, archivar dos veces deja una sola carga vigente, un fallo a mitad no deja nada escrito, 503 sin `BD_RUTA` y el servidor no arranca con la carpeta dentro del repositorio. En «Para las siguientes», el esquema que deben leer BD2, BD3 y Respaldo.

## Qué dejó

- SPEC en `specs/historico-base/`: el esquema con unidades, las consultas de V-25, las decisiones (todas [PROP], ninguna de Ignacio) y lo que queda fuera. No toca el motor, `deploy/` ni `app.db`.
- **`backend/app/historico/`:** `datos.db` en `BD_RUTA`. `esquema.py` (17 tablas y sus vistas), `descripcion.py` (qué es cada columna y su unidad), `base.py` (conexión y versiones), `volcado.py` (del escenario a las filas; ahí, y solo ahí, se divide por R), `servicio.py` y `rutas.py`.
- **`POST /historico/cargas`** archiva un escenario para un periodo y **`GET /historico/cargas`** lista lo archivado. Solo para administradores.
- **Se aparta del encargo en tres cosas:** sin `BD_RUTA`, el 503 es el `sin_base` de la 13d; el `GET` es un agregado; y `datos.db` se abre al primer uso, para que un problema del histórico no bote la app.
- **La huella** (sha256 del XLSX) queda en `importacion["huella"]`. Los escenarios anteriores no la tienen y se archivan con `NULL`.
- **Con la fotografía desactualizada no se archiva** (409): hay que regenerarla. Sin predicción se archiva sin cifras.
- **Revisada el 2026-12-23** (SPEC, «Revisión»): un paralelo cuya asignatura no se predijo ya no tiene fila en `prediccion_paralelos`; antes decía 0.
- Verificado al cerrar: `pytest` completo, 2106 pasan y 1 se salta (antes, 2057); a mano con el servidor. Archivar una planilla inventada de 60 salas y 1400 clases toma unos 0,2 s y suma unos 250 KB por carga. Sin comprobar: una planilla real y el servidor publicado.

## Para las siguientes

**El esquema** (completo en el SPEC, sección 1). Cada tabla `t_x` tiene todas las cargas y su clave empieza por `carga`; la vista `x` muestra solo la vigente de cada periodo, con `periodo` en lugar de `carga`.

| Vista | Clave, además de `periodo` | Otras columnas |
|---|---|---|
| `cargas` | (una por periodo) | `id`, `archivada`, `escenario`, `version_escenario`, `importado`, `huella_archivo`, `hoja_asignaturas`, `replicas`, `horas_por_bloque` |
| `parametros` | `grupo`, `clave` | `valor` |
| `bloques` | `bloque` | `etiqueta`, `dia`, `protegido` |
| `salas` | `columna` | `nombre`, `nombre_visible`, `nombre_busqueda`, `capacidad`, `genesis`, `tipo_de_sala`, `replica_de` |
| `mallas` | `malla` | `carrera` |
| `asignaturas` | `asignatura` | `nombre`, `semestre_malla`, `tipo`, `en_lista` |
| `asignatura_mallas` | `asignatura`, `malla` | |
| `paralelos` | `paralelo` | `asignatura`, `numero`, `de_servicio`, `en_horario` |
| `profesores` | `profesor` | `nombre`, `tipo` |
| `profesor_siglas` | `sigla` | `profesor` |
| `celdas` | `bloque`, `columna` | `tipo` |
| `clases` | `bloque`, `columna` | `paralelo`, `actividad`, `replica`, `pide_a3` |
| `clase_profesores` | `bloque`, `columna`, `profesor` | |
| `actividad_profesores` | `paralelo`, `actividad`, `profesor` | `origen` |
| `prediccion_asignaturas` | `asignatura` | `sin_homologar`, `homologando`, `reprueban`, `maximo_real` |
| `prediccion_mallas` | `asignatura`, `malla` | `semestre_malla`, `alumnos` |
| `prediccion_paralelos` | `paralelo` | `alumnos` |

Las cifras de alumnos ya están divididas por R, con decimales; `maximo_real` son alumnos reales y nunca se dividió. La `columna` de una sala cuenta desde 1 (D = 4).

- **Para la BD2:**
  - Al comparar los alumnos reales con la predicción, un paralelo sin fila en `prediccion_paralelos` no tiene predicción: no lo cuentes como 0 (`LEFT JOIN`).
  - Tus tablas van en **otro elemento de `VERSIONES`**; no cambies el primero. Sin «;» dentro de una orden. Cada tabla con su vista y su entrada en `descripcion.py › VISTAS`: una prueba lo exige.
  - Únete por (`carga`, `asignatura`) y (`carga`, `paralelo`), con el id completo del paralelo (`AAA1001-01`). La carrera de un alumno sale de `mallas`: `ICI_` es de `ICI`.
  - **Archivar otra vez un periodo crea una carga nueva.** Si los alumnos cuelgan de `carga`, hay que volver a cargarlos o copiarlos; decídelo en tu SPEC.
  - `asignaturas` solo tiene las que nombra la carga: una que un alumno cursó y no está ahí no pasa la clave foránea.
  - El RUT, solo en su tabla (V-26). `test_no_entran_correos_ni_rut_ni_avisos` recorre todas las celdas: tendrás que exceptuar esa tabla.
- **Para la BD3:**
  - Ofrece las **vistas**, no las `t_`: quien consulte `t_x` sin filtrar cuenta cada periodo varias veces. `app/historico/descripcion.py › VISTAS` trae, sin datos, qué es cada columna y su unidad, para el panel y para la IA.
  - `Base.leer()` abre con `mode=rw` para preparar el archivo: tu conexión tiene que ser aparte, de solo lectura. La base no existe hasta el primer uso de `/historico`.
  - Las consultas de la sección 2 del SPEC sirven de ejemplos. Los bloques de un profesor se cuentan con `clase_profesores`, nunca con `actividad_profesores`.
- **Para la Respaldo:** copia también `datos.db`, de `BD_RUTA`, con `Connection.backup` (usa WAL). **Puede no existir** si nadie ha abierto el histórico: no es un error. No se puede rehacer desde los escenarios si estos se borran o cambian. Si se restaura una copia de una versión más nueva de la app, `/historico` da 500 y lo demás funciona.
- **Para la planificación:** ARQUITECTURA «Base histórica (A19)» dice que nada está hecho; `datos.db` ya está. Ninguna ficha tiene la pantalla para archivar: hoy solo se puede por la API. Histórico 1, 2 y 3 quedaron resueltas como propuesta en el SPEC.

## Preguntas que deja

- SPEC historico-base 1 (Ignacio): «cuántas horas dictó por semestre», ¿son las horas semanales o el total del semestre? Hoy, semanales. No frena ninguna.
- SPEC historico-base 2 (equipo): ¿cómo se quita una carga archivada por error? Hoy solo se reemplaza. ¿Y un periodo de verano, cómo se escribe? No frena ninguna.
- SPEC historico-base 3 (equipo): ¿hay que registrar quién archivó? Iría en `app.db`. No frena ninguna.
- SPEC historico-base 4 (Ignacio): ¿`INF_` es la misma carrera que `INF`, con un plan anterior? Hoy se toma así. Conviene saberlo antes de la BD2.
