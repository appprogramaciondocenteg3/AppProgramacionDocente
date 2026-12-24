# SPEC — interfaz-escenarios: abrir, borrar y archivar

## Encargo
- Funcionalidad y responsable: la pantalla con los escenarios guardados, donde un administrador también archiva, borra y quita. Samuel Astudillo.
- Sesión: **16p · Pantalla Escenarios** (`docs/sesiones/16p.md`). Tipo: interfaz. Solo cambia `frontend/`.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un lector que entra por primera vez busca el horario sin que le manden el enlace. Un administrador elige qué archivar para un periodo, borra una importación de prueba o quita una carga archivada por error.
- Estado: hecha el 2026-12-24. Samuel Astudillo aprobó este SPEC antes de escribir el código.
- Fecha y resultado de la revisión: hecha el 2026-12-24. Tres defectos corregidos y un aviso cambiado (abajo, «Revisión»).

## Comportamiento actual y cambio solicitado
**App antigua** [OBS]: hay una sola planilla, sin escenarios ni histórico.

**Hoy:** un horario se abre solo con su enlace, y archivar, borrar y quitar se piden a la API desde una terminal.

**Cambia:** esas cuatro cosas se hacen en la app. Salvo V-15 [CONF Ignacio 2026-12-22] (las acciones se registran con la persona y solo las ve un administrador), **todo lo de este SPEC es [PROP]** del equipo.

**Mockup V4:** no dibuja esta pantalla. Se arma con su lenguaje, como Cuentas (16o).

**Fuera de esta entrega:** `backend/`; ponerle nombre a un escenario o mostrar su semestre (P-16b3-1); comparar dos escenarios (MOCKUP 1); dejar vigente una carga anterior (SPEC escenarios-lista 2).

## 1. Dónde vive la lista
**Una ruta nueva, `/escenarios`, a la que se llega desde Inicio.** La cabecera no cambia.

- **Por qué no dentro de `/inicio`:** esa página muestra *un* escenario, el último abierto. Con la lista, el histórico y sus confirmaciones tendría dos trabajos. Además, una ruta propia se puede enlazar desde cualquier pantalla y recargar.
- **Costo:** desde otra pantalla son dos clics, Inicio y «Ver los escenarios», y ninguna pestaña queda marcada.

| Desde | Enlace |
|---|---|
| Inicio, siempre | «Ver los escenarios». Para un lector que no ha abierto ninguno es el botón principal, «Elegir un horario →», en lugar de «pídeselo a un administrador» |
| Horario, Predicción, Diagnósticos y Profesores sin escenario | «Elegir un escenario» (`app-sin-escenario`) |
| Consultas sin periodos archivados | «Archiva un escenario», en lugar de «aún no se puede desde la app» |
| Cualquier pantalla cuyo escenario ya no existe | Llega sola, con un aviso (sección 6) |

## 2. Qué ve cada uno

| | Lector | Administrador |
|---|---|---|
| Lista: código, fecha y hora de importación, última modificación, predicción, periodos archivados | Sí | Sí |
| «Abrir horario» | Sí | Sí |
| «Archivar…» y «Borrar…» en cada escenario | No se muestran | Sí |
| Sección «Cargas archivadas», con «Quitar…» | No se muestra, ni se pide | Sí |
| Sección «Quién hizo qué» | No se muestra, ni se pide | Sí |

