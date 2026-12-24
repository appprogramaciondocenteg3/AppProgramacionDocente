# IA: de la pregunta al script SQL (Sesión BD5)

## Encargo
- Funcionalidad y responsable: recibir una pregunta escrita y entregar un script SQL para la consola. Felipe.
- Sesión y tipo: [BD5](../../docs/sesiones/BD5.md), API.
- Usuario, situación concreta y decisión que necesita tomar: un administrador quiere saber, por ejemplo, qué salas se usaron más, y no escribe SQL. Pregunta, lee el script, lo corrige si quiere y lo corre en la consola de la BD3. La pantalla es de la 16m.
- Estado: hecha el 2026-12-23. Felipe aprobó el plan antes de escribir el código. Revisada el mismo día: tres hallazgos corregidos. Ver «Revisión».

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido. **Decidido por Ignacio** (HANDOFF §13, V-25) [CONF Ignacio 2026-12-22]: API de Claude, modelo `claude-haiku-5-5`, razonamiento medio, tope de unos US$10 al mes que se pueda cambiar sin tocar el código, solo administradores, y permiso para enviar las preguntas y la estructura de la base. La IA entrega el script; no lo corre. **Lo demás de este SPEC es [PROP]** de esta sesión.

**Fuera de alcance:** la pantalla (16m), guardar consultas (BD4), los alumnos (BD2) y conversar con la IA: cada pregunta va sola.

## 1. Qué se envía al proveedor

Un `POST https://api.anthropic.com/v1/messages` por pregunta, con el SDK oficial (`anthropic`, versión 2). Lleva la llave en una cabecera y este cuerpo; **un ejemplo completo, tal cual, está en [`pedido-ejemplo.json`](pedido-ejemplo.json)** (unos 15 KB; una prueba exige que sea igual a lo que se envía):

| Parte | Contenido |
|---|---|
| `model`, `output_config.effort` | `claude-haiku-5-5` y `medium`, desde la configuración |
| `system` | Instrucciones fijas (SQLite, una sola consulta, sin parámetros, vistas y no `t_`, cómo leer las unidades), las funciones de `consola.FUNCIONES` que tenga el SQLite del servidor, y `consola.esquema()` |
| `messages` | Solo la pregunta, tal como se escribió |
| `output_config.format` | Obliga a responder `{"sql", "motivo"}` |

- **Nunca filas ni valores:** el módulo que arma el pedido no recibe la base, así que no puede leerla. Tampoco van los periodos que hay, el correo de quien pregunta ni conversaciones anteriores. Lo prueba un caso que archiva datos inventados y busca esos valores en los bytes enviados.
- El nombre de una persona escrito en la pregunta **sí** sale: es parte de la pregunta. La 16m debe decirlo.
- El SDK escribe el pedido entero en el registro si alguien define `ANTHROPIC_LOG=debug`: se deja su registro fijo en `WARNING`. La dirección va fija, para que una variable de otro proyecto de esa cuenta no la desvíe.

## 2. Una pregunta con un RUT

Se revisa en el servidor, antes de reservar gasto y de abrir la conexión. Responde 422 `pregunta_con_rut`: «La pregunta parece traer un RUT y no se envió. Quítalo y pregunta de otra forma; el RUT puedes escribirlo tú en el script.»

- **Se rechaza:** `12.345.678-5`, `12345678-5`, `12345678K`, `12 345 678 - 5`, `RUT12345678-5`, sin dígito verificador, y cualquier número de 7 cifras o más. También con otros separadores o con ellos mezclados: `12 . 345 . 678 - 5`, `12’345’678`, `12/345/678-5`, `12345.678` (revisión, H1). Antes se normalizan los caracteres raros (guiones largos, cifras de ancho completo, caracteres invisibles).
- **No se exige que el dígito verificador calce:** un RUT mal copiado también identifica a alguien.
- **Pasan:** `2027-1`, `AAA1001-100`, `FIN100-1401`, «2025 2026 2027», `2027-03-15`. 
- Límites: no se detecta un RUT escrito en palabras ni con las cifras agrupadas de otra forma (`1234 5678-5`, `1 2 3 4…`): se confunde con «AAA1001 2027-1» o «semestres 1 2 3 4». Algo como «AAA1001 200-1» se rechaza de más; se prefiere ese error.

## 3. El gasto y el tope

