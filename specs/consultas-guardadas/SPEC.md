# Consultas guardadas, con dueño y compartir (Sesión BD4)

## Encargo
- Funcionalidad y responsable: guardar una consulta de la consola con un nombre, volver a correrla y dar acceso a otra cuenta. Sofía.
- Sesión y tipo: [BD4](../../docs/sesiones/BD4.md), API.
- Usuario, situación concreta y decisión que necesita tomar: un administrador escribió la consulta que dice quién está por egresar y quiere correrla cada semestre sin reescribirla. Ignacio quiere que otra persona de la coordinación también la corra, sin que la cambie.
- Estado: hecha el 2026-12-24. Sofía aprobó el plan antes de escribir el código.
- Fecha y resultado de la revisión: 2026-12-24, dos defectos menores corregidos. Ver «Revisión».

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido. La consola (BD3) corre una consulta y la olvida; la pantalla (16l) borra lo escrito al salir, porque puede traer un RUT.

**Decisión del equipo sobre compartir (2026-12-24, la entregó Sofía al empezar la sesión):**

> Cada consulta tiene dueño. El administrador principal (Ignacio) ve y edita todas, y es quien da acceso a otras cuentas, con permiso de solo ejecutar o de ejecutar y editar. Por defecto, cada usuario ve solo sus consultas.

Es decisión del equipo; no consta que Ignacio la haya confirmado. Que se registre a la persona, visible solo para administradores, es [CONF Ignacio 2026-12-22] (V-15). Que el RUT lo vean solo los administradores, también (V-26). **Todo lo demás de este SPEC es [PROP].**

**Fuera de alcance:** `frontend/`, el motor, la consola y sus límites, la IA, cambiar el dueño de una consulta, y guardar resultados: se guarda el texto, nunca las filas.

## 1. El administrador principal

La decisión lo nombra, pero la app no lo tiene: hoy hay `administrador` y `lector`, y todos los administradores son iguales.

- **Se designa en el servidor**, con `deploy/cuenta-admin.sh principal` (`python -m app.cuentas principal`). Pide el correo de una cuenta que ya exista, sea de administrador y esté activa. No pide ni cambia la contraseña. Su correo no se escribe en el repositorio.
- **Hay uno o ninguno.** Designar a otro reemplaza al anterior, que sigue siendo administrador. Los accesos ya dados se mantienen.
- **Sin principal**, cada uno guarda y corre lo suyo, y nadie ve lo ajeno ni comparte. Pasa al publicar, hasta que se designe. Tampoco hay principal mientras su cuenta esté desactivada o sea de lector.
- No es un tercer tipo de cuenta: `GET /sesion`, `/cuentas` y los permisos por ruta no cambian.

**Por qué no desde la app:** cualquier administrador podría nombrarse principal y ver las consultas de los demás.

**Límite conocido.** Un administrador puede hoy ponerle otra contraseña a la cuenta del principal (13d) y entrar con ella. Esta sesión no lo cambia: ver la pregunta 1.

## 2. Quién ve y quién cambia cada consulta

| | Ver y abrir (con su SQL) | Correr | Cambiar nombre o texto | Borrar | Dar y quitar acceso | Ver quién tiene acceso |
|---|---|---|---|---|---|---|
| **Dueño** | Sí | Sí | Sí | Sí | No | Sí |
| **Administrador principal** | Sí, todas | Sí | Sí | Sí | **Sí, solo él** | Sí |
| **Con acceso para ejecutar** | Sí | Sí | No (403) | No (403) | No (403) | No |
| **Con acceso para editar** | Sí | Sí | Sí | No (403) | No (403) | No |
| **Otro administrador** | No (404) | No (404) | No (404) | No (404) | No (404) | No (404) |
| **Lector** | No (403) | No (403) | No (403) | No (403) | No (403) | No (403) |