- **Cómo se distingue un escenario:** por la fecha y hora de importación, en la hora del navegador, y un **código**: los 6 primeros caracteres de su id («Escenario 3f9a1c»). Las confirmaciones lo nombran, y permite reconocerlo en una carga aunque ya esté borrado. El último abierto en la pestaña lleva la etiqueta «El que tienes abierto».
- **Periodos:** «Archivado para 2027-1» si la carga es la vigente. Si la versión archivada es menor que la del escenario, agrega «cambió después de archivarse». Las reemplazadas las ve solo el administrador, en «Cargas archivadas».
- **`archivado: null`:** arriba de la lista, «No se pudo leer el histórico: no se sabe qué escenarios están archivados.» Ninguno se muestra como «sin archivar». La lista se puede usar igual.
- **`ilegibles`:** «Hay 2 escenarios guardados que no se pueden leer y no salen en la lista. Avisa al equipo de la app.»
- **Lista vacía:** el administrador ve «Importar planilla»; el lector, «Todavía no hay horarios. Los importa un administrador.»
- **Cargas archivadas:** agrupadas por periodo, la más nueva primero. Cada una dice si es la vigente o fue reemplazada, cuándo se archivó, si tiene cifras y su escenario, con enlace **solo si está en la lista**. Un periodo que solo tiene reemplazadas dice «sin carga vigente: no sale en Consultas».

La que niega es la API: ocultar un botón no es el permiso.

## 3. Textos de las confirmaciones
Ningún pedido sale antes del botón «Sí, …». `confirmar=true` va solo en ese pedido. Entre corchetes, cuándo aparece cada frase.

### Borrar un escenario
> **¿Borrar el escenario 3f9a1c, importado el 24 de diciembre de 2026 a las 14:02?**
> Se borran el horario, los cambios que se le hicieron y su predicción. **No se puede deshacer desde la app**, y su enlace dejará de funcionar para todos.
>
> **Qué se conserva:**
> - [archivado] Lo que se archivó: 2027-1 sigue en el histórico y en Consultas.
> - [solo cargas reemplazadas] Lo que se archivó: sus cargas reemplazadas siguen en el histórico.
> - [sin archivar] En el histórico, nada: este escenario no se ha archivado.
> - [`archivado: null`] Lo que se haya archivado. Ahora no se pudo leer el histórico, así que no se sabe si este escenario está ahí.
> - [la lista no se pudo volver a leer] Lo que se haya archivado. La lista es de antes, así que no se sabe si este escenario está en el histórico.
> - Los respaldos diarios del servidor pueden tener una copia, hasta 30 días. Recuperarla lo hace el equipo, no la app.
>
> «Sí, borrar el escenario» · «Cancelar»

Dice «pueden tener»: un escenario importado después del último respaldo no está en ninguno.

### Quitar una carga
> **¿Quitar la carga de 2027-1, archivada el 24 de diciembre de 2026 a las 15:10?**
> Se borra del histórico y **no se puede deshacer desde la app**. El escenario del que salió no se borra.
>
> - [vigente] Es la vigente: **2027-1 queda sin carga** y deja de salir en Consultas.
> - [vigente, con otra anterior] Hay una anterior, del 20 de diciembre de 2026 a las 9:30, pero **no vuelve sola**. Para usar esos datos hay que archivar de nuevo su escenario, 81b2e0.
> - [ese escenario no está en la lista] **Su escenario, 81b2e0, ya no está en la lista:** desde la app no podrás recuperar esa carga anterior.
> - [ese escenario cambió] Su escenario cambió después: al archivarlo de nuevo no quedará igual.
> - [reemplazada, con vigente] No es la vigente: la de 2027-1 no cambia.
> - [reemplazada, sin vigente] 2027-1 ya está sin carga vigente, y sigue así.
> - [el escenario de la que se quita no está en la lista] **El escenario de esta carga, 3f9a1c, ya no está en la lista:** si la quitas, no podrás archivarla de nuevo.
>
> «Sí, quitar la carga» · «Cancelar»

Si la lista de escenarios no se pudo leer, o tiene ilegibles, no se afirma que uno «ya no está»: dice «No se pudo comprobar si su escenario sigue guardado».

## 4. Archivar para un periodo
«Archivar…» abre un panel bajo el escenario, con un campo «Periodo», la ayuda «El año y el semestre: 2027-1 o 2027-2» y «Continuar». Continuar no archiva: muestra la confirmación.

