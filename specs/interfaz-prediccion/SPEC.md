# SPEC — interfaz-prediccion: parámetros de la predicción, generarla de nuevo y ver su resultado

## Encargo
- Funcionalidad y responsable: pantalla `/prediccion`. Samuel, con Claude Code.
- Sesión: **16h** (ficha en `docs/sesiones/16h.md`), tipo interfaz. Se siguió la ficha ampliada del commit `44a9bf2` (rama `claude/dreamy-babbage-yohuox`), que al empezar no estaba en `main`; no contradice a la de `main`, la detalla.
- Usuario, situación y decisión: la coordinación ya importó la planilla. Antes de mirar los choques, dice cuántos alumnos nuevos espera y qué semestre se predice, genera la predicción y revisa la demanda de cada asignatura. Si algo no calza, cambia un parámetro y la genera otra vez.
- Estado: acordada (plan aprobado por Samuel el 2026-12-16). Lo marcado [PROP] es propuesta. Con revisión independiente (abajo, «Revisión»).
- Fecha: 2026-12-16.

## Comportamiento actual y cambio solicitado
**Hoy [OBS].** En la app de Sheets, `ParametrosPrediccion.gs › abrirPrediccion` abre una ventana con los 11 parámetros guardados; «Ejecutar predicción» los guarda (`guardarParametrosPrediccion`), corre `ejecutarPrediccion_` y muestra el texto del resumen. Los totales G:K y la matriz quedan en la hoja PREDICCION. En la web, `/horario` genera la predicción con los parámetros guardados y no deja cambiarlos.

**Cambio.** Una ruta nueva, `/prediccion?escenario=<id>`, con el orden de la pantalla «Predicción» del mockup V4 (A13): parámetros, opciones avanzadas plegadas, avance y resultado. «Generar predicción» de `/horario` no cambia.

**Fuera de alcance:** `backend/`; el estado de la fotografía en la franja (16d); lo que la API no entrega (abajo, «Pedidos a la API»).

## Datos e interfaces
Solo `frontend/`. Funcionalidad nueva, `src/app/prediccion/` (A12):

| Archivo | Qué hace |
|---|---|
| `pages/prediccion-page/` | Lee `?escenario`, pide, genera y arma la pantalla |
| `components/formulario-parametros/` | Los campos. Recibe los valores, el error y si está generando; avisa al enviar |
| `components/campo-numero/` | Un número escrito como texto, con su ayuda y su error |
| `components/matriz-demanda/` | La tabla: etiquetas, totales G:K y matriz |
| `utils/parametros.ts` | La lista de campos, el paso de la API al formulario y a qué campo corresponde un error |

Fuera de `prediccion/`: la ruta en `app.routes.ts`; los tipos en `escenario/interfaces/escenario.ts`; `leerPrediccion(id)` y el tercer argumento, opcional, de `predecir(id, version, parametros?)` en `EscenarioService`; y un enlace en `horario-page.html`.

API (13b, specs/escenario), sin cambios:
- `GET /escenarios/{id}/prediccion` → `{escenarioId, version, parametros, prediccion}`. `parametros` son los de la última predicción o, si no hay, los de defecto. `prediccion` es `null` si no hay.
- `POST` con `{version, parametros}` → lo mismo, más `fotografia` y `avisos`. `parametros` va completo (los 11) o la API lo rechaza.

Ejemplo inventado de lo que se envía: los números van como texto, tal como se escribieron.
```json
{"version": 2, "parametros": {"N_SIMULACIONES": "5", "SEMILLA": "12345", "MAX_CREDITOS": "23",
 "RUIDO_PROB": "0,1", "RUIDO_PRIORIDAD": "0,1", "PESO_PRERREQ": "0,1", "PROB_DEL_CURSO_REAL": true,
 "N_OPTATIVOS": "4", "INGRESOS": {"ICI": "60", "ICD": "0", "INF": "0"}, "PERIODO_IMPAR": true,
 "RESTRINGIR_HOM_ADELANTO": true}}
```

