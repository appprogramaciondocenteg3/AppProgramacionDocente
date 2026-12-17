# SPEC · Profesor por actividad (V-10)

## Encargo
- Funcionalidad y responsable: el profesor de cada actividad de cada paralelo, deducido de «A, B» y corregible, con la hoja «ProfesoresPorActividad» por encima. Equipo con Claude Code.
- Sesión y tipo: **RC5 · Profesor por actividad** (`docs/sesiones/RC5.md`). Regla confirmada (V-10).
- Usuario, situación concreta y decisión que necesita tomar: la coordinación importa la planilla y quiere saber quién hace cada cátedra, taller y laboratorio. Cuando la regla antigua no alcanza (tres nombres, dos nombres sin taller, celdas distintas), lo ve en el informe de importación y lo corrige en la app, y la app no le deja dejar a un profesor con dos clases a la vez.
- Estado: borrador del equipo. Lo marcado [PROP] es propuesta del equipo; las preguntas están al final.
- Fecha y resultado de la revisión: pendiente (revisión independiente en otro chat).

## Comportamiento actual y cambio solicitado

**Antes [OBS]** (R-PRO-02, `pfProfesoresDeClase_`): un texto «A, B» por paralelo. Si el paralelo tiene taller, A va a cátedra y laboratorio y B al taller; con un nombre, ese va a todo; sin taller, todos los nombres van a la cátedra (y al laboratorio). Las ayudantías no atan al profesor (R-PRO-01).

**Cambia** [CONF Ignacio 2026-12-10 y 2026-12-14] (V-10): el profesor se registra por actividad. Al importar, la regla antigua da un valor **deducido y corregible**; si el archivo trae la hoja «ProfesoresPorActividad» (paralelo, actividad, profesor), esa manda.

**Se conserva** (ARQUITECTURA A10): `construir_recursos` sin `tabla` (o con una vacía) da lo mismo que antes, igual a Node; ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia. `trabajo` sin `profesoresPorActividad` se comporta como antes.

**Desde la decisión del equipo del 2026-12-17** (specs/movimientos-confirmados, pregunta 5): mover una clase sin profesor no revisa ningún profesor supuesto; por eso, al asignar o corregir el profesor de una actividad se revisa que no quede con dos clases a la vez (V-07). Si queda, no se aplica.

**Fuera de esta entrega:** leer la hoja (ya lo hace la 13a, `app/importacion/hojas.py`); llevar la tabla al escenario, la ruta de la corrección y los casos dudosos al informe (13f); la pantalla (16i); la carga por profesor (RC6); exportar la tabla (13c2).

## Datos e interfaces

### La tabla
Lo que manda sobre lo deducido. Solo guarda lo que **no** es deducido [PROP]: lo deducido se vuelve a calcular de la grilla de ahora, así un movimiento o un cambio de la celda Profesores (`invertir_profesores`) se ven; lo de la hoja o corregido, no.

```
{"BBB2002-01": {"LABORATORIO": {"profesores": ["DIEGO"], "origen": "hoja"}},
 "CCC3003-01": {"CATEDRA":     {"profesores": ["ELISA", "FELIPE"], "origen": "editada"}}}
```

Paralelos: ids del catálogo, con su modo de normalización (la ficha, «Ojo RC1b»). Actividades en mayúsculas. Nombres recortados, sin vacíos ni «()», sin repetir sin distinguir mayúsculas (como las claves de `profesorEnBloque`).

