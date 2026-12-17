# SPEC · Despliegue en servidor-ignacio

## Encargo
- Funcionalidad y responsable: publicar la app en el servidor de Ignacio, siempre en pie y al día con GitHub. Equipo.
- Sesión: Despliegue (`docs/sesiones/despliegue.md`), tipo operación.
- Usuario, situación y decisión: el equipo y los docentes abren una URL y ven la versión de `main` sin instalar nada; el equipo pide «actualiza ahora» cuando no quiere esperar.
- Estado: acordada con el equipo (2026-12-17). Fuente: el PDF de Ignacio «Cómo publicar una página web desde servidor-ignacio» (2026-12-09), que tiene el equipo; los datos de acceso no van al repositorio.

## Decisiones
- **D5 [CONF equipo 2026-12-17]:** todo en el mismo servidor. Pedido del equipo: «que esté todo en el servidor y que podamos tener una URL para ver la página». Un solo proceso sirve la interfaz en `/` y la API en `/api` (`backend/app/sitio.py`); no hace falta CORS ni cambiar `environment.ts`.
- **Actualización [CONF equipo 2026-12-17]:** cada 12 horas desde GitHub, salvo que se pida antes. Se hace a las 04:17 y a las 16:17 (`deploy/instalar-cron.sh`), solo si hay commits nuevos en `main`, y se puede pedir en el momento con `deploy/actualizar.sh` (o pidiéndoselo a Claude en el servidor).
- **Sin contraseña por ahora [CONF equipo 2026-12-17]:** el equipo eligió no ponerla. Consecuencia: cualquiera con la URL entra y, con el id, ve y cambia un escenario. Hasta la 13d, en el servidor van solo datos inventados.
- **Publicación [observado, PDF]:** la red de la PUCV no deja entrar puertos web desde internet; la única forma es un túnel de salida. Se usa el túnel rápido de Cloudflare (`cloudflared`, ya instalado), con la app solo en `127.0.0.1`.
- **[PROP]** Sin nginx (no hay en la máquina ni permisos para instalarlo): las tareas del proxy que pedía la ficha las hace `sitio.py` (ver «Encargo de la ficha»).
- **[PROP]** Cron del usuario, no systemd: no pide permisos de administrador. Cada 10 minutos y al encender, `iniciar.sh` levanta lo caído; no reinicia lo que corre.
- **[PROP]** La actualización reinicia solo la app; el túnel sigue y **la URL no cambia**. Cambia solo si se reinicia la máquina o se cae el túnel.
- **[PROP]** El servidor lee el repositorio con una *deploy key* de solo lectura y no hace commits. (Cuando se instaló, el repositorio era privado; es público desde el 2026-12-17, ARQUITECTURA A16, y la llave ya no es necesaria, pero sigue sirviendo.)

## Datos e interfaces
- `backend/app/sitio.py › crear_sitio(carpeta_interfaz, carpeta_escenarios, tope)`: monta `crear_app` en `/api` (sus rutas no cambian) y la interfaz compilada en `/`. Una ruta sin extensión que no existe recibe `index.html` (rutas de Angular); `index.html` va con `cache-control: no-cache`. Para uvicorn, `app.sitio:sitio` con `INTERFAZ_DIR` y `ESCENARIOS_DIR`.
- `deploy/`: `comun.sh` (configuración y funciones), `iniciar.sh`, `actualizar.sh [--forzar]`, `estado.sh`, `detener.sh`, `instalar-cron.sh [--quitar]`, `config.env.ejemplo` (la copia `config.env` no se sube). Guía en `deploy/README.md`; reglas para Claude en el servidor en `deploy/CLAUDE.md`.
- Carpetas en el servidor, fuera del repositorio: `~/programacion-docente-datos/escenarios` (permisos 700) y `~/programacion-docente-datos/estado` (registros, pidfiles, URL e interfaz compilada).

## Encargo de la ficha
- **H4 (tope antes de leer el cuerpo):** `TopeCuerpo` responde 413 si `Content-Length` pasa de 16 MB (o no es un número) sin leer nada, y si el cuerpo llega sin largo corta la lectura al pasar el tope. Queda sin hacer el tope de memoria y de tiempo por proceso (pregunta 2).
- **`/api` en el mismo servidor:** hecho por `sitio.py`, sin proxy.
- **`ESCENARIOS_DIR` fuera del código, solo para el usuario y respaldado:** la carpeta se crea con permisos 700; el respaldo queda para cuando haya datos reales (pregunta 3).
- **Un solo proceso:** uvicorn sin `--workers`. Tiempo de espera: sin proxy, no hay un tope que corte la predicción de 132 s; Cloudflare corta los pedidos a los 100 s (pregunta 4).
- **No abrirlo sin ingreso (13d):** el equipo decidió abrirlo igual; ver «Decisiones».
- **Cuánto se conservan los archivos:** sigue abierta (specs/escenario, pregunta 7).

## Criterios de aceptación
- Dado `main` con un commit nuevo, cuando corre `actualizar.sh`, entonces la página sirve la versión nueva y la URL sigue igual.
- Dado un commit cuyo backend no arranca, cuando corre `actualizar.sh`, entonces vuelve al commit anterior y la app sigue respondiendo.
- Dado un commit cuya interfaz no compila, cuando corre `actualizar.sh`, entonces la app no se reinicia y sigue la versión anterior.
- Dadas dos actualizaciones seguidas, la segunda dice «Al día» (el candado no queda tomado por la app).
- Dado `iniciar.sh` corriendo con todo en pie, no abre otro túnel ni otra app.
- Dado un crontab con otras tareas, `instalar-cron.sh` las conserva y no duplica las suyas.

## Verificación de punta a punta
En este contenedor, con un repositorio de origen local en lugar de GitHub y un `cloudflared` falso que escribe una URL de `trycloudflare.com`: instalación desde cero con `iniciar.sh`, actualización con un commit nuevo (la página cambió y la URL no), backend roto (volvió atrás), interfaz rota (no reinició), arreglo posterior (publicó) y `instalar-cron.sh` dos veces y `--quitar` con un `crontab` falso. Con uvicorn real: `/api/salud`, `/`, una ruta de Angular y `POST /api/escenarios/importar` con `fixtures/importacion-a/planilla.xlsx`. `shellcheck` sin avisos. **Sin comprobar en servidor-ignacio**: versiones de Python y Node, cron, salida SSH a GitHub y el túnel real.

## Preguntas
1. (Equipo) Una URL fija requiere un túnel con nombre sobre un dominio propio. ¿Hace falta? No frena nada.
2. (Equipo) Tope de memoria y de tiempo por proceso (H4, segunda parte): sin systemd no hay `MemoryMax`; ¿basta con vigilar `app.log`? No frena nada.
3. (Equipo) Respaldo de `~/programacion-docente-datos/escenarios` cuando haya datos reales: ¿dónde y cada cuánto? Frena la primera carga real.
4. (Equipo) Cloudflare corta los pedidos a los 100 s: una predicción con 200 réplicas (132 s) fallaría por la URL pública. ¿Se limita R en la interfaz o se hace la predicción en segundo plano? No frena nada con R corriente (unos 8 s).

## Entrega
- Pruebas: `tests/test_sitio.py` (8). Ver `docs/progreso/2026-12-17-despliegue.md`.
- Revisión: pendiente.
