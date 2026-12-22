# SPEC — ingreso: cuentas, sesión y permisos en la API

## Encargo
- Funcionalidad y responsable: ingreso con correo y contraseña, cuentas de administrador y de lector, y permisos en todas las rutas. Equipo, con Claude Code.
- Sesión: **13d · Ingreso, cuentas y roles** (`docs/sesiones/13d.md`). Tipo: API (`backend/app/`); el motor no se toca.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación (administrador) trabaja con datos reales en una dirección pública y decide quién más entra, con qué permiso, y cuándo levantar la clave protegida. Un lector consulta sin poder cambiar nada.
- Estado: implementado; las reglas [PROP] esperan al equipo. Ajustado el 2026-12-22 a la respuesta de V-15 («Ajuste por V-15»).
- Fecha y resultado de la revisión: 2026-12-22, revisión independiente en otro chat: no se pudo saltar el ingreso; tres correcciones (H1 a H3). Ver «Revisión».

## Comportamiento actual y cambio solicitado

**App antigua [OBS]:** no hay cuentas; edita quien tenga permiso de edición sobre la planilla (HANDOFF §2.4).

**Antes de esta sesión:** ninguna ruta pedía nada. Con la dirección y el id de un escenario se podía ver y cambiar. `mover` rechazaba `excepcion`.

**Cambia [CONF Ignacio 2026-12-22, relatado por el equipo; A7, V-15]:** hay cuentas propias, de dos tipos. El **administrador** tiene acceso completo y crea las cuentas, con su correo y contraseña. El **lector** solo mira. La excepción de la clave protegida la confirma solo un administrador (RC2).

**Decisión del equipo (2026-12-22):** el ingreso es siempre obligatorio, sin una variable que lo apague. Como la pantalla de ingreso es la 16k, **la 13d y la 16k se fusionan juntas**: la 16k parte de la rama de la 13d. Con la 13d sola en `main`, la app publicada no se podría usar.

**Fuera de esta entrega:** `frontend/` (16k y 16o), recuperar la contraseña por correo, borrar cuentas (se desactivan), el historial de quién movió qué (MOCKUP 2) y la consola (BD3).

## Datos e interfaces

### Dónde se guarda
`app.db`, en la carpeta `BD_RUTA` (A19), con `sqlite3` de la biblioteca estándar y `PRAGMA user_version` [PROP]. La carpeta va fuera del repositorio; si apunta dentro, el servidor no arranca. **Sin `BD_RUTA`, todo responde 503 `sin_base` salvo `/salud`**: nunca queda abierto por falta de configuración.

- `cuentas`: `id`, `correo` (único, en minúsculas), `tipo` (`administrador` o `lector`), `activa`, `contrasena` (el hash), `debe_cambiar`, `creada`.
- `sesiones`: el sha256 del token (nunca el token), la cuenta y cuándo vence.

### Permisos por ruta
Se comprueban en un solo lugar (`cuentas/guardia.py`), antes de leer el cuerpo del pedido. **Lo que no está en esta tabla es solo para administradores**, también una ruta que se agregue después.

| Quién | Rutas |
|---|---|
| Cualquiera | `GET /salud`, `POST /sesion`, `DELETE /sesion` |
| Con sesión, aunque deba cambiar su contraseña | `GET /sesion`, `PUT /sesion/contrasena` |
| Lector y administrador | `GET /escenarios/…`; y las que consultan con `POST /escenarios/{id}/…`: `choques`, `sugerencias`, `analisis`, `simular`, `agregar/simular`, `exportar` |
| Solo administrador | Todo lo demás: `/importar`, `/escenarios/importar`, `configuracion`, `prediccion`, `cambios`, `deshacer`, `fotografia` (con `POST`), `/cuentas…`, `/docs`, `/openapi.json` |

### Rutas nuevas
En el servidor llevan delante `/api`.

