# Consola SQL de solo lectura (Sesión BD3)

## Encargo
- Funcionalidad y responsable: correr una consulta SQL sobre el histórico y describir qué se puede consultar. Sofía.
- Sesión y tipo: [BD3](../../docs/sesiones/BD3.md), API.
- Usuario, situación concreta y decisión que necesita tomar: un administrador quiere saber, por ejemplo, qué salas se usaron más en dos periodos, sin pedirle a nadie un informe. La usa desde la pantalla Consultas (16l); la IA (BD5) escribe el SQL, pero lo corre la persona.
- Estado: hecha y revisada el 2026-12-23. Las cifras de los topes y las decisiones de la sección 2 son [PROP] de esta sesión.
- Fecha y resultado de la revisión: 2026-12-23, seis hallazgos corregidos (dos altos). Ver «Revisión».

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
| 422 | `resultado_demasiado_grande` | Una celda, la primera fila o una fila que SQLite ordena o guarda por el camino pasa del tope; o el servidor se quedó sin disco temporal |
| 422 | `consulta_demasiado_compleja` | Pasa del tope de memoria o del tamaño del programa que arma SQLite |
| 422 | `pedido_mal_formado` | El de siempre: falta `sql` o no es texto |
| 500 | `historico_ilegible` | `datos.db` no se puede leer (el de la BD1) |
| 503 | `sin_base` | Falta `BD_RUTA` (la guardia de la 13d) |

## 2. Reglas y decisiones

**Obligatorias** (A7, A19 y la ficha): solo administradores; solo lee y solo `datos.db`; ninguna fila en un registro.

**La seguridad no es la lista blanca.** Es que en `datos.db` no haya nada que un administrador no pueda ver entero (A19, regla 1). La lista impide escribir y salir del archivo. Por eso las tablas `t_` se pueden leer: negarlas no se puede garantizar y no protege nada. El esquema ofrece solo las vistas.

| Tema | Propuesta [PROP] | Por qué |
|---|---|---|
| Qué se permite | `SELECT`, CTE recursivos, leer las vistas y sus `t_`, y una lista de funciones (agregados, ventanas, texto, números y fechas). Todo lo demás se niega: también `sqlite_master`, `pragma_table_info()`, `dbstat`, `json_each` (con `count(*)` también) y `zeroblob` | Lo que no está en la lista nace negado, también lo que agregue una versión nueva de SQLite. Se decide por tabla, nunca por el quinto argumento. `count(*)` de un CTE llega con el nombre del CTE y la columna vacía: se permite, porque no lee ningún valor |
| Segunda barrera | Conexión propia con `mode=ro` y `SQLITE_LIMIT_ATTACHED` en 0 | Si una versión de SQLite dejara pasar algo por el autorizador |
| Tiempo | 10 s | Muy por debajo de los 100 s de la dirección pública. Se mira al correr, al preparar (un CTE que se expande mucho se demora ahí) y al leer las filas |
| Filas | 5000. Se entregan las primeras, con `hayMas` | Un corte avisado sirve más que un error. La persona agrega un filtro o un `LIMIT` |
| Tamaño | 100 KB por celda, 100 columnas y 5 MB en total, contados como se envían (bytes del JSON). El total también corta con `hayMas` | El tope de filas no limita el tamaño de cada una |
| Una sola fila pesada | Al vencer los 10 s, un reloj aparte baja a 1 el largo permitido, y `instr` es propia | SQLite solo mira el reloj en los saltos de su programa: sin esto, muchos `GLOB` en una misma fila pasaban de 100 s |
| Memoria | 256 MB para todo SQLite en el servidor, y 25 000 instrucciones por consulta | Un CTE que se duplica llegaba a varios GB en segundos. SQLite solo tiene ese tope para todo el proceso |
| `printf` y `format` | Las corre el SQLite de una conexión vacía, y se mira el resultado | En SQLite 3.45 un texto que pasa del tope sale `NULL` sin aviso, y `NULL` es «falta el dato» |
| A la vez | 3 consultas; la cuarta recibe 409 | La guardia y todas las rutas comparten los hilos del servidor: sin tope, varias consultas largas detienen a los demás. Cerrar la página no detiene una consulta |
| Valores que JSON no lleva | Un BLOB sale como `x'00ff'`; un infinito, como `Inf`; un entero de más de 2⁵³, como texto; un texto que no es UTF-8, con «�» | El navegador redondearía el entero sin avisar |
| Registros | Ni filas ni SQL. Los 422 no se registran | El SQL puede traer un RUT (V-26) |

**Preguntas que deja.** Ninguna frena la sesión:
1. (Equipo) ¿Bastan 10 s y 5000 filas? Son una propuesta: no hay una planilla real archivada con qué medir.
2. (Equipo) ¿Cuánto disco libre tiene el servidor? Ver el límite de abajo. Si es poco, conviene bajar los segundos.
3. (Equipo) ¿Conviene correr cada consulta en un proceso aparte? Se podría matar a los 10 s justos, y tendría su propio tope de memoria y de disco: cerraría los dos límites de abajo. Cambia la regla «un solo proceso» de A19, así que la revisión no lo hizo.

**Límite conocido.** Ordenar un resultado enorme usa disco temporal del servidor, y SQLite no deja ponerle un tope. Medido aquí en los 10 s: 2,5 GB al cruzar `clases` siete veces con `ORDER BY`, y 9 GB en el peor caso que se probó (filas de 90 KB). Se borra al terminar. El corte puede demorarse un par de segundos más: ese último caso tomó 12,3 s. En la revisión, con cuatro consultas así a la vez, 14,2 s.

