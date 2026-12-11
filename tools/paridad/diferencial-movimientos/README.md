# Comparador diferencial de movimientos (revisión de la Sesión 10)

Compara `motor.movimientos` con `PF_Todo.gs` ejecutado en Node, sobre grillas y
predicciones inventadas al azar (siglas `Q…`, profesores ANA…FELI). Es independiente del
comparador que usó la Sesión 10 y de `tests/apoyo_movimientos.py`: tiene su propio
generador. Ver `specs/movimientos/SPEC.md › Revisión`.

- `comparar.py`: genera los escenarios (2-5 salas, 3-9 asignaturas con 1-4 paralelos de
  1-3 bloques, a veces un grupo pequeño de bloques para forzar choques triples, el mismo
  bloque en dos salas, actividades fuera de la tabla, externo `-XX`, una asignatura sin
  alumnos, profesores múltiples o vacíos, disponibilidad y agregados al azar; semillas,
  `ventanaIdeal`, mejora local y `bloquesProtegidos` distintos). Arma cada escenario en
  Python, corre las llamadas y compara con Node **con orden de claves**.
- `correr.js`: arma el mismo escenario en el código antiguo (catálogo → fotografía →
  estado → recursos → contexto) y corre las llamadas. `NaN`, `-0`, `±Infinity` y
  `undefined` van marcados y los objetos como listas de pares.

Llamadas: `pfSugerencias_` con los 35 destinos de cada paralelo desde cada bloque sin y
con reubicar, más límites `0`, negativo, `NaN`, `2.7`, `50`, `null` y opciones con
`profesorSupuesto`; orígenes ajenos y fuera de rango; `pfMejorDestino_` (también de un
paralelo que no existe y de uno sin alumnos); `pfAplicarMovimiento_` a `-1`, `35`, `40`,
`NaN`, `Infinity`, `-0`, `2³¹`, al mismo bloque y desde un origen ajeno; el análisis del
paralelo; `pfCambiosDesdeFoto_` (con la foto, `{}` y `null`); `pfResumenTrasMovimiento_`;
y cadenas de 5 a 15 movimientos seguidos con la fotografía reubicada, donde se comprueba en
Python **y** en Node que el estado incremental es el del recálculo completo.

Clases: `IGUAL`; `H8` (coincide si `ordenar_v8`/`ordenar_numeros` usan el algoritmo de
V8 12.4 en todo `motor.*`: depende de la versión de V8, solo con `NaN`); `NotImplementedError`;
`REAL`; `MUT_PY` (Python modificó lo que recibe); `BASE` (el escenario no se armó igual).
Sale con código 1 si hay alguna `REAL`, `MUT_PY`, `BASE` o falla el invariante.

```bash
backend/.venv/bin/python tools/paridad/diferencial-movimientos/comparar.py "$PWD" 40 11
```

Argumentos: raíz del repositorio, cantidad de escenarios y semilla. 40 escenarios tardan
unos 3-4 minutos.