- **Lo que no se puede ver responde 404,** igual que lo que no existe: no se revela que alguien la tiene. El 403 es solo para quien ya la ve.
- **El dueño no comparte.** Lo dice la decisión: da acceso el principal. Si el dueño es el principal, puede.
- **Quien solo ejecuta ve el SQL.** Sin él no sabría qué cuenta el resultado. Es administrador, así que puede copiarlo y guardar su propia versión: el permiso cuida la consulta del dueño, no esconde su texto.
- **Borrar es del dueño y del principal,** no de quien edita: borrar deja a todos sin la consulta y no se deshace.

**Compartir con un lector: no se puede** (422 `cuenta_de_lector`). La decisión dice «otras cuentas», pero correr una consulta muestra el histórico, que tiene el RUT, y ese lo ven solo los administradores [CONF Ignacio, V-26]. «Ejecutar y editar» sería además darle la consola entera. Para que alguien la corra, su cuenta tiene que ser de administrador.

## 3. Rutas

Todas bajo `/historico/guardadas`, solo para administradores sin tocar `permisos.py`. No se llaman «consultas», porque el backend ya usa ese nombre para las del escenario.

| Ruta | Recibe | Responde |
|---|---|---|
| `POST /historico/guardadas` | `{"nombre", "sql"}` | 201, la consulta. El dueño es quien la guarda |
| `GET /historico/guardadas` | — | 200, las que ve, sin el SQL |
| `GET /historico/guardadas/{id}` | — | 200, la consulta |
| `PATCH /historico/guardadas/{id}` | `{"version", "nombre"?, "sql"?}`, al menos uno de los dos | 200, la consulta con `version` + 1 |
| `DELETE /historico/guardadas/{id}?version=2&confirmar=true` | — | 204 |
| `POST /historico/guardadas/{id}/correr` | — | 200, lo mismo que la consola, más `version` |
| `PUT /historico/guardadas/{id}/accesos/{cuenta}` | `{"permiso": "ejecutar"}` o `"editar"` | 200, la consulta. Si ya tenía acceso, cambia el permiso |
| `DELETE /historico/guardadas/{id}/accesos/{cuenta}` | — | 200, la consulta |

`{cuenta}` es el `id` de `GET /cuentas`.

- **Correr** no estaba en la lista pedida, pero sí en la ficha («volver a correrla»). Lee el texto guardado y llama a `Consola.correr` de la **misma instancia** que usa `POST /historico/consola`: mismos 10 s, 5000 filas, lista blanca y las mismas 3 a la vez **entre las dos rutas**. No se revisó al guardar: se revisa entero cada vez que corre.
- **`version`** evita que dos personas se pisen: con la versión antigua, 409 y no cambia nada. Dar y quitar acceso no la cambia.
- **Guardar no revisa que el SQL corra:** se puede guardar a medias. El error sale al correrla.

### Errores

Todos traen `codigo` y `mensaje`, listo para mostrar.

| Estado | `codigo` | Rutas | Cuándo |
|---|---|---|---|
| 401, 403 | los de la 13d | Todas | Sin sesión; `sin_permiso`, con una cuenta de lector |
| 403 | `guardada_sin_permiso` | Cambiar, borrar, accesos | La ve, pero no puede hacer eso. El mensaje dice quién puede |
| 404 | `guardada_no_encontrada` | Las que llevan `{id}` | No existe, o no la puede ver |
| 404 | `cuenta_no_encontrada` | Dar acceso | No existe esa cuenta |
| 404 | `acceso_no_encontrado` | Quitar acceso | Esa cuenta no tenía acceso |
| 409 | `version_desactualizada` | Cambiar, borrar | Alguien la cambió después de abrirla |
| 422 | `nombre_invalido` | Guardar, cambiar | Vacío o sin ningún carácter que se vea, de más de 100 caracteres o con saltos de línea u otro carácter de control. Los espacios de los extremos se quitan |
| 422 | `sql_vacio`, `sql_demasiado_largo`, `sql_invalido` | Guardar, cambiar | Vacío; más de 20 000 caracteres (el tope de la consola); medio carácter de UTF-16 |
| 422 | `guardada_con_rut` | Guardar, cambiar | El nombre o el SQL traen algo con forma de RUT (sección 5) |
| 422 | `falta_confirmar` | Borrar | Sin `confirmar=true` |
| 422 | `cuenta_de_lector`, `cuenta_inactiva` | Dar acceso | Esa cuenta no puede usar la consola, o no puede entrar |
| 422 | `acceso_innecesario` | Dar acceso | Es el dueño o el principal: ya la puede ver y editar. Si el dueño está desactivado o es de lector, sale uno de los dos de arriba |
| 422 | `pedido_mal_formado` | Todas | El de siempre |
| 409, 422, 500 | los de specs/historico-consola | Correr | Los mismos, sin cambiar |
| 500 | `cuentas_ilegibles` | Todas | `app.db` no se puede leer o guardar |

