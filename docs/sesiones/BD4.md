# BD4 · Consultas guardadas, con dueño y compartir

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/`.
- **Depende de:** BD3.
- **Lee antes:** «Qué dejó» de BD3 y de la 13d; ARQUITECTURA A7 y «Base histórica (A19)»; HANDOFF §13, V-15.

## Encargo

**Qué hace.** Guardar una consulta de la consola con un nombre, volver a correrla y compartirla. Se guardan en `app.db`, un archivo aparte que la consola no abre (A19): ahí va lo que es de la aplicación y no del histórico.

**El dueño es la persona** [CONF Ignacio 2026-12-22, por escrito; HANDOFF V-15]: las acciones se registran con la persona, visible solo para administradores. El dueño de una consulta es la cuenta que la guardó (la 13d dice en «Para las siguientes» qué identificador usar).

**Aviso de la planificación del 2026-12-22.** El equipo tomó una decisión sobre compartir consultas que esta planificación no tuvo a la vista. Antes de empezar, pídela y anótala en tu SPEC.

**Fuera de alcance.** La IA (BD5) y la pantalla (16l).

**Cierre.** Pruebas de la API con usuarios inventados: quien no es dueño ni tiene la consulta compartida no la ve; la consola sigue sin ver `app.db`.
