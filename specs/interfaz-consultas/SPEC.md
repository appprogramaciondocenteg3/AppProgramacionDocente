# SPEC — interfaz-consultas: pantalla Consultas

## Encargo
- Funcionalidad y responsable: la pantalla donde un administrador escribe una consulta SQL sobre el histórico y ve las filas. Sofía.
- Sesión: **16l · Pantalla Consultas** (`docs/sesiones/16l.md`). Tipo: interfaz. Solo se toca `frontend/`.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: un administrador quiere saber, por ejemplo, qué salas se usaron más en un periodo, sin pedirle a nadie un informe.
- Estado: hecha el 2026-12-23. Sofía aprobó el plan antes del código. Lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: pendiente.

## Comportamiento actual y cambio solicitado
La app de Sheets no tiene nada parecido. Ignacio pidió un apartado donde se escribe la consulta en código y el resultado sale en una tabla [CONF Ignacio 2026-12-22, V-25]. La API ya está (BD1 y BD3); hoy solo se usa con `curl`.

**Mockup V4:** no dibuja esta pantalla. Se arma con su lenguaje, como Profesores (16i) y Cuentas (16o) [PROP].

**Fuera de esta entrega:** guardar y compartir consultas (BD4), la IA (16m), exportar o copiar la tabla, y archivar un escenario (Histórico 9, abajo).

## Datos e interfaces

| Para qué | Pedido | Qué se usa |
|---|---|---|
| Correr | `POST /historico/consola` con `{sql}` | `{columnas, filas, hayMas}`, o `{codigo, mensaje}` |
| Tablas y columnas | `GET /historico/esquema` | `vistas[]`: `nombre`, `queEs`, `columnas[]` con `nombre`, `queEs`, `unidad` |
| Periodos | `GET /historico/cargas` | De las que tienen `vigente`: `periodo`, `archivada`, `conPrediccion` |

El SQL va siempre en el cuerpo del pedido, nunca en la dirección de la página: puede traer un RUT.

Archivos nuevos, en `frontend/src/app/consultas/`:
- `pages/consultas-page/`: pide los datos y arma la pantalla.
- `components/`: `editor-consulta/` (texto, ejemplos y «Correr»), `tabla-resultado/` y `panel-esquema/`.
- `services/consultas.service.ts`: las tres rutas, y si hay una consulta corriendo.
- `utils/`: `ejemplos.ts` (periodo → SQL) y `valor.ts` (cómo se escribe una celda).
- `interfaces/consulta.ts`.

Archivos que cambian: `app.css` (la cabecera, con un enlace más), `shared/guards/sesion.guard.ts` (guard `paraConsultas`, con `puedeUsarConsultas`), `app.routes.ts` (`/consultas`, en `pantallas`), `app.html` (el enlace, antes de «Cuentas») y las dos pruebas que listan el menú y las rutas con sesión.

## La pantalla
1. **Cabecera:** título, etiqueta «Solo administradores» y los periodos archivados, cada uno con su fecha y si tiene predicción.
2. **Consulta:** elegir periodo y ejemplo, el texto y «Correr». Los errores salen debajo del botón.
3. **Tablas y columnas,** a la derecha: las vistas, plegadas; al abrir una, sus columnas, qué es cada una y su unidad. Bajo 1000 px va debajo de la consulta y parte plegado.
4. **Resultado,** a todo el ancho: el aviso de filas que faltan, la cuenta de filas y la tabla.

## Reglas y decisiones

### 1. Faltan filas (`hayMas`)
`hayMas` en `true` significa que la API cortó: por 5000 filas **o** por 5 MB. Por eso la pantalla no escribe «5000» fijo: dice cuántas llegaron.

- **Aviso ocre, encima de la tabla y siempre antes que ella:**
  > **Faltan filas.** Llegaron las primeras 5000 y la consulta tiene más. No cuentes ni sumes con esta tabla: pide la cuenta en la consulta, con `COUNT` o `SUM`, o agrega un filtro, como el periodo.
- **La cuenta de filas nunca parece un total.** Sin corte: «73 filas». Con corte: «Primeras 5000 filas · faltan más».
- **Al final de la última página,** en lugar de terminar sin más: «Aquí se cortó el resultado: faltan filas».
- El aviso no se puede cerrar y el lector de pantalla lo anuncia (`role="status"`).
- No se sugiere `LIMIT`: con él `hayMas` llega en `false` y el aviso desaparece, aunque sigan faltando filas.

