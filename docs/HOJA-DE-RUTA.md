# HOJA DE RUTA

Qué sesiones faltan, en qué orden y en qué estado está cada una. El detalle de cada sesión está en su ficha, `docs/sesiones/<id>.md` (las Sesiones 0 a 12, anteriores a las fichas, están en `docs/sesiones/HISTORIAL.md`). Lo hecho en cada sesión, en `docs/progreso/`. Las preguntas abiertas, en `docs/PREGUNTAS.md`. Las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13: si algo choca, mandan esas fuentes.

## Cómo se usa: una sesión es un chat nuevo

Cada sesión se hace en un chat distinto de Claude, que no recuerda nada de los anteriores. Todo lo que la sesión necesita saber tiene que estar en su ficha y en los archivos que la ficha cita.

1. **Elegir.** Los estados del tablero son «Pendiente», «Hecha (fecha)» o «Hecha y revisada (fecha)», y «Espera decisión: <id>», donde el id es una fila de `PREGUNTAS.md`. Una sesión está lista cuando su estado es «Pendiente» y todo lo de «Depende de» está hecho. Dos personas no toman a la vez dos sesiones del mismo carril: tocan los mismos archivos.
2. **Empezar.** `git fetch` y rama `sesion-<id>-<nombre>` desde `main` al día. En Claude en la nube el entorno fija la rama de cada chat (`claude/…`): se usa esa y el título del PR dice qué sesión es. Antes de escribir nada, mira los PR abiertos y las ramas sin fusionar (`git branch -r --no-merged origin/main`): si alguno ya hace esta sesión o toca sus archivos, para y avisa. Después lee:
   - la ficha, `docs/sesiones/<id>.md`, y lo que indica en «Lee antes»;
   - lo que otras sesiones le dejaron: `grep -rnE "Para la.*\b<id>\b" docs/sesiones/`;
   - «Qué dejó» de las fichas de las que depende.

   Mensaje de inicio sugerido: «Sesión `<id>`. Lee `docs/sesiones/<id>.md` y sigue "Cómo se usa" de `docs/HOJA-DE-RUTA.md`. Usa el modo plan y escribe primero el SPEC.»
3. **Cerrar.** Pruebas en verde, tu SPEC al día, `python3 tools/revisar_documentos.py` sin nada por corregir y, de los documentos comunes, **solo estos**:
   - tu ficha: «Qué dejó», «Para las siguientes» y «Preguntas que deja» (formato en `docs/sesiones/_plantilla.md`);
   - tu fila del tablero de abajo: el estado pasa a «Hecha (fecha)»;
   - un archivo nuevo en `docs/progreso/` (formato en `docs/progreso/README.md`);
   - el estado de tus filas en `INVENTARIO.md`;
   - la fila de tu módulo en «Módulos del motor» de `ARQUITECTURA.md`, si creaste o cambiaste un módulo del motor;
   - el `CLAUDE.md` de tu carpeta, solo si aprendiste algo que le sirve a cualquier sesión que trabaje ahí.

   No edites la ficha de otra sesión, `PREGUNTAS.md`, «Qué sigue», el resumen del inventario ni el `README.md`: son de la planificación.
4. **Revisar.** Cada sesión de código tiene una revisión en otro chat, que mira solo el cambio, el original y el criterio de cierre. Sin esa revisión no se fusiona el PR. La revisión parte de la rama de la sesión y va en su propio commit y en su propio archivo de `docs/progreso/`. Ese commit se sube a la rama de la sesión, para que quede en el mismo PR; si el chat de la revisión tiene otra rama, el integrante le da permiso para subirlo ahí (`git push origin HEAD:<rama de la sesión>`, sin forzar) y después borra la rama sobrante. Al terminar, la revisión anota sus hallazgos en el SPEC («Revisión»), cambia el estado de esa fila a «Hecha y revisada (fecha)» y, si corrigió algo que las sesiones siguientes deben saber, lo agrega a «Qué dejó» de esa ficha: es la única ficha ajena que toca.
5. **Planificar.** Cuando se fusiona una sesión o cambia el plan, una persona a la vez y en un PR corto que se fusiona el mismo día: actualiza «Qué sigue»; pasa a `PREGUNTAS.md` las preguntas nuevas de las fichas y quita las respondidas; crea o ajusta fichas; pone al día el resumen del inventario (`python3 tools/resumen_inventario.py`) y el `README.md`, y recorta los `CLAUDE.md` que hayan crecido. La lista completa y lo que queda pendiente de este rol están en `docs/sesiones/planificacion.md`. **Un cambio de orden o de dependencias no vale hasta que está en `main`.**