> **¿Archivar el escenario 3f9a1c para 2027-1?**
> Se guarda en el histórico tal como está ahora. Si después cambias el horario, hay que archivarlo de nuevo.
>
> - [sin carga vigente] 2027-1 no tiene carga vigente: esta lo será.
> - [**con carga vigente**] **2027-1 ya tiene una carga**, archivada el 20 de diciembre de 2026 a las 9:30 desde el escenario 81b2e0. **Consultas usará la nueva.** La de ahora queda guardada como reemplazada y no se puede volver a poner como vigente: habría que archivar de nuevo su escenario.
> - [y ese escenario no está en la lista] **Su escenario ya no está en la lista:** después no podrás volver a esa carga desde la app.
> - [ese escenario cambió] Su escenario cambió después: al archivarlo de nuevo no quedará igual.
> - [mismo escenario y misma versión] Es este mismo escenario, sin cambios desde entonces: la carga nueva será igual.
> - [sin predicción] **No tiene predicción:** se archiva el horario, sin cifras de alumnos. Si las quieres, genera antes la predicción (enlace).
>
> «Sí, archivar» o, si reemplaza, «Sí, reemplazar la carga» · «Cambiar el periodo» · «Cancelar»

- **Al terminar:** «Archivado para 2027-1, con cifras de alumnos.» o «…, sin cifras de alumnos: no tiene predicción.» Si reemplazó, agrega «Reemplazó a la carga anterior.» Se lee de la respuesta (`reemplaza`, `conPrediccion`) y no de lo que decía la pantalla: otra persona pudo archivar ese periodo mientras tanto.
- **El formato se revisa antes de confirmar** (cuatro cifras, guion, 1 o 2), para no confirmar un periodo que no existe. Quien decide es la API.
- **Si las cargas no se pudieron leer,** «Continuar» no sigue: no se sabe si se reemplazaría algo. Se ofrece «Actualizar».

## 5. Qué pasa con cada error
Se muestra siempre el `mensaje` de la API. **Nada se reintenta solo.**

| `codigo` | Al | Qué hace la pantalla |
|---|---|---|
| (sin predicción) | Archivar | No es un error: se avisa antes y se archiva sin cifras |
| `fotografia_desactualizada` (409) | Archivar | **No se archivó.** El mensaje y un enlace, «Abrir el horario para regenerarla» |
| `periodo_no_calza`, `periodo_invalido` (422) | Archivar | El mensaje, y vuelve al campo con lo escrito |
| `bloque_repetido` (422), `escenario_ilegible`, `historico_ilegible`, `no_se_pudo_borrar` (500), `sin_carpeta`, `sin_base` (503) | Cualquiera | El mensaje. El panel sigue abierto |
| `version_desactualizada` (409) | Archivar, borrar | Recarga las listas y **vuelve a preguntar** con los datos nuevos: «El escenario cambió mientras decidías. Revisa y confirma otra vez.» Si ya no está, lo dice |
| `escenario_ocupado` (409) | Archivar, borrar | El mensaje. Se puede volver a pulsar |
| `escenario_no_encontrado` (404) | Archivar, borrar | El mensaje, olvida `docencia.ultimo` si era ese y recarga |
| `carga_no_encontrada` (404) | Quitar | El mensaje y recarga |
| **`accion_sin_registro` (500)** | Los tres | **La acción sí se hizo.** El mensaje va arriba, el panel se cierra y se recarga. No se ofrece repetir |
| Sin código (se cortó la conexión) | Los tres | «Se cortó la conexión o el servidor no respondió bien. Puede que se haya hecho: revisa la lista antes de repetirlo.» El panel se cierra y se recarga |
| 401, 403 | Todos | Los lee `sesionInterceptor`, como en toda la app |

