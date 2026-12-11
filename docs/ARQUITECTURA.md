# ARQUITECTURA

Qué hace cada parte, cómo se comunican y qué decisiones se tomaron (y cuáles siguen abiertas). Las reglas de negocio no van aquí: están en `HANDOFF.md`.

## Vista general

```
frontend/ (Angular)  ──HTTP/JSON──▶  backend/app/ (FastAPI)  ──llamadas──▶  backend/motor/ (Python puro)
   interfaz, estado de la vista         importación, sesiones de escenario     catálogo, fotografía, métricas,
                                         en memoria, exportación               movimientos, diagnósticos
```

## Módulos del motor (propuesta inicial, según docs/INVENTARIO.md)

| Módulo | Qué hace | Viene de | HANDOFF |
|---|---|---|---|
| `config.py` | Valores por defecto | `pfConfigPorDefecto` | §7.4 |
| `formato.py` | Números con coma decimal, ≈0; `toString(36)` (`base36_js`) y unidades UTF-16 (Sesión 9) | `pfFmt_`, `pfMiles_` | §4.3, §5.6 |
| `azar.py` | Generador con semilla `mulberry32` (decisión de la Sesión 3, 2026-12-09: sale de `fotografia.py` porque también lo usan los movimientos y la verificación completa) y `barajar` (Sesión 5, 2026-12-10: sale del catálogo; solo consume el generador) | `pfRandom_`, `pfBarajar_` | §5.1, §5.6 |
| `constantes.py` | Días y bloques de la grilla (`DIAS`, `BLOQUES`, `TOTAL_BLOQUES`…) y `etiqueta_bloque` («Lu 3 - 4»; `pfEtiquetaBloque_`, reclasificada en la Sesión 8 [PROP]: era «no migrar» y es pura) | `PF_DIAS` … `PF_TOTAL_BLOQUES`, `pfEtiquetaBloque_` | §4.1 |
| `objeto_js.py` | Semántica de objetos de JS que cambia resultados: claves del prototipo, orden de claves, `sort` de V8 con `NaN` (Sesión 5) y con cualquier comparador, `ordenar_v8`, más `slice(0, n)` de listas (Sesión 8), `JSON.stringify` (`stringify_js`) y `===` (`igual_estricto`) (Sesión 9) | — | §5.6 |
| `catalogo/` | Subpaquete desde la Sesión 5 (2026-12-10; antes `catalogo.py`, pasaba de 400 líneas): `normalizacion.py` (paralelos, cursos, días, réplicas), `grilla.py` (forma de la grilla, ids de bloque), `salas.py` (salas, A3, réplicas; `pfSalas_` y `pfEsMarcaA3_` venían de `cambios.py` porque las necesita el catálogo), `construccion.py` (`construir_catalogo`), `ocupacion.py` | PF_Indice, `pfSalas_`, `pfEsMarcaA3_` | §4.1 |
| `fotografia/` | Subpaquete desde la Sesión 7 (2026-12-10): `asignacion.py` (cursos por alumno, backtracking y mejora local), `codificacion.py` (PF1), `estimacion.py` (estimación por fila; con V-22 la app calcula `redondear_js(ocupación / R)`). Las 5 funciones de réplicas y regeneración no son lógica pura [PROP, Sesión 7]: `pfSugerenciaReplicas_` y `pfFijarMejoraLocal_` van a backend/app/ (R sale de la predicción importada, V-11; la mejora local es configuración del escenario) y `pfRegenerarFotografia`, `pfTextoReplicas` y `pfCambiarReplicas` no se migran (menú y panel de Sheets) | PF_Indice, PF_Io | §4.2, §5.1–5.2 |
| `metricas/` | Subpaquete desde la Sesión 6 (2026-12-10; en un archivo pasaba de 400 líneas): `numeros.py` (`Math.pow`, `Math.max` y `/` de JS), `ventanas.py` (ventanas desde bloques o conteos), `alumnos.py` (choques, métricas por alumno, estado, distribución), `desbalance.py` (desbalance y FO). `pfVentanaDeConteos_` y `pfBloquesDesdeConteos_` vienen de PF_Indice [PROP, Sesión 6]: dependen de las ventanas y las usa la mejora local de la fotografía | PF_Metricas, `pfVentanaDeConteos_`, `pfBloquesDesdeConteos_` | §4.3, §5.3 |
| `resumen/` | Subpaquete desde la Sesión 8 (2026-12-10): `cifras.py` (`armar_resumen`, cifras por semestre ya divididas por R; sin la FO, V-12), `choques.py` (`choques_principales`, adelantada de `diagnosticos.py` [PROP, Sesión 8]: solo la usa el resumen y forma `choquesTop` de G-06/G-07) y `texto.py` (el resumen como texto con coma decimal, para exportarlo, V-16, y la línea de modo de regenerar). El HTML del diálogo es interfaz (pendiente UI); `pfResumenDeContexto_` y `pfResumenFotografia` van a backend/app/ (Sesión 13, sin la caché de Sheets); `pfResumenTrasMovimiento_`, a `movimientos/` [PROP, Sesión 8; entró en la Sesión 10] | PF_Io | §4.3 |
| `vigencia.py` | Huellas y vigencia de la fotografía (Sesión 9): `hash_filas`, `hash_texto`, huellas de paralelos, configuración y estado, `comparar_origen` y `revisar_fotografia`, que recibe la meta leída y la huella de PREDICCION. [PROP, Sesión 9] Leer PREDICCION y la meta de `_Fotografia` va a backend/app/ (Sesión 13: `pfHuellaPrediccion_` se calcula una vez al importar, sin la caché de 10 minutos); `pfClaveHuellaPrediccion_` y `pfOlvidarMeta_` no se migran (CacheService y `PF_MEMO`) | PF_Io | §4.4 |
| `recursos.py` | Profesores, disponibilidad y conflictos de un movimiento (Sesión 9), con el comportamiento antiguo: «A, B» por R-PRO-02 y conflictos como avisos. No muta el catálogo; `horasMallas` lo pasa quien llama (sin `PF_MEMO`). V-07, V-10 y V-19 se agregarán con funciones o parámetros nuevos y un modo antiguo por defecto [PROP, specs/vigencia-recursos]; la carga del profesor (V-19) iría en un módulo nuevo `carga.py` | PF_Recursos | §4.5 |
| `movimientos/` | Subpaquete desde la Sesión 10 (2026-12-11; en un archivo pasaba de 400 líneas): `estado.py` (índice inverso, histogramas, bloques tras mover, contexto), `incremental.py` (preparación y cifras tras mover), `aplicar.py` (las dos formas de `pfAplicarMovimiento_`, sin reubicar y reubicando, y `resumen_tras_movimiento`, que entra aquí [PROP, Sesión 10]), `sugerencias.py` (sugerencias, orden y mejor destino), `analisis.py` (choques y bloques del paralelo, cambios desde la fotografía) y `detalle.py` (conflictos con tipo duro/blando, lo confirmado de V-07). Modo antiguo por defecto (G-09/G-10). Ids de bloque numéricos: un texto lanza `TypeError` | PF_Delta, `pfResumenTrasMovimiento_` | §4.6, §5.4 |
| `cambios/` | Subpaquete desde la Sesión 11 (2026-12-11; en un archivo pasaba de 400 líneas): `grilla.py` (PF_Mover: ids y filas de bloque, desplazamientos, salas libres, origen, Est., opciones de sala, nombres de las salas), `mover.py` (`mover_en_grilla` sin mutar y `validar_mover` con el modo `"v07"`), `simulacion.py` (verificación completa, repartir de nuevo a todos, simular destino y agregar), `pendientes.py` (el «trabajo»: cambios pendientes con su entrada de deshacer, `aplicar_cambio`, `deshacer`, `mover_clase`, `agregar_clase`, `agregar_disponibilidad`) y `nuevo.py` (PF_Nuevo). Nada muta lo que recibe; `contexto_de_trabajo` vuelve a armar los recursos sobre la grilla nueva. Modo antiguo por defecto (G-11) | PF_Mover, PF_Nuevo, PF_App | §4.6–4.8, §4.10 |
| `diagnosticos.py` | Combinaciones, choques de malla, conflictos, salas, horas (los choques más conflictivos pasaron a `resumen/` en la Sesión 8) | PF_Delta, PF_App.html | §4.9 |
| `exportar.py` | Tabla de horarios, ResumenHorarios | PF_ResumenHorarios, PF_App.html | §4.11 |
| `prediccion.py` | Predicción de inscripciones: genera PREDICCION (componente D) | `Prediccion.gs` | §2.2 (D), §12 |
| `fo.py` | Evaluación de la FO (componente E). Si E entra al alcance con ALFA editable, decidir antes si se porta el `pow` de fdlibm (`Math.pow` de V8): `metricas.pow_js` usa la libm de Python y puede diferir 1 ulp con alfa distinto de 1 y 2 [PROP, Sesión 6; SPEC metricas] | `evaluar_fo.gs` | §4.3, §2.2 (E), V-12 |