Primero se revisa lo que se envía, después si la ve, si puede y la versión.

### Qué responde cada una, para la pantalla

**La consulta** (guardar, abrir, cambiar, dar y quitar acceso):

```json
{"id": 7, "nombre": "Por egresar", "version": 2, "sql": "SELECT …",
 "dueno": {"id": 3, "correo": "ana@ejemplo.invalid", "activa": true}, "esMia": true,
 "puede": {"editar": true, "borrar": true, "compartir": false},
 "creada": "2026-12-24T14:02:11+00:00", "actualizada": "2026-12-24T15:10:00+00:00",
 "actualizadaPor": "ignacio@ejemplo.invalid",
 "accesos": [{"cuenta": 5, "correo": "eva@ejemplo.invalid", "permiso": "ejecutar", "vigente": true}]}
```

**La lista** trae lo mismo sin `sql`, ordenada por nombre y después por `id`:

```json
{"guardadas": [{"id": 7, "nombre": "Por egresar"}], "principal": "ignacio@ejemplo.invalid"}
```

- `puede` ya cruza dueño, principal y acceso: la pantalla muestra u oculta con eso, y la que niega es la API. Correr se puede siempre que se ve.
- `principal` es a quién pedirle acceso; `null` si no hay, y entonces nadie puede compartir.
- `accesos` es `null` para quien no puede verlos; `[]` dice «con nadie». `vigente` es `false` si esa cuenta se desactivó o pasó a lector.
- Los correos no rompen V-15: todas estas rutas son solo para administradores.
- Dos consultas pueden llamarse igual. Impedirlo le diría a quien edita la de otra persona cómo se llaman las demás de ese dueño.

**Correr:** `{"columnas": [...], "filas": [[...]], "hayMas": false, "version": 2}`. `version` es la del texto que corrió: si no es la que está en pantalla, alguien la cambió.

## 4. Si la cuenta se desactiva o se borra

- **Desactivada:** sus consultas se quedan. Quienes tenían acceso las siguen corriendo, y el principal las ve, las cambia, las borra o las comparte. `dueno.activa` lo dice. Sin principal, las que no estaban compartidas esperan sin que nadie las vea. Si la cuenta vuelve, recupera todo.
- **La que tenía acceso y se desactiva** no entra, y su acceso queda guardado: vuelve con ella. Es así también si pasa a lector. Quien no quiera eso lo quita.
- **Un dueño que pasa a lector** deja de verlas (la consola es de administradores); siguen ahí, igual que las de una desactivada.
- **Borrada: no pasa hoy.** Las cuentas no se borran (13d). La tabla apunta a `cuentas` sin borrado en cascada: si alguien lo agrega, SQLite se niega mientras la cuenta tenga consultas, y no se pierden sin aviso.

## 5. Qué se guarda

En `app.db`, que pasa a la **versión 4**: un elemento más de `cuentas/base.py › _VERSIONES`.

