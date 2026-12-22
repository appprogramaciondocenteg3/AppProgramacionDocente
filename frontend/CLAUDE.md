# frontend/

- **Qué va en este archivo:** se carga entero en cada sesión que trabaja en esta carpeta. Agrega una línea solo si le sirve a cualquier sesión de aquí; lo que es de un componente, de un módulo o de una sola sesión va en su SPEC o en un comentario del código. La planificación lo recorta cuando pasa de unas 60 líneas.
- Angular. Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios. Probar también en ancho de celular.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: HANDOFF §5.3.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular. El CI (`.github/workflows/pruebas.yml`, trabajo `frontend`) corre las pruebas y la compilación, y falla si el código usa `innerHTML`, `outerHTML`, `insertAdjacentHTML` o `bypassSecurityTrust*`.

## Comandos (desde frontend/)
Angular 22, con Node 22.22.3 o superior de la serie 22, 24.15 o superior de la serie 24, o 26.
- Instalar (la primera vez y cuando cambie `package-lock.json`): `npm ci`
- Servidor: `npm start` → `http://localhost:4200`. Necesita el backend en el puerto 8000 **con `ESCENARIOS_DIR` y `BD_RUTA` definidas** (carpetas fuera del repositorio) y una cuenta (`python -m app.cuentas`; `backend/CLAUDE.md`): sin ellas no se puede entrar. `cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload`
- Pruebas: `npm test -- --watch=false` (una vez) o `npm test` (se repiten al guardar). Usan Vitest con jsdom: no abren un navegador.
- Compilar para producción: `npm run build` → `dist/frontend/browser/`
- Formato: `npx prettier --write src`
- `ng` no está instalado de forma global: usa `npx ng …`.

## Organización (decisión del equipo, ARQUITECTURA A12)
El porqué, el árbol completo y cuándo volver a discutirla están en `docs/ARQUITECTURA.md`, «Organización del frontend (A12)». Todo `src/app/` las sigue desde la Sesión 16b2 (equivalencias con las rutas anteriores, que citan las fichas viejas: `docs/sesiones/16b2.md`).
- **Carpetas:** `src/app/<funcionalidad>/` con `pages/`, `components/`, `services/`, `interfaces/` y `utils/`. Crea una subcarpeta con su primer archivo, no antes: nada de carpetas vacías ni de archivos «por si acaso».
- **Página** (`pages/<nombre>-page/`): tiene ruta, lee la dirección, pide los datos y arma los componentes. **Componente** (`components/<nombre>/`): recibe `input()` y avisa con `output()`; no llama a HTTP ni al router. **Servicio:** HTTP o estado, sin HTML.
- **Archivos:** cada componente en su carpeta, con `.ts`, `.html` y `.css` aparte. Sin `.component` en el nombre. Créalo con `npx ng generate component <funcionalidad>/components/<nombre>`.
- **Dependencias:** una funcionalidad no importa de otra, solo de `shared/` y de `escenario/`. Algo sube a `shared/` cuando aparece su segundo uso; si lo usa una sola funcionalidad, se queda en ella.
- **Datos del escenario:** solo por `escenario/` (tipos y `EscenarioService`). No guardes otra copia del escenario en el servicio de una funcionalidad. Un servicio propio es para el estado de la pantalla (filtros, selección, modo) o para rutas de la API que solo esa funcionalidad usa, y solo si hace falta.
- **Estado:** señales. Lo que comparten varios componentes de una pantalla va en un servicio provisto en esa página (`providers` del componente de la página). Sin NgRx ni parecidos.
- **Sin cálculo:** filtrar, ordenar para mostrar y dar formato, sí. Toda cifra nueva se pide a la API. La conversión de unidades (dividir por las réplicas) va en un solo lugar, no repartida por las plantillas.
- **Tipos:** `interfaces/` refleja lo que entrega la API. Sin *mappers*; si una pantalla necesita otra forma, es una función pura con su prueba.
- **Rutas:** en `app.routes.ts`, con `loadComponent`. Un `<funcionalidad>.routes.ts` solo cuando la funcionalidad tenga dos rutas o más.
- **Angular 22:** componentes standalone, `input()`, `output()`, `model()`, `computed`, `@if` y `@for`, `inject()`. Nada de `NgModule`, `@Input`, `@Output` ni `*ngIf`.
- **Pruebas:** la página se prueba como la usa una persona, con sus componentes reales. Un componente tiene prueba propia cuando tiene comportamiento propio.
- **Nombres:** las carpetas de estructura, en inglés; el dominio, en español (`horario`, `prediccion`).
- Si una sesión necesita saltarse una de estas reglas, no lo decide sola: lo anota como pregunta para el equipo en su SPEC.

