# SPEC — interfaz-semana: la semana y la barra de cifras

## Encargo
- Funcionalidad y responsable: pantalla `/horario` con la semana y las cifras, y el paso desde `/importar`. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md`: **16b** · tipo interfaz.
- Tarjeta del tablero: [completar].
- Usuario, situación concreta y decisión que necesita tomar: la coordinación acaba de subir la planilla. Quiere ver la semana completa y cuántos alumnos quedan con choque, para decidir si el horario necesita cambios.
- Estado: acordada (plan aprobado el 2026-12-15). Lo marcado [PROP] es propuesta.
- Fecha y resultado de la revisión: pendiente.

## Comportamiento actual y cambio solicitado
- [OBS] `pintarCifras` (PF_App.html:1032) muestra alumnos con choque y su %, choques, ventanas por alumno, desbalance y alumnos, con la mejora local (R-UI-03).
- [OBS] `pintarGrilla` (PF_App.html:1446) dibuja 7 bloques por 5 días. Cada clase lleva el paralelo, tres letras de la actividad, la sala y el color de su asignatura (R-UI-01 modo normal, R-UI-04). En un bloque, las clases van ordenadas por paralelo.
- **Se conserva:** esas cifras, su formato, el orden, las horas, los colores y las abreviaturas.
- **Cambia:**
  - Los datos salen de un escenario guardado (`/horario?escenario=<id>`), no de la planilla abierta.
  - `/importar` sube a `POST /escenarios/importar` y ofrece «Ver la semana».
  - Sin predicción, la app antigua generaba la fotografía al abrir. Aquí la semana se ve igual y las cifras piden generarla.
  - En celular se ve un día a la vez [PROP].
- **Fuera de esta entrega:** lista lateral, filtros y detalle (16c); mover (16d); diferencias contra la fotografía inicial (solo existen con cambios pendientes: 13c y 16d); parámetros de la predicción (16h).

## Datos e interfaces
Produce: `backend/app/escenarios/` (specs/escenario). Consume: `frontend/src/app/escenario/` y `frontend/src/app/horario/`.

| Ruta | Para qué |
|---|---|
| `POST /escenarios/importar` | Subir la planilla. 201 con `escenarioId`, `informe` y `resumen`; 422 y 413 como antes |
| `GET /escenarios/{id}` | La semana y las cifras |
| `POST /escenarios/{id}/prediccion` con `{version}` | Generar la predicción con los parámetros guardados o por defecto |

| En la pantalla | Campo |
|---|---|
| Clases | `catalogo.entradas`: `paralelo`, `bloque` (día = ⌊bloque / 7⌋), `actividad`, `columna`, `replica` |
| Sala de una clase | La de `salas` con `columna = entrada.columna + 1`; si no hay, `entrada.sala` |
| Asignatura de un paralelo (para el color) | `catalogo.cursoParalelos` |
| Cifras | `fotografia.resumen`, **ya dividido por R** |
| Réplicas y mejora local | `fotografia.replicas`, `fotografia.busquedaLocal` |
| Avisos | `avisos`, con el mismo componente del informe |
| Celdas que no están en la semana | `catalogo.excluidas` |

**Errores.** Si la API manda `mensaje`, se muestra ese texto.

| Respuesta | Qué ve la persona |
|---|---|
| 404 | El mensaje y el paso a importar |
| 409 `version_desactualizada` | El mensaje y «Cargar de nuevo» |
| 409 `escenario_ocupado`, 422, 500, 503 | El mensaje; la semana sigue y se puede reintentar |
| Sin conexión, 5xx sin `mensaje` o respuesta con otra forma | Un mensaje propio que dice qué hacer |

### Pedidos a la 13b2 (no se cambió el backend)
1. **Número real del paralelo.** `fotografia.resumen.peores[].paralelos[].numero` da «0» para `IER010-100` y «6» para `FIN100-14-06`. El equipo decidió mostrar el número real (SPEC resumen 1). El motor conserva el suyo por paridad, así que se corrige en la API. La semana no usa ese campo.
2. **Datos de las asignaturas:** nombre, semestre, carreras y tipo. El escenario los tiene y `GET` no los entrega. **Los necesita la 16c** para sus filtros; aquí falta el nombre al pasar sobre una clase.
3. **Sala real de cada réplica,** para anotarla junto a ella como la app antigua («IBC 2-C (+2-B)»).
4. **Bloques protegidos** y **qué clases piden A3,** para marcarlos en la semana.
5. **Choques por bloque:** los de las clases visibles y los de malla (`chocanEntre`, `choquesDeMalla`). Dependen de los filtros de la 16c.

## Funciones antiguas que cubre

| Función | Origen | Destino | Estado al cerrar |
|---|---|---|---|
| `fmt`, `signo` | PF_App.html:226 | `comun/cifra.pipe.ts` | portada (UI) |
| `tono` | PF_App.html:231 | `comun/tono.ts` | portada (UI) |
| `arrancar` | PF_App.html:240 | `escenario.service.ts` y `horario.ts` | portada (UI) |
| `pintarCifras` | PF_App.html:1032 | `horario/barra-cifras` | portada en parte: faltan las diferencias y los botones |
| `pintarGrilla` | PF_App.html:1446 | `horario/semana` | portada en parte: modo normal, sin marcas, filtros ni clics |
| `cargar` | PF_App.html:343 | `horario.ts` | portada en parte: faltan el primer semestre marcado y los cambios desde la última vez |

## Reglas y decisiones abiertas
Obligatorias:
- Sin cálculo en el navegador: las cifras se muestran como llegan, solo con formato. No se dividen por R ni se recalculan.
- Números en `es-CL`, sin `toFixed`. R-MET-07: un decimal y «≈0» si redondea a 0 sin serlo.
- Los textos del archivo importado, solo con interpolación.
- **Número del paralelo [EQUIPO, 2026-12-15]:** se ve el real. La semana muestra el id completo que entrega la API (`IER010-100`); no se recorta ni se interpreta.

Propuestas [PROP]:
- El id del escenario va en la dirección. No se guarda en el navegador.
- Se ven todas las clases: los filtros son de la 16c.
- Una réplica se ve como una clase más, con la etiqueta «réplica» (pedido 3).
- Las celdas excluidas (fuera de las listas del semestre, y las reservas hasta la RC4) van en una lista plegada bajo la semana, para que no desaparezcan sin decirlo.

Preguntas nuevas: ninguna para Ignacio.

## Criterios de aceptación
1. Dado `fixtures/importacion-a/planilla.xlsx` importado, cuando se elige «Ver la semana», entonces se ven sus 16 entradas en su día y bloque, e `IER010-100` completo en Lunes 3 - 4, LAB 1.
2. Dado ese escenario sin predicción, cuando se abre `/horario`, entonces la semana está completa y la barra ofrece «Generar predicción».
3. Dado ese escenario, cuando se genera la predicción, entonces las cifras son las de `GET /escenarios/{id}`: 1 alumno con choque (33,3%), 1 choque, 4,7 ventanas por alumno, 0,3 de desbalance y 3 alumnos, con 20 réplicas.
4. Dado un escenario que otra persona cambió, cuando se genera la predicción, entonces se ve el mensaje de la API y «Cargar de nuevo».
5. Dado un error al generar, entonces la semana sigue en pantalla y se puede reintentar.
6. **Caso límite:** dada una sala llamada `<img src=x onerror=…>`, cuando se muestra, entonces se lee ese texto y no se crea ninguna imagen.
7. Dado un ancho de 375 px, entonces se ve un día a la vez, se puede cambiar de día y la página no se desplaza hacia el lado.

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` en una carpeta fuera del repositorio, levantar el backend (`backend/CLAUDE.md`) y `npm start` en `frontend/`.
2. En `http://localhost:4200`, importar `fixtures/importacion-a/planilla.xlsx` y elegir «Ver la semana».
3. Generar la predicción y comparar las cifras con `GET /api/escenarios/<id>`.
4. Repetir en 375 px de ancho.

