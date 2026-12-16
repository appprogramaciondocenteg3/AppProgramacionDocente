# Panel de diagnóstico y salas del bloque

## Encargo
- Funcionalidad y responsable: lo que muestra el panel derecho de `/horario` sin una clase elegida. Sofía, con Claude.
- Sesión: 16c2 (`docs/sesiones/16c2.md`). Tipo: interfaz.
- Usuario, situación y decisión: la coordinación tiene la semana cargada y todavía no sabe qué mirar. El panel le dice dónde están los problemas de **todo** el escenario, aunque los filtros los oculten, y qué salas tiene un bloque, para decidir qué clase revisar.
- Estado: plan aprobado (2026-12-16). Lo marcado [PROP] es propuesta. Un ajuste posterior al plan: «Pedidos a la API», 1.

## Comportamiento actual y cambio solicitado
- [OBS] `pintarDetalleResumen` (PF_App.html:2584) muestra, sin nada elegido, los diagnósticos, las horas distintas a MALLAS y «Choques más conflictivos» (`choquesTop`, hasta 10 pares).
- [OBS] `pintarDetalleBloque` (PF_App.html:2679): al elegir un bloque, sus salas libres y ocupadas (R-UI-01, modo Normal).
- Hoy, en la web, el panel dice «Elige una clase de la semana para ver su detalle».
- **Cambia:** sigue el V4 (ARQUITECTURA A13): diagnóstico, «Otros controles» plegados y salas del bloque.
- **Fuera:** la pantalla Diagnósticos (malla, A3, salas propias, combinaciones, profesor con dos clases: 16f), «Asignar» (16e), la lista de cambios sin guardar (16d y 16g) y cualquier cambio a una clase. `backend/` no cambia.

## Datos e interfaces
Solo `frontend/`. Produce `backend/app/escenarios/` (specs/escenario y specs/escenario-consultas).

| Lo que se ve | De dónde sale | Unidad |
|---|---|---|
| Choques entre clases, por par | `fotografia.resumen.choquesTop` de `GET /escenarios/{id}`: hasta 10 pares | **Ya dividido por R** |
| Todos los bloques con choque | `POST …/choques` sin `clases`: `alumnosConChoque` por bloque | Alumnos simulados: **se divide por `replicas`** |
| Sala con sobrecupo | `distribucion.sobrecupo` de `GET …/diagnosticos` | Matrícula de la planilla (Est.): **no se divide** |
| Profesor no disponible | `profesores[].noDisp` de `GET …/diagnosticos` | Clases |
| Clases en clave protegida | `catalogo.entradas` en `bloquesProtegidos`, sin réplicas | Clases |
| Horas que faltan | `horas` con `faltan > 0`, sin las impares (ahí el total calza), y su `texto` | Horas |
| Salas del bloque | `salas`, `catalogo`, `GET …/salas-libres?bloque=` y `fuera.reservas` | — |

Ejemplo (`fixtures/importacion-a`, R = 20): `choquesTop` trae `CCC3003-01` con `EEE5005-01`, `alumnos: 1.0`, y `POST …/choques`, `{bloque: 8, alumnosConChoque: 20}`. Las dos cifras se ven como «1».

| Pieza | Archivo |
|---|---|
| Qué se pide y cuándo; el bloque elegido | `horario/services/panel.service.ts`, provisto en `HorarioPage` |
| Diagnóstico | `horario/components/panel-diagnostico/` |
| Salas del bloque | `horario/components/salas-bloque/` y `horario/utils/salas-bloque.ts` |
| Botón «Salas» de cada bloque | `horario/components/boton-salas/` |

### Pedidos a la API
No se cambió `backend/` ni se armó nada de esto en el navegador.

