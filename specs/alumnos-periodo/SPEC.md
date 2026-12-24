# SPEC — alumnos por periodo en la base histórica

## Encargo
- Funcionalidad y responsable: guardar los alumnos de un periodo, con su RUT, para compararlos entre periodos y con la predicción. Samuel Astudillo, con Claude Code.
- Sesión: **BD2 · Alumnos por periodo** (`docs/sesiones/BD2.md`). Tipo: API (`backend/app/historico/` e `importacion/`). El motor y `frontend/` no se tocan.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un administrador carga el archivo de alumnos de un periodo. Después pregunta quién repite, quién dejó de aparecer, quién está por egresar, cuántos alumnos tuvo cada paralelo y quiénes son los mejores.
- Estado: **implementado.** Samuel Astudillo aprobó el plan el 2026-12-24.

Marcas: **[CONF]** lo confirmó Ignacio; **[OBS]** se ve en el código; **[PROP]** es propuesta de esta sesión, no decisión de Ignacio.

## Comportamiento actual y cambio solicitado

**Hoy [OBS]:** los alumnos llegan solo en la hoja ALUMNOS de la planilla, con 5 columnas y sin RUT. Dicen lo que cada alumno cursa en el periodo **anterior** al que se planifica: son el insumo de la predicción, no su resultado.

**Cambia:** una carga aparte guarda a los alumnos en `datos.db`, por el periodo que **cursan**, con el RUT [CONF, V-26], el promedio y el año de ingreso.

**Queda fuera:** cambiar la predicción, otras notas, un ranking ya calculado, la hoja `ProgramacionEnNavegador` y la pantalla.

**Histórico 4 [PROP]:** ALUMNOS sigue siendo obligatoria en `/importar` y es la única fuente de la predicción. Lo que se carga aquí es solo histórico. Si las dos difieren, la predicción no se entera.

## 1. Tablas y vistas

Van en la versión 2 de `datos.db`. Cada tabla `t_x` tiene su vista `x`, con las mismas columnas.

**`t_alumnos_cargas`** — una por periodo. Clave: `periodo`. Columnas: `cargada` (fecha y hora UTC) y `huella_archivo` (sha256 del XLSX).

**`t_alumnos`** — una fila por alumno. Clave: (`periodo`, `alumno`). **Es la única con el RUT y el promedio.**

| Columna | Qué es | Unidad |
|---|---|---|
| `periodo` | El que el alumno cursa, `AAAA-N` | |
| `alumno` | Su número en la carga, desde 1. Vale solo dentro del periodo | identificador |
| **`rut`** | Sin puntos ni ceros a la izquierda, con guion y `K` mayúscula. Único por periodo. `NULL` si venía vacío o mal escrito | |
| `malla`, `carrera` | `ICI_` e `ICI`. `NULL` si la carrera no se reconoce | |
| `anio_ingreso` | `NULL` si no se pudo leer | año |
| `promedio_ponderado` | «Prom. Ponderado», como viene. `NULL` si no se pudo leer | nota, en la escala del archivo |
| `opt_faltantes` | Vacía cuenta como 0, igual que en la predicción [OBS] | optativos |

**`t_alumno_cursa`** — lo que cursa. Clave: (`periodo`, `alumno`, `orden`). Columnas: `asignatura` y `paralelo`. El orden se guarda porque un alumno puede traer dos paralelos de la misma asignatura. El paralelo se lee con `leer_paralelo` (modo v09), para que calce con la vista `paralelos`; si el código viene sin paralelo, queda en `NULL` y se avisa.

**`t_alumno_no_aprobadas`** — lo que no ha aprobado de su malla. Clave: (`periodo`, `alumno`, `asignatura`). Puede incluir lo que cursa ahora.

- Entre periodos, a un alumno se le sigue por `rut`, nunca por `alumno`.
- `malla` sale de `carrera_de` del motor, que solo se llama. No se guardan el texto de la carrera ni `codigo`.
- Sin clave foránea a `t_asignaturas`: el periodo que cursan puede no tener un horario archivado.

**Los alumnos no cuelgan de la carga del horario [PROP].** Archivar de nuevo un horario crea otra carga: si colgaran de ella, desaparecerían de las vistas. Sus tablas no tienen la columna `carga` ni apuntan a `t_cargas`: quitar una carga (BD6) no los borra. Tienen su propio quitar.

## 2. Por dónde no pasa el RUT

