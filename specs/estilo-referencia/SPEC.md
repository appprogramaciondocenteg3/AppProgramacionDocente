# Estilo de referencia: la app con el diseño del mockup V4

## Encargo
- Funcionalidad y responsable: llevar `/importar` y `/horario` al diseño del V4. Samuel Astudillo, con Claude.
- Sesión: 16b3 (`docs/sesiones/16b3.md`). Tipo: interfaz.
- Usuario y situación: quien programa el semestre abre la app y la ve como el diseño que eligió el equipo, con la semana entera a la vista. No hay ninguna decisión nueva que pueda tomar: la app hace lo mismo.
- Estado: plan aprobado por el equipo (2026-12-16). No necesita a Ignacio: no cambia ninguna regla.

## Comportamiento actual y cambio solicitado
- **Se conserva:** rutas, datos, textos, orden de lectura, foco, teclado, lector de pantalla y las 202 pruebas, sin tocar ninguna.
- **Cambia:** colores, letra, medidas y disposición, según `docs/mockup/index.html` (decisión del equipo, ARQUITECTURA A13). Se agrega la navegación de la cabecera, que pide la ficha.
- **Fuera:** todo lo que el V4 muestra y la app no hace. La lista, con la sesión que lo trae, está en la ficha.

## Datos e interfaces
Solo `frontend/`. No cambia la API ni hay cifras nuevas.

| Pieza del V4 | Archivo |
|---|---|
| `:root`, letra, botones | `src/styles.css` |
| Cabecera con marca y navegación | `app.html`, `app.css`, `app.ts` |
| «Importar»: tarjeta, zona de carga | `importar/pages/importar-page/` |
| «Importar»: cifras del informe y tablas | `importar/components/informe-vista/` |
| Etiquetas de los avisos | `shared/components/lista-avisos/` |
| Franja de cifras, columnas y sus paneles | `horario/pages/horario-page/`, `horario/components/barra-cifras/` |
| Semana: clases, marcas, reparto del alto | `horario/components/semana/` |
| Columna «Filtros» | `horario/components/lista-lateral/` |
| Ficha de la clase | `horario/components/detalle-clase/` |

### Enlace «Horario» de la cabecera
Abre el último escenario importado o abierto en la pestaña (decisión del equipo, 2026-12-16). Sin eso, quien va de Horario a Importar y vuelve por la cabecera vería la página vacía. `EscenarioService.ultimo` guarda solo el id, en memoria: al recargar en `/importar` se olvida, y el enlace lleva a `/horario`, que pide importar la planilla. Es la única lógica nueva de la sesión.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas
**Obligatorias** (de la ficha): contraste de texto de 4,5 o más; el color de una asignatura sale de `tono` (R-UI-04) y se aclara con CSS; `.boton`, `.ayuda` y `.mal` conservan su nombre; ningún control que no haga nada.

**Donde el V4 y la app difieren, manda la app:**

| Punto | V4 | App |
|---|---|---|
| Rótulo del bloque | Solo las horas | «1 - 2» y sus horas |
| Paneles plegados | Bajo 1100 px | Bajo 1280 px |
| Desplazamiento | Marco fijo, cada columna baja por su cuenta | La página baja entera, con los días y los paneles fijos: los avisos del escenario van debajo de la semana |
| Nombre del escenario en la franja | «Escenario 2027 · 1» | La API no lo entrega: van el título «Horario» y «Importar otra planilla» |
| Textos | Con mayúscula inicial, otros nombres | Los de la app, sin cambios |
| Sin predicción | Las cinco cifras en gris, con «—» | La frase que explica para qué generarla |
| Zona de carga | «Arrastra aquí la planilla» | Solo elegir el archivo: arrastrar no existe |

**Pedido a la API (P-16b3-1, para el equipo):** un nombre del escenario (por ejemplo, el semestre) para la franja. No frena a ninguna sesión.

## Criterios de aceptación
1. Dado el código de la sesión, cuando corre `npm test -- --watch=false`, entonces pasan las mismas 202 pruebas y ningún `.spec.ts` cambió.
2. Dada `fixtures/importacion-a`, cuando se hace el recorrido completo antes y después, entonces el texto de cada página es idéntico.
3. Dado un semestre elegido, con o sin predicción, cuando la ventana mide 1440×900 o 1366×768, entonces los siete bloques se ven sin desplazarse.
4. Caso límite: dadas todas las asignaturas marcadas, cuando la semana no cabe, entonces crece, la página baja y los días quedan fijos arriba.
5. Dado cualquier ancho entre 360 y 1440 px, entonces no hay desplazamiento lateral.
6. Dada cualquier pantalla del recorrido, entonces todo texto visible tiene un contraste de 4,5 o más.
7. Dado un escenario abierto, cuando se pulsa «Importar» y después «Horario» en la cabecera, entonces vuelve el mismo escenario, y la pantalla actual está marcada con `aria-current`.

## Verificación de punta a punta
Chrome sin ventana, manejado desde Node por el protocolo de DevTools, con el backend real y `ESCENARIOS_DIR` en una carpeta temporal. A 1440×900, 1366×768 y 390×844: `/importar` → elegir `fixtures/importacion-a/planilla.xlsx` → «Importar planilla» → «Ver la semana» → «Generar predicción» → elegir la primera clase → «Importar» → «Horario». En cada paso se guardan la captura, el texto de la página, el desborde lateral, dónde termina la semana y el contraste mínimo.

## Entrega
2026-12-16, rama `sesion-16b3-estilo-referencia`, sobre `main` en `bd2019f`. Windows 11, Chrome.

