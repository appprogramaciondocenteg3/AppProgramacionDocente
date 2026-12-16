# Estructura del frontend

## Encargo
- Funcionalidad y responsable: ordenar `frontend/src/app/` según ARQUITECTURA A12 y `frontend/CLAUDE.md` («Organización»), y pasar las rutas a carga diferida. Equipo.
- Sesión: 16b2 (`docs/sesiones/16b2.md`), tipo interfaz.
- Usuario y situación: las sesiones de interfaz siguientes (16b3, 16c2, 16c3, 16d, 16h) necesitan encontrar los archivos donde dice A12 antes de agregar los suyos.
- Estado: decisión del equipo (A12); esta sesión no agrega reglas.

## Comportamiento actual y cambio solicitado
Hoy hay una carpeta por pantalla (`importar/`, `horario/`) con los archivos sueltos, más `comun/`, `escenario/` y `api-url.ts` en la raíz; `horario/` importa `ListaAvisos` de `importar/`, y `escenario/` importa sus tipos de `importar/informe.ts`. **No cambia lo que hace la app ni cómo se ve**: mismos selectores, rutas (`/importar`, `/horario`), títulos, textos y estilos. No se crean componentes, servicios ni carpetas vacías.

Dos partes, en commits separados:

1. **Solo mover** (con `git mv`): cambian las rutas de los archivos, las rutas de importación, `templateUrl`/`styleUrl` de los archivos que cambian de nombre y los nombres de las dos clases de página. Las pruebas se mueven con lo que prueban y no cambia ninguna comprobación.
2. **Carga diferida:** las dos rutas de `app.routes.ts` pasan de `component` a `loadComponent`. Es el único cambio funcional.

## Datos e interfaces
Solo `frontend/src/app/`. Sin cambios en `backend/` ni en la API.

| Antes | Después |
|---|---|
| `api-url.ts` | `shared/api-url.ts` |
| `comun/cifra.pipe.ts` | `shared/pipes/cifra.pipe.ts` |
| `comun/tono.ts` | `shared/utils/tono.ts` |
| `comun/comun.spec.ts` | se parte en `shared/pipes/cifra.pipe.spec.ts` y `shared/utils/tono.spec.ts`, con los mismos `describe` y casos |
| `importar/lista-avisos.{ts,html,css}` | `shared/components/lista-avisos/lista-avisos.{ts,html,css}` |
| `importar/informe.ts` (`Nivel`, `Aviso`, `ConteoHoja`, `CambioAprobacion`, `Aprobacion`, `Informe`) | `escenario/interfaces/informe.ts`: los usa `Escenario` |
| `importar/informe.ts` (`Resumen`, `Resultado`) | `importar/interfaces/importacion.ts`: solo los usa importar |
| `escenario/escenario.ts` | `escenario/interfaces/escenario.ts` |
| `escenario/escenario.service.ts` | `escenario/services/escenario.service.ts` |
| `escenario/falla.ts` | `escenario/utils/falla.ts` |
| `importar/importar.{ts,html,css,spec.ts}`, clase `Importar` | `importar/pages/importar-page/importar-page.{ts,html,css,spec.ts}`, clase `ImportarPage` |
| `importar/informe-vista.{ts,html,css}` | `importar/components/informe-vista/` |
| `importar/importar.service.ts` | `importar/services/importar.service.ts` |
| `horario/horario.{ts,html,css,spec.ts}`, clase `Horario` | `horario/pages/horario-page/horario-page.{ts,html,css,spec.ts}`, clase `HorarioPage` |
| `horario/lista-detalle.spec.ts` | `horario/pages/horario-page/lista-detalle.spec.ts` |
| `horario/barra-cifras.*`, `semana.*`, `lista-lateral.*`, `detalle-clase.*` | `horario/components/<nombre>/<nombre>.*` |
| `horario/filtros.ts` | `horario/utils/filtros.ts` (con el tipo `Filtros`) |
| en `horario/semana.ts`: `DIAS`, `BLOQUES`, `ACTIVIDADES`, `diaDe`, `nombreBloque`, `nombreActividad`, `nombreSala`, `salaConReplica` | `horario/utils/bloques.ts`, sin cambiar su código; `DIAS`, `BLOQUES` y `diaDe` pasan a exportarse porque `semana.ts` los usa |
| plantilla y estilos dentro de `app.ts` | `app.html` y `app.css` |

## Funciones antiguas que cubre
Ninguna: no porta funciones de `legacy/` ni cambia filas de `docs/INVENTARIO.md`.