1. **Todos los choques por par.** `choquesTop` trae 10 pares y omite los de dos cursos de servicio; no dice si hay más. Pedido: la lista completa, `[{a, b, alumnos, bloques: [{idBloque, alumnos}]}]`, por ejemplo en `POST …/choques` sin `clases`. Mientras tanto se ven esos 10 y, aparte, todos los bloques con choque. *(El plan aprobado decía que la API no entregaba ningún par: era un error, `choquesTop` ya los trae.)*
2. **Qué clases tienen sobrecupo.** Hoy solo el total, `{clases, alumnos}`. Pedido: `[{paralelo, bloque, fila, columna, est, capacidad, faltan}]`. Mientras tanto se ve el total, sin salto.
3. **`est` de cada clase** en `catalogo.entradas`. El V4 lo muestra en las salas del bloque y en la ficha. Se omite.
4. **Qué salas son réplica.** Una réplica vacía no sale en `salas-libres` ni tiene clase, igual que una celda con un texto que el catálogo no lee. Pedido: `salas[].replicaDe`. Mientras tanto dice «No disponible» y explica las dos causas.
5. **Si hay datos para cada control.** Sin columnas de disponibilidad o sin horas en MALLAS, la lista llega vacía, igual que si todo estuviera bien. Pedido: un indicador por control. Mientras tanto, una nota dice que un 0 puede ser falta de datos.

## Funciones antiguas que cubre
`pintarDetalleBloque` y, en parte, `pintarDetalleResumen`, `primerBloque` y `htmlConflictosProfesores`.

## Reglas y decisiones abiertas
**Obligatorias:** sin cálculo en el navegador (A12); textos importados, solo con interpolación; todo se alcanza con el teclado; los controles que no dependen de los alumnos funcionan sin predicción; con la predicción vencida no se muestran choques.

**Propuestas [PROP]:**
- **Un par choca en varios bloques:** es una sola fila, con sus bloques; el salto va al primero, como `pintarDetalleResumen`. La cifra del par es la mayor de sus bloques (specs/resumen).
- **Bajo 1280 px,** donde el panel no está a la vista, un botón «Diagnóstico» junto a «Elegir qué se ve» lo abre en la misma hoja de abajo que usa el detalle. Elegir una clase o un bloque lo reemplaza.
- **Se pide solo si se va a ver:** con el panel plegado, la semana ampliada o la hoja cerrada no sale ningún pedido.
- **Una clase manda sobre «Libre».** Con un bloque en dos filas, `salas-libres` mira solo la primera (specs/escenario-consultas, pregunta 2): en `fixtures/importacion-a`, Martes 3 - 4, da por libre «Sala grande», que tiene a `EEE5005-01`. Aquí se ve la clase. Con una reserva pasa lo mismo: si hay clase y reserva, se ven las dos.
- **«Salas»** aparece en el bloque con el puntero o el foco, como en el V4; en pantalla táctil y en celular, siempre.
- **Diferencias con el V4:** no se repite el botón «Generar predicción», que está en la franja; no está la frase que remite a la pantalla Diagnósticos, que todavía no existe; tampoco «Cambios sin guardar» (16d y 16g). Un control en 0 va en gris, sin el ✓ verde: puede ser un dato que falta (pedido 5). En celular, el V4 lo pone al final de la página; aquí es la hoja de abajo.

Preguntas nuevas: ninguna para Ignacio. Para el equipo, los cinco pedidos.

