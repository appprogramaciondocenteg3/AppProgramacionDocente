# HOJA DE RUTA

Plan de las sesiones que faltan y preguntas abiertas en un solo lugar. Lo hecho en cada sesión está en `PROGRESO.md`; las decisiones, en `ARQUITECTURA.md` y en HANDOFF §13. Este archivo no las repite: si algo choca, mandan esas fuentes.

**Al cerrar una sesión:** marca su fila como hecha, ajusta las siguientes si cambió algo y quita las preguntas respondidas.

Actualizado: 2026-12-10, después de la Sesión 6 (PR #7). Motor y API: 40 de 281 funciones con paridad.

## Sesiones

El orden de la Sesión 7 en adelante es una propuesta [PROP]: sigue las dependencias del motor (cada módulo usa el anterior) y se ajusta al escribir el SPEC de cada sesión.

| Sesión | Módulo | Qué incluye y qué decisiones aplican | Paridad | Estado |
|---|---|---|---|---|
| 0–6 | — | Ver `PROGRESO.md` | G-01, G-02, G-03 | Hechas |
| 7 · Fotografía | `fotografia.py` | `pfCursosPorAlumno_`, `pfConstruirFotografia_`, `pfAsignarAlumno_`, `pfBacktrack_`, `pfBusquedaLocal_`, réplicas, estimaciones por fila y codificación PF1 (13 funciones). R se toma de la predicción y la interfaz no lo pide (V-11) | G-04, G-05, G-08 de punta a punta | **Siguiente** |
| 8 · Estado y resumen | `resumen.py` | Cifras y tablas del resumen, sin HTML. Se muestran choques y ventanas; la FO queda interna (V-12). La app calcula la estimación (V-22) | G-06, G-07 | Pendiente |
| 9 · Vigencia y recursos | `vigencia.py`, `recursos.py` | Huellas de la fotografía. Profesor por actividad (V-10); dos clases a la vez bloquea y no disponible avisa y permite cambiar la disponibilidad (V-07); carga del profesor (V-19) | runTestsPF y Node | Pendiente |
| 10 · Movimientos | `movimientos.py` | Estimación incremental y sugerencias de destino | G-09, G-10 | Pendiente |
| 11 · Cambios | `cambios.py` | Aplicar, validar y deshacer; paralelo nuevo; verificación completa; las dos formas de mover (A8) | G-11 | Pendiente |
| 12 · Diagnósticos y exportar | `diagnosticos.py`, `exportar.py` | Combinaciones, salas libres, choques de malla, conflictos. Reservas como bloqueo de sala (V-21). Exportar lo útil (V-16) | G-12 | Pendiente |
| Normalización corregida | `catalogo/` | B-01 y B-03 corregidos (V-09) | G-03 en modo antiguo | Espera V-09 (B-02) |
| 13 · API e importación | `backend/app/` | XLSX por encabezado, informe de validación, filas malas se saltan con aviso (A3, V-03); hojas que no se leen (V-18); escenario en memoria; G y F | API y caso fijo (V-02) | Pendiente |
| 14 · Predicción | `prediccion.py` | Componente D. Optativos faltantes `OPT_…` (V-20). Probablemente 2 sesiones | Por definir | Pendiente |
| 15 · Evaluación de la FO | `fo.py` | Componente E. Si entra con alfa editable, portar el `pow` de fdlibm (SPEC metricas) | Por definir | En duda (V-12) |
| 16+ · Interfaz | `frontend/` | Angular, una sesión por pantalla. Ingreso con correo institucional y rol de coordinación (A7) | `ng test` | Pendiente |
| Scraping de profesores | por definir | Programa de K1 (V-06); sus datos no van al repositorio | — | Espera el archivo |
| Despliegue | servidor | FastAPI en el servidor propio (A5) y D5 | — | Faltan los datos del servidor |

Tareas transversales:
- 72 funciones siguen como «`backend/motor/` (revisar destino)» en el INVENTARIO: cada SPEC les asigna módulo.
- CI en Linux con Python 3.12/3.13 y Node 22/26 (hoy se prueba a mano).
- Decidir `httpx2` o fijar `starlette<2` en `pyproject.toml`.
- Actualizar «Trampas conocidas» de `CLAUDE.md`: V-09 ya tiene respuesta parcial.

## Preguntas abiertas

### Para Ignacio

| Id | Pregunta | Afecta a |
|---|---|---|
| V-03 | ¿A qué tabla se refería? ¿«Saltar la fila» en HorariosYSalas es todo el bloque o solo la clase? | 13 |
| V-04 | ¿Se puede importar una PREDICCION ya hecha? | 13, 14 |
| V-06 | Envío del script de K1 | Scraping |
| V-07 | ¿La clave protegida sigue siendo un aviso o bloquea? | 11 |
| V-09 | ¿Qué se hace con B-02 (`IER010-100`)? ¿`MAT1002-X` = `MAT1002-01`? ¿Qué pasa con «`-XX` = de servicio»? | Normalización corregida |
| V-10 | ¿Cómo se lee del XLSX actual el profesor de cada actividad? (con el equipo) | 9, 13 |
| V-12 | ¿La falta de semilla en evaluar_fo es intencional? | 15 |
| V-16 | ¿Se consigue App_de_horarios.pdf? | 16+ |
| V-18 | ¿Se usa la hoja «Tabla horarios»? | 13 |
| V-19 | Responderle que la hoja de la estimación es CursosYProfes. ¿Cómo se calcula la carga del profesor? | 9 |
| V-20 | ¿De qué dato sale el porcentaje de avance? ¿Dónde se configura la cantidad de optativos por carrera? ¿Qué significan `_0`, `_1` y `_2`? ¿Cómo los trata la simulación? | 14 |
| SPEC metricas | (1) Una ventana ideal vacía o 0 multiplica la razón de ventanas de la FO por un millón: ¿se normaliza? (2) Tres clases en el mismo bloque suman 14 ventanas: ¿es lo esperado? | 8 |

### Para el equipo

| Id | Pregunta | Antes de |
|---|---|---|
| V-02 | ¿Dónde se guarda la copia anonimizada 2027-1 con su resultado esperado (no puede ir al repositorio)? ¿Basta la anonimización? | 13 |
| V-07 | Un destino que bloquea, ¿se quita o se muestra deshabilitado? ¿Cómo se guarda la disponibilidad modificada? ¿Se avisan los choques de profesor importados? | 9 y 11 |
| V-09 | ¿Se conserva el modo antiguo de normalización para las pruebas de paridad? | Normalización corregida |
| V-12 | ¿El componente E (`fo.py`, 46 funciones) sigue en el alcance? | 15 |
| D2 / V-13 | ¿La estimación de movimientos se duplica en TypeScript? Medir antes en Python | Después de 10 |
| D3 / V-14 | Persistencia del escenario sin base de datos | 13 |
| D5 | ¿El frontend va en GitHub Pages o en el mismo servidor de FastAPI? | Despliegue |
