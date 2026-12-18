# Profesores en la API: actividad y carga (Sesión 13f)

## Encargo
- Funcionalidad y responsable: leer y corregir el profesor de cada actividad, y leer la carga por profesor, desde la API del escenario. Samuel.
- Sesión: 13f (`docs/sesiones/13f.md`), tipo API.
- Usuario, situación concreta y decisión que necesita tomar: quien arma el horario ve quién hace cada cátedra, taller y laboratorio (deducido de la celda Profesores, de la hoja «ProfesoresPorActividad» o corregido a mano), corrige lo que está mal y mira cuántas horas suma cada profesor. La pantalla es la 16i.
- Estado: borrador, con propuestas del equipo [PROP] y preguntas abajo.
- Fecha y resultado de la revisión: 2026-12-18, revisión independiente en otro chat: sin hallazgos que frenen; se agrega una prueba y quedan tres observaciones (ver «Revisión»).

## Comportamiento actual y cambio solicitado
- [OBS] La app antigua deduce el profesor de cada clase del texto «A, B» (R-PRO-02) y no calcula la carga (en la planilla es una fórmula).
- [CONF Ignacio 2026-12-10 y 2026-12-14] (V-10) el profesor se registra por actividad; lo deducido es corregible y la hoja «ProfesoresPorActividad», si viene, manda. (V-19, R-PRO-07) la app calcula la carga en horas.
- El motor ya lo hace (RC5: `motor/profesor_actividad.py`, `motor/cambios/profesores.py`; RC6: `motor/carga.py`). Esta sesión lo conecta al escenario. Fuera de alcance: `frontend/` (16i) y cambios al motor.

## Datos e interfaces

### La tabla en el escenario
- `Escenario.tabla_profesores` (`app/escenarios/modelo.py`): la tabla de la RC5 (`{paralelo: {actividad: {profesores, origen}}}`, solo lo que no es deducido) o `None`.
  - Si la edición trae la clave `profesoresPorActividad` (puede ser `null`), esa: es la de después de corregir o deshacer.
  - Si no, la de la importación: `tabla_desde_hoja(datos["profesores_por_actividad"], normalizacion_de(catalogo))` si vino la hoja; `None` si no.
- `recursos` y `trabajo` la usan: el profesor corregido lo ven las sugerencias, la simulación, los diagnósticos, las entradas de la vista y el bloqueo al mover (V-07). Sin hoja ni correcciones, todo responde igual que antes.
- No cambia el formato del archivo: un escenario guardado antes toma la tabla de su importación (la 13a ya guardaba las filas de la hoja).

### Rutas nuevas

| Ruta | Entrada | Respuesta |
|---|---|---|
| `GET …/profesores` | — | `{escenarioId, version, actividades, dudosos}` |
| `GET …/profesores/carga` | — | `{escenarioId, version, horasPorBloque, carga}` |
| `POST …/cambios` | `{version, cambio: {tipo: "profesor", paralelo, actividad, profesores: [texto]}}` | el escenario, como los demás cambios |
| `PATCH …/configuracion` | `{version, usarBusquedaLocal?, horasPorBloque?}` (al menos uno) | como antes |

- `actividades`: `[{paralelo, actividad, profesores, origen}]`, en el orden de `profesores_por_actividad` (paralelos en el orden de sus clases y después los de la tabla; actividades cátedra, taller, laboratorio). `origen`: `deducida`, `hoja` o `editada`. Solo cátedra, taller y laboratorio (R-PRO-01); una fila de la hoja sin clases en la grilla también sale.
- `dudosos`: `casos_dudosos` con la grilla y la tabla de ahora: `[{codigo, paralelo, actividad?, nombres?, texto}]`.
- `carga`: `[{profesor, sigla, tipo, catedra, taller, laboratorio, bloques, horas, paralelos}]` de `carga_profesores`, ordenada por nombre. `sigla`: `recursos.sigla_de_profesor` (`""` si no tiene); `tipo`: `PLANTA`, `AGREGADO` o `""` (`tipo_profesor`, como `profesores` de la vista del escenario). `horas` sin redondear.
- `horasPorBloque`: la clave de la configuración del escenario. Ignacio no dio el valor (specs/carga-profesor, pregunta 1): no tiene valor por defecto ni está en `config_por_defecto()`. Sin ella, `horasPorBloque` y cada `horas` son `null`, y los bloques salen igual: así la tabla dice que falta ese dato. No entra en la huella de la fotografía: cambiarla no pide regenerar.
- Ninguna de las dos lecturas necesita la predicción.

