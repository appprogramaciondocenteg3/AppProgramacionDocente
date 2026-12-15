# frontend/

- Angular. Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: HANDOFF §5.3.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular.
- Probar también en ancho de celular.

## Comandos (desde frontend/)
Angular 22, con Node 22.22.3 o superior de la serie 22, 24.15 o superior de la serie 24, o 26.
- Instalar (la primera vez y cuando cambie `package-lock.json`): `npm ci`
- Servidor: `npm start` → `http://localhost:4200`. Necesita el backend en el puerto 8000: `cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload`
- Pruebas: `npm test -- --watch=false` (una vez) o `npm test` (se repiten al guardar). Usan Vitest con jsdom: no abren un navegador.
- Compilar para producción: `npm run build` → `dist/frontend/browser/`
- Formato: `npx prettier --write src`
- `ng` no está instalado de forma global: usa `npx ng …`.

## Cómo está armado
- Una carpeta por pantalla en `src/app/` (la primera, `importar/`) y su ruta en `src/app/app.routes.ts`. Componentes standalone con señales, sin zone.js.
- La dirección de la API sale del token `API_URL` (`src/app/api-url.ts`), que lee `src/environments/`. Nunca la escribas en un componente. En desarrollo, `/api` pasa por `proxy.conf.json` hacia el backend: por eso no hace falta CORS.
- Colores y letra: variables de `src/styles.css`, tomadas de la app de Sheets. La letra viene en el proyecto, no se pide a Google.
- Idioma `es-CL` en `app.config.ts`: `| number` ya escribe la coma decimal. Las pruebas que muestren números registran ese idioma (ver `importar.spec.ts`).
- El CI (`.github/workflows/pruebas.yml`, trabajo `frontend`) corre las pruebas y la compilación, y falla si el código usa `innerHTML`, `outerHTML`, `insertAdjacentHTML` o `bypassSecurityTrust*`.