`leer_alumnos` sigue entregando sus 5 columnas. El RUT, el promedio y el año de ingreso los lee `importacion/alumnos.py`, y solo los recibe quien escribe `t_alumnos`. Hay una prueba por lugar, en `tests/test_alumnos_privacidad.py`:

| Lugar | Qué lo asegura |
|---|---|
| El escenario y sus respuestas | No lo recibe |
| El motor | Recibe solo las 5 columnas |
| Los avisos | Dicen la hoja y la celda; el campo `texto` va vacío en todos los de la hoja de alumnos |
| Los registros del servidor | Nada lo escribe, y el `repr` de un alumno leído no lo muestra |
| Los mensajes de error | Ninguno repite un valor del archivo ni del pedido |
| El pedido a la IA | Lleva la descripción de las vistas, escrita a mano y sin ejemplos |
| Lo que se exporta | Sale del escenario |
| `app.db` y las otras tablas de `datos.db` | Usan `alumno` y no el RUT |

**Un hueco que ya existía [OBS], cerrado aquí:** los avisos de ALUMNOS en `/importar` copiaban el texto de la celda y quedaban guardados en el escenario. Con las columnas corridas, ese texto podía ser un RUT. Ahora van sin texto; la hoja, la celda y el mensaje no cambian.

Además:
- Un código con forma de RUT en las columnas de asignaturas se salta con aviso.
- Al quitar o reemplazar, SQLite sobrescribe lo borrado (`secure_delete`). Los respaldos lo conservan hasta 30 días (specs/respaldo).
- **Dónde sí se ve:** en la consola, que es solo para administradores (V-26).

**Límite:** `/importar` guarda en el escenario las 5 columnas tal como vienen. Si alguien escribe un RUT dentro de una de ellas con el tipo correcto, queda ahí. No se revisa, porque cambiaría lo que recibe la predicción.

## 3. El archivo

Un XLSX. Se lee la hoja `ALUMNOS`; si no está y el libro tiene una sola hoja, esa. Sirve la planilla completa.

| Dato | Cómo se encuentra |
|---|---|
| RUT | La **primera columna**, por posición [CONF, V-26], diga lo que diga su encabezado |
| `carrera`, `codigo`, `claves_cursando`, `claves_no_aprobadas`, `opt_faltantes` | Encabezado exacto, los de siempre [OBS] |
| Promedio | `Prom. Ponderado` [CONF, V-26; sin comprobar en un archivo]. Se cambia con el campo `columna_promedio` |
| Año de ingreso | **Sin valor por defecto:** su encabezado no se conoce (pregunta 1). Se da en el campo `columna_ingreso` |

Los dos últimos se comparan sin tildes, mayúsculas ni espacios de más. Cuando se conozcan, se escriben en `COLUMNA_PROMEDIO` y `COLUMNA_INGRESO`, de `importacion/alumnos.py`.

**El RUT** se lee con o sin puntos y guion, con `k` o `K`, con ceros a la izquierda o como número. El último carácter es el dígito verificador y se comprueba.

**Celdas malas:**

| Caso | Qué pasa | `codigo` del aviso |
|---|---|---|
| RUT vacío | Se carga con `rut` en `NULL`: cuenta en su paralelo, pero no se le sigue [PROP] | `rut_vacio` |
| RUT mal escrito, o que no calza con su dígito | Igual [PROP] | `rut_invalido` |
| RUT repetido | Vale la primera fila; la otra se salta, y el aviso nombra la primera celda [PROP] | `rut_repetido` |
| Menos de la mitad de los RUT escritos es válida, o ninguno lo es | **Error, no se carga nada:** esa columna no es el RUT [PROP] | `rut_no_reconocido` |
| Ninguna fila se puede cargar | **Error** | `sin_alumnos` |
| Fecha en una de las 5 columnas de siempre | Se salta al alumno [CONF, V-03] | `fecha_en_celda` |
| Fecha en el promedio o el ingreso (V-27, abierta) | Queda en `NULL` y el alumno se carga [PROP] | `fecha_en_celda` |
| Promedio que no es un número de 0 a 100; ingreso que no es un año de 1900 a 2100 | `NULL` [PROP] | `tipo_invalido` |
| Carrera que no se reconoce | `NULL` | `carrera_desconocida` |
| Paralelo mal escrito, código con forma de RUT | Se salta solo ese código | `paralelo_invalido` |
| Código sin paralelo | Se guarda la asignatura | `sin_paralelo` |
| Fila con RUT y nada más | Se salta | `dato_faltante` |

