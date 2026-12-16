# Despliegue

- **Tipo:** Operación. FastAPI en el servidor propio (A5). Los datos de acceso los tiene el equipo y no van al repositorio.
- **Depende de:** 13b, hecha. Espera la decisión D5 (`docs/PREGUNTAS.md`).

## Encargo

- **Desde la revisión de la 13a (H4):** el tope de 15 MB de `POST /importar` se mide cuando Starlette ya recibió y guardó el cuerpo entero. Poner el tope antes: en el proxy (por ejemplo, `client_max_body_size 16m`) o con un middleware que corte por `Content-Length` y por bytes leídos; y un tope de memoria y de tiempo por proceso.
- **Desde la 16a:** la interfaz llama a la API en `/api` (`frontend/src/environments/environment.ts`, provisional). En el mismo servidor, el proxy lleva `/api` a FastAPI sin el prefijo y sirve `index.html` en las rutas de Angular; en otro origen (GitHub Pages), cambiar esa dirección y permitir CORS en el backend, que hoy no lo hace.
- **Desde la 13b (2026-12-15):** definir `ESCENARIOS_DIR` con una carpeta fuera del código, que solo lea el usuario del servicio, y respaldarla: ahí están los datos reales. Correr **un solo proceso** (`uvicorn` sin `--workers`): la memoria y los candados no se comparten entre procesos. El tiempo de espera del proxy debe cubrir una predicción (unos 8 s medidos con 25 740 alumnos simulados; 132 s con 200 réplicas, el máximo: specs/escenario, H8). No abrirlo a internet sin ingreso (13d): hoy basta el id para ver un escenario. Decidir cuánto se conservan los archivos (specs/escenario, pregunta 7).
- **Necesita antes (equipo):** D5, dónde se publica la interfaz.
