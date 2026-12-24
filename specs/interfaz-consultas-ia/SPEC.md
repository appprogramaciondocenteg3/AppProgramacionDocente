# SPEC — interfaz-consultas-ia: la IA en la pantalla Consultas

## Encargo
- Funcionalidad y responsable: un administrador escribe una pregunta y recibe un script SQL en el editor de la pantalla Consultas. Felipe.
- Sesión: **16m · La IA en la pantalla Consultas** (`docs/sesiones/16m.md`). Tipo: interfaz. Solo se toca `frontend/`.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un administrador que no escribe SQL quiere saber, por ejemplo, qué salas se usaron más.
- Estado: hecha el 2026-12-24. Felipe aprobó el plan antes del código. Lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: 2026-12-24, un defecto corregido (medio). Ver «Revisión».

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido. Ignacio pidió que el chatbot entregue el código de la consulta y que la persona la corra [CONF Ignacio 2026-12-22, V-25]. La API (BD5) y la consola (16l) ya están. El mockup V4 no dibuja esta parte: se arma con el lenguaje de la pantalla Consultas [PROP].

El arreglo de Cuentas de esta sesión va en specs/interfaz-cuentas, «Revisión».

## Datos e interfaces
`POST /historico/ia` con `{pregunta}` responde `{sql, aviso}`, donde `aviso` es `null` o `{codigo, mensaje}`; los errores traen `{codigo, mensaje}` (specs/historico-ia). La pregunta va en el cuerpo, nunca en la dirección de la página.

En `frontend/src/app/`:
- Nuevo `consultas/components/pregunta-ia/`: el texto, el campo, la espera, el error y el script pendiente. Solo `input`, `model` y `output`.
- `consultas/services/consultas.service.ts`: `preguntar(pregunta)` y la señal `preguntando`. Comparte con `correr` el patrón de `AsyncSubject`, `timeout` y `finalize`, en una función privada. Valida la forma de `{sql, aviso}`.
- `consultas/interfaces/consulta.ts`: `ScriptIa {sql, aviso: Falla | null}`.
- `consultas/pages/consultas-page/`: estado, turno propio de la pregunta, `empezarDeNuevo`, y el componente nuevo dentro del `@for` de `persona`.
- `consultas/components/editor-consulta/`: la nota del script; `intacto` legible desde la página, para saber si hay un ejemplo sin tocar; y la confirmación de un ejemplo se cierra si el texto cambia desde afuera.
- `consultas-page.spec.ts`: casos C1 a C10, y sus selectores de «Correr» acotados al editor, porque habrá dos botones de envío.

## 1. Qué dice el texto junto al campo

En la tarjeta de la consulta, sobre los ejemplos y el editor. Siempre a la vista (ni plegado ni en un `title`) y unido al campo con `aria-describedby`:

> **Pídele el script a la IA**
> Escribe qué quieres saber. La IA (Claude, de Anthropic) te entrega un script SQL; no lo corre.
>
> **Qué sale del servidor hacia Anthropic:** tu pregunta y la estructura de la base (las tablas, sus columnas y qué es cada una). Nunca las filas.
> **No escribas un RUT.** Un nombre que escribas en la pregunta **sí sale** del servidor.
> Cada pregunta va sola: la IA no recuerda la anterior.
>
> [campo: «Tu pregunta»]  [Pedir el script]

El campo lleva `autocomplete="off"` y `spellcheck="false"`: algunos correctores mandan el texto a otro servidor. La pantalla no busca RUT ni cuenta caracteres: lo decide la API.

## 2. Cómo se muestra el script, con aviso y sin aviso

El script va al editor, completo y editable, **sin correrse**. El foco pasa al editor. Entre la etiqueta del editor y el texto aparece una nota:

| Respuesta | Nota |
|---|---|
| `aviso: null` | «**Script de la IA.** No se corre solo: léelo antes de pulsar «Correr». El comentario del principio dice qué muestra y qué supuso. Que el script corra no significa que responda bien tu pregunta.» |
| con `aviso` | Lo mismo y, en ocre: «**Aviso sobre el script que entregó la IA:** {mensaje de la API}» |