### Motor
| Función | Módulo | Qué hace |
|---|---|---|
| `tabla_desde_hoja(filas, normalizacion)` | `motor/profesor_actividad.py` (nuevo) | Las filas que deja la 13a (`{paralelo, actividad, profesor}`, paralelo en `"v09"`) → tabla con origen `"hoja"`. El paralelo se lee con `normalizacion.paralelo_comparable` (la del catálogo, `normalizacion_de(catalogo)`); si no se puede leer en ese modo, la fila se salta. Varias filas del mismo par suman profesores en orden |
| `profesores_por_actividad(catalogo, horas_mallas=None, tabla=None)` | ídem | `{paralelo: {actividad: {profesores, origen}}}` con `origen` `"deducida"`, `"hoja"` o `"editada"`. Lo deducido une, en orden, los nombres de R-PRO-02 de todas las clases (no réplicas) de esa actividad. La tabla manda **por paralelo y actividad**; lo que no nombra sigue deducido [PROP, pregunta 1] |
| `casos_dudosos(catalogo, horas_mallas=None, tabla=None)` | ídem | Lista para el informe de importación (ver abajo) |
| `aplicar_tabla`, `profesores_con_tabla`, `limpiar_nombres` | ídem | Ayudantes; `construir_recursos` usa `aplicar_tabla` |
| `construir_recursos(datos, catalogo, horas_mallas=None, tabla=None)` | `motor/recursos.py` | Parámetro nuevo. En cada clase (no réplica, que ata al profesor) que la tabla nombra, `profesores` sale de la tabla; si queda vacío, `profesor` también queda `""` (si no, `profesor_del_paralelo` y `conflictos` volverían a deducir del texto). Lo demás, igual. Así `profesorEnBloque`, `conflictos`, `validar_mover` en `"v07"`, el análisis y los diagnósticos ven la corrección sin cambiar |
| `cambios.corregir_profesor(trabajo, config, paralelo, actividad, profesores)` | `motor/cambios/profesores.py` (nuevo) | La corrección como Cambio (abajo) |
| `cambios.ProfesorBloqueado` | ídem | `ValueError` con `codigo="ocupado"`, `profesor`, `bloque` y `paralelos` |
| `contexto_de_trabajo` y `deshacer` | `motor/cambios/pendientes.py` | Pasan `trabajo["profesoresPorActividad"]` a los recursos y devuelven la tabla de antes. Sin la clave, como antes |

`recursos.py` queda en 393 líneas; lo nuevo va en módulos aparte, como pide la ficha. `profesor_actividad.py` importa `recursos.py`; `construir_recursos` importa `aplicar_tabla` dentro de la función para no hacer un ciclo.

### Casos dudosos
`[{codigo, paralelo, actividad?, nombres?, texto}]`, en el orden de las clases y después el de la tabla [PROP]:

| `codigo` | Cuándo | Por qué es dudoso |
|---|---|---|
| `mas_de_dos_nombres` | Una celda Profesores del paralelo trae más de dos nombres | R-PRO-02 reparte dos; con taller, desde el tercero no van a ninguna actividad |
| `varios_sin_taller` | Una celda trae dos nombres y el paralelo no tiene taller | Los dos quedan en cátedra y laboratorio, aunque uno haga solo una |
| `textos_distintos` | Las clases de una misma actividad del paralelo traen textos distintos | Lo deducido une los nombres; puede que uno sobre |
| `tabla_sin_clases` | La tabla nombra una actividad (con profesor) que el paralelo no tiene en la grilla | No cambia ninguna clase. (Un paralelo sin ninguna clase ya lo avisa la 13a como `paralelo_sin_clases`) |

Los tres primeros miran solo las actividades que siguen deducidas: si la hoja o una corrección trae todas las del paralelo, deja de ser dudoso. Los dos primeros salen uno por paralelo (los dos son la propuesta del equipo del 2026-12-11, V-10 (A)); `textos_distintos` y `tabla_sin_clases` los agrega esta sesión [PROP].

