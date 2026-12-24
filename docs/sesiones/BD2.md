# BD2 · Alumnos por periodo

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/` e `importacion/`.
- **Depende de:** BD1 y 13d (guarda RUT: solo se entra con cuenta).
- **Lee antes:** «Qué dejó» de BD1; ARQUITECTURA «Base histórica (A19)»; `backend/app/importacion/hojas.py › leer_alumnos`; HANDOFF §13, V-03, V-20, V-25 (los ejemplos de consulta), V-26 y V-27; `docs/PREGUNTAS.md`, Histórico 4 y 6 a 8.

## Encargo

**Por qué existe.** La hoja ALUMNOS de la planilla con que se planifica un periodo dice lo que cada alumno cursa en el periodo anterior: es el insumo de la predicción, no su resultado [OBS, verificador del 2026-12-22]. Para comparar una predicción con lo que pasó hacen falta los alumnos del periodo siguiente. Esta sesión los guarda por periodo. Trabaja solo con alumnos inventados: ningún archivo real se carga antes de la 13d y Respaldo (A15).

**Qué hace.**

- Una ruta nueva, `/alumnos/importar`, declarada en `app.main` (el prefijo `/api` lo pone `app/sitio.py`). Reutiliza `leer_alumnos`; no duplica la lectura. Hoy los alumnos llegan solo dentro de la planilla, en la hoja obligatoria ALUMNOS, con 5 columnas.
- Cada carga de alumnos dice **qué periodo cursan** esos alumnos, que no es el periodo que se planifica.
- Decide, en el SPEC (Histórico 4): si ALUMNOS sigue siendo obligatoria en `/importar` y cuál de las dos fuentes alimenta la predicción si difieren.
- La asignatura que cursa un alumno se guarda con su orden: el motor no quita repetidos y un alumno puede traer dos paralelos de la misma asignatura. El paralelo se normaliza con el modo de la carga, porque tal como viene no calza con el del horario.
- **Guarda el RUT** (V-26, [CONF]): es lo que une al mismo alumno entre periodos. Se lee en una función aparte y va directo a la tabla de alumnos: `leer_alumnos` sigue sin entregarlo, para que no llegue al escenario ni al motor.
- Normaliza el RUT antes de guardarlo (puntos, guion, `k` mayúscula o minúscula, ceros a la izquierda) y comprueba el dígito verificador; con dos escrituras, el mismo alumno contaría como dos. Qué se hace con un RUT vacío, inválido o repetido lo fija el SPEC, con un aviso que dice la hoja y la celda, nunca el valor.

**Lo que respondió Ignacio el 2026-12-22, por escrito (V-26, [CONF]).**

- El RUT es la **primera columna** de la hoja de alumnos. Las demás son las de la copia anonimizada que tiene el equipo, donde esa columna se llama `id_anonimo`.
- «Los mejores alumnos» se mide con **«Prom. Ponderado», dentro de cada carrera y año de ingreso**. Esta sesión guarda las dos columnas, el promedio y el año de ingreso, en la tabla de alumnos del periodo. Igual que el RUT, se leen en la función aparte: no llegan al escenario, al motor, a un aviso ni a lo que se exporta.
- Antes de empezar, pide al equipo los **encabezados exactos** de esa copia (Histórico 8): solo los encabezados, ningún dato. La copia no entra al repositorio; los fixtures son inventados.
- Sus ejemplos de consulta (V-25) que dependen de esta sesión: quién cursa una asignatura por segunda vez o más; quién cursaba el semestre pasado, no aparece en este y no ha egresado; quién está por egresar y qué le falta; y cuántos alumnos tuvo cada paralelo, para comparar con la predicción (Histórico 7). El SPEC dice con qué consulta se responde cada uno.
- **Egresar no tiene columna** [OBS]: define en el SPEC cómo se deduce (Histórico 6, con propuesta) y anótalo como pregunta para Ignacio.

**Lo que ya se sabe de las columnas de hoy** [OBS]: `opt_faltantes` es obligatoria; vacía cuenta como 0 sin aviso; con una fecha o un texto se salta al alumno. Que el sufijo `_n` sea un índice o la cantidad que falta sigue abierto (V-20): no lo resuelvas aquí. Una fecha en una columna nueva que la predicción no usa no tiene regla (V-27).

**Fuera de alcance.** Otras notas o un ranking ya calculado: se guarda el promedio y el orden lo hace la consulta. Leer la hoja `ProgramacionEnNavegador`. Cambiar la predicción.

**Cierre.** Pruebas de la API con alumnos inventados: dos periodos, un alumno con dos paralelos de una asignatura, una fecha en una celda, el mismo RUT escrito de dos formas en dos periodos (es un solo alumno), el promedio y el año de ingreso guardados, y que el RUT y el promedio quedan solo en la tabla de alumnos: ni en un aviso, ni en el escenario, ni en lo que se exporta, ni en un registro. Los RUT de las pruebas son inventados.

## Qué dejó

Hecha (2026-12-24, Samuel Astudillo; SPEC en `specs/alumnos-periodo/`, con las consultas de Ignacio escritas). No toca el motor, `frontend/`, `deploy/` ni la predicción.

- **`POST /alumnos/importar`** guarda los alumnos de un periodo en `datos.db`; **`GET /alumnos/cargas`** dice qué hay, y **`DELETE /alumnos/cargas/{periodo}?confirmar=true`** los quita. Solo administradores. Listar y quitar no estaban en la ficha: un archivo con RUT cargado por error tiene que poder quitarse.
- **Cuatro tablas con su vista** (versión 2 de `datos.db`): `alumnos_cargas`, `alumnos`, `alumno_cursa` y `alumno_no_aprobadas`. El RUT y el promedio están solo en `alumnos`; las demás usan `alumno`, un número que vale dentro del periodo.
- **No cuelgan de la carga del horario:** archivar de nuevo o quitar un horario no toca a los alumnos.
- **Una sola carga por periodo.** La segunda da 409, y con `reemplazar=true` borra la anterior.
- **El encabezado del año de ingreso no se conoce** (Histórico 8): se indica al cargar, en `columna_ingreso`. Cuando se sepa, va en `COLUMNA_INGRESO` de `importacion/alumnos.py`.
- **Histórico 4** [PROP]: ALUMNOS sigue siendo obligatoria en `/importar` y es la única que alimenta la predicción.
- **Un cambio en `/importar`:** los avisos de la hoja ALUMNOS ya no copian el texto de la celda, porque podía ser un RUT y quedaba en el escenario. La hoja, la celda y el mensaje siguen igual.
- **De la revisión (2026-12-24):**
  - `/importar` también cambió: salta con aviso (`tipo_invalido`) la fila de ALUMNOS que trae algo con forma de RUT en una de sus 5 columnas. Antes, con las columnas corridas, el lector lo veía en la predicción. `specs/importacion/SPEC.md` todavía no lo dice.
  - Reconocer un RUT está en `app/rut.py` (`trae_rut`); lo usan la importación y la pregunta a la IA.
  - Aviso nuevo, `rut_dudoso`: un RUT corto y sin guion puede ser el de otra persona. La pantalla de carga tiene que destacarlo.
  - La consulta 3a del SPEC ahora incluye las asignaturas que se predijeron y nadie cursó. Para la BD4: cópiala de ahí.
- `app.db` sigue en la versión 3. **Al publicar:** el código anterior no lee `datos.db` en la versión 2: `/historico` daría 500 y lo demás funcionaría.
- Verificado: 81 pruebas nuevas (31 de la revisión) y `pytest` completo en Linux, 2476 pasan y 1 se salta (antes, 2395); a mano con el servidor. **Sin comprobar:** un archivo real y el servidor publicado.

## Para las siguientes

- **Para la BD4:** `app.db` sigue en la versión 3. Las consultas de la sección 5 del SPEC sirven como primeras consultas guardadas.
- **Para la planificación:**
  - Ninguna ficha tiene la pantalla para cargar alumnos: hoy solo se puede por la API. Tiene que pedir el periodo que **cursan**, mostrar los avisos, y confirmar al reemplazar y al quitar.
  - Histórico 4 y 7 quedan resueltas como propuesta. Histórico 6 y V-27 tienen propuesta aplicada y siguen sin respuesta de Ignacio. Histórico 8 sigue abierta.
  - `specs/importacion/SPEC.md` no dice que los avisos de ALUMNOS van sin texto.

## Preguntas que deja

- SPEC alumnos-periodo 1 (equipo): los encabezados exactos y si el RUT trae el dígito verificador en la misma celda. Es Histórico 8. Frena cargar un archivo real sin escribir el encabezado a mano.
- SPEC alumnos-periodo 2 (Ignacio): ¿sirve la regla de egreso? Es Histórico 6. No frena ninguna: vive en las consultas.
- SPEC alumnos-periodo 3 (Ignacio): una fecha en el promedio o el ingreso deja la celda vacía, con aviso. Es V-27. No frena ninguna.
- SPEC alumnos-periodo 4 (equipo): ¿un alumno con dos carreras viene en dos filas? Hoy se carga solo la primera. No frena ninguna.
