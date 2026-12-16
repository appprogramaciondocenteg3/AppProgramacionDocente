# SPEC — escenario: importar, predecir y fotografiar por id

## Encargo
- Funcionalidad y responsable: el escenario en la API, de la planilla importada a la fotografía con su resumen, guardado en el servidor. Equipo con Claude Code.
- Sesión de `docs/HOJA-DE-RUTA.md` (id) y tipo: **13b · Escenario y consultas**, primera parte. API (`backend/app/`). No cambia `backend/motor/` ni ninguna prueba de paridad.
- Tarjeta del tablero: 13b — Escenario.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación sube la planilla, genera la predicción y mira las cifras del semestre (alumnos con choque, ventanas, desbalance) para decidir qué clases conviene mover. Necesita encontrar lo mismo si cierra el navegador o se reinicia el servidor.
- Estado: acordada en lo que decidió el equipo el 2026-12-15. Lo marcado [PROP] es propuesta; de las preguntas del final, quedan abiertas la 6, la 7 y la 8.
- Fecha y resultado de la revisión: 2026-12-15, revisión independiente (sección «Revisión» al final): 10 hallazgos, ninguno alto; H1 a H5 corregidos, H6 a H10 abiertos.

## Comportamiento actual y cambio solicitado

**Hoy [OBS]:** el «escenario» es la planilla abierta. `ejecutarPrediccion_` escribe la hoja PREDICCION, `pfRegenerarFotografia_` escribe `_Fotografia` y `pfResumenFotografia` lee las dos y calcula el resumen, con una caché de Sheets. Dos personas a la vez se evitan con `LockService`. En la web, `POST /importar` (13a) valida el archivo y no guarda nada.

**Cambia:**
- Un escenario por id, en memoria y en un archivo JSON, con número de versión.
- La predicción y la fotografía se generan juntas: no hay que acordarse de regenerar.
- R no se escribe: sale de la predicción (V-11).

**Fuera de esta entrega:** vigencia, diagnósticos, sugerencias, análisis de una clase y lista de profesores (13b2); editar, deshacer y guardar cambios, y el botón «Regenerar» (13c); ingreso y roles (13d); la interfaz (16b, 16h).

## Datos e interfaces

### Rutas
Cuerpos y respuestas en JSON, salvo la importación (`multipart/form-data`).

| Ruta | Entrada | Respuesta |
|---|---|---|
| `POST /escenarios/importar` | `archivo` y, opcional, `siglas_con_guion` (igual que `POST /importar`) | 201, el escenario. Si la carga se detiene, 422 o 413 con `{cargada: false, informe}`, igual que `POST /importar`, y no se crea nada |
| `GET /escenarios/{id}` | — | El escenario |
| `PATCH /escenarios/{id}/configuracion` | `{version, usarBusquedaLocal}` | `{escenarioId, version, configuracion, fotografia}` |
| `GET /escenarios/{id}/prediccion` | — | `{escenarioId, version, parametros, prediccion}` |
| `POST /escenarios/{id}/prediccion` | `{version, parametros?}` | `{escenarioId, version, parametros, prediccion, fotografia, avisos}` |
| `GET /escenarios/{id}/fotografia` | — | `{escenarioId, version, fotografia}` |

**El escenario:** `escenarioId`, `version`, `creado` y `actualizado` (ISO 8601, UTC), `configuracion`, `cargada`, `informe` y `resumen` (los de `POST /importar`), `catalogo`, `salas`, `avisos` y `fotografia`.
- `configuracion`: `{modoNormalizacion: "v09", siglasConGuion: ["FIN100-14"], usarBusquedaLocal: true}`.
- `catalogo`: `asignaturas`, `paralelos`, `bloquesPorParalelo`, `cursoParalelos`, `entradas`, `excluidas` e `invalidas` de `construir_catalogo`. Cada clase de `entradas` trae `paralelo`, `bloque` (0–34), `actividad`, `profesor`, `sala` (el texto de la celda), `fila`, `columna` (índices desde 0) y `replica`.
- `salas`: las de la importación (`columna` desde 1, `nombre`, `capacidad`, `pool`). La sala de una clase es la que tiene `columna` igual a `entrada.columna + 1`.