Por qué está armado así: hasta el 2026-12-16 las fichas, el progreso y las preguntas vivían en dos archivos que todas las sesiones editaban en los mismos párrafos, y tres ramas en paralelo dieron doce conflictos. Ahora cada sesión escribe en archivos propios y en una sola fila de este.

Tipos de sesión y cómo se cierra cada uno:

| Tipo | Qué es | Criterio de cierre |
|---|---|---|
| Paridad | Portar funciones de `legacy/` tal cual (skill `portar-funcion`) | Igualdad exacta con el código antiguo (G-xx o en vivo con Node) |
| Regla confirmada | Comportamiento nuevo pedido por Ignacio, que el código antiguo no tiene | Casos calculados a mano en el SPEC; va como **modo aparte**: el modo antiguo sigue por defecto en el motor y ninguna prueba de paridad ni esperado cambia |
| API | `backend/app/`: traduce HTTP ⇄ motor e importa archivos | Pruebas de la API con datos inventados |
| Interfaz | `frontend/`, una pantalla por sesión | `ng test` y la verificación de punta a punta del SPEC |
| Operación | Servidor, rendimiento, herramientas | Lo que diga su ficha |

## Tablero

El orden es una propuesta [PROP] que sigue las dependencias. Se ajusta al escribir el SPEC de cada sesión.

### Carril Datos

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [RC1](sesiones/RC1.md) | Normalización corregida | Regla confirmada | — | Hecha (2026-12-14) |
| [RC1b](sesiones/RC1b.md) | Modo corregido en todo el motor | Regla confirmada | RC1 | Hecha (2026-12-14) |
| [13a](sesiones/13a.md) | Importación del XLSX | API | RC1 | Hecha (2026-12-15) |
| [13b](sesiones/13b.md) | Escenario: importar, predicción, fotografía y persistencia | API | 13a, 14b, RC1b | Hecha (2026-12-15) |
| [13b2](sesiones/13b2.md) | Vigencia, diagnósticos y sugerencias | API | 13b | Hecha (2026-12-15) |
| [13c](sesiones/13c.md) | Edición: cambios, deshacer y regenerar | API | 13b, 11b | Hecha y revisada (2026-12-17) |
| [13c2](sesiones/13c2.md) | Guardar y exportar | API | 13c | Espera decisión: MOCKUP 5 |
| [13d](sesiones/13d.md) | Ingreso y roles | API | 13b | Pendiente (antes, lo de «Necesita antes» de su ficha) |
| [13e](sesiones/13e.md) | Consultas que pide la interfaz | API | 13b2 | Hecha y revisada (2026-12-17) |
| [13e2](sesiones/13e2.md) | Consultas para mover y agregar | API | 13e, 13c | Hecha y revisada (2026-12-18) |
| [13f](sesiones/13f.md) | Profesores en la API: actividad y carga | API | RC5, RC6, 13c | Hecha y revisada (2026-12-18) |
| [13g](sesiones/13g.md) | Ventanas corregidas en la API | API | RC3 | Hecha y revisada (2026-12-18) |

### Carril Edición

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [11b](sesiones/11b.md) | Otras ediciones | Paridad | — | Hecha y revisada (2026-12-14) |
| [RC2](sesiones/RC2.md) | Movimientos con las reglas confirmadas | Regla confirmada | 11b | Hecha (2026-12-16) |
| [RC4](sesiones/RC4.md) | Reservas como bloqueo de sala | Regla confirmada | 11b | Hecha y revisada (2026-12-16) |