### Unidades
**Nada de esta pantalla se divide por R.** Los totales ya vienen por réplica (salvo `max_real`, que son alumnos) y la matriz es una proporción de 0 a 1: de los alumnos de la malla que toman la asignatura de la fila, qué parte toma también la de la columna (`motor/prediccion/salida.py › resumen_matriz`). Solo se les da formato: totales con `| cifra` (R-MET-07); matriz con hasta dos decimales, «≈0» si redondea a 0 sin serlo y «≈1» si redondea a 1 sin serlo (la leyenda dice que 1 son todos).

## Funciones antiguas que cubre
De `ParametrosPrediccion.gs`: `abrirPrediccion` (la ruta), el formulario `PARAMETROS_HTML` (`llenar`, `leer`, `ejecutar`, `bloquear`, `estado`), `obtenerParametrosPrediccion` y `ejecutarPrediccionDesdeVentana` (vía la API). De `escribirResumen_`, lo que se ve: etiquetas, totales y matriz. No cubre `porDefecto` ni `soloGuardar` (abajo).

## Reglas y decisiones
Campos, rangos y mensajes son los de la ventana antigua [OBS]: los aplica `validar_parametros` en el servidor. **El navegador no revisa rangos ni escribe mensajes de error propios.**

Decisiones de esta sesión, del equipo [PROP]:
1. **Campos de texto con teclado numérico (`inputmode`), no `type="number"`.** Con `number`, el navegador entrega vacío cuando no entiende lo escrito, y la API, como el original, toma el vacío como 0 sin avisar. Como texto, la API recibe lo escrito: acepta la coma decimal y rechaza lo demás con su mensaje. Un campo que se deja vacío sigue valiendo 0 [OBS]; al terminar, el formulario muestra el 0 guardado. Los números se escriben sin separador de miles: «12.345» en un campo se leería 12,345.
2. **Dónde va el error.** El mensaje se muestra tal como llega. Si empieza con el nombre de un campo («Réplicas: …»), va bajo ese campo, que recibe el foco (como en el V4); si está en las opciones avanzadas, se abren. Si no se reconoce, va bajo el botón. Si un mensaje cambia en el motor, se sigue viendo; solo cambia de lugar.
3. **Versión desactualizada (409).** Se muestra el mensaje de la API y «Cargar de nuevo», que trae los parámetros y la predicción guardados. Con cualquier otro error, lo escrito se conserva y el resultado anterior vuelve a verse: la API no lo cambió.
4. **Al terminar bien,** el formulario muestra los parámetros que guardó la API, salvo que la persona haya cambiado algo mientras esperaba: eso no se pisa.
5. **Avance sin porcentaje.** La API responde una sola vez, al final.
6. **Carreras de los ingresos:** las que traiga la API en `INGRESOS`, en su orden; no están escritas en el navegador.
7. **La malla se muestra junto a la asignatura de cada fila.** La hoja antigua muestra solo clave y semestre, y una clave que está en dos mallas aparece dos veces sin decir cuál es cuál.

### Pedidos a la API
1. **Valores por defecto.** La ventana antigua tiene un botón «Valores por defecto». La API los entrega solo mientras no haya predicción. Escribirlos en el navegador duplicaría las reglas del motor (A12), así que el botón no está. Pedido: que `GET …/prediccion` traiga también `parametrosPorDefecto`.
2. **Avance por réplica.** El V4 muestra «réplica n de N». Haría falta una ruta que lo informe. Solo conviene si la espera real resulta larga.

### Preguntas para el equipo
1. **Guardar sin ejecutar.** La ventana antigua lo permite [OBS]. La API guarda los parámetros solo junto con la predicción que generaron (specs/escenario), y esta pantalla la sigue. ¿Se necesita guardarlos aparte?
2. **Mejora local.** El V4 la pone en las opciones avanzadas. No es un parámetro de la predicción sino de la configuración (`PATCH …/configuracion`, que regenera la fotografía), y la ficha pide los campos de la ventana antigua. ¿Va en esta pantalla o en una de configuración?

