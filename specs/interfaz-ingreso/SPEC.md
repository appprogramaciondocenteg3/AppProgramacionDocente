# SPEC — interfaz-ingreso: ingreso en la pantalla, guard y tipo de cuenta

## Encargo
- Funcionalidad y responsable: la pantalla de ingreso, el cambio de contraseña, «Salir» y lo que cada tipo de cuenta ve y puede hacer. Hecho con Claude Code.
- Sesión: **16k · Ingreso en la pantalla** (`docs/sesiones/16k.md`). Tipo: interfaz (`frontend/`). `backend/`, `legacy/` y `tools/` no se tocan (el ajuste de la 13d a V-15 va en otro commit: specs/ingreso, «Ajuste por V-15»).
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación (administrador) entra desde una dirección pública y edita; un lector entra con la cuenta que le crearon y solo mira.
- Estado: acordada en lo de A7 y V-15; lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: 2026-12-22, revisión independiente en otro chat: siete correcciones (H1 a H7). Ver «Revisión».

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
- `shared/services/sesion.service.ts`: la sesión que entrega la API, en una señal, y el aviso entre pestañas (`revisar`, `vincularPestanas`). `puedeEditar` y `puedeUsarConsultas` (para la 16l) salen de `permisos`, nunca de `tipo`.
- `shared/guards/sesion.guard.ts`: `conSesion`, `paraEditar`, `sinSesion` y `paraCambiarContrasena`.
- `shared/interceptors/sesion.interceptor.ts`: lee los 401 y 403 de cualquier pedido.
- `shared/components/sin-escenario/`: lo que dice una pantalla sin escenario, según la cuenta.
- `ingreso/`: `pages/ingreso-page/`, `pages/contrasena-page/`, `components/campo-contrasena/` e `ingreso.routes.ts`.

| Respuesta de la API | Qué hace la interfaz |
|---|---|
| 401 en cualquier pedido, salvo los de entrar y preguntar la sesión | Va a `/ingreso?volver=<dirección>` y dice que la sesión terminó. Al entrar, vuelve ahí |
| 401 `credenciales_invalidas` | Su `mensaje`, en la pantalla de ingreso |
| 403 `debe_cambiar_contrasena`, o `debeCambiarContrasena` al entrar | Va a `/ingreso/contrasena` |
| 403 `sin_permiso` | Pregunta la sesión de nuevo, porque cambiaron el tipo de la cuenta, y los guards revisan la pantalla abierta |
| 429 `demasiados_intentos` | Su `mensaje` y, al entrar, que una contraseña nueva no quita la espera (H4 de la 13d) |
| Sin respuesta o 5xx al preguntar la sesión | Si no se sabe quién entró, el ingreso muestra la falla y «Reintentar», y no deja pasar. Si ya se sabía, sigue la que había |

Las pestañas comparten la cookie. Al entrar, salir o cambiar la contraseña en una, las otras preguntan de nuevo quién entró (`BroadcastChannel` «docencia.sesion», sin datos).

`volver` solo acepta una ruta de la propia app: empieza con una sola `/`, el router la puede leer y no lleva al ingreso.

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
3. (Revisión) Si la sesión vence sola y en la misma pestaña entra otra persona, vuelve a la pantalla que estaba abierta y sigue con ese horario; con «Salir», no. ¿Se deja así?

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
- Si el tipo de la cuenta cambia con la pantalla abierta, la interfaz se entera en el primer 403 o al recargar. Al pasar a lector en medio de mover o agregar, el panel se cierra sin otro aviso que el de la ficha de la clase.
- El motivo de la excepción lo ve también el lector: la pantalla pide no escribir datos personales.
- Sin comprobar: Safari, y el servidor publicado.
- Revisión independiente: hecha el 2026-12-22 (abajo).

## Revisión

Hecha el 2026-12-22 en otro chat (`docs/progreso/2026-12-22-16k-revision.md`). Se atacó el sitio completo (`app.sitio`) en Chromium, con carpetas temporales y cuentas inventadas. **No se encontró cómo ver una pantalla sin sesión, salir de la app con `volver`, saltarse la primera contraseña ni aplicar la excepción sin confirmarla.** Lo del ajuste a V-15 está en specs/ingreso, «Revisión del ajuste por V-15».

