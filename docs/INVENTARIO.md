# INVENTARIO — funciones del código antiguo y su destino

Lista de control de la migración. Cada fila es una función de `legacy/apps-script-2026-12-07/`.
**Borrador generado automáticamente** el 2026-12-09 con un script que recorre el código: el destino y el estado son
una propuesta inicial que el equipo debe revisar. Nada aquí está confirmado por Ignacio.

## Cómo se usa

- Antes de portar una función: lee su original (archivo:línea), las reglas del HANDOFF que cita la fila y esta fila.
- La columna HANDOFF cita por identificador estable (R-xxx-nn, V-nn, B-nn, G-nn; un prefijo como `R-MOV` abarca
  todas sus reglas) o, sin identificador, por «HANDOFF v2, título de la sección». Nunca por número de sección.
- Al terminar, cambia el estado. Una función no está «con paridad» hasta que su prueba compara
  contra los resultados del código antiguo (`tools/paridad/`).
- Si una función se divide, se fusiona o cambia de destino, anótalo en la fila.
- Las tarjetas del tablero (GitHub Projects) son funcionalidades; cada SPEC cita las filas que cubre.

**Estados:** `pendiente` → `portada` → `probada` → `con paridad` · `no migrar (…)` · `decisión pendiente (…)` · `portar como pruebas`

**Cómo se clasificó (heurística):**
- Una función que usa SpreadsheetApp, CacheService, PropertiesService, LockService, HtmlService, `getRange`,
  `google.script` u otras APIs de Apps Script quedó como «no migrar (plataforma Sheets)». Revisa las que mezclan
  lógica con lectura de hojas: la lógica sí se migra (por ejemplo, partes de `pfRegenerarFotografia_` o `pfGuardarTodoApp`).
- En `PF_App.html`, las funciones que calculan algo (diagnósticos, cambios, exportaciones) van al motor; el resto es interfaz.

## Resumen

| | Funciones |
|---|---|
| Total | 537 |
| Pendiente (motor o API) | 203 |
| Pendiente (interfaz) | 162 |
| No migrar | 82 |
| Decisión pendiente | 84 |
| Portar como pruebas | 4 |

## PF_Todo.gs › PF_Indice

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfConfigPorDefecto` | PF_Todo.gs:40 | PF_Indice | backend/motor/dominio/config.py | R-NOR, R-CAT, R-FOT | portada |
| `pfFmt_` | PF_Todo.gs:109 | PF_Indice | backend/motor/dominio/formato.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfMiles_` | PF_Todo.gs:120 | PF_Indice | backend/motor/dominio/formato.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfLeerReplicas_` | PF_Todo.gs:131 | PF_Indice | backend/motor/dominio/catalogo.py | R-NOR, R-CAT, R-FOT | pendiente |
| `pfTexto_` | PF_Todo.gs:139 | PF_Indice | backend/motor/dominio/normalizacion.py (texto) | R-NOR, R-CAT, R-FOT | con paridad |
| `pfRandom_` | PF_Todo.gs:144 | PF_Indice | backend/motor/dominio/azar.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfBarajar_` | PF_Todo.gs:155 | PF_Indice | backend/motor/dominio/azar.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfNormalizarDia_` | PF_Todo.gs:163 | PF_Indice | backend/motor/dominio/normalizacion.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfNormalizarParalelo_` | PF_Todo.gs:169 | PF_Indice | backend/motor/dominio/normalizacion.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfCursoDesdeParalelo_` | PF_Todo.gs:184 | PF_Indice | backend/motor/dominio/normalizacion.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfEsExterno_` | PF_Todo.gs:193 | PF_Indice | backend/motor/dominio/normalizacion.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfNormalizarCurso_` | PF_Todo.gs:202 | PF_Indice | backend/motor/dominio/normalizacion.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfColumnasDeSala_` | PF_Todo.gs:213 | PF_Indice | — | R-NOR, R-CAT, R-FOT | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfValidarColumnas_` | PF_Todo.gs:229 | PF_Indice | — | R-NOR, R-CAT, R-FOT | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfLetraColumna_` | PF_Todo.gs:254 | PF_Indice | — | R-NOR, R-CAT, R-FOT | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfConstruirCatalogo_` | PF_Todo.gs:272 | PF_Indice | backend/motor/dominio/catalogo.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfCursosPorAlumno_` | PF_Todo.gs:357 | PF_Indice | backend/motor/dominio/catalogo.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfConstruirFotografia_` | PF_Todo.gs:381 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfAsignarAlumno_` | PF_Todo.gs:402 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfOcupacionDesdeFotografia_` | PF_Todo.gs:436 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfOcupacionCompleta_` | PF_Todo.gs:450 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfCambiarOcupacion_` | PF_Todo.gs:458 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | portada |
| `pfCeros_` | PF_Todo.gs:464 | PF_Indice | backend/motor/dominio/ventanas.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfSumarBloques_` | PF_Todo.gs:470 | PF_Indice | backend/motor/dominio/ventanas.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfBacktrack_` | PF_Todo.gs:485 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfBusquedaLocal_` | PF_Todo.gs:519 | PF_Indice | backend/motor/dominio/fotografia.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfVentanaDeConteos_` | PF_Todo.gs:562 | PF_Indice | backend/motor/dominio/ventanas.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfBloquesDesdeConteos_` | PF_Todo.gs:568 | PF_Indice | backend/motor/dominio/ventanas.py | R-NOR, R-CAT, R-FOT | con paridad |
| `pfColumnasReplica_` | PF_Todo.gs:580 | PF_Indice | backend/motor/dominio/catalogo.py (_salas_reales, por nombre de sala) | R-NOR, R-CAT, R-FOT | con paridad |
| `pfIdsBloques_` | PF_Todo.gs:597 | PF_Indice | backend/motor/dominio/semana.py (id_bloque) | R-NOR, R-CAT, R-FOT | probada |
| `pfEtiquetaBloque_` | PF_Todo.gs:608 | PF_Indice | backend/motor/dominio/semana.py | R-NOR, R-CAT, R-FOT | probada |