**`prediccion`** (`null` si no se ha generado): `replicas` (R), `semilla`, `alumnosSimulados`, `etiquetas`, `resumen` (`encabezado`, `totales`, `matriz`, `nFilas`, `nCols`), `texto` y `registro`. No incluye las asignaciones de cada alumno. `parametros` son los de la última predicción o, si no hay, los valores por defecto: es lo que muestra la ventana de la 16h.

**`fotografia`** (`null` si no hay predicción): `{resumen, replicas, busquedaLocal, origen}`. `resumen` es el de `armar_resumen`, sin `servicio` en `choquesTop`; sus cifras **ya están divididas por R** (el resto de la API va en alumnos simulados). `origen`: `{pred, paralelos, config}`, las huellas que usará la vigencia (13b2).

Ejemplo (escenario B, mejora local):
```json
{"escenarioId": "3f0c…", "version": 2,
 "fotografia": {"replicas": 1, "busquedaLocal": true,
  "resumen": {"alumnos": 9, "alumnosConChoque": 1, "choques": 1, "ventanasPorAlumno": 1.2222222222222223, "…": "…"},
  "origen": {"pred": "…", "paralelos": "…", "config": "…"}}}
```

### Errores
`{codigo, mensaje}`; con `version_desactualizada`, también `version` (la actual).

| Estado | `codigo` | Cuándo |
|---|---|---|
| 404 | `escenario_no_encontrado` | El id no existe o no tiene la forma de un id |
| 409 | `version_desactualizada` | `version` no es la actual: alguien lo cambió antes |
| 409 | `escenario_ocupado` | Ya hay un cambio en curso en ese escenario |
| 422 | `parametros_invalidos` | Falta o sobra un parámetro («Faltan parámetros: PERIODO_IMPAR.»), o el mensaje de `validar_parametros` («Réplicas: debe ser un entero entre 1 y 200.») |
| 422 | `prediccion_imposible` | El `ValueError` de `generar_prediccion` (sin alumnos simulados) |
| 422 | `dato_no_admitido` | Al importar, una clase con un nombre que el motor no puede leer (`constructor-01`): el mensaje dice la celda y no se guarda nada (revisión de la 13b2, H6) |
| 500 | `escenario_ilegible` | El archivo guardado está dañado o es de otro formato |
| 500 | `no_se_pudo_guardar` | El disco no aceptó la escritura; el escenario queda como estaba |
| 503 | `sin_carpeta` | El servidor no tiene `ESCENARIOS_DIR` |

Un cuerpo mal formado (sin `version`, o con un `NaN` donde va un número) da el 422 de FastAPI, `{"detail": [{type, loc, msg}]}`, sin repetir el valor recibido. Vale para toda la aplicación, también `POST /importar`.

Los 500 de esta tabla dejan su causa en el registro del servidor (ruta, tipo y mensaje del error), sin datos del escenario.

### Persistencia (D3/V-14)
- Un archivo `<id>.json` por escenario en la carpeta `ESCENARIOS_DIR`. Trae `formato` (1), la configuración, lo importado (`datos`, `informe`, `resumen`), la predicción con sus parámetros y la fotografía. El catálogo, el estado y el resumen no se guardan: se calculan al leer.
- **Autoguardado:** cada cambio se escribe antes de responder, en un archivo temporal que reemplaza al anterior (`os.replace`). Si la escritura falla, quedan el archivo, la memoria y la versión anteriores, y se borra el temporal. Los temporales de un proceso que murió a media escritura se borran al arrancar.
- **Versión:** empieza en 1 y sube 1 con cada cambio guardado.
- La fotografía **se guarda** y no se recalcula al arrancar.
- `ESCENARIOS_DIR` no tiene valor por defecto [PROP]: sin ella, `/escenarios` da 503 y `/salud` y `/importar` funcionan. Una carpeta dentro del repositorio impide arrancar [PROP]: los escenarios traen datos reales.

### Módulos
`backend/app/escenarios/`: `modelo.py` (el escenario y su JSON), `almacen.py` (carpeta, memoria, candado), `servicio.py` (importar, configurar, predecir y las vistas, sobre el motor) y `rutas.py` (HTTP). `app/main.py › crear_app(carpeta)` arma la aplicación.

Quién produce y quién consume: la 16a puede pasar a `POST /escenarios/importar`; la 16b lee `GET /escenarios/{id}`; la 16h, las dos rutas de predicción; la 13b2 y la 13c trabajan sobre el mismo `Escenario`.

## Funciones antiguas que cubre