- Va una acción a la vez. Mientras corre o se recarga, los botones están bloqueados: un doble clic no confirma la segunda pregunta.
- La lista de escenarios y las cargas se leen por separado: si una falla, la otra se ve.
- Borrar el escenario abierto en la pestaña también olvida `docencia.ultimo`.

## 6. Un escenario que ya no existe, en cualquier pantalla
Con 404 `escenario_no_encontrado` en Inicio, Horario, Predicción, Diagnósticos o Profesores se olvida `docencia.ultimo` y se llega a `/escenarios` con: «Ese escenario ya no existe. Puede que alguien lo haya borrado. Elige otro.»

- **Dónde:** un interceptor, `escenarioInterceptor`, junto a `sesionInterceptor`. Así vale para todos los pedidos, también mover, exportar y los que agreguen otras sesiones.
- **Solo si es el escenario de la pantalla actual** (`?escenario=` o el último). Una respuesta atrasada de otro no saca a nadie de donde está.
- **Al exportar,** el error llega como archivo (`Blob`): el interceptor lee el código de ahí.
- La dirección se reemplaza: «Atrás» no devuelve al escenario borrado. Lo que se estaba escribiendo ahí se pierde; los cambios ya aplicados estaban guardados en lo que se borró.
- En `/escenarios` no saca a nadie: la página muestra el mensaje.
- **El aviso no va en la dirección ni en el navegador:** es una señal de `EscenarioService`, que se borra al salir de la lista.

## 7. Quién hizo cada acción
**Se muestra ahora, solo a administradores.** «Quién hizo qué» es una sección plegada al final; `GET /acciones` se pide al abrirla.

> 24 de diciembre de 2026, 15:10 · admin@ejemplo.invalid **archivó** el escenario 3f9a1c para 2027-1

- **Por qué no se deja para después:** la API ya anota a la persona y hoy nadie puede verlo sin una terminal. Es una lista de solo lectura y sirve justo aquí, cuando falta un escenario o una carga.
- Una acción que la pantalla no conoce sale con el nombre que le da la API y su periodo.
- Dice «Las últimas 200 acciones. Lo archivado antes del 24 de diciembre de 2026 puede no estar.»
- Después de una acción, si está abierta, se vuelve a leer.
- **Si prefieres dejarla fuera,** se quita la sección y nada más cambia.

## 8. Si cambia la cuenta con la pantalla abierta
Lo único que se escribe es el periodo.

- **El campo se crea de nuevo** al cambiar la persona (`@for` sobre una señal, como `CuentasPage.persona`), también al archivar y al cancelar. Se prueba con Ctrl+Z, Ctrl+Y y Ctrl+Mayús+Z.
- Se cierran los paneles, se borran las cargas, las acciones y los resultados, y se leen de nuevo. Una respuesta pedida por la persona anterior se descarta.
- **De administrador a lector, los guards no sacan a nadie de aquí,** porque la ruta es de los dos, a diferencia de Cuentas y Consultas. La página mira el correo **y** el permiso, y borra lo que un lector no debe ver.
- No se guarda nada nuevo en el navegador: sigue solo `docencia.ultimo`.

## Datos e interfaces
Rutas de la BD1 y la BD6, sin cambiarlas:

| Acción | Pedido |
|---|---|
| Lista | `GET /escenarios` |
| Borrar | `DELETE /escenarios/{id}?version=…&confirmar=true` → 204 |
| Archivar | `POST /historico/cargas` con `{escenarioId, version, periodo}` → 201 |
| Cargas | `GET /historico/cargas` |
| Quitar | `DELETE /historico/cargas/{carga}?confirmar=true` |
| Quién hizo qué | `GET /acciones` |

