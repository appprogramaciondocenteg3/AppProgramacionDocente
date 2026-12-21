# SPEC — pedidos-pantallas: lo que las pantallas hechas le pidieron a la API

## Encargo
- Funcionalidad y responsable: seis datos o ajustes cortos que pidieron las pantallas de agregar (16e2, specs/interfaz-agregar, pedidos 1 a 3) y de profesores (16i, specs/interfaz-profesores, pedidos 1 y 2, y su «Revisión de planificación», P1 y P3). Sofía, con Claude Code.
- Sesión: **13h · Pedidos cortos de las pantallas** (`docs/sesiones/13h.md`). Tipo: API (`backend/app/`); el motor no se toca.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación agrega una clase y quiere ver, sin un pedido por bloque, qué salas quedan libres en cada bloque, qué profesor tendría la clase y dónde no puede o ya hace clases, y en la verificación cuánto cambian los choques. En Profesores, quiere fijar y quitar las horas por bloque, ver un error legible si escribe mal, y marcar «planta» también a quien no tiene sigla.
- Estado: acordada (la forma de cada campo la decide este SPEC; las de los pedidos eran propuestas).
- Fecha y resultado de la revisión: 2026-12-21, revisión independiente en otro chat: aprobada con dos correcciones al mensaje del 422 (ver «Revisión»).

## Comportamiento actual y cambio solicitado

**App antigua [OBS]:** en el modo asignar, `pintarGrilla` (PF_App.html:1551-1569) muestra en cada bloque «N salas · Génesis», raya los bloques donde el profesor de la clase no está disponible (`conflictosProfesorAsig`) y pone sus avisos; `pintarDetalle` (:2645-2660) dice quién es el profesor (`profesoresAsig`: la columna Profesores de CursosYProfes, o la de sus clases, con la regla de cátedra y taller) y cuántos bloques no puede. `tipoProfesor` (:921) busca el tipo primero en el DIRECTORIO por nombre.

**Antes de esta sesión:** las salas de cada bloque eran un pedido a `salas-libres` por bloque; ninguna ruta daba el profesor de la clase que se agrega; `agregar/simular` no traía la diferencia de choques; un pedido mal formado respondía solo `{detail}` (el formato de FastAPI), sin `codigo` ni `mensaje`; `horasPorBloque` no se podía quitar una vez fijado (`null` es «no cambiar»); y `profesores[]` del escenario trae solo a quienes están en la tabla sigla/profesor.

**Cambia:** solo se agrega. Ningún campo que ya existe cambia de nombre, de forma ni de valor. Los campos nuevos van **al final** de cada objeto, y en todas las rutas que entregan esa forma.

**Fuera de esta entrega:** `frontend/` (16j); guardar y exportar (13c2); el ingreso (13d); estimar un paralelo sin clases o sin inscritos (pregunta a Ignacio, specs/interfaz-agregar «Sin estimar»); el 400 de un cuerpo que no se puede leer (ver «Reglas», [PROP 4]).

## Datos e interfaces

Todas las respuestas siguen trayendo `escenarioId` y `version`. Ninguna consulta sube la versión.

### Unidades
| Unidad | Campos nuevos |
|---|---|
| **Ya dividido por R: no se divide otra vez** | `POST …/agregar/simular`: `deltaChoques` |
| **Sin alumnos** | lo demás: salas (matrícula y cupos, como `salas-libres`), profesores, mensajes, configuración |

### Los seis pedidos

