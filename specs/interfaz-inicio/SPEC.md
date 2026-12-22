# Inicio y buscador de clases para mover

SPEC escrito en la revisión, a partir del código de Samuel Astudillo.

## Encargo
- Funcionalidad y responsable: inicio guiado y búsqueda de clases para mover. Samuel Astudillo.
- Sesión: 16n, interfaz.
- Usuario y decisión: la coordinación, que no sabe por dónde empezar ni qué clase conviene mover.
- Estado: propuesta del equipo [PROP]; Ignacio no la ha visto.

## Comportamiento actual y cambio solicitado
La app antigua no tiene inicio ni buscador: se elige la clase a mano en la semana. El mockup V4 tampoco los dibuja. Mover, verificar y aplicar no cambian.

## Datos e interfaces
Solo `frontend/`. Usa rutas que ya existían: `/escenarios/importar`, `/escenarios/{id}`, `…/diagnosticos`, `…/choques/pares`, `…/prediccion` y el reparto de cada asignatura con dos paralelos o más.

La planilla `frontend/public/ejemplo/planilla.xlsx` es inventada, con los mismos datos de tipo `fixtures/importacion-a` (siglas AAA1001, correos `ejemplo.invalid`).

## Reglas y decisiones abiertas
Todas son [PROP] del equipo.

| Objetivo | Qué clases muestra, y en qué orden |
|---|---|
| Reducir alumnos con choque | Las de cada par con choque. Primero los cruces de un solo bloque; luego, más alumnos |
| Reducir ventanas | Las de paralelos con ventanas; primero, más ventanas por alumno |
| Equilibrar paralelos | Las de paralelos con más alumnos que el menor de su asignatura |
| Respetar disponibilidad docente | Las de un profesor no disponible o con dos clases a la vez |

- No propone réplicas ni cursos de servicio (`-XX`).
- Los destinos sin avisos van primero; dentro de cada grupo, los ordena el objetivo. Ventanas y equilibrio necesitan la verificación completa: hasta entonces dicen «Por verificar».
- **Pregunta 1 (equipo).** `buscarClases` ordena las clases y calcula en el navegador dos cifras: los alumnos por réplica y la diferencia con el paralelo menor. A12 pide que toda cifra nueva venga de la API. ¿Se deja así o se pide una ruta? Propuesta: dejarla mientras sea solo para ordenar.

## Criterios de aceptación
- Dado un navegador sin escenario, cuando se abre `/`, entonces se ve «Planifica tu semestre» y no sale ningún pedido a la API.
- Dado el ejemplo, cuando se pulsa «Probar con datos ficticios», entonces se crea un escenario y se ven sus cifras y avisos.
- Dado un escenario con predicción, cuando se elige una clase del buscador, entonces se abre el modo mover de esa clase.
- Dado que el horario cambió en otra ventana, cuando llegan choques de otra versión, entonces no se muestran.

## Entrega
Verificado el 2026-12-22: `npm test`, 478 pruebas en verde; `npm run build` y Prettier, sin errores. Con el servidor real y Chromium, a 1366×768: abrir `/`, cargar el ejemplo, generar la predicción (un solo pedido), abrir el buscador con los cuatro objetivos (4, 4, 1 y 4 clases) y entrar a mover desde un resultado. A 390 px, el inicio no se desborda.

## Revisión
Revisión del 2026-12-22 (Claude Code), sobre la rama de Samuel unida a `main`, sin conflictos.

- **Corregido, estructura (A12):** `inicio` no tenía `pages/`; `horario` importaba de `diagnosticos` e `inicio` importaba de `importar`; `app-objetivo` no tenía carpeta ni plantilla aparte. Solo se movieron archivos: el comportamiento no cambia.
- **Agregado:** la prueba de `app-buscador`, que no tenía.
- **Sin corregir:** el botón «Generar predicción» tiene `(click)` además del `(submit)` del formulario. No envía dos veces, comprobado en el navegador, pero el `(click)` sobra.
- **Sin comprobar:** aplicar un cambio desde el buscador, el buscador en celular, con lector de pantalla y con una planilla grande. Ventanas y equilibrio hacen un pedido por asignatura, uno tras otro.