| Función | Destino | Estado al cerrar |
|---|---|---|
| `pfResumenFotografia`, `pfResumenDeContexto_` | `servicio.py › vista_fotografia` (sin la caché de Sheets) | probada (G-06 y G-07 por HTTP) |
| `pfFijarMejoraLocal_` | `PATCH …/configuracion` | probada |
| `pfHuellaPrediccion_` | `servicio.py`, `vigencia.hash_filas` sobre `matriz_prediccion` | probada; la revisión de vigencia es de la 13b2 |
| `pfContextoDesdeHorario_` | `servicio.py` arma el contexto con `cambios.contexto_de_trabajo`; la vigencia y `avisosForma`, en `consultas.py › contexto_vigente` | probada (Sesión 13b2) |
| `pfSugerenciaReplicas_` | — | no migrar (equipo) |

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado · [PROP] propuesta · [CONF] confirmada por Ignacio · [EQUIPO] decisión del equipo.

### Decisiones del equipo (2026-12-15), no de Ignacio
Todas **Respondida (2026-12-15, equipo)**.
1. **D3/V-14:** un archivo JSON por escenario en el servidor, con autoguardado y versión. La carpeta va fuera del repositorio y su ruta es configuración del servidor. Los escenarios tienen datos reales y nunca se suben.
2. **SPEC fotografia 2:** no se porta `pfSugerenciaReplicas_`; R sale de la predicción.
3. **SPEC fotografia 4:** PF1 no se usa para guardar; el escenario se guarda como JSON.
4. **SPEC resumen 2:** la API quita `servicio` de `choquesTop`. El motor no cambia.
5. **SPEC prediccion-salida 2:** encabezado `["alumno", "asignaturas"]` y huella sobre `matriz_prediccion`.
6. **SPEC prediccion-salida 3:** la API regenera la fotografía después de la predicción y quita del texto la frase «Recuerda regenerar la Fotografía…». El texto del motor no cambia.
7. **SPEC prediccion-salida 4:** `validar_parametros` sigue rechazando las listas.
8. **SPEC prediccion-salida 5:** sin alumnos simulados, la API responde con el mensaje de error y conserva la predicción anterior.

### Obligatorias
- Modo `"v09"` en todo el escenario [EQUIPO, V-09 y E1].
- Las celdas de `catalogo["invalidas"]` y las siglas de `siglas_invalidas` salen en `avisos` (V-03), con la forma de los avisos del informe: códigos `paralelo_invalido` (hoja y celda) y `sigla_invalida`.
- Los datos de alumnos no salen por la API: ni ALUMNOS ni las asignaciones.

### Propuestas [PROP]
- **`siglasConGuion` se elige al importar y no se edita después.** La importación ya vació celdas según esa lista, así que cambiarla sobre lo importado dejaría clases perdidas. Para cambiarla se importa de nuevo.
- **`modoNormalizacion` no se edita:** la app solo usa `"v09"`.
- **Candado sin espera:** un segundo cambio simultáneo recibe 409 «Ya hay un cambio en curso…», como el «Ya hay una predicción corriendo» del original. Leer no espera.
- **Repetir el mismo `usarBusquedaLocal`** no cambia la versión (`pfFijarMejoraLocal_` tampoco guarda).
- **`parametros` va completo o no va.** Sin él se usan los guardados. Si falta cualquiera de los 11, o sobra uno, es un error (422 `parametros_invalidos`). Lo exige la API: `validar_parametros`, como el original, toma por falso o 0 los interruptores y los ingresos que faltan. Los parámetros se guardan junto con la predicción que generaron, nunca solos.
- **Una sigla inválida repetida** da un solo aviso, con cuántos alumnos simulados la piden. Su hoja es MALLAS, que es de donde salen las siglas; sin celda.
- Los segundos del texto van redondeados a enteros, como en el original.
- `recursos` (HANDOFF §9.2): la lista de profesores y los de cada clase los entrega la 13b2 (specs/escenario-consultas).