## Criterios de aceptación
1. Dado un escenario sin predicción, cuando se abre `/prediccion?escenario=<id>`, entonces se ven los valores por defecto de la API, las opciones avanzadas plegadas y ningún resultado.
2. Dado un escenario con predicción, cuando se abre, entonces se ven los parámetros con que se generó, su texto y su matriz.
3. Dado un parámetro cambiado, cuando se genera, entonces se envían la versión y los 11 parámetros, se dice que está trabajando, un segundo clic no envía otro pedido y al final se ven el texto tal cual y la tabla con las cifras de la API.
4. Dado «500» en Réplicas, cuando se genera, entonces «Réplicas: debe ser un entero entre 1 y 200.» aparece bajo ese campo, que recibe el foco, y sigue a la vista la predicción anterior.
5. Dado un error en un campo avanzado con las opciones plegadas, entonces se abren.
6. Dado que otra persona cambió el escenario, cuando se genera, entonces se ve el mensaje del 409 y «Cargar de nuevo» trae lo guardado.
7. **Límite:** dado un texto con etiquetas HTML en el resumen, entonces se ve como texto.
8. Dada una predicción nueva, cuando se vuelve a `/horario`, entonces se ven sus cifras y sus réplicas.
9. **Límite:** sin `?escenario`, no se pide nada y se ofrece importar.

## Verificación de punta a punta
1. Backend con `ESCENARIOS_DIR` en una carpeta temporal y frontend (comandos en `backend/CLAUDE.md` y `frontend/CLAUDE.md`).
2. Importar `fixtures/importacion-a/planilla.xlsx`, «Ver la semana» y «Parámetros de la predicción».
3. Poner 60 alumnos nuevos en ICI y 5 réplicas, y generar. El texto dice «3 alumnos + 60 de primer año (ICI: 60) × 5 réplicas = 315 filas» y la tabla es igual a la de `GET /escenarios/<id>/prediccion`.
4. Poner 500 réplicas y generar: error bajo el campo. Generar desde otra ventana y luego en esta: 409.
5. «Ver el horario»: las cifras son las nuevas y dice «Promedio de 5 réplicas».

## Entrega
2026-12-16, rama `sesion-16h-prediccion` desde `main` (`bd2019f`). Windows, Node 26, Chrome.

- **Pruebas:** `npm test -- --watch=false`, 231 pasan: las 202 de antes, sin tocarlas, y 29 de `prediccion-page.spec.ts`. `npm run build` deja un *lazy chunk* propio, `prediccion-page`. Prettier y el control de `innerHTML` del CI, bien.
- **De punta a punta** con `fixtures/importacion-a`, a 1440×900, 1366×768 y 390×844 (script de Playwright fuera del repositorio):
  - el texto es idéntico al de la API y cada celda de la tabla es la cifra del JSON con su formato;
  - 500 réplicas y un ruido «abc» dan el 422 bajo su campo, con el foco, y no guardan nada;
  - una predicción generada aparte da el 409, y «Cargar de nuevo» trae lo guardado;
  - de vuelta en `/horario` se ven las cifras nuevas («Promedio de 7 réplicas», 63 alumnos), iguales a las de la API;
  - sin desborde horizontal ni errores de página.
- **Errores:** con el servidor real se provocó el de cada uno de los 10 campos numéricos: todos quedan en su campo.
- **Tabla grande:** con 130 × 130 asignaturas inventadas, cargar la página y la tabla tarda unos 0,2 s y escribir en un campo, menos de 10 ms.
- **Capturas** junto al V4, en sus tres estados: `capturas/comparacion-1440.jpg`, `-1366.jpg` y `-390.jpg`.
- **Diferencias con el V4:** tres carreras en vez de dos; más opciones avanzadas (las de la ventana antigua) y sin «mejora local»; el resultado es el texto completo de la API; y la tabla de demanda, que el V4 no muestra.
- `git diff origin/main -- backend legacy`: vacío.
- **Sin comprobar:** la planilla real, una espera larga de verdad (en las pruebas se simuló), un lector de pantalla y un celular reales.

## Revisión
2026-12-16, revisión independiente en otro chat, sobre `b1ac179` (`git diff origin/main...`, base `bd2019f`). Se verificó contra el código y `ParametrosPrediccion.gs`, sin dar por bueno este SPEC. Windows, Node 26, Chrome.

