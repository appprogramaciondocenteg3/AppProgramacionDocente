# App de horarios — Programación Docente PUCV

Herramienta para programar los horarios de la Escuela de Ingeniería Informática (PUCV): en qué bloque y sala va cada clase de cada paralelo, y quién la dicta. Estima cuántos alumnos tendrían choques de horario con una simulación de las inscripciones, y muestra el efecto de cada movimiento antes de aplicarlo.

Reemplaza a la app que hoy funciona dentro de Google Sheets con Apps Script (copia de referencia en `legacy/`).

**Estado:** en desarrollo (práctica verano 2027). **App publicada:** [link a GitHub Pages]. **Tablero:** [link a GitHub Projects].

**Equipo:** Felipe Aguilera, Sofía Mena y Samuel Astudillo, con el profesor Ignacio Araya.

## Cómo usarla

[Completar cuando exista el prototipo: cómo cargar los datos, qué se ve y cómo mover una clase. Con capturas.]

## Cómo correrla en local

[Completar al crear los proyectos de backend/ y frontend/.]

## Cómo actualizar los datos

[Formato de los archivos CSV o XLSX que se importan. Pendiente de definir con Ignacio: ver V-02, V-03 y V-04 en docs/HANDOFF.md.]

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `backend/` | API en FastAPI (`app/`) y motor de cálculo en Python (`motor/`) |
| `frontend/` | Interfaz en Angular |
| `specs/` | Una especificación por funcionalidad |
| `docs/` | Traspaso desde la app anterior, inventario de funciones, arquitectura y progreso |
| `legacy/` | Código de la app anterior, solo de referencia |
| `fixtures/` | Datos inventados para pruebas |
| `tools/` | Scripts del proyecto (inventario, paridad) |

## Qué falta y qué se descartó

[Completar a medida que se decida. Ver docs/ARQUITECTURA.md y docs/HANDOFF.md, «Vacíos y decisiones pendientes».]
