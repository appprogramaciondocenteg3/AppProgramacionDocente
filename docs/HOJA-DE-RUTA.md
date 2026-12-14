# HOJA DE RUTA

Plan de las sesiones que faltan y preguntas abiertas en un solo lugar. Lo hecho en cada sesión está en `PROGRESO.md`; las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13. Este archivo no las repite: si algo choca, mandan esas fuentes.

**Al cerrar una sesión:** marca su fila como hecha, ajusta las siguientes si cambió algo y quita las preguntas respondidas.

Actualizado: 2026-12-11, al cerrar la revisión de la Sesión 12 (905 pruebas; CI en GitHub Actions con Python 3.12/3.13 y Node 22/26). Motor y API: 172 de 300 funciones con paridad (en la Sesión 12, 57: diagnósticos, exportar y 22 ayudantes del navegador que pasan de interfaz al motor). La 12 se adelantó a la 11b porque no depende de ella. Las propuestas del equipo para V-07, V-10 y V-19 se enviaron a Ignacio el 2026-12-11; siguen sin respuesta. 2026-12-14: V-16 resuelta (el equipo ya tiene App_de_horarios.pdf, el manual de la app actual); se quitó de las preguntas abiertas.

## Sesiones

El orden de la Sesión 7 en adelante es una propuesta [PROP]: sigue las dependencias del motor (cada módulo usa el anterior) y se ajusta al escribir el SPEC de cada sesión.

