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

(Al cerrar.)

## Para las siguientes

(Al cerrar.)

## Preguntas que deja

(Al cerrar.)