**Límite:** si la persona escribe `LIMIT 100`, la API entrega 100 filas con `hayMas` en `false`, y la pantalla dice «100 filas». No lo adivina leyendo el SQL.

**Páginas de 200 filas** [PROP]. Dibujar 5000 filas de hasta 100 columnas son 500 000 celdas y congela el navegador. Se muestran de a 200, con «Anterior» y «Siguiente», en el orden en que llegaron: «Viendo de la 201 a la 400, de las 5000 que llegaron». No se pide nada de nuevo.

### 2. Mientras corre una consulta
- «Correr» pasa a «Corriendo…», no acepta otro clic ni Ctrl+Enter, y se lee: «Puede tardar unos 10 segundos. No se puede detener». No hay botón «Cancelar»: sería falso, porque la consulta sigue en el servidor.
- **El resultado anterior se borra al pulsar «Correr»,** para que nadie lo lea como el nuevo. El texto se puede seguir editando.
- **El bloqueo vive en el servicio, no en la página.** Si se va a Horario y se vuelve, el pedido sigue vivo y «Correr» dice «Esperando la consulta anterior…». Al llegar la respuesta se libera; sus filas se descartan, porque la página que las pidió ya no está.
- **Si el texto cambió después de correr,** sobre la tabla se lee: «Cambiaste la consulta: esta tabla es de la anterior» [PROP].
- Los errores se muestran con el `mensaje` de la API, sin distinguir por código, y el texto escrito se conserva. `consola_ocupada` (409) es uno más: no se reintenta solo.
- **Sin respuesta** (se cortó la red): no se sabe si sigue corriendo. Se libera «Correr» y se agrega: «La consulta puede seguir corriendo unos segundos en el servidor. Espera antes de repetirla» [PROP].

**Límite:** al recargar (F5) o abrir otra pestaña, la página no sabe que hay una corriendo y deja mandar otra. Ahí frena la API, que acepta 3 a la vez.

### 3. La tabla
- **Por posición.** Encabezados y celdas se recorren con su índice (`track $index`); nunca se arma un objeto por nombre de columna. Dos columnas `bloque` salen las dos, cada una con lo suyo.
- **`null` se escribe «sin dato»,** en gris y cursiva. Un 0 se escribe «0». Un texto vacío se escribe «(vacío)», con el mismo estilo: es otra cosa que un dato que falta [PROP].
- **Números** [PROP]: coma decimal, sin punto de miles (la consola no sabe si es una cifra o un identificador) y sin redondear a la vista: los enteros van completos y los decimales, con hasta 15 cifras significativas, para que no salga 0,30000000000000004. No sirve `| cifra`, que deja un decimal. Alineados a la derecha.
- **Texto:** tal como llega, con la interpolación de Angular. Un entero enorme, un BLOB o `Inf` ya vienen como texto desde la API.
- **Una celda larga** (hasta 100 KB) se parte en líneas y tiene alto máximo, con su propio desplazamiento. La tabla se desplaza dentro de su marco, con los encabezados fijos: la página no se desborda.
- **Sin cálculo:** los encabezados no son botones. No se ordena, filtra ni suma: eso se escribe en la consulta. Lo único que se cuenta es cuántas filas llegaron.
- Con cero filas: «La consulta no encontró filas», con los nombres de las columnas.

### 4. Si cambia la cuenta con la pantalla abierta
Angular no vuelve a crear la página cuando otra persona administradora entra en otra pestaña (16o, H1). Cuando cambia `SesionService.actual()?.correo`, también a «nadie», se borra de inmediato:
- el SQL escrito y el que se corrió;
- las filas, las columnas, `hayMas`, la página en que iba y el error;
- el ejemplo y el periodo elegidos, y la confirmación pendiente de reemplazar.

Si quien entró puede ver la pantalla, se leen de nuevo los periodos. El esquema se queda: no trae datos ni depende de la cuenta. A un lector lo sacan los guards.

**Una consulta en curso de la persona anterior** no se corta, porque en el servidor sigue. Su respuesta se descarta sin mostrarla y «Correr» espera hasta que llegue. Aquí se aparta de `cuentas-page.ts`, que deja de esperar el pedido.