| # | Pedido | Dónde | Forma |
|---|---|---|---|
| 1 | El profesor de la clase que se agrega y sus impedimentos en cada bloque (interfaz-agregar, pedido 1) | `GET …/agregar/estimacion` | `profesorDeLaClase`: un objeto con las cuatro actividades del cambio `agregar`, en el orden `CATEDRA`, `AYUDANTIA`, `TALLER`, `LABORATORIO`; cada una `{profesores: [nombre], conflictos: [{bloque, conflictos: [{codigo, tipo, texto, profesor, paralelos?}]}]}`. `profesores` es `profesoresAsig`; `conflictos`, los bloques de la grilla donde `conflictosProfesorAsig` (modo `v07`: `no_disponible` es blando, `ocupado` es duro y trae `paralelos`) da alguno, en orden. Se calcula también donde el paralelo ya tiene clase (la app antigua los cuenta así en el panel, :2649; la semana no los pinta, :1554). Una ayudantía no tiene profesor: `{profesores: [], conflictos: []}` |
| 2 | `deltaChoques` en `agregar/simular` (interfaz-agregar, pedido 2) | `POST …/agregar/simular` | `deltaChoques = despues.choques − antes.choques`, como en `/simular`, ya dividido por R |
| 3 | Las salas libres de cada bloque en la estimación (interfaz-agregar, pedido 3; consultas-mover, pregunta 2) | `GET …/agregar/estimacion?paralelo=X&estudiantes=N` | `salasLibres: [{bloque, salas}]`, un elemento por bloque de la grilla donde `X` no tiene clase, en orden; `salas` es lo que da `GET …/salas-libres?bloque=B&estudiantes=N` (sin `columna`). `estudiantes` es opcional y se valida igual que allí. Va también cuando `bloques` es `null` (sin clases o sin inscritos): en ese caso son todos los bloques de la grilla |
| 4 | Un pedido mal formado responde `{codigo, mensaje}` (interfaz-profesores, pedido 1; P3) | Todas las rutas (el 422 de validación, `main.py › _pedido_mal_formado`) | `{detail, codigo: "pedido_mal_formado", mensaje}`. `detail` sigue igual. `mensaje`, en español, dice el primer error con el nombre del campo y, si hay más, cuántos: «Pedido mal formado: horasPorBloque tiene que ser mayor que 0.», «Pedido mal formado: profesores admite como máximo 20 elementos.», «Pedido mal formado: Falta bloqueDesde. Hay 1 error más.». Nunca repite el valor recibido; el nombre de una clave que no se acepta solo si parece un nombre de campo (si no, «un campo», revisión). Las frases están en `app/validacion.py` |
| 5 | Una forma de quitar `horasPorBloque` (interfaz-profesores, pedido 2) | `PATCH …/configuracion` | Campo nuevo `quitarHorasPorBloque: true`: borra la clave de la configuración y sube la versión; si no estaba, no cambia nada. Con `horasPorBloque` a la vez, o solo con `false`, es un 422 de validación. `horasPorBloque: null` sigue siendo «no cambiar». Como fijarlas, no se deshace con «Deshacer» ni regenera la fotografía |
| 6 | El tipo de quien tiene clases y no está en la tabla de siglas (P1) | Todas las rutas que entregan el escenario: `POST /escenarios/importar`, `GET /escenarios/{id}`, `POST …/cambios`, `…/deshacer` y `…/fotografia` | `profesoresSinSigla: [{nombre, tipo}]`, después de `bloquesProtegidos`: quienes aparecen en `catalogo.entradas[].profesores` (sin réplicas, con la tabla de profesores por actividad aplicada) y no tienen sigla (`pfSiglaDeProfesor_`), uno por nombre comparable, con el nombre de su primera clase, ordenados por nombre como `profesores[]`. `tipo` es `tipoProfesor` (`PLANTA`, `AGREGADO` o «» si el DIRECTORIO no lo trae). `noPuede` no va: sin sigla no hay disponibilidad (R-PRO-04) |

**Comprobado antes de decidir el 6** (encargo de la ficha): con el escenario B y las clases de BETO a nombre de «Zoe Nueva», que no está en la tabla de siglas y es planta en un DIRECTORIO inventado, la importación avisa `profesor_sin_sigla`, `profesores[]` no lo trae y `profesores/carga` le da `tipo: "PLANTA"` y `sigla: ""`. Prueba `test_6_el_caso_existe`. Se eligió un campo aparte, y no sumarlo a `profesores[]`, porque allí `sigla` siempre es una sigla y `noPuede` sale de ella: sumarlo cambiaría lo que significan esos campos.

### Ejemplos (datos inventados)

`GET …/agregar/estimacion?paralelo=AAA1001-02&estudiantes=20` con la planilla A (R = 20), recortado:

```json
{"escenarioId": "…", "version": 2, "replicas": 20, "paralelo": "AAA1001-02", "existente": true,
 "bloques": [{"bloque": 0, "alumnos": 0}, …],
 "salasLibres": [{"bloque": 0, "salas": []},
                 {"bloque": 1, "salas": [{"columna": 4, "nombre": "IBC 2-C", "capacidad": 40, "genesis": false, "misma": false, "cabe": true}, …]}, …],
 "profesorDeLaClase": {
   "CATEDRA": {"profesores": ["ANA PEREZ"], "conflictos": [
     {"bloque": 0, "conflictos": [{"codigo": "ocupado", "tipo": "duro", "texto": "ANA PEREZ ya hace clases en ese bloque (…)", "profesor": "ANA PEREZ", "paralelos": ["…"]}]},
     {"bloque": 10, "conflictos": [ … ]},
     {"bloque": 17, "conflictos": [{"codigo": "no_disponible", "tipo": "blando", "texto": "ANA PEREZ no está disponible en ese bloque", "profesor": "ANA PEREZ"}]}]},
   "AYUDANTIA": {"profesores": [], "conflictos": []}, "TALLER": {…}, "LABORATORIO": {…}}}
```

