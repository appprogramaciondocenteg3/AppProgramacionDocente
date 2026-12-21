# SPEC — escenario-exportar: exportar el horario y lo que cambió desde la importación

## Encargo
- Funcionalidad y responsable: exportar, como archivo XLSX o CSV, lo que cambió desde la importación (celdas, marcas A3 y excepciones autorizadas), la estimación por paralelo y las tablas de `motor.exportar`. Hecho con Claude Code.
- Sesión: **13c2 · Exportar** (`docs/sesiones/13c2.md`). Tipo: API (`backend/app/`); el motor, `frontend/` (16g), `legacy/` y `tools/` no se tocan.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación terminó de editar el horario en la app y tiene que llevarlo a la planilla de Google. Necesita saber qué celdas cambiaron (y qué marcas A3), tener el registro de las excepciones que se autorizaron, la estimación de alumnos por paralelo y las tablas del horario para compartir.
- Estado: acordada (decisión A18 del equipo; los formatos de los archivos son [PROP] de este SPEC).
- Fecha y resultado de la revisión: pendiente de la revisión independiente.

## Comportamiento actual y cambio solicitado

**Antes** [OBS]: la app antigua tenía «Guardar» (`PF_App.html › guardar`, `PF_Todo.gs › pfGuardarTodoApp`): con un lock, el sello de la fotografía y la huella de la grilla (R-GUA-02), escribía en la planilla solo Curso y Actividad de las celdas que cambiaron, las marcas A3, el texto de profesores de CursosYProfes!H (R-GUA-03) y la estimación en CursosYProfes!K (R-GUA-04), y vaciaba la lista de pendientes. La tabla de paralelos y horarios se escribía en la hoja «Tabla horarios» (`pfExportarTablaApp`); la semana se copiaba al portapapeles; ResumenHorarios se escribía en su hoja.

**Ahora** (A18, decisión del equipo 2026-12-21): no hay «Guardar». Cada cambio ya queda guardado en el servidor al aplicarlo, con su versión (A11). La API **exporta**: entrega archivos con las mismas filas que la app antigua escribía, y la persona las lleva a la planilla. **Exportar solo lee**: no vacía los cambios aplicados (`edicion.pendientes`) ni sube la versión.

**No se portan** (anotado en el inventario): el lock y la huella de la grilla (`pfHuellaGrilla_`) de R-GUA-02, que los reemplaza la versión del escenario (A11); la ruta de respaldo de R-GUA-05 (`pfGuardarCambiosApp`), propia de la planilla; los respaldos de la estimación (`_EstimacionOriginal`), propios de la hoja (V-22).

**Fuera de esta entrega:** la pantalla (16g); escribir de vuelta en la planilla de Google; un historial permanente de cambios (MOCKUP 2, pregunta a Ignacio); el componente F (ver «Componente F»).

## Datos e interfaces

Módulos nuevos en `backend/app/escenarios/`:
- `exportar.py`: arma cada tabla (`archivos.Tabla`: nombre de la hoja, filas y qué filas son encabezado) llamando al motor. Sin reglas de negocio.
- `archivos.py`: escribe el XLSX (una hoja por tabla) o el CSV (una tabla).
- `rutas_exportar.py`: las dos rutas, instaladas desde `rutas.instalar`.

### `GET /escenarios/{id}/exportar`

Qué se puede exportar ahora y cuánto cambió (para la 16g):

```json
{"escenarioId": "…", "version": 7,
 "tablas": [{"tabla": "celdas", "hoja": "Celdas cambiadas", "disponible": true, "motivo": null},
            {"tabla": "estimacion", "hoja": "Estimación", "disponible": false,
             "motivo": "Todavía no hay fotografía del semestre: genera la predicción."}, …],
 "cambios": {"celdas": 4, "marcasA3": 1, "excepciones": 0}}
```

### `POST /escenarios/{id}/exportar`

```json
{"tablas": ["celdas", "marcasA3", "excepciones"], "formato": "xlsx", "separador": ",",
 "seleccion": {"asignaturas": ["AAA1001"], "profesores": ["EVA"], "salas": [4, "A3"],
               "fuentes": {"PROF": true}, "campos": {"PROF": true, "UNA": false}, "combinacion": ["AAA1001-01"]}}
```