## Cómo está armado
- El ingreso (`ingreso/`: `/ingreso` y `/ingreso/contrasena`) y seis páginas, `inicio/pages/inicio-page/` (`InicioPage`, la raíz `/`), `importar/pages/importar-page/` (`ImportarPage`), `horario/pages/horario-page/` (`HorarioPage`), `prediccion/pages/prediccion-page/` (`PrediccionPage`), `diagnosticos/pages/diagnosticos-page/` (`DiagnosticosPage`) y `profesores/pages/profesores-page/` (`ProfesoresPage`), con carga diferida en `src/app/app.routes.ts`. Componentes standalone con señales, sin zone.js. El marco (cabecera y `<router-outlet>`) está en `app.html`: una pantalla nueva agrega ahí su enlace, con el último escenario de la pestaña (`EscenarioService.ultimo`).
- La dirección de la API sale del token `API_URL` (`src/app/shared/api-url.ts`), que lee `src/environments/`. Nunca la escribas en un componente. En desarrollo, `/api` pasa por `proxy.conf.json` hacia el backend: por eso no hace falta CORS.
- **Sesión y tipo de cuenta** (Sesión 16k, specs/interfaz-ingreso): `SesionService` (`shared/services/`), con `puedeEditar` y `puedeUsarConsultas`, que salen de los `permisos` de la API. Una pantalla nueva va en los `children` de `app.routes.ts`: ahí ya pide sesión (`conSesion`); si solo sirve para cambiar algo, además `paraEditar`. Los 401 y 403 de cualquier pedido los lee `sesionInterceptor`: no los trates en una pantalla.
- **Lo que un lector no puede hacer no se muestra** (ni bloqueado). La página lee `puedeEditar` y se lo pasa a sus componentes con `[editable]`, obligatorio. Un botón nuevo que cambia algo va dentro de `@if (editable())`, y un texto que pide una acción cambia para el lector. La que niega es la API.
- En las pruebas, `conCuenta('administrador')` en los `providers` (`shared/pruebas/cuenta.ts`): sin cuenta, los guards llevan al ingreso.
- Colores y letra: variables de `src/styles.css`, las del diseño de referencia. Los «-t» son para texto (contraste de 4,5 o más) y los «-f» para su fondo; no escribas un color suelto si hay una variable. Botones: `.boton`, y `.principal` en el principal de la pantalla. La letra (IBM Plex Sans) viene en el proyecto, no se pide a Google.
- **Diseño de referencia (decisión del equipo, ARQUITECTURA A13):** el mockup V4, `docs/mockup/index.html`. Antes de armar una pantalla, ábrelo en el navegador y sigue la pantalla que le toca a tu sesión: orden, textos, estados y comportamiento. Toma el diseño, **no el código**: su JavaScript calcula con datos inventados y arma la página a mano; aquí las cifras vienen de la API y la página se arma con plantillas de Angular. Si el V4 muestra algo que la API no entrega, anótalo como pedido en el SPEC. Qué quedó fuera del V4 y por qué: `docs/mockup/README.md`.
- `src/app/escenario/`: tipos de `/escenarios` y del informe de importación (`interfaces/`), `EscenarioService` (`services/`) y la lectura de fallas (`utils/falla.ts`). Sus métodos nunca lanzan: devuelven `{ok, valor}` o `{ok: false, falla}`, con el `mensaje` de la API. El id del escenario va en la dirección (`/horario?escenario=<id>`) y llega al componente como `input`.
- Las cifras de `fotografia.resumen` ya vienen divididas por R: se muestran con `| cifra` (`shared/pipes/cifra.pipe.ts`, el `fmt` de la app antigua), sin otra cuenta. El id del paralelo se muestra completo, sin recortarlo.
- Un número que se escribe y se envía a la API va en `type="text"` con `inputmode`, no en `type="number"`: el navegador entrega vacío lo que no entiende («1,5x») y la API lo tomaría como 0 sin avisar. Se envía tal como se escribió, y el error es el de la API.
- Si un botón desaparece al usarlo, mueve antes el foco a algo que quede en la página (`horario-page.ts › generar` y `cargarDeNuevo`).
- **Réplicas en otras rutas:** `POST …/choques`, `GET …/choques/pares`, `…/analisis`, `…/sugerencias` y `…/alumnos-en-comun` sí vienen en alumnos simulados (`…/simular`, no): divide por `replicas` al mostrarlas, una sola vez. No todo se divide (las ventanas del reparto, las horas, las frases, ni `est`, `capacidad` y `faltan`, que son matrícula y cupos): tabla «Unidades» de specs/interfaz-lista-detalle.
- **Cambiar el horario:** los pedidos, en `EdicionesService`; se mandan con `enviarCambio` (`escenario/utils/cambio.ts`), que lee la respuesta (escenario nuevo, conflicto `version` o `incierto`, falla) y la descarta si ya se ve otro escenario. En el horario, siempre a través de `CambiosService` (`horario/services/`), que además pone el escenario en el panel y conserva la clase elegida. No llames a `…/cambios` de otra forma.
- **Qué se ve:** `horario/utils/filtros.ts`, funciones puras sobre `Filtros` (inmutable). Se ve una clase si está marcada su asignatura, su profesor o su sala, o si es del paralelo elegido; las réplicas no son clases aparte, se anotan junto a su sala real. `HorarioPage` guarda los filtros y la clase elegida; `app-lista-lateral` los cambia con `[(filtros)]`.
- **Pedidos que dependen de lo visible:** en un `effect` con `alCambiar(() => pedido.unsubscribe())`, con `ESPERA_CHOQUES` (300 ms) antes de salir. En las pruebas, `vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })`. Cambia `replicas` en alguna prueba: con un solo valor no se nota un número fijo.
- **El horario cambió en otra ventana:** si una respuesta trae otra `version`, o un 422 porque la clase ya no está, no se muestra: `cambiado` ofrece «Cargar de nuevo», fijo arriba.
- Para ordenar semestres usa `compararSemestres`: en CursosYProfes pueden venir como texto.
- jsdom mide 1024 px y aplica el CSS: la lista está plegada y sus controles no reciben el foco hasta abrirla. Para probar otro ancho, un `iframe` con ese `width` (`horario/pages/horario-page/lista-detalle.spec.ts`).
- Una prueba que falla con un pedido sin responder hace caer en cascada (0 ms) a las que siguen: mira la primera. Las de `HorarioPage` descartan en su `afterEach` los pedidos de fondo (`diagnosticos`, `agregar/candidatos`…): uno nuevo se suma ahí.
- `fixture.whenStable()` espera también los pedidos HTTP sin responder: para esperar solo una navegación del router, unas vueltas de `await Promise.resolve()` (`diagnosticos-semana.spec.ts › navegacion`).
- Las respuestas de las pruebas están escritas a mano y pueden no ser las de la API. Si cambias lo que exige una guarda de `escenario.service.ts`, comprueba con el servidor real **cada ruta** que la usa (un GET y un POST pueden compartirla) antes de cerrar.
- Al mostrar una sala usa `salaVisible` y `nombreVisible`; `sala` y `nombre` son los de la grilla, sin numerar.
- **Cómo se ve la semana** (Compacta o Detallada, paneles plegados, «Ampliar»): `VistaService`, provisto en `HorarioPage`. Quien abra algo en el panel derecho llama a `mostrarPanel()`. Esc sale primero de «Ampliar», con `preventDefault()`: otro uso de Esc revisa `defaultPrevented`.
- Para llevar a una clase desde otra pantalla: `/horario?escenario=<id>&clase=<paralelo>&bloque=<id>` y, si importa la sala, `&columna=<n>` (`app-enlace-clase`, en `shared/components/`).
- Bajo 1280 px la lista se pliega tras «Elegir qué se ve» y el detalle es una hoja fija abajo. El `title` no sirve para un dato necesario: no sale con teclado ni en pantalla táctil.
- `app-semana` muestra un día a la vez hasta 700 px, y los días quedan fijos arriba al bajar. `app-lista-avisos` (`shared/components/`) sirve para cualquier lista de avisos de la API. Días, bloques y nombres de bloque, actividad y sala: `shared/utils/bloques.ts`.
- Angular quita los espacios entre elementos que van en líneas distintas: donde el espacio importa, usa `&ngsp;`.
- Idioma `es-CL` en `app.config.ts`: `| number` ya escribe la coma decimal. Las pruebas que muestren números registran ese idioma (ver `importar-page.spec.ts`).