| Ruta | Pedido | Respuesta |
|---|---|---|
| `POST /sesion` | `{correo, contrasena}` | 200, la sesión y la cookie |
| `GET /sesion` | | 200, la sesión |
| `DELETE /sesion` | | 204, también sin sesión |
| `PUT /sesion/contrasena` | `{contrasenaActual, contrasenaNueva}` | 200, la sesión y una cookie nueva |
| `GET /cuentas` | | `{cuentas: [cuenta]}`, por correo |
| `POST /cuentas` | `{correo, tipo, contrasena}` | 201, la cuenta |
| `PATCH /cuentas/{id}` | `{tipo?, activa?}`, al menos uno | 200, la cuenta |
| `PUT /cuentas/{id}/contrasena` | `{contrasena}` | 200, la cuenta |

La sesión:

```json
{"correo": "lectora@ejemplo.invalid", "tipo": "lector", "debeCambiarContrasena": false,
 "permisos": {"editar": false, "administrarCuentas": false, "usarConsultas": false}}
```

La cuenta: `{"id": 2, "correo": "lectora@ejemplo.invalid", "tipo": "lector", "activa": true, "debeCambiarContrasena": true, "creada": "2026-12-22T12:00:00+00:00"}`. Las rutas usan el `id` y no el correo porque la dirección de cada pedido queda en el registro del servidor.

### Errores
Con `{codigo, mensaje}`, como los demás.

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401 | `sin_sesion` | No hay sesión, venció o se cerró |
| 401 | `credenciales_invalidas` | Al entrar: correo desconocido, contraseña equivocada o cuenta desactivada, sin decir cuál |
| 403 | `sin_permiso` | Un lector pide algo de administrador |
| 403 | `debe_cambiar_contrasena` | Hay sesión, pero falta cambiar la contraseña inicial |
| 403 | `origen_no_permitido` | Un pedido que cambia algo, mandado desde otro sitio |
| 404 | `cuenta_no_encontrada` | |
| 409 | `correo_repetido`, `ultimo_administrador` | |
| 422 | `contrasena_actual_incorrecta`, `contrasena_igual`, `correo_invalido`, `contrasena_invalida` | 422 y no 401: la sesión sigue abierta |
| 429 | `demasiados_intentos` | Con `segundos` y `Retry-After` |
| 500 | `cuentas_ilegibles` | `app.db` no se puede leer: no se deja pasar |
| 503 | `sin_base` | Falta `BD_RUTA` |

### La excepción (RC2)
El cambio `mover` acepta `"excepcion": {"motivo": "Única sala libre"}`; `motivo` es opcional. `autorizadoPor` y `fecha` los pone el servidor: mandarlos es un 422. El Cambio guarda en `autorizadoPor` el **correo** de quien la confirmó. Un administrador lo ve en `edicion.pendientes` y en la tabla `excepciones` de exportar; un lector recibe ahí «Administrador». Si el destino no tenía clave protegida, no se registra nada; «ocupado» no se levanta nunca.

## Funciones antiguas que cubre
Ninguna fila de `docs/INVENTARIO.md`: la app antigua no tiene ingreso.

## Reglas y decisiones abiertas

**Obligatorias**
- [CONF Ignacio, A7] Dos tipos de cuenta y lo que puede cada uno.
- [CONF, RC2] Solo un administrador levanta la clave protegida, y queda registrado.
- [CONF Ignacio 2026-12-22, por escrito; V-15, HANDOFF §13] Las acciones se registran con la **persona**, visible solo para administradores. `autorizadoPor` guarda su correo, y un lector no lo recibe en ninguna respuesta ni en lo exportado.
- [PROP] Se guarda el correo y no el `id`: el archivo del escenario se entiende solo, y el correo de una cuenta no cambia ni se borra. El lector ve el rol en su lugar, no un campo vacío: así sabe que hubo una autorización.

