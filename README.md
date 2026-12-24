# App de horarios — Programación Docente PUCV

Herramienta para programar los horarios de la Escuela de Ingeniería Informática (PUCV): en qué bloque y sala va cada clase de cada paralelo, y quién la dicta. Estima cuántos alumnos tendrían choques de horario con una simulación de las inscripciones, y muestra el efecto de cada movimiento antes de aplicarlo.

Reemplaza a la app que hoy funciona dentro de Google Sheets con Apps Script (copia de referencia en `legacy/`).

**Estado:** en desarrollo (práctica verano 2027). Al 2026-12-23 **la app pide ingreso**, con cuentas de administrador y de lector que crea un administrador en la pestaña Cuentas; el lector solo mira. Hay una pantalla de inicio con un ejemplo inventado y un buscador de clases que conviene mover, y se puede importar la planilla, generar la predicción de inscripciones con sus parámetros, ver la semana con sus cifras, elegir qué se ve por asignatura, profesor o sala, abrir el detalle de una clase con sus choques, revisar todos los diagnósticos del horario en su propia pantalla, **mover una clase**, viendo antes cuántos choques quedarían, y **aplicar desde Diagnósticos** un cambio de sala, un intercambio o el borrado de reservas y de cursos fuera de la planilla, y **editar una clase** desde su detalle (cambiar de sala, pedir la A3, cambiar el tipo, invertir cátedra y taller, eliminar), **agregar una clase** a un paralelo al que le faltan horas y **corregir quién dicta** cada actividad; todo se deshace. La pantalla Profesores muestra la carga de cada uno. Los escenarios nuevos cuentan las ventanas como las confirmó el profesor. Cada cambio queda guardado al aplicarlo. **«Exportar»** baja el horario y lo que cambió desde la importación, en un Excel con las tablas que se marquen o en el CSV de una. Mover y verificar un destino tardan cerca de un tercio de lo que tardaban. Desde la pantalla Escenarios un administrador abre, borra y **archiva un escenario para un periodo** en una base histórica, y en la pantalla Consultas la consulta con SQL de solo lectura o le pide el script a una IA (probada solo con una IA simulada). Cargar los alumnos de un periodo y guardar consultas ya está en la API, todavía sin pantalla. Los escenarios y las bases se respaldan a diario en el servidor. El motor en Python reproduce con paridad 212 funciones del código antiguo. El plan y el estado de cada sesión están en `docs/HOJA-DE-RUTA.md`. **App publicada:** en el servidor del proyecto, solo con datos inventados; la dirección la entrega el equipo. **Repositorio:** público desde el 2026-12-17, con autorización del profesor.

**Equipo:** Felipe Aguilera, Sofía Mena y Samuel Astudillo, con el profesor Ignacio Araya.

## Cómo usarla

Por ahora se puede importar la planilla, revisar su informe (ver «Cómo actualizar los datos») y ver la semana: cada clase en su día y bloque, con su sala. «Generar predicción» simula las inscripciones y muestra los alumnos con choque, las ventanas y el desbalance. La lista de la izquierda elige qué se ve (asignaturas, profesores o salas, con filtros por semestre, carrera y tipo), y al elegir una clase se abre su detalle. Sin una clase elegida, el panel derecho muestra el diagnóstico de todo el horario (choques, sobrecupo, profesores no disponibles, horas que faltan) y, con el botón «Salas» de un bloque, qué hay en cada sala. La semana se ve Compacta o Detallada, y los paneles se pliegan para darle más espacio («Ampliar» deja solo la semana). En «Predicción» se cambian los parámetros de la simulación (réplicas, alumnos nuevos por carrera y opciones avanzadas) y se genera de nuevo; ahí se ven el resumen y la tabla de demanda. «Diagnósticos» reúne lo que hay que revisar en todo el horario (asignaturas del mismo semestre que coinciden, profesores con dos clases a la vez, la sala A3, salas propias, sobrecupo, celdas fuera de la planilla y horas distintas a MALLAS) y responde dos preguntas: si unas asignaturas se pueden tomar juntas y por qué los alumnos se reparten así entre los paralelos; cada paralelo nombrado abre su clase en el horario, y «Ver en el horario» muestra una de las mejores combinaciones sola en la semana. La dirección de la pantalla guarda qué horario es: sirve para volver a él. Para mover una clase, elígela y pulsa «Mover esta clase»: la semana muestra en cada bloque cuántos alumnos con choque quedarían y qué salas hay libres, o por qué no se puede; las clases que comparten alumnos con la que se mueve salen en rojo y la sala avisa si no cabe la matrícula; al elegir un destino se ve el antes y el después, y se aplica. «Deshacer» (o Ctrl + Z) lo revierte. Bajo «Mover esta clase», «Otras ediciones» cambia la sala en el mismo bloque, pide o quita la A3, cambia el tipo, invierte cátedra y taller o elimina la clase. La semana marca la A3 pedida más de una vez y, con sus casillas, las salas Génesis libres y cuántos alumnos tienen clase en cada bloque; el detalle de una clase muestra sus choques de malla. En «Diagnósticos», las sugerencias de salas traen su botón («Cambiar a <sala>», «Aplicar») y las reservas y los cursos fuera de la planilla se marcan y se borran juntos; una barra al pie dice qué se aplicó y lo deshace. Para agregar una clase, en «Horas que faltan» del diagnóstico cada paralelo dice qué le falta y tiene «Asignar»: la semana muestra en cada bloque cuántos de sus alumnos pasarían a tener choque (en un paralelo sin clases dice «Sin estimar») y qué salas hay libres; el panel dice quién dictaría la clase y cada bloque avisa si ese profesor no puede o ya hace clases ahí; se elige el tipo, el bloque y la sala, y se agrega. En la pestaña Profesores de la lista, «Marcar planta» y «Marcar agregados» suman esos profesores a lo marcado, y la semana raya los bloques donde no pueden. El detalle de una clase dice quién dicta cada actividad y de dónde sale (la planilla, la hoja ProfesoresPorActividad o una corrección), y «Corregir» lo cambia; «Ver a … en la semana» marca a ese profesor y abre su pestaña. La pantalla «Profesores» muestra la carga de cada profesor en bloques y en horas (cuántas horas vale un bloque se fija o se quita ahí, mientras el profesor no dé el valor) y los casos dudosos de la importación. «Exportar», en la franja de arriba, baja un Excel con las tablas que se marquen (el horario, la semana, lo que cambió desde la importación, la ocupación de salas y otras) o el CSV de una; la tabla de horarios trae lo marcado en la lista de la izquierda.

