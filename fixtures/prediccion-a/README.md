# Predicción A (inventado)

Datos inventados para la predicción (Sesión 14a, `specs/prediccion/SPEC.md`). Las siglas, carreras y alumnos no existen; los nombres de carrera imitan solo la forma que esperan las reglas de `carreraDe_`.

Forma: las filas de cada hoja como las da `getValues()` (fila 0 = encabezados), en JSON. Es la entrada de `leerMallas_`, `leerAlumnos_` y `paresIncompatibles_`; no es el formato de importación (13a).

## Archivos

- `mallas.json` (hoja MALLAS): 5 mallas que reconoce `carreraDe_` (ICI, ICD, INF, ICI_ e INF_) y dos sueltas (`2024`, que como clave numérica va primero en `Object.keys`, y `XYZ`). Cubre: columna extra (`Nombre`), HOM con una y dos alternativas, alternativa que no está en MALLAS (`MAT2003`, `NOEXISTE`) y alternativa que no se dicta (`ICI6200`, `ICI4100` desde ICI_), clave repetida que suma prerrequisitos (`ICI3150`), homologaciones (`MAT1010` → MAT1001, `ICI3170` → ICD3153), `Cr.` y `prob_aprob` con coma, semestre y probabilidad vacíos, carrera en minúsculas y filas sin clave o sin carrera.
- `alumnos.json` (hoja ALUMNOS, columnas en otro orden y con `rut`): 20 filas. Carreras con y sin tildes, plan 101-1 (→ ICI_), sin carrera reconocida, fila vacía, `codigo` numérico, cursos en curso con sufijo (`ICI2140-1`, `FIN100-14-2`), cursos OII, pendientes fuera de la malla (`ZZZ9999`, `FIN100-14`) y `opt_faltantes` 0…5, 2,5, «2,7», -1 y «abc».
- `horario.json` (hoja HorariosYSalas): 3 salas, la segunda con el título «curso » (mayúsculas y espacios). FIS1110-XX y QUI1000-XX chocan siempre (par de servicio); MAT2002-XX e ICI2140-1 también, pero ICI2140 no es de servicio. Incluye «fis 1110-xx», «RESERVA», «-XX», una fila «Sa» y una «Total», que no cuentan.

- `grilla.json` (hoja HorariosYSalas con la forma de `escenario-b`: 3 salas de 5 columnas, 35 bloques; Sesión 14b): paralelos de las siglas de las mallas para correr la predicción y la fotografía de punta a punta. FIS1110-XX y QUI1000-XX van en los mismos bloques (chocan siempre: par incompatible de servicio); MAT2002-XX e INF4100-XX son los reemplazos HOM; ICD3153 no tiene paralelo (la fotografía lo descarta, como a los `OPT_4CR_n`). `horario.json` no cambia, para que G-15…G-17 sigan iguales.

## Resultado esperado

G-13…G-17 en `tools/paridad/esperados/` (`node tools/paridad/generar-esperados.js`). Ejemplo: en G-16, el alumno X12 (ICI, 4 optativos faltantes, solo `ICI6100` pendiente y no dictada) toma `OPT_4CR_0 … OPT_4CR_3`, y X13 toma `ICI5100` y los mismos cuatro (21 créditos): el sufijo es un índice (V-20).

G-18…G-21 (Sesión 14b, `esperados-prediccion-salida.js`): `ejecutarPrediccion_` completo con `grilla.json` y la fotografía sobre su A:B. En G-18 (20 réplicas, semilla 12345) salen 380 filas y una matriz de 25 × 25; la fila 3 es `INF2000, QUI1000, OPT_4CR_0, OPT_4CR_1, OPT_4CR_2` y en la fotografía queda `INF2000-01, QUI1000-XX`.
