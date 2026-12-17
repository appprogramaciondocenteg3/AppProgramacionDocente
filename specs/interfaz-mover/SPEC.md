# SPEC · Mover una clase en la semana

## Encargo
- Funcionalidad y responsable: modo mover de la página del horario. Sofía.
- Sesión: 16d (`docs/sesiones/16d.md`). Tipo: Interfaz.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación tiene una clase que deja alumnos con choque. Quiere saber a qué bloque conviene llevarla, con qué efecto y en qué sala, aplicarlo y poder arrepentirse.
- Estado: plan aprobado en modo plan (2026-12-17). Lo marcado [PROP] lo decidió la sesión con ese plan.
- Fecha y resultado de la revisión: (pendiente; va en otro chat).

## Comportamiento actual y cambio solicitado
**App antigua [OBS]:** pinchar una clase entra al modo mover; cada bloque muestra Δ estimado o ✓ verificado, salas libres y conflictos; pinchar un destino lo verifica y deja aplicarlo (F-03, R-UI-01).

**Antes de esta sesión:** `/horario` era de solo lectura. La API ya movía, deshacía y regeneraba (13c).

**Ahora:** el modo mover del mockup V4 (`docs/mockup/index.html`), con todas las cifras de la API.

**Fuera de esta entrega:** `backend/`; asignar y las otras ediciones (16e); guardar y exportar (16g, MOCKUP 5); la excepción de la clave protegida (13d); arrastrar y soltar y rehacer (MOCKUP 6).

## Datos e interfaces

| Qué se ve | Ruta | Unidad |
|---|---|---|
| Destinos, orden, bloqueados y su motivo | `POST …/sugerencias` | Alumnos simulados: **se divide por `replicas`** (en `utils/destinos.ts`, una vez) |
| Salas libres de cada bloque | `GET …/salas-libres?bloque&columna` | — |
| Antes, después y diferencia; reubicados | `POST …/simular`, con `forma` | Ya dividido por R: no se divide |
| Aceptar la disponibilidad; mover | `POST …/cambios` | — |
| Deshacer | `POST …/deshacer` | — |
| Estado de la fotografía; regenerarla | `GET …/vigencia`, `POST …/fotografia` | — |

- **`escenario/`:** tipos nuevos; `EdicionesService` (cambios, deshacer, fotografía), aparte de las consultas como pide A12; `utils/responder.ts`.
- **`horario/`:** `MoverService` (el modo y sus consultas) y `CambiosService` (aplicar, deshacer y regenerar), provistos en la página; `components/mover/` (`barra-mover`, `panel-mover`, `destino`); `utils/destinos.ts`.
- `/simular` se llama **sin sala**: las cifras dependen del bloque, no de la sala. La sala la valida `mover`.
- Las simulaciones van **de a una**, en una cola: el servidor calcula en un solo proceso. El destino que se elige pasa adelante.

## Funciones antiguas que cubre
La interfaz de mover de `PF_App.html`: `pintarGrilla` (modo mover), `elegirDestino`, `simularDestino` (la llamada), `verificarTodos` y el botón de deshacer. Estados en `docs/INVENTARIO.md`.

## Reglas y decisiones abiertas

### Obligatorias
- R-MOV-05 y V-07: los bloqueados, al final, deshabilitados y con su motivo. El orden es el de la API.
- R-MOV-11: profesor no disponible pide aceptar. Van dos pedidos, `disponibilidad` y `mover`, con la versión que devolvió el primero; son dos pasos de deshacer.
- R-VIG-02: mover no desactualiza la fotografía. Si está desactualizada se dice el motivo y se ofrece regenerarla.
- A11: un 409 de versión no pisa nada.
- A12: ninguna cifra se calcula en el navegador.

### Propuestas de la sesión [PROP]
1. **El estimado es la diferencia («≈ -0,9»), no cuántos quedarían.** `/sugerencias` trae solo la diferencia, y sumarla a las cifras sería calcular aquí. Verificado, se ve lo que quedaría y la diferencia, como en el V4.
2. **La matrícula no se compara con la capacidad.** La API no entrega la matrícula (Est.) de cada clase hasta la 13e. Se muestra la capacidad de cada sala libre y se avisa que falta compararla.
3. **La sala se elige sola solo si la de origen está libre.** Sin Est., el orden de la API parte por la sala más chica: proponerla podría dejar la clase en una donde no cabe.
4. **«Mover solo a los afectados» se compara, no se aplica.** `mover` reparte siempre a todos. La pantalla lo dice, y aplicar exige la verificación con «repartir».
5. **La clave protegida bloquea, sin ofrecer la excepción** ni el motivo, hasta que haya ingreso (13d).
6. **«Cambios aplicados»,** no «sin guardar»: cada cambio ya quedó en el servidor (A11). No hay botón Guardar (MOCKUP 5).
7. **Un bloque sin salas libres no se puede elegir.** `/sugerencias` no lo marca; lo dice `/salas-libres`. Tampoco uno que la planilla no trae: esa ruta responde `movimiento_invalido` y se ve bloqueado con ese motivo.
8. **Un curso de servicio no se mueve desde aquí.** No tiene sugerencias, y sin ellas no se sabe si el profesor está disponible. Si se permite es la pregunta 5 de specs/escenario-consultas.
9. **Quién la dictaría** (clase sin profesor): es una hipótesis. Va en `/sugerencias` y `/simular`, nunca en `mover`, y no pide aceptar su disponibilidad.
10. **Si se pierde la respuesta al aplicar,** no se sabe si el cambio quedó: se dice eso y se ofrece cargar el horario, en vez de reintentar.

