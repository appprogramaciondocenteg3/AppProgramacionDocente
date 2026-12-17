# Despliegue

- **Tipo:** Operación. FastAPI en el servidor propio (A5). Los datos de acceso los tiene el equipo y no van al repositorio.
- **Depende de:** 13b, hecha. Espera la decisión D5 (`docs/PREGUNTAS.md`).

## Encargo

- **Desde la revisión de la 13a (H4):** el tope de 15 MB de `POST /importar` se mide cuando Starlette ya recibió y guardó el cuerpo entero. Poner el tope antes: en el proxy (por ejemplo, `client_max_body_size 16m`) o con un middleware que corte por `Content-Length` y por bytes leídos; y un tope de memoria y de tiempo por proceso.
- **Desde la 16a:** la interfaz llama a la API en `/api` (`frontend/src/environments/environment.ts`, provisional). En el mismo servidor, el proxy lleva `/api` a FastAPI sin el prefijo y sirve `index.html` en las rutas de Angular; en otro origen (GitHub Pages), cambiar esa dirección y permitir CORS en el backend, que hoy no lo hace.
- **Desde la 13b (2026-12-15):** definir `ESCENARIOS_DIR` con una carpeta fuera del código, que solo lea el usuario del servicio, y respaldarla: ahí están los datos reales. Correr **un solo proceso** (`uvicorn` sin `--workers`): la memoria y los candados no se comparten entre procesos. El tiempo de espera del proxy debe cubrir una predicción (unos 8 s medidos con 25 740 alumnos simulados; 132 s con 200 réplicas, el máximo: specs/escenario, H8). No abrirlo a internet sin ingreso (13d): hoy basta el id para ver un escenario. Decidir cuánto se conservan los archivos (specs/escenario, pregunta 7).
- **Necesita antes (equipo):** D5, dónde se publica la interfaz.

## Qué dejó

Hecha (2026-12-17; SPEC en `specs/despliegue/`). D5 la decidió el equipo: **todo en el mismo servidor**. **Instalada en servidor-ignacio el 2026-12-17** (cuenta `research`, compartida, puerto 8080), con cron y Claude Code por Remote Control en `screen`. La URL vigente la da `deploy/estado.sh` o la sesión del servidor: cambia si la máquina se reinicia.

- **`backend/app/sitio.py`:** un solo proceso sirve la interfaz compilada en `/` y la API de `app.main` en `/api` (sin cambiar sus rutas), con las rutas de Angular a `index.html` y un tope de cuerpo de 16 MB antes de leerlo (H4). `uvicorn app.sitio:sitio` con `INTERFAZ_DIR` y `ESCENARIOS_DIR`.
- **`deploy/`:** scripts para el servidor (`iniciar.sh`, `actualizar.sh`, `estado.sh`, `detener.sh`, `instalar-cron.sh`). Cron levanta lo caído cada 10 minutos y al encender, y actualiza desde `main` a las 04:17 y 16:17 si hay commits nuevos; `deploy/actualizar.sh` lo hace en el momento. Si una versión no compila o no arranca, sigue la anterior. El túnel de Cloudflare no se reinicia al actualizar: la URL no cambia.
- **Claude en el servidor:** `deploy/README.md` explica cómo instalar Claude Code y dejar `claude remote-control` corriendo; `deploy/CLAUDE.md` le dice que solo opere el despliegue (no cambia código ni toca procesos ajenos).
- **Sin contraseña**, por decisión del equipo: hasta la 13d, en el servidor van solo datos inventados.
- Verificado: 8 pruebas nuevas, el sitio con uvicorn real y el ciclo completo de los scripts en una simulación (SPEC, «Verificación»). Sin comprobar en el servidor real.

## Para las siguientes

- **Para la 13d:** la URL es pública y no hay contraseña (decisión del equipo, 2026-12-17). El ingreso puede ir en la API o como middleware en `app/sitio.py`, que envuelve todo el sitio. Lo que se monte en `crear_app` llega en `/api` sin el prefijo.
- **Para la planificación:** D5 está decidida (todo en el mismo servidor, equipo 2026-12-17): quitarla de `PREGUNTAS.md` y de «Decisiones abiertas» de `ARQUITECTURA.md`. Las preguntas 1 a 4 del SPEC son nuevas.
- **Para cualquier sesión de interfaz:** la interfaz se sirve desde la raíz del mismo origen; `environment.ts` con `apiUrl: '/api'` ya sirve para producción. `index.html` no queda en caché; los demás archivos sí (llevan hash).
- **Para cualquier sesión de API:** un pedido que tarde más de 100 s se corta en la URL pública (límite de Cloudflare).

## Preguntas que deja

- SPEC despliegue, pregunta 1 (equipo): ¿hace falta una URL fija (dominio propio)? No frena ninguna.
- SPEC despliegue, pregunta 2 (equipo): tope de memoria y tiempo por proceso. No frena ninguna.
- SPEC despliegue, pregunta 3 (equipo): respaldo de los escenarios. Frena la primera carga real.
- SPEC despliegue, pregunta 4 (equipo): predicciones de más de 100 s por la URL pública. No frena ninguna.
