# Pantalla Diagnósticos

## Encargo
- Funcionalidad y responsable: la pantalla `/diagnosticos`, con todos los diagnósticos del escenario y dos consultas. <tu nombre>, con Claude.
- Sesión: 16f (`docs/sesiones/16f.md`). Tipo: interfaz.
- Usuario, situación y decisión: la coordinación quiere saber qué revisar en **todo** el horario antes de mover clases: asignaturas del mismo semestre que coinciden, profesores con dos clases a la vez, la A3 pedida dos veces, cursos en PISCIS que caben en una sala propia, sobrecupo, celdas que no entran en la simulación, horas que no calzan con MALLAS; y responder dos preguntas: «¿se pueden tomar juntas estas asignaturas?» y «¿por qué los alumnos se reparten así entre los paralelos?».
- Estado: plan aprobado (2026-12-17). Lo marcado [PROP] es propuesta de esta sesión.

## Comportamiento actual y cambio solicitado
- [OBS] La app antigua muestra los diagnósticos en el panel derecho, sin nada elegido, uno tras otro: `pintarDetalleResumen` (PF_App.html:2584) llama a `htmlCombinaciones`, `htmlChoquesDeMalla`, `htmlConflictosProfesores`, `htmlSalaA3`, `htmlSalasPropias`, `htmlDistribucion` y `htmlFueraDePlanilla`. Las combinaciones son las de las asignaturas marcadas en la lista lateral.
- [OBS] La web tenía una parte en el panel de `/horario` (16c2) y la lista plegada de celdas excluidas bajo la semana (16c, «hasta la 16f»).
- **El V4 no dibuja esta pantalla:** su botón «Diagnósticos» está desactivado («Pantalla pendiente de diseño») y `docs/mockup/README.md` dice que se diseña en la 16f. [PROP] Se diseña con el lenguaje del V4 (tarjetas, etiquetas -t/-f, listas con cifra como «Otros controles» de su panel «Diagnóstico») y con los textos y el orden de la app antigua.
- **Cambia:** pantalla propia, `/diagnosticos?escenario=<id>`, con enlace en la cabecera tras «Horario». En `/horario`, el panel remite a ella con la frase del V4, y la lista de celdas excluidas pasa a ser una línea con su cifra y el enlace (el detalle está en «Fuera de la planilla»).
- **Fuera:** ver «Lo que queda para otras sesiones». `backend/` no cambia.

## Datos e interfaces
Solo `frontend/` y una planilla inventada en `fixtures/diagnosticos-demo/`. Produce `backend/app/escenarios/` (specs/escenario-consultas).

| Sección | De dónde sale | Unidad |
|---|---|---|
| Asignaturas del mismo semestre que coinciden | `malla` de `GET …/diagnosticos` (con `carreras` si se filtra); quién tiene un solo paralelo, de `catalogo.cursoParalelos` | Pares; `combinaciones`, combinaciones |
| ¿Qué pasa con los alumnos? (por par) | `GET …/diagnosticos/malla?a=&b=`: `texto` y `resaltados` | **Ya dividido por R** |
| Profesores con conflicto de horario | `profesores` (`dobles` y `noDisp`) | Clases |
| Sala A3 | `a3` | Clases |
| Cursos en PISCIS que caben en una sala propia | `salasPropias` | Est. de la planilla |
| Distribución por capacidad | `distribucion` (`sobrecupo` y `sugerencias`) | **Est. de la planilla: no se divide** |
| Fuera de la planilla y reservas de sala | `fuera.grupos` (por `tipo`) y `fuera.reservas`; el nombre de la asignatura, de `asignaturas` | Celdas |
| Horas distintas a MALLAS | `horas` y `paralelosSinClases` | Horas |
| Lista de asignaturas del semestre | `filtro` (sin las reservas en `fuera`) y `avisosForma` | `sinParalelo[].pedidos`: **alumnos simulados, ÷ R** |
| ¿Se pueden tomar juntas? | `GET …/diagnosticos/combinaciones?asignaturas=…` | Combinaciones: nada se divide |
| Reparto entre paralelos | `GET …/diagnosticos/reparto?asignatura=` | **Alumnos simulados, ÷ R** (salvo ventanas y frases) |

Ejemplo (`fixtures/diagnosticos-demo`, R = 20): `/reparto?asignatura=AAA1001` trae `total: 72` y dos filas de `alumnos: 36`: se ven 3,6 y 1,8.

