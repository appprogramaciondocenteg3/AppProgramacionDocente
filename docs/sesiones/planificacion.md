# Planificación · guía permanente

No es una sesión que se cierra: es el rol que mantiene el plan. Lo hace una persona a la vez, normalmente con Claude en un chat nuevo, que tampoco recuerda nada de los anteriores. Esta guía es lo que ese chat tiene que leer.

Mensaje de inicio sugerido: «Planificación. Lee `docs/sesiones/planificacion.md` y pon el plan al día. Soy `<nombre>`.»

## Cuándo se hace

- Después de fusionar una sesión o su revisión.
- Cuando llega una respuesta de Ignacio o el equipo toma una decisión.
- Cuando alguien pide el mensaje de inicio de una sesión y su ficha no está al día.

## Antes de tocar el plan

1. `git fetch --prune`. Mira los PR abiertos y las ramas sin fusionar (`git branch -r --no-merged origin/main`). GitHub borra cada rama al fusionar su PR, así que una rama que sigue ahí es trabajo en curso.
2. **Si hay una sesión en curso, no cambies lo que esa sesión lee** (su ficha, sus dependencias). El 2026-12-16 se cambió el orden de la 16c en un PR sin fusionar mientras otra persona la hacía desde `main`, y la sesión nació con la estructura anterior.
3. Mira qué cambió desde la última planificación: `git log --oneline -20 -- docs/sesiones docs/progreso`, y la última entrada `docs/progreso/*-planificacion.md`.
4. Corre `python3 tools/revisar_documentos.py`: dice si el tablero, las fichas y las preguntas calzan entre sí.

## Qué se pone al día

| Qué | Dónde | Cómo |
|---|---|---|
| Estados y dependencias | Tablero de `docs/HOJA-DE-RUTA.md` | Las sesiones solo cambian su fila; la planificación corrige lo demás |
| Qué conviene hacer ahora | «Qué sigue» e «Hitos» de la hoja de ruta | A mano, con la fecha |
| Preguntas nuevas | `docs/PREGUNTAS.md` | `grep -n -A8 "^## Preguntas que deja" docs/sesiones/*.md`; se quitan las respondidas |
| Una respuesta de Ignacio | HANDOFF §13 | Con su fecha y la etiqueta [CONF] |
| Una decisión del equipo | `docs/ARQUITECTURA.md` o el SPEC que la pidió | Se anota que es del equipo, no de Ignacio |
| Notas entre sesiones | `grep -rn "Para la " docs/sesiones/` | Si una nota cambia el encargo de una ficha pendiente, se ajusta el encargo |
| Fichas pendientes | `docs/sesiones/<id>.md` | Encargo, «Depende de» y «Lee antes»; las nuevas, desde `_plantilla.md`, con su fila en el tablero |
| Resumen del inventario | `docs/INVENTARIO.md` | `python3 tools/resumen_inventario.py` |
| Qué puede hacer hoy un usuario | `README.md`, «Estado» y «Cómo usarla» | A partir de «Qué dejó» de las fichas |
| Reglas de carpeta | `backend/CLAUDE.md`, `frontend/CLAUDE.md` | Se recortan si pasan de unas 60 líneas |
| Por qué cambió el plan | `docs/sesiones/HISTORIAL.md` | Un párrafo arriba, solo si cambió el orden o una dependencia |
| Registro | `docs/progreso/AAAA-MM-DD-planificacion.md` | Formato de su README |

Todo va en un PR corto que se fusiona el mismo día. **Un cambio de orden o de dependencias no vale hasta que está en `main`.**

## Cómo se escribe el mensaje de inicio de una sesión

- Corto: el id, la ficha, «Cómo se usa» de la hoja de ruta y quién lo va a usar («Soy `<nombre>`»), para que el chat no tenga que preguntarlo. El detalle vive en la ficha; si al mensaje le falta algo, se agrega a la ficha, no al mensaje.
- Antes de entregarlo, comprueba que la ficha esté al día con `main` y que sus dependencias estén hechas.
- Sesiones de interfaz: nombra la pantalla del V4 que le toca y pide capturas a 1440×900, 1366×768 y 390 px.
- La revisión es otro mensaje, para otro chat: «Revisión independiente de la Sesión `<id>`, rama `<rama del PR>`. Mira solo el cambio, el original y el criterio de cierre de su ficha. En tu entrada de progreso, quien la hizo soy yo, `<nombre>`. Al terminar, sube tu commit a esa rama: tienes mi permiso (`git push origin HEAD:<rama del PR>`, sin forzar).»
- Revisión de una sesión de interfaz: agrega «Levanta el servidor y usa en el navegador cada botón que el cambio toca, y cada pantalla que lee una respuesta cuya guarda cambió: las pruebas responden con datos escritos a mano.» La 16c4 pasó sus pruebas y su revisión con «Generar predicción» roto contra el servidor real (2026-12-18).

## Criterios ya fijados

No se vuelven a preguntar; están en `CLAUDE.md` y en `docs/ARQUITECTURA.md`:

- El cálculo y las reglas de negocio viven en el motor en Python y no se duplican en Angular (A4, A12).
- El diseño de la interfaz es el mockup V4; se toma el diseño, no su código ni sus cálculos (A13).
- Una regla confirmada que cambia el comportamiento antiguo entra como modo aparte (A10).
- Solo datos inventados en el repositorio, que es público desde el 2026-12-17 por autorización de Ignacio (A16). No se vuelve a preguntar.
- En una refactorización, lo que solo mueve archivos va separado de lo que cambia el comportamiento.
- Toda regla se documenta como comportamiento observado, propuesta o decisión confirmada, y se dice si la decisión es de Ignacio o del equipo.

## Pendientes de la planificación (al 2026-12-16)

- **Bitácoras personales.** El equipo hará más adelante una herramienta que junte las entradas de `docs/progreso/` de cada integrante. Para eso, la primera línea de cada entrada lleva el nombre siempre escrito igual. Desde el 2026-12-23 Claude pregunta el nombre al empezar y lo pone también en cada commit, en una línea `Integrante: <nombre>` (`CLAUDE.md`, «Reglas»; los nombres, en `docs/progreso/README.md`). Hasta esa fecha muchas entradas dicen «Claude Code» y no se sabe de quién son.
- **README.** Los enlaces «App publicada» y «Tablero» siguen sin completar: esperan la decisión D5 y saber si el equipo usa GitHub Projects.
- **Tabla «Módulos del motor» de ARQUITECTURA.** Su título dice «propuesta inicial» y ya describe lo hecho; conviene revisarla entera cuando se cierre el carril Datos.