Ejemplo (escenario B, sin hoja, `horasPorBloque: 1.5`): la fila de ANA es `{profesor: "ANA", sigla: "A", catedra: 3, taller: 0, laboratorio: 0, bloques: 3, horas: 4.5, paralelos: ["AAA1001-01", "DDD4004-01"]}` (AAA1001-01 en Lu 1-2 y Mi 1-2, DDD4004-01 en Mi 5-6).

### Corregir
- `profesores`: los nombres, cada uno por separado (`[]` deja la actividad sin profesor). Los recorta y quita repetidos el motor.
- Errores (422):
  - `paralelo_desconocido` o `paralelo_excluido` (como las demás ediciones, `exigir_paralelo`).
  - `profesor_invalido`: el mensaje del motor (`ValueError`): la actividad no ata al profesor (ayudantía), el paralelo no tiene clases de esa actividad o un nombre trae coma.
  - `ocupado`: un profesor queda con dos clases a la vez (V-07, `ProfesorBloqueado` del motor; la API no lo decide). Trae además `profesor`, `bloque` y `paralelos` (los otros).
- Con los mismos profesores no cambia nada ni sube la versión.
- Como las demás ediciones (13c), necesita la fotografía: sin ella, 409 `sin_fotografia` [PROP] (pregunta 1).
- El Cambio queda en `edicion.pendientes` como lo arma el motor: `{tipo: "profesor", paralelo, actividad, profesores, antes, origenAntes, texto, fecha}`.

### Deshacer
- La entrada de la pila guarda solo lo que cambió de la tabla: `tablaAntes: {sinTabla, celdas: [[paralelo, actividad, celdaAntes | null]]}` [PROP], como `fotoAntes` con la fotografía: entera, cada corrección guardaría la tabla completa de la hoja.
- `…/deshacer` la rearma, la pasa a `motor.cambios.deshacer` y guarda en la edición la tabla que devuelve (`null` si no había).

### Importación
- La 13a ya lee la hoja y avisa de sus filas malas y de los paralelos sin clases (`paralelo_sin_clases`). Al crear el escenario, los `casos_dudosos` (con la grilla y la tabla importadas) se agregan a `informe.avisos` como `advertencia`, con el código del motor (`mas_de_dos_nombres`, `varios_sin_taller`, `textos_distintos`, `tabla_sin_clases`), `mensaje` = su `texto` y `texto` = el paralelo.
  - Celda: la de la primera clase del paralelo en HorariosYSalas; para `tabla_sin_clases`, la de la fila de la hoja.
  - `tabla_sin_clases` de un paralelo que ya tiene `paralelo_sin_clases` no se repite.
- `POST /importar` (sin escenario) no cambia: no arma el catálogo.

### Módulos
- `app/escenarios/profesores.py` (nuevo): las dos lecturas, los avisos de la importación y la diferencia de la tabla para la pila.
- `modelo.py` (`tabla_profesores`, `recursos`, `trabajo`), `servicio.py` (`crear`, `con_entrada`, `configurar`), `ediciones.py` (`_profesor`, `_editar`, `deshacer`), `rutas_ediciones.py` (cambio `profesor`), `rutas.py` (rutas y `horasPorBloque`).

## Funciones antiguas que cubre
Ninguna: reglas confirmadas (V-10, V-19) que la RC5 y la RC6 dejaron en el motor.

## Reglas y decisiones abiertas
- Obligatoria: el cálculo es del motor; la API solo traduce. Sin la tabla, todo igual que antes.
- [PROP] Corregir exige la fotografía (pregunta 1).
- [PROP] La pila guarda la diferencia de la tabla, no la tabla.
- [PROP] Sin `horasPorBloque`, la carga sale con los bloques y `horas: null`.
- [PROP] Los dudosos van en el informe guardado al crear el escenario (no cambian después) y, al día, en `GET …/profesores`.