**Nada queda en el navegador:**
- Ni `localStorage`, ni `sessionStorage`, ni la dirección, ni la consola. Las filas viven solo en la página y se pierden al salir de ella.
- El campo lleva `autocomplete="off"`, para que el navegador no restaure lo escrito al recargar, y `spellcheck="false"`, porque algunos correctores envían el texto a un servidor externo y el SQL puede traer un RUT.

### 5. Los ejemplos
Son las consultas de specs/historico-base, sección 2, que la API ya puede responder. A cada una se le agrega el filtro del periodo:

| Ejemplo | Consulta | Filtro que se agrega | Nota en la pantalla |
|---|---|---|---|
| Alumnos predichos por asignatura | 3a | `a.periodo IN ('2027-1')` | Necesita predicción |
| Alumnos predichos por paralelo | 3b | `q.periodo IN ('2027-1')` | Necesita predicción |
| Asignaturas y horas de cada profesor | 4 | `cp.periodo IN ('2027-1')` | Horas semanales; «sin dato» si no se fijaron las horas por bloque |
| Salas más usadas | 5a | `s.periodo IN ('2027-1')` | |
| Bloques más usados | 5b | `b.periodo IN ('2027-1')` | |
| Salas y bloques libres | 5c | `b.periodo IN ('2027-1')` | No cuenta la clave protegida |

- **Va `IN (…)` y no `=`** para comparar periodos sin reescribir nada: «Para comparar, agrega otro: `IN ('2026-2', '2027-1')`».
- El periodo se elige de los archivados y parte en el más nuevo. Sale de la API, que solo acepta `AAAA-1` y `AAAA-2`; aun así, uno con otra forma no se pone en el SQL.
- **Elegir un ejemplo lo escribe, no lo corre** [PROP]. Si hay algo escrito que no es un ejemplo intacto, antes pregunta: «¿Reemplazar lo que escribiste?».
- Al cambiar el periodo, un ejemplo intacto se actualiza; un texto editado no se toca.
- Si el periodo se archivó sin predicción, 3a y 3b avisan que saldrán sin filas.
- **Sin periodos archivados** no se ofrecen ejemplos: «Todavía no hay periodos archivados». El esquema y la consola siguen disponibles.
- Los ejemplos 1, 2 y 6 de Ignacio, y los alumnos reales del 3, esperan a la BD2: no se muestran.

Comprobado antes de escribir código, con un servidor de prueba y `importacion-a` archivada en 2027-1: los seis, con su filtro, dan las mismas filas que sin él (5, 6, 7, 3, 32 y 73), y ninguna para otro periodo.

### Obligatorias
- [CONF Ignacio, A7 y V-25] Solo administradores. Un lector no ve el enlace y `/consultas` lo lleva a Inicio. La que niega es la API.
- [V-26] Nada de la tabla se guarda en el navegador.
- [CLAUDE.md] Nada de `innerHTML` ni `bypassSecurityTrust*`; sin cálculo en el navegador (A12).

### Archivar un escenario (Histórico 9)
**No va en esta pantalla:** lo decidió Sofía el 2026-12-23, al revisar el plan. Va en una sesión propia, que todavía no tiene ficha. Esta pantalla solo lee, y archivar reemplaza la carga vigente del periodo sin que haya cómo quitarla (specs/historico-base, pregunta 2). Mientras tanto se archiva por la API.

## Funciones antiguas que cubre
Ninguna fila de `docs/INVENTARIO.md`.

## Criterios de aceptación

| # | Dado… cuando… | Entonces… |
|---|---|---|
| C1 | un administrador corre un ejemplo | ve las columnas y las filas en el orden de la API, y cuántas son |
| C2 | la respuesta trae `hayMas: true` | el aviso va antes de la tabla, la cuenta dice «Primeras N», y la última página dice que se cortó |
| C3 | llegan justo 5000 filas con `hayMas: false` | no hay aviso y dice «5000 filas» |
| C4 | hay una consulta corriendo y pulsa «Correr» o Ctrl+Enter | sale un solo pedido |
| C5 | hay una corriendo, va a Horario y vuelve | «Correr» sigue bloqueado hasta que llegue la respuesta, y sus filas no se muestran |
| C6 | dos columnas se llaman igual | salen las dos, cada una con su valor |
| C7 | una fila trae `null`, `0` y `''` | «sin dato», «0» y «(vacío)» |
| C8 | un valor es `<img src=x onerror=…>` | se lee como texto y no crea ningún elemento |
| C9 | la API responde un error | se ve su `mensaje`, no queda la tabla anterior y el texto se conserva |
| C10 | otra persona administradora entra en otra pestaña | no quedan ni el SQL ni las filas, y una respuesta atrasada no aparece |
| C11 | la sesión termina con filas a la vista | las filas se borran |
| C12 | corre una consulta | `localStorage`, `sessionStorage` y la dirección quedan igual que antes |
| C13 | elige un ejemplo con el periodo 2027-1 | el SQL trae `IN ('2027-1')` y no se corre solo |
| C14 | hay texto propio y elige un ejemplo | pregunta antes de reemplazarlo |
| C15 | un lector abre `/consultas` | llega a Inicio, no ve el enlace, y la API le da 403 |

