# Historial del plan

Cómo fue cambiando el plan y qué sesiones se hicieron antes de que cada una tuviera su ficha. Es un archivo de consulta: las sesiones no lo leen ni lo editan. Lo nuevo lo agrega la planificación, arriba.

## Cambios del plan

**Qué cambió el 2026-12-23, con dos sesiones nuevas.** El equipo pidió la **BD6** (la API lista y borra escenarios, y quita una carga archivada) y la **16p** (pantalla Escenarios: abrir, borrar y archivar), que depende de la BD6 y de la 16l. Cierran el hueco que dejaron Respaldo, la 16k, la BD1 y la 16l: la base histórica solo se podía llenar con un pedido a la API, y nadie podía ver ni borrar escenarios (Histórico 9). La BD6 va en el carril Histórico porque toca `backend/app/historico/`, así que no va a la vez que la BD2, la BD4 ni la BD5. La **16m** suma un arreglo en Cuentas que encontró la revisión de la 16l. No cambia el orden de las demás.

**Qué cambió el 2026-12-22 (noche), con las respuestas escritas de Ignacio.** La **BD4** deja de esperar una decisión: Ignacio respondió V-15 (se registra a la persona, visible solo para administradores) y solo depende de la BD3. **Scraping** queda pospuesta por el equipo: el script de K1 llegó e Ignacio dijo que no hace falta usarlo (V-06). El equipo decidió, en la sesión 13d, que **la 13d y la 16k se fusionan juntas** y que la 16k parte de la rama de la 13d: el ingreso es siempre obligatorio y sin la pantalla de ingreso la app publicada no se podría usar. La BD2 suma el promedio ponderado y el año de ingreso (V-26). No cambia el orden de las demás.

**Qué cambió el 2026-12-17 (13f).** La 13f depende también de la 13c en el tablero y en su ficha: corregir el profesor va por la ruta de cambios de la 13c, y la ficha ya lo decía en su encargo. No cambia el orden de ninguna otra sesión.

**Qué cambió con la planificación del 2026-12-17, después de la RC5 y la 16f.** La 16f dejó en la página del horario lo que toca la semana y el detalle (modo Combinación, A3 repetida, choques de malla de la clase, Génesis libres y «Alumnos con clase») y la pantalla sin botones de edición hasta la 13c. Entran dos sesiones: la **16f2**, que hace lo primero y depende de la 13e (que suma tres puntos de solo lectura: carreras en común en `/combinaciones`, Génesis libres y alumnos con clase por bloque) y va de a una con la 16c4 y la 16d; y la **16f3**, que agrega los botones de edición y depende de la 13c. La 16d y la 16c4 no cambian.

**Qué cambió con la planificación del 2026-12-16 (tarde).** La 16c y la RC2 se hicieron el mismo día desde `main`, mientras el plan que ponía a la 16c después de la 16b2 y la 16b3 seguía en un PR sin fusionar: por eso la 16c nació con la estructura y el estilo anteriores. No se rehace. Consecuencias: la **16b2** mueve también los archivos de la 16c (parte de 202 pruebas, no de 98) y va sola; la **16b3** da el estilo del V4 también a la lista lateral y al detalle, en dos partes, y donde la app y el V4 difieren manda la app (rótulos de bloque, umbral de 1280 px); lo que el V4 muestra y la 16c no hizo (vistas Compacta y Detallada, «+N más», plegar paneles, «Ampliar», ficha rápida) pasa a una sesión nueva, la **16c3**; la **16c2** queda como estaba; la **16d** depende de la 13c y la 16b3, y no ofrece la excepción de la clave protegida hasta la 13d. Para que no se repita, los documentos se reordenaron (una ficha por sesión, progreso por archivo, preguntas aparte) y se agregó el paso «Planificar»: un cambio de orden no vale hasta que está en `main`.

**Qué cambió con el mockup V4 (2026-12-16).** El equipo fijó el diseño de referencia de la interfaz: `docs/mockup/index.html` (V4), que junta la V2 y la V3 y corrige lo que chocaba con las reglas (ARQUITECTURA A13; el detalle, en `docs/mockup/README.md`). Los cambios posteriores al diseño serán ajustes menores. Consecuencias: entra la **16b3**, que lleva los colores, el marco y la semana que ya existe al estilo del V4 sin cambiar lo que hace la app; la 16c pasaba a esperarla (no ocurrió: ver el párrafo de arriba) y se dividía: la **16c** hace los filtros, la lista lateral y la ficha de la clase, y la **16c2**, el panel de diagnóstico y las salas del bloque. La 16d, la 16e, la 16g y la 16h suman lo que el V4 muestra de sus pantallas. La 16h puede ir en paralelo con la 16b3, que no cambia los nombres de las clases de estilo compartidas. El backend no cambia. El mockup dejó seis preguntas (MOCKUP 1 a 6, más abajo).

