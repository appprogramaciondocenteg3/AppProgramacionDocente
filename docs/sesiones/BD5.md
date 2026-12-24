# BD5 · IA: de la pregunta al script

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/`.
- **Depende de:** BD3. Se hace con un proveedor simulado; la llave real se pone después, en el servidor (abajo).
- **Lee antes:** HANDOFF §13, V-25; «Qué dejó» de BD3 y de la 13d; ARQUITECTURA A16 y «Base histórica (A19)»; `docs/PREGUNTAS.md`, Histórico 5.

## Encargo

**Es lo que pidió Ignacio** [CONF Ignacio 2026-12-22]: «una IA integrada que pueda resolver consultas en lenguaje natural» y que, al hacer la consulta, «genere un script». La usan **solo las cuentas de administrador**, porque cuesta plata. El proveedor es **Claude** (Anthropic) y la llave la entrega Ignacio.

**Qué hace** [PROP planificación]. Una ruta, bajo `/historico`, que recibe una pregunta escrita y devuelve un script SQL para la consola de BD3. La persona lo lee y lo corre: la IA no ejecuta nada (V-25).

**Reglas.**

- Al proveedor se envían el esquema, tal como lo entrega la BD3, y la pregunta. **Nunca** filas ni valores de ejemplo.
- La llave va fuera del repositorio, que es público (A16), en un archivo del servidor fuera de la carpeta clonada, con `chmod 600`: `deploy/config.env` no se sube, pero está dentro de ella. No se reutiliza la de otro proyecto de esa máquina.
- Solo administradores: 403 para un lector.
- Una pregunta que trae un RUT se rechaza antes de enviarla, con un mensaje que lo explica [PROP].
- La llave es de la **API de Claude** (consola de Anthropic). Una suscripción de Claude Code no sirve para que la app haga pedidos. El modelo es **Haiku 5.5 (`claude-haiku-5-5`) con razonamiento medio** (effort medium) [CONF Ignacio 2026-12-22, por escrito]; los dos van en la configuración, no escritos en el código.
- Un tope de gasto en la app, de **unos US$10 al mes y que se pueda cambiar** sin tocar el código [CONF Ignacio 2026-12-22]; en las pruebas puede pasarse. Al llegar al tope, un error claro y la consola sigue funcionando.

**Ya no falta nada de Ignacio** (2026-12-22): dio el tope y el permiso para enviar las preguntas y la estructura de la base. La llave la tiene él y pregunta dónde ponerla: tu SPEC y `deploy/README.md` lo dicen paso a paso (qué archivo, en qué carpeta, con qué permisos), para que la ponga él o un integrante directamente en el servidor. Nunca pasa por un chat, por el repositorio ni por el documento del grupo. **Del equipo (Histórico 5):** comprobar que el servidor tiene salida HTTPS hacia la API de Claude.

**Fuera de alcance.** La pantalla (16m).

**Cierre.** Pruebas con un proveedor simulado: lo que se envía no contiene ninguna fila; con una cuenta de lector, 403; una pregunta con un RUT no sale del servidor; sin llave configurada, un error claro y la consola sigue funcionando.

## Qué dejó

- SPEC en `specs/historico-ia/`, con el pedido completo que se envía en `pedido-ejemplo.json`. No toca el motor, `datos.db`, los permisos ni `frontend/`.
- **`POST /historico/ia`**, con `{"pregunta": "…"}`, responde `{"sql": "…", "aviso": null}`. Solo administradores. La IA no corre nada.
- **Qué sale del servidor:** instrucciones fijas, `consola.esquema()`, las funciones permitidas y la pregunta. Una pregunta con forma de RUT no sale.
- **El script se revisa sin correrlo** (`Consola.revisar`, con `EXPLAIN`). Si no pasa, se entrega igual, con `aviso`.
- **El gasto** se anota por mes en `app.db`, tabla `gasto_ia` (versión 2 de esa base: el código anterior no arranca sobre ella). Se reserva el máximo antes de enviar, así que dos preguntas a la vez no pasan el tope.
- **La configuración** son las variables `IA_*` de `deploy/comun.sh`; el tope se cambia en `deploy/config.env`. **La llave** va en `~/programacion-docente-datos/llaves/claude.txt`: los pasos están en `deploy/README.md`, «La llave de la IA». Al publicar hay que correr una vez `deploy/actualizar.sh --forzar`.
- **`backend/tests/servidor_ia_simulada.py`:** la API en el puerto 8000 con una IA simulada, sin llave ni internet.
- Dependencia nueva: `anthropic`, el SDK oficial.
- Un arreglo en la consola: con SQLite 3.55, un CTE que se duplica daba `sql_invalido` y no `consulta_demasiado_compleja`.
- Verificado: `pytest` completo, 2338 pasan y 1 se salta, con Python 3.12 y 3.13; a mano con el servidor simulado. **Sin comprobar: la API de verdad**, la calidad de los scripts, el costo real y el servidor publicado.
- **La revisión (2026-12-23)** corrigió tres defectos: formas de escribir un RUT que sí salían, cabeceras de otro proyecto que el SDK agregaba al pedido y un 500 con medio carácter en la respuesta. No cambia la ruta ni sus códigos. `pytest`: 2361 pasan y 1 se salta.

## Para las siguientes

- **Para la 16m:**
  - Levanta `.venv/bin/python tests/servidor_ia_simulada.py` desde `backend/` y `npm start`. Al partir escribe las cuentas y las palabras que cambian la respuesta: «roto», «interna», «egresaron» y «caída».
  - **Con `aviso`, el script se muestra igual**, y el aviso al lado: trae `codigo` y `mensaje`, listo para mostrar. Que el aviso sea `null` dice que el script corre, no que responda bien la pregunta: por eso empieza con un comentario que dice qué muestra y qué supuso.
  - Los errores traen `codigo` y `mensaje`, listo para mostrar. Con 422: `pregunta_vacia`, `pregunta_demasiado_larga` (2000 caracteres), `pregunta_invalida`, `pregunta_con_rut` e `ia_sin_script` (dice qué dato falta). Con 409: `ia_ocupada` e `ia_tope_alcanzado`. Con 503: `ia_sin_configurar`, `ia_llave_rechazada` e `ia_no_disponible`.
  - Con cualquiera de ellos la consola sigue funcionando: no borres la pregunta ni lo que haya en el editor.
  - Puede tardar hasta unos 75 segundos: muestra que está esperando y no dejes mandar otra. Cerrar la página no detiene el pedido, y se cobra igual.
  - Di junto al campo que salen la pregunta y la estructura de la base, nunca las filas; que no se escriba un RUT, y que **un nombre escrito en la pregunta sí sale**. Cada pregunta va sola: la IA no recuerda la anterior.
- **Para la BD2:** tus vistas llegan a la IA con solo estar en `descripcion.py › VISTAS`. Lo que escribas ahí **sale del servidor**: ningún valor real como ejemplo. Cambia `specs/historico-ia/pedido-ejemplo.json`, que una prueba compara.
- **Para la BD4:** `app.db` va en la versión 2; tu tabla es otro elemento de `cuentas/base.py › _VERSIONES`.
- **Para la planificación:** Histórico 5 se responde con el paso 2 de «La llave de la IA» (`deploy/README.md`). ARQUITECTURA «Base histórica (A19)» todavía dice que falta la IA.

## Preguntas que deja

- SPEC historico-ia 1 (equipo): ¿el servidor llega a la API de Claude? Es Histórico 5. No frena la 16m, que se prueba con la IA simulada; frena usarla.
- SPEC historico-ia 2 (equipo): con la llave puesta, ¿qué tan buenos son los scripts y cuánto cuesta cada pregunta? No frena ninguna.