`PATCH …/configuracion` con `{"version": 1, "horasPorBloque": 0}`:

```json
{"detail": [{"type": "greater_than", "loc": ["body", "horasPorBloque"], "msg": "Input should be greater than 0"}],
 "codigo": "pedido_mal_formado", "mensaje": "Pedido mal formado: horasPorBloque tiene que ser mayor que 0."}
```

## Funciones antiguas que cubre
Ninguna nueva. La API entrega `profesoresAsig` y `conflictosProfesorAsig` (portadas con paridad en la Sesión 12, `motor/diagnosticos/profesores.py`), `pfSalasLibres_` (como `salas-libres`) y `tipoProfesor` (Sesión 13e) en las rutas de arriba.

## Reglas y decisiones abiertas
- Obligatoria: el cálculo es del motor; la API solo llama a funciones portadas y filtra o junta sus resultados.
- Obligatoria: solo se agrega (encargo de la ficha). Una prueba anterior cambió: `test_escenario_edicion.py › test_un_cambio_mal_escrito_es_un_422` exigía que el 422 de validación **no** trajera `codigo`; ahora exige `pedido_mal_formado` y que `detail` siga.
- [PROP 1] El profesor va en `agregar/estimacion` y no en `agregar/simular`: la semana lo necesita en todos los bloques antes de elegir uno, y la estimación ya es el pedido único del modo. Va para las cuatro actividades a la vez, para que cambiar el tipo no pida la estimación otra vez (con todos los alumnos tarda casi un segundo).
- [PROP 2] Los impedimentos del profesor usan el modo `v07` (con `codigo` y `tipo`), como el bloqueo al mover (V-07), y no los textos sueltos del modo antiguo.
- [PROP 3] Quitar las horas es un campo aparte (`quitarHorasPorBloque`) y no `horasPorBloque: null`, que hoy significa «no cambiar»: cambiar ese significado sería cambiar un campo que ya existe.
- [PROP 4] El 400 de FastAPI cuando el cuerpo no se puede leer (un JSON muy anidado, un entero de miles de cifras) sigue como `{detail}`: no es el 422 que pidió la pantalla y una prueba de la revisión de la 13b2 fija su forma exacta. Si la pantalla lo necesita, es un pedido aparte.
- [OBS] `profesoresAsig` toma primero la columna Profesores de CursosYProfes y no mira la tabla de profesores por actividad (V-10): una corrección del profesor no cambia el profesor de la clase que se agrega. Ver pregunta 1.

### Preguntas
1. **Para el equipo:** con V-10, ¿el profesor de una clase que se agrega debería salir de la tabla de profesores por actividad (la hoja «ProfesoresPorActividad» o lo corregido) cuando trae esa actividad, como hacen las clases que ya están? Hoy sale de CursosYProfes, como en la app antigua. Una clase recién agregada sin profesor en su celda toma el de la tabla al armar los recursos, así que el aviso de la estimación y el bloqueo posterior podrían nombrar a profesores distintos. No frena.

Para Ignacio no hay preguntas nuevas.

## Criterios de aceptación
1. Dada la planilla A con predicción, cuando se pide la estimación de `AAA1001-02`, entonces `profesorDeLaClase.CATEDRA` es ANA PEREZ con impedimentos en los bloques 0 y 10 (`ocupado`, duro) y 17 (`no_disponible`, blando), y la ayudantía no tiene profesor.
2. Dada `BBB2002-02` (sin clases), cuando se pide su estimación, entonces `bloques` es `null` pero `salasLibres` trae todos los bloques de la grilla y `profesorDeLaClase.CATEDRA` es DANIEL SOTO.
3. Dado cualquier bloque de `salasLibres`, con o sin `estudiantes`, entonces es lo mismo que da `salas-libres` para ese bloque.
4. Dado el escenario B con 3 réplicas, cuando se simula agregar una cátedra de `CCC3003-01` en Lu 1-2, entonces `deltaChoques` es `despues.choques − antes.choques` = 3, y `antes.choques` es el del resumen de la fotografía.
5. Dado `horasPorBloque: 0`, `"1,5"`, `true` o `Infinity`, o 21 nombres al corregir un profesor, entonces la respuesta es 422 con `detail`, `codigo: "pedido_mal_formado"` y un `mensaje` en español que nombra el campo; nada cambia.
6. Dadas horas por bloque fijadas, cuando se envía `quitarHorasPorBloque: true`, entonces la configuración ya no las trae, la versión sube y la carga vuelve a `horas: null`; enviarlo otra vez no cambia nada.
7. Dado un profesor con clases, sin sigla y planta en el DIRECTORIO, entonces `profesoresSinSigla` lo trae con `PLANTA` en las cinco rutas que entregan el escenario; si se corrige su actividad a alguien con sigla, desaparece, y deshacer lo devuelve.

