# HOJA DE RUTA

Qué sesiones faltan, en qué orden y en qué estado está cada una. El detalle de cada sesión está en su ficha, `docs/sesiones/<id>.md` (las Sesiones 0 a 12, anteriores a las fichas, están en `docs/sesiones/HISTORIAL.md`). Lo hecho en cada sesión, en `docs/progreso/`. Las preguntas abiertas, en `docs/PREGUNTAS.md`. Las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13: si algo choca, mandan esas fuentes.

## Cómo se usa: una sesión es un chat nuevo

Cada sesión se hace en un chat distinto de Claude, que no recuerda nada de los anteriores. Todo lo que la sesión necesita saber tiene que estar en su ficha y en los archivos que la ficha cita.

1. **Elegir.** Los estados del tablero son «Pendiente», «Hecha (fecha)» o «Hecha y revisada (fecha)», y «Espera decisión: <id>», donde el id es una fila de `PREGUNTAS.md`. Una sesión está lista cuando su estado es «Pendiente» y todo lo de «Depende de» está hecho. Dos personas no toman a la vez dos sesiones del mismo carril: tocan los mismos archivos.
2. **Empezar.** `git fetch` y rama `sesion-<id>-<nombre>` desde `main` al día. En Claude en la nube el entorno fija la rama de cada chat (`claude/…`): se usa esa y el título del PR dice qué sesión es. Antes de escribir nada, mira los PR abiertos y las ramas sin fusionar (`git branch -r --no-merged origin/main`): si alguno ya hace esta sesión o toca sus archivos, para y avisa. Claude pregunta el nombre del integrante si el mensaje de inicio no lo dice: va en la entrada de progreso y en cada commit (`CLAUDE.md`, «Reglas»). Después lee:
   - la ficha, `docs/sesiones/<id>.md`, y lo que indica en «Lee antes»;
   - lo que otras sesiones le dejaron: `grep -rnE "Para la.*\b<id>\b" docs/sesiones/`;
   - «Qué dejó» de las fichas de las que depende.

   Mensaje de inicio sugerido: «Sesión `<id>`. Lee `docs/sesiones/<id>.md` y sigue "Cómo se usa" de `docs/HOJA-DE-RUTA.md`. Usa el modo plan y escribe primero el SPEC. Soy `<nombre>`.»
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
| [13c2](sesiones/13c2.md) | Exportar | API | 13c | Hecha y revisada (2026-12-21) |
| [13d](sesiones/13d.md) | Ingreso y roles | API | 13b | Hecha y revisada (2026-12-22) |
| [13e](sesiones/13e.md) | Consultas que pide la interfaz | API | 13b2 | Hecha y revisada (2026-12-17) |
| [13e2](sesiones/13e2.md) | Consultas para mover y agregar | API | 13e, 13c | Hecha y revisada (2026-12-18) |
| [13f](sesiones/13f.md) | Profesores en la API: actividad y carga | API | RC5, RC6, 13c | Hecha y revisada (2026-12-18) |
| [13g](sesiones/13g.md) | Ventanas corregidas en la API | API | RC3 | Hecha y revisada (2026-12-18) |
| [13h](sesiones/13h.md) | Pedidos cortos de las pantallas | API | 13e2, 13f, 13g | Hecha y revisada (2026-12-21) |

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
| [Rendimiento](sesiones/rendimiento.md) | Mover y verificar más rápido | Operación | — | Hecha y revisada (2026-12-21) |

### Carril Interfaz

Al 2026-12-24 no queda ninguna: la 16p se hizo ese día. Faltan por pedir las pantallas de cargar alumnos y de consultas guardadas (Histórico 10).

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
| [16g](sesiones/16g.md) | Exportar | Interfaz | 16d, 13c2 | Hecha y revisada (2026-12-22) |
| [16h](sesiones/16h.md) | Predicción y sus parámetros | Interfaz | 16b2, 13b, 14b | Hecha y revisada (2026-12-16) |
| [16i](sesiones/16i.md) | Profesores: actividad y carga | Interfaz | 16c, 13f, 16b3 | Hecha y revisada (2026-12-19) |
| [16j](sesiones/16j.md) | Ajustes de pantalla con los pedidos cortos | Interfaz | 13h | Hecha y revisada (2026-12-21) |
| [16k](sesiones/16k.md) | Ingreso en la pantalla: sesión, guard y rol | Interfaz | 13d | Hecha y revisada (2026-12-22) |
| [16l](sesiones/16l.md) | Pantalla Consultas | Interfaz | BD3, 16k | Hecha y revisada (2026-12-23) |
| [16m](sesiones/16m.md) | La IA en la pantalla Consultas | Interfaz | BD5, 16l | Hecha y revisada (2026-12-24) |
| [16n](sesiones/16n.md) | Inicio y buscador de clases para mover | Interfaz | 16d2, 16j | Hecha y revisada (2026-12-22) |
| [16o](sesiones/16o.md) | Pestaña Cuentas | Interfaz | 13d, 16k | Hecha y revisada (2026-12-23) |
| [16p](sesiones/16p.md) | Pantalla Escenarios: abrir, borrar y archivar | Interfaz | BD6, 16l | Hecha y revisada (2026-12-24) |

