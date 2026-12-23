# Consola SQL de solo lectura (Sesión BD3)

## Encargo
- Funcionalidad y responsable: correr una consulta SQL sobre el histórico y describir qué se puede consultar. Sofía.
- Sesión y tipo: [BD3](../../docs/sesiones/BD3.md), API.
- Usuario, situación concreta y decisión que necesita tomar: un administrador quiere saber, por ejemplo, qué salas se usaron más en dos periodos, sin pedirle a nadie un informe. La usa desde la pantalla Consultas (16l); la IA (BD5) escribe el SQL, pero lo corre la persona.
- Estado: hecha el 2026-12-23, sin revisar. Las cifras de los topes y las decisiones de la sección 2 son [PROP] de esta sesión.
- Fecha y resultado de la revisión: pendiente.

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido. Ignacio pidió consultar por periodo (HANDOFF V-25) y aceptó la base (ARQUITECTURA A19). La BD1 dejó `datos.db`; hasta hoy solo se podía leer entrando al servidor.

**Fuera de alcance:** guardar consultas (BD4), la IA (BD5), la pantalla (16l) y los alumnos (BD2).

## 1. Rutas

Solo para administradores: nacen cerradas para el lector (13d). En el servidor llevan delante `/api`.

**`POST /historico/consola`** recibe `{"sql": "SELECT periodo, nombre_visible FROM salas"}`. Es un POST para que el SQL no quede en la dirección ni, por ella, en `app.log`. Responde 200:

```json
{"columnas": ["periodo", "nombre_visible"], "filas": [["2027-1", "IBC 2-C"]], "hayMas": false}
```

Cada fila es una lista, en el orden de `columnas`: dos columnas pueden llamarse igual. `hayMas` dice que se cortó por un tope y faltan filas.

**`GET /historico/esquema`** entrega las vistas, sus columnas, qué es cada una y la unidad de cada cifra (`null` si no es una cifra). Sale de `descripcion.py`, escrita junto al esquema de la BD1; no abre la base y no trae datos:

```json
{"vistas": [{"nombre": "bloques", "queEs": "Los bloques que tiene la grilla del periodo.",
             "columnas": [{"nombre": "protegido", "queEs": "Si es clave protegida: ahí no deben ir clases.", "unidad": "1 = sí, 0 = no"}]}]}
```

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401, 403 | los de la 13d | Sin sesión; con una cuenta de lector |
| 409 | `consola_ocupada` | Ya hay 3 consultas corriendo |
| 422 | `sql_vacio` | Nada que correr: vacío o solo comentarios |
| 422 | `sql_demasiado_largo` | Más de 20 000 caracteres |
| 422 | `sql_no_permitido` | La lista blanca lo rechaza; el mensaje dice qué |
| 422 | `sql_invalido` | No es SQL válido; el mensaje trae el de SQLite, en inglés |
| 422 | `tiempo_agotado` | Pasó de 10 segundos |
| 422 | `resultado_demasiado_grande` | Una celda, o la primera fila, pasa del tope; o el servidor se quedó sin disco temporal |
| 422 | `pedido_mal_formado` | El de siempre: falta `sql` o no es texto |
| 500 | `historico_ilegible` | `datos.db` no se puede leer (el de la BD1) |
| 503 | `sin_base` | Falta `BD_RUTA` (la guardia de la 13d) |

## 2. Reglas y decisiones

**Obligatorias** (A7, A19 y la ficha): solo administradores; solo lee y solo `datos.db`; ninguna fila en un registro.

**La seguridad no es la lista blanca.** Es que en `datos.db` no haya nada que un administrador no pueda ver entero (A19, regla 1). La lista impide escribir y salir del archivo. Por eso las tablas `t_` se pueden leer: negarlas no se puede garantizar y no protege nada. El esquema ofrece solo las vistas.

| Tema | Propuesta [PROP] | Por qué |
|---|---|---|
| Qué se permite | `SELECT`, CTE recursivos, leer las vistas y sus `t_`, y una lista de funciones (agregados, ventanas, texto, números y fechas). Todo lo demás se niega: también `sqlite_master`, `pragma_table_info()`, `dbstat`, `json_each` y `zeroblob` | Lo que no está en la lista nace negado, también lo que agregue una versión nueva de SQLite. Se decide por tabla, nunca por el quinto argumento. `count(*)` de un CTE llega con el nombre del CTE y la columna vacía: se permite, porque no lee ningún valor |
| Segunda barrera | Conexión propia con `mode=ro` y `SQLITE_LIMIT_ATTACHED` en 0 | Si una versión de SQLite dejara pasar algo por el autorizador |
| Tiempo | 10 s | Muy por debajo de los 100 s de la dirección pública. Se mira al correr, al preparar (un CTE que se expande mucho se demora ahí) y al leer las filas |
| Filas | 5000. Se entregan las primeras, con `hayMas` | Un corte avisado sirve más que un error. La persona agrega un filtro o un `LIMIT` |
| Tamaño | 100 KB por celda, 100 columnas y unos 5 MB en total. El total también corta con `hayMas` | El tope de filas no limita el tamaño de cada una |
| A la vez | 3 consultas; la cuarta recibe 409 | La guardia y todas las rutas comparten los hilos del servidor: sin tope, varias consultas largas detienen a los demás. Cerrar la página no detiene una consulta |
| Valores que JSON no lleva | Un BLOB sale como `x'00ff'`; un infinito, como `Inf`; un entero de más de 2⁵³, como texto; un texto que no es UTF-8, con «�» | El navegador redondearía el entero sin avisar |
| Registros | Ni filas ni SQL. Los 422 no se registran | El SQL puede traer un RUT (V-26) |