**Qué cambió el 2026-12-16.** El equipo decidió cómo se organiza el frontend (ARQUITECTURA A12): por funcionalidad, con `pages/`, `components/`, `services/`, `interfaces/` y `shared/`, y `escenario/` como capa común de datos. Entra una sesión corta, la 16b2, que ordena los archivos que ya existen sin cambiar lo que hace la app. Va antes de la 16c y la 16h, que son las que crean archivos nuevos: por eso las dos pasan de «Lista» a esperar la 16b2. El backend no cambia: RC2, RC4, RC3, RC5 y 13d siguen listas y pueden ir en paralelo.

**Qué cambió con la RC1b (2026-12-14).** El modo `"v09"` llega a todo el motor: viaja en la configuración del escenario (`modoNormalizacion`, `siglasConGuion`) y el catálogo registra con qué se armó. La 13b ya no la espera, y la RC2, la RC4 y la RC5 ya no tienen que ir después.

**Qué cambió con la 16c (2026-12-16).** A la 16d le falta la 13c (la RC2 se hizo el mismo día); a la 16f, la RC4; a la 16i, la RC6. La 16c dejó cuatro pedidos a la 13c (specs/interfaz-lista-detalle), y ninguno la frena.

**Qué cambió con la RC2 (2026-12-16).** A la 16d le falta solo la 13c (la 16c se hizo el mismo día), y ya no tiene que avisar que las dos formas de simular difieren con un laboratorio en dos salas. La 13c aplica con `mover_clase(..., modo="v07")`; la excepción de la clave protegida no se puede confirmar hasta la 13d.

**Qué cambió con la 13b2 (2026-12-15).** Cupo completa: no hay 13b3. La 16c queda lista; a la 16d le faltan la 16c, la 13c y la RC2, y a la 16f, la 16c y la RC4. La API ya entrega los siete pedidos de la 16b, en campos nuevos (specs/escenario-consultas).

**Qué cambió con la 16b (2026-12-15).** La 16c pasa a depender de la 13b2: la API no entrega el nombre, el semestre, las carreras ni el tipo de las asignaturas, y sin eso no hay filtros. Los siete pedidos están en specs/interfaz-semana y en la ficha de la 13b2.

**Qué cambió con la 13b (2026-12-15).** La ficha era demasiado grande para un chat y se dividió. La 13b hizo el escenario, la predicción, la fotografía y la persistencia; la vigencia, los diagnósticos y las sugerencias son la 13b2. La 16b, la 16h y el Despliegue dependen de la 13b; la 16d y la 16f, de la 13b2.

**Qué cambió el 2026-12-15.** El equipo decidió E1: llevar el modo corregido de la normalización al resto del motor es una sesión aparte, la RC1b, que va antes de la 13b. La 13a ya no espera ninguna decisión.

**Qué cambió el 2026-12-14.** Como la predicción la genera siempre la app (V-04), la 14 pasa a ser requisito del flujo completo: sin ella no hay fotografía con datos importados. La antigua Sesión 13 se dividió en cuatro. Las reglas que Ignacio confirmó van en sesiones propias (RC1 a RC6), separadas de la paridad.

## Sesiones hechas hasta el 2026-12-16

Desde esa fecha, lo que dejó cada sesión está en su ficha («Qué dejó») y la tabla ya no se amplía.

