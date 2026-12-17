# 2026-12-17 · Equipo · claude/friendly-ptolemy-jhqbvw (Sesión Despliegue: la app en servidor-ignacio)
Cambian `backend/app/` (un archivo nuevo, `sitio.py`), `backend/tests/` (una prueba nueva), `deploy/` (nuevo), `.gitignore` y documentos; `backend/motor/`, `frontend/`, `legacy/`, `fixtures/` y `tools/` no cambian. SPEC en specs/despliegue.
- Hecho:
  - **D5 decidida por el equipo:** todo en el mismo servidor, con una URL pública por el túnel de Cloudflare (PDF de Ignacio del 2026-12-09).
  - **`app/sitio.py`:** interfaz en `/` y API en `/api` en un solo proceso, con tope de cuerpo (H4 de la 13a).
  - **`deploy/`:** arranque, actualización cada 12 h desde `main` (o cuando se pida), vuelta atrás si una versión falla, estado y cron. Guía de instalación y de Claude Code con Remote Control en `deploy/README.md`.
  - Sin contraseña, por decisión del equipo: solo datos inventados hasta la 13d.
- Verificado (Linux, Python 3.13, Node 22.23): `pytest`, **1624 pasan y 1 se salta** (la copia real), 8 de ellas nuevas en `tests/test_sitio.py`; uvicorn real con la interfaz compilada e importación de `fixtures/importacion-a`; los scripts en una simulación del servidor (instalación, actualización, backend roto, interfaz rota, arreglo, cron); `shellcheck` limpio.
- Sigue: instalarlo en servidor-ignacio con `deploy/README.md` (equipo). Revisión independiente en otro chat.
- Bloqueado: nada. Sin comprobar: el servidor real (versiones de Python y Node, cron, SSH a GitHub, el túnel real).