### Preguntas para el equipo
Las 1 a 5 están respondidas. Siguen abiertas la 6, la 7 y la 8.
1. **R4 (SPEC importacion).** **Respondida (2026-12-15, equipo):** sí. La importación vacía también Día y Bloque de una fila saltada, y así la fila no cuenta para la disponibilidad de los profesores. Implementado en `importacion/horarios.py`; el aviso conserva la celda y el texto original.
2. **E5 (SPEC modo-corregido-motor).** **Respondida (2026-12-15, equipo):** sí, y se da por cumplida: la 13a ya vacía las 5 celdas y avisa `paralelo_invalido` con hoja y celda. `avisos` cubre además una celda inválida que llegue por otra vía, por ejemplo una edición (13c).
3. **Funciones de PF_Io sin sesión.** **Respondida (2026-12-15, equipo):** van todas a la 13b2: `pfDemandaSinParalelo_`, `pfNotaExcluida_`, `pfArmarAnalisis_` y `pfUbicarParalelo_` (para el enlace `?clase=…&bloque=…`, HANDOFF §9.3). De `pfTextoFiltroAsignaturas_` se entregan los datos y no el texto, que cita celdas pintadas que ya no existen. No se portaron en esta sesión.
4. **R5 (SPEC importacion).** **Respondida (2026-12-15, equipo):** sí. Un `siglas_con_guion` sin ninguna sigla (vacío, espacios o solo comas) usa la lista por defecto, aquí y en `POST /importar`. El campo exactamente vacío ya lo tomaba así FastAPI; faltaban los espacios y las comas. Por HTTP no se puede pedir una lista vacía.
5. **Interfaz-importar 1 y pedido 4.** **Respondida (2026-12-15, equipo):** sí a las dos. Las fechas del informe salen como `03-02-2026` (con la hora solo si no es medianoche) y `texto` queda vacío en `hoja_faltante` y `encabezado_faltante`: `mensaje` ya dice el nombre.
6. **SPEC importacion P1:** encabezados reales de `Asignaturas⟨año⟩-⟨n⟩`. El equipo indicó el 2026-12-15 seguir con los supuestos de la 13a; queda abierta hasta confirmarlos con la planilla real.
7. **Nueva:** los archivos de escenario se acumulan, porque cada importación crea uno. ¿Cuánto se conservan y quién los borra? Propuesta: decidirlo en el Despliegue, junto con el respaldo de la carpeta.
8. **Nueva (revisión, H10):** un dato en la columna equivocada de ALUMNOS sale en `texto` del aviso. ¿Se oculta ahí? Propuesta: sí; la hoja y la celda bastan para encontrarlo.

Para Ignacio no hay preguntas nuevas.