| Sesión | Módulo | Paridad |
|---|---|---|
| 0–2 | Estructura, higiene y herramienta de paridad (`tools/paridad/`) | runTestsPF 292/0, G-01…G-12 |
| 3 · Base del motor | `azar.py`, `formato.py`, `config.py` | G-01, G-03 |
| 4–5 · Catálogo | `catalogo/` | G-03 y en vivo con Node |
| 6 · Métricas | `metricas/` | G-02, G-08 |
| 7 · Fotografía | `fotografia/` | G-04, G-05, G-08 |
| 8 · Estado y resumen | `resumen/` | G-06, G-07 |
| 9 · Vigencia y recursos | `vigencia.py`, `recursos.py` | runTestsPF y Node |
| 10 · Movimientos | `movimientos/` | G-09, G-10 |
| 11 · Cambios | `cambios/` | G-11, G-12 `salasLibres` |
| 12 · Diagnósticos y exportar | `diagnosticos/`, `exportar/` | G-12 |
| 11b · Otras ediciones | `cambios/ediciones.py` | En vivo con Node (cadenas de ediciones y deshacer); revisada (2026-12-14) |
| RC1 · Normalización corregida | `catalogo/normalizacion.py`, modo `"v09"` | Regla confirmada: casos a mano; G-03 y runTestsPF sin cambios |
| RC1b · Modo corregido en todo el motor | `catalogo/modo.py` y los 39 llamados del motor | Regla confirmada: casos a mano de punta a punta; paridad sin cambios |
| 14a · Predicción: paridad y núcleo | `prediccion/` (parámetros, lectura, incompatibles, una réplica) | G-13…G-17 y en vivo con Node |
| 14b · Predicción: réplicas y salida | `prediccion/salida.py`, `textos.py`, `validar_parametros` | G-18…G-21, de punta a punta hasta la fotografía; revisada (H1 corregido) |
| 13a · Importación del XLSX | `backend/app/importacion/` y `POST /importar` | API con un XLSX inventado (`fixtures/importacion-a`); componente G en vivo con Node (`test.gs`) |
| 13b · Escenario (primera parte) | `backend/app/escenarios/` y las rutas `/escenarios` | API: G-06 y G-07 por HTTP desde un XLSX del escenario B, y reinicio con las mismas cifras; revisada (H1 a H5 resueltos) |
| 16a · Angular: esqueleto e importar | `frontend/` y el trabajo `frontend` del CI | Interfaz: `ng test` (200, 422 y 413) y de punta a punta con `fixtures/importacion-a`; revisada (H1 a H9 resueltos) |
| 16b · Semana y barra de cifras | `frontend/src/app/horario/`, `escenario/` y `comun/` | Interfaz: `ng test` (con y sin predicción, y los errores de la API) y de punta a punta con `fixtures/importacion-a`, igual al JSON de la API; revisión independiente hecha (2026-12-15) |
| RC2 · Movimientos con las reglas confirmadas | `movimientos/detalle.py`, `cambios/mover.py`, `pendientes.py` y `simulacion.py`, modo `"v07"`; `escenarios/consultas.py` | Regla confirmada: casos a mano y API sobre el escenario B; G-09 a G-11 sin cambios |
| 16c · Lista lateral y detalle | `frontend/src/app/horario/` y `escenario/` | Interfaz: `ng test` (filtros, choques, detalle y errores de la API), filtros comparados con los de la app antigua en Node y de punta a punta con `fixtures/importacion-a`, igual al JSON de la API |

El detalle de cada una (funciones, decisiones y hallazgos de las revisiones) está en su entrada de `docs/progreso/` (índice en `docs/PROGRESO.md`) y en su SPEC.

## Qué cambió con la planificación del 2026-12-17

Dos sesiones nuevas. La **13e** junta los pedidos de solo lectura que las pantallas hechas le dejaron a la API (cinco de la 16c2, cuatro de la 16c y uno de la 16h); antes estaban anotados en la 13c, que espera tres decisiones del equipo, y no dependen de ellas. La **16c4** hace que el panel, las salas del bloque y el detalle usen esos datos. El mismo día el equipo decidió las preguntas que frenaban la 13c (SPEC cambios 1, escenario-consultas 2 y movimientos-confirmados 5 y 6; la segunda quedó como ARQUITECTURA A14). La 13c se partió en dos: la **13c** con cambios, deshacer y regenerar, que ya no espera nada, y la **13c2** con guardar y exportar, que espera MOCKUP 5. Así mover una clase no depende de esa decisión. También se agregó la **13f**: la 16i dependía directo de la RC6, que es del motor, y ninguna sesión llevaba a la API el profesor por actividad ni la carga.

## Qué cambió con la planificación del 2026-12-17 (tarde)

El repositorio pasó a ser **público**: lo autorizó Ignacio cuando el CI se quedó sin minutos en privado (ARQUITECTURA A16). Se cumplió el hito 2, mover una clase (13c y 16d), y la app quedó publicada en el servidor con datos inventados (Despliegue; D5 pasó a ser A15). Dos sesiones nuevas: la **13e2**, con las cuatro consultas que pidieron la 16d y la 13e, y la **16d2**, que las muestra en el modo mover. La 16e pasa a depender de la 13e2.

## Qué cambió con la planificación del 2026-12-18

Después de la 16c4, la 16f3, la 13e2 y la RC3, que la planificación leyó de nuevo una por una. Dos sesiones nuevas. La **13g** enciende en la API las ventanas corregidas (V-23): la RC3 las dejó en el motor y le encargó a «la primera que toque `backend/app/escenarios/`» conectarlas, pero ninguna sesión lo tenía en su ficha; lleva además dos pendientes menores de la 13e2 (una prueba con más de una réplica y un paralelo mal escrito en `agregar/estimacion`). La **16e2** (agregar una clase) se separó de la 16e, que queda con las ediciones del detalle y con subir a `escenario/` lo que `CambiosService` y Diagnósticos repiten (regla 4 de A12; propuesta de la planificación, pregunta abierta al equipo). La revisión encontró y corrigió una falla que ya estaba en `main`: generar desde la pantalla Predicción no funcionaba con el servidor real (specs/interfaz-consultas-nuevas, «Revisión de planificación»). Los demás hallazgos, menores, quedaron en las fichas de la 16d2, la 16e, la 16f2 y la 13g.

