# Escenarios y cargas: listar, borrar y quitar (Sesión BD6)

## Encargo
- Funcionalidad y responsable: la API lista los escenarios, borra uno y quita una carga archivada por error. Samuel Astudillo.
- Sesión y tipo: [BD6](../../docs/sesiones/BD6.md), API.
- Usuario, situación concreta y decisión que necesita tomar: un lector que entra por primera vez quiere encontrar el horario sin que le manden el enlace. Un administrador quiere elegir qué archivar, borrar una importación de prueba y sacar del histórico una carga equivocada. La pantalla es de la 16p.
- Estado: hecha el 2026-12-24. Samuel Astudillo aprobó el plan antes de escribir el código. Falta la revisión independiente.

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido: hay una sola planilla. Hoy la API abre un escenario solo si se conoce su id, nadie puede borrarlo y una carga archivada solo se puede reemplazar.

**Todo lo de este SPEC es [PROP]** del equipo, salvo V-15 [CONF Ignacio 2026-12-22]: las acciones se registran con la persona, visible solo para administradores.

**Fuera de alcance:** `frontend/` (16p), el motor, ponerle nombre a un escenario (P-16b3-1), restaurar desde un respaldo, los alumnos (BD2) y un historial de quién movió cada clase (MOCKUP 2).

## 1. Qué devuelve la lista, y cómo se arma

`GET /escenarios` responde, del importado más reciente al más antiguo:

```json
{"escenarios": [{"escenarioId": "3f…", "version": 4, "creado": "2026-12-20T14:02:11+00:00",
                 "actualizado": "2026-12-22T09:30:00+00:00", "conPrediccion": true,
                 "archivado": [{"carga": 2, "periodo": "2027-1", "vigente": true, "version": 3}]}],
 "ilegibles": 0}
```

- `creado` es cuándo se importó, con el nombre que ya usa `GET /escenarios/{id}`.
- `archivado` trae todas sus cargas, también las reemplazadas. Su `version` es la que se archivó: si es menor que la del escenario, cambió después.
- `archivado` es `null` en todos si `datos.db` no se puede leer. No es `[]`, que dice «no se archivó». Un problema del histórico no deja a nadie sin la lista. Si `datos.db` todavía no existe, listar no la crea.
- `ilegibles` cuenta los archivos que no se pueden leer: no botan la lista. Su nombre queda en el registro del servidor.

**De dónde sale, sin abrir el archivo entero.** El archivo ya empieza con `formato`, `id`, `version`, `creado` y `actualizado`; `prediccion` viene después de lo importado. Al guardar, se escribe `prediccion` justo después de `actualizado`. Así basta leer los primeros 512 bytes para saber todo, incluido si es `null`.

- El orden de las claves no cambia lo que se lee: `FORMATO` sigue en 2 y el código anterior abre los archivos nuevos.
- Un archivo guardado **antes** de esta sesión tiene el orden antiguo: se lee entero una vez y su resumen queda en memoria, según su fecha y tamaño. Queda con el orden nuevo la próxima vez que alguien lo cambie. Nadie reescribe los archivos para migrarlos.
- Medido con 40 archivos inventados, 114 MB en total: 0,65 s abriéndolos enteros y 2 ms leyendo solo el comienzo. La primera lista después de reiniciar, con todos los archivos antiguos, cuesta lo primero.

**Descartado:** un índice en `app.db` o un archivo de resumen al lado. Habría dos fuentes que se separan al restaurar un respaldo o borrar un archivo a mano.

## 2. Quién ve la lista

**También el lector**, con la misma respuesta que el administrador: no trae personas. Se agrega `GET /escenarios` a `permisos.py`.

**Hay un motivo en contra, que no la frena.** Hoy el id funciona como un enlace que solo tiene quien lo recibió. Con la lista, cada lector ve **todos** los escenarios, también los borradores y las importaciones de prueba. HANDOFF §2.4 dice que quien consulta ve «lo que la coordinación les permita» [CONF Ignacio 2026-12-10].