## Verificación de punta a punta
Con el sitio completo (`app.sitio`), Chromium, carpetas temporales, cuentas `ejemplo.invalid` y `fixtures/importacion-a/planilla.xlsx`, con predicción y archivada en 2027-1 por la API:
1. Entrar como administrador, abrir «Consultas» y ver el periodo y las tablas.
2. **Válida:** los seis ejemplos. Las filas calzan con lo que responde la API; «Salas y bloques libres» da 73.
3. **Rechazada:** `SELECT * FROM sqlite_master`. Se ve el mensaje y la tabla anterior ya no está.
4. **Con `hayMas`:** `SELECT a.bloque, b.bloque, c.columna, d.columna FROM bloques a, bloques b, salas c, salas d`. Llegan 5000 filas, con dos pares de columnas del mismo nombre, y el aviso se ve.
5. **Larga:** un CTE sin fin. «Correr» queda bloqueado unos 10 segundos, también al ir a Horario y volver; después, el mensaje de `tiempo_agotado`.
6. En otra pestaña entra otra persona administradora: el SQL y las filas desaparecen.
7. **Lector,** en otro navegador: no ve el enlace, `/consultas` lo lleva a Inicio y las tres rutas le dan 403.
8. Buscar lo escrito y las filas en `localStorage`, `sessionStorage` y la dirección: no están.
9. Capturas a 1440×900, 1366×768 y 390 px: con un resultado, con el aviso y con un error. Se revisa que la cabecera siga en una línea con un enlace más.

Además, `npm test`, `npm run build`, `npx prettier --check src` y `python3 tools/revisar_documentos.py`.

## Entrega
Hecha el 2026-12-23.
- **Pruebas:** `npm test`, 656 pasan (antes, 598). Nuevas: `consultas-page.spec.ts` (35, con la aplicación completa: menú, guards y pantalla), `valor.spec.ts` y `ejemplos.spec.ts`. `npm run build` sin avisos; `npx prettier --check src`.
- **De punta a punta** en Chromium, con el sitio completo: el recorrido de arriba, entero, y además un segundo periodo (2026-2) sin predicción. La consulta sin fin tomó 10,1 s; yendo a Inicio y volviendo mientras corría, salió un solo pedido. Se fue a Inicio y no a Horario: para el bloqueo es lo mismo. El SQL no aparece en el registro del servidor.
- **Capturas** en `capturas/`, a 1440×900, 1366×768 y 390 px, de la página entera: al entrar, con un resultado, con un error y con filas que faltan. Ninguna se desborda.

**Corregido al probarla en el navegador**
- A 1366×768 el aviso «Faltan filas» quedaba bajo el borde de la pantalla: la página se movía antes de dibujar la tabla. Ahora queda a la vista en los tres anchos.
- La tabla se estiraba a todo el ancho y los números quedaban lejos de su encabezado.
- Con el enlace nuevo y un correo largo, la cabecera pasaba a dos líneas a 1366 px. Se juntaron los enlaces entre 701 y 1439 px.

**Límites**
- Al recargar o en otra pestaña se puede mandar otra consulta mientras corre la primera (sección 2).
- A 1300 px o menos, con un correo largo, la cabecera va en dos líneas; antes de esta sesión cabía en una.
- Lo escrito se pierde al salir de la pantalla: guardar consultas es la BD4.
- Sin comprobar: Safari y Firefox, un lector de pantalla real, una planilla real y el servidor publicado.
- Revisión independiente: pendiente, en otro chat.