- **Costo** = tokens de entrada × precio + tokens de salida × precio, con lo que informa la API en cada respuesta (el razonamiento cuenta como salida). Precios de hoy, comprobados en la página de Anthropic: US$0,10 y US$0,50 por millón. Una pregunta costaría cerca de US$0,002 (estimado, sin medir): los US$10 alcanzan para miles.
- **Dónde:** tabla nueva `gasto_ia` en `app.db`, una fila por mes (UTC) con millonésimas de dólar y número de pedidos. Ni la pregunta, ni el script, ni quién preguntó.
- **Se reserva antes de enviar** el máximo posible de ese pedido (unos US$0,006) y al responder se cambia por lo real. Si la reserva no cabe, no se envía: dos preguntas a la vez no pueden pasar el tope.
- Si la API responde un error, la reserva se devuelve. Si se corta la conexión o pasa el tiempo, **se conserva**: no se sabe si se cobró.
- **Al llegar al tope:** 409 `ia_tope_alcanzado`, con el tope y desde cuándo se puede de nuevo. La consola sigue igual.
- **Cambiar el tope:** `IA_TOPE_USD=20` en `deploy/config.env` y `deploy/actualizar.sh --forzar` (reinicia solo la app; la URL no cambia). Con 0 se apaga la IA.
- Modelo, razonamiento y precios van en la misma configuración. Quien cambie el modelo cambia los precios.
- Recomendado, además: poner un límite de gasto a la llave en la consola de Anthropic. Es la barrera que no depende de nuestra cuenta.

## 4. Dónde va la llave

En `~/programacion-docente-datos/llaves/claude.txt`: fuera del repositorio clonado y **fuera de `bases` y `escenarios`, para que no entre en los respaldos**. Estos pasos quedan también en `deploy/README.md`. En una terminal del servidor por SSH, **no por Remote Control** (pasaría por un chat):

1. En la consola de Anthropic, crear una llave solo para esta app, con su límite de gasto.
2. Comprobar que el servidor llega a la API, sin llave. Debe mostrar `401`:
   ```bash
   curl -sS -o /dev/null -w '%{http_code}\n' https://api.anthropic.com/v1/models
   ```
3. Crear la carpeta:
   ```bash
   mkdir -p ~/programacion-docente-datos/llaves && chmod 700 ~/programacion-docente-datos/llaves
   ```
4. Guardar la llave. Pide pegarla, no se ve y no queda en el historial:
   ```bash
   ( umask 077; read -rsp 'Pega la llave y presiona Enter: ' llave && printf '%s\n' "$llave" > ~/programacion-docente-datos/llaves/claude.txt && echo ' guardada' )
   ```
5. Cerrar los permisos y mirarlos, sin mostrar el contenido. Debe empezar con `-rw-------`:
   ```bash
   chmod 600 ~/programacion-docente-datos/llaves/claude.txt && ls -l ~/programacion-docente-datos/llaves/claude.txt
   ```
6. Una sola vez, para que la app tome la configuración nueva:
   ```bash
   deploy/actualizar.sh --forzar
   ```

- La app lee el archivo en cada pregunta: cambiar o borrar la llave vale de inmediato, sin reiniciar.
- Se niega a usarla si está dentro del repositorio o si otros usuarios pueden leerla.
- **Aviso:** la cuenta del servidor es compartida. `chmod 600` protege de otras cuentas, no de quien entra con esa misma. Por eso importan la llave propia y su límite.
- Si se expone: anularla en la consola de Anthropic, avisar a Ignacio y repetir desde el paso 1.
- `deploy/CLAUDE.md` suma la regla: Claude en el servidor no abre, muestra ni pide la llave.

## 5. ¿Se revisa el script antes de entregarlo?

**Sí, sin correrlo** [PROP]. La consola lo prepara con `EXPLAIN`, con sus mismas reglas y topes: detecta SQL mal escrito, columnas o funciones que no existen, algo que no sea leer, dos consultas o parámetros. No lee filas, así que se respeta «la IA no lo corre».

- Si no pasa, **se entrega igual con un aviso**: ya se pagó, y suele arreglarse a mano. La consola lo volvería a rechazar al correrlo.
- Si el script nombra una tabla `t_`, también lleva aviso: correría bien, pero con cifras repetidas.
- No se le devuelve el error a la IA para que reintente: costaría el doble. Se puede agregar si en el uso real falla seguido.
- **No comprueba que el script responda bien la pregunta.** Eso lo mira la persona, y por eso empieza con un comentario que dice qué muestra y qué supuso.

## 6. Qué responde la ruta

