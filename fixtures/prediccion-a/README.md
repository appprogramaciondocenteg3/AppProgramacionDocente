# Predicción A (inventado)

Datos inventados para la predicción (Sesión 14a, `specs/prediccion/SPEC.md`). Las siglas, carreras y alumnos no existen; los nombres de carrera imitan solo la forma que esperan las reglas de `carreraDe_`.

Forma: las filas de cada hoja como las da `getValues()` (fila 0 = encabezados), en JSON. Es la entrada de `leerMallas_`, `leerAlumnos_` y `paresIncompatibles_`; no es el formato de importación (13a).

## Archivos

- `mallas.json` (hoja MALLAS): 5 mallas que reconoce `carreraDe_` (ICI, ICD, INF, ICI_ e INF_) y dos sueltas (`2024`, que como clave numérica va primero en `Object.keys`, y `XYZ`). Cubre: columna extra (`Nombre`), HOM con una y dos alternativas, alternativa que no está en MALLAS (`MAT2003`, `NOEXISTE`) y alternativa que no se dicta (`ICI6200`, `ICI4100` desde ICI_), clave repetida que suma prerrequisitos (`ICI3150`), homologaciones (`MAT1010` → MAT1001, `ICI3170` → ICD3153), `Cr.` y `prob_aprob` con coma, semestre y probabilidad vacíos, carrera en minúsculas y filas sin clave o sin carrera.
- `alumnos.json` (hoja ALUMNOS, columnas en otro orden y con `rut`): 20 filas. Carreras con y sin tildes, plan 101-1 (→ ICI_), sin carrera reconocida, fila vacía, `codigo` numérico, cursos en curso con sufijo (`ICI2140-1`, `FIN100-14-2`), cursos OII, pendientes fuera de la malla (`ZZZ9999`, `FIN100-14`) y `opt_faltantes` 0…5, 2,5, «2,7», -1 y «abc».
- `horario.json` (hoja HorariosYSalas): 3 salas, la segunda con el título «curso » (mayúsculas y espacios). FIS1110-XX y QUI1000-XX chocan siempre (par de servicio); MAT2002-XX e ICI2140-1 también, pero ICI2140 no es de servicio. Incluye «fis 1110-xx», «RESERVA», «-XX», una fila «Sa» y una «Total», que no cuentan.

## Resultado esperado

G-13…G-17 en `tools/paridad/esperados/` (`node tools/paridad/generar-esperados.js`). Ejemplo: en G-16, el alumno X12 (ICI, 4 optativos faltantes, solo `ICI6100` pendiente y no dictada) toma `OPT_4CR_0 … OPT_4CR_3`, y X13 toma `ICI5100` y los mismos cuatro (21 créditos): el sufijo es un índice (V-20).
