# SPEC — interfaz-importar: esqueleto de Angular y pantalla de importar

## Encargo
- Funcionalidad y responsable: proyecto de Angular y pantalla `/importar`. Equipo.
- Sesión de `docs/HOJA-DE-RUTA.md`: 16a · tipo interfaz.
- Tarjeta del tablero: [completar].
- Usuario, situación concreta y decisión que necesita tomar: la coordinación descargó la planilla como XLSX y la sube. Necesita saber si se cargó, qué quedó fuera y en qué celda está cada problema, para decidir si la corrige en la planilla y la vuelve a subir o si sigue así.
- Estado: revisado.
- Fecha y resultado de la revisión: 2026-12-15, 11 hallazgos (ver «Revisión»).

## Comportamiento actual y cambio solicitado
- [OBS] La app de Sheets no importa: `arrancar` (PF_App.html:240) pide los datos a la planilla abierta y `cargar` (l. 343) los dibuja. Si algo falla, `errorGeneral` (l. 339) reemplaza la semana por un texto. No informa celda por celda.
- [CONF Ignacio] La planilla se carga como XLSX, con un informe de validación (ARQUITECTURA A3, HANDOFF §9.1).
- Se conserva: el aspecto (paleta y tipografía de `PF_App.html`) y mostrar las fallas como texto escapado.
- Cambia: hay una pantalla propia para cargar (`/importar`, HANDOFF §9.3 [PROP]).
- Fuera de esta entrega: la semana y la barra de cifras (16b), la lista lateral y el detalle (16c), guardar lo importado en un escenario (13b), y el campo `siglas_con_guion` en la pantalla (se usa el valor por defecto de la API).

## Datos e interfaces
**Desde la 16b (2026-12-15):** la pantalla sube a `POST /escenarios/importar`, que además guarda lo importado (201 con `escenarioId`), y ofrece «Ver la semana». Las demás respuestas son las de esta tabla; un 500 o 503 con `mensaje` muestra ese texto. Ver specs/interfaz-semana.

- **Produce:** `POST /importar` (specs/importacion, «Salida» y «API»). **Consume:** `frontend/src/app/importar/`.
- **Envío:** `multipart/form-data` con el campo `archivo`.
- **Respuestas:**

| Respuesta | Qué trae | Qué muestra la pantalla |
|---|---|---|
| 200 | `cargada`, `informe`, `resumen` | «Planilla cargada», resumen e informe |
| 422 con `informe` | `informe.errores` | «No se cargó nada» y los errores que bloquean |
| 413 con `informe` | `informe.errores` (`archivo_demasiado_grande`) | «El archivo es demasiado grande» y el mensaje de la API |
| 413 sin `informe` (lo corta un proxy) | — | Lo mismo, con un mensaje propio |
| 422 de FastAPI (`{"detail": […]}`) u otra respuesta sin `informe` | — | Falla: la respuesta no es la esperada |
| Sin conexión o 5xx | — | Falla: qué revisar para reintentar |

- **Dirección de la API:** `src/environments/`, leída con el token `API_URL`. En desarrollo es `/api`, que el proxy de `ng serve` (`proxy.conf.json`) lleva a `http://127.0.0.1:8000`. En producción, `/api` [PROP] hasta que se decida D5.

### Pedidos a la 13b y a Despliegue (no se cambió el backend)
1. **CORS o mismo origen (D5).** El backend no envía cabeceras CORS. Si la interfaz se publica en otro origen (GitHub Pages), hay que permitir ese origen. Si va en el mismo servidor, hay que servir la API bajo `/api` o cambiar `environment.ts`.
2. **`escenarioId`.** `POST /importar` no guarda nada: para pasar de esta pantalla a la semana (16b), la 13b debe entregar el id con el mismo `informe` y `resumen`.
3. **413 de un proxy.** El límite del servidor web no debe ser menor que 15 MB, o el usuario no verá el mensaje de la API.
4. **`texto` de lo que falta (revisión, H11).** En `hoja_faltante` y `encabezado_faltante`, `texto` trae el nombre buscado y no un valor leído. Propuesta: dejarlo vacío, porque `mensaje` ya lo dice. **Hecho en la 13b (2026-12-15, equipo).**

## Funciones antiguas que cubre

| Función | Origen | Estado al cerrar |
|---|---|---|
| `errorGeneral` | PF_App.html:339 | portada (UI): los mensajes de falla de la pantalla |
| `esc` | PF_App.html:230 | no migrar: Angular escapa al interpolar |

`arrancar` y `cargar` siguen pendientes: necesitan el escenario de la 13b.

## Reglas y decisiones abiertas
Obligatorias:
- Los textos del informe vienen del archivo: solo interpolación de Angular, nunca `innerHTML` ni `bypassSecurityTrust*`.
- Sin cálculo ni validación de la planilla en el navegador. Solo se agrupan, filtran y cuentan los avisos recibidos. El límite de 15 MB lo decide la API.
- Solo datos inventados en pruebas y capturas.