### Carril Predicción

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [14a](sesiones/14a.md) | Predicción: paridad y núcleo | Paridad | — | Hecha (2026-12-14) |
| [14b](sesiones/14b.md) | Predicción: optativos, réplicas y salida | Paridad | 14a | Hecha (2026-12-14) |

### Carril Libre

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [RC3](sesiones/RC3.md) | Ventanas corregidas | Regla confirmada | — | Hecha y revisada (2026-12-18) |
| [RC5](sesiones/RC5.md) | Profesor por actividad | Regla confirmada | — | Hecha y revisada (2026-12-17) |
| [RC6](sesiones/RC6.md) | Carga del profesor | Regla confirmada | RC5 | Hecha y revisada (2026-12-17) |
| [Rendimiento](sesiones/rendimiento.md) | Verificación de destinos más rápida | Operación | — | Espera decisión: D2 |

### Carril Interfaz

Ninguna de interfaz está lista: la 16g espera MOCKUP 5.

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [16a](sesiones/16a.md) | Angular: esqueleto e importar | Interfaz | 13a | Hecha (2026-12-15) |
| [16b](sesiones/16b.md) | Semana y barra de cifras | Interfaz | 16a, 13b | Hecha y revisada (2026-12-15) |
| [16b2](sesiones/16b2.md) | Estructura del frontend | Interfaz | 16b, 16c | Hecha y revisada (2026-12-16) |
| [16b3](sesiones/16b3.md) | Estilo de referencia (mockup V4) | Interfaz | 16b2 | Hecha y revisada (2026-12-16) |
| [16c](sesiones/16c.md) | Lista lateral y detalle | Interfaz | 16b, 13b2 | Hecha y revisada (2026-12-16) |
| [16c2](sesiones/16c2.md) | Panel de diagnóstico y salas del bloque | Interfaz | 16b3 | Hecha y revisada (2026-12-16) |
| [16c3](sesiones/16c3.md) | Vistas de la semana y paneles plegables | Interfaz | 16b3 | Hecha y revisada (2026-12-16) |
| [16c4](sesiones/16c4.md) | El panel y el detalle con las consultas nuevas | Interfaz | 13e | Hecha y revisada (2026-12-18) |
| [16d](sesiones/16d.md) | Mover una clase | Interfaz | 16c, 13b2, RC2, 13c, 16b3 | Hecha y revisada (2026-12-17) |
| [16d2](sesiones/16d2.md) | Mover con las consultas nuevas | Interfaz | 13e2 | Hecha y revisada (2026-12-18) |
| [16e](sesiones/16e.md) | Otras ediciones de una clase | Interfaz | 16d, 13c, 16f3 | Hecha y revisada (2026-12-18) |
| [16e2](sesiones/16e2.md) | Agregar una clase | Interfaz | 16e, 13e, 13e2 | Hecha y revisada (2026-12-19) |
| [16f](sesiones/16f.md) | Diagnósticos | Interfaz | 16c, 13b2, RC4, 16b3 | Hecha y revisada (2026-12-17) |
| [16f2](sesiones/16f2.md) | Diagnósticos en la semana y en el detalle | Interfaz | 16f, 13e | Hecha y revisada (2026-12-18) |
| [16f3](sesiones/16f3.md) | Editar desde Diagnósticos | Interfaz | 16f, 13c | Hecha y revisada (2026-12-18) |
| [16g](sesiones/16g.md) | Guardar y exportar | Interfaz | 16d, 13c2 | Pendiente |
| [16h](sesiones/16h.md) | Predicción y sus parámetros | Interfaz | 16b2, 13b, 14b | Hecha y revisada (2026-12-16) |
| [16i](sesiones/16i.md) | Profesores: actividad y carga | Interfaz | 16c, 13f, 16b3 | Hecha y revisada (2026-12-19) |

### Carril Operación

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [Despliegue](sesiones/despliegue.md) | FastAPI en el servidor | Operación | 13b | Hecha (2026-12-17) |

### Sin carril

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [15](sesiones/15.md) | Evaluación de la FO | Paridad | — | Espera decisión: V-12 |
| [Scraping](sesiones/scraping.md) | Horarios reales de profesores | — | — | Espera decisión: V-06 (falta el archivo) |

