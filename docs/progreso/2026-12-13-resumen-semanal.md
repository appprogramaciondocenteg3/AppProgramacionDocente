# 2026-12-13 · Felipe · resumen semanal (09-12 al 13-12)
Resumen ejecutivo de la semana para el documento del grupo. Solo documentación: no se cambió código ni se corrieron pruebas.
- **En qué estamos:**
  - Global: el motor en Python ya replica 172 de las 300 funciones del código antiguo, con 905 pruebas en verde. Faltan la interfaz y la importación.
  - Felipe: comparación con el código antiguo, vigencia y recursos, y movimientos (sesiones 1, 2, 9 y 10). Sigue: Proxima sesión.
  - Sofía: catálogo, grilla y métricas de choques (sesiones 5 y 6). Sigue: Proxima sesión.
  - Samuel: base del motor, resumen, cambios y diagnósticos (sesiones 3, 4, 8, 11 y 12). Sigue: otras ediciones (11b) o API e importación (13).
  - Bloqueado: respuestas de Ignacio (V-07, V-10, V-19) y datos del servidor.
- **Qué problema resuelve:** la coordinación de Ingeniería Informática (PUCV) arma los horarios: bloque, sala y profesor de cada paralelo. La app reemplaza la versión en Google Sheets. Estima cuántos alumnos tendrían choques y muestra el efecto de mover una clase antes de aplicarlo.
- **Cómo probarla** (por ahora solo el motor; Python 3.12 o más y Node 22 o más):
  1. Clonar el repositorio y entrar a `backend/`.
  2. Correr `pip install -e ".[dev]"`.
  3. Correr `pytest`, que compara el motor nuevo con el antiguo.
  4. Leer `specs/<funcionalidad>/SPEC.md` para ver qué hace cada parte.
- **Qué feedback buscamos:**
  - Si migran desde Apps Script, ¿cómo comprueban que el resultado es el mismo?
  - ¿Qué va en la primera pantalla: la semana con sus choques o mover una clase?
  - Verificar todos los destinos tarda unos 18 s. ¿Es aceptable?
- **Decisiones importantes:**
  - Angular + FastAPI, sin base de datos (Ignacio).
  - El motor corre en un servidor propio. Se descartan Pyodide y un motor en TypeScript.
  - Se migra todo (A–G), sin datos reales en el repositorio.
  - El motor es lógica pura y se valida contra el código antiguo.
  - Las rarezas antiguas se reproducen. Las correcciones van como modo aparte.
  - Se importa la planilla actual en XLSX, leída por encabezado y con informe de validación.
  - Al mover una clase se prueban las dos formas: repartir de nuevo y mover solo a los afectados.