## PF_Todo.gs › PF_Metricas

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfVentana_` | PF_Todo.gs:628 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfVentanaCruda_` | PF_Todo.gs:657 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfVentanaDia_` | PF_Todo.gs:686 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfUmbralVentana_` | PF_Todo.gs:708 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfPenalizarVentana_` | PF_Todo.gs:712 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfBloquesDeAlumno_` | PF_Todo.gs:716 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfChoques_` | PF_Todo.gs:726 | PF_Metricas | backend/motor/dominio/ventanas.py | R-MET | con paridad |
| `pfMetricasAlumno_` | PF_Todo.gs:736 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfEstadoDesdeFotografia_` | PF_Todo.gs:750 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfDesbalanceAsignatura_` | PF_Todo.gs:773 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfDesbalancePromedio_` | PF_Todo.gs:798 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfRazones_` | PF_Todo.gs:810 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | con paridad |
| `pfDistribucion_` | PF_Todo.gs:834 | PF_Metricas | backend/motor/dominio/metricas.py | R-MET | probada |

## PF_Todo.gs › PF_Recursos

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfProfesoresDeClase_` | PF_Todo.gs:879 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfParalelosConTaller_` | PF_Todo.gs:896 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfNombreComparable_` | PF_Todo.gs:907 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfBuscarColumna_` | PF_Todo.gs:913 | PF_Recursos | — | R-PRO, R-MOV-04, R-MOV-07 | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfSepararIniciales_` | PF_Todo.gs:920 | PF_Recursos | backend/motor/dominio/recursos.py (_iniciales) | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfRecursos_` | PF_Todo.gs:934 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfProfesorDelParalelo_` | PF_Todo.gs:1005 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | portada |
| `pfOtrosEn_` | PF_Todo.gs:1024 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfConflictos_` | PF_Todo.gs:1038 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfSiglaDeProfesor_` | PF_Todo.gs:1072 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | con paridad |
| `pfPuedeEnBloque_` | PF_Todo.gs:1082 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | probada |
| `pfListaProfesores_` | PF_Todo.gs:1090 | PF_Recursos | backend/motor/dominio/recursos.py | R-PRO, R-MOV-04, R-MOV-07 | portada |

## PF_Todo.gs › PF_Delta

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfIndiceInverso_` | PF_Todo.gs:1110 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfClonarEstado_` | PF_Todo.gs:1122 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfMoverEnHistograma_` | PF_Todo.gs:1136 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfBloquesConMovimiento_` | PF_Todo.gs:1143 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfPrepararMovimiento_` | PF_Todo.gs:1165 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfMetricasTrasMover_` | PF_Todo.gs:1201 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfAplicarMovimiento_` | PF_Todo.gs:1228 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfSugerencias_` | PF_Todo.gs:1348 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfCompararSugerencias_` | PF_Todo.gs:1379 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |
| `pfSugerenciaMejora_` | PF_Todo.gs:1388 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | probada |
| `pfMejorDestino_` | PF_Todo.gs:1398 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | probada |
| `pfChoquesDelParalelo_` | PF_Todo.gs:1415 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfConflictosDelParalelo_` | PF_Todo.gs:1442 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfChoquesPorBloque_` | PF_Todo.gs:1486 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfConflictosDelBloque_` | PF_Todo.gs:1508 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfBloquesDelParalelo_` | PF_Todo.gs:1535 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfPorQueReparto_` | PF_Todo.gs:1564 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfCambiosDesdeFoto_` | PF_Todo.gs:1640 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | pendiente |
| `pfDiagnosticoReparto_` | PF_Todo.gs:1661 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfCombinaciones_` | PF_Todo.gs:1722 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfHorasDelParalelo_` | PF_Todo.gs:1823 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfComparaHoras_` | PF_Todo.gs:1835 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfRevisarHoras_` | PF_Todo.gs:1851 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfTextoHoras_` | PF_Todo.gs:1871 | PF_Delta | backend/motor/dominio/diagnosticos.py | R-MOV, R-DIA | pendiente |
| `pfContexto_` | PF_Todo.gs:1877 | PF_Delta | backend/motor/dominio/movimientos.py | R-MOV, R-DIA | con paridad |