| Sesión | Módulo | Qué incluye y qué decisiones aplican | Paridad | Estado |
|---|---|---|---|---|
| 0–6 | — | Ver `PROGRESO.md` | G-01, G-02, G-03 | Hechas |
| 7 · Fotografía | `fotografia/` | 8 funciones con paridad (asignación, backtracking, mejora local, PF1, estimación por fila). Las 5 de réplicas y regeneración: 2 a `backend/app/` (Sesión 13) y 3 «no migrar» [PROP] | G-04, G-05, G-08 de punta a punta | Hecha |
| 8 · Estado y resumen | `resumen/` | 8 funciones con paridad: `armar_resumen`, `choques_principales` (adelantada de la 12), `etiqueta_bloque` (reclasificada) y 5 textos. El resumen no trae la FO (V-12). HTML → interfaz; `pfResumenDeContexto_` y `pfResumenFotografia` → Sesión 13 | G-06, G-07 de punta a punta | Hecha |
| 9 · Vigencia y recursos | `vigencia.py`, `recursos.py` | 19 funciones con paridad (12 de recursos, 6 huellas y la decisión de `pfRevisarFotografia_`); `pfHuellaPrediccion_` → Sesión 13; 2 «no migrar». Comportamiento antiguo («A, B», conflictos como avisos). V-07, V-10 y V-19: propuestas enviadas, documentadas en specs/vigencia-recursos sin implementar | runTestsPF y Node; escenario B de G-09/G-10 | Hecha |
| 10 · Movimientos | `movimientos/` | 19 funciones con paridad: estimación incremental (sin y con reubicar), sugerencias, mejor destino, el análisis del paralelo completo y `pfResumenTrasMovimiento_` (entró aquí). Modo antiguo por defecto; parte B: `sugerencias_detalladas` con conflictos duros/blandos (lo confirmado de V-07), sin cambiar el orden | G-09, G-10 y en vivo con Node | Hecha |
| 11 · Cambios | `cambios/` | 21 funciones con paridad: PF_Mover (con `pfSalasLibres_`, G-12 parcial), PF_Nuevo, `moverEnGrilla`, la verificación completa (`simularCompleto`, `simularDestino`, `simularAgregar`, `estimarAgregar`, `grillaConClase`), `repartirDeNuevo` (A8) y la lógica de `aplicarMovimiento`, `agregarClase` y `deshacerUltimo` (cambios pendientes con su entrada de deshacer). El trabajo vuelve a armar los recursos sobre la grilla nueva. Parte D (V-07 confirmado, modo `"v07"`): dos clases a la vez bloquea; «no disponible» avisa y se acepta con `agregar_disponibilidad` (Cambio). Sin la clave protegida ni el destino deshabilitado (esperan a Ignacio) | G-11, G-12 `salasLibres` y en vivo con Node | Hecha |
| 11b · Otras ediciones | `cambios/` | R-EDI con `aplicar_cambio` y `deshacer`: cambiar la actividad (`actividad`), marca A3 (`a3`), eliminar una clase o varias (`eliminar`, `eliminarVarios`, con `repartir_de_nuevo`), intercambiar celdas (`intercambio`; `pfIntercambiarCeldas_` sigue «no migrar») y profesores (`profesores`). `aplicarCambioSala`/`cambiarSala` | En vivo con Node (`cargar-cliente.js`) | **Siguiente** |
| 12 · Diagnósticos y exportar | `diagnosticos/`, `exportar/` | 57 funciones con paridad: combinaciones (G-12 completo), reparto y su frase, horas de MALLAS, choques de malla, fuera de la planilla, conflictos de profesores, A3, salas propias, distribución y sobrecupo; exportar lo útil (V-16): textos de ResumenHorarios, la tabla de horarios y la semana como filas (sin archivos); `celdasCambiadas`/`marcasA3Cambiadas` a `cambios/guardado.py`. Modos aparte, el antiguo por defecto: `"v21"` (reservas como bloqueo de sala) y `"v07"` (conflictos con su tipo). Adelantada a la 11b | G-12, runTestsPF y en vivo con Node | Hecha |
| Normalización corregida | `catalogo/` | B-01 y B-03 corregidos (V-09) | G-03 en modo antiguo | Espera V-09 (B-02) |
| 13 · API e importación | `backend/app/` | Endpoint de la fotografía con su resumen (reemplaza a `pfResumenFotografia` y `pfResumenDeContexto_`, sin la caché de Sheets). XLSX por encabezado, informe de validación, filas malas se saltan con aviso (A3, V-03); hojas que no se leen (V-18); escenario en memoria; G y F. R desde la predicción (V-11) y configuración del escenario (`usarBusquedaLocal`): reemplazan a `pfSugerenciaReplicas_` y `pfFijarMejoraLocal_`. Endpoint de regenerar (reemplaza a `pfRegenerarFotografia`; crea la entrada de deshacer `regeneracion`, que `cambios.deshacer` ya restaura). Guardar los cambios (R-GUA-02…05: `pfGuardarCambiosApp`, `pfGuardarTodoApp`, lock y huella; la `foto` final y `marcasA3`; las celdas y marcas A3 cambiadas ya salen de `cambios.celdas_cambiadas` y `cambios.marcas_a3_cambiadas`). Archivos de exportar (XLSX o CSV) con las filas de `motor.exportar` (`tabla_horarios`, `semana_como_tabla`, `textos_resumen`); el `directorio` y la selección de la interfaz llegan como parámetros. Las 37 funciones de PF_Io que siguen «(revisar destino)»: lectura de hojas, caché y vista de la planilla. Ids de bloque desde HTTP: convertir con `int` y validar 0…34 antes del motor (aviso 4 de la Sesión 10). Decodificar `D.prediccion` (`filasPrediccion`) y leer la hoja de `pfOpcionesSala` | API y caso fijo (V-02) | Pendiente |
| 14 · Predicción | `prediccion.py` | Componente D. Optativos faltantes `OPT_…` (V-20). Probablemente 2 sesiones | Por definir | Pendiente |
| 15 · Evaluación de la FO | `fo.py` | Componente E. Si entra con alfa editable, portar el `pow` de fdlibm (SPEC metricas) | Por definir | En duda (V-12) |
| 16+ · Interfaz | `frontend/` | Angular, una sesión por pantalla. Ingreso con correo institucional y rol de coordinación (A7) | `ng test` | Pendiente |
| Scraping de profesores | por definir | Programa de K1 (V-06); sus datos no van al repositorio | — | Espera el archivo |
| Despliegue | servidor | FastAPI en el servidor propio (A5) y D5 | — | Faltan los datos del servidor |