### Preguntas
1. **Para el equipo:** ¿corregir un profesor debería poder hacerse antes de generar la predicción? Hoy no: la ruta de cambios de la 13c trabaja sobre la fotografía. No frena.
2. **Para Ignacio** (heredada, specs/carga-profesor, pregunta 1): ¿cuántas horas vale un bloque? Hasta que responda, se fija con `PATCH …/configuracion`.
3. **Para el equipo** (heredada, specs/profesor-actividad, pregunta 3): ¿avisar «no disponible» al corregir? Esta sesión no lo hace.

## Criterios de aceptación
1. Dado el escenario B sin hoja, cuando se lee `…/profesores`, entonces AAA1001-01 cátedra es `["ANA"]`, `deducida`, y no hay dudosos.
2. Dado B sin `horasPorBloque`, cuando se lee la carga, entonces `horasPorBloque` y las `horas` son `null` y ANA suma 3 bloques; con `horasPorBloque: 1.5`, 4.5 horas.
3. Dado B con predicción, cuando se corrige AAA1001-01 cátedra a `["ANA", "EVA"]`, entonces sube la versión, el origen es `editada`, EVA suma 2 bloques más, el Cambio queda en `pendientes` y la entrada de la vista trae los dos profesores; al reabrir el escenario sigue igual.
4. Dado eso, cuando se deshace, entonces AAA1001-01 cátedra vuelve a `["ANA"]`, `deducida`, y la pila queda vacía.
5. Dado B con predicción, cuando se corrige CCC3003-01 cátedra a `["BETO"]` (BETO ya hace AAA1001-02 en Lu 3-4), entonces 422 `ocupado` con `profesor: "BETO"`, `bloque: 1`, `paralelos: ["AAA1001-02"]`, y la versión no cambia.
6. Dado que se corrigió DDD4004-01 cátedra a `["EVA"]`, cuando se mueve DDD4004-01 a Vi 1-2 (donde EVA hace CCC3003-01), entonces el movimiento se bloquea por EVA (antes de corregir, con ANA, no).
7. Dada una planilla con la hoja (AAA1001-01 CATEDRA ZOE, AAA1001-01 TALLER ANA, XYZ9999-1 CATEDRA X), cuando se crea el escenario, entonces AAA1001-01 cátedra es `["ZOE"]`, `hoja`; el informe trae `tabla_sin_clases` de AAA1001-01 TALLER y no la repite para XYZ9999-01 (ya tiene `paralelo_sin_clases`).
8. Dada una celda Profesores con tres nombres, cuando se crea el escenario, entonces el informe trae `mas_de_dos_nombres` con la celda de esa clase.
9. Errores: ayudantía, un nombre con coma, un paralelo desconocido y `horasPorBloque` ≤ 0 o sin campos responden 422 sin cambiar la versión.

## Verificación de punta a punta
Con el servidor levantado y `fixtures/importacion-a/planilla.xlsx` (datos inventados): importar, `GET …/profesores`, `PATCH …/configuracion` con `horasPorBloque`, `GET …/profesores/carga`, predecir, un cambio `profesor`, `GET …/profesores` (origen `editada`) y `…/deshacer`.

## Revisión
Revisión independiente (2026-12-18), en otro chat, desde la rama de la sesión (`0be2bb1`). Miró solo el cambio (`git diff origin/main...`), el motor que llama la API (`motor/cambios/profesores.py`, `motor/profesor_actividad.py`, `motor/carga.py` y el deshacer de `motor/cambios/pendientes.py`) y el criterio de cierre de la ficha. No hay función antigua: V-10 y V-19 son reglas confirmadas que la RC5 y la RC6 dejaron en el motor; `backend/motor/`, `legacy/`, `frontend/` y `tools/` no cambian.

