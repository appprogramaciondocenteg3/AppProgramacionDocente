# SPEC · Carga del profesor (V-19)

## Encargo
- Funcionalidad y responsable: las horas semanales de clase de cada profesor, calculadas desde la grilla, en lugar del número que la planilla saca con una fórmula (tabla «Profesores Jerarquizados / Asociados»). Equipo con Claude Code.
- Sesión y tipo: **RC6 · Carga del profesor** (`docs/sesiones/RC6.md`). Regla confirmada (V-19).
- Usuario, situación concreta y decisión que necesita tomar: la coordinación arma el horario y quiere ver cuántas horas le quedan a cada profesor, para no sobrecargar a uno ni dejar a otro con poco. La carga cambia al mover clases o al corregir el profesor de una actividad (RC5).
- Estado: borrador del equipo. Lo marcado [PROP] es propuesta del equipo; las preguntas están al final.
- Fecha y resultado de la revisión: 2026-12-17, revisión independiente en otro chat: dos correcciones menores y una prueba más; cinco observaciones, ninguna frena (ver «Revisión»). Comparación con la fórmula de la planilla: hecha el 2026-12-17 con la copia anonimizada, fuera del repositorio. Difiere, como se espera de la regla confirmada (ver «Verificación de punta a punta»).

## Comportamiento actual y cambio solicitado

**Antes [OBS]** (HANDOFF R-PRO-07, columnas R y S de CursosYProfes): la carga es un número por profesor que calcula una fórmula de la planilla. El código antiguo no la calcula, así que no hay referencia de paridad.

**Cambia** [CONF Ignacio 2026-12-10 y 2026-12-14] (V-19, R-PRO-07): la app la calcula y la muestra en una tabla.
- Se mide en **horas**: los bloques de sus actividades por las horas que vale un bloque, que es un **parámetro configurable**.
- Una actividad compartida **suma completa a cada profesor** que participa (no se divide).
- Jerarquizados y asociados **se calculan igual** (por eso la función no los separa; la sigla y el tipo los agrega quien muestra la tabla, con `recursos.sigla_de_profesor`).
- **No entran** actividades fuera de la grilla.

**Se conserva** (ARQUITECTURA A10): no cambia nada de lo portado. El módulo es nuevo (`backend/motor/carga.py`); ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia.

**Fuera de esta entrega:** llevar la carga a la API y elegir de dónde sale `horas_por_bloque` (13f); la tabla en la interfaz (16i); las columnas de apoyo con créditos y horas de la malla que proponía specs/vigencia-recursos (no las pidió Ignacio; van con la 13f si se quieren).

## Datos e interfaces

### Motor
| Función | Módulo | Qué hace |
|---|---|---|
| `carga_profesores(catalogo, horas_mallas=None, tabla=None, *, horas_por_bloque)` | `motor/carga.py` (nuevo) | La carga de cada profesor con clases en la grilla (abajo) |
| `profesores_de_entrada(entrada, con_taller, tabla=None)` | ídem | Los profesores de una clase del catálogo, como los pone `construir_recursos`: `[]` si es réplica o ayudantía; los de la tabla de la RC5 si nombra esa actividad del paralelo; si no, «A, B» (R-PRO-02) |

- `catalogo`: el de la grilla de ahora (`construir_catalogo(trabajo["grilla"], config)`), así la carga ve los movimientos.
- `horas_mallas`: `config["horasMallas"]`, para saber qué paralelos tienen taller (R-PRO-02, como en los recursos).
- `tabla`: `trabajo["profesoresPorActividad"]` (RC5), así la carga ve las correcciones y la hoja «ProfesoresPorActividad». Sin ella, solo «A, B».
- `horas_por_bloque`: obligatorio, número mayor que cero; si no, `ValueError`. El motor no le da valor por defecto (pregunta 1).

Salida, ordenada por nombre en mayúsculas (unidades UTF-16, como `lista_profesores`) [PROP]:

```
[{"profesor": "ANA", "catedra": 2, "taller": 0, "laboratorio": 1, "bloques": 3, "horas": 4.5,
  "paralelos": ["AAA1001-01", "CCC3003-01"]}, …]
```