```sql
CREATE TABLE cuenta_principal (
    uno INTEGER PRIMARY KEY CHECK (uno = 1),
    cuenta INTEGER NOT NULL REFERENCES cuentas (id)
) STRICT;
CREATE TABLE guardadas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dueno INTEGER NOT NULL REFERENCES cuentas (id),
    nombre TEXT NOT NULL,
    sql TEXT NOT NULL,
    version INTEGER NOT NULL,
    creada TEXT NOT NULL,
    actualizada TEXT NOT NULL,
    actualizada_por INTEGER NOT NULL REFERENCES cuentas (id)
) STRICT;
CREATE TABLE guardadas_accesos (
    guardada INTEGER NOT NULL REFERENCES guardadas (id) ON DELETE CASCADE,
    cuenta INTEGER NOT NULL REFERENCES cuentas (id),
    permiso TEXT NOT NULL CHECK (permiso IN ('ejecutar', 'editar')),
    PRIMARY KEY (guardada, cuenta)
) STRICT, WITHOUT ROWID;
ALTER TABLE acciones ADD COLUMN guardada INTEGER;
ALTER TABLE acciones ADD COLUMN para INTEGER REFERENCES cuentas (id);
```

**Un RUT se rechaza al guardar,** en el nombre y en el SQL, con `app/rut.py › trae_rut` (422 `guardada_con_rut`), y también al cambiarla. V-26 dice que el RUT vive en un solo lugar, la tabla de alumnos de `datos.db`; en una consulta guardada quedaría además en los respaldos de `app.db` y a la vista de otra persona. El mensaje no repite lo encontrado y da la salida: correrla en la consola sin guardarla.

- **También rechaza lo que no es un RUT:** cualquier número de 7 o más cifras seguidas (`LIMIT 1000000`) y listas pegadas como `IN (10,100,200)`; con espacios después de las comas pasa. Se prefiere eso a dejar pasar uno. Las seis consultas de specs/alumnos-periodo y las de specs/historico-base pasan.
- **No lo ve todo:** un RUT partido (`'12' || '345678'`), un pedazo (`LIKE '12345%'`) o el nombre de un alumno se guardan. La pantalla tiene que decirlo junto al campo.
- **La consola no cambia:** ahí un RUT se puede seguir escribiendo, porque no queda en ninguna parte.

Ni el nombre ni el SQL van a un registro del servidor.

**La consola sigue sin abrir `app.db`,** así que tampoco puede leer las consultas guardadas. Nada de esto se escribe en `datos.db`.

## 6. Qué se anota en `acciones`

| Qué | Se anota | Por qué |
|---|---|---|
| Dar o cambiar un acceso | Sí: `compartir_ejecutar` o `compartir_editar` | Le abre a otra persona la consulta de alguien |
| Quitar un acceso | Sí: `quitar_acceso` | Es la otra mitad |
| Borrar | Sí: `borrar_guardada` | No se deshace, y puede hacerlo el principal sobre una ajena |
| Guardar y cambiar | No | La consulta ya dice su dueño, quién la cambió por última vez y cuándo |
| Correr y abrir | No | La consola tampoco lo anota |

- **Se anota el número de la consulta, nunca su nombre ni su texto:** `/acciones` lo ve todo administrador y las consultas son privadas.
- Va en la misma transacción, porque las dos cosas están en `app.db`: o quedan las dos o ninguna. No puede dar `accion_sin_registro`. `Acciones.anotar` no sirve aquí: abre su propia transacción y se quedaría esperando a la otra.
- Repetir el mismo acceso responde 200 y no se anota.
- `GET /acciones` trae dos claves más, `guardadaId` y `paraPersona` (el correo de a quién se dio o quitó), `null` en las demás. La pantalla «Quién hizo qué» ya muestra una acción que no conoce con su código; le faltan las frases.

## 7. Las primeras consultas

Las seis de la sección 5 de specs/alumnos-periodo (1, 2, 3a, 3b, 4 y 5; la 3a, en la versión corregida por la revisión) sirven como primeras. **La app no las crea sola:** toda consulta tiene dueño, y al actualizar la base no se sabe quién es. Una prueba las lee de ese SPEC, las guarda, las corre y compara con la consola. En el servidor las guarda una persona: hoy por la API; después, desde la pantalla.