**Archivos nuevos** (`frontend/src/app/`)
- `escenarios/`: `pages/escenarios-page/`, `components/lista-escenarios/` (con los paneles de archivar y borrar), `components/cargas-archivadas/`, `components/acciones-hechas/`, `services/escenarios.service.ts`, `interfaces/` y `utils/casos.ts` (en qué caso está cada confirmación: funciones puras, con su prueba).
- `escenario/services/cargas.service.ts` y `escenario/interfaces/carga.ts`: `GET /historico/cargas`, que hoy está en `consultas/` y tiene aquí su segundo uso (A12).
- `escenario/interceptors/escenario.interceptor.ts`.

**Archivos que cambian:** `app.routes.ts`, `app.config.ts`, `app.ts` (salir usa el nuevo `EscenarioService.olvidar`), `escenario.service.ts`, `inicio-page`, `sin-escenario`, y en `consultas/` el texto y de dónde sale la lista de cargas.

`innerHTML` y `bypassSecurityTrust*`: ninguno. Todo texto va por interpolación.

## Funciones antiguas que cubre
Ninguna.

## Reglas y decisiones abiertas
- **Obligatorias:** nada cambia sin confirmar; un lector no ve acciones ni personas; `null` no es «sin archivar»; `accion_sin_registro` no se repite.
- **Pedido a la API (no frena):** el semestre de la planilla en `GET /escenarios` (SPEC escenarios-lista 3). Permitiría reconocer un escenario y proponer el periodo al archivar. Hoy, un periodo equivocado lo frena `periodo_no_calza`, pero solo si la planilla trae el semestre en el nombre de su hoja.
- **Límite:** que la fotografía está desactualizada se sabe al intentar archivar; la lista no lo trae.

## Criterios de aceptación

| # | Dado… | Entonces… |
|---|---|---|
| 1 | un lector sin escenario | desde Inicio llega a la lista y abre un horario; no ve acciones y no salen pedidos a `/historico` ni a `/acciones` |
| 2 | `archivado: null` | se dice que no se pudo leer el histórico, y ninguno sale como sin archivar |
| 3 | `ilegibles: 2` | se dice cuántos |
| 4 | «Borrar…», «Quitar…» o «Continuar» | no sale ningún pedido que cambie algo hasta confirmar; «Cancelar» no manda nada |
| 5 | cada caso de la sección 3 | salen sus frases y no las otras |
| 6 | un periodo con carga vigente | se avisa que se reemplaza; al terminar queda una sola vigente |
| 7 | un escenario sin predicción | se avisa antes y se archiva sin cifras |
| 8 | la fotografía desactualizada | no se archiva; se ve el mensaje y el enlace al horario |
| 9 | 409 `version_desactualizada` | se recarga, se pregunta de nuevo y el segundo pedido lleva la versión nueva, solo si se confirma |
| 10 | 500 `accion_sin_registro` | se ve el mensaje, se recarga y hay un solo pedido |
| 11 | se corta la conexión al borrar | se avisa que pudo hacerse, se recarga y no se repite |
| 12 | la carga anterior es de un escenario que no está en la lista | la confirmación de quitar lo advierte; si la lista no se leyó, no lo afirma |
| 13 | 404 en cualquier pantalla, también al exportar | se olvida `docencia.ultimo` y se llega a la lista con el aviso |
| 14 | un 404 atrasado de otro escenario | no pasa nada |
| 15 | otra persona entra en otra pestaña con el periodo escrito | el campo es otro, y deshacer o rehacer no lo devuelven |
| 16 | la cuenta pasa a lector con la pantalla abierta | desaparecen las acciones, las cargas y las personas |

