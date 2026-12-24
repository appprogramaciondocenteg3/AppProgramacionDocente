# BD6 · Escenarios y cargas: listar, borrar y quitar

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/escenarios/` y `backend/app/historico/`.
- **Depende de:** BD1 y 13d, hechas. No va a la vez que otra del carril Histórico (BD2, BD4, BD5): comparten `backend/app/historico/`.
- **Lee antes:** «Qué dejó» de `docs/sesiones/BD1.md`, `docs/sesiones/13d.md` y `docs/sesiones/respaldo.md`; `backend/CLAUDE.md` (permisos: una ruta nueva nace solo para administradores); `backend/app/escenarios/almacen.py` y `rutas.py`; `backend/app/historico/servicio.py` y `rutas.py`; `backend/app/cuentas/permisos.py`; specs/respaldo, pregunta 2; specs/interfaz-ingreso, pregunta 1; specs/historico-base, preguntas 2 y 3; ARQUITECTURA A11 y «Base histórica (A19)».

## Encargo

**Por qué existe** (pedida por el equipo el 2026-12-23). Tres sesiones dejaron el mismo hueco: la API no lista los escenarios, nadie los puede borrar y una carga archivada por error no se puede quitar. Sin la lista, un lector necesita que le manden el enlace del horario, y la pantalla para archivar (16p) no tiene de dónde elegir. SPEC en `specs/escenarios-lista/`.

**Qué hace.**

1. **Listar los escenarios** (`GET /escenarios`): de cada uno, su id, cuándo se importó, su versión, si tiene predicción y, si se archivó, para qué periodos. Sin abrir cada archivo entero en cada pedido: un escenario pesa entre 1,6 y 15 MB (specs/respaldo). Decide en el SPEC quién la ve: hoy `permisos.py` deja al lector solo los `GET` bajo `/escenarios/`, así que la lista nace solo para administradores; el lector la necesita para encontrar el horario (specs/interfaz-ingreso, pregunta 1) [PROP planificación: la ven los dos].
2. **Borrar un escenario** (`DELETE /escenarios/{id}`), solo para administradores y con la versión, como los demás cambios (409 si alguien lo cambió antes). El archivo se borra de la carpeta; los respaldos lo conservan hasta 30 días (Respaldo). Lo archivado en `datos.db` no se toca: el histórico no depende del escenario.
3. **Quitar una carga archivada** (bajo `/historico/cargas`), solo para administradores: para la que se archivó por error. En una transacción, con `foreign_key_check`, y de modo que las vistas sigan mostrando una sola carga vigente por periodo. Decide en el SPEC si al quitar la vigente vuelve la anterior o el periodo queda sin carga [PROP planificación: queda sin carga, y se dice].

**Reglas.**

- El id de un escenario se valida igual que en `almacen.py › _ruta`: nada que salga de la carpeta.
- Borrar y quitar no se deshacen desde la app: las rutas lo dicen en su respuesta de error cuando falta la confirmación que definas, y la pantalla (16p) pide confirmar.
- V-15: las acciones se registran con la persona, visible solo para administradores. Decide en el SPEC si borrar, quitar y archivar anotan quién lo hizo (specs/historico-base, pregunta 3); iría en `app.db`, nunca en `datos.db`.
- Solo datos inventados. El motor no se toca.

**Fuera de alcance.** `frontend/` (16p); renombrar un escenario o ponerle un nombre (P-16b3-1); restaurar desde un respaldo (lo hace el equipo en el servidor, `deploy/README.md`); los alumnos (BD2).

**Cierre.** Pruebas de la API con datos inventados: la lista con varios escenarios y con la carpeta vacía; un lector lista (si el SPEC lo decide) y no borra; borrar con la versión equivocada da 409 y no borra; el escenario borrado deja de abrirse y su carga archivada sigue en `datos.db`; quitar una carga deja las claves foráneas sanas y una sola vigente por periodo; un fallo a mitad no deja nada a medias. En «Para las siguientes», lo que necesita la 16p.

## Qué dejó

Hecha (2026-12-24, Samuel Astudillo; SPEC en `specs/escenarios-lista/`). No toca el motor, `frontend/`, `deploy/` ni el esquema de `datos.db`.

- **`GET /escenarios`**, también para el lector: id, versión, fechas, si tiene predicción y sus cargas archivadas. Lee solo el comienzo de cada archivo: `Escenario.a_json` escribe ahí `prediccion`. El formato sigue en 2. Uno guardado antes se lee entero una vez.
- **`DELETE /escenarios/{id}?version=…&confirmar=true`**, solo administradores: 204. No toca `datos.db`.
- **`DELETE /historico/cargas/{carga}?confirmar=true`**, solo administradores. Si era la vigente, el periodo queda sin carga.
- **Quién lo hizo:** archivar, borrar y quitar se anotan en `app.db`, tabla `acciones` (versión 3), y se leen con **`GET /acciones`**, solo administradores. Esa ruta no estaba en la ficha. Si no se puede anotar, no se hace.
- **Al publicar:** el código anterior no arranca sobre `app.db` en la versión 3.
- El 404 de un escenario dice ahora «Puede que alguien lo haya borrado.»
- Verificado: las pruebas nuevas y el recorrido con el servidor. `pytest` completo en Windows: 2377 pasan y fallan 9, las mismas que fallan ahí sin este cambio. **Sin comprobar:** `pytest` en Linux (el CI) y el servidor publicado.
- **Revisada** (2026-12-24): un archivo demasiado anidado ya no bota la lista, y una prueba cuida la validación del id. SPEC, «Revisión».

## Para las siguientes

- **Para la 16p:**
  - **La lista:** `{"escenarios": [{"escenarioId", "version", "creado", "actualizado", "conPrediccion", "archivado"}], "ilegibles"}`, del más nuevo al más antiguo. `creado` es cuándo se importó. `archivado` es una lista de `{carga, periodo, vigente, version}`, también con las reemplazadas; **`null` es «no se pudo leer el histórico»**, no «sin archivar». Si `ilegibles` no es 0, dilo.
  - Una `version` archivada menor que la del escenario dice que cambió después de archivarse.
  - **Borrar** pide la `version` de la lista. `version_desactualizada` (409): recarga la lista y vuelve a preguntar, no reintentes solo. `escenario_ocupado` (409): alguien lo está cambiando.
  - **Quitar** responde `eraVigente` y `anterior`. Antes de confirmar, di que el periodo queda sin carga y que la anterior no vuelve sola: para recuperarla hay que archivar de nuevo su escenario. **Avisa si ese escenario ya no está en la lista.**
  - Los dos van por parámetros de la dirección, sin cuerpo. `confirmar=true` se manda solo después de que la persona confirme; sin él, 422 `falta_confirmar`.
  - **`accion_sin_registro` (500): la acción sí se hizo.** Muestra su `mensaje`, recarga y no la repitas.
  - `GET /historico/cargas` sigue nombrando escenarios borrados: no ofrezcas abrir uno que no está en la lista.
  - Con 404 `escenario_no_encontrado`, olvida `docencia.ultimo` y lleva a la lista. Puede pasar en cualquier pantalla, si otro lo borró.
  - Un escenario de la lista puede dar 500 `escenario_ilegible` al abrirlo o borrarlo, si su archivo está dañado más allá del comienzo: muestra el `mensaje` (revisión).
  - `GET /acciones` da las últimas 200, con `persona`. Mostrarlas es decisión de tu SPEC; el lector recibe 403.
- **Para la BD2:** quitar una carga borra las filas de **toda tabla con la columna `carga`**, de la última creada a la primera. Si los alumnos cuelgan de ella, se van con ella: decídelo en tu SPEC. Una tabla que apunte a `t_cargas` con otro nombre de columna haría fallar el quitar.
- **Para la BD4:** `app.db` va en la versión 3; tu tabla es otro elemento de `cuentas/base.py › _VERSIONES`. Una ruta que necesita saber quién la pide usa `guardia.cuenta_actual`.
- **Para la planificación:** quedan respondidas SPEC respaldo 2 y, en lo de quitar y registrar, SPEC historico-base 2 y 3. ARQUITECTURA «Base histórica (A19)» todavía dice que falta listar y borrar escenarios.

## Preguntas que deja

- SPEC escenarios-lista 1 (Ignacio): ¿está bien que un lector vea todos los escenarios, también los borradores? Hoy sí. No frena ninguna.
- SPEC escenarios-lista 2 (equipo): ¿hace falta poder dejar vigente una carga anterior, para cuando se archiva mal encima de una buena? No frena ninguna.
- SPEC escenarios-lista 3 (equipo): la lista distingue los escenarios por fecha y periodo archivado. ¿Basta, o se agrega el semestre de la planilla (P-16b3-1)? Conviene saberlo antes de la 16p.