`POST /historico/ia` con `{"pregunta": "¿Qué salas se usaron más en el último periodo?"}`. Solo administradores: queda cerrada para el lector sin hacer nada (13d). Responde 200:

```json
{"sql": "-- Bloques ocupados por sala…\nSELECT …", "aviso": null}
```

`aviso` es `null` o `{"codigo": "sql_invalido", "mensaje": "SQLite no pudo correr la consulta: no such column: sala."}`: un código de la consola, `script_con_tablas_internas` o `script_sin_revisar` (la consola estaba ocupada o no pudo leer la base).

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401, 403 | los de la 13d | Sin sesión; cuenta de lector |
| 409 | `ia_ocupada` | Ya hay 2 preguntas en curso |
| 409 | `ia_tope_alcanzado` | No cabe en el tope del mes |
| 422 | `pregunta_vacia`, `pregunta_demasiado_larga` (más de 2000 caracteres), `pregunta_invalida` | No se envía nada |
| 422 | `pregunta_con_rut` | No se envía nada |
| 422 | `ia_sin_script` | La IA dice que con estos datos no se puede (el mensaje trae su motivo), no quiso responder o quedó a medias. Se cobra |
| 422 | `pedido_mal_formado` | El de siempre |
| 503 | `ia_sin_configurar` | Falta la llave, un permiso o un valor de la configuración; el mensaje dice cuál |
| 503 | `ia_llave_rechazada` | Anthropic no acepta la llave |
| 503 | `ia_no_disponible` | Sin conexión, saturada, sin saldo o más de 60 s |

- Todos traen `codigo` y `mensaje`, listos para mostrar. No uso 502 ni 504: Cloudflare puede reemplazarlos por su propia página y se perdería el mensaje.
- Tarda unos segundos; como máximo unos 75, bajo los 100 s de la dirección pública. Sin reintentos automáticos, para no pagar dos veces ni pasar ese límite.
- **Registro:** solo estado, tipo de error e id del pedido. Nunca la pregunta, el script ni el texto del error de Anthropic, que podría repetirla.

## 7. Lo que hay que saber de `app.db`

La tabla `gasto_ia` sube `app.db` a la versión 2. El código anterior no arranca sobre esa base («es de una versión más nueva»). Importa si hay que volver a una versión anterior a esta sesión, también cuando `deploy/actualizar.sh` vuelve atrás solo porque la app nueva no arrancó después de abrir la base. Restaurar un respaldo devuelve también el gasto anotado ese día.

## Datos e interfaces
Archivos, todos en `backend/app/historico/`: `ia.py` (configuración y recorrido), `pregunta.py` (RUT, instrucciones y pedido), `gasto.py`, `claude.py` (el único que usa el SDK) y `consola.py` (`Consola.revisar`). Además `cuentas/base.py`, `main.py`, `sitio.py` y `deploy/`. No cambian el motor, `datos.db`, los permisos ni `frontend/`. Consume la ruta la 16m.

Variables, con sus valores en `deploy/comun.sh`: `IA_LLAVE` (ruta del archivo), `IA_MODELO`, `IA_ESFUERZO`, `IA_TOPE_USD`, `IA_PRECIO_ENTRADA` e `IA_PRECIO_SALIDA` (dólares por millón de tokens). Si falta una o no se entiende, solo la IA deja de funcionar: `ia_sin_configurar`.

## Funciones antiguas que cubre
Ninguna.

## Criterios de aceptación

| # | Dado un administrador y un periodo archivado, cuando… | Entonces… |
|---|---|---|
| C1 | pregunta algo | recibe el script, y lo enviado no trae ninguna fila ni valor de la base |
| C2 | pregunta un lector, o alguien sin sesión | 403 o 401, y no sale nada |
| C3 | la pregunta trae un RUT | `pregunta_con_rut`, y no sale nada ni se anota gasto |
| C4 | no hay llave | `ia_sin_configurar`, y la consola responde |
| C5 | lo gastado más el máximo del pedido pasa del tope | `ia_tope_alcanzado`, no sale nada y la consola responde |
| C6 | cambia el mes | se puede preguntar de nuevo |
| C7 | llegan dos preguntas y solo cabe una | sale una sola |
| C8 | la conexión se corta | `ia_no_disponible`, y la reserva se conserva |
| C9 | el script no pasa la consola | se entrega, con `aviso` |
| C10 | se define `ANTHROPIC_LOG=debug` | ni la pregunta, ni el script, ni la llave quedan en un registro |

