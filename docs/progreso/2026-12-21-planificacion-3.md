# 2026-12-21 · Sofía (planificación; asignada por reparto del equipo) · claude/upbeat-bell-0u6y2z (después de la 13h, la 13c2, la 16j y Rendimiento)
Solo documentos. No cambia `frontend/src/`, `backend/` ni `legacy/`. No agrega sesiones ni funcionalidades.
- Hecho:
  - **«Qué sigue», «Hitos» y el carril Interfaz** al día con las cuatro sesiones fusionadas el 2026-12-21 (PR 82 a 85). La única lista es la **16g**; su ficha y la de la 13d suman lo que les dejó la 13c2 (dependencias sin cambios).
  - **Preguntas:** entran SPEC escenario-exportar 1 (Ignacio) y, para el equipo, pedidos-pantallas 1, interfaz-ajustes 1, escenario-exportar 2 y 3 y rendimiento 1 y 2. Salen consultas-mover 2 e interfaz-profesores 4, resueltas por la 13h y la 16j.
  - **Inventario:** resumen al día (53 pendientes de motor o API y 122 «no migrar», por las tres filas de la 13c2).
  - **README:** estado y «Cómo usarla» con lo de la 16j, la exportación de la API y los tiempos.
  - `frontend/CLAUDE.md`, de 61 a 59 líneas, fundiendo dos pares de líneas sin quitar ninguna regla. La ficha de Rendimiento decía que faltaba su revisión.
  - **H4:** los PR 86 y 87 se cerraron sin fusionar; el arreglo quedó en `main` con la revisión de la 13c2. Anotado en «Qué sigue».
- Verificado: `python3 tools/revisar_documentos.py`, todo calza; `tools/resumen_inventario.py` da la tabla copiada; sin PR abiertos al empezar a editar (`main` en 3ec8254).
- Sigue: la 16g. Antes, que el equipo decida qué hacer con la rama `codex/mejoras-usabilidad`, que cambia la misma página y no tiene ficha ni PR.
- Bloqueado: la 13d, saber si el servidor permite el inicio de sesión institucional. Sin comprobar: los tiempos de mover y verificar en el servidor (los del SPEC son del motor solo); no se corrieron `pytest` ni `npm test` (el CI de `main` los corre); un workflow de agentes de lectura falló por el límite de uso y la lectura se hizo a mano, sin una segunda mirada independiente.