**Propuestas [PROP]**
1. Contraseña: de 10 a 200 caracteres, sin exigir símbolos. Se guarda con `scrypt` (N = 2¹⁴, r = 8, p = 1), sal de 16 bytes, y el costo junto al hash para poder subirlo. Se normaliza a NFC: una «ñ» escrita en Mac y en Windows es la misma.
2. Sesión: 12 horas desde que se entra, sin renovarse. Sobrevive a un reinicio del servidor. Cookie `HttpOnly`, `Secure`, `SameSite=Strict`.
3. Desactivar una cuenta o cambiarle la contraseña cierra todas sus sesiones. Quien cambia la suya sigue dentro, con una sesión nueva. Un cambio de tipo rige desde el pedido siguiente.
4. Intentos: 5 fallidos por correo o 30 por dirección de origen en 15 minutos. Se cuentan antes de calcular el hash. Viven en memoria: reiniciar el servidor los borra. La dirección de origen es `CF-Connecting-IP`, que pone el túnel (de una IPv6 cuenta su red /64); no se guarda en disco. Consecuencia aceptada: quien conozca un correo puede dejarlo sin entrar mientras insista.
5. No se puede desactivar ni pasar a lector al último administrador activo. Se comprueba en la misma transacción que el cambio.
6. Una contraseña puesta por otra persona se cambia al entrar, y lo exige la API (Ingreso 1). La nueva no puede ser la misma.
7. Una cuenta desactivada se puede reactivar con su contraseña anterior.
8. La primera cuenta se crea con `python -m app.cuentas` en el servidor (`deploy/cuenta-admin.sh`), que pide la contraseña sin mostrarla ni aceptarla como argumento. Con un correo que ya existe, previa confirmación, le pone contraseña nueva, la activa y la deja como administrador: es la forma de recuperar el acceso.
9. El lector puede exportar y simular: no cambia nada.

**Preguntas (equipo; ninguna frena)**
1. ¿Sirven las 12 horas de sesión y los 10 caracteres mínimos?
2. ¿El lector puede exportar? Hoy sí: ve los mismos datos en la pantalla.
3. ¿Se acepta el bloqueo por correo de la propuesta 4?
4. (Revisión del ajuste) El archivo que exporta un administrador lleva el correo de quien autorizó, y al compartirlo lo ve cualquiera. ¿Se deja así, o ahí también va «Administrador»?

## Criterios de aceptación
- Dada la aplicación completa, cuando se pide **cada** ruta sin sesión, entonces 401, salvo las tres públicas. Una ruta nueva sin clasificar cae en el mismo recorrido.
- Dado un lector, cuando pide una ruta de administrador, entonces 403 y el archivo del escenario no cambia.
- Dadas 5 contraseñas equivocadas, cuando se prueba la correcta, entonces 429; pasados 15 minutos, entra.
- Dado un solo administrador activo, cuando se lo desactiva o se lo pasa a lector, entonces 409 y sigue igual. Dados dos que se desactivan a la vez, queda uno.
- Dada una sesión abierta, cuando se desactiva la cuenta o se le cambia la contraseña, entonces el pedido siguiente da 401.
- Dada CCC3003-01 y el destino Ju 7-8 (clave protegida), cuando un administrador mueve sin excepción, entonces 422 `clave_protegida`; con ella se mueve, `autorizadoPor` guarda su correo y sale en la tabla `excepciones`.
- Dado ese cambio, cuando un lector pide cualquier consulta del escenario o exporta (CSV o XLSX), entonces el correo no aparece y en su lugar dice «Administrador»; otro administrador sí lo ve.
- Ni la contraseña ni su hash aparecen en ninguna respuesta ni en el registro.

## Verificación de punta a punta
Con el sitio completo y carpetas temporales: crear la cuenta con el comando; entrar; crear un lector; importar `fixtures/importacion-a/planilla.xlsx`; entrar como lector, cambiar la contraseña, ver el escenario y comprobar que `cambios` da 403; desactivarlo y comprobar que su sesión da 401.

