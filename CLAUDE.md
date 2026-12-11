# Programación Docente PUCV — app de horarios

Migración de la app de horarios de Google Sheets/Apps Script a una app web.
Stack confirmado con Ignacio (bitácora 07-12-2026): Angular + TypeScript (frontend/), FastAPI + Python (backend/), sin base de datos en v1, datos importados desde CSV o XLSX.

## Comandos
- Pruebas del motor: `cd backend && pytest`
- Servidor: `cd backend && uvicorn app.main:app --reload`
- Frontend: `cd frontend && ng serve` · pruebas: `ng test`
- Resultados esperados del código antiguo: ver `tools/paridad/README.md`
- Regenerar el inventario: `python3 tools/generar_inventario.py legacy/apps-script-2026-12-07 > docs/INVENTARIO.md` (sobrescribe los estados: úsalo solo si cambia legacy/)

## Reglas
- Responde en español.
- Solo datos inventados (en fixtures/). Nunca datos reales de alumnos, profesores ni de la planilla en el repositorio ni en GitHub Pages.
- `legacy/` es de solo lectura (un hook lo impide): es la referencia del comportamiento actual.
- Las reglas de negocio están en `docs/HANDOFF.md`. Léelo por secciones, no entero. Si una regla no está clara o choca con el código antiguo, no la inventes: anótala como pregunta para Ignacio en el SPEC.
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
- La paridad exige reproducir mulberry32 con aritmética de 32 bits, órdenes estables, el orden de iteración de objetos de JS y el redondeo de JS (`Math.round` sube los .5; `round` de Python redondea al par). Ver HANDOFF §5.6.
- Las rarezas de normalización del código antiguo (HANDOFF §10, B-01 a B-03) se reproducen tal cual en el motor portado y en los esperados G-03. V-09 es parcial (2026-12-10): Ignacio pide corregir B-01 y B-03, pero la corrección va en la sesión «Normalización corregida», que espera B-02 y lo demás que falta de V-09. Hasta entonces, no corrijas la normalización en otras sesiones.
- No uses `innerHTML` ni `bypassSecurityTrust*` con datos importados (XSS). El código antiguo lo hace; la versión nueva no.