## PF_Todo.gs › PF_Marcas

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfColorPorSeveridad_` | PF_Todo.gs:1910 | PF_Marcas | backend/motor/dominio/diagnosticos.py | V-05 (componente C) | revisar (marcas en la hoja → capa visual) |
| `pfRangoGrilla_` | PF_Todo.gs:1918 | PF_Marcas | — | V-05 (componente C) | no migrar (plataforma Sheets) |
| `pfAjustarMatriz_` | PF_Todo.gs:1923 | PF_Marcas | backend/motor/dominio/diagnosticos.py | V-05 (componente C) | revisar (marcas en la hoja → capa visual) |
| `pfGuardarFormatoPrevio_` | PF_Todo.gs:1937 | PF_Marcas | — | V-05 (componente C) | no migrar (plataforma Sheets) |
| `pfLeerFormatoPrevio_` | PF_Todo.gs:1954 | PF_Marcas | — | V-05 (componente C) | no migrar (plataforma Sheets) |
| `pfMarcarChoques` | PF_Todo.gs:1970 | PF_Marcas | — | V-05 (componente C) | no migrar (plataforma Sheets) |
| `pfQuitarMarcas` | PF_Todo.gs:2094 | PF_Marcas | — | V-05 (componente C) | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_Io

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfInstalar` | PF_Todo.gs:2145 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfAgregarMenu` | PF_Todo.gs:2160 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfEmpezar_` | PF_Todo.gs:2187 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLibro_` | PF_Todo.gs:2191 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfHojaOpcional_` | PF_Todo.gs:2197 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfOlvidarHojas_` | PF_Todo.gs:2204 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfNombreHojaAsignaturas_` | PF_Todo.gs:2209 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerParalelosCursos_` | PF_Todo.gs:2222 | PF_Io | backend/motor/dominio/catalogo.py (listas_del_semestre: la parte que no lee la hoja) | R-FOT, R-VIG, R-GUA | con paridad |
| `pfListasSemestre_` | PF_Todo.gs:2244 | PF_Io | backend/motor/dominio/catalogo.py (config_con_listas; sin caché) | R-FOT, R-VIG, R-GUA | portada |
| `pfSumarCursosFueraDeLista_` | PF_Todo.gs:2275 | PF_Io | backend/motor/dominio/catalogo.py (listas_del_semestre: la parte que no lee la hoja) | R-FOT, R-VIG, R-GUA | con paridad |
| `pfLeerHorasMallas_` | PF_Todo.gs:2307 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfHorasDeMallas_` | PF_Todo.gs:2320 | PF_Io | backend/motor/dominio/diagnosticos.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerAsignaturasSemestre_` | PF_Todo.gs:2338 | PF_Io | backend/motor/dominio/catalogo.py (listas_del_semestre: la parte que no lee la hoja) | R-FOT, R-VIG, R-GUA | con paridad |
| `pfLeerConfig_` | PF_Todo.gs:2367 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarConfig` | PF_Todo.gs:2404 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfHoja_` | PF_Todo.gs:2416 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfHashFilas_` | PF_Todo.gs:2444 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfHuellaParalelos_` | PF_Todo.gs:2462 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfHuellaConfigFoto_` | PF_Todo.gs:2472 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfClaveHuellaPrediccion_` | PF_Todo.gs:2484 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerPrediccion_` | PF_Todo.gs:2488 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfHuellaPrediccion_` | PF_Todo.gs:2495 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfCompararOrigen_` | PF_Todo.gs:2508 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerMetaFotografia_` | PF_Todo.gs:2520 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfOlvidarMeta_` | PF_Todo.gs:2536 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfRevisarFotografia_` | PF_Todo.gs:2541 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfSugerenciaReplicas_` | PF_Todo.gs:2561 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfPreguntarRegeneracionUi_` | PF_Todo.gs:2588 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfFijarMejoraLocal_` | PF_Todo.gs:2603 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfChoquesPrincipales_` | PF_Todo.gs:2617 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | con paridad |
| `pfArmarResumen_` | PF_Todo.gs:2669 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | con paridad |
| `pfFilasResumen_` | PF_Todo.gs:2706 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfDistribucionTexto_` | PF_Todo.gs:2717 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfBloquesTexto_` | PF_Todo.gs:2721 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfTextoResumen_` | PF_Todo.gs:2726 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfEscaparHtml_` | PF_Todo.gs:2744 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfHtmlResumen_` | PF_Todo.gs:2750 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfMostrarResumenUi_` | PF_Todo.gs:2799 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfVerResumen` | PF_Todo.gs:2810 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfResumenDeContexto_` | PF_Todo.gs:2821 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfResumenTrasMovimiento_` | PF_Todo.gs:2836 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfVistaPrevia` | PF_Todo.gs:2854 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfResumenFotografia` | PF_Todo.gs:2872 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfTextoModo_` | PF_Todo.gs:2884 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfPreguntarReplicasUi_` | PF_Todo.gs:2895 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfRegenerarFotografia_` | PF_Todo.gs:2917 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfPintarExcluidas_` | PF_Todo.gs:3025 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfNotaExcluida_` | PF_Todo.gs:3076 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfDemandaSinParalelo_` | PF_Todo.gs:3090 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfTextoFiltroAsignaturas_` | PF_Todo.gs:3121 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfNumeroColumna_` | PF_Todo.gs:3169 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfEstimacionesPorFila_` | PF_Todo.gs:3182 | PF_Io | backend/motor/dominio/fotografia.py (estimacion, el valor por fila) | R-FOT, R-VIG, R-GUA | con paridad |
| `pfTramos_` | PF_Todo.gs:3204 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerRespaldoEstimacion_` | PF_Todo.gs:3222 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarRespaldoEstimacion_` | PF_Todo.gs:3237 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfFormulaOriginal_` | PF_Todo.gs:3254 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfEscribirEstimacion_` | PF_Todo.gs:3266 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfResumenEstimacion_` | PF_Todo.gs:3316 | PF_Io | backend/motor/dominio/resumen.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfRestaurarEstimacion` | PF_Todo.gs:3323 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfRegenerarFotografia` | PF_Todo.gs:3344 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfFijarReplicas_` | PF_Todo.gs:3371 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfDatosRegenerar` | PF_Todo.gs:3383 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfListaProfesores` | PF_Todo.gs:3390 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfFilaDeCurso_` | PF_Todo.gs:3401 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfAsignarProfesor` | PF_Todo.gs:3413 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfTextoReplicas` | PF_Todo.gs:3450 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfCambiarReplicas` | PF_Todo.gs:3456 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfRegenerarDesdePanel` | PF_Todo.gs:3468 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfEscribirFotografia_` | PF_Todo.gs:3480 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfClavesFoto_` | PF_Todo.gs:3515 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfCodificarFotografia_` | PF_Todo.gs:3522 | PF_Io | backend/motor/dominio/fotografia.py (codificar) | R-FOT, R-VIG, R-GUA | con paridad |
| `pfDecodificarFotografia_` | PF_Todo.gs:3544 | PF_Io | backend/motor/dominio/fotografia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfGuardarFotoCache_` | PF_Todo.gs:3565 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerFotoCache_` | PF_Todo.gs:3580 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfLeerFotografia_` | PF_Todo.gs:3595 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfHash_` | PF_Todo.gs:3617 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfHuellaEstado_` | PF_Todo.gs:3628 | PF_Io | backend/motor/dominio/vigencia.py | R-FOT, R-VIG, R-GUA | pendiente |
| `pfMarcaFotografia_` | PF_Todo.gs:3633 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfCache_` | PF_Todo.gs:3639 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfCacheGet_` | PF_Todo.gs:3643 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfCachePrecargar_` | PF_Todo.gs:3653 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfCachePut_` | PF_Todo.gs:3678 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfContextoVivo_` | PF_Todo.gs:3689 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfContextoDesdeHorario_` | PF_Todo.gs:3703 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfPanelHtml_` | PF_Todo.gs:3747 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfAbrirPanel` | PF_Todo.gs:3754 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfAbrirPanelAncho` | PF_Todo.gs:3766 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfCeldaActiva_` | PF_Todo.gs:3775 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfEsHojaVista_` | PF_Todo.gs:3791 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfClaveCelda_` | PF_Todo.gs:3801 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfBloqueDeVista_` | PF_Todo.gs:3815 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfParsearVista_` | PF_Todo.gs:3831 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfResolverVista_` | PF_Todo.gs:3851 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfResolverCurso_` | PF_Todo.gs:3904 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfCeldaSeleccionada` | PF_Todo.gs:3938 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfSalaDeColumna_` | PF_Todo.gs:3947 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfClaveAnalisis_` | PF_Todo.gs:3959 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfAnalizarSeleccion` | PF_Todo.gs:3970 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfAnalizarEn` | PF_Todo.gs:3982 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfDesdeVista_` | PF_Todo.gs:3996 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfPrecargar` | PF_Todo.gs:4006 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfUbicarParalelo_` | PF_Todo.gs:4026 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfIrAParalelo` | PF_Todo.gs:4047 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfSeleccionarCelda` | PF_Todo.gs:4069 | PF_Io | — | R-FOT, R-VIG, R-GUA | no migrar (plataforma Sheets) |
| `pfAnalizarEnCelda_` | PF_Todo.gs:4076 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfAnalizarCelda_` | PF_Todo.gs:4105 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |
| `pfArmarAnalisis_` | PF_Todo.gs:4185 | PF_Io | backend/motor/dominio/ (revisar destino) | R-FOT, R-VIG, R-GUA | pendiente |

## PF_Todo.gs › PF_Mover

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfIdBloqueDeFila_` | PF_Todo.gs:4314 | PF_Mover | — | R-MOV, R-EDI | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfFilaDeBloque_` | PF_Todo.gs:4322 | PF_Mover | backend/motor/dominio/salas.py (etiqueta_de_id) | R-MOV, R-EDI | con paridad |
| `pfSalas_` | PF_Todo.gs:4333 | PF_Mover | — | R-MOV, R-EDI | no migrar (lee la grilla; el formato nuevo trae el orden explícito, ver specs/importacion) |
| `pfEsMarcaA3_` | PF_Todo.gs:4358 | PF_Mover | backend/motor/dominio/cambios.py | R-MOV, R-EDI | pendiente |
| `pfOffsetsAMover_` | PF_Todo.gs:4364 | PF_Mover | backend/motor/dominio/cambios.py | R-MOV, R-EDI | pendiente |
| `pfOffsetsALimpiar_` | PF_Todo.gs:4377 | PF_Mover | backend/motor/dominio/cambios.py | R-MOV, R-EDI | pendiente |
| `pfSalasLibres_` | PF_Todo.gs:4387 | PF_Mover | backend/motor/dominio/salas.py | R-MOV, R-EDI | con paridad |
| `pfValidarOrigen_` | PF_Todo.gs:4415 | PF_Mover | backend/motor/dominio/cambios.py (mover_clase) | R-MOV, R-EDI | probada |
| `pfEstudiantesDeCelda_` | PF_Todo.gs:4426 | PF_Mover | backend/motor/dominio/cambios.py | R-MOV, R-EDI | pendiente |
| `pfOpcionesSala` | PF_Todo.gs:4432 | PF_Mover | backend/motor/dominio/cambios.py | R-MOV, R-EDI | pendiente |
| `pfIntercambiarCeldas_` | PF_Todo.gs:4454 | PF_Mover | — | R-MOV, R-EDI | no migrar (plataforma Sheets) |
| `pfAplicarReubicaciones_` | PF_Todo.gs:4486 | PF_Mover | — | R-MOV, R-EDI | no migrar (plataforma Sheets) |
| `pfEscribirColumnaFotografia_` | PF_Todo.gs:4506 | PF_Mover | — | R-MOV, R-EDI | no migrar (plataforma Sheets) |
| `pfMoverParalelo` | PF_Todo.gs:4517 | PF_Mover | backend/motor/dominio/cambios.py (solo las validaciones de R-MOV-10) | R-MOV, R-EDI | probada |

## PF_Todo.gs › PF_Nuevo

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfSiguienteNumero_` | PF_Todo.gs:4657 | PF_Nuevo | backend/motor/dominio/cambios.py | R-ASG | pendiente |
| `pfPropuestaNuevo_` | PF_Todo.gs:4681 | PF_Nuevo | backend/motor/dominio/cambios.py | R-ASG | pendiente |
| `pfParalelosSinHorario_` | PF_Todo.gs:4709 | PF_Nuevo | backend/motor/dominio/cambios.py | R-ASG | pendiente |
| `pfValoresParalelosCursos_` | PF_Todo.gs:4723 | PF_Nuevo | — | R-ASG | no migrar (plataforma Sheets) |
| `pfPropuestaParaleloNuevo` | PF_Todo.gs:4731 | PF_Nuevo | — | R-ASG | no migrar (plataforma Sheets) |
| `pfCrearParalelo` | PF_Todo.gs:4763 | PF_Nuevo | — | R-ASG | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_Congelar

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfHojaDeFormulas_` | PF_Todo.gs:4880 | PF_Congelar | — | R-EXP-03 | no migrar (plataforma Sheets) |
| `pfTramosConFormula_` | PF_Todo.gs:4883 | PF_Congelar | — | R-EXP-03 | no migrar (plataforma Sheets) |
| `pfRespaldoDeFormulas_` | PF_Todo.gs:4894 | PF_Congelar | — | R-EXP-03 | no migrar (plataforma Sheets) |
| `pfFormulasDeRespaldo_` | PF_Todo.gs:4897 | PF_Congelar | — | R-EXP-03 | no migrar (plataforma Sheets) |
| `pfEscribirPorTramos_` | PF_Todo.gs:4904 | PF_Congelar | — | R-EXP-03 | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_ResumenHorarios

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfColumnasResumen_` | PF_Todo.gs:4932 | PF_ResumenHorarios | backend/motor/dominio/exportar.py | R-EXP-03 | pendiente |
| `pfTextosResumen_` | PF_Todo.gs:4944 | PF_ResumenHorarios | backend/motor/dominio/exportar.py | R-EXP-03 | pendiente |
| `pfActualizarResumenHorarios` | PF_Todo.gs:4970 | PF_ResumenHorarios | — | R-EXP-03 | no migrar (plataforma Sheets) |
| `pfAvisarResumen_` | PF_Todo.gs:5012 | PF_ResumenHorarios | — | R-EXP-03 | no migrar (plataforma Sheets) |

