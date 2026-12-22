# SPEC — interfaz-ingreso: ingreso en la pantalla, guard y tipo de cuenta

## Encargo
- Funcionalidad y responsable: la pantalla de ingreso, el cambio de contraseña, «Salir» y lo que cada tipo de cuenta ve y puede hacer. Hecho con Claude Code.
- Sesión: **16k · Ingreso en la pantalla** (`docs/sesiones/16k.md`). Tipo: interfaz (`frontend/`). `backend/`, `legacy/` y `tools/` no se tocan (el ajuste de la 13d a V-15 va en otro commit: specs/ingreso, «Ajuste por V-15»).
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación (administrador) entra desde una dirección pública y edita; un lector entra con la cuenta que le crearon y solo mira.
- Estado: acordada en lo de A7 y V-15; lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: pendiente, en otro chat.

## Comportamiento actual y cambio solicitado

**App antigua** [OBS]: no hay ingreso; edita quien puede editar la planilla (HANDOFF §2.4).

**Antes de esta sesión:** la interfaz no tenía ingreso ni tipos de cuenta. Con la API de la 13d, todo respondía 401.

**Mockup V4:** no dibuja un ingreso. Simula tres roles con un selector arriba a la derecha, que «Ayuda» invita a cambiar. Se usan dos [CONF Ignacio, A7]:

| En el V4 | En la app |
|---|---|
| «Coordinación»: edita y confirma la excepción de la clave protegida, con un motivo obligatorio | **Administrador.** El motivo es opcional, como en la API (SPEC movimientos-confirmados 1, sin responder) |
| «Editor»: edita, sin la excepción | No existe |
| «Solo lectura»: sin mover, asignar, regenerar ni deshacer; una nota lo dice en la ficha de la clase | **Lector** |
| Selector de rol | El correo, el tipo de cuenta, «Cambiar contraseña» y «Salir» |
| «Guardar» y «Deshacer» se ven bloqueados | «Deshacer» no se muestra: la ficha pide no ofrecer lo que la cuenta no puede. «Exportar» sigue (specs/ingreso, propuesta 9) |

**Fuera de esta entrega:** la pantalla Consultas (16l), la pestaña Cuentas (16o), recuperar la contraseña por correo y la excepción al **agregar** una clase (la API solo la acepta en `mover`; al agregar avisa y no bloquea).

## Datos e interfaces

Las rutas son de la 13d (specs/ingreso, «Rutas nuevas»): `POST`, `GET` y `DELETE /sesion`, `PUT /sesion/contrasena`. La cookie es `HttpOnly`: **no se guarda nada en el navegador**.

Archivos (`frontend/src/app/`):
- `shared/services/sesion.service.ts`: la sesión que entrega la API, en una señal. `puedeEditar` y `puedeUsarConsultas` (para la 16l) salen de `permisos`, nunca de `tipo`.
- `shared/guards/sesion.guard.ts`: `conSesion`, `paraEditar`, `sinSesion` y `paraCambiarContrasena`.
- `shared/interceptors/sesion.interceptor.ts`: lee los 401 y 403 de cualquier pedido.
- `shared/components/sin-escenario/`: lo que dice una pantalla sin escenario, según la cuenta.
- `ingreso/`: `pages/ingreso-page/`, `pages/contrasena-page/`, `components/campo-contrasena/` e `ingreso.routes.ts`.

| Respuesta de la API | Qué hace la interfaz |
|---|---|
| 401 en cualquier pedido, salvo los de entrar y preguntar la sesión | Va a `/ingreso?volver=<dirección>` y dice que la sesión terminó. Al entrar, vuelve ahí |
| 401 `credenciales_invalidas` | Su `mensaje`, en la pantalla de ingreso |
| 403 `debe_cambiar_contrasena`, o `debeCambiarContrasena` al entrar | Va a `/ingreso/contrasena` |
| 403 `sin_permiso` | Pregunta la sesión de nuevo: cambiaron el tipo de la cuenta |
| 429 `demasiados_intentos` | Su `mensaje` y, al entrar, que una contraseña nueva no quita la espera (H4 de la 13d) |
| Sin respuesta o 5xx al preguntar la sesión | El ingreso muestra la falla y «Reintentar». No deja pasar |

`volver` solo acepta una ruta de la propia app: empieza con una sola `/` y no lleva al ingreso.

**La excepción:** `{"tipo": "mover", …, "excepcion": {"motivo": "Única sala libre"}}`. Sin motivo va `{}`. Nunca se manda quién ni cuándo.

## Funciones antiguas que cubre
Ninguna fila de `docs/INVENTARIO.md`.

## Reglas y decisiones abiertas