## Verificación de punta a punta
- `cd backend && pytest`: `tests/test_pedidos_pantallas.py` (un bloque por pedido, y las comparaciones de lo que entregan el GET y el POST o PATCH de cada forma ampliada: el escenario en sus cinco rutas, la configuración en el PATCH y en el GET, y el 422 en un GET y en un POST).
- `git diff --exit-code -- tools/paridad/esperados`: la sesión no toca `tools/`, `legacy/` ni `motor/`.
- A mano, con el servidor y `fixtures/importacion-a`: ver «Entrega».

## Revisión
Revisión independiente (2026-12-21, Sofía con Claude Code), en otro chat, desde la rama de la sesión (`ddf459f`). Miró solo el cambio (`git diff origin/main...`), este SPEC, `PF_App.html › profesoresAsig`, `conflictosProfesorAsig`, el modo asignar de `pintarGrilla` y `pintarDetalle`, `tipoProfesor`, y el criterio de cierre de la ficha.

- **Solo se agrega.** Cada campo nuevo va al final de su objeto; ninguno existente cambia. `profesoresSinSigla` sale de `campos_interfaz` → `vista_escenario`, la única forma del escenario, y la prueba de la sesión lo mira en importar, leer, cambios, deshacer y fotografía. El 422 de validación sale de un solo manejador (`main.py`), igual en GET y en POST. El único cambio de una prueba anterior (`test_un_cambio_mal_escrito_es_un_422`) está bien justificado: lo que exigía (que el 422 de validación no trajera `codigo`) es justo lo que pidió la pantalla; `detail` sigue y se sigue comprobando. La rama se fusiona sin conflictos con `main` de hoy.
- **El cálculo es del motor.** `profesorDeLaClase` llama a `profesores_asig` y `conflictos_profesor_asig` (paridad, Sesión 12) en cada bloque de la grilla; `salasLibres`, a `salas_libres` con la misma fila y columna que `salas-libres` (`None` y el `-1` del original dan lo mismo: ninguna sala tiene columna −1); `profesoresSinSigla`, a `sigla_de_profesor`, `nombre_comparable` y `tipo_profesor`. La API solo filtra y junta. Comparado a mano con `profesores/carga`: mismas personas y mismo tipo, salvo que la carga trae una fila por nombre escrito («Zoe Nueva» y «ZOE  nueva» son dos) y `profesoresSinSigla` una por nombre comparable, como dice el SPEC.
- **Unidades.** `deltaChoques` de `agregar/simular`, con el escenario B y 3 réplicas, comparado con `simular_agregar` del motor con R = 1 sobre la misma predicción: `CCC3003-01` en Lu 1-2 da 3,0 y el crudo 9 (= 9 / 3); en otros dos bloques, 0 y 0. Con la planilla A por el servidor (R = 20), 0.
- **H1, corregido.** El `mensaje` repetía entera una clave que no se acepta (`extra_forbidden`): una clave de 100 000 letras daba un mensaje de 100 049 caracteres, y una con espacios salía tal cual. Ahora solo se nombra si parece un nombre de campo (letras, cifras y `_`, hasta 64); si no, «un campo no se acepta en este pedido.» Además, la ubicación (`body`, `query`…) solo se quita al inicio de `loc`: una clave extra llamada `query` se perdía. `detail` no cambia (ya repetía `loc` antes de esta sesión).
- **H2, corregido.** El `ValueError` de `_no_bool` (`true` donde va un entero, `rutas_consultas.py`) daba «Pedido mal formado: debe ser un número entero.», sin el campo, contra el criterio 5. Ahora «bloqueDesde: debe ser un número entero.»; el del modelo entero (`Indica usarBusquedaLocal…`) no cambia.
- **Sin 500:** probados a mano y sin error `NaN`, `-Infinity`, `1e400`, un texto de 100 000 letras en un entero, sustitutos sueltos en un valor, en una clave y en la consulta, un JSON roto, vacío o que no es objeto, sin `content-type`, un `tipo` de cambio desconocido, enorme o que no es texto, un entero de 5 000 cifras en la consulta y un literal con sustituto. Todos responden 422 con `codigo` y un `mensaje` corto que no repite el valor.
- **`quitarHorasPorBloque`:** versión (sube una vez; sin horas no cambia), 409 con versión vieja, 422 junto a `horasPorBloque` o solo con `false`, como dice el SPEC. Junto a `usarBusquedaLocal` distinto: una sola versión, la fotografía se regenera, y deshacer la regeneración no devuelve las horas (`regenerar` y `deshacer` no tocan `horasPorBloque`). Prueba nueva.
- **La interfaz de `main`** (leída, sin cambiar `frontend/`): las guardas de `escenario.service.ts` (`esEscenario`, `esEstimacionAgregar`, `esSimulacionAgregar`, `esConfiguracion`) solo exigen campos que siguen; ninguna compara claves exactas. `leerFalla` muestra ahora el `mensaje` de un 422 de validación. **Cambio de trato, no frena:** `escenario/utils/cambio.ts › leerCambio` trataba un 422 sin `codigo` como conflicto «incierto» (ofrecía cargar de nuevo); ahora es una falla con su mensaje. Es más exacto (un 422 de validación nunca aplica el cambio), pero la 16j debe saberlo. `campoDelError` de Predicción no reconoce «Pedido mal formado: …» y devuelve `null`, como antes. En Importar, el 422 de un pedido sin archivo muestra ahora el mensaje de la API.
- **Observaciones, sin corregir (no frenan):** R1. El panel antiguo cuenta los bloques «donde no puede» en los 35 bloques (`pintarDetalle`, :2649), y `profesorDeLaClase` solo trae los de la grilla: con una grilla sin algún bloque, la cuenta antigua podría ser mayor. La semana no muestra esos bloques. R2. `deltaChoques` sale como decimal (`3.0`), como en `/simular`.
- `pytest`: 1 943 pasan y 1 se salta (la copia real; 1 940 antes de la revisión). `tools/revisar_documentos.py`, sin nada por corregir. `tools/`, `legacy/` y `motor/` no cambian en la rama. A mano con el servidor (`ESCENARIOS_DIR` en una carpeta temporal fuera del repositorio) y `fixtures/importacion-a`: importar (`profesoresSinSigla` vacío), predicción, estimación de `AAA1001-02` con `estudiantes=20` (31 bloques en `salasLibres`, ANA PEREZ con impedimentos en 0, 10 y 17), `horasPorBloque: "abc"`, fijar 1,5 y quitarlas (3 → 4), repetir con versión vieja (409), `agregar/simular` en el bloque 11 (`deltaChoques` 0) y una clave de 50 000 letras.