![La semana con sus cifras (datos inventados)](specs/estilo-referencia/capturas/1440-horario-con.png)

## Cómo correrla en local

Hace falta Python 3.12 o superior y Node 22.22.3 o superior (o 26), para la interfaz y para comparar con el código antiguo.

Backend:

```bash
cd backend
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"   # en Windows: .venv\Scripts\python
.venv/bin/python -m pytest                    # compara el motor nuevo con el antiguo
export ESCENARIOS_DIR=~/escenarios-pucv       # dónde guardar lo importado, fuera del repositorio
export BD_RUTA=~/bases-pucv                   # dónde van las cuentas y la base histórica, fuera del repositorio
.venv/bin/python -m app.cuentas               # una vez: crea tu cuenta de administrador (pide correo y contraseña)
.venv/bin/python -m uvicorn app.main:app --reload   # http://127.0.0.1:8000
```

En PowerShell, la carpeta se define con `$env:ESCENARIOS_DIR = "$HOME\escenarios-pucv"`. Sin ella, la pantalla de importar responde que falta configurarla. `BD_RUTA` se define igual; sin ella la app no deja entrar (responde 503).

Interfaz, en otra terminal y con el backend levantado:

```bash
cd frontend
npm ci
npm start                     # http://localhost:4200
npm test -- --watch=false     # pruebas, sin abrir un navegador
```

Más detalle en `backend/CLAUDE.md`, `frontend/CLAUDE.md` y `tools/paridad/README.md`.

## Cómo actualizar los datos

Decidido con Ignacio: la coordinación carga la planilla actual descargada como XLSX. La app lee las columnas por su encabezado, entrega un informe de validación y genera ella misma la predicción de inscripciones (docs/ARQUITECTURA.md, A3 y A9; docs/HANDOFF.md §9.1). Desde la Sesión 13a el backend la recibe en `POST /importar` (specs/importacion) y responde con el informe de validación. La pantalla `/importar` la sube a `POST /escenarios/importar`, que además la guarda, y muestra el informe.

1. En Google Sheets: Archivo → Descargar → Microsoft Excel (.xlsx).
2. En la app, «Elegir archivo» y luego «Importar planilla».
3. Revisar el informe: cada aviso dice la hoja, la celda y qué quedó sin cargar. Si hay algo que corregir, se corrige en la planilla y se importa de nuevo.

4. Con «Ver la semana» se abre el horario importado.

Cada importación crea un escenario nuevo, que se guarda en `ESCENARIOS_DIR`, una carpeta fuera del repositorio (`backend/CLAUDE.md`). Para probar hay una planilla inventada en `fixtures/importacion-a/planilla.xlsx`.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `backend/` | API en FastAPI (`app/`) y motor de cálculo en Python (`motor/`) |
| `frontend/` | Interfaz en Angular |
| `specs/` | Una especificación por funcionalidad |
| `docs/` | Traspaso desde la app anterior (`HANDOFF.md`), inventario de funciones, arquitectura, hoja de ruta por sesiones y progreso |
| `legacy/` | Código de la app anterior, solo de referencia |
| `fixtures/` | Datos inventados para pruebas |
| `tools/` | Scripts del proyecto (inventario, paridad) |

## Qué falta y qué se descartó

- Qué falta y en qué orden: `docs/HOJA-DE-RUTA.md` (una ficha por sesión en `docs/sesiones/`). Qué preguntas siguen abiertas: `docs/PREGUNTAS.md`. Qué se hizo en cada sesión: `docs/progreso/`, una entrada por archivo (las anteriores al 2026-12-16 están listadas en `docs/PROGRESO.md`).
- Decisiones tomadas y abiertas: `docs/ARQUITECTURA.md` y `docs/HANDOFF.md` §13.
- Descartado: Pyodide y un motor en TypeScript (el cálculo corre en FastAPI, en un servidor propio; tampoco se duplica la estimación de movimientos, ARQUITECTURA A17); un botón «Guardar» (cada cambio se guarda al aplicarlo y se exporta, A18); importar la hoja PREDICCION (la app la genera); reproducir la forma completa de la planilla al exportar.
- Pospuesto: la evaluación de la función objetivo (componente E, Sesión 15). La app ya calcula la FO por dentro y no la muestra; el equipo la dejó para después el 2026-12-21 y falta que el profesor lo acepte.
