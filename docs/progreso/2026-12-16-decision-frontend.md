# 2026-12-16 · equipo · claude/dreamy-babbage-yohuox (decisión: organización del frontend, y mockup v2 en revisión)
Solo documentos y un mockup. `frontend/src/`, `backend/`, `legacy/`, `fixtures/` y `tools/` no cambian.
- Hecho:
  - **Decisión del equipo (no de Ignacio), ARQUITECTURA A12:** el frontend se organiza por funcionalidad, como en el curso de Angular de Fernando Herrera que el equipo conoce (`pages/`, `components/`, `services/`, `interfaces/`, `shared/`), con tres adaptaciones: `escenario/` sigue como capa común de datos, no hay *mappers* por defecto y no hay archivo de rutas por funcionalidad mientras cada una tenga una sola ruta. ARQUITECTURA tiene el árbol, las nueve reglas y los casos en que hay que volver a discutirla.
  - `frontend/CLAUDE.md`: sección «Organización» con las convenciones para las sesiones. `CLAUDE.md`: una línea que apunta a ella.
  - HOJA-DE-RUTA: sesión nueva **16b2 · Estructura del frontend**, que ordena los archivos que ya existen. Parte 1, solo mover (tabla de qué va dónde); parte 2, carga diferida, en commit aparte y con su verificación. La 16c y la 16h pasan de «Lista» a esperar la 16b2.
  - `docs/mockup/index.html` (desde la entrada de arriba, `docs/mockup/v2.html`): versión 2 del mockup de la interfaz que propuso el equipo, navegable y con datos inventados. En ese momento estaba en revisión, sin aprobar.
- Verificado: el mockup se recorrió con Playwright a 1440, 1000 y 390 px (importar, predicción, horario, mover con aviso y con clave protegida, deshacer, pestañas y rol de solo lectura): sin errores de página y sin desborde horizontal. De la organización no hay nada que probar todavía: no se movió ningún archivo.
- Sigue: **16b2** (lista), y después la 16c o la 16h. En paralelo, el backend: RC2, RC4, RC3, RC5 y 13d. El equipo decide si aprueba el mockup v2 (resuelto en la entrada de arriba: la referencia es el V4).
- Bloqueado: nada nuevo. La 13c sigue esperando al equipo (SPEC cambios 1 y escenario-consultas 2).