### La corrección como Cambio
`corregir_profesor(trabajo, config, paralelo, actividad, profesores)` devuelve un trabajo nuevo, sin mutar el que recibe:
- Valida: `actividad` CATEDRA, TALLER o LABORATORIO (sin distinguir mayúsculas; una ayudantía da `ValueError`, R-PRO-01); el paralelo tiene clases (no réplicas) de esa actividad; ningún nombre trae coma (se confundiría con «A, B») [PROP].
- Mismos profesores que ahora y en el mismo orden: devuelve una copia igual, sin Cambio y sin cambiar el origen [PROP].
- Arma los recursos con la tabla nueva y revisa, en cada clase de esa actividad del paralelo, que ningún profesor de la lista tenga en ese bloque una clase de **otro** paralelo (la misma comparación que «ya hace clases ahí»: nombre en mayúsculas). Si alguno la tiene, lanza `ProfesorBloqueado` con «{P} ya hace clases en {bloque} ({paralelos}): no puede tener dos clases a la vez.» y no cambia nada.
- Cambio: `{tipo: "profesor", paralelo, actividad, profesores, antes, origenAntes, texto}`, con `texto` «BBB2002-01, cátedra: CARLA, DIEGO → CARLA» («sin profesor» si una lista está vacía). La corrección no toca la grilla ni la fotografía (los alumnos no cambian).
- Deshacer (`{nPendientes: 1, celdas: [], estado, profesoresPorActividad: la de antes}`): devuelve la tabla de antes; si no había, quita la clave.

Ejemplo de quien lo usa (13f): al importar, `trabajo["profesoresPorActividad"] = tabla_desde_hoja(datos.profesores_por_actividad, normalizacion_de(catalogo))` si vino la hoja; al leer, `profesores_por_actividad(catalogo, config["horasMallas"], trabajo.get("profesoresPorActividad"))`; al corregir, `corregir_profesor`, y `ProfesorBloqueado` es el bloqueo que responde la API.

## Funciones antiguas que cubre
Ninguna nueva: la regla antigua sigue en `pfProfesoresDeClase_` y `pfParalelosConTaller_` (`motor/recursos.py`, con paridad). Esta sesión agrega a sus filas de `docs/INVENTARIO.md` dónde quedó V-10.

## Reglas y decisiones abiertas

### Obligatorias
- [CONF Ignacio 2026-12-10] V-10: profesor por actividad.
- [CONF Ignacio 2026-12-14] V-10: regla antigua como valor deducido y corregible; la hoja manda si viene.
- [CONF Ignacio 2026-12-10] V-07 y decisión del equipo del 2026-12-17: asignar o corregir no puede dejar a un profesor con dos clases a la vez.
- [OBS] R-PRO-01: las ayudantías no atan al profesor. Se conserva: una fila AYUDANTIA de la hoja entra a la tabla pero no cambia ninguna clase.

### Propuestas del equipo [PROP]
1. La tabla manda por (paralelo, actividad); lo que no nombra sigue deducido (pregunta 1).
2. La tabla guarda solo lo que no es deducido; lo deducido se recalcula de la grilla de ahora.
3. «Revisar que no quede con dos clases a la vez» compara solo con clases de **otros** paralelos, como `conflictos`: un profesor en dos actividades del mismo paralelo en el mismo bloque (laboratorio en dos salas) no bloquea (B-07).
4. Solo bloquea «dos clases a la vez». Que el profesor no esté disponible en ese bloque no se revisa al corregir (pregunta 3).
5. Corregir revisa solo los profesores que quedan en la actividad corregida, también si ya venían de antes: si el dato importado ya traía a ese profesor con dos clases a la vez, la corrección que lo mantiene se bloquea (pregunta 4).

### Preguntas
1. **Para Ignacio** (V-10): si la hoja «ProfesoresPorActividad» trae solo algunas actividades de un paralelo, ¿las demás siguen deducidas de «A, B» o quedan sin profesor? Propuesta: siguen deducidas, y el paralelo sigue en los casos dudosos si alguna de ellas lo es. No frena a la 13f (es un cambio de una línea en `profesores_por_actividad` y `aplicar_tabla`).
2. **Para Ignacio** (V-10, R-PRO-01): la hoja acepta filas de AYUDANTIA (la 13a las lee). ¿Una ayudantía tiene profesor que se registre? Hoy no ata al profesor (no choca ni suma carga). Propuesta: se guarda y se muestra, pero no cuenta. Toca a la RC6 si la respuesta es que cuenta.
3. **Para el equipo** (V-07): al corregir, si el profesor nuevo no está disponible en algún bloque de esa actividad, ¿se avisa (y, si acepta, se agrega la disponibilidad, como al mover)? Propuesta: sí, como aviso que se puede aceptar; lo arma la 13f con `puede_en_bloque` por cada bloque de la actividad, sin cambiar el motor. No frena.
4. **Para el equipo** (V-07, la pregunta abierta de R-MOV-11 sobre los choques que ya vienen en la planilla): ¿una corrección que deja un choque que ya venía importado se bloquea? Hoy sí (propuesta 5). No frena.