### Pedidos a la API
1. Cuántos alumnos con choque quedarían en cada destino de `/sugerencias`, ya sumado (punto 1).
2. `est` de cada clase (ya es el punto 3 de la 13e). Con él: «No cabe», y `estudiantes` en `/salas-libres` (puntos 2 y 3).
3. Los alumnos en común de un paralelo con cada otro. La app antigua y el V4 marcan esas clases en rojo al mover; hoy ninguna ruta lo da y se ven solo las clases visibles.
4. Cuántos cambian de paralelo con «repartir» (`reubicados` es `null`) y la diferencia de choques en `/simular`. En la tabla, esa diferencia queda vacía.

### Preguntas para el equipo
1. A8 pide implementar las dos formas. ¿Aplicar debe permitir «solo a los afectados»? Hoy la API no lo ofrece; haría falta una sesión de API.

## Criterios de aceptación
1. Dada una clase con predicción, cuando se pulsa «Mover esta clase», entonces cada bloque muestra su diferencia estimada dividida por R, sus salas libres o por qué está bloqueado.
2. Dado un destino, cuando se elige, entonces se verifica solo, se ve que trabaja y, al terminar, la tabla muestra las cifras de `/simular` sin dividirlas otra vez.
3. Dado un destino verificado con sala, cuando se aplica, entonces la clase queda en su bloque nuevo, las cifras son las de la respuesta y «Deshacer» la devuelve.
4. Dado un profesor no disponible, cuando no se acepta, entonces no se puede aplicar; al aceptar, van los dos pedidos en orden. Si falla el segundo, se dice que la disponibilidad sí quedó.
5. Dado que otra persona cambió el escenario, cuando se aplica, entonces se dice que el cambio no se aplicó y se ofrece cargar la versión actual.
6. Dada una fotografía desactualizada, entonces se ve el motivo y «Regenerar», y no se puede mover.
7. **Caso límite:** dada una simulación en curso, cuando se cancela el modo o se pasa a otra clase, entonces su respuesta no aparece.

## Verificación de punta a punta
Backend con `ESCENARIOS_DIR` en una carpeta temporal y `npm start`. Importar `fixtures/diagnosticos-demo/planilla.xlsx` y generar la predicción. Abrir `CCC3003-01` de Martes 3 - 4, «Mover esta clase», elegir un destino, esperar la verificación, elegir la sala y aplicar. Las cifras de arriba son las de «Después». «Deshacer» las devuelve.

## Entrega
- **Archivos:** los de «Datos e interfaces», la página del horario, `app-semana`, `app-detalle-clase` y `app-panel-diagnostico`. `backend/` no cambia.
- **Pruebas:** 330 en verde (301 antes). Las 29 nuevas, en `horario/pages/horario-page/mover.spec.ts`, usan 7 réplicas para detectar una división de más o de menos. Detectan 10 errores puestos a propósito. `npm run build` sin avisos.
- **De punta a punta** (2026-12-17), en Chrome, con el backend y `fixtures/diagnosticos-demo` e `importacion-a`: las cifras de la pantalla son las de `/simular` y, después de aplicar, las de la franja. Mover, deshacer con el botón y con Ctrl + Z, un laboratorio en dos salas, un profesor no disponible (dos pedidos y dos pasos de deshacer) y un 409 desde otra ventana. Sin desborde lateral en los tres tamaños.
- **El recorrido encontró un defecto que las pruebas no veían:** un bloque que la planilla no trae se mostraba como falla de lectura, con un botón de reintentar que no servía. Corregido y con prueba.
- **Sin comprobar:** tiempos con todos los alumnos, la planilla real, Firefox, Safari, un celular real y un lector de pantalla. La fotografía desactualizada y la respuesta perdida, solo con pruebas automáticas.

### Comparación con el V4
Capturas en `capturas/`, a 1440×900, 1366×768 y 390 px: `<ancho>-v4-destinos` y `<ancho>-v4-verificado` son del mockup; las demás, de la app (`clase`, `destinos`, `verificando`, `verificado`, `aplicado`).