## 4. Egreso: propuesta, sin respuesta de Ignacio

**[PROP] Histórico 6.** Ninguna columna dice si un alumno egresó [OBS]. No se guarda: lo deduce la consulta, así que cambiar la regla no obliga a cargar de nuevo.

- **Le falta:** lo que no ha aprobado y no está cursando, más `opt_faltantes` menos los optativos `OII…` que cursa.
- **Está por egresar:** no le falta nada fuera de lo que cursa ahora.
- **Egresó:** estaba por egresar en un periodo y no aparece en el siguiente que se cargó.

**Límites.** Supone que aprobó todo lo que cursaba. No reconoce un ramo que se cursa con otra sigla (homologación): a ese alumno le figura como pendiente. Y las prácticas o la titulación cuentan solo si vienen en `claves_no_aprobadas`.

## 5. Las consultas de Ignacio

Las pruebas las leen de aquí y las corren en la consola.

**1. Quién cursa una asignatura por segunda vez o más** (V-25). Solo cuenta los periodos cargados: si falta uno, no se ve.

```sql
SELECT a.periodo, a.rut, a.carrera, c.asignatura, COUNT(DISTINCT antes.periodo) + 1 AS veces
FROM alumnos a
JOIN alumno_cursa c USING (periodo, alumno)
JOIN alumnos b ON b.rut = a.rut AND b.periodo < a.periodo
JOIN alumno_cursa antes ON antes.periodo = b.periodo AND antes.alumno = b.alumno AND antes.asignatura = c.asignatura
GROUP BY a.periodo, a.alumno, c.asignatura
ORDER BY a.periodo, a.rut, c.asignatura;
```

**2. Quién cursaba, no aparece en el periodo siguiente y no ha egresado** (V-25; la regla de egreso es [PROP]). Deja fuera a quien no tiene RUT. Un alumno que se saltó al cargar, o cuyo RUT venía mal en el periodo siguiente, sale aquí aunque siga: hay que mirar los avisos de esa carga.

```sql
WITH siguiente AS (
  SELECT periodo, LEAD(periodo) OVER (ORDER BY periodo) AS proximo FROM alumnos_cargas
), falta AS (
  SELECT a.periodo, a.alumno,
         (SELECT COUNT(*) FROM alumno_no_aprobadas n
          WHERE n.periodo = a.periodo AND n.alumno = a.alumno
            AND NOT EXISTS (SELECT 1 FROM alumno_cursa c
                            WHERE c.periodo = n.periodo AND c.alumno = n.alumno AND c.asignatura = n.asignatura)
         ) AS asignaturas,
         MAX(0, a.opt_faltantes - (SELECT COUNT(DISTINCT c.asignatura) FROM alumno_cursa c
                                   WHERE c.periodo = a.periodo AND c.alumno = a.alumno AND c.asignatura LIKE 'OII%')
         ) AS optativos
  FROM alumnos a
)
SELECT a.periodo AS ultimo_periodo, s.proximo AS no_aparece_en, a.rut, a.carrera, a.anio_ingreso,
       f.asignaturas AS asignaturas_que_le_faltaban, f.optativos AS optativos_que_le_faltaban
FROM alumnos a
JOIN siguiente s USING (periodo)
JOIN falta f USING (periodo, alumno)
WHERE s.proximo IS NOT NULL AND a.rut IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM alumnos b WHERE b.periodo = s.proximo AND b.rut = a.rut)
  AND f.asignaturas + f.optativos > 0
ORDER BY a.periodo, a.rut;
```

**3a. Cuántos alumnos tuvo cada asignatura, y cuánto se alejó de la predicción** (V-25 e Histórico 7). Sin predicción, la diferencia es `NULL`, no 0.

```sql
WITH reales AS (
  SELECT periodo, asignatura, COUNT(DISTINCT alumno) AS alumnos FROM alumno_cursa GROUP BY periodo, asignatura
)
SELECT r.periodo, r.asignatura, r.alumnos AS alumnos_reales, p.sin_homologar + p.homologando AS alumnos_predichos,
       r.alumnos - (p.sin_homologar + p.homologando) AS diferencia
FROM reales r LEFT JOIN prediccion_asignaturas p USING (periodo, asignatura)
ORDER BY r.periodo, r.asignatura;
```

**3b. Lo mismo por paralelo.** Parte de los dos lados: un paralelo que se predijo y no tuvo a nadie sale con 0 alumnos reales.