Tareas transversales:
- 37 funciones siguen como «`backend/motor/` (revisar destino)» en el INVENTARIO, todas de PF_Io (lectura de hojas, caché, vista de la planilla): las asigna la Sesión 13. Ya no queda ninguna «(diagnosticos.py, cambios.py o exportar.py)».

## Preguntas abiertas

### Para Ignacio

| Id | Pregunta | Afecta a |
|---|---|---|
| V-03 | ¿A qué tabla se refería? ¿«Saltar la fila» en HorariosYSalas es todo el bloque o solo la clase? | 13 |
| V-04 | ¿Se puede importar una PREDICCION ya hecha? | 13, 14 |
| V-06 | Envío del script de K1 | Scraping |
| V-07 | ¿La clave protegida sigue siendo un aviso o bloquea? Propuesta enviada el 2026-12-11: configurable, «aviso» o «bloqueo con excepción» (specs/vigencia-recursos). Y un destino bloqueado (dos clases a la vez), ¿va después de los que solo avisan? (specs/movimientos, pregunta 1). En la Sesión 11 la clave protegida sigue como aviso también en el modo `"v07"` | 11b, 13 |
| V-09 | ¿Qué se hace con B-02 (`IER010-100`)? ¿`MAT1002-X` = `MAT1002-01`? ¿Qué pasa con «`-XX` = de servicio»? | Normalización corregida |
| V-10 | ¿Cómo se lee del XLSX actual el profesor de cada actividad? (con el equipo) Propuesta enviada el 2026-12-11: R-PRO-02 «deducida» y corregible + hoja opcional ProfesoresPorActividad | 13 |
| V-12 | ¿La falta de semilla en evaluar_fo es intencional? | 15 |
| V-18 | ¿Se usa la hoja «Tabla horarios»? | 13 |
| V-19 | Responderle que la hoja de la estimación es CursosYProfes. ¿Cómo se calcula la carga del profesor? Propuesta y preguntas enviadas el 2026-12-11 (bloques por actividad, horas por bloque, compartida o dividida); el equipo compara con la fórmula de la planilla fuera del repositorio | 13 |
| V-20 | ¿De qué dato sale el porcentaje de avance? ¿Dónde se configura la cantidad de optativos por carrera? ¿Qué significan `_0`, `_1` y `_2`? ¿Cómo los trata la simulación? | 14 |
| SPEC metricas | (1) Una ventana ideal vacía o 0 multiplica la razón de ventanas de la FO por un millón: ¿se normaliza? (2) Tres clases en el mismo bloque suman 14 ventanas: ¿es lo esperado? | 15 (1); ventanas del resumen (2) |
| SPEC fotografia 1 | (con el equipo, V-11) ¿De qué dato de la predicción importada sale R (parámetro de réplicas, columna o celda)? | 13, 14 |
| SPEC fotografia 3 | Un bloque raro (`NaN`) cuenta como Vi 9-10 (bloque 32) en el reparto: ¿la importación salta esa fila con aviso, como las fechas (V-03)? | 13 |
| SPEC cambios 3 | (A8) Con un laboratorio en dos salas del mismo bloque, mover una de las dos clases: «solo a los afectados» quita el bloque entero del paralelo y «repartir de nuevo» lo conserva (la otra sala sigue). ¿Cuál es el correcto? Se reproducen las dos | 11b, 13 |
| SPEC diagnosticos 1 | (V-21) «PEDIDA» ya sigue como excluida (HANDOFF §4.9). ¿«RESERVA …» (sin «-DO») y «reservado …» en minúsculas también bloquean la sala? El modo `"v21"` [PROP] toma todo lo que empieza por «RESERV», sin distinguir mayúsculas | 13 |
| SPEC diagnosticos 2 | (V-21) ¿El bloqueo aparece en la ocupación de salas exportada y se puede borrar en lote como las excluidas? Hoy, en el modo `"v21"`, ni una cosa ni la otra | 13, 16+ |