## Entrega
- **Código:** `frontend/src/app/horario/` (pantalla, `semana`, `barra-cifras`), `escenario/` (contrato, servicio y errores) y `comun/` (`tono`, `cifra`). De `informe-vista` salió `lista-avisos`, que usan las dos pantallas. `backend/`, `legacy/` y `tools/` no cambian.
- **Pruebas:** 74 (54 nuevas), con respuestas simuladas: con y sin predicción, generar, doble envío, 404, 409 (los dos), 422, 500, 502, 503, 504, sin conexión, respuestas con otra forma y texto con HTML. `tono`, `fmt` y `signo` se comparan con valores obtenidos del código antiguo con Node. Si la pantalla divide una cifra por R, fallan 2.
- **De punta a punta (2026-12-15, backend real):** criterios 1, 2, 3, 4 y 7 comprobados en el navegador; el 5 y el 6, en las pruebas. Las 16 entradas y las cifras se compararon por programa con `GET /escenarios/{id}`.
- **Capturas** (datos inventados): [escritorio sin predicción](capturas/escritorio-1280-sin-prediccion.jpg), [escritorio con predicción](capturas/escritorio-1280-con-prediccion.jpg), [celular sin predicción](capturas/celular-375-sin-prediccion.jpg), [celular con predicción](capturas/celular-375-con-prediccion.jpg).
- **Sin comprobar:** la planilla real (muchas más clases por bloque), Node 22 y el CI.
- **Revisó:** pendiente.
