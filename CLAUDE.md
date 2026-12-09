# Programación Docente PUCV — app de horarios

Migración de la app de horarios de Google Sheets/Apps Script a una app web.
Stack confirmado con Ignacio (bitácora 07-12-2026): Angular + TypeScript (frontend/), FastAPI + Python (backend/), sin base de datos en v1, datos importados desde CSV o XLSX.

## Comandos
- Pruebas, estilo y tipos del backend: `cd backend && pytest && ruff check . && mypy`
- Servidor: `cd backend && uvicorn app.main:app --reload`
- Frontend: `cd frontend && npx ng serve` · pruebas: `npx ng test` · compilación: `npx ng build`
- Resultados esperados del código antiguo: `node tools/paridad/generar_esperados.mjs` (ver `tools/paridad/README.md`)
- Regenerar el inventario: `node tools/generar_inventario.mjs legacy/apps-script-2026-12-07 docs/INVENTARIO.md` (sobrescribe los estados: úsalo solo si cambia legacy/)

## Reglas
- Responde en español.
- Solo datos inventados (en fixtures/). Nunca datos reales de alumnos, profesores ni de la planilla en el repositorio ni en GitHub Pages.
- `legacy/` es de solo lectura (un hook lo impide): es la referencia del comportamiento actual.
- Las reglas de negocio están en `docs/HANDOFF.md`. Léelo por secciones, no entero. Cítalo por identificador estable (R-xxx-nn, V-nn, B-nn, G-nn) o, si el párrafo no tiene, como «HANDOFF v2, título de la sección»; nunca por número de sección. Si una regla no está clara o choca con el código antiguo, no la inventes: anótala como pregunta para Ignacio en el SPEC.
- Al documentar una regla, indica si es comportamiento observado, propuesta o decisión confirmada por Ignacio.
- Una funcionalidad por sesión, con su SPEC en `specs/<funcionalidad>/SPEC.md` (plantilla en `specs/_plantilla/`). Para cambios de varios archivos, usa el modo plan primero.
- Al portar una función: lee su original en legacy/ y su fila en `docs/INVENTARIO.md`. No está terminada hasta que pase su prueba de paridad. Para el procedimiento completo, usa la skill `portar-funcion`.
- Al cerrar una sesión: actualiza `docs/PROGRESO.md` y los estados de `docs/INVENTARIO.md`. Deja el código funcionando, sin nada a medio hacer.

## Arquitectura
- `backend/motor/` es lógica pura: sin E/S, sin FastAPI, sin leer archivos. Recibe y devuelve estructuras de datos. Módulos de menos de 400 líneas.
- `backend/app/` (API) solo traduce HTTP ⇄ motor e importa archivos.
- Las cifras de alumnos se guardan en alumnos simulados; la interfaz divide por las réplicas (R) para mostrarlas.
- Decisiones de arquitectura y las que siguen abiertas: `docs/ARQUITECTURA.md`.

## Trampas conocidas
- La paridad exige reproducir mulberry32 con aritmética de 32 bits, órdenes estables, el orden de iteración de objetos de JS y el redondeo de JS (`Math.round` sube los .5; `round` de Python redondea al par). Ver HANDOFF v2, «Requisitos de paridad Python ↔ JS».
- Las rarezas de normalización del código antiguo (casos borde B-01, B-02 y B-03 del HANDOFF; reglas R-NOR-01, R-NOR-02 y R-NOR-03) se reproducen tal cual hasta que Ignacio decida corregirlas.
- No uses `innerHTML` ni `bypassSecurityTrust*` con datos importados (XSS). El código antiguo lo hace; la versión nueva no.