Se mantiene la propuesta porque el lector ya tiene permiso para abrir cualquier escenario, y ahora un administrador puede borrar los que sobran. Mostrarle solo los archivados no sirve: el horario en que se trabaja aún no se archiva. Queda como pregunta 1.

## 3. Borrar un escenario

`DELETE /escenarios/{id}?version=4&confirmar=true` responde 204. Solo administradores.

- Usa el id validado de `Almacen._ruta` y el candado de `Almacen.cambio`: con la versión equivocada, o con un cambio en curso, 409 y no borra.
- Borra el archivo y lo saca de la memoria con el mismo cerrojo con que se lee: nadie lo puede volver a cargar a medio borrar.
- **No toca `datos.db`:** lo archivado sigue igual y se consulta igual. Los respaldos conservan el archivo hasta 30 días.
- Sin `confirmar=true`, 422 `falta_confirmar`: «Borrar un escenario no se puede deshacer desde la app. Lo que se archivó sigue en el histórico. Para borrarlo, confirma.» Los datos van en la dirección y no en un cuerpo, porque no todos los intermediarios dejan pasar un `DELETE` con cuerpo.

## 4. Quitar una carga archivada

`DELETE /historico/cargas/{carga}?confirmar=true`. Solo administradores. Responde 200:

```json
{"carga": 2, "periodo": "2027-1", "eraVigente": true, "anterior": 1, "escenarioId": "3f…", "version": 3}
```

**Al quitar la vigente, el periodo queda sin carga.** La anterior no vuelve sola: pudo reemplazarse justamente porque estaba mal, y volvería a las consultas sin que nadie lo decidiera. `anterior` dice la carga más nueva que queda de ese periodo, o `null`, para que la pantalla lo cuente. `escenarioId` y `version` son lo que se había archivado. Al quitar una que no era la vigente, la vigente no cambia y `anterior` es `null`.

**El costo de esa decisión.** El error más probable es archivar el escenario equivocado encima de una carga buena. Para volver hay que archivar de nuevo el escenario bueno; si ya se borró, la carga anterior sigue guardada pero no hay cómo dejarla vigente desde la app. Queda como pregunta 2.

- No lleva versión: una carga no cambia después de archivarse, y su número no se vuelve a usar.
- En una transacción: se borran las filas de toda tabla que tenga la columna `carga` y después la carga. Las tablas se leen del esquema, así que las de la BD2 entran solas. `foreign_key_check` corre antes de confirmar, como en todo lo que escribe `Base`. Con cualquier error no cambia nada.
- Sin `confirmar=true`, 422 `falta_confirmar`. Si no existe, 404 `carga_no_encontrada`.

## 5. Quién lo hizo

**Sí: archivar, borrar y quitar anotan a la persona, en `app.db`.** En `datos.db` no van cuentas (A19). Es la versión 3 de `app.db`, otro elemento de `cuentas/base.py › _VERSIONES`:

```sql
CREATE TABLE acciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    cuenta INTEGER NOT NULL REFERENCES cuentas (id),
    accion TEXT NOT NULL,
    escenario TEXT,
    version INTEGER,
    carga INTEGER,
    periodo TEXT
) STRICT;
```

- `accion` es `archivar`, `borrar_escenario` o `quitar_carga`. Se guarda la cuenta y no el correo: las cuentas se desactivan, no se borran.
- **Dónde se ve:** `GET /acciones`, solo administradores, con las últimas 200, la más nueva primero: `{"acciones": [{"fecha", "persona", "accion", "escenarioId", "version", "carga", "periodo"}]}`. No estaba en la ficha; sin esta ruta se anotaría algo que nadie puede ver.
- **Si no se puede anotar, no se hace.** La fila se escribe antes de la acción, en una transacción de `app.db` que se confirma después. Si la acción falla, la fila no queda.
- **Límite:** son dos bases y un archivo, sin una transacción común. Si `app.db` falla justo al confirmar, la acción ya está hecha: responde 500 `accion_sin_registro`, que lo dice, y queda en el registro del servidor.
- Lo archivado antes de esta sesión no tiene persona, y no se inventa.
- **Al publicar:** el código anterior no arranca sobre la versión 3, como ya pasó con la 2. Volver atrás exige restaurar `app.db`.