| Pieza | Archivo |
|---|---|
| Página: lee el escenario y los diagnósticos, hace las tres consultas | `diagnosticos/pages/diagnosticos-page/` |
| Secciones | `diagnosticos/components/` (`choques-malla`, `profesores`, `salas` para A3, salas propias y distribución, `fuera`, `horas` para horas y lista, `combinaciones`, `reparto`), con `seccion.css` común |
| Un paralelo que abre su clase en el horario | `diagnosticos/components/enlace-clase/` → `/horario?escenario=…&clase=…&bloque=…` |
| Funciones puras (orden de `fuera`, trozos destacados, división del reparto) | `diagnosticos/utils/diagnosticos.ts` |
| Tipos y pedidos | `escenario/interfaces/escenario.ts` (`Diagnosticos` completo, `Combinaciones`, `ChoqueMallaAlumnos`, `RepartoAsignatura`) y `EscenarioService` (`diagnosticos(id, carreras)`, `combinaciones`, `mallaAlumnos`, `reparto`) |
| Enlace profundo del horario | `HorarioPage`: inputs `clase` y `bloque` (HANDOFF §9.3); al abrir el escenario llama a `irA` |
| Días y bloques, compartidos | `horario/utils/bloques.ts` pasó a `shared/utils/bloques.ts` (segundo uso, A12) |

### Pedidos a la API
No se cambió `backend/` ni se armó nada de esto en el navegador.

1. **Asignaturas sin carrera en común en `/combinaciones`.** La app antigua avisaba «Son de carreras distintas: ningún alumno toma todas estas a la vez» cruzando las carreras en el navegador. Pedido: un campo, por ejemplo `sinCarreraComun: true`. Mientras tanto no se avisa.
2. **Editar desde aquí** (aplicar una sala propia o una distribución, marcar y borrar en lote lo que está fuera de la planilla y las reservas, «¿otro tipo?» de un profesor): necesitan las rutas de edición de la 13c. Mientras tanto las listas se ven sin botones.
3. **Qué clases tienen sobrecupo:** es el pedido 2 de la 16c2. Mientras tanto se ve el total.
4. **Si hay datos para cada control:** es el pedido 5 de la 16c2. Mientras tanto, la frase de cada sección en 0 dice que un dato que falta (disponibilidad, horas de MALLAS) también da 0.

## Funciones antiguas que cubre
`htmlChoquesDeMalla`, `htmlConflictosProfesores`, `htmlSalaA3`, `htmlSalasPropias`, `htmlDistribucion` y `htmlFueraDePlanilla` (solo la lista), y `htmlCombinaciones` sin el aviso de carreras ni «Ver». Filas en `docs/INVENTARIO.md` como «probada (UI)».

## Reglas y decisiones abiertas
**Obligatorias:** sin cálculo en el navegador (A12): se filtra, se ordena para mostrar, se cuentan filas de listas de la API y se divide por R en un solo lugar (`repartoEnAlumnos` y `pedidosEnAlumnos`); textos importados, solo con interpolación (las partes destacadas de `/malla` se arman con `<b>`, nunca con HTML de la API); todo con teclado; lo que no depende de los alumnos funciona sin predicción; una respuesta de otra `version` no se muestra y se ofrece «Cargar de nuevo».

**Propuestas [PROP]:**
- **Orden:** primero los controles (malla, profesores, A3, salas propias, sobrecupo, fuera, horas, lista), después las dos consultas. La app antigua ponía las combinaciones arriba porque dependían de lo marcado en la lista; aquí se eligen en su sección.
- **Índice** a la izquierda desde 1280 px, fijo al bajar; debajo de 1280 px va arriba, en columnas. Cada entrada tiene la cifra de su sección: roja si hay un problema que impide algo (sin alternativa, dos clases a la vez, A3 repetida, sobrecupo), ocre si hay que revisar, verde si es una sugerencia y gris en 0.
- **Un paralelo nombrado es un enlace** al horario con `clase` y `bloque`; si en ese bloque ya no está, se abre su primera clase. Los paralelos que no tienen clase (sin horario, fuera de la planilla) van sin enlace.
- **Combinaciones:** la lista ofrece solo las asignaturas con paralelos; «Revisar» pide dos o más. Mientras busca: texto, barra sin fin y «Cancelar», que corta el pedido.
- **Reparto:** se elige entre las asignaturas con más de un paralelo. Cada frase de `pfDiagnosticoReparto_` nombra al paralelo como «-1» [OBS: así lo escribe la app antigua, pensado para la ficha de la clase]; aquí va precedida por el paralelo completo.
- **«Con alternativa»** va plegada, como en la app antigua; las sin alternativa, abiertas.
- **Reservas** en su propia lista, aparte de lo que está fuera de la planilla (V-21), y sin repetirse en la lista del semestre.

Preguntas nuevas: ninguna para Ignacio. Para el equipo, los pedidos 1 y 2 (los 3 y 4 ya están en la 16c2).

