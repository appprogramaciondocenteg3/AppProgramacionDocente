# SPEC — interfaz-cuentas: pestaña Cuentas

## Encargo
- Funcionalidad y responsable: la pantalla donde un administrador crea y administra las cuentas de la app. Sofía, con Claude Code.
- Sesión: **16o · Pestaña Cuentas** (`docs/sesiones/16o.md`). Tipo: interfaz (`frontend/`). `backend/`, `legacy/` y `tools/` no se tocan.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un administrador decide quién entra a la app, si solo mira o también edita, y a quién se le quita el acceso.
- Estado: acordado lo de A7 y V-15; lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: pendiente (en otro chat).

## Comportamiento actual y cambio solicitado

**App antigua** [OBS]: no tiene cuentas; edita quien puede editar la planilla (HANDOFF §2.4).

**Antes de esta sesión:** las cuentas se creaban en el servidor (`python -m app.cuentas`) o llamando a la API a mano.

**Cambia** [CONF Ignacio 2026-12-22; A7, V-15]: una pestaña donde un administrador agrega cuentas, de lector o de administrador, con el correo y la contraseña de cada una.

**Mockup V4:** no dibuja esta pantalla. Se arma con su lenguaje (colores, tarjetas, etiquetas y botones), como Profesores (16i) [PROP].

**Fuera de esta entrega:** enviar correos, recuperar la contraseña por correo, importar una lista de cuentas y borrar cuentas (la API solo las desactiva).

## Datos e interfaces

Las rutas son de la 13d (specs/ingreso, «Rutas nuevas»); van por `id`, nunca por correo.

| Acción | Pedido |
|---|---|
| Ver la lista | `GET /cuentas` |
| Crear | `POST /cuentas` con `{correo, tipo, contrasena}` |
| Cambiar el tipo | `PATCH /cuentas/{id}` con `{tipo}` |
| Desactivar o reactivar | `PATCH /cuentas/{id}` con `{activa}` |
| Contraseña nueva | `PUT /cuentas/{id}/contrasena` con `{contrasena}` |

Cada respuesta trae la cuenta como quedó: con ella se actualiza su fila, sin volver a pedir la lista.

Archivos (`frontend/src/app/`):
- `cuentas/`: `pages/cuentas-page/`, `components/lista-cuentas/`, `components/cuenta-nueva/`, `services/cuentas.service.ts` e `interfaces/cuenta.ts`.
- `shared/components/campo-contrasena/`: el campo con «Mostrar» y su `campo.css`, que estaban en `ingreso/`. Es su segundo uso (A12).
- `shared/`: `SesionService.puedeAdministrarCuentas` y el guard `paraCuentas`, que salen de `permisos.administrarCuentas`.

## Funciones antiguas que cubre
Ninguna fila de `docs/INVENTARIO.md`.

## Reglas y decisiones abiertas

**Obligatorias**
- [CONF Ignacio, A7] Solo un administrador entra a esta pantalla. A un lector no se le muestra la pestaña, y `/cuentas` lo lleva a Inicio. La que niega es la API.
- [Ficha] La contraseña se escribe en un campo `type="password"` con opción de verla, no se guarda en el navegador y no se vuelve a mostrar después de crear la cuenta.
- [Ficha] Desactivar pide confirmación. Los errores de la API se muestran con su `mensaje`.
- [13d, H4] Al poner una contraseña nueva, la pantalla dice que no quita la espera por intentos fallidos.

**Propuestas [PROP]**
1. Una cuenta nueva parte como lector: el tipo con menos permisos.
2. Cambiar el tipo también se confirma, con una frase que dice qué podrá hacer la cuenta. Reactivar no: se deshace igual de fácil.
3. En la propia cuenta no se ofrece «Contraseña nueva»: cerraría la sesión de quien la pone. Para eso está «Cambiar contraseña», en la cabecera. Sí puede pasarse a lector o desactivarse, con un aviso de que pierde el acceso; después se revisa la sesión y sale de la pantalla.
4. La contraseña se escribe una vez, no dos: se puede ver antes de guardar.
5. Las cuentas desactivadas siguen en la lista, en el orden por correo de la API.
6. Si no hubo respuesta del servidor, no se sabe si el cambio se hizo: se dice, y se sugiere «Actualizar» antes de repetirlo.

**Límite:** el navegador puede ofrecer guardar la contraseña escrita, en su propio gestor. Una página no puede impedirlo del todo; con `autocomplete="new-password"` no rellena ahí la del administrador.

## Criterios de aceptación
- Dado un administrador, cuando crea un lector, entonces aparece en la lista como «Lector» y «Debe cambiar su contraseña», y la contraseña ya no está en la página.
- Dado un correo que ya tiene cuenta, cuando se crea otra, entonces se ve «Ya hay una cuenta con ese correo.» y lo escrito se conserva.
- Dado un solo administrador activo, cuando intenta desactivarse o pasar a lector, entonces se ve el mensaje de la API y nada cambia.
- Dada una cuenta activa, cuando se pulsa «Desactivar», entonces no se pide nada a la API hasta confirmar.
- Dados dos administradores, cuando uno se pasa a lector, entonces sale de la pantalla y la pestaña desaparece.
- Dado un lector, cuando abre `/cuentas`, entonces llega a Inicio y no ve la pestaña.

## Verificación de punta a punta
Con el sitio completo (`app.sitio`), carpetas temporales y cuentas `ejemplo.invalid`:
1. Entrar como administrador y abrir «Cuentas».
2. Intentar desactivarse, siendo el único administrador: la API lo niega.
3. Crear un lector; repetir su correo y ver el error.
4. En otro navegador, entrar como el lector: cambia su contraseña, no ve la pestaña, `/cuentas` lo lleva a Inicio y `POST /cuentas` y `POST /escenarios/importar` le dan 403.
5. Ponerle una contraseña nueva: su sesión se cierra y entra con la nueva.
6. Desactivarlo: su sesión se cierra y no puede entrar. Reactivarlo.

## Entrega
Hecha el 2026-12-23.
- Pruebas: `npm test`, 591 pasan. Nueva: `cuentas/pages/cuentas-page/cuentas-page.spec.ts` (20, con la aplicación completa: menú, guards y pantalla). En `ingreso.spec.ts` se suma `/cuentas` a las direcciones que piden sesión, y en `prediccion-page.spec.ts` el menú ahora trae «Cuentas». `npm run build` sin avisos; `npx prettier --check src`.
- De punta a punta en Chromium: el recorrido de arriba, entero, y además pasarse a lector habiendo otro administrador. Como lector, seis pedidos que cambian algo o leen las cuentas dan 403.
- Capturas en `capturas/`, a 1440×900, 1366×768 y 390 px (esta, de la página entera): ninguna se desborda, y la cabecera sigue en una línea (46 px) en las dos de escritorio.
- Corregido al mirar las capturas: el error de un panel seguía a la vista al cancelar y abrir otro.

**Límites**
- A 390 px el formulario queda bajo la lista: con muchas cuentas hay que bajar.
- Dos administradores a la vez: la lista no se entera sola de lo que hace el otro; para eso está «Actualizar».
- Sin comprobar: Safari y Firefox, un lector de pantalla real y el servidor publicado.
- Revisión independiente: pendiente, en otro chat.