## PF_Todo.gs › PF_App (servidor)

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfMotorJs_` | PF_Todo.gs:5054 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfHtmlApp_` | PF_Todo.gs:5066 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfAbrirApp` | PF_Todo.gs:5073 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfAppWeb` | PF_Todo.gs:5082 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfHuellaGrilla_` | PF_Todo.gs:5090 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfFotoGrilla_` | PF_Todo.gs:5106 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfLeerUltimaGrilla_` | PF_Todo.gs:5116 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarUltimaGrilla_` | PF_Todo.gs:5124 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfHuellaApp` | PF_Todo.gs:5133 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfProfesoresDeCursos_` | PF_Todo.gs:5144 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfLeerDirectorio_` | PF_Todo.gs:5163 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfDatosApp` | PF_Todo.gs:5182 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfAgregarClase_` | PF_Todo.gs:5239 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarFotografiaApp` | PF_Todo.gs:5273 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfCeldaDeClase_` | PF_Todo.gs:5294 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |
| `pfCambiarActividad_` | PF_Todo.gs:5306 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfEliminarClase_` | PF_Todo.gs:5322 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfCambiarActividadPanel` | PF_Todo.gs:5343 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfEliminarClasePanel` | PF_Todo.gs:5353 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfExportarTablaApp` | PF_Todo.gs:5376 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfEscribirMarcasA3_` | PF_Todo.gs:5410 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfEscribirProfesores_` | PF_Todo.gs:5444 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarTodoApp` | PF_Todo.gs:5469 | PF_App (servidor) | — | R-VIG-03, R-GUA | no migrar (plataforma Sheets) |
| `pfGuardarCambiosApp` | PF_Todo.gs:5586 | PF_App (servidor) | backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/ | R-VIG-03, R-GUA | pendiente |