## Entrega
- Pruebas: `tests/test_ingreso.py` (28) y `tests/test_cuentas.py` (15), y dos más en `tests/test_sitio.py`. El recorrido de permisos sale de `app.openapi()`: una ruta nueva entra sola. `pytest` completo: 2053 pasan y 1 se salta (la copia real); antes, 2008. Las pruebas que ya había entran como administrador (`apoyo_escenario.cliente`).
- A mano (2026-12-22), con el sitio completo, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta» entero. `deploy/cuenta-admin.sh` en una terminal no muestra la contraseña, y el registro del servidor no trae correos, contraseñas ni hashes. `iniciar_app` de `deploy/comun.sh` levanta la app con `BD_RUTA`.
- En Chromium, la cookie `Secure` se guarda y se manda en `http://localhost` y en `http://127.0.0.1`, y JavaScript no la ve.
- Ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia; `backend/motor/` no se toca.
- Sin comprobar: Safari, que podría rechazar una cookie `Secure` en `http://localhost` (solo afecta al desarrollo); el servidor real y su `CF-Connecting-IP`; la pantalla (16k).
- Revisión independiente: hecha el 2026-12-22 (abajo).

## Ajuste por V-15 (2026-12-22)

Después de la revisión, en un commit aparte de la Sesión 16k. Ignacio respondió V-15: se registra a la persona, visible solo para administradores.

- `rutas_ediciones.py` guarda `cuenta.correo`. `servicio.cambio_visible` lo reemplaza por el rol, y lo usan los dos lugares por donde sale: `vista_edicion` y `exportar.tabla_excepciones`. **Ocultan por defecto**: solo muestran a la persona si la ruta lo pide con `guardia.ve_personas(pedido)`. Una ruta nueva que se olvide de pedirlo la oculta.
- El archivo del escenario, en el servidor, lleva el correo. El motor no cambia.
- **Un archivo exportado por un administrador lleva el correo.** Si lo comparte, lo ve quien lo reciba.
- El motivo es texto libre y lo ven todos: si el administrador escribe ahí un nombre, el lector lo lee.
- Prueba: `test_solo_un_administrador_ve_quien_autorizo`, que recorre también cada `GET` del escenario (una ruta nueva entra sola).
- Lo que dice «Revisión», abajo, sobre `autorizadoPor` es de antes de este ajuste.
- Verificado: toda la suite del backend (2055 pasan, 1 se salta: la de la copia real)
- Revisión independiente: hecha el 2026-12-22 («Revisión del ajuste por V-15», al final).

## Revisión

Hecha el 2026-12-22 en otro chat (`docs/progreso/2026-12-22-13d-revision.md`). Miró solo el cambio (291afa0) y el criterio de cierre de la ficha; la app antigua no tiene ingreso, así que no hay original que comparar. Se atacó el sitio completo (`app.sitio`, uvicorn y la interfaz compilada) por HTTP, con carpetas temporales y cuentas inventadas. **No se encontró cómo entrar sin sesión ni cómo cambiar algo como lector.**

**Corregido**
- **H1. La dirección de cada persona quedaba en disco.** uvicorn cree por defecto en `X-Forwarded-For` si el pedido llega de 127.0.0.1, como todos los del túnel, y la escribía en `app.log`: lo contrario de la propuesta 4. Se reprodujo con esa cabecera puesta a mano. `iniciar_app` usa ahora `--no-proxy-headers`. `CF-Connecting-IP` se lee igual.
- **H2. El tope por origen se saltaba con IPv6.** Quien tiene una conexión IPv6 dispone de una red /64 entera: 40 intentos desde 40 direcciones de la misma red dieron 40 veces 401. Ahora la red /64 es un solo origen. El tope por correo no se saltaba. Prueba: `test_una_red_ipv6_es_un_solo_origen`, que falla sin el arreglo.
- **H3. `deploy/cuenta-admin.sh <contraseña>` seguía como si nada.** El comando de Python rechaza argumentos, pero el script no se los pasaba: quien la escribiera ahí la dejaba en el historial sin aviso. Ahora se rechaza (salida 2).

