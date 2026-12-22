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