- `catedra`, `taller`, `laboratorio`: bloques semanales de esa actividad; `bloques`: su suma.
- `horas`: `bloques * horas_por_bloque`, sin redondear (la interfaz decide cómo mostrarla).
- `paralelos`: los que suman, en el orden de sus clases (sirve para revisar de dónde sale la cifra).
- Un profesor sin clases que sumen no sale.

## Funciones antiguas que cubre
Ninguna: el código antiguo no calcula la carga. No hay filas de `docs/INVENTARIO.md` que cambien de estado.

## Reglas y decisiones abiertas

### Obligatorias
- [CONF Ignacio 2026-12-14] V-19 / R-PRO-07: horas = bloques × horas por bloque (configurable); compartida suma completa a cada uno; jerarquizados y asociados igual; sin actividades fuera de la grilla.

### Propuestas del equipo [PROP] (decide este SPEC, como pide la ficha)
1. **Ayudantías y réplicas no suman** (R-PRO-07 [PROP], R-PRO-01, R-CAT-04). Una ayudantía no ata al profesor ni en la regla antigua ni en la tabla de la RC5 (las filas AYUDANTIA de la hoja se guardan pero no cuentan, specs/profesor-actividad, pregunta 2); una réplica no es otra clase.
2. **Un laboratorio dividido cuenta una vez** (B-07): se cuenta cada `(paralelo, bloque, actividad)` distinto por profesor. Vale para cualquier actividad repetida en dos salas del mismo bloque, como la propuesta de specs/vigencia-recursos, punto 3.
3. **El profesor de cada clase es el que ven los recursos** (`construir_recursos` con la tabla): por clase, no por actividad. Si dos clases de la misma actividad traen textos distintos (caso dudoso `textos_distintos` de la RC5), cada bloque suma solo a los profesores de su clase; `profesores_por_actividad` uniría los nombres y sumaría a todos en todos los bloques. Así la carga calza con los choques de profesor (`profesorEnBloque`).
4. **Un profesor es su nombre sin distinguir mayúsculas** (como `profesorEnBloque` y `limpiar_nombres`); se muestra con la primera escritura que aparece. No se quitan tildes: «José» y «Jose» son dos profesores (pregunta 4).
5. **Un mismo profesor en dos paralelos del mismo bloque suma los dos** (pregunta 2). Con V-07 eso ya no se puede crear desde la app; solo llega en la planilla importada.
6. **Una clase sin profesor no suma a nadie** (ni la de `DDD4004-01` del caso, ni una actividad que la tabla deja vacía).
7. **Solo las clases del catálogo** (pregunta 3): lo que el filtro de asignaturas o de paralelos deja fuera (`catalogo["excluidas"]`) y las reservas no suman.

### Preguntas
1. **Para Ignacio** (V-19): ¿cuántas horas vale un bloque? Ignacio dijo que es configurable, pero no dio el valor. El motor lo exige sin valor por defecto; la 13f lo pide en la configuración. No frena a esta sesión; la 13f necesita un valor inicial (propuesta: el que use la fórmula de la planilla, que el integrante puede leer al compararla).
2. **Para Ignacio** (V-19): si un profesor aparece en dos paralelos en el mismo bloque (por ejemplo, dos paralelos que dicta juntos en la misma sala), ¿suma uno o dos bloques? Propuesta: dos, porque cada paralelo es una actividad (propuesta 5). No frena.
3. **Para Ignacio** (V-19): ¿cuentan las clases de asignaturas que el filtro de la hoja de asignaturas deja fuera del semestre? Hoy no suman, porque el catálogo no las carga (no se sabe ni su actividad ni su profesor). Si deben contar, la 13f tendría que leerlas aparte. No frena.
4. **Para el equipo**: ¿«José» y «Jose» (o una sigla y un nombre) son el mismo profesor? Hoy no se juntan, igual que en los choques de profesor. Propuesta: dejarlo así y que el informe de importación avise los nombres parecidos, si se quiere, en otra sesión. No frena.