| | V4 | App | Por qué |
|---|---|---|---|
| Destino sin verificar | «≈ 6 −25» | «≈ -2» | Propuesta 1 |
| Clases del bloque | En rojo, con los alumnos en común | Solo el paralelo | Pedido 3 |
| Clave protegida | Se puede elegir, con aviso | Bloqueada | Propuesta 5 |
| Sala | «Cabe: Est. 44, capacidad 45» | Capacidad y una nota | Propuesta 2 |
| Diferencia de choques | Sí | Vacía | Pedido 4 |
| Guardar | Sí | No está | Propuesta 6 |
| Con el primer destino de un laboratorio en dos salas | — | Puede salir sugerido con una sola sala libre; al verificarlo queda bloqueado | `/sugerencias` no mira las salas |

## Revisión

Hecha el 2026-12-17 en otro chat (`docs/progreso/2026-12-17-16d-revision.md`). Miró solo el cambio, la pantalla de mover del V4 (`docs/mockup/index.html`) y el criterio de cierre de la ficha.

**Corregido**
- **H1 (menor). Después de un 409 `fotografia_desactualizada` al aplicar, «Aplicar movimiento» seguía habilitado.** `…/cambios` también responde ese 409 (`contexto_vigente`) si la fotografía vence entre la verificación y la aplicación. La pantalla lo avisaba y ofrecía regenerar, pero dejaba repetir un pedido que el servidor iba a rechazar otra vez, contra el criterio 6 («no se puede mover»). Ahora `puedeAplicar` también lo mira. Prueba: «si vence justo al aplicar, no deja repetirlo y ofrece regenerar», que falla sin el arreglo.

**Comprobado, sin cambios**
- **Ninguna cifra ni bloqueo se decide en el navegador.** Las cifras salen de `/sugerencias` (divididas por `replicas` una sola vez, en `armarDestinos`) y de `/simular` (sin dividir). La fila «Choques» deja la diferencia vacía en vez de restarla. Un destino queda bloqueado por la API: `bloqueado` de `/sugerencias`, un `sin_sala_libre` o `movimiento_invalido`, o una lista vacía de `/salas-libres` (propuesta 7). Los bloques del mismo paralelo los excluye el motor (`sugerencias`, «salvo el origen y los que el paralelo ya tiene»): el navegador solo les pone el texto. El umbral de 0,05 de `efecto` es solo el color, para que «≈0» no se pinte como mejora.
- **Un 409 de versión no pisa nada ni pierde lo hecho.** `CambiosService` no cambia el escenario del panel. El modo mover queda abierto con el destino, la sala, la simulación y lo aceptado a la vista, y «Aplicar» queda deshabilitado. La franja dice «Otra persona cambió este escenario» y solo cambia de escenario cuando la persona pulsa «Cargar la versión actual». Si el 409 llega después de aceptar una disponibilidad, se dice que esa sí quedó guardada. Una respuesta perdida no se toma como falla ni deja repetir el cambio.
- **No se ofrece la excepción de la clave protegida.** No hay ni casilla de autorización ni campo de motivo. El destino protegido viene bloqueado de la API y sale como «Bloqueado» con su motivo, en la semana y en «Destinos bloqueados». `puedeAplicar` exige `tipo === 'libre'`. En el modo mover la semana no pinta la clave protegida aparte. El motivo obligatorio del V4 es solo el de esa excepción: que no aparezca es coherente con la ficha.
- **El modo mover se puede usar entero con el teclado.** Cada destino libre es un `button` con `aria-pressed` y su nombre para el lector. Al entrar, al elegir un destino y al volver a la lista, el foco pasa al título del panel. La forma de reasignar, la sala y lo que se acepta son controles nativos (radio, select y casilla). «Aplicar», «Verificar todos», «Detener» y «Cancelar» usan `aria-disabled` y no pierden el foco. Esc cancela el modo y vuelve al detalle, que recibe el foco; el Esc del detalle no se dispara. Después de aplicar, el foco pasa al mensaje «Cambio aplicado». Ctrl + Z no actúa dentro del modo ni al escribir. Los bloques bloqueados no reciben el foco, pero su motivo se lee en «Destinos bloqueados» (un `details`).
- **Verificación:** 331 pruebas en verde (330 + 1), `npm run build` sin avisos, Prettier y `tools/revisar_documentos.py`. Solo con jsdom: la revisión no abrió un navegador.

**Observaciones, sin corrección**
- O1. «Cargar la versión actual» cierra el modo mover y vuelve a la clase de la dirección (`?clase=`), no a la que se estaba moviendo, si se llegó a ella con un clic. Para repetir el cambio hay que volver a elegirla. No se pierde nada guardado. Se puede mejorar en la 16e, que también usa `CambiosService`.
- O2. «Regenerar fotografía» cierra el modo mover. Es razonable, porque las cifras estimadas ya no valen, pero obliga a volver a elegir el destino.