```sql
WITH reales AS (
  SELECT periodo, paralelo, COUNT(DISTINCT alumno) AS alumnos
  FROM alumno_cursa WHERE paralelo IS NOT NULL GROUP BY periodo, paralelo
), todos AS (
  SELECT periodo, paralelo FROM reales
  UNION
  SELECT periodo, paralelo FROM prediccion_paralelos WHERE periodo IN (SELECT periodo FROM alumnos_cargas)
)
SELECT t.periodo, t.paralelo, COALESCE(r.alumnos, 0) AS alumnos_reales, p.alumnos AS alumnos_predichos,
       COALESCE(r.alumnos, 0) - p.alumnos AS diferencia
FROM todos t
LEFT JOIN reales r USING (periodo, paralelo)
LEFT JOIN prediccion_paralelos p USING (periodo, paralelo)
ORDER BY t.periodo, t.paralelo;
```

**4. Quién está por egresar y qué le falta** (V-25; la regla es [PROP]). Lo que le falta es lo que cursa ahora y aún no aprueba. Quien no tiene nada pendiente sale con las dos últimas columnas vacías o en 0.

```sql
SELECT a.periodo, a.rut, a.carrera, a.anio_ingreso,
       (SELECT group_concat(n.asignatura, ', ') FROM alumno_no_aprobadas n
        WHERE n.periodo = a.periodo AND n.alumno = a.alumno) AS asignaturas_que_le_faltan,
       a.opt_faltantes AS optativos_que_le_faltan
FROM alumnos a
WHERE NOT EXISTS (SELECT 1 FROM alumno_no_aprobadas n
                  WHERE n.periodo = a.periodo AND n.alumno = a.alumno
                    AND NOT EXISTS (SELECT 1 FROM alumno_cursa c
                                    WHERE c.periodo = n.periodo AND c.alumno = n.alumno AND c.asignatura = n.asignatura))
  AND a.opt_faltantes <= (SELECT COUNT(DISTINCT c.asignatura) FROM alumno_cursa c
                          WHERE c.periodo = a.periodo AND c.alumno = a.alumno AND c.asignatura LIKE 'OII%')
ORDER BY a.periodo, a.carrera, a.rut;
```

**5. Los mejores alumnos** [CONF, V-26]: por promedio, dentro de cada carrera y año de ingreso. Los empates comparten el lugar.

```sql
SELECT * FROM (
  SELECT periodo, carrera, anio_ingreso, rut, promedio_ponderado,
         RANK() OVER (PARTITION BY periodo, carrera, anio_ingreso ORDER BY promedio_ponderado DESC) AS lugar
  FROM alumnos
  WHERE promedio_ponderado IS NOT NULL AND carrera IS NOT NULL AND anio_ingreso IS NOT NULL
)
WHERE lugar <= 10
ORDER BY periodo, carrera, anio_ingreso, lugar, rut;
```

## 6. Cargar dos veces el mismo periodo

**[PROP]** Hay **una sola carga de alumnos por periodo**.

- La segunda responde 409 `periodo_con_alumnos` y no cambia nada, aunque el archivo sea el mismo.
- Con `reemplazar=true` borra la anterior y guarda la nueva, en una transacción. Si algo falla, queda la anterior.
- No se guardan versiones reemplazadas, a diferencia del horario: son datos personales y nadie las consultaría.

## Datos e interfaces

Tres rutas, solo para administradores. En el servidor llevan delante `/api`.

`POST /alumnos/importar`, como formulario: `archivo`, `periodo` (el que **cursan**) y `columna_ingreso`; opcionales, `columna_promedio`, `siglas_con_guion` y `reemplazar`. Responde 201:

```json
{"periodo": "2026-2", "reemplaza": false, "alumnos": 3, "sinRut": 1, "informe": {"cargada": true, "avisos": []}}
```

`GET /alumnos/cargas` responde `{"cargas": [{"periodo": "2026-2", "cargada": "…", "alumnos": 3, "sinRut": 1}]}`.

`DELETE /alumnos/cargas/{periodo}?confirmar=true` responde `{"periodo": "2026-2", "alumnos": 3}`. No estaba en la ficha [PROP]: un archivo con RUT cargado por error tiene que poder quitarse.