## Criterios de aceptación (casos calculados a mano)

Grilla inventada `_grilla()` de `backend/tests/test_carga.py`: fila de la hoja = 3 + id del bloque; salas S1, S2 y S3, con S3 réplica de S1 (`salasReplica: {"S3": "S1"}`).

| Bloque | S1 | S2 | S3 (réplica de S1) |
|---|---|---|---|
| Lu 1-2 (0) | AAA1001-1 CATEDRA «ANA, BETO» | BBB2002-1 CATEDRA «carla, DIEGO» | AAA1001-1 CATEDRA «ANA, BETO» |
| Lu 3-4 (1) | AAA1001-1 TALLER «ANA, BETO» | | |
| Lu 5-6 (2) | AAA1001-1 LABORATORIO «ANA, BETO» | AAA1001-1 LABORATORIO «ANA, BETO» | |
| Lu 7-8 (3) | BBB2002-1 LABORATORIO «CARLA, DIEGO» | | |
| Lu 9-10 (4) | | CCC3003-1 CATEDRA «ana» | |
| Lu 11-12 (5) | CCC3003-1 AYUDANTIA «ANA» | | |
| Ma 1-2 (7) | DDD4004-1 CATEDRA (sin profesor) | | |
| Ma 3-4 (8) | EEE5005-1 CATEDRA «HUGO» | FFF6006-1 CATEDRA «HUGO» | |

AAA1001-01 tiene taller (clase TALLER): ANA va a cátedra y laboratorio, BETO al taller. BBB2002-01 no tiene: los dos nombres van a cátedra y laboratorio.

1. **Sin tabla, 1,5 horas por bloque:**

   | Profesor | Cát. | Taller | Lab. | Bloques | Horas | Paralelos | Por qué |
   |---|---|---|---|---|---|---|---|
   | ANA | 2 | 0 | 1 | 3 | 4,5 | AAA1001-01, CCC3003-01 | La réplica de Lu 1-2 no suma; el laboratorio dividido de Lu 5-6 cuenta una vez; «ana» es ANA; la ayudantía no suma |
   | BETO | 0 | 1 | 0 | 1 | 1,5 | AAA1001-01 | Solo el taller |
   | carla | 1 | 0 | 1 | 2 | 3 | BBB2002-01 | Compartida: suma completa; se muestra como apareció primero |
   | DIEGO | 1 | 0 | 1 | 2 | 3 | BBB2002-01 | Ídem |
   | HUGO | 2 | 0 | 0 | 2 | 3 | EEE5005-01, FFF6006-01 | Dos paralelos en el mismo bloque suman dos (propuesta 5) |

   DDD4004-01 no suma a nadie.
2. **Con la tabla** (BBB2002-01 LABORATORIO → DIEGO, de la hoja; CCC3003-01 CATEDRA → BETO y ELISA, corregida; CCC3003-01 AYUDANTIA → ANA, de la hoja; AAA1001-01 TALLER → sin profesor, corregida): ANA 1 + 0 + 1 = 2 bloques, 3 h (AAA1001-01; pierde CCC3003-01, la ayudantía de la hoja no suma); BETO 1 cátedra, 1,5 h (CCC3003-01; pierde el taller); carla 1 cátedra, 1,5 h (pierde el laboratorio); DIEGO sigue con 2 bloques, 3 h; ELISA 1 cátedra, 1,5 h; HUGO sin cambio.
3. **Horas por bloque 2** (entero): ANA 6, BETO 2, carla 4, DIEGO 4, HUGO 4, y las horas quedan enteras.
4. **Horas por bloque inválidas:** 0, −1, «1.5» (texto), `None`, `True` y NaN dan `ValueError`.
5. **Taller desde MALLAS:** una sola clase GGG7007-1 CATEDRA «IRENE, JUAN»: sin `horasMallas` suman IRENE y JUAN; con `{"GGG7007": {"TALLER": 2}}`, solo IRENE (JUAN iría al taller, que no tiene clases).
6. **Corrección del trabajo:** tras `corregir_profesor(…, "EEE5005-01", "CATEDRA", ["ELISA"])`, HUGO queda con 1 bloque (FFF6006-01) y ELISA con 1 (EEE5005-01).
7. **Igual que los recursos:** sin tabla y con ella, los bloques de cada profesor son los que suma `profesorEnBloque` de `construir_recursos` (en esta grilla no hay dos actividades del mismo paralelo en un bloque, así que las dos cuentas coinciden).
8. No muta el catálogo ni la tabla. 9. Una grilla sin clases da `[]`.