- **Antes de cambiar nada:** 202 pruebas en verde (5 archivos) y `npm run build` bien. A 1366×768 la semana terminaba en y=917: no cabía. Un texto bajo 4,5 de contraste: «Planilla cargada» (4,44).
- **Parte 1** (commit propio): 202 en verde, compila y los textos son idénticos.
- **Parte 2** (commit propio): 202 en verde, sin cambiar ningún `.spec.ts`; `npm run build` (`horario-page` 61,98 kB, `importar-page` 12,88 kB); Prettier bien con `--end-of-line auto`; el control de `innerHTML` del CI no encuentra nada.

| Criterio | Resultado |
|---|---|
| 1. Pruebas | 202 de 202, ninguna cambiada |
| 2. Textos | 31 de 31 idénticos a los de antes, sin contar la cabecera |
| 3. Siete bloques a la vista | Terminan en 849 de 900 px (1440×900) y en 717 de 768 (1366×768), con y sin predicción y con una clase elegida |
| 4. Todas las asignaturas | Caben a 1440×900; a 1366×768 terminan en 788 y la página baja, con los días fijos |
| 5. Desborde lateral | Ninguno a 1920, 1440, 1366, 1280, 1279, 1000, 701, 700, 390 y 360 px |
| 6. Contraste | Mínimo 5,03 en el recorrido y 4,64 en los demás estados (faltaba uno, en 2,61: ver R1 en «Revisión») |
| 7. Cabecera | Vuelve al mismo escenario en los tres anchos, con `aria-current` en la pantalla actual |

**Otros estados revisados:** `/horario` sin escenario, escenario que no existe, planilla detenida, choque en rojo, Profesores, Salas, generando la predicción, cifras no al día, conflicto de versión y «Cargar de nuevo». Algunos se provocaron con respuestas falsas de la API.

**Capturas,** la app a la izquierda y el V4 a la derecha, en `capturas/`: `<ancho>-importar-informe`, `<ancho>-horario-sin`, `<ancho>-horario-con` y `<ancho>-horario-clase`, a 1440, 1366 y 390. El V4 tiene sus propios datos inventados: se compara el diseño, no las cifras.

**Además de la ficha:** se quitó la dependencia `@fontsource/ibm-plex-sans-condensed`, que solo usaba el estilo anterior.

**Sin comprobar:** Firefox, Safari, un celular real, un lector de pantalla real y la planilla real. `EscenarioService.ultimo` no tiene prueba propia, porque la ficha pide la misma cantidad de pruebas; se comprobó en el recorrido. Revisión independiente: hecha (2026-12-16), ver «Revisión».

## Revisión
2026-12-16, revisión independiente en otro chat, sobre `sesion-16b3-estilo-referencia` (`4f52d40`, PR 43) contra `main` (`bd2019f`). Se verificó contra el código, con scripts propios. Windows 11, Chrome, Node 26.

- **No cambia lo que hace la app.** 202 pruebas en verde en `main` y en la rama; ningún `.spec.ts` cambió, ni `backend/`, `legacy/`, `tools/` o `fixtures/`. Con `main` y la rama servidas a la vez contra el mismo backend, el texto de la página y la lista de controles (botones, enlaces, campos y plegables, en orden) son idénticos en 42 de 42 pasos: 7 pasos a 1440×900, 1366×768, 1280×720, 768×1024, 390×844 y 360×740. Sin errores de consola ni desborde lateral.
- **Sin botones de más ni cálculos nuevos.** Los únicos controles nuevos son los dos enlaces de la cabecera, y los dos funcionan. Lo nuevo en TypeScript es `EscenarioService.ultimo` (un id) y el color de la ficha, que sale de `tono`. Las condiciones nuevas de las plantillas solo eligen una clase de estilo.
- **Manda la app.** Rótulos «1 - 2» con sus horas, paneles plegados bajo 1280 px, y los avisos de la importación, las celdas excluidas y los avisos del escenario siguen en la página.
- **Contraste,** medido sobre el fondo ya mezclado (incluye el aclarado de las clases): mínimo 5,03 en el recorrido. En otros 35 casos (error y espera al generar, todas las asignaturas, Profesores, puntero sobre una clase, cifras no al día, horario cambiado, error de choques y al abrir), mínimo 4,64. La excepción fue R1.
- **A la vista.** Con un semestre, los siete bloques caben a 1440×900 y a 1366×768, también con los avisos de cifras no al día y de horario cambiado. Al recorrer las clases con el foco, ninguna queda tapada.
- `npm run build`, Prettier, el control de `innerHTML` y `tools/revisar_documentos.py`, bien.

### Hallazgos
- **R1 (corregido).** Mientras se importaba una planilla, «Elegir otro archivo» quedaba con opacidad 0,55 y un contraste de 2,61 (3,46 en `main`), bajo el 4,5 de la ficha. Ahora usa el mismo gris de los demás botones que no responden: 4,64. La regla pasó de `importar-page.css` a `styles.css`.
- **R2 (corregido).** Un botón principal con `aria-disabled` («Generando…», «Importando…») se aclaraba al pasar el puntero, como si respondiera. En `main` no pasaba.
- **R3 (menor, sin corregir).** Al pulsar «Generar predicción», el botón se corre a la izquierda para dejar lugar al mensaje de espera o de error. Se puede ver en la 16d, que trabaja en la franja.
- **R4 (para quien fusione).** Esta rama y la 16h (PR 42) chocan en `frontend/CLAUDE.md` y `horario-page.html`. Además, la 16h usa variables de color con los nombres de antes, que no darían error: los colores no se aplicarían. La que se fusione segunda los cambia con la tabla de «Qué dejó» de la ficha.

**Sin comprobar:** Firefox, Safari, un celular real, un lector de pantalla real y la planilla real.