## 6. Un escenario que alguien tiene abierto cuando otro lo borra

- **Lo que ya está en su pantalla sigue ahí** hasta el próximo pedido. Ese pedido, leer o cambiar, responde 404 `escenario_no_encontrado`, y no se crea el archivo de nuevo.
- El mensaje pasa a «No existe ese escenario. Puede que alguien lo haya borrado.» La interfaz de hoy ya muestra el `mensaje` de la API.
- **Si su cambio está en curso,** quien borra recibe 409 `escenario_ocupado`. Si el cambio terminó antes, recibe 409 `version_desactualizada`: no se borra un trabajo que no se vio.
- **Si solo está mirando,** no frena el borrado: abrir un escenario no lo bloquea, y la API no sabe quién lo tiene abierto. Una consulta que ya empezó termina con lo que había leído.
- No se pierden cambios sin guardar: cada edición se guarda al aplicarla. Sí se pierde lo que estaba escribiendo.
- El navegador recuerda el último escenario (`docencia.ultimo`): con el 404, la 16p debe olvidarlo y llevar a la lista.

## Datos e interfaces

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401, 403 | los de la 13d | Sin sesión; un lector en todo, salvo la lista |
| 404 | `escenario_no_encontrado` | También un id con otra forma: nada sale de la carpeta |
| 404 | `carga_no_encontrada` | |
| 409 | `version_desactualizada`, `escenario_ocupado` | Los de siempre |
| 422 | `falta_confirmar` | Falta `confirmar=true`. No se hizo nada |
| 422 | `pedido_mal_formado` | Falta `version`, o no es un número |
| 500 | `no_se_pudo_borrar` | El disco no dejó: el escenario queda como estaba |
| 500 | `historico_ilegible`, `accion_sin_registro` | |
| 503 | `sin_base`, `sin_carpeta` | |

**Archivos nuevos:** `app/escenarios/lista.py` (el resumen desde el comienzo del archivo), `app/cuentas/acciones.py` (anotar y listar) y sus pruebas.
**Archivos que cambian:** `escenarios/modelo.py` (orden de las claves), `almacen.py` (listar y borrar), `escenarios/rutas.py`, `historico/servicio.py` y `rutas.py`, `cuentas/base.py`, `permisos.py` y `rutas.py`, y `main.py`. No cambian el motor, `frontend/`, `deploy/` ni el esquema de `datos.db`.

**Una prueba de la BD1 cambia a propósito:** exigía que archivar dejara `app.db` igual byte a byte. Ahora archivar agrega una fila en `acciones`, y nada más.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas
- **Obligatorias:** borrar no toca `datos.db`; el id se valida; una sola vigente por periodo; la persona, solo para administradores y nunca en `datos.db`.
- **Preguntas que deja.** Ninguna frena la sesión:
  1. (Ignacio) ¿Está bien que un lector vea todos los escenarios, también los borradores?
  2. (Equipo) ¿Hace falta poder dejar vigente una carga anterior, para cuando se archiva mal encima de una buena?
  3. (Equipo) La lista distingue los escenarios solo por fecha y periodo archivado. ¿Basta, o se agrega el semestre de la planilla? Es parte de P-16b3-1.

## Criterios de aceptación