## Verificación de punta a punta
- `cd backend && pytest tests/test_carga.py` corre los nueve casos. La suite completa sigue en verde, sin tocar ninguna prueba ni esperado.
- **Comparación con la planilla real (fuera del repositorio):** un integrante importa su copia local, calcula `carga_profesores(catalogo, config["horasMallas"], None, horas_por_bloque=<el de la fórmula>)` y la compara con la tabla «Profesores Jerarquizados / Asociados» de CursosYProfes. En este SPEC anota solo «coincide» o «difiere en…» (en palabras, sin nombres ni cifras reales).
- **Resultado (2026-12-17, con la copia anonimizada del Drive del grupo, fuera del repositorio): difiere, y es lo que se espera de la regla confirmada.** La fórmula de la planilla es la misma para jerarquizados y asociados y no mira la grilla: recorre la columna Profesores de CursosYProfes y, por cada paralelo donde aparece el nombre, suma 1 dividido por la cantidad de nombres de esa celda. Recalculada aquí, da los valores guardados en la copia.
  - Difiere en la unidad: la planilla cuenta paralelos y la app, bloques por horas. Los paralelos tienen distinta cantidad de bloques, así que ningún valor de `horas_por_bloque` iguala las dos cifras.
  - Difiere en las compartidas: la planilla reparte el paralelo entre sus profesores y la app lo suma completo a cada uno, como confirmó Ignacio (V-19).
  - Difiere en lo que está fuera de la grilla: un paralelo de CursosYProfes sin clases en la grilla cuenta en la planilla y no en la app (V-19: no entran).
  - Coincide en a quién se le cuenta cada paralelo: para los profesores de la tabla, los paralelos donde la planilla los nombra son los mismos que les suman en la app, con la sola excepción de ese paralelo sin clases.
  - La tabla de la planilla lista solo a jerarquizados y asociados; `carga_profesores` devuelve a todos los profesores con clases. Quien muestre la tabla filtra por tipo.
  - La fórmula no usa horas por bloque: la pregunta 1 sigue para Ignacio.

## Entrega
- Hecho: `backend/motor/carga.py` (109 líneas) y `backend/tests/test_carga.py` (15 pruebas, los nueve casos).
- Verificado: `pytest` completo, 1695 pruebas en verde y 1 omitida (la copia real, sin la variable), con Node para las de paridad en vivo; `tests/test_llamados_con_modo.py` en verde (`carga.py` pasa `normalizacion=` a `paralelos_con_taller`).
- Pendiente: nada. La comparación con la planilla y la revisión independiente se hicieron el 2026-12-17 («Verificación de punta a punta» y «Revisión»).

## Revisión

Revisión independiente (2026-12-17). Miró solo el cambio (el código antiguo no calcula la carga: no hay original que comparar) y el criterio de cierre de la ficha.