**Corregido, cada uno con su prueba**
- **H1 (alta). Dos pestañas, dos personas.** Si en una se salía y entraba otra cuenta, la otra seguía mostrando a la primera, con sus botones. Lo que se hiciera ahí, también autorizar una excepción, quedaba a nombre de quien entró después: lo contrario de V-15. Con una cuenta de lector en la segunda, la primera seguía ofreciendo editar. Ahora las pestañas se avisan: la cabecera, los permisos y los guards se ponen al día, y si cambió la persona se cierran «Mover» y «Asignar», con lo confirmado. Lo que ya se mandó espera su respuesta.
- **H2 (media). Un administrador que pasaba a lector en «Importar» seguía en esa pantalla.** Los guards solo corrían al llegar. Ahora corren también al revisar la sesión, y lleva a Inicio.
- **H3 (media, por lectura del código). La sesión preguntada de nuevo podía pisar la actual.** Una respuesta atrasada, después de «Salir», volvía a mostrar a quien salió; y sin conexión, la pantalla perdía la cuenta y los botones. Ahora la atrasada no cuenta y, sin respuesta, sigue la que había.
- **H4 (baja). Un `volver` que el router no puede abrir** («/horario(aux:x)», «/%69ngreso») dejaba en el ingreso a quien ya había entrado. Ahora va a Inicio.
- **H5 (baja). «Tu sesión sigue abierta» quedaba en pantalla** aunque la sesión terminara después, junto a «Tu sesión terminó».
- **H6 (baja). El foco se perdía** al desaparecer «Reintentar» y el formulario de la contraseña. Ahora va al correo y a «Contraseña cambiada». Además, «Ocultar» se anunciaba como «Mostrar».
- **H7 (baja). Exportar le prometía al lector «quién las autorizó».** El archivo le trae el rol. El texto ahora lo dice.

**Comprobado, sin cambios**
- Ingreso: 14 direcciones sin sesión; 20 valores de `volver` (externos, codificados una y dos veces, con tabulador y salto de línea); 429; servidor caído al preguntar, al entrar y al salir; doble clic en «Ingresar», «Guardar la contraseña» y «Salir», un pedido cada uno; «atrás» después de «Salir»; la sesión perdida justo antes de «Mover esta clase».
- Lector: cinco pantallas con predicción, sin ella y con una excepción aplicada, a 1440 y 390 px (30 recorridos), con los desplegables abiertos y Ctrl + Z: nada ofrece un cambio, ningún pedido cambia algo y nada se desborda. Pasar a lector al aplicar un movimiento, al guardar las horas por bloque y al generar la predicción: la API lo niega y los botones desaparecen.
- Excepción: con teclado; al ir a otro destino y volver, y con otra clase, la confirmación y el motivo parten vacíos. Con el profesor ocupado en el bloque protegido, la celda sigue bloqueada, y la API también lo rechaza.
- Las pruebas detectan el error: se rompió la interfaz en 18 puntos, de a uno, en una copia. En 17 falló alguna prueba. En una no: que el motivo pasara a otro destino. El código lo hacía bien; se agregó la comprobación, y ahora falla.

**Sin comprobar:** Safari y Firefox; un lector de pantalla real (se revisaron nombres, foco y regiones `alert`); el servidor publicado. Pasar a lector en medio de «Asignar» se revisó en el código, que es el mismo de «Mover», y no en Chromium.

**Verificado:** `npm test`, 570 pasan (antes, 551); `npm run build` sin avisos; `npx prettier --check src`; `pytest` completo, 2057 pasan y 1 se salta (antes, 2055); `python3 tools/revisar_documentos.py`.

### Arreglo posterior (2026-12-24)

Lo encontró la revisión de la 16m, y lo hizo Samuel Astudillo (specs/interfaz-consultas-ia, «Revisión»). **«Cambiar la contraseña» conservaba lo escrito si cambiaba la cuenta.** Si la sesión terminaba en el servidor y otra persona entraba en otra pestaña, los tres campos seguían con las contraseñas de la anterior, y «Mostrar» las dejaba leer. Ahora el formulario entero se crea de nuevo (`ContrasenaPage.persona`), como en Cuentas, y el foco va al primer campo. También se deja de esperar un cambio en curso, y la segunda persona ya no lee «Contraseña cambiada» de la primera. Si sigue la misma cuenta, no se pierde lo escrito.

- **Recorrido en Chrome,** con dos cuentas inventadas en dos pestañas y Ctrl+Z, Ctrl+Y y Ctrl+Mayús+Z en cada campo. Sin el arreglo, las tres contraseñas siguen ahí. Solo vaciando los campos, vuelven las tres. Con el arreglo, no vuelve ninguna, con «Mostrar» pulsado o sin pulsar.
- **Para repetirlo:** pulsar «Mostrar» borra el historial de edición del campo en Chrome. Hay que probar también sin pulsarlo; si no, vaciar parece bastar.
- **Pruebas:** `ingreso.spec.ts`, «con otra pestaña › al cambiar la contraseña». De las cuatro, tres fallan sin el arreglo; la otra cuida que no se borre de más.
- **La pantalla de ingreso, revisada y sin cambiar.** Si otra persona entra en otra pestaña, el ingreso se cierra, y al volver está vacío: «Rehacer» no devuelve nada. Queda un caso: si la otra persona entra y sale antes de que esta pestaña lo sepa (respuesta lenta o sin conexión), lo que alguien dejó escrito sin enviar sigue en los campos. Se deja así (Samuel Astudillo, 2026-12-24): en ese momento no hay nadie dentro.
- **Sin comprobar:** Safari, Firefox y el servidor publicado.
- **Verificado:** `npm test`, 705 pasan (antes, 701); `npm run build` sin avisos; `npx prettier --check src`; `python3 tools/revisar_documentos.py`. `backend/` no cambia.