## Verificación de punta a punta
En Chromium contra el servidor real, con carpetas temporales, cuentas `ejemplo.invalid` y planillas de `fixtures/`:
1. Importar dos escenarios. Abrir uno desde la lista.
2. Archivar uno y verlo en Consultas. Archivar de nuevo el mismo periodo: se avisa y queda una vigente.
3. Archivar uno sin predicción y otro con la fotografía desactualizada.
4. Quitar la carga vigente: el periodo sale de Consultas y la anterior no vuelve.
5. Cambiar un escenario en otra pestaña y borrarlo con la versión vieja: vuelve a preguntar. Confirmar.
6. Con ese escenario abierto en otra pestaña, seguir ahí: llega a la lista con el aviso. Su carga sigue en Consultas.
7. Un lector: ve la lista, abre un horario, no ve acciones, y `POST` y `DELETE` directos a la API le dan 403.
8. Dos personas en dos pestañas: el periodo escrito no vuelve con Ctrl+Z, Ctrl+Y ni Ctrl+Mayús+Z. Lo mismo tras cancelar y tras archivar.
9. Capturas a 1440×900, 1366×768 y 390 px.

`accion_sin_registro` y `archivado: null` no se provocan desde la app: el primero se prueba con respuestas simuladas, y el segundo, dañando la `datos.db` temporal.

Además, `npm test`, `npm run build`, `npx prettier --check src` y `python3 tools/revisar_documentos.py`.

## Entrega
Hecha el 2026-12-24.
- **Pruebas:** `npm test`, 747 pasan (antes, 705): 37 en `escenarios-page.spec.ts`, con la aplicación completa, y 5 en `casos.spec.ts`. `npm run build` sin avisos; `npx prettier --check src`.
- **De punta a punta** en Chromium, contra el servidor real (`app.sitio`), con carpetas temporales y `fixtures/importacion-a`: los 9 pasos de arriba. El lector recibe 403 en `DELETE /escenarios`, `POST`, `GET` y `DELETE /historico/cargas` y `GET /acciones`, y su pantalla no pide nada del histórico.
- **Alterando los archivos temporales:** la fotografía desactualizada (no se archiva y el enlace lleva a «Regenerar») y `datos.db` dañada (`archivado: null`). También exportar un escenario recién borrado.
- **Deshacer y rehacer:** tras cancelar y al cambiar la cuenta, Ctrl+Z, Ctrl+Y y Ctrl+Mayús+Z no devuelven el periodo.
- **Capturas** en `capturas/`, a 1440×900, 1366×768 y 390 px (esta, de la página entera). Nada se desborda y la cabecera sigue en una línea (46 px) en las dos de escritorio.

**Cambió respecto del plan**
- El segundo clic de un doble clic no confirma: la pregunta puede aparecer bajo el puntero.
- Si al recargar no se pueden leer las cargas, la confirmación de archivar lo dice y no deja seguir. Sin esto, afirmaba que el periodo no tenía carga.
- En la lista, el título de cada escenario es su fecha de importación, y el código va debajo.
- Si lo que se iba a cambiar desaparece al recargar: «Lo que ibas a cambiar ya no está. No se hizo nada.»

**Límites**
- `accion_sin_registro` y la conexión cortada se probaron solo con respuestas simuladas.
- La lista no se entera sola de lo que hace otra persona: para eso está «Actualizar». Si alguien archiva el mismo periodo entre la lectura y la confirmación, la API no lo frena; el resultado sí dice que se reemplazó una carga.
- Dos importaciones del mismo minuto se distinguen solo por el código.
- Sin comprobar: Safari, Firefox, un lector de pantalla real, muchos escenarios y el servidor publicado.

## Revisión

Hecha el 2026-12-24 en otro chat (`docs/progreso/2026-12-24-16p-revision.md`). Se probó el sitio completo (`app.sitio`) en Chromium, con carpetas temporales, `fixtures/importacion-a` y cuentas inventadas. **No se encontró cómo cambiar algo sin confirmar, ni cómo un lector vea acciones, cargas o personas.**