**Obligatorias**
- [CONF Ignacio, A7] Dos tipos de cuenta; el lector solo mira.
- [CONF, RC2] Solo un administrador levanta la clave protegida. «Ocupado» no se levanta nunca.
- [Ficha] La interfaz solo muestra u oculta; la que niega es la API.

**Qué ve el lector**

| Pantalla | No se le ofrece | Sigue |
|---|---|---|
| Horario | Buscar qué mover, mover, asignar, otras ediciones, corregir profesores, generar, regenerar, Deshacer y Ctrl + Z | La semana, los choques, el detalle, el diagnóstico, los cambios aplicados y Exportar |
| Diagnósticos | Aplicar sugerencias, marcar y eliminar, y la barra de edición | Todos los controles y consultas |
| Profesores | Fijar, cambiar o quitar las horas por bloque | La carga y los casos dudosos |
| Predicción | El formulario | La última predicción y su matriz [PROP] |
| Importar | La pantalla: no está en el menú y su dirección lleva a Inicio | |

**Propuestas [PROP]**
1. Una dirección que no existe lleva a Inicio, y no a Importar como antes: al lector no le sirve.
2. La excepción se confirma con una casilla, además del botón «Aplicar movimiento». El motivo va aparte y tiene hasta 500 caracteres, el tope de la API.
3. «Salir» espera al servidor. Si no responde, la sesión sigue abierta y se dice: la cookie no se puede borrar desde la página.
4. «Salir» borra de la pestaña el último escenario abierto (`docencia.ultimo`, nota de la 16n).

**Preguntas (equipo; ninguna frena)**
1. Un lector que entra por primera vez no tiene cómo encontrar un horario: la API no lista los escenarios y necesita que le manden el enlace. ¿Se agrega una lista? Es una sesión de la API.
2. ¿El lector debe ver la predicción? Hoy sí, sin el formulario.

## Criterios de aceptación
- Dada una dirección cualquiera sin sesión, cuando se abre, entonces lleva al ingreso; al entrar, vuelve a esa dirección.
- Dada una cuenta nueva, cuando entra, entonces no puede ir a ninguna pantalla hasta cambiar su contraseña.
- Dado `?volver=//otro.sitio`, cuando se entra, entonces va a Inicio.
- Dada una sesión que se cerró con la pantalla abierta, cuando se hace cualquier pedido, entonces lleva al ingreso y lo dice.
- Dado un lector, cuando recorre las pantallas, entonces no hay ningún botón que cambie el escenario, y Ctrl + Z no hace nada.
- Dado un administrador y el destino Ju 7-8 (clave protegida), cuando no confirma la excepción, entonces no se puede aplicar; al confirmarla, se mueve y el cambio lleva la excepción.
- Dado un destino protegido donde además el profesor ya hace clases, entonces sigue bloqueado.

## Verificación de punta a punta
Con el sitio completo (`app.sitio`), carpetas temporales y cuentas `ejemplo.invalid`: entrar como administrador; importar `fixtures/importacion-a/planilla.xlsx`; predecir; mover CCC3003-01 a Ju 7-8 con la excepción; crear un lector por la API; entrar como lector, cambiar la contraseña y recorrer las pantallas; desactivar la cuenta con el horario abierto y comprobar que vuelve al ingreso.

## Entrega
Hecha el 2026-12-22.
- Pruebas: `npm test`, 551 pasan (antes, 503). Nuevas: `ingreso/ingreso.spec.ts` (la aplicación completa: rutas, guards, interceptor y cabecera), `shared/utils/volver.spec.ts`, la excepción y el lector en `mover.spec.ts`, y el lector en cada pantalla. `npm run build` sin avisos.
- De punta a punta en Chromium: el recorrido de arriba, entero. Con la cuenta de lector se revisaron ocho direcciones: ningún botón, enlace ni casilla cambia algo, y la API le entrega «Administrador» en lugar del correo de quien autorizó.
- Capturas a 1440×900, 1366×768 y 390 px: ninguna se desborda, y la cabecera sigue en una línea (46 px) en las dos de escritorio.
- En desarrollo (`npm start`), entrar por el proxy funciona.

**Diferencias con el V4:** el destino protegido parte con aviso y va después de los demás en «Destinos sugeridos»; el motivo es opcional; no hay selector de rol.

**Límites**
- A 390 px la cabecera ocupa tres filas más la marca (163 px): se sumó la de la cuenta.
- Si el tipo de la cuenta cambia con la pantalla abierta, la interfaz se entera en el primer 403 o al recargar.
- El motivo de la excepción lo ve también el lector: la pantalla pide no escribir datos personales.
- Sin comprobar: Safari, y el servidor publicado.
- Falta la revisión independiente.
