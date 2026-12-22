# BD2 · Alumnos por periodo

- **Tipo:** API. **Carril:** Histórico. **Módulo:** `backend/app/historico/` e `importacion/`.
- **Depende de:** BD1. Espera la decisión V-26.
- **Lee antes:** «Qué dejó» de BD1; ARQUITECTURA «Base histórica (A19)»; `backend/app/importacion/hojas.py › leer_alumnos`; HANDOFF §13, V-03, V-20, V-26 y V-27; `docs/PREGUNTAS.md`, Histórico 4.

## Encargo

**Por qué existe.** La hoja ALUMNOS de la planilla con que se planifica un periodo dice lo que cada alumno cursa en el periodo anterior: es el insumo de la predicción, no su resultado [OBS, verificador del 2026-12-22]. Para comparar una predicción con lo que pasó hacen falta los alumnos del periodo siguiente. Esta sesión los guarda por periodo. Trabaja solo con alumnos inventados: ningún archivo real se carga antes de V-25, la 13d y Respaldo (A15).

**Qué hace.**

- Una ruta nueva, `/alumnos/importar`, declarada en `app.main` (el prefijo `/api` lo pone `app/sitio.py`). Reutiliza `leer_alumnos`; no duplica la lectura. Hoy los alumnos llegan solo dentro de la planilla, en la hoja obligatoria ALUMNOS, con 5 columnas.
- Cada carga de alumnos dice **qué periodo cursan** esos alumnos, que no es el periodo que se planifica.
- Decide, en el SPEC (Histórico 4): si ALUMNOS sigue siendo obligatoria en `/importar` y cuál de las dos fuentes alimenta la predicción si difieren.
- La asignatura que cursa un alumno se guarda con su orden: el motor no quita repetidos y un alumno puede traer dos paralelos de la misma asignatura. El paralelo se normaliza con el modo de la carga, porque tal como viene no calza con el del horario.
- El número de fila del alumno no conserva el orden de la hoja, que trae el RUT: se baraja al guardar [PROP planificación].

**Espera a Ignacio (V-26).** Sin su respuesta no se sabe (a) si hay un seudónimo estable para reconocer al mismo alumno entre periodos, lo que cambia «no pedir ni guardar RUT» (HANDOFF §0 y §8), ni (b) qué columnas trae el archivo de la universidad. Si no acepta el seudónimo, la columna no existe: dejarla vacía hace que las consultas devuelvan menos filas sin avisar. Si lo acepta, el SPEC dice dónde vive la clave (en el servidor, fuera del repositorio y de la base) y cómo se respalda: si se pierde, no se puede unir lo anterior con lo nuevo.

**Lo que ya se sabe de las columnas de hoy** [OBS]: `opt_faltantes` es obligatoria; vacía cuenta como 0 sin aviso; con una fecha o un texto se salta al alumno. Que el sufijo `_n` sea un índice o la cantidad que falta sigue abierto (V-20): no lo resuelvas aquí. Una fecha en una columna nueva que la predicción no usa no tiene regla (V-27).

**Fuera de alcance.** Notas, promedio o ranking: hoy no se lee ninguna columna de rendimiento y «los mejores alumnos» no se puede responder (V-26). Cambiar la predicción.

**Cierre.** Pruebas de la API con alumnos inventados: dos periodos, un alumno con dos paralelos de una asignatura, una fecha en una celda, y que el RUT no queda en la base ni en un aviso.