Propuestas [PROP]:
- Los avisos se agrupan por hoja, en el orden en que cada una aparece en el informe, y dentro de ella en el orden del informe: así se corrigen recorriendo la planilla.
- Nombres de los niveles: `salto_fila` «Fila no cargada», `salto_clase` «Clase no cargada», `advertencia` «Para revisar».
- Un nivel desconocido se muestra tal cual, para no esconder avisos si la API agrega uno.
- Elegir otro archivo borra el informe anterior, para no confundir un informe con otro archivo.
- Los números llevan coma decimal y punto de miles (`es-CL`).

Abierta: D5 (dónde se publica la interfaz), del equipo.

## Criterios de aceptación
1. Dado `fixtures/importacion-a/planilla.xlsx`, cuando se importa, entonces se ve «Planilla cargada», el resumen (18 clases, 4 salas…), los 28 avisos con su hoja y celda, las filas por hoja y las 3 hojas no leídas.
2. Dado el informe anterior, cuando se elige «Clase no cargada», entonces quedan solo esos avisos y se ocultan las hojas sin ninguno.
3. Dado un archivo que no es XLSX o una planilla sin una hoja obligatoria, cuando se importa, entonces se ve «No se cargó nada» con cada error, y no se ve ningún resumen.
4. Dado un archivo de más de 15 MB, cuando se importa, entonces se ve «El archivo es demasiado grande» con el mensaje de la API.
5. **Caso límite:** dado un aviso cuyo texto es `<img src=x onerror=…>`, cuando se muestra, entonces se lee ese texto y no se crea ninguna imagen.
6. Dado el servidor apagado, cuando se importa, entonces se ve una falla que dice qué revisar y se puede reintentar.
7. Dado un ancho de 375 px, cuando se ve el informe, entonces la página no se desplaza hacia el lado.

## Verificación de punta a punta
1. En `backend/`: `.venv/Scripts/python -m uvicorn app.main:app`. En `frontend/`: `npm start`.
2. Abrir `http://localhost:4200`, elegir `fixtures/importacion-a/planilla.xlsx` e importar.
3. Comparar con «Informe esperado» de `fixtures/importacion-a/README.md`.
4. Repetir con un archivo que no sea XLSX (422) y con uno de más de 15 MB (413).

## Entrega
- **Código:** proyecto de Angular 22.3 en `frontend/` (TypeScript 6 y plantillas en modo estricto). Pantalla en `src/app/importar/`: `informe.ts` (contrato), `importar.service.ts` (HTTP → resultado), `importar.*` (elegir y subir) e `informe-vista.*` (informe). `backend/`, `legacy/` y `tools/` no cambiaron.
- **Pruebas:** `importar.spec.ts`, 20 (16 de la sesión y 4 de la revisión), con respuestas simuladas: 200, 422, 413, 413 sin informe, 422 de FastAPI, 500, sin conexión, filtro, formato de números y texto con HTML.
- **CI:** trabajo `frontend` de `pruebas.yml`, con Node 22 y 26. Ensayado en local con los dos; en GitHub corre desde que se subió la rama (resultado en el PR).
- **De punta a punta (2026-12-15):** criterios 1 a 4, 6 y 7 comprobados en el navegador con el backend real; el 5, en la prueba automática. Las celdas y cifras coinciden con el README del fixture.
- **Diferencias pendientes:** ninguna en las fechas: desde la 13b la API las entrega como `06-05-2026`. Las capturas son anteriores.
- **Revisó:** revisión independiente del 2026-12-15 (abajo).

## Revisión

**2026-12-15, revisión independiente (otro chat, sin memoria de la sesión).** La rama no tenía commits propios ni estaba en el remoto, así que `git diff main...HEAD` salía vacío: se revisó la copia de trabajo contra `main` (`1b3ac79`).

**Hallazgos**

| # | Severidad | Cómo reproducirlo | Qué se hizo |
|---|---|---|---|
| H1 | Media | Un XLSX con más de 2 000 000 de celdas en ALUMNOS da 413 con `hoja: "ALUMNOS"`. La pantalla descartaba la hoja (V-03) y aconsejaba borrar las hojas que la app no usa, que no cuentan para ese límite | **Corregido** con prueba previa: dice «Hoja ALUMNOS: …» y pide borrar lo que sobra en esa hoja. El consejo anterior queda para los 413 sin hoja |
| H2 | Media | Con teclado, Enter en «Importar planilla»: el botón se deshabilitaba al subir y el foco caía en `<body>` | **Corregido** con prueba previa: `aria-disabled` en vez de `disabled`; `importar()` ya ignoraba los clics mientras sube |
| H3 | Baja | El `codigo` de cada aviso no se mostraba en ninguna parte | **Corregido** con prueba previa: va en letra chica bajo el mensaje |
| H4 | Baja | En la aprobación no se mostraba `cursos` (AAA1001 pasa a 0,6 por el promedio con XAA1001, y no se decía), y un valor anterior de 0,604 se veía como 0,6 | **Corregido** con prueba previa: «Promedio de …» si hay más de un curso, y el valor anterior con todos sus decimales |
| H5 | Baja | Ante un 413 o una falla, el lector de pantalla solo recibía el título: el motivo y qué hacer quedaban fuera de `role="status"` | **Corregido** con prueba previa: el mensaje completo va dentro |
| H6 | Baja | `FIN100-1401   X` se veía con un solo espacio: HTML junta los espacios, que pueden ser el error | **Corregido** con prueba previa: `white-space: pre-wrap` en el valor leído |
| H7 | Baja | Al quitar el control de doble envío o el `role="status"`, las 16 pruebas seguían pasando | **Corregido:** pruebas nuevas para los dos |
| H8 | Baja | `@angular/forms` estaba en `package.json` y nadie lo usa | **Corregido:** se quitó, junto con lo que solo él traía |
| H9 | Documentación | El README decía 202 funciones y 1044 pruebas; son 204 y 1237 | **Corregido** |
| H10 | Documentación | Nada de la 16a está en un commit: ni el archivo de bloqueo ni el trabajo del CI han llegado a GitHub | **Corregido** después de la revisión: commit de la sesión con la revisión, rama subida y PR abierto. `PR-sesion-5.md`, de otra sesión, quedó fuera |
| H11 | Baja | Con una hoja que falta se lee «Valor leído: «ALUMNOS»», aunque no se leyó nada: la API pone en `texto` el nombre buscado (`hoja_faltante`, `encabezado_faltante`) | Sin cambio aquí: pedido 4 a la 13b, hecho el 2026-12-15 |