## Criterios de aceptación
1. Dado el escenario B como XLSX, cuando se importa y se genera la predicción con 1 réplica y sin ruido, entonces el resumen es el de G-06 (sin `servicio`); al apagar la mejora local, el de G-07.
2. Dado ese escenario guardado, cuando la aplicación arranca de nuevo, entonces `GET` devuelve la misma versión y las mismas cifras.
3. Dada una planilla sin MALLAS, cuando se importa, entonces la respuesta es 422 con el informe y la carpeta queda vacía.
4. Dada la versión 2, cuando llega un cambio con `version: 1`, entonces la respuesta es 409 con la versión actual y nada cambia.
5. Dada una predicción guardada, cuando llegan parámetros inválidos o que no simulan a nadie, entonces la respuesta es 422 con el mensaje y siguen la predicción, la fotografía y la versión anteriores.
6. **Caso límite:** dada una falla al escribir en el disco, cuando se genera una predicción, entonces la respuesta es 500 y el escenario sigue como estaba, en memoria y en el archivo.
7. Dada una sigla `FIN100-1401` en MALLAS, cuando se genera la predicción, entonces `avisos` trae un `sigla_invalida`.
8. Dada `ESCENARIOS_DIR` dentro del repositorio, cuando se arranca, entonces el servidor no parte y dice por qué.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest tests/test_escenario.py tests/test_escenario_persistencia.py`.
- Con el servidor y una carpeta fuera del repositorio (comandos en `backend/CLAUDE.md`): importar `fixtures/importacion-a/planilla.xlsx`, generar la predicción, reiniciar el servidor y pedir el escenario: misma versión y mismas cifras.

## Entrega
- **Código:** `backend/app/escenarios/`, `crear_app` en `backend/app/main.py` y, en `backend/app/importacion/`, R4 y el formato del informe (R5 está en `main.py`). `backend/motor/`, `legacy/` y `tools/` no cambian.
- **Pruebas:** 93 nuevas: 79 del escenario (`test_escenario.py`, `test_escenario_persistencia.py`; 26 son de la revisión) y 14 de la importación (R4, R5 y las fechas del informe). El escenario B entra como XLSX y su predicción generada es la de `fixtures/escenario-b/prediccion.json`, así que G-06 y G-07 se comprueban enteros por HTTP. Suite completa (Windows): 1330 pasan y 1 se salta (copia local).
- **Con uvicorn real:** importar `fixtures/importacion-a`, predecir, reiniciar el proceso y pedir el escenario: respuesta idéntica byte a byte.
- **Medido en un PC** con 25 740 alumnos simulados y la grilla del escenario B: predicción con fotografía, 8,2 s; cambiar la mejora local, 4,9 s; leer el escenario, 0,5 s (1,2 s la primera vez tras reiniciar); archivo, 1,6 MB. Con la grilla real tardará más.
- **Observado:** una reserva («RESERVADO DECANATO») aparece en `catalogo.excluidas` como asignatura `RESERVADO DECANA` si hay listas del semestre, y como asignatura del catálogo si no las hay (B-05). La RC4 la convierte en bloqueo.
- **Pendiente:** H6 a H10 de la revisión.

## Revisión

**2026-12-15, revisión independiente (otro chat, sin memoria de la sesión).** La rama no tenía commits propios: se revisó la copia de trabajo contra `main` (`734ed22`).

| # | Gravedad | Hallazgo | Estado |
|---|---|---|---|
| H1 | Media | Sin `PERIODO_IMPAR`, `PROB_DEL_CURSO_REAL`, `RESTRINGIR_HOM_ADELANTO` o `INGRESOS`, la predicción corría con falso o 0 y se guardaba sin avisar; un nombre desconocido se ignoraba | **Corregido** con prueba previa: `servicio.py › _exigir_completos`. El motor no cambia |
| H2 | Media | `NaN`, infinito o `"\ud800"` en el cuerpo daban un 500 en texto plano: FastAPI no podía repetir el valor en su 422 | **Corregido** con prueba previa: `main.py › _pedido_mal_formado` |
| H3 | Media | `escenario_ilegible` y `no_se_pudo_guardar` no dejaban su causa en el registro | **Corregido** con prueba previa, sin datos del escenario en el registro |
| H4 | Baja | Quedaban temporales con datos reales si la falla no era un `OSError`, si fallaba al abrir el archivo o si el proceso moría | **Corregido** con prueba previa: se borran ante cualquier falla y al arrancar |
| H5 | Documentación | HOJA-DE-RUTA decía 1289 pruebas y el PR de la 16a abierto; el README, 1237 pruebas | **Corregido** |
| H6 | Baja | Seis cambios a propósito pasan las pruebas: aceptar una `version` mayor; no revisar `formato`; fijar la huella `paralelos`; no cambiar `actualizado`; quitar `horasMallas`; aceptar campos extra o una `version` de otro tipo en la predicción | Abierto. Propuesta: una prueba por cada uno |
| H7 | Baja | Un archivo con JSON válido y estructura dañada (`configuracion: null`, `prediccion: []`) da un 500 sin código, y algunas rutas responden 200 | Abierto. Propuesta: validar la forma mínima en `Escenario.de_json` |
| H8 | Baja | Con 1287 alumnos y 200 réplicas, la predicción tarda 132 s, leer el escenario mientras tanto hasta 24 s, y después unos 5 s cada vez (el resumen se recalcula); el archivo pesa 15 MB | Abierto. Propuesta: guardar el resumen calculado en el `Escenario` |
| H9 | Baja | `\\?\C:\…`, `\\localhost\C$\…` y la ruta del repositorio con un espacio al final pasan el control de carpeta | Abierto. Propuesta: comparar con `os.path.samefile` |
| H10 | Baja | Un dato en la columna equivocada de ALUMNOS (por ejemplo, un RUT en `opt_faltantes`) sale en `texto` del aviso, se guarda y se entrega en cada `GET` | **Pregunta para el equipo:** ¿se oculta `texto` en los avisos de ALUMNOS? |

**Comprobado sin problemas:** G-06 y G-07; el resumen de la planilla A contra un cálculo aparte con las piezas del motor; ida y vuelta por JSON; reinicio con uvicorn real, idéntico byte a byte; fallas de disco en cada punto; 10 rondas de 12 cambios simultáneos, con un solo ganador; ids maliciosos; 260 planillas alteradas al azar, sin ningún 500.

**Sin comprobar:** la planilla real, Linux, el CI y un corte de energía durante la escritura.