- **El profesor de cada clase sale de lo que dejó la RC5:** `profesores_de_entrada` llama a `profesores_con_tabla` (RC5) y, si la tabla no nombra esa actividad, a `profesores_de_clase` con `paralelos_con_taller`: los mismos pasos que `construir_recursos` con `aplicar_tabla`. Comprobado por otro camino, fuera del repositorio: en 3000 grillas inventadas (con y sin tabla, `horasMallas`, salas réplica, nombres en minúsculas, «()» y tres nombres), la carga por profesor y actividad es igual a contar `entradasPorParalelo[p][i]["profesores"]` de `construir_recursos(…, tabla)`, la segunda fuente que ofrece la ficha de la RC5. Difiere de `profesores_por_actividad` solo en paralelos que la RC5 marca `textos_distintos` (R1). `recursos.py` y `profesor_actividad.py` no cambian.
- **Una actividad compartida suma completa a cada profesor:** dos y tres nombres sin taller, y una tabla con dos o tres nombres sobre dos bloques: cada uno recibe todos los bloques, y las horas son bloques × horas por bloque, sin dividir (casos 1 y 2, y la prueba que agrega la revisión).
- **Datos de las pruebas:** inventados (asignaturas `AAA1001`…`HHH8008`, nombres de pila, RUT 1 y 2). No se agregan archivos de datos y el SPEC no trae cifras ni nombres de la planilla.
- **`tools/paridad/esperados/`:** la rama no cambia ningún archivo de `tools/` ni de `legacy/`, ni ninguna prueba que ya existía; `carga.py` es un módulo nuevo que nada de lo portado importa.
- Los casos 1, 2, 3, 5 y 6 se volvieron a calcular a mano y dan lo del SPEC. `pytest`: 1697 pasan y 1 se salta (la copia real; 1695 antes de la revisión); `tools/revisar_documentos.py`, sin nada por corregir.

Correcciones:

- C1. `horas_por_bloque` infinito pasaba la validación (`inf > 0`) y daba horas infinitas, que no se pueden escribir en JSON (`json.loads` acepta `Infinity`). Ahora da `ValueError`, como NaN; se suma al caso 4.
- C2. `docs/ARQUITECTURA.md` quedó con dos filas de `carga.py` (la que dejó la planificación y la de la sesión). Queda la de la sesión.
- C3. La propuesta 3 no tenía caso. Prueba nueva, `test_revision_textos_distintos_y_compartida_por_tabla`: HHH8008-01, sin taller, con dos clases de cátedra «ANA» y «BETO» da 1 bloque a cada uno; con la tabla CATEDRA → ANA, BETO y ELISA, 2 bloques y 3 horas a cada uno (1,5 por bloque).

Observaciones, sin corrección:

- R1. **Falta una pregunta para Ignacio por la propuesta 3.** Si las clases de una actividad traen textos distintos, `profesores_por_actividad` muestra la actividad con todos los nombres, pero la carga le suma a cada uno solo los bloques de su clase. Si después alguien corrige esa actividad con los mismos nombres (`corregir_profesor`), la lista que se ve no cambia y cada profesor pasa a sumar todos los bloques. La regla confirmada dice que una actividad compartida suma completa a cada profesor que participa: ¿quien aparece en una sola de las clases participa de toda la actividad? La ficha dejó al SPEC decidir dos detalles, y este es un tercero. Propuesta: mantener la carga por clase (calza con los choques de profesor) y preguntarlo. No frena: la RC5 ya avisa esos paralelos en el informe de importación.
- R2. Dos actividades del mismo paralelo en el mismo bloque (cátedra en una sala y laboratorio en otra, con el mismo profesor) suman dos bloques, y `profesorEnBloque` cuenta uno. Sigue de contar cada `(paralelo, bloque, actividad)`; va con la pregunta 2.
- R3. La propuesta 7 dice que las reservas no suman. Eso vale si el catálogo se arma con `reservasComoBloqueo` (la configuración del escenario la trae); con la configuración por defecto una celda «RESERV…» con actividad y profesor es una clase y suma. La 13f tiene que armar el catálogo con la configuración del escenario.
- R4. La comparación con la fórmula de la planilla, que pide el criterio de cierre, se hizo después de esta revisión, con la copia anonimizada y fuera del repositorio: difiere en la unidad y en las compartidas (resultado en «Verificación de punta a punta»). No es un error del cálculo: la regla confirmada cambia las dos cosas.
- R5. **Conviene avisarle a Ignacio** que la tabla de la app no va a dar los números de la planilla: allá la carga es la cantidad de paralelos, repartidos entre sus profesores; acá son horas, sin repartir. Pregunta propuesta: ¿quiere ver además, como apoyo, la cifra de la planilla (paralelos repartidos)? No frena.