- `null` **nunca** se muestra como «revisado», «correcto» ni con un visto verde.
- El aviso no se cierra y sigue mientras se corrige el script, y también con el resultado a la vista: el de las tablas internas (`t_…`) corre bien, pero con cifras repetidas. Por eso dice «el script que entregó la IA»: sigue siendo cierto después de editarlo.
- La nota se va si se vacía el editor, se elige un ejemplo o llega otro script. Si el texto borrado vuelve tal cual (Ctrl+Z, o cortar y pegar), vuelve con su nota (revisión, H1).
- Si bajo «Correr» había un error de una consulta anterior, se borra al poner el script: no es de él.

**Límite:** si la persona pega encima otra consulta sin vaciar antes el editor, la nota sigue. Por eso habla del script «que entregó la IA» y no de lo que hay en el editor.

## 3. Mientras espera

- El botón dice «Esperando a la IA…» y no acepta otro clic. La pregunta queda de solo lectura, para que el script que llegue sea el de la pregunta que se ve [PROP].
- Se lee: «Puede tardar hasta unos 75 segundos. No se puede detener ni mandar otra pregunta mientras tanto. Si sales de esta pantalla o cierras la página, el pedido sigue, se cobra igual y el script se pierde.»
- No hay «Cancelar»: sería falso.
- La consola sigue libre: se puede escribir y correr otra consulta mientras tanto.
- **El bloqueo vive en `ConsultasService`,** como el de «Correr»: al ir a Horario y volver dice «Esperando la pregunta anterior…», y esa respuesta se descarta.
- **Sin respuesta** (red cortada, o 120 segundos, `ESPERA_MAXIMA`): se libera y al mensaje se agrega «Puede que la pregunta se haya cobrado igual: espera un momento antes de repetirla.» No se reintenta solo.
- No hay atajo de teclado para enviar: cada pregunta cuesta plata [PROP].

**Límite:** al recargar o en otra pestaña la página no sabe que hay una en curso. Ahí frenan la API (2 a la vez) y el tope de gasto.

## 4. Si el script reemplazaría algo escrito

Se mira **cuando llega** el script, no cuando se pide: en 75 segundos se puede escribir algo.

| En el editor hay | Qué pasa |
|---|---|
| nada, un ejemplo intacto o un script de la IA sin tocar | se pone directo |
| algo escrito o editado por la persona | el editor no se toca, y se pregunta |

La pregunta sale bajo el campo de la IA, **con el script a la vista** (solo lectura) y su aviso, para leerlo antes de decidir:

> **El script está listo. ¿Reemplazar lo que escribiste en el editor?** [Reemplazar] [Conservar lo mío]

- **Reemplazar:** pone el script en el editor, con su nota; el foco va al editor.
- **Conservar lo mío:** el editor queda igual y el script sigue ahí, plegado, con «Ponerlo en el editor». Ya se pagó: no se bota [PROP]. Se va con la siguiente respuesta, al salir o si cambia la cuenta.
- Elegir un ejemplo sobre un script de la IA pregunta antes, como hoy con cualquier texto.

## 5. Los errores

Bajo el botón de la pregunta, en rojo y con `role="alert"`, con el `mensaje` de la API tal cual. **Con ninguno se borran la pregunta, el editor, el resultado ni un script anterior.** «Correr» sigue funcionando.

| Caso | Qué se lee |
|---|---|
| Tope (`ia_tope_alcanzado`) | «Se alcanzó el tope de gasto de la IA de este mes (US$10). Se puede preguntar de nuevo desde el 1 de enero. La consola funciona igual.» |
| Sin configurar (`ia_sin_configurar`) | «La IA no está configurada en el servidor: falta la llave. La consola funciona igual.» |
| Llave rechazada (`ia_llave_rechazada`) | «Claude no aceptó la llave del servidor. Hay que revisarla o poner otra. La consola funciona igual.» |
| Pregunta con RUT (`pregunta_con_rut`) | «La pregunta parece traer un RUT y no se envió. Quítalo y pregunta de otra forma; el RUT puedes escribirlo tú en el script.» |
| `ia_sin_script`, `ia_ocupada`, `ia_no_disponible`, pregunta vacía o larga | Su mensaje, igual |

No se distingue por código, y el botón no queda bloqueado después de un error: si ya se puede preguntar lo dice la API. El error se va al mandar otra pregunta.

## 6. Si cambia la cuenta

`ConsultasPage.empezarDeNuevo` borra también la pregunta, el script pendiente, la nota y el error, y descarta la respuesta en curso. El campo **se crea de nuevo** (dentro del `@for` de `persona`), para que Ctrl+Z no devuelva nada. Quien entra no puede preguntar hasta que termine el pedido anterior.