- `tablas`: una o más, sin repetir, en el orden del libro. `formato`: `"xlsx"` (por defecto) o `"csv"`; un CSV lleva **una** tabla. `separador` del CSV: `","` (por defecto) o `";"` (el de Excel en español).
- `seleccion` (solo la usan `horarios` y `semana`): lo marcado en la interfaz. `salas` son columnas Curso **desde 1** (las de `salas` del escenario) o `"A3"`; `campos` y `fuentes`, las claves de `motor.exportar.CAMPOS_POR_DEFECTO` y `FUENTES_POR_DEFECTO`. Sin `seleccion`, todas las asignaturas del horario: el archivo trae el horario completo [PROP].
- Respuesta: el archivo, con `Content-Disposition: attachment; filename="escenario-v<versión>[-<tabla>].<xlsx|csv>"` (el nombre de la tabla si es una sola). Sin nombres de personas ni datos del escenario en el nombre.
- Errores: 404 escenario inexistente; 409 `sin_fotografia` o `fotografia_desactualizada` si se pide `estimacion`; 422 `pedido_mal_formado` (13h) si el pedido no calza; 422 `dato_no_admitido` si la planilla trae un nombre de JS («constructor»).

### Las tablas

| `tabla` | Hoja | Columnas | De dónde sale |
|---|---|---|---|
| `celdas` | Celdas cambiadas | Celda («D7», la de Curso), Bloque, Sala, Curso antes, Actividad antes, Curso después, Actividad después | `motor.cambios.celdas_cambiadas(datos["horarios"], e.grilla, e.catalogo)`: Curso y Actividad de cada sala desde la fila 3 (R-GUA-03 [OBS]). Una celda vacía y una que falta al final de la fila son iguales. |
| `marcasA3` | Marcas A3 | Celda (la de Sala, donde va la marca), Bloque, Sala, Curso, Marca A3 (Poner/Quitar), Restaurar con | `marcas_a3_cambiadas(…, salas_info)`; al quitar una marca: «la fórmula de la sala» o el tipo de la sala (R-GUA-03 [OBS]). |
| `excepciones` | Excepciones | Cambio, Fecha del cambio, Regla, Bloque, Texto de la celda, Autorizado por, Fecha de la autorización, Motivo | Los Cambios aplicados con `excepcion` (RC2, `motor.cambios.mover._registro`). Es el registro que pidió Ignacio. Hoy la API aún no acepta excepciones (13d): la tabla sale con su encabezado. |
| `estimacion` | Estimación | Paralelo, Estimación, En CursosYProfes (Sí/No) | `motor.fotografia.estimaciones_por_fila` con `ocupacion_completa(catalogo, fotografía)` y R de la predicción: `Math.round(ocupación / R)`, ½ hacia arriba (R-GUA-04 [OBS], V-22 [CONF]). Primero los paralelos de CursosYProfes, en orden UTF-16, y después los del horario que no están ahí [PROP]; vacía si la fotografía no conoce el paralelo. Exige la fotografía al día (`consultas.contexto_vigente`). |
| `horarios` | Horarios | Las de `tabla_horarios` con los campos marcados | `grupos_para_exportar(tabla_horarios(…, salas_info, seleccion, datos["directorio"]))` (R-EXP-01): un grupo por asignatura, encabezado en negrita y una fila en blanco entre grupos, como `pfExportarTablaApp` [OBS]. |
| `semana` | Semana | Bloque, Lunes … Viernes | `semana_como_tabla` (R-EXP-02). |
| `resumen` | ResumenHorarios | Código, CATEDRA, AYUDANTIA, TALLER, LABORATORIO | `textos_resumen(e.grilla, códigos, …)` (R-EXP-03). Los códigos son los textos Curso de las clases (sin réplicas), sin repetir y en orden UTF-16 [PROP]: la app no tiene la hoja ResumenHorarios, cuya columna A los daba. |
| `ocupacionSalas` | Ocupación de salas | Bloque y una columna por sala | `ocupacion_de_salas(e.grilla, …, salas_info, config)` (V-16, V-21, RC4). |
| `profesores` | ProfesoresPorActividad | Paralelo, Actividad, Profesor, Origen | `Escenario.tabla_profesores` sobre lo deducido (`profesores.actividades`, V-10, 13f): una fila por profesor. Las tres primeras columnas son las de la hoja que se importa: el archivo se puede volver a importar [PROP]. Reemplaza lo que la app antigua escribía en CursosYProfes!H. |
| `configuracion` | Configuración | Clave, Valor | `e.configuracion` (con `modoVentanas`; sin la clave es el modo antiguo, 13g) y la versión exportada. Lo que no es texto va en JSON. |