**El tope de memoria es de todo el servidor.** Mientras una consulta choca con él, otro pedido que use una base puede recibir un 500. Con tres consultas así repitiéndose durante 12 s, le pasó a 1 de 1325 pedidos. La consulta que choca termina en cerca de un segundo.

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
| C12 | una sola fila lleva muchas funciones pesadas | `tiempo_agotado`, a los 10 s y no después |
| C13 | un CTE se duplica 39 veces | `consulta_demasiado_compleja`, y el servidor sigue |
| C14 | `printf` arma un texto de más de 100 KB | `resultado_demasiado_grande`, nunca `NULL` |

Además: 401 sin sesión y 403 para el lector en las dos rutas; el esquema describe todas las columnas de todas las vistas, y de las tablas solo faltan `carga` y `vigente`; ni el SQL ni las filas aparecen en los registros; una `datos.db` dañada da 500.

## Verificación de punta a punta
Con el servidor levantado y datos inventados: importar `fixtures/importacion-a/planilla.xlsx`, archivarla en `2027-1` y pedir con `curl` la consulta 5a de specs/historico-base, `SELECT * FROM sqlite_master`, un CTE sin fin y el esquema. Después, buscar el SQL en el registro del servidor: no está.

## Entrega
- Pruebas: `tests/test_historico_consola.py`, 77. `pytest` completo: 2214 pasan y 1 se salta (la copia real).
- A mano (2026-12-23), con el servidor levantado, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta». La 5a responde en 6 ms; `sqlite_master` se niega; el CTE sin fin se corta a los 10,0 s y, mientras corre, otro pedido responde en 7 ms. El registro solo tiene método, ruta y estado.
- Dos fallas que encontraron las pruebas, ya corregidas: `count(*)` de un CTE se negaba, y medio carácter de UTF-16 en el SQL daba un 500.
- El motor, `deploy/`, los permisos y el esquema de la base no cambian.
- Sin comprobar: el servidor publicado, una planilla real y Python 3.12 (lo corre el CI).
- Revisión independiente: hecha, abajo. Las cifras de esta sección son de antes de ella.

## Revisión

Hecha el 2026-12-23 en otro chat (`docs/progreso/2026-12-23-BD3-revision.md`), con datos inventados y carpetas temporales, en Python 3.12 y 3.13 (SQLite 3.45) y 3.14 (SQLite 3.53). **No se pudo escribir, abrir otro archivo ni leer un valor fuera de las vistas y sus `t_`.** Los topes sí se podían pasar, y el CI estaba en rojo.

**Corregido, cada uno con su prueba**
- **H1 (alta). Una sola fila pasaba de los 10 s.** SQLite no mira el reloj entre salto y salto: 1440 `GLOB` en una fila seguían corriendo a los 100 s, cuando se cortó la prueba, y 1530 `instr` tomaron 80,7 s. Mientras tanto el turno no se devolvía. Ahora se cortan a los 10,1 s.
- **H2 (alta). La memoria no tenía tope.** Un CTE que se duplica 39 veces, en menos de 3000 caracteres, pidió 6 GB en 13 s, y se detuvo ahí solo por el límite de la prueba. La respuesta era un 500 sin código. Ahora es `consulta_demasiado_compleja` en un segundo, con unos 300 MB.
- **H3 (media). El CI fallaba en las cuatro combinaciones de Python, y era un error de verdad.** En SQLite 3.45, `printf` de más de 100 KB da `NULL` en vez de un error: la consola mostraba «falta el dato». `test_tope_de_cada_celda` lo detectaba; se corrigió el código, no la prueba.
- **H4 (baja). «Unos 5 MB» llegaban a 30 MB** con caracteres de control, a 20 con emojis y a 11 con decimales: se contaban caracteres, no bytes.
- **H5 (baja). `count(*)` de `json_each` y `json_tree` pasaba**, y también `SELECT 1`, por la excepción de la columna vacía. No mostraba datos, pero el SPEC dice que se niegan. Ahora se pregunta a una base vacía si la tabla es de SQLite.
- **H6 (baja). El mensaje de la celda culpaba a un valor** cuando la que pasaba de 100 KB era una fila intermedia, por ejemplo al ordenar.

**Comprobado, sin cambios**
- **Escribir y salir del archivo:** unas 50 formas, casi todas fuera de las pruebas (CTE con `DELETE`, `REPLACE`, `ALTER`, `EXPLAIN PRAGMA`, comentarios y `;` delante, `readfile`, `fts3_tokenizer`, `sqlite_dbpage`, `bytecode`, apagar el tope de memoria). `EXPLAIN SELECT` se permite: muestra el programa y nombres de índices, no datos.
- **Funciones permitidas:** ninguna escribe ni lee archivos. Unas 180 000 consultas al azar antes de los cambios y 50 000 después: ningún 500 ni error sin código, y los tres turnos quedaron libres.
- **Los demás:** con una consulta sin fin corriendo, otro pedido responde en 3 ms. Armar la respuesta más grande detiene al servidor menos de 50 ms.
- **Registros:** con el servidor real en modo `debug`, un RUT inventado en ocho pedidos (bien, mal escrito, negado, JSON roto, tiempo, memoria y base dañada) no aparece.
- **Filas:** 5000 justas, 5001 y el corte por tamaño, bien. Los valores especiales, bien.
- **Esquema:** todas las columnas están, y las unidades calzan con lo que hace `volcado.py`.
- **Pruebas:** se quitaron de a una 33 protecciones. Al principio cinco no hacían fallar nada: cuatro tienen ahora su prueba y la quinta sobraba, así que se sacó. Las pruebas de la consola pasaron en todas las corridas, también con la máquina cargada.

**Queda abierto.** La pregunta 3, y el disco temporal (pregunta 2), que la revisión no cambió.