## PF_Todo.gs › PF_Tests

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `pfFixture_` | PF_Todo.gs:5648 | PF_Tests | backend/tests/ | G-01 a G-12 | portar como pruebas |
| `pfMatriculaFixture_` | PF_Todo.gs:5679 | PF_Tests | backend/tests/ | G-01 a G-12 | portar como pruebas |
| `pfAfirmar_` | PF_Todo.gs:5689 | PF_Tests | backend/tests/ | G-01 a G-12 | portar como pruebas |
| `runTestsPF` | PF_Todo.gs:5696 | PF_Tests | — | G-01 a G-12 | portar como pruebas |

## PF_App.html (cliente de la app)

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `$` | PF_App.html:224 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `R` | PF_App.html:225 | PF_App.html (cliente) | frontend/src/app/features/horario/horario.store.ts | R-UI | portada |
| `fmt` | PF_App.html:226 | PF_App.html (cliente) | frontend/src/app/core/modelo/formato.ts | R-UI | con paridad |
| `signo` | PF_App.html:227 | PF_App.html (cliente) | frontend/src/app/core/modelo/formato.ts | R-UI | probada |
| `signo2` | PF_App.html:229 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esc` | PF_App.html:230 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | no migrar (la interpolación de Angular escapa los textos) |
| `tono` | PF_App.html:231 | PF_App.html (cliente) | frontend/src/app/core/modelo/formato.ts | R-UI | probada |
| `arrancar` | PF_App.html:240 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `difPlanilla` | PF_App.html:250 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlListaCambios` | PF_App.html:288 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `grillaDesdeFoto` | PF_App.html:296 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `cerrarVentana` | PF_App.html:305 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pedirCerrar` | PF_App.html:311 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `recargar` | PF_App.html:326 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `errorGeneral` | PF_App.html:339 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `cargar` | PF_App.html:343 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `usarFotografia` | PF_App.html:391 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `filasPrediccion` | PF_App.html:403 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-FOT-02 | pendiente |
| `generarFotografia` | PF_App.html:418 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `guardarFotografia` | PF_App.html:453 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pedirRegenerar` | PF_App.html:474 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `confirmarRegenerar` | PF_App.html:490 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `avisoDetalle` | PF_App.html:498 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `reconstruir` | PF_App.html:505 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `calcularResumen` | PF_App.html:518 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `armarSalas` | PF_App.html:523 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `asignaturasConHorario` | PF_App.html:541 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `asignaturasDelSemestre` | PF_App.html:545 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `semestreDe` | PF_App.html:551 | PF_App.html (cliente) | frontend/src/app/features/horario/horario.store.ts | R-UI | portada |
| `nombreDe` | PF_App.html:552 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `semestresDisponibles` | PF_App.html:553 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `paralelosSinHorario` | PF_App.html:559 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-ASG-02 | pendiente |
| `textoParalelo` | PF_App.html:570 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `horasFaltantes` | PF_App.html:572 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-ASG-01 | pendiente |
| `textoFaltantes` | PF_App.html:577 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esPrestacion` | PF_App.html:581 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `totalFaltante` | PF_App.html:582 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `textoSinHorario` | PF_App.html:584 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `plegar` | PF_App.html:593 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tituloPlegable` | PF_App.html:595 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `carrerasDe` | PF_App.html:604 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `carrerasDisponibles` | PF_App.html:608 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `deLasCarreras` | PF_App.html:618 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esDeOtrasEscuelas` | PF_App.html:625 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `grupoTipo` | PF_App.html:626 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `delTipo` | PF_App.html:627 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarFiltros` | PF_App.html:628 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarTipo` | PF_App.html:639 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarSemestre` | PF_App.html:644 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarCarrera` | PF_App.html:649 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarAsignatura` | PF_App.html:654 | PF_App.html (cliente) | frontend/src/app/features/horario/horario.store.ts | R-UI | portada |
| `codigoTabla` | PF_App.html:664 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EXP-01 | pendiente |
| `carrerasTabla` | PF_App.html:668 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EXP-01 | pendiente |
| `alternarCampoTabla` | PF_App.html:681 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `paralelosDeProfesoresMarcados` | PF_App.html:683 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `audienciasTabla` | PF_App.html:690 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EXP-01 | pendiente |
| `alternarFuenteTabla` | PF_App.html:703 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tablaHorarios` | PF_App.html:708 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EXP-01 | pendiente |
| `gruposParaExportar` | PF_App.html:774 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `mostrarTablaProfesores` | PF_App.html:781 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `mostrarTablaAsignaturas` | PF_App.html:782 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `mostrarTabla` | PF_App.html:783 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlTabla` | PF_App.html:811 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `copiarTabla` | PF_App.html:820 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tablaAPlanilla` | PF_App.html:830 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `limpiarAsignaturas` | PF_App.html:842 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `combinacionesElegidas` | PF_App.html:845 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `verCombinacion` | PF_App.html:851 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `quitarCombinacion` | PF_App.html:860 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlCombinaciones` | PF_App.html:862 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `buscarAsignatura` | PF_App.html:898 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `directorio` | PF_App.html:900 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `correoDe` | PF_App.html:907 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `siglasPorTipo` | PF_App.html:909 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tipoProfesor` | PF_App.html:921 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `marcarTipoProfesores` | PF_App.html:931 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `elegirProfesor` | PF_App.html:938 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `ningunProfesor` | PF_App.html:943 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `verProfesor` | PF_App.html:945 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `estaMarcado` | PF_App.html:946 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `profesoresElegidos` | PF_App.html:947 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `siglaDe` | PF_App.html:949 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pestana` | PF_App.html:950 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esA3Celda` | PF_App.html:953 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esA3` | PF_App.html:954 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `salaVisible` | PF_App.html:956 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `salaParaTexto` | PF_App.html:958 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `solicitudesA3` | PF_App.html:960 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-04 | pendiente |
| `alternarA3` | PF_App.html:965 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `marcasA3Cambiadas` | PF_App.html:977 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EDI-04 | pendiente |
| `alternarSala` | PF_App.html:993 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `ningunaSala` | PF_App.html:994 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esDeSalaMarcada` | PF_App.html:995 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `profesores` | PF_App.html:1001 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `esDelProfesor` | PF_App.html:1017 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `profesoresDeLaClase` | PF_App.html:1019 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `siglasDeLaClase` | PF_App.html:1025 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarTodo` | PF_App.html:1030 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarCifras` | PF_App.html:1032 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarLateral` | PF_App.html:1055 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `choquesDeMalla` | PF_App.html:1190 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-02 | pendiente |
| `fueraDePlanilla` | PF_App.html:1213 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-07 | pendiente |
| `tipoFuera` | PF_App.html:1223 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-07 | pendiente |
| `htmlFueraDePlanilla` | PF_App.html:1228 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarFuera` | PF_App.html:1252 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `marcarFuera` | PF_App.html:1253 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `eliminarFuera` | PF_App.html:1259 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `choquesDeMallaTodos` | PF_App.html:1280 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-02 | pendiente |
| `htmlChoquesDeMalla` | PF_App.html:1293 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `textoChoqueMalla` | PF_App.html:1325 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-02 | pendiente |
| `chocanEntre` | PF_App.html:1347 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-02 | pendiente |
| `descripcionVista` | PF_App.html:1355 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alumnosConClase` | PF_App.html:1373 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `clasesVisibles` | PF_App.html:1392 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `semanaComoTabla` | PF_App.html:1404 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-EXP-02 | pendiente |
| `copiarSemana` | PF_App.html:1419 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `semanaAPlanilla` | PF_App.html:1436 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `pintarGrilla` | PF_App.html:1446 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `elegirClase` | PF_App.html:1622 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `lineaReubicacion` | PF_App.html:1666 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `etiquetaConflicto` | PF_App.html:1675 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `iniciarAsignacion` | PF_App.html:1687 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `estimarAgregar` | PF_App.html:1703 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-ASG-03 | pendiente |
| `terminarAsignacion` | PF_App.html:1712 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `profesoresAsig` | PF_App.html:1717 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-03 | pendiente |
| `conflictosProfesorAsig` | PF_App.html:1726 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-03 | pendiente |
| `elegirTipoAsig` | PF_App.html:1738 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `grillaConClase` | PF_App.html:1741 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-ASG-03 | pendiente |
| `simularAgregar` | PF_App.html:1748 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-ASG-03 | pendiente |
| `bloquesPosiblesAsig` | PF_App.html:1757 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `claveAsig` | PF_App.html:1762 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tocarBloqueAsig` | PF_App.html:1763 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `elegirSalaAsig` | PF_App.html:1781 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `verificarTodosAsig` | PF_App.html:1782 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `agregarClase` | PF_App.html:1798 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `soltarClase` | PF_App.html:1836 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tocarBloque` | PF_App.html:1838 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `elegirSala` | PF_App.html:1860 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `moverEnGrilla` | PF_App.html:1867 | PF_App.html (cliente) | backend/motor/dominio/cambios.py (mover_clase) | R-MOV-08 | probada (paridad del reparto sin réplica; réplica y A3 con pruebas propias) |
| `simularCompleto` | PF_App.html:1890 | PF_App.html (cliente) | backend/motor/dominio/simulacion.py (simular) | R-MOV-06 | con paridad |
| `repartirDeNuevo` | PF_App.html:1907 | PF_App.html (cliente) | backend/motor/dominio/simulacion.py (simular, alumnos_que_cambian) | R-MOV-09 | con paridad |
| `simulacionActual` | PF_App.html:1920 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `simularDestino` | PF_App.html:1929 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-MOV-06 | pendiente |
| `lineaDesbalance` | PF_App.html:1948 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `verificarDestino` | PF_App.html:1955 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `verificarTodos` | PF_App.html:1973 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarMovimiento` | PF_App.html:1992 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarCambioSala` | PF_App.html:2024 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `cambiarSala` | PF_App.html:2038 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `prioridadAct` | PF_App.html:2052 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `sugerenciasSalasPropias` | PF_App.html:2060 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-05 | pendiente |
| `conflictosDeProfesores` | PF_App.html:2095 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-03 | pendiente |
| `corregirTipo` | PF_App.html:2119 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlSalaA3` | PF_App.html:2124 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlConflictosProfesores` | PF_App.html:2135 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `clasesMoviblesDeSala` | PF_App.html:2167 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-06 | pendiente |
| `grupoSala` | PF_App.html:2177 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `sobra` | PF_App.html:2178 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `sugerenciasDistribucion` | PF_App.html:2184 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-06 | pendiente |
| `sobrecupoTotal` | PF_App.html:2233 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-DIA-06 | pendiente |
| `htmlDistribucion` | PF_App.html:2242 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `intercambiarSalas` | PF_App.html:2262 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarOpDistribucion` | PF_App.html:2271 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarDistribucion` | PF_App.html:2275 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarDistribucionTodas` | PF_App.html:2282 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlSalasPropias` | PF_App.html:2290 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarSugerenciaSala` | PF_App.html:2315 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `aplicarTodasSalas` | PF_App.html:2323 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `cambiarTipo` | PF_App.html:2334 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `eliminarClase` | PF_App.html:2358 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `invertirProfesores` | PF_App.html:2396 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `abrirCambioSala` | PF_App.html:2415 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `deshacerUltimo` | PF_App.html:2422 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `cambiarReubicar` | PF_App.html:2441 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `celdasCambiadas` | PF_App.html:2444 | PF_App.html (cliente) | backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py) | R-GUA-03 | pendiente |
| `guardarIgual` | PF_App.html:2456 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `guardar` | PF_App.html:2457 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `guardarDeAUno` | PF_App.html:2505 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `actualizarResumenHorarios` | PF_App.html:2539 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI; reemplazar llamada al servidor por la API) |
| `alertaDetalle` | PF_App.html:2551 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarDetalle` | PF_App.html:2556 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `alternarDer` | PF_App.html:2565 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `plegarSecciones` | PF_App.html:2567 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarDetalleResumen` | PF_App.html:2584 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `primerBloque` | PF_App.html:2628 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `enlaceClase` | PF_App.html:2629 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `irAClase` | PF_App.html:2633 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarDetalleAsig` | PF_App.html:2639 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarDetalleBloque` | PF_App.html:2679 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `pintarDetalleClase` | PF_App.html:2705 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlReparto` | PF_App.html:2820 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `htmlVerificacion` | PF_App.html:2851 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |
| `tablaComparacion` | PF_App.html:2864 | PF_App.html (cliente) | frontend/ (componente o servicio de interfaz) | R-UI | pendiente (UI) |