## Datos e interfaces
- `backend/app/historico/guardadas.py`, nuevo: las reglas, sobre la `Base` de `app.db`, sin HTTP. `rutas_guardadas.py`, nuevo: las rutas. `rutas.py` las instala con la misma `Consola`.
- `backend/app/cuentas/`: `base.py` (versión 4), `acciones.py` (anotar dentro de una transacción ya abierta y las dos claves), `servicio.py` y `__main__.py` (designar al principal).
- `frontend/`, `backend/motor/`, `permisos.py`, `consola.py`, `deploy/` y `datos.db` no se tocan.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas
**Obligatorias:** la decisión del equipo; las consultas en `app.db`; la consola no lo abre; correr pasa por la misma consola; solo administradores.

**Preguntas que deja.** Ninguna frena la sesión:
1. (Equipo) ¿Se impide que otro administrador le cambie la contraseña, desactive o pase a lector a la cuenta principal? Hoy puede, y así vería todas las consultas. No verá datos que no vea ya en la consola.
2. (Ignacio) ¿Está bien que dé acceso solo él, y no el dueño de cada consulta?
3. (Equipo) ¿Hace falta pasar una consulta de un dueño a otro? Hoy el principal puede abrirla y guardar una copia suya.

## Criterios de aceptación
Con cuentas inventadas: `ignacio@` (principal), `ana@` (dueña), `eva@` y `otro@` (administradores) y `lector@`, todas en `ejemplo.invalid`.

- Dada una consulta de Ana sin compartir, cuando Otro la lista, abre, corre, cambia o borra, entonces no sale en su lista y lo demás da 404, igual que con un id que no existe.
- Dado que Ignacio le da a Eva acceso para ejecutar, entonces ella la abre y la corre, y cambiarla da 403; con acceso para editar, la cambia, y borrarla da 403.
- Dado que Ana intenta compartir la suya, entonces 403; sin principal designado, nadie puede y `principal` es `null`.
- Dada una cuenta de lector, entonces todas las rutas dan 403, y darle acceso da 422 `cuenta_de_lector`.
- Dado un acceso quitado, o una cuenta que pasa a lector, entonces deja de verla en el pedido siguiente.
- Dada una consulta guardada, cuando se corre, entonces responde lo mismo que la consola con ese texto; `ATTACH`, un `DELETE` o una consulta sin fin dan los mismos errores, y con 3 corriendo en la consola la guardada da 409 `consola_ocupada`.
- Dada una consulta guardada, entonces la consola no puede leer `guardadas` ni abrir `app.db`, tampoco desde una guardada, y su nombre y su texto no están en ningún archivo de `datos.db`.
- Dado un RUT en el nombre o en el SQL, al guardar o al cambiar, entonces 422 y no queda en `app.db`, en la respuesta ni en un registro.
- Dadas dos personas que editan la misma versión, entonces la segunda recibe 409 y no pisa a la primera.
- Dada una dueña desactivada, entonces Eva la sigue corriendo, Ignacio la ve con `activa: false`, y al reactivarla Ana la recupera.
- Dado un error al anotar, entonces no se comparte ni se borra.
- Dada una `app.db` en la versión 3 con cuentas y acciones, entonces pasa a la 4 sin perder nada.

## Verificación de punta a punta
Con el servidor levantado, carpetas temporales y datos inventados: crear las cuentas, designar a Ignacio con `python -m app.cuentas principal`, cargar dos periodos de alumnos inventados, guardar como Ana la consulta 3a, correrla, comprobar que Eva no la ve, darle acceso para ejecutar como Ignacio, correrla como Eva y borrarla como Ana. `GET /acciones` muestra el acceso y el borrado.

## Entrega
Hecha el 2026-12-24.