- **Sin cálculo ni reglas en el navegador.** Los números salen como texto, tal como se escribieron; no hay rangos, `min`/`max` ni mensajes propios. `campoDelError` solo decide dónde se muestra el mensaje. Las cifras solo reciben formato. Los 11 campos son los de la ventana antigua.
- **Igual al JSON de la API.** Recorrido propio con `fixtures/importacion-a` y otros parámetros, tres predicciones (7, 3 y 200 réplicas; una de segundo semestre): el texto es idéntico y las 72 celdas de cada tabla coinciden con un formato escrito aparte. De vuelta en `/horario`, las cifras son las de `fotografia.resumen`.
- **Errores.** Once valores malos contra el servidor real, en los 10 campos numéricos: cada mensaje queda en su campo, con el foco, y ninguno cambia la `version`. También el 409, un escenario que no existe, y una respuesta lenta: el segundo clic y el Intro no envían otro pedido.
- **XSS.** Sin `innerHTML` ni parecidos. Con etiquetas HTML en el texto, en la tabla y en un error de la API se ven como texto y nada se ejecuta.
- **Alcance.** Fuera de `prediccion/` cambia lo que dice «Datos e interfaces»; `backend/`, `legacy/`, `tools/` y `fixtures/` no cambian. `prediccion/` importa solo de `shared/` y `escenario/`.
- **Pruebas con errores a propósito** (21): 12 detectados al empezar y 18 al terminar. Quedan tres sin efecto visible o solo de estilo: las dos protecciones contra el doble envío, que se cubren entre sí, y el color de «Ver el horario».

| # | Gravedad | Hallazgo | Resultado |
|---|---|---|---|
| H1 | Media | La 16b3 no está en `main`. Al fusionar las dos hay dos conflictos y, con las pruebas en verde, `/prediccion` pierde fondos, bordes y margen, y «Horario» de la cabecera pierde el escenario | **Anotado** en la ficha, con los pasos: lo adapta la que se fusione segunda. **Hecho** al traer la 16b3 (abajo) |
| H2 | Baja | Una proporción como 0,997 se veía «1», y la leyenda dice «1 son todos» | **Corregido:** «≈1» [PROP] |
| H3 | Baja | Las pruebas no detectaban un semestre equivocado en la tabla (en sus datos, el semestre era la posición), un segundo semestre guardado que se mostrara como primero, la ruta, el enlace desde `/horario` ni una respuesta sin `prediccion` | **Corregido:** 4 pruebas nuevas y datos distintos. Ahora usan las rutas reales |
| H4 | Baja | «12.345» en un campo entero se lee 12,345 y se guarda 12, sin aviso | Como la app antigua [OBS]; el formulario muestra el 12 al terminar. Sin cambio |

Después de corregir: 235 pruebas, compilación, Prettier y `tools/revisar_documentos.py`, bien. Sin comprobar: lo que ya decía «Entrega».

## Al día con la 16b3
2026-12-16. La 16b3 entró antes a `main` (`4976a01`); se unió a esta rama después de la revisión y se adaptó la pantalla (H1). No cambia lo que hace.

- **Conflictos:** `horario-page.html` queda como en la 16b3, con el enlace «Parámetros de la predicción» al final de `section.cifras`, dentro de la franja; `frontend/CLAUDE.md` une los dos textos.
- **Estilos de `prediccion/`:** las variables nuevas, con `--borde` en los campos, y la tarjeta, los títulos y los márgenes de Importar. El resultado va en el verde de aviso del V4.
- **Cabecera:** «Predicción» entre Importar y Horario, en el orden del V4, con el último escenario. `leerPrediccion` también fija `ultimo`: al recargar `/prediccion`, «Horario» conserva el escenario.
- **Comprobado:** 236 pruebas (una nueva, de la cabecera), compilación y Prettier, bien. El recorrido de «Entrega» se repitió en los tres anchos y además recarga la página y pasa de una pantalla a otra por la cabecera.
- **Contraste,** medido en el navegador en los textos a la vista de `/prediccion` (al abrir, con errores, generando y con resultado) y de `/horario` (sin predicción y con ella), en los tres anchos: el mínimo es 4,64, el botón «Generando…»; ninguno baja de 4,5 ni usa `opacity`.
- **Capturas** rehechas con los estilos nuevos.
- Este cambio es posterior a la revisión independiente: no ha pasado por otra.