## Otros archivos

| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |
|---|---|---|---|---|---|
| `recalcularPrediccion` | Prediccion.gs:100 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `ejecutarPrediccion_` | Prediccion.gs:105 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `leerMallas_` | Prediccion.gs:199 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `leerAlumnos_` | Prediccion.gs:302 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `carreraDe_` | Prediccion.gs:337 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `simularAlumno_` | Prediccion.gs:350 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `simularIngreso_` | Prediccion.gs:450 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `cursandoEnMalla_` | Prediccion.gs:476 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `contarMaxReal_` | Prediccion.gs:494 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `cargarParametrosGuardados_` | Prediccion.gs:519 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `escribirAsignaciones_` | Prediccion.gs:534 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `escribirResumen_` | Prediccion.gs:545 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `dejarVisibleSoloMatriz_` | Prediccion.gs:640 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `mostrarTodoPrediccion` | Prediccion.gs:654 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `dibujarBordesSemestre_` | Prediccion.gs:664 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `prepararIncompatibles_` | Prediccion.gs:723 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `paresIncompatibles_` | Prediccion.gs:750 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `chocaConTomados_` | Prediccion.gs:794 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `textoIncompatibles_` | Prediccion.gs:808 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `mulberry32_` | Prediccion.gs:839 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `hoja_` | Prediccion.gs:850 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `indiceColumnas_` | Prediccion.gs:856 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `texto_` | Prediccion.gs:867 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `numero_` | Prediccion.gs:871 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `lista_` | Prediccion.gs:879 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `avisar_` | Prediccion.gs:883 | Prediccion.gs | backend/motor/dominio/prediccion.py | V-04 (componente D) | decisión pendiente (V-04) |
| `abrirPrediccion` | ParametrosPrediccion.gs:9 | ParametrosPrediccion.gs | frontend/ (si se migra la predicción) | V-04 (componente D) | decisión pendiente (V-04) |
| `obtenerParametrosPrediccion` | ParametrosPrediccion.gs:15 | ParametrosPrediccion.gs | frontend/ (si se migra la predicción) | V-04 (componente D) | decisión pendiente (V-04) |
| `obtenerValoresPorDefectoPrediccion` | ParametrosPrediccion.gs:23 | ParametrosPrediccion.gs | frontend/ (si se migra la predicción) | V-04 (componente D) | decisión pendiente (V-04) |
| `guardarParametrosPrediccion` | ParametrosPrediccion.gs:30 | ParametrosPrediccion.gs | frontend/ (si se migra la predicción) | V-04 (componente D) | decisión pendiente (V-04) |
| `ejecutarPrediccionDesdeVentana` | ParametrosPrediccion.gs:63 | ParametrosPrediccion.gs | frontend/ (si se migra la predicción) | V-04 (componente D) | decisión pendiente (V-04) |
| `_pairKey_` | evaluar_fo.gs:16 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_splitPairKey_` | evaluar_fo.gs:22 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_acumularMapaDeMapasNumericos_` | evaluar_fo.gs:27 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_topBlocksSummary_` | evaluar_fo.gs:38 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_pct_` | evaluar_fo.gs:43 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_topPairs_` | evaluar_fo.gs:50 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_topPairsWithRates_` | evaluar_fo.gs:72 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_defaultConfigEvaluacion_` | evaluar_fo.gs:127 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_normalizarConfigEvaluacion_` | evaluar_fo.gs:138 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_getUIConfigOverride_` | evaluar_fo.gs:151 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_setUIConfigOverride_` | evaluar_fo.gs:169 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `mostrarConfiguracionFO_` | evaluar_fo.gs:174 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `guardarConfiguracionFO_` | evaluar_fo.gs:188 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `guardarConfiguracionFO` | evaluar_fo.gs:202 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `restaurarConfiguracionFO_` | evaluar_fo.gs:206 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_leerConfigEvaluacion_` | evaluar_fo.gs:221 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_numOrDefault_` | evaluar_fo.gs:260 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_textOrDefault_` | evaluar_fo.gs:265 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_bool01OrDefault_` | evaluar_fo.gs:270 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_asegurarPlantillaConfigEvaluacion_` | evaluar_fo.gs:288 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_calcularVentana` | evaluar_fo.gs:339 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_obtenerBloquesDeParalelo` | evaluar_fo.gs:393 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_construirCatalogoDesdeHorario_` | evaluar_fo.gs:422 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_normalizarDiaClaveADia_` | evaluar_fo.gs:480 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_normalizarMateriaACurso_` | evaluar_fo.gs:488 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_normalizarMateriaAParalelo_` | evaluar_fo.gs:513 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_buildParalelosDesdeMatricula_` | evaluar_fo.gs:540 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_buildBloquesYOcupacionDesdeParalelos_` | evaluar_fo.gs:561 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_buildCursoParalelosMap_` | evaluar_fo.gs:578 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_shuffleInPlace_` | evaluar_fo.gs:590 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_bloquesDesdeConteos_` | evaluar_fo.gs:600 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_resolverSegmentacionEstudiantes_` | evaluar_fo.gs:609 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `evaluarFuncionObjetivo` | evaluar_fo.gs:793 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_escribirComparativaTierDesbalance_` | evaluar_fo.gs:876 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_ejecutarCorridaEvaluacion_` | evaluar_fo.gs:924 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_calcularAnaliticasAdicionales` | evaluar_fo.gs:1034 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_calcularMetricasEstudianteDetalladas` | evaluar_fo.gs:1234 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_acumularMapaNumerico` | evaluar_fo.gs:1388 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_cursoDesdeParalelo` | evaluar_fo.gs:1395 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_topFromMap` | evaluar_fo.gs:1401 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_escribirPanelAnaliticas` | evaluar_fo.gs:1411 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_mapToSortedPairs` | evaluar_fo.gs:1562 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_mapToCumulativePairsWithPct_` | evaluar_fo.gs:1582 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_mapToSortedPairsByValueDesc_` | evaluar_fo.gs:1595 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_tryParseNumber` | evaluar_fo.gs:1605 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| `_round` | evaluar_fo.gs:1610 | evaluar_fo.gs | backend/motor/dominio/fo.py | R-MET-06, V-12 (componente E) | decisión pendiente (V-05, V-12) |
| (archivo completo) | ConfiguracionFO.html | ConfiguracionFO.html | — | V-05 (componente E) | decisión pendiente (V-05) |
| `copiarCursosAProfes` | copiarCursosAProfes.gs:23 | copiarCursosAProfes.gs | — | V-05 (componente F) | decisión pendiente (V-05) |
| `letraAColumna_` | copiarCursosAProfes.gs:122 | copiarCursosAProfes.gs | — | V-05 (componente F) | decisión pendiente (V-05) |
| `actualizarProbAprobacion` | test.gs:73 | test.gs | fixtures/ o archivo importable | V-05 (componente G) | decisión pendiente (V-05) |
| `calcularProbAprobacion_` | test.gs:92 | test.gs | fixtures/ o archivo importable | V-05 (componente G) | decisión pendiente (V-05) |
| `actualizarParalelos2026` | test.gs:123 | test.gs | fixtures/ o archivo importable | V-05 (componente G) | decisión pendiente (V-05) |
| `calcularParalelos_` | test.gs:138 | test.gs | fixtures/ o archivo importable | V-05 (componente G) | decisión pendiente (V-05) |
| `debugCodigoBase_` | DebugHorario.gs:16 | DebugHorario.gs | — | HANDOFF v2, «Componentes actuales y alcance» (H) | no migrar (fórmula de la planilla) |
| `debugParaleloNormal_` | DebugHorario.gs:23 | DebugHorario.gs | — | HANDOFF v2, «Componentes actuales y alcance» (H) | no migrar (fórmula de la planilla) |
| `DEBUGHORARIO` | DebugHorario.gs:32 | DebugHorario.gs | — | HANDOFF v2, «Componentes actuales y alcance» (H) | no migrar (fórmula de la planilla) |
| `activarScriptPython` | Código.gs:3 | Código.gs | — | HANDOFF v2, «Componentes actuales y alcance» (H); V-06 (I) | no migrar (fórmula de la planilla / interruptor externo) |
| `CONTARACTIVIDADES` | Código.gs:24 | Código.gs | — | HANDOFF v2, «Componentes actuales y alcance» (H); V-06 (I) | no migrar (fórmula de la planilla / interruptor externo) |
| `onOpen` | menu.gs:4 | menu.gs | — | HANDOFF v2, «Componentes actuales y alcance» | no migrar (menús de Sheets) |
| `confirmar_` | Dialogos.gs:7 | Dialogos.gs | — | — | no migrar (diálogos de Sheets) |
| `avisarUi_` | Dialogos.gs:17 | Dialogos.gs | — | — | no migrar (diálogos de Sheets) |