### Lo que queda para otras sesiones
La ficha lista, desde la 16c, cosas que viven en la página del horario y no en esta pantalla: el modo Combinación («Ver» una combinación en la semana), Génesis libres y «Alumnos con clase» en la semana, la A3 repetida marcada en la semana y los choques de malla de la clase en su detalle (con `GET …/diagnosticos/malla`). No se hicieron: tocan la semana y el detalle, que también tocan la 16d y la 16c4.

## Criterios de aceptación
1. Dado `fixtures/diagnosticos-demo` con predicción, cuando se abre Diagnósticos, entonces el índice dice Choques de malla 2 (rojo), Profesores 3, Sala A3 3, Salas propias 1, Sobrecupo 1, Fuera de la planilla 3, Horas 11 y Lista del semestre 2; `CCC3003-01` y `LLL3303-01` salen sin alternativa porque `CCC3003` tiene un solo paralelo.
2. Dado ese par, cuando se pide «¿Qué pasa con los alumnos?», entonces se ve la frase de la API con «2 quedan en estos dos paralelos, con choque.» en rojo.
3. Dado el mismo escenario sin predicción, entonces dice que falta y no ofrece lo que la necesita; el resto funciona.
4. Dadas 4 réplicas, un reparto de 30 alumnos simulados se ve 7,5; un sobrecupo de 21 puestos se ve 21.
5. Dado CCC3003 y LLL3303, cuando se revisan juntas, entonces mientras busca se ve que trabaja y se puede cancelar; después: «No. Ninguna de las 1 combinaciones queda sin choques; lo mínimo es 1 choque.»
6. Dado un paralelo de la sección A3, cuando se pulsa, entonces el horario abre esa clase en ese bloque y queda a la vista aunque su semestre no estuviera marcado.
7. **Caso límite:** si la API falla, se ve su mensaje y «Reintentar»; si responde con otra versión, «Cargar de nuevo», y la respuesta no se muestra. Un texto importado con HTML se ve como texto.
8. Dados 1440×900, 1366×768 y 390 px, no hay desborde lateral.

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` fuera del repositorio, levantar el backend y `npm start`. Generar la planilla (`fixtures/diagnosticos-demo/generar.py`) e importarla; abrir «Diagnósticos».
2. Comparar cada sección con el JSON de `GET …/diagnosticos`; generar la predicción y pedir los alumnos de un choque de malla, una combinación y un reparto.
3. Pulsar un paralelo y ver que el horario abre su clase. Repetir a 1366×768 y a 390 px, y con el teclado.

## Entrega
Hecha el 2026-12-17. Cambian `frontend/`, `fixtures/diagnosticos-demo/` y documentos.

- **Qué hace:** lo de «Datos e interfaces», con las propuestas [PROP] de arriba.
- **Pruebas:** 299 en verde (280 antes): 13 de la página (`diagnosticos-page.spec.ts`), 4 de las funciones puras y 2 del enlace profundo del horario. Tres pruebas del horario y una de la cabecera cambiaron a propósito: la lista de celdas excluidas ya no está bajo la semana y la cabecera tiene un enlace más. Las de la 16c2 usan ahora una respuesta completa de `…/diagnosticos`, porque el servicio valida todas sus secciones. Las nuevas detectan 4 de 4 errores puestos a propósito (sin dividir el reparto, reservas repetidas, otra versión aceptada, «Cancelar» que no corta). `npm run build` sin avisos, Prettier y control de `innerHTML`.
- **En el navegador** (Chromium sin ventana, backend real y `fixtures/diagnosticos-demo`), con y sin predicción: las cifras son las del JSON de la API; alumnos de un choque de malla, combinaciones, reparto, filtro por carrera y salto al horario (abre `LLL3303-01` en Miércoles 7 - 8). Sin desborde lateral a 1440, 1366 y 390 px. Sin errores de consola.
- **Capturas** en `capturas/`, la app a la izquierda y el V4 a la derecha: `<ancho>-diagnosticos`, `-consultas` y `-sin-prediccion` a 1440×900, 1366×768 y 390 px. Como el V4 no tiene esta pantalla, a la derecha va su panel «Diagnóstico» del horario, que es el diseño del que parte. Se compara el diseño, no las cifras: el V4 tiene sus propios datos inventados.
- **Solo con pruebas automáticas, no en el navegador:** fallas de la API, otra versión, cancelar una búsqueda larga (la demo responde en milisegundos) y los textos con HTML.
- **Sin comprobar:** el manual App_de_horarios.pdf (fuera del repositorio), Firefox, Safari, un celular real, un lector de pantalla real y la planilla real.