## Criterios de aceptación (casos calculados a mano)

Grilla inventada `_grilla()` de `backend/tests/test_profesor_actividad.py` (fila de la hoja = 3 + id del bloque; S1 y S2):

| Bloque | S1 | S2 |
|---|---|---|
| Lu 1-2 (0) | AAA1001-1 CATEDRA «ANA, BETO» | BBB2002-1 CATEDRA «CARLA, DIEGO» |
| Lu 3-4 (1) | AAA1001-1 TALLER «ANA, BETO» | CCC3003-1 CATEDRA «ELISA, FELIPE, GABRIEL» |
| Lu 5-6 (2) | AAA1001-1 LABORATORIO «ANA, BETO» | |
| Lu 7-8 (3) | DDD4004-1 CATEDRA «HUGO» | |
| Lu 9-10 (4) | DDD4004-1 CATEDRA «IRENE» | |
| Lu 11-12 (5) | EEE5005-1 AYUDANTIA «ANA» | |
| Ma 1-2 (7) | BBB2002-1 LABORATORIO «CARLA, DIEGO» | |

1. **Sin tabla.** AAA1001-01 tiene taller: cátedra ANA, taller BETO, laboratorio ANA. BBB2002-01 no tiene taller: cátedra y laboratorio CARLA y DIEGO. CCC3003-01: cátedra ELISA, FELIPE, GABRIEL. DDD4004-01: cátedra HUGO e IRENE (unión de sus dos clases). EEE5005-01 no sale (solo ayudantía). Todo `deducida`.
2. **Casos dudosos sin tabla:** `varios_sin_taller` BBB2002-01 (CARLA, DIEGO); `mas_de_dos_nombres` CCC3003-01 (3 nombres); `textos_distintos` DDD4004-01 CATEDRA (HUGO / IRENE). AAA1001-01 no es dudoso: tiene taller y dos nombres.
3. **Con la hoja** (BBB2002-01 LABORATORIO DIEGO; CCC3003-01 CATEDRA ELISA y « felipe »; DDD4004-01 TALLER HUGO): BBB2002-01 laboratorio DIEGO `hoja` y cátedra sigue CARLA, DIEGO `deducida`; CCC3003-01 cátedra ELISA, felipe `hoja`; DDD4004-01 suma TALLER HUGO `hoja`. Casos: sigue `varios_sin_taller` BBB2002-01 (la cátedra sigue deducida), sigue `textos_distintos` DDD4004-01, aparece `tabla_sin_clases` DDD4004-01 TALLER; CCC3003-01 deja de ser dudoso.
4. **Recursos con la hoja:** `profesorEnBloque` pierde «7|CARLA» y «1|GABRIEL» y conserva «7|DIEGO» y «1|FELIPE» (en mayúsculas); disponibilidad, siglas, `conTaller` y las entradas de AAA1001-01 quedan iguales.
5. **Sin tabla, o con `{}`:** `construir_recursos` da el mismo JSON que antes con el fixture de runTestsPF.
6. **Modo:** con `modoNormalizacion: "v09"`, la fila «AAA1001-01» de la hoja corresponde a la clase «AAA1001-1» de la grilla; «FIN100-1401» (inválido en `"v09"`) se salta.
7. **Corregir:** BBB2002-01 cátedra → « CARLA », «carla» deja `["CARLA"]` `editada`, Cambio «BBB2002-01, cátedra: CARLA, DIEGO → CARLA», no toca la grilla y `profesorEnBloque` pierde «0|DIEGO». Deshacer devuelve la tabla de la hoja, sin pendientes ni pila. Sin tabla previa, deshacer quita la clave.
8. **Quitar:** BBB2002-01 cátedra → `[]`: «… → sin profesor»; `profesor_del_paralelo` da `sinProfesor: true` y solo el laboratorio con DIEGO.
9. **Dos clases a la vez:** BBB2002-01 cátedra (Lu 1-2) → CARLA y «ana»: `ProfesorBloqueado` «ana ya hace clases en Lu 1 - 2 (AAA1001-01): no puede tener dos clases a la vez.», bloque 0. BBB2002-01 laboratorio (Ma 1-2) → ANA sí se aplica.
10. **La corrección cuenta al mover en `"v07"`:** mover DDD4004-01 de Lu 7-8 a Lu 5-6 (S2) no se bloquea con HUGO; tras corregir su cátedra a ANA, `validar_mover` en `"v07"` da «ANA ya hace clases ahí (AAA1001-01)», `ocupado`.
11. **Sin cambio:** AAA1001-01 taller → BETO (deducido igual) y BBB2002-01 laboratorio → DIEGO (de la hoja) devuelven el mismo trabajo.
12. **No se aceptan:** ayudantía; EEE5005-01 cátedra (no tiene); DDD4004-01 taller (está en la tabla, sin clases); un nombre con coma.

