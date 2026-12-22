# BD5 · IA: de la pregunta al script

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/`.
- **Depende de:** BD3. Espera las decisiones V-25 y V-15.
- **Lee antes:** HANDOFF §13, V-25; «Qué dejó» de BD3 y de la 13d; ARQUITECTURA A16 y «Base histórica (A19)»; `docs/PREGUNTAS.md`, Histórico 5.

## Encargo

**Es lo que pidió Ignacio** [CONF Ignacio 2026-12-22]: «una IA integrada que pueda resolver consultas en lenguaje natural» y que, al hacer la consulta, «genere un script». Solo él tiene acceso, porque cuesta plata y sale de una API key.

**Qué hace** [PROP planificación]. Una ruta, bajo `/historico`, que recibe una pregunta escrita y devuelve un script SQL para la consola de BD3. La persona lo lee y lo corre: la IA no ejecuta nada. Si Ignacio prefiere que la app lo corra sola, es V-25 (4).

**Reglas.**

- Al proveedor se envían el esquema, tal como lo entrega la BD3, y la pregunta. **Nunca** filas ni valores de ejemplo.
- La llave va fuera del repositorio, que es público (A16), en un archivo del servidor fuera de la carpeta clonada, con `chmod 600`: `deploy/config.env` no se sube, pero está dentro de ella. No se reutiliza la de otro proyecto de esa máquina.
- El acceso se limita a quien tenga el permiso; cómo se le da solo a Ignacio se decide con V-15, porque A7 registra roles y no personas.
- Un tope de uso, porque cada pregunta cuesta.

**Espera a Ignacio (V-25).** Quién contrata la llave y con qué proveedor; si la PUCV permite enviar a un proveedor externo el esquema y las preguntas, que pueden traer datos; y si el script lo corre él o la app. **Y al equipo (Histórico 5):** comprobar que el servidor tiene salida HTTPS hacia el proveedor.

**Fuera de alcance.** La pantalla (16m).

**Cierre.** Pruebas con un proveedor simulado: lo que se envía no contiene ninguna fila; sin el permiso, 403; sin llave configurada, un error claro y la consola sigue funcionando.