**Anotado, sin cambios**
- **H4. Una contraseña nueva no levanta el bloqueo por intentos.** Si alguien falló 5 veces y un administrador le pone otra, sigue en 429 hasta 15 minutos. Lo mismo con `cuenta-admin.sh`; en el servidor se levanta reiniciando la app. Va con la pregunta 3.
- **H5. La guardia solo mira HTTP.** Un WebSocket pasaría sin sesión. Hoy no hay ninguno; quien agregue uno tiene que ampliar `guardia.py`.
- **H6. Memoria.** 60 ingresos a la vez llevaron el proceso de 266 a 571 MB (unos 16 MB por hash) y `/salud` siguió respondiendo en 0,14 s. Está acotado por los hilos del servidor.

**Comprobado, sin cambios**
- Rutas: cada ruta de `openapi.json` con 10 métodos y 16 escrituras (`//`, `/./`, `/../`, `%2F`, `%0A`, `%00`, `;`, mayúsculas, barra final…). Sin sesión solo responden las tres públicas. Como lector, 6426 pedidos: ningún éxito que no sea un `GET`, y el escenario quedó idéntico.
- Intentos: 40 a la vez sobre un correo, con otra dirección en cada uno y variando mayúsculas y espacios: 5 llegan a comprobarse. La demora es la misma si el correo existe, no existe o está desactivado (47 ms).
- Sesiones: desactivar o cambiar la contraseña cierra todas, reactivar no las revive, y un ingreso a la vez que la desactivación tampoco deja una abierta.
- Último administrador: cuatro administradores quitándose el acceso a la vez, 6 veces: siempre quedó uno.
- Excepción: 403 al lector; `autorizadoPor`, `fecha` u otro campo en el pedido, 422; solo en `mover`; el correo no queda en el escenario; un motivo que empieza con «=» sale como texto en el CSV y el XLSX. Que «ocupado» no se levanta se leyó en `validar_mover`; no se provocó por HTTP.
- Registro: después de todo lo anterior, sin contraseñas, hashes, tokens ni correos, y sin errores 500. En `app.db` no están ni la contraseña ni el token.
- `deploy/`: en una copia con `main` instalado, la actualización normal deja todo en 503 `sin_base`, `iniciar.sh` no lo arregla y `actualizar.sh --forzar` sí, como dice la guía. `bases/` queda en 700 y `app.db` en 600.
- **Sin comprobar:** el servidor real, el túnel y sus cabeceras; Safari; la pantalla (16k).
- **Verificado:** `pytest` completo, 2054 pasan y 1 se salta (antes, 2053); `python3 tools/revisar_documentos.py` sin nada por corregir.

### Revisión del ajuste por V-15 (2026-12-22)

En otro chat, con la revisión de la 16k. **No se encontró dónde un lector vea el correo de quien autorizó.** No se cambió el código del servidor.

- **Recorrido:** como lector, 774 pedidos a todas las rutas de `/escenarios`, con `GET`, `HEAD`, `OPTIONS` y su método, con parámetros buenos y malos y seis cuerpos. Se buscó el correo en las respuestas, los errores, las cabeceras y dentro de cada XLSX: ninguno. Tampoco en el registro del servidor. En el archivo del escenario está una sola vez, en `autorizadoPor`.
- **Excepciones de antes del ajuste** (con el rol, sin el campo o vacío): se leen y se exportan sin error. El administrador ve lo que quedó guardado; el lector, «Administrador».
- **«Ocupado»** con excepción, por HTTP: 422 y nada cambia. La revisión de la 13d solo lo había leído.
- **Agregado (sin defecto detrás):** `test_una_excepcion_guardada_antes_del_ajuste_se_ve_igual` y `test_la_excepcion_no_levanta_un_profesor_ocupado`.
- **Las pruebas detectan el error:** se rompió el ajuste en 6 puntos, en una copia, y las 6 veces falló alguna.
- **Anotado:** la interfaz podía registrar a otra persona con dos pestañas abiertas; corregido en la 16k (specs/interfaz-ingreso, H1). La pregunta 4 es nueva.
