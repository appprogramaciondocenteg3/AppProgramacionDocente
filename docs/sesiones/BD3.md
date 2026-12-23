# BD3 · Consola SQL de solo lectura

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/`.
- **Depende de:** BD1, 13d.
- **Lee antes:** «Qué dejó» de BD1 y de la 13d; ARQUITECTURA «Base histórica (A19)», A7 y A15; `docs/sesiones/despliegue.md` (el tope de 100 s).

## Encargo

**Qué hace.** Una ruta, bajo `/historico`, que recibe una consulta SQL de un administrador y devuelve las filas. Solo lee, y solo `datos.db`. El backend ya llama «consultas» a las del escenario (`escenarios/rutas_consultas.py`): no uses ese nombre.

Una segunda ruta, con el mismo permiso, entrega **el esquema**: vistas, columnas, qué es cada una y la unidad de cada cifra. La usan la 16l y la BD5. La consola niega `PRAGMA` y SQLite no guarda la unidad de una columna, así que sale de una descripción escrita junto al esquema de la BD1, sin valores de ejemplo.

**Quién entra.** Solo administradores (A7). Sin sesión iniciada, 401; con una cuenta de lector, 403. El resultado puede traer el RUT de los alumnos (V-26): las filas no se escriben en ningún registro. Hasta la 13d no hay con qué comprobarlo: por eso depende de ella.

**Reglas ya comprobadas** (experimentos del 2026-12-21 y del 2026-12-22, Python 3.13):

- «Solo las vistas, no las tablas» **no** se puede garantizar con el autorizador de SQLite: recibe el nombre de la vista en el quinto argumento, un CTE con el mismo nombre que una vista la suplanta, y un `count(*)` sobre una vista llega con ese argumento vacío. La seguridad es que `datos.db` no contenga nada que un administrador no pueda ver entero (A19). Las vistas son una comodidad.
- Ni `mode=ro` ni `PRAGMA query_only` bloquean `ATTACH`; `query_only` se apaga con otro `PRAGMA`, y con `mode=ro` se pueden crear tablas temporales. Sí bloquean: `setlimit(SQLITE_LIMIT_ATTACHED, 0)` y una lista blanca en el autorizador (`SELECT`, lectura y las funciones permitidas) que rechace `PRAGMA`, `ATTACH`, toda creación, también temporal, y lo demás. El autorizador decide por tabla y columna, nunca por el quinto argumento.
- Tope de tiempo con `set_progress_handler`, muy por debajo de los 100 s en que la dirección pública corta un pedido. Tope de filas aparte, con `fetchmany`: el de tiempo no limita las filas. Y un tope de tamaño por celda, `setlimit(SQLITE_LIMIT_LENGTH, …)`: con los otros dos puestos, `SELECT zeroblob(500000000)` devolvió 500 MB en una fila y en menos de un segundo (revisión del 2026-12-22, Python 3.13).
- Un solo proceso: una conexión por pedido y ruta `def`, para que una consulta larga no detenga a los demás.

**Fuera de alcance.** Guardar consultas (BD4), la IA (BD5) y la pantalla (16l).

**Cierre.** Pruebas con datos inventados, una por cada intento: un CTE con el nombre de una vista, `count(*)`, `sqlite_master`, `pragma_table_info()`, `ATTACH`, una tabla temporal, un `PRAGMA` que apague el modo de lectura, un CTE recursivo sin fin, el tope de filas, el de tamaño (`zeroblob`), 401, 403, y que la consola no vea `app.db`. Además, que el esquema describa todas las columnas que existen en la base.

## Qué dejó

- SPEC en `specs/historico-consola/`: rutas, errores, topes y límites. Los topes son [PROP]. No toca el motor, `deploy/`, los permisos ni el esquema de la base.
- **`POST /historico/consola`**, con `{"sql": "…"}`, responde `{"columnas": […], "filas": [[…]], "hayMas": false}`. **`GET /historico/esquema`** entrega las vistas, sus columnas, qué es cada una y su unidad; no abre la base. Las dos, solo para administradores.
- **`backend/app/historico/consola.py`:** la lista blanca, los topes y los valores que JSON no lleva. `Base.consultar()` abre `datos.db` con `mode=ro`.
- **Topes:** 10 s, 5000 filas, 100 KB por celda, 100 columnas, 5 MB en total y 3 consultas a la vez. Al pasar el de filas o el del total no hay error: vienen las primeras, con `hayMas` en `true`.
- **Un hallazgo sobre el autorizador:** `count(*)` de un CTE llega con el nombre del CTE y la columna vacía. Se permite, porque no lee ningún valor.
- **La revisión (2026-12-23) agregó** un tope de memoria y un error, `consulta_demasiado_compleja` (422). El tope, 256 MB, es de SQLite en **todo el servidor**: SQLite no lo tiene por conexión. `instr`, `printf` y `format` son propias de la consola (`consola.py › _asegurar`), con los mismos resultados que las de SQLite.
- **Para la 16l:** `consulta_demasiado_compleja` se muestra igual que los demás errores.
- **Para la BD4 y la BD5:** `Consola.correr` puede dar también ese error.
- **Pregunta nueva** (SPEC historico-consola 3, equipo): ¿conviene correr cada consulta en un proceso aparte? No frena ninguna.
- Verificado al cerrar la sesión: `pytest` completo, 2214 pasan y 1 se salta; a mano con el servidor. Sin comprobar: el servidor publicado y una planilla real.

## Para las siguientes

- **Para la 16l:**
  - Los errores traen `codigo` y `mensaje`, listo para mostrar: `sql_vacio`, `sql_demasiado_largo`, `sql_no_permitido`, `sql_invalido` (termina con el texto de SQLite, en inglés), `tiempo_agotado` y `resultado_demasiado_grande`, con 422, y `consola_ocupada`, con 409.
  - **Pasar el tope de filas no es un error:** es `hayMas`. La pantalla tiene que decir que faltan filas, o alguien sacará una cuenta sobre 5000.
  - Dos columnas pueden llamarse igual: usa la posición, no el nombre. `null` es un dato que falta, no un 0.
  - Una consulta puede tardar 10 segundos o algo más, y cerrar la página no la detiene: no dejes mandar otra mientras corre.
  - Los ejemplos están en specs/historico-base, sección 2.
- **Para la BD5:** `consola.esquema()` es lo que se envía a la IA; no trae datos. Dile también qué funciones hay (`consola.FUNCIONES`), que es SQLite, que va una sola consulta, sin parámetros, y que use las vistas y no las `t_`.
- **Para la BD4:** guarda el SQL tal como se escribió y córrelo con `Consola.correr`, que revisa todo de nuevo. El SQL puede traer un RUT escrito por la persona: no lo pongas en un registro.
- **Para la BD2:** tus vistas se pueden consultar y salen en el esquema con solo agregarlas a `descripcion.py › VISTAS`. Nada que un administrador no pueda ver entero va en `datos.db`, tampoco en una tabla sin vista.
- **Para la planificación:** la ficha pide que el autorizador decida «por tabla y columna»: decide por tabla, y solo mira la columna cuando viene vacía.

## Preguntas que deja

- SPEC historico-consola 1 (equipo): ¿bastan 10 segundos y 5000 filas? No frena ninguna.
- SPEC historico-consola 2 (equipo): ¿cuánto disco libre tiene el servidor? Una consulta que ordena un cruce enorme llegó a escribir 9 GB temporales. No frena ninguna; conviene saberlo antes de publicar la 16l.