## Reglas y decisiones abiertas
- **Obligatoria (A12, regla 4):** ninguna funcionalidad importa de otra; solo de `shared/` y `escenario/`. Se comprueba con `grep` al cerrar la parte 1.
- **Decisión de esta sesión:** `shared/components/lista-avisos` importa el tipo `Aviso` de `escenario/interfaces/`. A12 no prohíbe que `shared/` dependa de `escenario/` (la regla 4 habla de funcionalidades), y `Aviso` es un dato del escenario que también entrega la importación. Si el equipo prefiere un `shared/` sin dependencias, la alternativa es mover `Aviso` a `shared/`: queda como pregunta P-16b2-1 para el equipo, no frena a nadie.
- **Nombre del archivo de tipos de importar:** `importacion.ts` (lo que devuelve `POST /escenarios/importar` fuera del informe).

## Criterios de aceptación
- Dado el árbol nuevo, cuando se corre `npm test -- --watch=false`, entonces pasan las mismas pruebas que antes (202, con los mismos nombres) y ninguna comprobación cambió (`git diff -M` de las pruebas solo toca importaciones y nombres de clase).
- Dado `npm run build` después de la parte 2, entonces la salida muestra un archivo aparte (*lazy chunk*) por cada página.
- Dado el backend con `fixtures/importacion-a`, cuando se recorre `/importar` → importar → «Ver la semana» → `/horario?escenario=<id>`, se recarga, se marca y desmarca en la lista y se elige una clase, entonces todo se ve y funciona igual que antes (capturas de antes y después, también a 390 px), los títulos de cada ruta son los mismos y una dirección desconocida lleva a `/importar`.

## Verificación de punta a punta
1. Antes de mover: `npm test -- --watch=false` (202 en verde, 4 archivos) y la lista de nombres de las pruebas (reporter `json`) guardada fuera del repositorio. Capturas del recorrido en `main` a 1280 y 390 px.
2. Después de la parte 1: misma lista de nombres, `npm run build`, la comprobación de `innerHTML` del CI y `git diff -M --stat origin/main`.
3. Después de la parte 2: pruebas, `npm run build` con *lazy chunks* y el recorrido completo con Playwright (backend + `ng serve`), comparando las capturas con las de antes.

El recorrido (un script de Playwright fuera del repositorio, en el scratchpad de la sesión; se rehace en minutos con estos pasos): backend con `ESCENARIOS_DIR` en una carpeta temporal y `npx ng serve`; para cada ancho (1366 y 390 px, alto 900): abrir `/importar`; elegir `fixtures/importacion-a/planilla.xlsx` en `#archivo` y pulsar «Importar planilla»; pulsar «Ver la semana» y esperar `/horario?escenario=…`; recargar; en celular, abrir «Elegir qué se ve»; pulsar dos veces la primera casilla visible de `app-lista-lateral`; elegir la primera clase de `app-semana` y esperar `app-detalle-clase`; ir a `/no-existe`. En cada paso se guardan la dirección (con el id tapado), el título, el elemento con el foco, el texto de la página y una captura de página completa. Dos corridas sobre `main` dieron archivos idénticos, así que la comparación es byte a byte.

## Entrega
2026-12-16, rama `claude/brave-edison-toe7r7` (la que fijó el entorno de la sesión, en vez de `sesion-16b2-…`). Linux, Node 22.23.5.

- **Antes de mover:** sin PR abiertos ni ramas sin fusionar. `npm test -- --watch=false`: 202 pasan, 4 archivos (comun 30, horario 47, lista-detalle 102, importar 23). `npm run build`: un solo `main` de 341,93 kB.
- **Parte 1** (commit propio): 202 pasan, ahora en 5 archivos (cifra.pipe 17 + tono 13 = 30 de comun), y la lista ordenada de nombres completos de las pruebas es idéntica a la de antes. El diff de las pruebas solo cambia importaciones y el nombre `ImportarPage`; los `describe` no cambian. `npm run build` compila; `npx prettier --check src` bien; la comprobación de `innerHTML` del CI no encuentra nada; `grep` sin importaciones de `horario/` a `importar/` ni al revés, ni de `shared/` o `escenario/` a una funcionalidad. `git diff -M --stat` muestra los archivos como cambios de nombre. Recorrido idéntico byte a byte al de antes.
- **Parte 2** (commit propio): 202 pasan sin tocar ninguna prueba, con los mismos nombres. `npm run build`: `main` baja a 268,74 kB y aparecen *lazy chunks* `horario-page` (59,31 kB), `importar-page` (11,72 kB) y uno compartido (6,06 kB). Recorrido idéntico byte a byte al de antes en los dos anchos, sin errores en la consola: el id llega como `input` también al recargar, los títulos son los mismos, `/no-existe` lleva a `/importar` y el foco queda donde quedaba.
- **Sin cambios:** `backend/`, la API, selectores, rutas, textos y estilos.
- Diferencias pendientes: ninguna. Revisión independiente: hecha (2026-12-16), ver «Revisión».