`salas_info` es siempre el de la grilla importada (`info_salas(e.datos["horarios"], e.catalogo)`), como en la app antigua; la grilla es la de ahora (`e.grilla`).

### Los archivos [PROP]

- **Nada se vuelve fórmula.** openpyxl guarda como fórmula un texto que empieza con «=»; aquí todo texto se guarda como texto. En el CSV, que no tiene tipos, una celda que empieza con `=`, `+`, `-`, `@`, tabulador o retorno lleva un apóstrofo delante (inyección de fórmulas, OWASP). Se quitan los caracteres de control que el XLSX no admite.
- **El mismo escenario da el mismo archivo.** Las fechas del libro son las de la última versión del escenario (`actualizado`) y las del ZIP son fijas: exportar dos veces, o tras reiniciar el servidor, da los mismos bytes.
- CSV en UTF-8 con BOM (Excel reconoce las tildes), fin de línea `\r\n`, comillas donde hacen falta (una celda con varias líneas va entre comillas).
- Los números (Estimación, la versión) van como número; el resto, como texto, también los códigos («AAA 1001-1»), como pedía `pfExportarTablaApp`.
- Un archivo exportado puede traer nombres de profesores: nunca se guarda en el repositorio. Las pruebas trabajan en memoria y en carpetas temporales.

## Funciones antiguas que cubre

- `celdasCambiadas`, `marcasA3Cambiadas` (portadas en la Sesión 12, `motor/cambios/guardado.py`), `pfEstimacionesPorFila_` (Sesión 7), `tablaHorarios`, `gruposParaExportar`, `semanaComoTabla`, `pfTextosResumen_` (Sesión 12) y la ocupación de salas (RC4): aquí llegan a la API como archivos.
- No se portan, con su motivo en el inventario: `pfHuellaGrilla_` (A11: la versión), `pfGuardarCambiosApp` (R-GUA-05, propia de la planilla). `pfGuardarTodoApp`, `pfEscribirEstimacion_`, `pfExportarTablaApp` y `pfEscribirMarcasA3_` ya estaban en «no migrar».
- `mostrarTabla` (interfaz): la regla H6 (marcar Profesor si hay profesores elegidos y no se tocó a mano) se aplica en la API: con `profesores` y sin `campos.PROF`, la columna va marcada.

## Componente F (`copiarCursosAProfes.gs`)

Qué hace [OBS]: desde la hoja de asignaturas donde está parado el usuario, arma CursosYProfes con una fila por paralelo (la Clave en B y el número en C, de 1 a lo que dice la columna Q), conserva los datos escritos a mano de los paralelos que ya existían (misma clave y número), extiende las fórmulas, respalda la hoja y avisa qué paralelos con datos desaparecen.

Decisión: **ninguna de estas tablas es su equivalente**. F no exporta el horario: prepara la lista de paralelos de un semestre nuevo antes de armar el horario. Ignacio dijo que F se migra «sobre los datos importados» (V-05), pero no está claro qué significa en la web: ¿una tabla exportable con la CursosYProfes nueva (clave, número y los datos que se conservan), o que la app cree los paralelos en el escenario importado? Queda como pregunta (abajo) y su fila del inventario sigue pendiente.

## Reglas y decisiones abiertas