### Para el equipo

| Id | Pregunta | Antes de |
|---|---|---|
| V-02 | ¿Dónde se guarda la copia anonimizada 2027-1 con su resultado esperado (no puede ir al repositorio)? ¿Basta la anonimización? | 13 |
| V-07 | Un destino que bloquea, ¿se quita o se muestra deshabilitado? ¿Cómo se guarda la disponibilidad modificada? ¿Se avisan los choques de profesor importados (también en R-DIA-03: SPEC diagnosticos 3)? Propuesta del equipo enviada a Ignacio para validar el 2026-12-11: deshabilitado al final con motivo; Cambio con `origen`; aviso al importar sin bloquear. Sesión 11: la disponibilidad aceptada ya es un Cambio (`agregar_disponibilidad`); falta el destino deshabilitado y `origen` | 11b, 13 |
| V-09 | ¿Se conserva el modo antiguo de normalización para las pruebas de paridad? | Normalización corregida |
| V-12 | ¿El componente E (`fo.py`, 46 funciones) sigue en el alcance? | 15 |
| D2 / V-13 | ¿La estimación de movimientos se duplica en TypeScript? Datos: Sesión 7, una fotografía de 2 000 alumnos tarda 0,96 s en Python y 0,13 s en Node (con mejora local); la verificación completa arma una por destino. Sesión 10, sugerencias de 35 destinos (2 000 alumnos, 208 inscritos): sin reubicar 0,14 s en Python y 0,011 s en Node; reubicando 1,24 s y 0,16 s (6 000 alumnos: 3,3 s y 0,43 s). El 84 % reubicando está en `asignar_alumno` (specs/movimientos, «Entrega»). Sesión 11, una verificación completa (`simular_completo`) con 2 000 alumnos: 0,53 s en Python y 0,069 s en Node con mejora local; «Verificar todos» hace hasta 34 (specs/cambios, «Entrega», pregunta 2) | 13, 16+ |
| SPEC cambios 1 | La disponibilidad aceptada se escribe en la grilla, para que deshacer y exportar la traten como cualquier celda: en la columna donde la sigla ya aparece y, si no aparece, en «Disponibilidad» (corregido en la revisión de la Sesión 11: antes decía «Disponibilidad Agregados»). ¿Ese lugar, «Disponibilidad Agregados» por defecto, o una tabla aparte con `origen`? | 13 |
| SPEC movimientos 2 | Reubicando, la elección guardada por combinación de asignaturas se reutiliza aunque la ocupación haya cambiado (aproximación del original). Fuera del modo antiguo, ¿se conserva o se vuelve a elegir por alumno? | 11b |
| D3 / V-14 | Persistencia del escenario sin base de datos | 13 |
| D5 | ¿El frontend va en GitHub Pages o en el mismo servidor de FastAPI? | Despliegue |
| SPEC fotografia 2 | ¿Se confirma no portar `pfSugerenciaReplicas_` (la nota del 2026-12-10 decía «se sigue portando por paridad»)? | 13 |
| SPEC resumen 1 | `numero` toma los 2 últimos caracteres del paralelo (`IER010-100` → «0»): ¿la pantalla muestra el sufijo real o `numero`? | 16+ |
| SPEC resumen 2 | `servicio` en `choquesTop` siempre es `false`: ¿la API lo conserva o lo quita? | 13 |
| SPEC fotografia 4 | PF1 falla sin avisar con más de 46 656 paralelos: si se usa para caché o persistencia (D3/V-14), ¿se valida el tamaño o se cambia el formato? | 13 |
