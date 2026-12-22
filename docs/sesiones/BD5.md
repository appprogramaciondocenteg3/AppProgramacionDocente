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