- Obligatoria [CONF equipo, A18]: exportar no vacía los cambios aplicados ni sube la versión. Las rutas solo leen (`Almacen.obtener`, nunca `Almacen.cambio`).
- Obligatoria [OBS, R-GUA-03/04, R-EXP-01 a 03]: las filas son las del motor, sin recalcular nada en la API.
- Preferencias [PROP] de este SPEC: los nombres de hojas y columnas, el orden de la estimación, los códigos del resumen, la selección por defecto (todas las asignaturas), el CSV de una tabla y su apóstrofo ante fórmulas.
- Observado con el escenario B: una clase movida a una sala cuya celda Sala estaba vacía sale en ResumenHorarios como «Lu 1 - 2 ()». `mover_en_grilla` deja la Sala del destino como estaba (R-MOV-08) y en la planilla esa celda tiene la fórmula con el nombre de la sala; en el escenario inventado, las celdas vacías no la tienen. No se corrige aquí.

**Preguntas:**
1. (Ignacio, V-05) Componente F: ¿qué espera en la web? ¿Una tabla exportable con la CursosYProfes nueva para pegar en la planilla, o que la app cree los paralelos del semestre en el escenario? ¿En qué sesión? No frena.
2. (Equipo) ¿El CSV debería usar `;` por defecto? Excel en español separa con `;`; hoy el defecto es `,` y la 16g puede pedir `;`. No frena.
3. (Equipo) ResumenHorarios: ¿los códigos deberían ser otros (por ejemplo, todos los paralelos de CursosYProfes, como la columna A de la hoja)? Hoy son los del horario. No frena.

## Criterios de aceptación

- Dado el escenario B con su predicción y la cadena mover CCC3003-01 (Lu 3-4 → Mi 1-2, S3), cambiar de sala AAA1001-01 (S1 → S3), pedir la A3 de BBB2002-01 y eliminar DDD4004-01 y deshacerlo, cuando se exporta, entonces «Celdas cambiadas» trae exactamente N4, N17, D3 y N3, cada una con lo que dicen la grilla importada y la guardada; «Marcas A3» trae L3 («Poner»); la ocupación, la semana, la tabla y el resumen muestran CCC3003-01 en Mi 1-2 y no en Lu 3-4; y DDD4004 no aparece entre las celdas.
- Dado el mismo escenario, cuando se exporta dos veces (o tras reiniciar el servidor), entonces los archivos son idénticos, la versión y el archivo guardado no cambian y `porDeshacer` sigue en 3.
- Dado un escenario sin predicción, cuando se pide `estimacion`, entonces 409 `sin_fotografia` y `GET …/exportar` la marca `disponible: false` con su motivo; las demás tablas se exportan.
- Dado un texto «=1+1», entonces en el XLSX queda texto y en el CSV sale «'=1+1».

## Verificación de punta a punta

Con el servidor (`backend/CLAUDE.md`) y `fixtures/importacion-a`: importar, predecir, mover una clase y `curl -H "content-type: application/json" -d '{"tablas": ["celdas", "semana", "estimacion"]}' -o /tmp/x.xlsx …/exportar`. Al abrir el XLSX (fuera del repositorio), «Celdas cambiadas» trae las dos celdas del movimiento con su antes y después.

## Entrega

- Pruebas: `tests/test_escenario_exportar.py`, 19 (la cadena, cada tabla contra la grilla guardada, cada CSV contra su hoja con `,` y `;`, dos veces lo mismo, excepciones inyectadas en el archivo, sin predicción, selección y H6, ocho 422, 404, fórmulas). `pytest` completo: 1962 pasan y 1 se salta (la copia real); antes, 1943.
- A mano (2026-12-21) con uvicorn y `fixtures/importacion-a`, escenarios en una carpeta temporal: importar, predecir, mover AAA1001-01 a Lu 3-4 en IBC 2-C. «Celdas cambiadas» trae D3, I3, D4 e I4 (la réplica IBC 2-B va con la clase); la estimación sale con «Sí» para los paralelos de CursosYProfes; el CSV de profesores con `;`; la versión siguió en 3. Los archivos se borraron.
- Ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia; `backend/motor/` no se toca.
- Revisión independiente: pendiente.