**Hitos.** (1) *Ver la semana con datos importados*: **cumplido**. Funciona en local desde la 16b (2026-12-15) y está publicada en el servidor desde el 2026-12-17, con datos inventados; falta probar con la planilla real, que espera el ingreso (13d) y el respaldo de los escenarios. (2) *Mover una clase*: **cumplido el 2026-12-17** (13c y 16d): se mueve, se deshace y se regenera desde la pantalla. Mover tarda unos 5 s con todos los alumnos simulados, y verificar un destino, 11 a 12 s (Rendimiento, D2). (3) El resto: guardar y exportar (13c2 y 16g) e ingreso (13d). Hecho el 2026-12-19: profesores en la pantalla (16i: marcar planta o agregados con el rayado donde no pueden, corregir el profesor de una actividad y la pantalla Profesores con la carga) y agregar una clase desde «Horas que faltan» (16e2). Hecho el 2026-12-18: se edita también desde Diagnósticos (16f3), las demás ediciones de una clase (16e), mover con las consultas nuevas (16d2), los diagnósticos en la semana y el modo Combinación (16f2), los escenarios nuevos cuentan las ventanas como las confirmó Ignacio (13g) y la API ya corrige profesores y entrega la carga (13f).

## Qué sigue

(Lo mantiene la planificación. Al 2026-12-19, después de la 16i, revisada y fusionada.)

- **En curso:** ninguna. (La rama `claude/eloquent-hawking-k8ysx7` es una planificación del 2026-12-17 que quedó sin fusionar y ya no vale: la reemplazaron las siguientes.)
- **Interfaz:** ninguna lista. Con la 16i, todas las pantallas que no esperan una decisión están hechas; la 16g espera MOCKUP 5.
- **Backend:** solo la **13d**, si ya se sabe lo de «Necesita antes» de su ficha.
- **Frenadas por una decisión:** la 13c2 y la 16g (MOCKUP 5: qué significa «Guardar»), Rendimiento (D2) y la 15 (V-12).
- **Sin ficha, API corta** (no frena nada; la planificación le escribe ficha si el equipo la quiere): los pedidos 1 a 3 de specs/interfaz-agregar (el profesor de la clase que se agrega y si puede en cada bloque, `deltaChoques` en `agregar/simular` y las salas libres en `agregar/estimacion`, que es también la pregunta 2 de specs/consultas-mover) y los pedidos 1 y 2 de specs/interfaz-profesores (que `PATCH …/configuracion` responda un `horasPorBloque` inválido con `{codigo, mensaje}` y una forma de quitar el valor). Con el pedido 1 de profesores, `profesores/utils/horas.ts` puede dejar de revisar el número (pregunta 4 de ese SPEC). Cada pedido lleva después un ajuste chico de su pantalla.
- **Sin ficha, menores:** O1 y O2 de la revisión de la 16f2 (specs/interfaz-diagnosticos-semana, «Revisión»), que siguen abiertas: el enlace de sobrecupo de Diagnósticos abre la primera clase del paralelo y no la de esa sala; un 409 de `/malla` o `alumnos-con-clase` con la página al día muestra el mensaje sin marcar la predicción como vencida. «Ver al profesor» desde el detalle (marcarlo y abrir su pestaña; nota de la 16i: la pestaña es interna de `ListaLateral`). Dos planillas inventadas que faltan en `fixtures/`: una con salas Génesis (16f2) y otra con un paralelo cuyas cátedra y taller tienen profesores distintos, para recorrer «Invertir» (16e).
- **Lo más útil que puede hacer el equipo ahora:** decidir MOCKUP 5, que frena guardar y exportar, y averiguar si el servidor permite el inicio de sesión institucional (13d): sin ingreso no se puede cargar la planilla real. Después, las preguntas de specs/interfaz-profesores (1, 3 y 4, y sus propuestas), que no frenan.

Cómo cambió el plan hasta aquí: `docs/sesiones/HISTORIAL.md`.