**Lo que se comprobó, por punto**
1. **Alcance:** `git diff --stat main -- backend legacy tools/paridad/esperados` vacío. Nada de la 16b ni la 16c.
2. **Contrato:** con el fixture, los 28 avisos (hoja, celda, mensaje, valor y nivel), su orden, los conteos de 8 hojas, las 3 no leídas y la aprobación se compararon por programa con el JSON. Faltaba lo de H1, H3 y H4.
3. **Resultados:** 200, 422 y 413 con el backend real; archivo vacío y no XLSX (422). Servidor apagado: el proxy da 502 y se ve la falla. Con un servidor falso: 500 (JSON y texto), 502 en HTML, 200 con HTML, con `null` y con JSON cortado, 422 de FastAPI, 413 en HTML y 404: siempre una falla legible. Tres clics seguidos envían una sola petición.
4. **Seguridad:** sin `innerHTML` ni parecidos, y sin enlaces armados con datos. Un XLSX con `<script>`, `<img onerror>` y `<a href="javascript:…">` en las celdas, una hoja llamada `<img src=x onerror=alert(1)>` y un archivo con un nombre así: todo se ve como texto y nada se ejecuta.
5. **Sin cálculo:** las cifras salen de `resumen` y `hojas`. Solo se cuentan los avisos recibidos, para el filtro. Sin `toFixed`; coma decimal con `DecimalPipe`.
6. **Configuración:** la dirección sale de `API_URL`; `127.0.0.1:8000` solo está en `proxy.conf.json`. Sin claves ni datos reales.
7. **Pruebas:** con el 422 roto falla 1; con el 413, 2; con el 5xx, 1; sin conexión, 1. Ver H7.
8. **CI:** `npm ci`, Node 22 y 26 como el trabajo `motor` (que no cambia), jsdom sin navegador. El filtro de `innerHTML` se probó con tres casos y los detecta. Al hacer la revisión todavía no corría en GitHub (H10).
9. **Dependencias:** `npm audit` sin vulnerabilidades, todo desde registry.npmjs.org, `strict` y `strictTemplates` activos, `node_modules`, `dist` y `.angular` ignorados. Ver H8.
10. **Uso:** etiqueta asociada al selector, foco visible, sin desplazamiento horizontal a 360 px (también con un nombre de archivo de 190 letras). 928 avisos se dibujan en 0,14 s y 8928 en 1,1 s. Ver H2 y H5.
11. **Punta a punta:** en local no hay CORS: `ng serve` lleva `/api` a `127.0.0.1:8000` sin el prefijo (`proxy.conf.json`), así que el navegador ve un solo origen.
12. **Documentación:** en una copia limpia, con Windows y Node 26: instalar el backend, `uvicorn`, `npm ci`, `npm test`, `npm run build` y `npm start` (en otro puerto, porque el 4200 estaba ocupado). INVENTARIO cuadra (537; `errorGeneral` y `esc`). La revisión no lo repitió con Node 22; se hizo después, desde una copia limpia del commit: `npm ci`, 20 pruebas y `npm run build`, con Node 22.24.

**Capturas** (datos inventados, después de las correcciones): [escritorio, avisos](capturas/escritorio-1280-avisos.jpg), [escritorio, conteos](capturas/escritorio-1280-conteos.jpg), [celular, avisos](capturas/celular-360-avisos.jpg), [celular, conteos](capturas/celular-360-conteos.jpg).

**Pregunta para el equipo**
1. Las fechas del valor leído se ven como `2026-02-03T00:00:00`, pero en la planilla se ven como «3-feb» o «5-6». ¿Se muestran como `03-02-2026`? Propuesta: sí, y que lo entregue la API en `texto`, para no interpretar datos en el navegador. **Respondida (2026-12-15, equipo):** sí, implementado en la 13b.