## Entrega
2026-12-21, Sofía, rama `claude/kind-hamilton-y4dt4w`.

- **Código:** `app/escenarios/agregar.py` (estimación y simular), `rutas_consultas.py` (`estudiantes`), `rutas.py` y `servicio.py` (quitar las horas), `vistas.py` y `servicio.py` (`profesoresSinSigla`), `main.py` y el nuevo `app/validacion.py` (el 422).
- **Pruebas:** `tests/test_pedidos_pantallas.py`, 22 en verde; `pytest` completo, 1940 pasan y 1 se salta (la copia real, sin la variable). Una prueba anterior cambió a propósito (ver «Reglas»).
- **A mano** con el servidor (`ESCENARIOS_DIR` en una carpeta temporal fuera del repositorio) y `fixtures/importacion-a`: importar, generar la predicción, la estimación de `AAA1001-02` con `estudiantes=20` (31 bloques en `salasLibres`, ANA PEREZ en la cátedra; 0,02 s), `horasPorBloque: "abc"` (422 con el mensaje), fijar 1,5 y quitarlas (versión 3 → 4, sin la clave), y `agregar/simular` en el bloque 11 (`deltaChoques` 0).
- **La interfaz de `main`:** no se cambió ni se ejecutó; leído en `escenario/utils/falla.ts`, un 422 de validación pasa a mostrarse con su `mensaje` en vez de «respuesta que no reconoce», y `pedido_mal_formado` no está en ningún conjunto de códigos con trato especial.
- **Sin comprobar:** el tiempo de la estimación con todos los alumnos simulados (lo nuevo no depende de ellos: recorre la grilla 4 veces por bloque).