| # | Dado… | Entonces… |
|---|---|---|
| 1 | la carpeta vacía | la lista es `[]`, y no se crea `datos.db` |
| 2 | tres escenarios, uno con predicción y uno archivado en dos periodos | cada uno con sus datos, el más nuevo primero |
| 3 | archivos con el orden nuevo | se listan leyendo solo su comienzo |
| 4 | un archivo con el orden antiguo | se lista igual, se lee entero una sola vez, y después de editarlo ya no |
| 5 | un archivo ilegible, un temporal y un archivo ajeno | la lista responde; `ilegibles` es 1 |
| 6 | `datos.db` dañada | la lista responde con `archivado: null` |
| 7 | un lector | ve la lista; no borra, no quita y no ve `/acciones` |
| 8 | la versión equivocada, un cambio en curso o sin confirmar | 409, 409 y 422; el archivo queda igual byte a byte |
| 9 | un id con `..`, una barra codificada o mayúsculas | 404 y no se borra nada, tampoco fuera de la carpeta |
| 10 | un escenario archivado que se borra | deja de abrirse, también tras reiniciar; `datos.db` tiene las mismas filas |
| 11 | un cambio que llega después del borrado | 404, y el archivo no reaparece |
| 12 | un disco que no deja borrar | 500; el escenario se sigue abriendo y no queda acción anotada |
| 13 | se quita la vigente de un periodo con dos cargas | el periodo queda sin vigente, `anterior` es la otra, y los demás periodos no cambian |
| 14 | se quita una reemplazada | la vigente sigue |
| 15 | quitar falla en cualquier orden SQL, de la primera al `COMMIT` | todas las tablas quedan igual y no queda acción anotada |
| 16 | se archiva después de quitar | funciona, con un número de carga nuevo |
| 17 | archivar, borrar y quitar con dos administradores | tres acciones, cada una con su persona; ningún correo en `datos.db` |
| 18 | `app.db` no deja anotar | no se borra, no se quita y no se archiva |
| 19 | una `app.db` en la versión 2, con cuentas y gasto | pasa a la 3 y conserva todo |

## Verificación de punta a punta
Con el servidor levantado, carpetas temporales y `fixtures/importacion-a/planilla.xlsx`: importar dos veces, archivar uno, listar como lector, intentar borrar como lector, borrar como administrador el archivado, ver que la consola lo sigue consultando, quitar la carga y leer `/acciones`.

## Entrega
- Pruebas: `tests/test_escenarios_lista.py` (criterios 1 a 12 y 17 a 19) y `tests/test_historico_quitar.py` (13 a 16). La de la BD1 sobre `app.db` cambió como se dijo arriba, y la de permisos de la 13d incluye la lista.
- `pytest` completo **en Windows**, con Python 3.13: 2377 pasan, 6 se saltan y **9 fallan. Son las mismas 9 que fallan ahí sin este cambio** (2347 pasaban): 6 de `test_respaldo.py`, 2 de permisos POSIX y 1 de la consola con `dbstat`. Falta verlo en verde en Linux, con el CI.
- A mano, con el servidor levantado, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta», entero.
- Quitar una carga de 1440 clases, con 20 archivadas: 0,05 s.
- `backend/motor/`, `frontend/`, `deploy/` y el esquema de `datos.db` no cambian.
- Sin comprobar: el servidor publicado y archivos reales.
- Revisión independiente: hecha el 2026-12-24 (abajo).

## Revisión

Hecha el 2026-12-24 en otro chat (`docs/progreso/2026-12-24-BD6-revision.md`), con el servidor levantado y datos inventados. **Los cinco puntos pedidos se cumplen:** el lector no borra ni quita, un id con `../` no sale de la carpeta, la versión equivocada da 409 y no borra, borrar no cambia ninguna fila de `datos.db`, y quitar deja a lo más una vigente por periodo y las claves foráneas sanas, también con 13 pedidos a la vez.

**Corregido:**

1. **Un archivo demasiado anidado botaba la lista** (500), contra el criterio 5: `json` lanza `RecursionError`, que no es un `ValueError`. Ahora cuenta en `ilegibles`, y abrirlo da 500 `escenario_ilegible`. Es un caso raro: la app no escribe archivos así.
2. **Ninguna prueba cuidaba la validación del id.** Al quitarla de `Almacen._ruta`, las pruebas de escenarios e histórico seguían pasando en Linux, porque la dirección ya frena las barras. El `escenarioId` del cuerpo de `POST /historico/cargas` no tiene ese freno. El código estaba bien; ahora hay una prueba que falla sin la validación.

**Queda así, sin corregir:**

- **Un archivo cortado a la mitad sale en la lista como sano:** se lee solo su comienzo. Al abrirlo da 500 `escenario_ilegible`. Es el costo de no leerlo entero; la app no deja archivos cortados, porque escribe aparte y reemplaza.
- **Un archivo ilegible no se puede borrar desde la app:** borrar compara la versión y para eso lo abre. Lo borra el equipo en el servidor.