## Criterios de aceptación
1. Dado `fixtures/importacion-a` con predicción, cuando no hay clase elegida, entonces el panel dice Martes 3 - 4, `CCC3003-01` × `EEE5005-01`, 1 alumno; cuando se pulsa, se abre el detalle de `CCC3003-01` en ese bloque y queda a la vista aunque su semestre no estuviera marcado.
2. Dado ese escenario sin predicción, entonces dice que falta, y los otros controles funcionan.
3. Dada una predicción vencida, entonces no se muestra ningún choque y se dice por qué.
4. Dadas 7 réplicas y 21 alumnos simulados en un bloque, entonces se ve 3; un sobrecupo de 21 se ve 21.
5. Dado Martes 3 - 4, cuando se eligen sus salas, entonces `CCC3003-01` está en IBC 2-C y `EEE5005-01` en Sala grande, que no sale libre; en Martes 5 - 6, LAB 1 sale reservada.
6. **Caso límite:** si la API falla, se ve su mensaje y «Reintentar»; si responde con otra versión, «Cargar de nuevo», y la respuesta no se muestra.
7. Dado el teclado, cuando se cierran las salas con Esc o con el botón, entonces el foco vuelve al botón «Salas» de ese bloque.
8. Dado un ancho menor que 1280 px, cuando se pulsa «Diagnóstico», entonces se abre abajo; antes no se pidió nada.
9. Dado un semestre elegido, entonces los siete bloques siguen cabiendo a 1440×900 y 1366×768, y no hay desborde lateral entre 360 y 1440 px.

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` fuera del repositorio, levantar el backend y `npm start`. Importar `fixtures/importacion-a/planilla.xlsx` y elegir «Ver la semana».
2. Mirar el panel sin predicción, generarla y mirarlo otra vez; comparar con el JSON de la API.
3. Abrir las salas de Martes 3 - 4 y de Martes 5 - 6. Repetir a 1366×768 y a 390 px, y con el teclado.

## Entrega
Hecha el 2026-12-16. Solo cambian `frontend/` y documentos.

- **Qué hace:** lo de «Datos e interfaces», con las propuestas [PROP] de arriba. Los pares, los bloques, los controles y las salas llevan a su clase o a su bloque.
- **Pruebas:** 278 en verde (256 antes; una cambió y otra se reemplazó, porque el texto «Elige una clase…» ya no existe). Las nuevas están en `pages/horario-page/panel-derecho.spec.ts` y detectan 12 errores puestos a propósito. `npm run build` sin avisos, Prettier y control de `innerHTML`.
- **En el navegador** (Chrome sin ventana, backend real y `fixtures/importacion-a`), con y sin predicción: las cifras son las del JSON de la API. Los siete bloques caben con un semestre a 1440×900 y 1366×768. Sin desborde lateral en diez anchos entre 360 y 1440 px, con puntero y táctil. Contraste mínimo de 5,03. Esc y el foco, solo con teclado. Sin errores de consola.
- **Capturas** en `capturas/`, la app a la izquierda y el V4 a la derecha: `<ancho>-diagnostico`, `-controles`, `-salas` y `-sin-prediccion` a 1440, 1366 y 390 px. El V4 tiene sus propios datos inventados: se compara el diseño, no las cifras.
- **Solo con pruebas automáticas, no en el navegador:** predicción vencida, fallas de la API, otra versión, sobrecupo, profesor no disponible y clases en clave protegida con casos (el fixture da 0), y el par que choca en varios bloques.
- **Pantalla táctil** (emulada): «Salas» se ve siempre. Desde 701 px ocupa su propia línea en el bloque, y con un semestre los siete bloques igual caben a 1366×768.
- **Sin comprobar:** Firefox, Safari, un celular real, un lector de pantalla real y la planilla real.

## Revisión
Independiente, 2026-12-16, en otro chat. Cumple el cierre de la ficha.

- **Cálculo en el navegador (A12): no hay.** Los pares y su orden vienen de `choquesTop`; los alumnos por bloque, de `POST …/choques`, y aquí solo se dividen por `replicas`; el sobrecupo, el profesor no disponible, las horas y las salas libres, de la API. En el navegador solo se filtra, se ordena y se cuentan filas de listas de la API: «Clases en clave protegida» es el catálogo filtrado por `bloquesProtegidos`, y «sin capacidad», las salas sin ese dato. El ancho de la barra de cada par es dibujo, no una cifra.
- **R1, corregido.** Con las salas de un bloque a la vista, volver a abrir el panel con «Panel» o salir de «Ampliar» llevaba el foco al título de las salas. Ahora lo mueve la página solo al elegir un bloque.
- **R2, corregido.** `choquesTop` omite los pares de dos cursos de servicio (pedido 1) y el panel no lo decía: con solo esos choques, la lista de pares quedaba vacía sin explicación. Ahora lo dice, ahí y en «Todos los bloques con choque».
- **R3, sin cambios.** Esc cierra a la vez la ficha rápida de una clase y las salas del bloque, como ya pasaba con el detalle.
- **Comprobado:** 280 pruebas (278 antes), que detectan 9 de 9 errores puestos a propósito; `npm run build`, Prettier y control de `innerHTML`. En el navegador, con el backend, `fixtures/importacion-a` y una variante con sobrecupo, profesor no disponible y una clase en clave protegida (casos que el fixture no trae): las cifras son las del JSON de la API, con y sin predicción. También el aviso de otra versión, el salto, las salas, la hoja a 390 px y R1. Las capturas se compararon con las del V4: las diferencias son las de «Propuestas».
- **Sin comprobar:** en el navegador, la predicción vencida, las fallas de la API y el texto de R2 con solo cursos de servicio (con pruebas automáticas, sí).