## Verificación de punta a punta
Sin interfaz ni API en esta sesión. `cd backend && pytest tests/test_profesor_actividad.py` (los 12 casos) y la suite completa, que incluye la paridad de `recursos` en vivo con Node y `tests/test_llamados_con_modo.py`. La 13f lo lleva a la API con `fixtures/importacion-a` (que trae la hoja).

## Entrega
- `pytest`: ver la entrada de progreso de la sesión (`docs/progreso/2026-12-17-RC5.md`).
- Revisión independiente: hecha (2026-12-17, otro chat; `docs/progreso/2026-12-17-RC5-revision.md`). Sin correcciones.

## Revisión

Miró solo el cambio, `PF_Todo.gs › pfRecursos_` y el criterio de cierre de la ficha.

- **Sin la tabla, `construir_recursos` da lo mismo que antes:** el único cambio en la función es `if tabla:` antes de `aplicar_tabla`; con `None` o `{}` no se entra. `contexto_de_trabajo` pasa `trabajo.get("profesoresPorActividad")`, que es `None` en un trabajo sin correcciones. La paridad de `recursos` en vivo con Node (Node 22.23) sigue pasando sin cambios, y se comprobó además con `pf_fixture()` y `horasMallas` de la configuración por defecto que el JSON (con orden) es el mismo con `None`, `{}` y sin el argumento.
- **Corregir no deja a un profesor con dos clases a la vez:** `revisar_ocupado` mira `profesorEnBloque` armado **con la tabla nueva**, así que cuenta las correcciones anteriores de otros paralelos y libera a quien una corrección sacó. Casos extra probados (fuera del repositorio): ANA deja la cátedra de AAA1001-01 y entonces puede tomar la de BBB2002-01 en el mismo bloque, y no puede volver; una corrección a «Quino» en CCC3003-01 bloquea «QUINO» en el taller de AAA1001-01 (mismo bloque, sin distinguir mayúsculas) y, deshecha, deja de bloquearlo; tras varias correcciones ningún nombre nuevo queda en dos paralelos del mismo bloque.
- **`tools/paridad/esperados/`:** ningún archivo de `tools/` ni de `legacy/` cambia en la rama.
- `pytest`: 1616 pasan y 1 se salta (la copia real); `tools/revisar_documentos.py`, sin nada por corregir.

Observaciones, sin corrección (no son del criterio de cierre ni regresiones):

- R1. `corregir_profesor` revisa solo «ocupado», no la disponibilidad (`no_disponible`) del profesor nuevo: la ficha pide solo lo de dos clases a la vez. Si la interfaz debe avisarlo al corregir, es de la 13f.
- R2. El mismo profesor se reconoce solo con `upper()` (como `profesorEnBloque` del original): «Ána» y «ANA», o un espacio doble, cuentan como dos personas y no se bloquean. Igual que el comportamiento antiguo al mover.
- R3. Un choque dentro del mismo paralelo (dos actividades suyas en el mismo bloque) no se revisa, como en `conflictos` del original (`otros_en` excluye el propio paralelo).