## Qué cambió con la planificación del 2026-12-21

Con la 16i hecha no quedaba ninguna sesión que no esperara una decisión. Dos sesiones nuevas, cortas, con lo que estaba anotado «sin ficha» en «Qué sigue»: la **13h** (API: los pedidos que dejaron agregar una clase y profesores, más tres cosas de la segunda lectura de la 16i) y la **16j** (las pantallas los usan, y se cierra lo menor de las revisiones de la 16f2, la 16e y la 16i). MOCKUP 5, D2 y V-12 llevan ahora una propuesta de la planificación en `docs/PREGUNTAS.md`, para que el equipo solo tenga que aceptarla o cambiarla.

## Qué cambió con las decisiones del equipo del 2026-12-21

El equipo aprobó las tres propuestas de la planificación. **A17** (antes D2): la estimación no se duplica en TypeScript; la sesión Rendimiento deja de esperar y pasa a ser «Mover y verificar más rápido», en el motor. **A18** (antes MOCKUP 5): no hay «Guardar», se exporta; la 13c2 y la 16g dejan de esperar y pasan a llamarse «Exportar», con su encargo reescrito. **V-12:** el componente E (Sesión 15) se pospone; como Ignacio había dicho que E se migra (V-05, A6), queda como aviso para él en `docs/PREGUNTAS.md` y A6 no cambia mientras no lo acepte. Orden propuesto en el backend: 13c2, 13h, con Rendimiento en paralelo.

## Qué cambió con la planificación del 2026-12-22

Ignacio pidió una IA integrada que responda consultas en lenguaje natural generando un script, solo para él (HANDOFF V-25). Para que ese script corra sobre algo, el equipo propone una base histórica en SQLite y una consola de solo lectura (**A19**). Entra un carril nuevo, **Histórico**: **BD1** (la base y archivar un escenario), **BD2** (alumnos por periodo), **BD3** (la consola), **BD4** (consultas guardadas) y **BD5** (la IA). En Interfaz, la **16k** (ingreso, que la app entera necesita después de la 13d), la **16l** (pantalla Consultas) y la **16m** (la IA en esa pantalla). En Operación, **Respaldo**, que nadie tenía y frena la primera carga real. La única lista es Respaldo; la BD3 y la 16k esperan a la 13d, y la BD1, la BD2, la BD4 y la BD5 esperan una decisión (V-25, V-26, V-15, y V-25 con V-15). A2, «sin base de datos en v1», no se corrige hasta que Ignacio responda. V-15 crece: decide también el dueño de una consulta, el historial de MOCKUP 2 y el permiso de la IA.

## Qué cambió con las respuestas de Ignacio del 2026-12-22

Ignacio aceptó la base de datos (A19 reemplaza a A2), pidió cuentas de administrador y de lector que crea un administrador (A7), eligió Claude para la IA, solo para administradores (V-25), y pidió guardar el RUT para seguir al alumno (V-26). La **13d** deja de esperar al inicio de sesión institucional y la **BD1**, a V-25: las dos quedan listas. La **BD2** ya no espera a V-26, pero ahora depende también de la 13d, porque guarda RUT. La **BD5** ya no espera a V-15. Entra la **16o** (pestaña Cuentas). El mismo día entró la **16n**, el inicio y el buscador de Samuel, antes de la 16g.

## Estado del código al 2026-12-16

Este párrafo encabezaba la hoja de ruta y cada sesión lo reescribía. Ya no se mantiene: las cifras de pruebas están en la entrada de progreso de cada sesión.

Actualizado: 2026-12-16 (con las decisiones del equipo A12 y A13 y las Sesiones nuevas 16b2, 16b3 y 16c2), con las respuestas de Ignacio del 2026-12-14 (HANDOFF §13), las Sesiones 11b, RC1, RC1b, 14a, 14b, 13a, 16a, 13b, 16b, 13b2, RC2 y 16c, sus revisiones, y las decisiones del equipo del 2026-12-15 (V-02, E1, E2 y V-07). Estado del código (con la RC2 y la 16c): 1549 pruebas de `pytest` en verde y 1 que solo corre en local; 204 funciones del motor y la API con paridad; el escenario va de la planilla a la fotografía y se guarda en el servidor (`/escenarios`); la importación del XLSX está hecha (`POST /importar`) y tiene su pantalla en Angular (`/importar`), que guarda el escenario y lleva a la semana con sus cifras (`/horario`); la lista lateral y el detalle de una clase también están; la interfaz tiene 202 pruebas. Faltan mover, editar, los diagnósticos, la tabla y los parámetros.