## 7. Obligatorias
- [CONF Ignacio, V-25] Solo administradores (guard `paraConsultas`, ya hecho). El script nunca se corre solo.
- Nada en `localStorage`, `sessionStorage`, la dirección ni la consola. Nada de `innerHTML` ni `bypassSecurityTrust*`.
- Ningún pedido a la API de verdad.

**Fuera de alcance:** guardar preguntas o scripts (BD4), conversar con la IA, mostrar lo gastado (la API no lo entrega).

## 8. Criterios de aceptación

| # | Dado… cuando… | Entonces… |
|---|---|---|
| C1 | llega un script con el editor vacío | está en el editor, con la nota, y no salió ningún pedido a `/consola` |
| C2 | llega con `aviso` | el mismo script y el `mensaje` al lado; sigue al editar y al correr |
| C3 | llega con `aviso: null` | la nota dice que correr no es responder bien |
| C4 | espera y pulsa otra vez, o sale y vuelve | un solo pedido; la respuesta atrasada no aparece |
| C5 | escribe en el editor mientras espera | pregunta antes; el script se puede leer |
| C6 | «Conservar lo mío» | el editor queda igual y el script se puede poner después |
| C7 | cada error de la sección 5 | se ve su mensaje; la pregunta y el editor siguen |
| C8 | el servidor no contesta | a los 120 s se libera y dice que pudo cobrarse |
| C9 | entra otra persona administradora | la pregunta no está, el campo es otro y la respuesta en curso no aparece |
| C10 | el script trae `<img onerror=…>` | se lee como texto |
| C11 | un lector abre `/consultas` | llega a Inicio (ya probado en la 16l) |

## Funciones antiguas que cubre
Ninguna fila de `docs/INVENTARIO.md`.

## Verificación de punta a punta
En Chromium, con `tests/servidor_ia_simulada.py` y `npm start`:
1. Una pregunta normal: el script llega al editor y no se corre; «Correr» muestra las filas.
2. «roto» e «interna»: el script con su aviso. «egresaron», «caída» y un RUT inventado: el error, con la pregunta y el editor intactos.
3. Escribir en el editor mientras espera: conservar, y después poner el script.
4. Salir y volver mientras espera: sigue bloqueado y el script no aparece.
5. Entra otra persona administradora en otra pestaña: la pregunta no está, y Ctrl+Z y Ctrl+Mayús+Z no la devuelven.
6. Tope alcanzado, sin configurar y llave rechazada: ese servidor no los provoca; se levantan las mismas piezas con `IA_TOPE_USD=0`, sin llave y con un proveedor simulado que la rechaza.
7. Capturas a 1440×900, 1366×768 y 390 px.

Además, `npm test`, `npm run build`, `npx prettier --check src` y `python3 tools/revisar_documentos.py`.

## Entrega
Hecha el 2026-12-24.
- **Pruebas:** `npm test`, 699 pasan (antes, 672): 2 de Cuentas y 25 de la IA, en `consultas-page.spec.ts`, con la aplicación completa. `npm run build` sin avisos; `npx prettier --check src`.
- **De punta a punta** en Chromium, contra `tests/servidor_ia_simulada.py`: el recorrido de arriba, entero, y un lector (llega a Inicio; la ruta le da 403). Al llegar el script no sale ningún pedido a `/historico/consola`. Con el tope, sin llave y con la llave rechazada, «Correr» sigue funcionando.
- **Capturas** en `capturas/`: al entrar, esperando, con aviso, la pregunta de reemplazo y un error, a 1440×900, 1366×768 y 390 px (esta, de la página entera). Ninguna se desborda.

**Cambió respecto del plan**
- La nota dice «No se corre solo» y no «sin correr»: sigue a la vista después de pulsar «Correr», y ahí «sin correr» era falso.
- «Pedir el script» no es verde lleno: el botón principal de la pantalla sigue siendo «Correr».
- La confirmación de un ejemplo dice «lo que hay en el editor» y no «lo que escribiste»: ahora puede ser un script de la IA.

**Corregido al probarla en el navegador**
- A 1440×900 el script quedaba cortado por el borde de la pantalla. Ahora se ven juntos la nota, el script y «Correr», en los tres anchos.
- A 390 px, un script por poner en el editor ensanchaba la página 280 px.