### Carril Histórico

Carril nuevo (2026-12-22): la base histórica, la consola de solo lectura y la IA de consultas que pidió Ignacio (HANDOFF V-25; ARQUITECTURA A19). Sus sesiones tocan `backend/app/historico/`, que creó la BD1 (2026-12-23). Se trabaja con datos inventados: nada de este carril usa datos reales antes de publicar el ingreso y el respaldo en el servidor.

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [BD1](sesiones/BD1.md) | Base histórica: archivo, esquema y archivar un escenario | API | 13c2 | Hecha y revisada (2026-12-23) |
| [BD2](sesiones/BD2.md) | Alumnos por periodo | API | BD1, 13d | Hecha y revisada (2026-12-24) |
| [BD3](sesiones/BD3.md) | Consola SQL de solo lectura | API | BD1, 13d | Hecha y revisada (2026-12-23) |
| [BD4](sesiones/BD4.md) | Consultas guardadas, con dueño y compartir | API | BD3 | Hecha y revisada (2026-12-24) |
| [BD5](sesiones/BD5.md) | IA: de la pregunta al script | API | BD3 | Hecha y revisada (2026-12-23) |
| [BD6](sesiones/BD6.md) | Escenarios y cargas: listar, borrar y quitar | API | BD1, 13d | Hecha y revisada (2026-12-24) |

### Carril Operación

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [Despliegue](sesiones/despliegue.md) | FastAPI en el servidor | Operación | 13b | Hecha (2026-12-17) |
| [Respaldo](sesiones/respaldo.md) | Respaldo de los escenarios y de las bases | Operación | Despliegue | Hecha y revisada (2026-12-23) |

### Sin carril

| Id | Sesión | Tipo | Depende de | Estado |
|---|---|---|---|---|
| [15](sesiones/15.md) | Evaluación de la FO | Paridad | — | Espera decisión: V-12 (pospuesta por el equipo el 2026-12-21; falta avisar a Ignacio) |
| [Scraping](sesiones/scraping.md) | Horarios reales de profesores | — | — | Espera decisión: V-06 (pospuesta por el equipo el 2026-12-22; el archivo llegó) |

**Hitos.** (1) *Ver la semana con datos importados*: **cumplido**. Funciona en local desde la 16b (2026-12-15) y está publicada en el servidor desde el 2026-12-17, con datos inventados; falta probar con la planilla real: el ingreso y el respaldo ya están hechos (2026-12-23) y falta publicarlos en el servidor. (2) *Mover una clase*: **cumplido el 2026-12-17** (13c y 16d): se mueve, se deshace y se regenera desde la pantalla. Desde la sesión Rendimiento (2026-12-21, A17) el motor mueve y verifica unas tres veces más rápido, con los mismos resultados: medido con 26 000 alumnos simulados, mover bajó de 7,8 a 2,3 s y verificar un destino, de 14,6 a 5,1 s; falta medirlo en el servidor. (3) *Exportar desde la pantalla*: **cumplido el 2026-12-22** (16g; no hay «Guardar», A18). *Ingreso y cuentas*: **cumplido el 2026-12-22** (13d y 16k; la pestaña Cuentas, 16o, el 2026-12-23). (4) *Consultar el histórico* (nuevo, 2026-12-22): la IA de consultas que pidió Ignacio (V-25), sobre una base histórica que Ignacio aceptó y una consola de solo lectura (A19); hecha la base y el archivado de un escenario (BD1, 2026-12-23); y la consola SQL de solo lectura en la API (BD3, 2026-12-23); con su pantalla, Consultas (16l, 2026-12-23); y la IA que escribe el script, en la API (BD5, 2026-12-23; probada solo con una IA simulada); y su pantalla (16m, 2026-12-24); y la API que lista y borra escenarios y quita una carga (BD6, 2026-12-24); la pantalla Escenarios, con la que un administrador llena el histórico desde la app (16p, 2026-12-24), y los alumnos por periodo en la API (BD2, 2026-12-24); y las consultas guardadas en la API (BD4, 2026-12-24). Está hecha toda la API del histórico; faltan dos pantallas sin ficha (Histórico 10) y probar la IA con la llave real. Hecho el 2026-12-23: la base histórica (BD1), la consola (BD3), el respaldo diario de los escenarios y de las bases (Respaldo) y la pestaña Cuentas (16o). Hecho el 2026-12-22: la pantalla de inicio y el buscador de clases para mover (16n), y «Exportar» en la franja, con un Excel de las tablas marcadas o el CSV de una (16g). Hecho el 2026-12-21: la API exporta el horario y lo que cambió desde la importación (13c2); la API entrega los pedidos cortos de las pantallas (13h) y las pantallas los usan (16j: al agregar una clase se ve el profesor y dónde no puede, las horas por bloque se pueden quitar y «Ver a … en la semana» desde el detalle), y mover y verificar tardan menos (Rendimiento). Hecho el 2026-12-19: profesores en la pantalla (16i: marcar planta o agregados con el rayado donde no pueden, corregir el profesor de una actividad y la pantalla Profesores con la carga) y agregar una clase desde «Horas que faltan» (16e2). Hecho el 2026-12-18: se edita también desde Diagnósticos (16f3), las demás ediciones de una clase (16e), mover con las consultas nuevas (16d2), los diagnósticos en la semana y el modo Combinación (16f2), los escenarios nuevos cuentan las ventanas como las confirmó Ignacio (13g) y la API ya corrige profesores y entrega la carga (13f).