**Corregido, cada uno con una prueba que falla sin el arreglo.** Los tres se vieron en el navegador.
- **H1 (media). La pregunta para otro periodo traía el error del anterior.** Tras `periodo_no_calza`, corregir el periodo y «Continuar» mostraba «No se archivó. La planilla de este escenario es del periodo…» junto a «Sí, archivar», sin que se hubiera pedido nada. Ahora «Continuar» quita el error anterior.
- **H2 (media). Al reemplazar una carga cuyo escenario cambió después,** la pregunta decía que para volver a ella «habría que archivar de nuevo su escenario», y así no se recupera. Es el caso más común: archivar otra vez el mismo escenario. Se agregó la frase que ya usaba «Quitar» (sección 4).
- **H3 (baja). Con la lista sin poder releerse,** se afirmaba con datos de antes: «este escenario no se ha archivado» justo después de archivarlo, o «su escenario ya no está en la lista» de uno recién importado. «Cargas archivadas» ya lo evitaba. Ahora dice que no se sabe (secciones 3 y 4).

**Pruebas que faltaban:** el doble clic en «Sí, quitar la carga», y que «Atrás» no vuelva al escenario borrado. El código estaba bien.

**Cambiado después, con el visto bueno de Samuel Astudillo (2026-12-24)**
- Si no llega la confirmación, el aviso decía «…inténtalo de nuevo. Puede que se haya hecho: revisa la lista antes de repetirlo», y se contradecía. Ahora, en Escenarios y en Cuentas: «Se cortó la conexión o el servidor no respondió bien. Puede que…» (`sinConfirmacion`, en `escenario/utils/falla.ts`). No cambia al leer, donde sí se puede reintentar, ni si la respuesta no se reconoce: ahí sigue «Avisa al equipo de la app».

**Comprobado, sin cambios**
- **Confirmar:** doble clic real en «Borrar…», «Continuar» y «Sí, archivar», y Enter mantenido en «Borrar…» y en el periodo: nada sale sin confirmar, y al confirmar sale un solo pedido.
- **Lo que la sesión dejó sin comprobar:** deshacer y rehacer después de archivar con éxito no devuelven el periodo, tampoco al abrir otro panel. `accion_sin_registro` con el servidor real (un disparador en la `app.db` temporal) en las tres acciones: se hizo, un solo pedido. Conexión cortada con la acción hecha en el servidor, y servidor apagado: un solo pedido.
- **`version_desactualizada`** al borrar: recarga, vuelve a preguntar y borra solo con la segunda confirmación. **`archivado: null`** con `datos.db` dañada.
- **Cuentas:** otra persona administradora; el mismo correo de administrador a lector con un borrado en curso; un lector que confirma sin haberse enterado (403); salir y entrar en otra pestaña. No quedan paneles, personas ni cargas, la respuesta atrasada no se muestra y lo escrito no vuelve. Un lector solo pide la lista y la sesión.
- **`escenarioInterceptor`:** las cinco pantallas, exportar con el diálogo abierto (también como `Blob`), dos pestañas con escenarios distintos (cada una conserva u olvida el suyo) y «Atrás». Quien ya se fue a otra pantalla no vuelve a la lista.
- **Lo que se movió:** correr una consulta, exportar un Excel, Inicio y Profesores.
- **Teclado y anchos:** borrar solo con teclado, con el foco en el panel, el botón o el aviso según corresponda. Nada se desborda a 1440, 1366 y 390 px, con cada panel abierto.
- **Seguridad:** ningún `innerHTML` ni `bypassSecurityTrust*`; en el navegador, solo `docencia.ultimo`; las capturas no traen datos reales, direcciones ni metadatos.
- **Las pruebas detectan el error** en siete de ocho cambios al código, con las que se agregaron. El octavo, quitar el freno de la página a dos acciones a la vez, no se nota porque los botones tienen el suyo.

**Sin comprobar:** Safari, Firefox, un lector de pantalla real, un teléfono real, muchos escenarios y el servidor publicado.

**Verificado:** `npm test`, 752 pasan (antes, 747); `npm run build` sin avisos; `npx prettier --check src`; `python3 tools/revisar_documentos.py`. `backend/` no cambia.
