# BD1 · Base histórica: archivo, esquema y archivar un escenario

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/` (nuevo).
- **Depende de:** 13c2, hecha.
- **Lee antes:** ARQUITECTURA A19 y su sección «Base histórica (A19)», A2, A11 y A15; `backend/app/escenarios/almacen.py` y `modelo.py`; `vistas.py`, `profesores.py` y `exportar.py` de la misma carpeta (de ahí sale lo que se archiva); `docs/PREGUNTAS.md`, V-25 e Histórico 1 a 3.

## Encargo

**Por qué existe.** Ignacio pidió el 2026-12-22 una IA que responda consultas en lenguaje natural y genere un script (V-25, [CONF]). El equipo propone [PROP] que ese script sea SQL sobre una base histórica en SQLite (A19). Esta sesión crea la base y lo primero que guarda. A2, «sin base de datos en v1», es de Ignacio y sigue escrita hasta que responda V-25 (1): aquí se trabaja solo con datos inventados (A15).

**Qué hace.**

1. **La carpeta de las bases, `BD_RUTA`**, con el precedente de `ESCENARIOS_DIR`: sin la variable, las rutas nuevas responden 503 con un código propio, como `sin_carpeta` (specs/escenario); si apunta dentro del repositorio, el servidor no arranca (`almacen.py › Almacen.__init__`); se pasa por `crear_app` y `crear_sitio`; las pruebas usan `tmp_path`. En `deploy/`: su línea en `comun.sh` con `chmod 700` y su línea en `config.env.ejemplo`. En `.gitignore`: `*.db`, `*-wal` y `*-shm`, que hoy no están.
2. **Con qué se habla con SQLite** (Histórico 2, la decides tú en el SPEC): `sqlite3` de la biblioteca estándar con `PRAGMA user_version` para las versiones del esquema, o SQLAlchemy con Alembic, que no están en `backend/pyproject.toml`. Una conexión por pedido, WAL, `busy_timeout`, un solo escritor protegido con un `Lock` y rutas `def`: el servidor es un solo proceso (A11, A15).
3. **El esquema de `datos.db`**, escrito en tu SPEC. Las reglas están en «Base histórica (A19)»: todo cuelga de una carga con su periodo; cada columna de cifras dice su unidad; nada que un administrador no pueda ver entero.
4. **Archivar un escenario para un periodo** [PROP planificación, Histórico 1]: se vuelca el escenario tal como está (grilla vigente, con las ediciones), no cada importación. Ruta propuesta, bajo `/historico`; el periodo (`AAAA-N`) lo da quien archiva y se valida contra la hoja «AsignaturasAAAA-N» si vino (`listas.py › _HOJA_ASIGNATURAS`). Archivar de nuevo el mismo periodo deja la carga anterior como no vigente, en la misma transacción. Si el volcado falla, el escenario no cambia.
5. **La huella del archivo** (sha256): se calcula al importar, en `main._importar`, que es el único lugar donde existen los bytes, y se guarda en el escenario como clave opcional. Los escenarios ya guardados quedan sin huella.

**Trampas ya comprobadas** (verificador del 2026-12-22, con datos inventados; cada una necesita su prueba):

- La sala se identifica por (carga, columna). Su nombre no es único: hay columnas con el mismo nombre, que la app numera (`motor/cambios/grilla.py › nombres_salas`), y salas sin nombre. El nombre normalizado sirve para buscar, no como clave.
- La columna de una sala tiene tres numeraciones en el código: la entrada del catálogo cuenta desde 0, `datos["salas"]` desde 1 (`importacion/horarios.py`) y el orden visible es otro. El esquema fija una. SQLite no revisa claves foráneas si no se le pide: `PRAGMA foreign_keys=ON` al escribir y `foreign_key_check` antes de confirmar.
- Las clases vigentes salen del catálogo de `Escenario.grilla`, no de `datos["clases"]`, que no sigue las ediciones. El catálogo deja fuera las reservas, las clases fuera de las listas y las celdas inválidas, que sí ocupan la sala: se guardan como celdas ocupadas con su tipo, sin el texto de la celda. La réplica se marca para no contarla dos veces, y también la clase que pide A3.
- Claves que se repiten con datos que la importación acepta: un profesor con dos siglas o escrito con y sin tilde (`motor/recursos.py`), la misma clave dos veces en una malla (`motor/prediccion/lectura.py › leer_mallas`) y dos nombres que solo difieren en la tilde dentro de una actividad (`motor/profesor_actividad.py › limpiar_nombres` compara en mayúsculas).
- Profesores: la tabla de V-10 es por (paralelo, actividad) y sale de `motor.profesor_actividad.profesores_por_actividad`, que trae los tres orígenes (`deducida`, `hoja`, `editada`). Para contar bloques por profesor hace falta el profesor de cada clase: con dos cátedras de profesores distintos, la tabla por actividad le cuenta a cada uno las dos.
- Cifras: los totales de la predicción ya vienen divididos por R, salvo `max_real` (`motor/prediccion/salida.py`), y son por asignatura repetidos en cada malla; la fotografía está en alumnos simulados (`motor/fotografia`). Se divide una sola vez, al volcar. Sin predicción no se escriben cifras; con la fotografía desactualizada, decide entre rechazar y volcar sin ocupación.
- Los parámetros de la predicción y la configuración del escenario se guardan con la carga: sin ellos una cifra no se puede explicar.
- Una vista por tabla ya unida con la carga vigente: una consulta que olvide ese filtro duplica.

**Fuera de alcance.** Los alumnos (BD2), la consola (BD3), `app.db` (BD4), la hoja AprobacionAnterior (la importación la aplica sobre MALLAS y no la conserva), el informe de avisos (copia el texto de las celdas: specs/escenario, pregunta 8), el correo del DIRECTORIO (Histórico 3), las asignaciones por alumno simulado, y borrar escenarios (lo decide Respaldo). El motor no se toca: no puede hacer E/S.

**Cierre.** Pruebas de la API con los fixtures inventados: se archiva un escenario, las claves foráneas calzan, archivar dos veces deja una sola carga vigente, un fallo a mitad no deja nada escrito, 503 sin `BD_RUTA` y el servidor no arranca con la carpeta dentro del repositorio. En «Para las siguientes», el esquema que deben leer BD2, BD3 y Respaldo.