| Estado | `codigo` | Cuándo |
|---|---|---|
| 401, 403, 503 | los de la 13d | Sin sesión; lector; sin `BD_RUTA` |
| 404 | `alumnos_no_encontrados` | Quitar un periodo que no tiene alumnos |
| 409 | `periodo_con_alumnos` | Ya tiene, y no se pidió reemplazar |
| 413, 422 | en `informe.errores`, como en `/importar` | El archivo no se puede leer, falta la hoja o una columna, `sin_alumnos` o `rut_no_reconocido` |
| 422 | `periodo_invalido` | No es `AAAA-1` ni `AAAA-2` |
| 422 | `periodo_no_calza` | El libro trae `AsignaturasAAAA-N` y el periodo no es anterior a ese |
| 422 | `falta_columna_ingreso` | No se dijo en qué columna está |
| 422 | `falta_confirmar` | |
| 500 | `historico_ilegible` | |

Cargar y quitar se anotan en `app.db`, tabla `acciones`, con la persona y el periodo (`cargar_alumnos`, `quitar_alumnos`). **`app.db` sigue en la versión 3:** la tabla ya sirve.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas

- **Obligatorias:** el RUT, solo en `t_alumnos`; nada en silencio (V-03); una carga dice qué periodo cursan los alumnos.
- **Preguntas que deja:**
  1. (Equipo, Histórico 8) Los encabezados exactos: el del año de ingreso y si «Prom. Ponderado» está escrito así. ¿El RUT trae el dígito verificador en la misma celda? Sin él, la carga se detiene. Frena cargar un archivo real sin escribir el encabezado a mano.
  2. (Ignacio, Histórico 6) ¿Sirve la regla de egreso de la sección 4?
  3. (Ignacio, V-27) Una fecha en el promedio o el ingreso: hoy la celda queda vacía, con aviso.
  4. (Equipo) ¿Un alumno con dos carreras viene en dos filas? Hoy se carga solo la primera.
  5. (Ignacio, historico-base 4) ¿`INF_` es la misma carrera que `INF`? Cambia «los mejores» de esa carrera.

## Criterios de aceptación

- Dado un alumno en dos periodos, con el RUT escrito de dos formas, entonces es un solo alumno en la consulta 1.
- Dado un alumno con dos paralelos de una asignatura, entonces tiene dos filas en `alumno_cursa` y cuenta una vez en la 3a.
- Dada una fecha en `opt_faltantes`, entonces se salta al alumno; en el promedio, queda en `NULL`. En ambos casos se avisa.
- Dada una celda mala de cada tipo de la sección 3, entonces pasa lo que dice la tabla.
- Dado un RUT en cualquier lugar del archivo, entonces no aparece en ninguno de los lugares de la sección 2.
- Dado un periodo con alumnos, cuando se carga otra vez, entonces 409; con `reemplazar`, quedan solo los nuevos.
- Dado un corte en cualquier orden SQL al reemplazar o quitar, entonces queda la carga anterior completa.
- Dada una carga del horario del mismo periodo, cuando se quita, entonces los alumnos siguen.
- Dada una `datos.db` en la versión 1, cuando se abre, entonces pasa a la 2 y conserva lo archivado.
- Las consultas de la sección 5 dan lo calculado a mano en `tests/test_alumnos_consultas.py`.

**Los RUT de las pruebas.** El código comprueba el dígito verificador, así que hace falta alguno que calce, pero **ningún RUT válido está escrito en el repositorio**: `tests/apoyo_alumnos.py` tiene números `99.999.9NN`, fuera de los que usan las personas, y calcula el dígito en memoria.

## Verificación de punta a punta
Con el servidor levantado y datos inventados: cargar dos periodos, correr las consultas en la consola, cargar de nuevo sin y con `reemplazar`, y quitar uno.

## Entrega
- Pruebas: `tests/test_alumnos_importar.py`, `test_alumnos_consultas.py` y `test_alumnos_privacidad.py`, 50 en total. `pytest` completo: 2445 pasan y 1 se salta (la copia real); antes, 2395.
- Se comprobó que las pruebas de privacidad fallan si se quita cada resguardo: los avisos sin texto, el `repr`, el código con forma de RUT y `secure_delete`.
- A mano (2026-12-24), con el servidor levantado, carpetas temporales y datos inventados: el recorrido de «Verificación de punta a punta». El registro del servidor no trae ningún RUT.
- Cambiaron tres pruebas del histórico que suponían 17 tablas, todas con `carga`. Ninguna prueba de paridad ni esperado cambia.
- **Al publicar:** el código anterior no lee `datos.db` en la versión 2.
- Sin comprobar: un archivo real y el servidor publicado.
- Revisión independiente: pendiente.