Además, la importación de backend/app/ incluye la carga de la aprobación por sigla y de los paralelos del semestre anterior (componente G, que antes estaba escrito en `test.gs`) y la copia de cursos a CursosYProfes (F). Desde el 2026-12-10 (A3) lee el XLSX de la planilla por encabezado y entrega un informe de validación. También fija R desde la predicción (V-11) y guarda la configuración del escenario (`usarBusquedaLocal`), que antes hacían `pfSugerenciaReplicas_` y `pfFijarMejoraLocal_` (Sesión 7, [PROP]). La normalización del motor reproduce B-01…B-03 por paridad; la corrección pedida en V-09 va en una sesión futura de «normalización corregida» (specs/catalogo-normalizacion).

## Decisiones tomadas

| # | Decisión | Quién | Fuente |
|---|---|---|---|
| A1 | Angular + TypeScript para la interfaz; FastAPI + Python para el cálculo | Ignacio | Bitácora 07-12-2026 |
| A2 | Sin base de datos en v1 | Ignacio | Bitácora 07-12-2026 |
| A3 | Datos por importación de CSV o XLSX con formato definido. [CONF Ignacio 2026-12-10] Se importa la planilla actual descargada como XLSX (opción A); si da muchos problemas, se evalúa la de archivos normalizados (opción B, HANDOFF §9.1). La carga la hace la coordinación. Columnas leídas por encabezado, no por posición: si falta uno obligatorio, la carga se detiene e indica cuál. Un dato malo solo salta la fila, con aviso (V-03). Al final, un informe de validación: filas cargadas y saltadas, y advertencias, con hoja y celda. Pendiente con el equipo: dónde se guarda el caso de prueba con la copia anonimizada 2027-1 y su resultado esperado (no va al repositorio: CLAUDE.md, solo datos inventados) | Equipo, con Ignacio | CLAUDE.md del proyecto; respuesta del 2026-12-10 (HANDOFF V-02, V-03) |
| A4 | El motor es lógica pura, separada de la API, y se verifica con pruebas de paridad contra el código antiguo | Propuesta del equipo | Guía «Línea Aplicaciones» §6–7 |
| A5 | (Antes D1.) El Python corre como FastAPI en un servidor propio entregado al equipo; los datos de acceso están pendientes. Se descartan Pyodide y el motor en TypeScript | Ignacio | Respuesta del 2026-12-09 (HANDOFF V-15) |
| A6 | Alcance: se migra todo, A, B, C, D, E, F y G. C y F se migran como su equivalente web y G como importación, sin datos reales en el repositorio | Ignacio | Respuesta del 2026-12-09 (HANDOFF V-04, V-05) |
| A7 | (Antes D4.) Los docentes entran con su correo institucional. Un rol de coordinación tiene acceso completo (leer, editar, modificar) y puede dar permisos extra a otros usuarios. Se registra el rol, no la persona ni el dominio del correo. Siguen abiertos los datos de acceso del servidor (A5) y D5 | Ignacio | Respuesta del 2026-12-10 (HANDOFF V-15, §2.4) |
| A8 | Después de mover una clase se implementan las dos formas, para compararlas: repartir de nuevo a todos los alumnos (como la app antigua) y mover solo a los afectados (como el panel). El motor ofrece las dos: `movimientos.aplicar_movimiento` (solo los afectados) y `cambios.mover_clase` / `repartir_de_nuevo` (todos; Sesión 11). No siempre dan los mismos bloques: con un laboratorio en dos salas del mismo bloque, la primera quita el bloque entero y la segunda lo conserva, porque la otra sala sigue en la grilla (specs/cambios, pregunta 3) | Ignacio | Respuesta del 2026-12-10 (HANDOFF V-08, R-MOV-09) |

## Decisiones abiertas

| # | Pregunta | Opciones | Quién decide |
|---|---|---|---|
| D5 | ¿Dónde se publica el frontend? | GitHub Pages (y llama al servidor de A5) / el mismo servidor de A5 | Equipo, con los datos del servidor |
| D2 | ¿La estimación de movimientos se duplica en TypeScript para que sea inmediata? | Medir primero el tiempo en Python | Equipo |
| D3 | Persistencia del escenario sin base de datos | Archivo exportable + autoguardado en el navegador | Equipo |

Más decisiones pendientes de negocio: HANDOFF §13.