## Verificación de punta a punta
Con `python tests/servidor_ia_simulada.py` (desde `backend/`), que levanta la API en el puerto 8000 con carpetas temporales, datos inventados y un proveedor simulado: preguntar con `curl` por las salas, por algo sin datos y con un RUT, y correr en `/historico/consola` el script que llega.

Para el proveedor simulado, una palabra de la pregunta elige la respuesta: «roto», «interna», «egresaron» o «caída»; con cualquier otra, un script que corre.

## Preguntas que deja
Ninguna frena la 16m.
1. (Equipo) ¿El servidor llega a la API de Claude? Es Histórico 5: lo responde el paso 2 de «La llave de la IA», en `deploy/README.md`, sin usar la llave.
2. (Equipo) Con la llave puesta: ¿qué tan buenos salen los scripts y cuánto cuesta cada pregunta? Se puede probar con los ejemplos de specs/historico-base, sección 2, y comparar con sus consultas.

## Entrega
- Pruebas: `tests/test_historico_ia.py`, 111. `pytest` completo: 2338 pasan y 1 se salta (la copia real), con Python 3.12 (SQLite 3.45) y 3.13 (SQLite 3.55).
- Se quitaron de a una 19 protecciones: 17 hicieron fallar una prueba. A las otras dos (cifras y signos de ancho completo en un RUT, y las funciones que el servidor no tiene) les faltaba: se agregó, y ahora también fallan.
- A mano, con el servidor simulado: el recorrido de arriba. El registro del servidor solo tiene método, ruta y estado. Los comandos de la llave, en una carpeta aparte y con un texto inventado.
- **Un arreglo en la consola (BD3):** `test_tope_de_memoria` fallaba en `main` con SQLite 3.55, que corta antes el CTE que se duplica, con un error nuevo («too many CTEs»). El tope no fallaba: la respuesta era `sql_invalido`. Ahora es `consulta_demasiado_compleja`, como en las demás versiones. La prueba no cambió.
- **Sin comprobar:** la API de verdad (no se hizo ningún pedido), la calidad de los scripts, el costo real, la salida HTTPS del servidor y el servidor publicado.

## Revisión
Hecha el 2026-12-23 en otro chat (`docs/progreso/2026-12-23-BD5-revision.md`), con Python 3.13 y sin pedidos a la API real. Las cifras de «Entrega» son de antes de ella.

**Lo que se comprobó, con una prueba propia:** el SDK de verdad contra un servidor HTTP local que guardó los bytes recibidos.
- **Ninguna fila ni valor sale.** Se cambiaron por marcas únicas 862 valores, de texto y de número, en todas las columnas de todas las tablas `t_`: ninguna apareció. Además, `datos.db` no se abre hasta que la IA ya respondió; antes solo se abre `app.db`.
- **La llave** va solo en la cabecera `Authorization`. Con el registro en DEBUG, `ANTHROPIC_LOG=debug`, siete estados de error cuyo mensaje repetía la llave y la pregunta, y la conexión caída, no quedó en el registro, en las respuestas ni en los archivos de las dos carpetas. La pregunta tampoco.
- Lector, 403; sin sesión, 401; ninguno envía nada.
- El modelo, los parámetros y los precios calzan con la referencia de la API de Claude (copia del 2026-12-10).

| # | Hallazgo | Corrección |
|---|---|---|
| H1 (alto) | Un RUT salía si traía otros separadores o mezclados: `12  345  678-5`, `12 . 345 . 678 - 5`, `12’345’678-5`, `12/345/678-5`, `12345.678` | `pregunta.py › _RUT`. Las siglas y los periodos siguen pasando |
| H2 (medio) | Con `ANTHROPIC_CUSTOM_HEADERS` de otro proyecto en el entorno, el SDK agregaba sus cabeceras al pedido, también su `x-api-key` | `claude.pedir` quita la variable antes de crear el cliente |
| H3 (bajo) | Medio carácter de UTF-16 en la respuesta de la IA daba un 500, ya cobrado | Es `ia_sin_script` |

También se corrigió en la sección 4 desde qué paso se repite si la llave se expone. Al quitar H2, H3 o los signos combinados de H1, falla alguna prueba.

**Queda abierto.** Un RUT con las cifras agrupadas de otra forma (sección 2), y que `deploy/actualizar.sh` no puede volver solo a la versión anterior si la app nueva falla después de pasar `app.db` a la versión 2 (sección 7).
