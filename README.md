# App de horarios — Programación Docente PUCV

Herramienta para programar los horarios de la Escuela de Ingeniería Informática (PUCV): en qué bloque y sala va cada clase de cada paralelo, y quién la dicta. Estima cuántos alumnos tendrían choques de horario con una simulación de las inscripciones, y muestra el efecto de cada movimiento antes de aplicarlo.

Reemplaza a la app que hoy funciona dentro de Google Sheets con Apps Script (copia de referencia en `legacy/`).

**Estado:** en desarrollo (práctica verano 2027). Al 2026-12-14 el motor de cálculo en Python reproduce 202 de las 304 funciones del motor y la API antiguos, con 1044 pruebas (la predicción completa, desde la Sesión 14b); faltan la importación, la API y la interfaz (plan en `docs/HOJA-DE-RUTA.md`). **App publicada:** [link a GitHub Pages]. **Tablero:** [link a GitHub Projects].

**Equipo:** Felipe Aguilera, Sofía Mena y Samuel Astudillo, con el profesor Ignacio Araya.

## Cómo usarla

Todavía no hay interfaz. [Completar cuando exista el prototipo: cómo cargar los datos, qué se ve y cómo mover una clase. Con capturas.]

## Cómo correrla en local

Por ahora solo el motor y un servidor mínimo. Hace falta Python 3.12 o superior y, para comparar con el código antiguo, Node 22 o superior.

```bash
cd backend
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"   # en Windows: .venv\Scripts\python
.venv/bin/python -m pytest                    # compara el motor nuevo con el antiguo
.venv/bin/python -m uvicorn app.main:app --reload   # GET /salud
```

El frontend todavía no existe (Sesión 16a de la hoja de ruta). Más detalle en `backend/CLAUDE.md` y `tools/paridad/README.md`.

## Cómo actualizar los datos

Decidido con Ignacio: la coordinación carga la planilla actual descargada como XLSX. La app lee las columnas por su encabezado, entrega un informe de validación y genera ella misma la predicción de inscripciones (docs/ARQUITECTURA.md, A3 y A9; docs/HANDOFF.md §9.1). Desde la Sesión 13a el backend la recibe en `POST /importar` (specs/importacion) y responde con el informe de validación; la pantalla para subirla es la Sesión 16a. [Completar con los pasos cuando exista la pantalla.]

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

- Qué falta, en qué orden y qué preguntas siguen abiertas: `docs/HOJA-DE-RUTA.md`.
- Decisiones tomadas y abiertas: `docs/ARQUITECTURA.md` y `docs/HANDOFF.md` §13.
- Descartado: Pyodide y un motor en TypeScript (el cálculo corre en FastAPI, en un servidor propio); una base de datos en la primera versión; importar la hoja PREDICCION (la app la genera); reproducir la forma completa de la planilla al exportar.