**Límites**
- Los de las secciones 2 y 3: la nota si se pega otra consulta encima, y otra pestaña o recargar mientras espera.
- Si una consulta estaba corriendo al llegar el script y termina con error, ese error sale bajo el script nuevo. Pasa lo mismo desde la 16l al editar mientras corre.
- Sin comprobar: la API de verdad, una espera real de 75 segundos (la simulada tarda 2; los 120 se prueban con el reloj adelantado), Safari y Firefox, un lector de pantalla real y el servidor publicado.
- Revisión independiente: hecha, abajo. Las cifras de esta sección son de antes de ella.

## Revisión

Hecha el 2026-12-24 en otro chat (`docs/progreso/2026-12-24-16m-revision.md`), sobre los tres commits, en Chromium con la IA simulada y datos inventados. La firma Felipe, que también hizo la sesión. **El script nunca se corre solo, ningún error borra nada y «Rehacer» no devuelve una contraseña.** El aviso de un script sí podía perderse.

**Corregido, con su prueba**
- **H1 (media). El script volvía al editor sin su aviso.** Al borrar todo y pulsar Ctrl+Z, o al cortar y pegar, el script de la IA quedaba a la vista sin la nota ni el aviso, y el siguiente se comparaba con él como si lo hubiera escrito la persona. Ahora, si vuelve justo el texto que se borró, vuelve con su nota (`ConsultasPage.borrado`); se olvida si cambia la cuenta.

**Comprobado, sin cambios**
- **No se corre solo:** ningún pedido a `/historico/consola` al llegar, al reemplazar ni al ponerlo después. Pregunta antes si hay algo escrito, y no sobre un ejemplo o un script sin tocar.
- **Errores:** «egresaron», «caída», un RUT inventado, la pregunta vacía, el tope, sin llave y la llave rechazada. La pregunta y el editor siguen, y «Correr» funciona después del tope, sin llave y con la llave rechazada.
- **Una a la vez:** doble clic, otro clic y Enter mandan un solo pedido, con una espera de 6 segundos; tampoco sale otro al ir a Horario y volver, y ese script no aparece.
- **Qué sale:** `backend/app/historico/pregunta.py` arma el pedido con reglas fijas, la descripción de las vistas y la pregunta; no recibe la base. El texto de la pantalla dice lo mismo.
- **Nada en el navegador:** `localStorage` y `sessionStorage` vacíos, la dirección sin la pregunta, y ningún `innerHTML` ni `bypassSecurityTrust*`.
- **Cambio de cuenta,** con dos administradores en dos pestañas: Ctrl+Z, Ctrl+Y y Ctrl+Mayús+Z en cada campo de Cuentas y de Consultas, también después de «Crear la cuenta», y en «Contraseña nueva» al cancelar, al guardar y al cambiar la cuenta. No vuelve nada. Con el arreglo quitado, el mismo recorrido sí ve volver la contraseña y el SQL.
- **`CampoContrasena` sin `limpiar()`:** el ingreso (contraseña mala, «Mostrar», entrar) y el cambio de contraseña (distintas, actual incorrecta, guardar) siguen igual, con el foco donde corresponde.
- **Anchos:** Consultas (al entrar, esperando, con aviso, por reemplazar y con error) y Cuentas, a 1440×900, 1366×768 y 390 px, sin desborde. La pregunta «¿Reemplazar…?» queda a la vista aunque se esté escribiendo en el editor.
- **Pruebas:** 12 cambios al código, de a uno; 11 hacen fallar alguna. El otro es un resguardo repetido: el bloqueo está en la página y en el componente.

**Sin cambiar**
- Después de reemplazar algo tecleado, Ctrl+Mayús+Z pega el texto anterior al final del script. Pasa igual con los ejemplos desde la 16l; se ve en el editor.
- Si se vacía el editor con un script por poner, sigue diciendo «lo que escribiste».

**Fuera de este cambio**
- **«Cambiar la contraseña» (`ingreso/pages/contrasena-page`, Sesión 16k) conserva lo escrito si cambia la cuenta:** con otra persona ya dentro, desde otra pestaña, siguen en los campos las contraseñas que escribía la anterior, y «Mostrar» las deja leer. Hay que crear de nuevo el formulario, como en Cuentas.

**Sin comprobar:** la API de verdad, Safari, Firefox, un lector de pantalla real y el servidor publicado.

**Verificado:** `npm test`, 701 pasan (antes, 699); `npm run build` sin avisos; `npx prettier --check src`; `python3 tools/revisar_documentos.py`. `backend/` no cambia.