## Qué sigue

(Lo mantiene la planificación. Al 2026-12-24, después de la BD4.)

- **Nada en curso:** sin ramas de sesión ni PR abiertos.
- **No queda ninguna sesión lista para empezar.** Todas las del tablero están hechas y revisadas, salvo la 15 y Scraping, pospuestas por el equipo.
- **Dos pantallas sin ficha, que el equipo tiene que pedir** (Histórico 10): cargar los alumnos de un periodo y las consultas guardadas. Las dos funciones están en la API y hoy no se pueden usar desde la app. Antes de la segunda conviene que Ignacio responda si está bien que comparta solo el administrador principal (SPEC consultas-guardadas 2).
- **La IA está completa en la app, pero no se ha probado de verdad:** la BD5 y la 16m se hicieron con una IA simulada. Antes de entregarla falta probar que el servidor llega a la API de Claude (Histórico 5), poner la llave y probar los seis ejemplos de Ignacio (SPEC historico-ia 2).
- **Al publicar:** `app.db` pasó a la versión 4 (BD6 y BD4) y `datos.db` a la versión 2 (BD2); el código anterior no arranca o no lee el histórico sobre ellas. En el servidor se actualiza con `deploy/actualizar.sh --forzar`, no se vuelve atrás sin restaurar el respaldo, y después se designa al administrador principal con `deploy/cuenta-admin.sh principal`.
- **Antes de cargar alumnos reales:** los encabezados exactos de la hoja con RUT (Histórico 8).
- **El arreglo de «Cambiar la contraseña»** (PR 112, 2026-12-24) se fusionó sin revisión independiente; es corto y trae sus pruebas.
- **En el servidor, una vez, antes de cualquier dato real** (lo hace el equipo, no una sesión): `deploy/actualizar.sh --forzar`, crear la primera cuenta con `deploy/cuenta-admin.sh`, y `deploy/instalar-cron.sh && deploy/respaldar.sh`; después, ver el respaldo en `deploy/estado.sh`. La actualización automática no hace ninguno de estos pasos. Los respaldos quedan en el mismo disco (SPEC respaldo 1).
- **La llave de la API** la tiene Ignacio. Ya hay dónde ponerla: los pasos están en `deploy/README.md`, «La llave de la IA» (un archivo en el servidor, fuera de la carpeta clonada). La pone él o un integrante directamente ahí; nunca pasa por un chat ni por el repositorio. Al publicar la BD5 hay que correr una vez `deploy/actualizar.sh --forzar`.
- **Falta de Ignacio, sin detener a nadie:** cómo se sabe que un alumno egresó (Histórico 6), si las horas por profesor son semanales o del semestre y si `INF_` es `INF` (SPEC historico-base 1 y 4), y V-27. **Falta del equipo:** los encabezados de la copia anonimizada de alumnos (Histórico 8, antes de la BD2), de dónde salen los inscritos reales por paralelo (Histórico 7), probar la salida HTTPS del servidor hacia la API de Claude (Histórico 5), cuánto disco libre tiene el servidor (SPEC historico-consola 2, antes de publicar la 16l) y la decisión sobre compartir consultas que la BD4 necesita. **Pospuestas por el equipo:** la 15 (V-12; falta avisar a Ignacio) y Scraping (V-06).
- **Sin ficha, para decidir** (`docs/PREGUNTAS.md`):
  - Que la API guarde el «antes» de la verificación, con lo que verificar un destino bajaría de 5,1 a 2,5 s (SPEC rendimiento 1 y 2), y la vía rápida en `metricas/` y `resumen/` (idea 4).
  - Que exportar incluya las disponibilidades aceptadas (SPEC interfaz-exportar, pedidos a la API); la tabla del componente F (SPEC escenario-exportar 1, para Ignacio), y si agregar una clase bloquea donde el profesor ya hace clases (SPEC interfaz-ajustes 1).
- **Rama que sobra:** `claude/eloquent-hawking-k8ysx7`, una planificación del 2026-12-17 que ya no vale. Se puede borrar.

Cómo cambió el plan hasta aquí: `docs/sesiones/HISTORIAL.md`.