## Revisión
2026-12-16, revisión independiente en otro chat, sobre la rama `claude/brave-edison-toe7r7` (`e9812c7`; la ficha decía `sesion-16b2-*`, la rama la fijó el entorno, como anota «Entrega»). Cambio revisado: `git diff -M origin/main...origin/claude/brave-edison-toe7r7` (base `00b6324`), commit a commit. Se verificó contra el código, sin dar por bueno este SPEC ni la entrada de progreso. Linux, Node 22.

- **Parte 1 es solo movimiento (`e5c6fd0`).** `git diff -M --stat` muestra los 44 archivos de `frontend/` como cambios de nombre, salvo los que la ficha pide crear (`app.html`, `app.css`, `horario/utils/bloques.ts`, `importar/interfaces/importacion.ts` y la partición de `comun.spec.ts`). Los cambios de contenido, leídos uno a uno: rutas de importación, `templateUrl`/`styleUrl`, `Importar`→`ImportarPage` y `Horario`→`HorarioPage`, y código trasladado sin tocar (`bloques.ts` es el bloque de `semana.ts` letra por letra, con `export` en `DIAS`, `BLOQUES` y `diaDe`; `importacion.ts` es el final de `informe.ts`; `app.html`/`app.css`, la plantilla y los estilos de `app.ts`). `cifra.pipe.ts`, `tono.ts` y `api-url.ts` no cambian salvo la ruta de `environment`. Sin lógica nueva.
- **Mismas pruebas, ninguna comprobación cambiada.** Se concatenaron todas las `*.spec.ts` de `main` y de la rama, se quitaron las líneas de `import` y se igualaron los dos nombres de clase: la única diferencia es el comentario «Los valores esperados salen de…», que ahora aparece en los dos archivos en que se partió `comun.spec.ts`. `npm test -- --watch=false`: **202 en `main`** (4 archivos), **202 en `e5c6fd0`** y **202 en la punta** (5 archivos), todas en verde.
- **Carga diferida en su propio commit (`ef29d08`).** Solo toca `app.routes.ts`: `component` → `loadComponent`, con los mismos `path`, `title` y la redirección `**`. `npx ng build` en la punta: *lazy chunks* `horario-page` (59,31 kB), `importar-page` (11,72 kB) y uno compartido; `main` 268,74 kB. En `e5c6fd0` también compila.
- **Recorrido completo, rehecho con un script propio** (Playwright, fuera del repositorio): backend con `ESCENARIOS_DIR` temporal y dos `ng serve` a la vez, uno de `main` y uno de la rama, con `fixtures/importacion-a/planilla.xlsx`, a 1366 y 390 px: `/importar` → importar → «Ver la semana» → `/horario?escenario=<id>` → recargar → (en celular, «Elegir qué se ve») → marcar y desmarcar la primera casilla → elegir la primera clase (`app-detalle-clase` aparece y el foco queda en su título) → `/no-existe` lleva a `/importar`. En cada paso, dirección, título, elemento con el foco y texto de la página: **idénticos** entre `main` y la rama, y las 18 capturas de página completa, **iguales byte a byte**. Sin errores en la consola. El id llega como `input` también al recargar.
- **Dependencias entre funcionalidades.** `grep` de las importaciones: `importar/` no importa de `horario/` ni al revés; `shared/` y `escenario/` no importan de ninguna funcionalidad. La única dependencia de `shared/` es `lista-avisos` → `escenario/interfaces/informe.ts` (`Aviso`), ya anotada como P-16b2-1.
- **CI y documentos.** La comprobación de `innerHTML` del CI (el mismo `grep`) pasa; `python3 tools/revisar_documentos.py` pasa. `frontend/CLAUDE.md` ya no dice «antes de la Sesión 16b2» ni «los ordena la Sesión 16b2», y sus rutas de archivo son las nuevas. La sesión solo tocó los documentos que le corresponden.

### Hallazgos
Ninguno que bloquee ni que pida cambiar código.
- **R1 (menor, sin corregir).** El comentario «Los valores esperados salen de ejecutar `fmt`, `signo` y `tono`…» quedó copiado en `cifra.pipe.spec.ts` y `tono.spec.ts`; en cada uno sobra la mitad. No es una comprobación; se deja para no tocar las pruebas de una sesión de solo mover.
- **R2 (para la planificación).** ARQUITECTURA, fila A12 de «Decisiones», sigue diciendo «Los archivos anteriores los ordena la Sesión 16b2», y la columna de archivo de `docs/INVENTARIO.md` cita las rutas de antes (ya anotado en «Preguntas que deja» de la ficha). Ninguno de los dos es documento de esta sesión.