- `pytest` completo en Linux, con Python 3.13: 2521 pasan y 1 se salta (antes, 2476). Son 45 pruebas nuevas, en `test_guardadas.py` y `test_guardadas_correr.py`. Se corrió repartido en 4 procesos.
- El recorrido de «Verificación de punta a punta», entero, con `uvicorn` y datos inventados. El registro del servidor no trae el SQL ni el nombre.
- **Una prueba anterior cambió:** la que lleva `app.db` de la versión 2 a la 3 (BD6) comprobaba el número 3; ahora, el de la última versión.
- **Sin comprobar:** el servidor publicado, Windows y `deploy/cuenta-admin.sh principal` (se probó el comando de Python que llama).

**Al publicar:** el código anterior no arranca sobre `app.db` en la versión 4, así que volver atrás exige restaurar el respaldo. Después hay que correr una vez `deploy/cuenta-admin.sh principal`.


## Revisión

Hecha el 2026-12-24 en otro chat (`docs/progreso/2026-12-24-BD4-revision.md`), con `uvicorn`, una base nueva y seis cuentas inventadas. La tabla de la sección 2 se cumple en todas sus celdas, en las ocho rutas.

**Corregido, con una prueba que falla sin el arreglo:**

1. **Un nombre hecho solo de caracteres que no se ven** (espacio de ancho cero) se guardaba, y en la lista se vería vacío. Ahora da 422 `nombre_invalido`. Un emoji compuesto sigue pasando.
2. **Dar acceso a un dueño desactivado o que pasó a lector** respondía «Esa cuenta ya puede ver y cambiar esta consulta», y no es cierto. Ahora da `cuenta_inactiva` o `cuenta_de_lector`. No se daba ningún acceso: el error era el mensaje.

**Faltaban pruebas de algo que ya funcionaba; se agregaron:** la respuesta a una consulta ajena es igual, byte a byte, a la de una que no existe, en cada ruta con `{id}`; seis cambios a la vez; designar a una cuenta desactivada (al quitar esa validación, ninguna prueba lo notaba); perder y recuperar el acceso con la cuenta; dejar de ser principal; `foreign_key_check` al subir de versión y al borrar.

**Comprobado y sin cambios:**

- **`deploy/cuenta-admin.sh principal`** funciona tal cual, en una terminal y sin tocar `deploy/`. Otro argumento, o uno de más, sale con 2.
- **El principal:** designarlo dos veces, o seis veces a la vez desde procesos distintos, deja uno solo.
- **La base:** de la versión 3 a la 4, cuentas, acciones y gasto quedan iguales. SQLite se niega a borrar una cuenta con consultas, con accesos, anotada o principal.
- **Sin poder anotar** (otro proceso con `app.db` tomada): 500 a los 5 segundos, y no se borra ni se anota.
- **El registro del servidor,** en el nivel más detallado, no trae el nombre, el SQL ni correos.
- **`test_escenarios_lista.py`:** el cambio es solo por el número de versión. Sigue comprobando que se conservan el gasto y la cuenta, y el 4 exacto lo fija la prueba nueva.

**La regla del RUT es más ancha de lo que decía la sección 5.** Reconoció las 17 formas de RUT probadas. Pasan los periodos, los años, `LIMIT 5000`, las siglas y los paralelos. Además de lo ya dicho, rechaza:

- `columna IN (4,12,100,101)`, sin espacios; con ellos pasa.
- `0.3333333`, `1000.500`, `2026/100` y `'20261224'`. Se pueden escribir de otra forma.
- **Los identificadores de la propia app:** cerca del 37 % de los `escenario` y del 60 % de las `huella_archivo` de la vista `cargas`, porque suelen traer 7 cifras seguidas. No tienen otra forma de escribirse enteros; se puede filtrar por `periodo`.

No se cambió: es decisión del equipo, y equivocarse para el otro lado guarda un RUT. Si molesta, basta con dejar pasar los textos entre comillas de exactamente 32 o 64 cifras hexadecimales que tengan alguna letra.

**Queda así, para que el equipo lo sepa:** el 404 no revela nada, pero `GET /acciones` le dice a todo administrador que la consulta número 7 existe, y a quién se le dio acceso. No dice su nombre, su texto ni su dueño. Es lo que eligió la sección 6.
