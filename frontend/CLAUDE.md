# frontend/

- Angular. Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: HANDOFF §5.3.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular.
- Probar también en ancho de celular.

## Comandos (desde frontend/)
Angular 22, con Node 22.22.3 o superior de la serie 22, 24.15 o superior de la serie 24, o 26.
- Instalar (la primera vez y cuando cambie `package-lock.json`): `npm ci`
- Servidor: `npm start` → `http://localhost:4200`. Necesita el backend en el puerto 8000 **con `ESCENARIOS_DIR` definida** (carpeta fuera del repositorio, `backend/CLAUDE.md`): sin ella, importar responde 503. `cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload`
- Pruebas: `npm test -- --watch=false` (una vez) o `npm test` (se repiten al guardar). Usan Vitest con jsdom: no abren un navegador.
- Compilar para producción: `npm run build` → `dist/frontend/browser/`
- Formato: `npx prettier --write src`
- `ng` no está instalado de forma global: usa `npx ng …`.

## Cómo está armado
- Una carpeta por pantalla en `src/app/` (`importar/`, `horario/`) y su ruta en `src/app/app.routes.ts`. Componentes standalone con señales, sin zone.js.
- La dirección de la API sale del token `API_URL` (`src/app/api-url.ts`), que lee `src/environments/`. Nunca la escribas en un componente. En desarrollo, `/api` pasa por `proxy.conf.json` hacia el backend: por eso no hace falta CORS.
- Colores y letra: variables de `src/styles.css`, tomadas de la app de Sheets. La letra viene en el proyecto, no se pide a Google.
- `src/app/escenario/`: tipos de `/escenarios` y `EscenarioService`. Sus métodos nunca lanzan: devuelven `{ok, valor}` o `{ok: false, falla}`, con el `mensaje` de la API. El id del escenario va en la dirección (`/horario?escenario=<id>`) y llega al componente como `input`.
- Las cifras de `fotografia.resumen` ya vienen divididas por R: se muestran con `| cifra` (`src/app/comun/`, el `fmt` de la app antigua), sin otra cuenta. El id del paralelo se muestra completo, sin recortarlo.
- Si un botón desaparece al usarlo, mueve antes el foco a algo que quede en la página (`horario.ts › generar` y `cargarDeNuevo`).
- **Réplicas en otras rutas:** `POST …/choques` y `…/analisis` sí vienen en alumnos simulados: divide por `replicas` al mostrarlas, una sola vez. No todo se divide (las ventanas del reparto, las horas y las frases, no): tabla «Unidades» de specs/interfaz-lista-detalle.
- **Qué se ve:** `horario/filtros.ts`, funciones puras sobre `Filtros` (inmutable). Se ve una clase si está marcada su asignatura, su profesor o su sala, o si es del paralelo elegido; las réplicas no son clases aparte, se anotan junto a su sala real. `Horario` guarda los filtros y la clase elegida; `app-lista-lateral` los cambia con `[(filtros)]`.
- **Pedidos que dependen de lo visible:** en un `effect` con `alCambiar(() => pedido.unsubscribe())`, con `ESPERA_CHOQUES` (300 ms) antes de salir. En las pruebas, `vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })`. Cambia `replicas` en alguna prueba: con un solo valor no se nota un número fijo.
- **El horario cambió en otra ventana:** si una respuesta trae otra `version`, o un 422 porque la clase ya no está, no se muestra: `cambiado` ofrece «Cargar de nuevo», fijo arriba.
- Para ordenar semestres usa `compararSemestres`: en CursosYProfes pueden venir como texto.
- jsdom mide 1024 px y aplica el CSS: la lista está plegada y sus controles no reciben el foco hasta abrirla. Para probar otro ancho, un `iframe` con ese `width` (`lista-detalle.spec.ts`).
- Una prueba que falla con un pedido sin responder hace caer en cascada (0 ms) a las que siguen: mira la primera.
- Al mostrar una sala usa `salaVisible` y `nombreVisible`; `sala` y `nombre` son los de la grilla, sin numerar.
- Bajo 1280 px la lista se pliega tras «Elegir qué se ve» y el detalle es una hoja fija abajo. El `title` no sirve para un dato necesario: no sale con teclado ni en pantalla táctil.
- `app-semana` muestra un día a la vez hasta 700 px, y los días quedan fijos arriba al bajar. `app-lista-avisos` sirve para cualquier lista de avisos de la API.
- Angular quita los espacios entre elementos que van en líneas distintas: donde el espacio importa, usa `&ngsp;`.
- Idioma `es-CL` en `app.config.ts`: `| number` ya escribe la coma decimal. Las pruebas que muestren números registran ese idioma (ver `importar.spec.ts`).
- El CI (`.github/workflows/pruebas.yml`, trabajo `frontend`) corre las pruebas y la compilación, y falla si el código usa `innerHTML`, `outerHTML`, `insertAdjacentHTML` o `bypassSecurityTrust*`.