**Preguntas que deja.** Ninguna frena la sesión:
1. (Equipo) ¿Bastan 10 s y 5000 filas? Son una propuesta: no hay una planilla real archivada con qué medir.
2. (Equipo) ¿Cuánto disco libre tiene el servidor? Ver el límite de abajo. Si es poco, conviene bajar los segundos.

**Límite conocido.** Ordenar un resultado enorme usa disco temporal del servidor, y SQLite no deja ponerle un tope. Medido aquí en los 10 s: 2,5 GB al cruzar `clases` siete veces con `ORDER BY`, y 9 GB en el peor caso que se probó (filas de 90 KB). Se borra al terminar. El corte puede demorarse un par de segundos más: ese último caso tomó 12,3 s.

## Datos e interfaces
Archivos: `backend/app/historico/consola.py` (nuevo), `base.py` (`Base.consultar`), `servicio.py` y `rutas.py`. No cambian el motor, `deploy/`, los permisos ni el esquema de la base. Consumen las rutas la 16l y la BD5.

## Funciones antiguas que cubre
Ninguna.

## Criterios de aceptación

| # | Dado un administrador y un periodo archivado, cuando… | Entonces… |
|---|---|---|
| C1 | un CTE se llama como una vista | corre, y no muestra nada que no esté en la base |
| C2 | pide `count(*)` de una vista | responde la cuenta |
| C3 | lee `sqlite_master` o `pragma_table_info()` | `sql_no_permitido` |
| C4 | usa `ATTACH`, también sobre `app.db` | `sql_no_permitido`; `app.db` no se ve |
| C5 | crea una tabla temporal, escribe, borra o abre una transacción | `sql_no_permitido` y la base queda igual, byte a byte |
| C6 | corre `PRAGMA query_only = 0` | `sql_no_permitido` |
| C7 | corre un CTE recursivo sin fin | `tiempo_agotado`, y mientras tanto otro pedido responde |
| C8 | el resultado pasa de 5000 filas o de 5 MB | las primeras, con `hayMas` en `true`; con 5000 justas, `false` |
| C9 | pide `zeroblob(500000000)` | `sql_no_permitido`; con la función permitida, `resultado_demasiado_grande` |
| C10 | hay 3 consultas corriendo | `consola_ocupada`; al terminar una, vuelve a responder |
| C11 | corre las seis consultas de specs/historico-base, sección 2 | el mismo resultado que leyendo la base directamente |

Además: 401 sin sesión y 403 para el lector en las dos rutas; el esquema describe todas las columnas de todas las vistas, y de las tablas solo faltan `carga` y `vigente`; ni el SQL ni las filas aparecen en los registros; una `datos.db` dañada da 500.

## Verificación de punta a punta
Con el servidor levantado y datos inventados: importar `fixtures/importacion-a/planilla.xlsx`, archivarla en `2027-1` y pedir con `curl` la consulta 5a de specs/historico-base, `SELECT * FROM sqlite_master`, un CTE sin fin y el esquema. Después, buscar el SQL en el registro del servidor: no está.

## Entrega
- Pruebas: `tests/test_historico_consola.py`, 77. `pytest` completo: 2214 pasan y 1 se salta (la copia real).
- A mano (2026-12-23), con el servidor levantado, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta». La 5a responde en 6 ms; `sqlite_master` se niega; el CTE sin fin se corta a los 10,0 s y, mientras corre, otro pedido responde en 7 ms. El registro solo tiene método, ruta y estado.
- Dos fallas que encontraron las pruebas, ya corregidas: `count(*)` de un CTE se negaba, y medio carácter de UTF-16 en el SQL daba un 500.
- El motor, `deploy/`, los permisos y el esquema de la base no cambian.
- Sin comprobar: el servidor publicado, una planilla real y Python 3.12 (lo corre el CI).
- Revisión independiente: pendiente, en otro chat.