- **Criterio de cierre: cumplido.** Leer, corregir, deshacer, el bloqueo por dos clases a la vez y la importación con la hoja y sin ella tienen su prueba con el escenario B (datos inventados), y los 9 criterios de aceptación están cubiertos. La API solo traduce: el bloqueo es `ProfesorBloqueado` del motor (capturado antes que su base `ValueError`) y la carga, los dudosos y las actividades salen tal cual del motor.
- **La tabla en la edición.** `Escenario.tabla_profesores` llega a todo lo que usa los recursos (`recursos` y `trabajo`, de donde salen `contexto`, las vistas, los diagnósticos y las consultas). Las tres formas de reescribir la edición la conservan: `con_entrada` (ediciones y `regenerar`), `deshacer` (`{**actual.edicion, …}`) y `_sin_fotografias` al predecir de nuevo. La entrada de deshacer del motor trae la tabla entera; `_editar` no la copia (solo `nPendientes` y `celdas`) y guarda en su lugar `tablaAntes`. `tabla_antes`/`volver_tabla` dan la tabla de antes también en el orden de sus claves: una corrección solo agrega o reemplaza celdas, nunca las quita, y así el inverso no reordena.
- **`horasPorBloque`** pasa a `config_motor`, pero la huella de la fotografía usa una lista fija de claves (`CLAVES_CONFIG_FOTO`): no la pone fuera de vigencia, como dice el SPEC. `PATCH …/configuracion` con las dos claves a la vez guarda las horas y regenera; una regeneración deshecha conserva las horas (solo vuelve `usarBusquedaLocal`). No hay cómo quitar `horasPorBloque` una vez fijada (`null` es «no cambiar»); no frena mientras Ignacio no responda.
- **Prueba nueva:** `test_la_tabla_sigue_tras_regenerar_y_predecir`: corregir, regenerar (con `horasPorBloque` en el mismo PATCH) y predecir de nuevo conservan la corrección, y después se deshace. Sin el cambio de `con_entrada` falla, junto con `test_otro_cambio_despues_conserva_la_tabla`.
- **Probado a mano, fuera del repositorio** (sin cambios que pedir): un paralelo mal escrito en la hoja (`FIN100-1401`) se salta en la importación y no llega a la tabla; varias correcciones seguidas y deshechas devuelven la tabla de la hoja; un id sin normalizar (`AAA1001-1`, minúsculas o con espacio) en el cambio `profesor` da 422 `paralelo_desconocido`, como en las demás ediciones; `horasPorBloque: 1` y luego `1.0` no sube la versión.
- **Observaciones, sin corregir (no frenan):**
  - R1. Una fila `AYUDANTIA` de la hoja sale en `actividades` (origen `hoja`), no sale en `dudosos` ni en la carga, y corregirla da 422 `profesor_invalido`. Esta sección dice «Solo cátedra, taller y laboratorio»: es así para lo deducido, no para lo que trae la hoja. Viene del motor (RC5: «Las ayudantías entran a la tabla pero no atan al profesor»). Para la 16i: filtrarlas o mostrarlas sin el botón de corregir; para el equipo: ¿avisarlas en la importación?
  - R2. Un nombre con coma en la hoja (`"A, B, C"`) queda como un solo profesor, cuenta así en la carga y no sale en `dudosos`; corregir sí rechaza la coma. También viene del motor (`tabla_desde_hoja` usa `limpiar_nombres` sin separar). Para el equipo: ¿separarlo o avisarlo como dudoso?
  - R3. El aviso `mas_de_dos_nombres` (y `textos_distintos`) apunta a la primera clase del paralelo (la columna del paralelo, `D3` en la prueba), no a la celda Profesores que trae los nombres (`F3`) ni, si es otra, a la clase que los trae. Está escrito así en «Importación» [PROP]; para quien lee el informe, la celda Profesores sería más útil. El comentario de `test_importar_con_tres_nombres_en_una_celda` dice «celda F3» y la prueba espera `D3`: es la celda que se cambió, no la del aviso.
- `pytest`: 1 918 pasan y 1 se salta (la copia real; 1 917 antes de la revisión). `tools/revisar_documentos.py`, sin nada por corregir. No se levantó la interfaz (no hay pantalla: es la 16i).

## Entrega
- 2026-12-18, Samuel Astudillo: los 9 criterios en `backend/tests/test_escenario_profesores.py` (15 pruebas, más la ida y vuelta de `tablaAntes`); `pytest` completo, 1917 pasan y 1 se salta (la copia real). Ninguna prueba ni esperado anterior cambió.
- A mano con uvicorn y `fixtures/importacion-a/planilla.xlsx`: 13 actividades (AAA1001-01 cátedra de la hoja, el resto deducidas), un dudoso (`tabla_sin_clases` de GGG6006-01, que en el informe no se repite porque la 13a ya avisa `paralelo_sin_clases`), carga con `horasPorBloque: 1.5`, el bloqueo de BRUNO DIAZ en MAT1002-01 (ya hace FIN100-14-01 en Lu 1-2) y corregir y deshacer MAT1002-01 cátedra.
- Revisión independiente: 2026-12-18, ver «Revisión».
