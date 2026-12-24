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

## Qué dejó

Hecha (2026-12-24, Sofía; SPEC en `specs/consultas-guardadas/`, con la decisión del equipo sobre compartir). No toca el motor, `frontend/`, `deploy/`, la consola ni `datos.db`.

- **Ocho rutas bajo `/historico/guardadas`,** solo para administradores: guardar, listar, abrir, cambiar, borrar, correr, dar y quitar acceso. Correr no estaba en el pedido, pero sí en el encargo.
- **El administrador principal es nuevo:** ve y cambia todas, y es el único que da acceso. Hay uno o ninguno, y se designa en el servidor con `deploy/cuenta-admin.sh principal`. No es un tipo de cuenta: `/sesion` y `/cuentas` no cambian.
- **Con un lector no se comparte** (422): correr una consulta muestra el RUT, que ven solo los administradores (V-26).
- **Un RUT se rechaza al guardar,** en el nombre y en el SQL, y también cualquier número de 7 o más cifras.
- **Correr pasa por la misma `Consola`:** mismos límites y los mismos 3 turnos. La consola sigue sin abrir `app.db`, con prueba.
- **Las consultas de una cuenta desactivada se quedan,** y el principal las sigue viendo.
- **Se anotan** dar y quitar acceso y borrar, con el número de la consulta y no su nombre. `GET /acciones` trae dos claves más: `guardadaId` y `paraPersona`.
- **Al publicar:** `app.db` pasa a la **versión 4**, y el código anterior no arranca sobre ella. Después hay que designar al principal; mientras tanto, cada uno usa lo suyo y nadie comparte.
- Verificado: `pytest` completo en Linux, 2521 pasan y 1 se salta (45 nuevas), y el recorrido del SPEC con el servidor. **Sin comprobar:** el servidor publicado y Windows.
- **Revisada el 2026-12-24** (SPEC, «Revisión»). `deploy/cuenta-admin.sh principal` funciona tal cual. Para la pantalla:
  - Un nombre sin ningún carácter visible da `nombre_invalido`.
  - Dar acceso a un dueño desactivado o de lector da `cuenta_inactiva` o `cuenta_de_lector`, no `acceso_innecesario`.
  - La regla del RUT también rechaza muchos ids de escenario y huellas de archivo (vista `cargas`): el mensaje del 422 no da salida para esos, salvo correrla sin guardarla.

## Para las siguientes

- **Para la pantalla de consultas guardadas** (sin ficha, Histórico 10):
  - Las respuestas y los errores están en el SPEC, sección 3. Todo error trae `mensaje`, listo para mostrar.
  - **Muestra u oculta con `puede`** (`editar`, `borrar`, `compartir`). Correr se puede siempre que se ve. `accesos: null` es «no te toca saberlo»; `[]`, «con nadie».
  - `principal` es a quién pedirle acceso. Si es `null`, nadie puede compartir: dilo.
  - La lista no trae el SQL: pide la consulta al abrirla. Al ponerla en el editor, sigue lo que dejó la 16m: pregunta antes de reemplazar y deja `script` en `null`.
  - Correr con lo que hay en el editor es `POST /historico/consola`; `…/correr` corre lo **guardado**. Si se tocó el texto, no uses la segunda. Su `version` dice qué texto corrió.
  - Cambiar y borrar llevan la `version` que se abrió. Con 409 `version_desactualizada`, no reintentes solo ni pierdas lo escrito: ofrece abrir la nueva.
  - Borrar lleva `confirmar=true` solo después de que la persona confirme. Di cuántas personas la pierden.
  - Para elegir a quién darle acceso, `GET /cuentas`: solo las activas de administrador, sin el dueño ni el principal.
  - **Junto al campo, di** que el administrador principal ve todas, que no se escriba un RUT y que el nombre de un alumno sí se guarda.
  - Dos consultas pueden llamarse igual: muestra el dueño.
  - Si cambia la cuenta, crea de nuevo el campo del nombre (16l, «Rehacer»).
  - En «Quién hizo qué» faltan las frases de `compartir_ejecutar`, `compartir_editar`, `quitar_acceso` y `borrar_guardada`; hoy sale el código. El texto que dice qué se anota también queda corto.
  - Las seis consultas de specs/alumnos-periodo, sección 5, no se crean solas: las guarda una persona.
- **Para la planificación:**
  - `deploy/README.md` no nombra `deploy/cuenta-admin.sh principal`; va en la tabla y en los pasos de publicar.
  - ARQUITECTURA «Base histórica (A19)» todavía dice que faltan las consultas guardadas y que `app.db` va en la versión 3; `CLAUDE.md` también dice que falta la BD4.
  - La decisión sobre compartir no está en ARQUITECTURA A7 ni en HANDOFF V-15. Es del equipo.

## Preguntas que deja

- SPEC consultas-guardadas 1 (equipo): otro administrador puede cambiarle la contraseña al principal y entrar como él, o desactivarlo. ¿Se impide? No frena ninguna.
- SPEC consultas-guardadas 2 (Ignacio): ¿está bien que dé acceso solo él, y no el dueño de cada consulta? Conviene saberlo antes de la pantalla.
- SPEC consultas-guardadas 3 (equipo): ¿hace falta pasar una consulta de un dueño a otro? No frena ninguna.
