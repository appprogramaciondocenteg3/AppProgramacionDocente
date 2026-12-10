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
| `formato.py` | Números con coma decimal, ≈0 | `pfFmt_`, `pfMiles_` | §4.3, §5.6 |
| `azar.py` | Generador con semilla `mulberry32` (decisión de la Sesión 3, 2026-12-09: sale de `fotografia.py` porque también lo usan los movimientos y la verificación completa) y `barajar` (Sesión 5, 2026-12-10: sale del catálogo; solo consume el generador) | `pfRandom_`, `pfBarajar_` | §5.1, §5.6 |
| `constantes.py` | Días y bloques de la grilla (`DIAS`, `BLOQUES`, `TOTAL_BLOQUES`…) | `PF_DIAS` … `PF_TOTAL_BLOQUES` | §4.1 |
| `objeto_js.py` | Semántica de objetos de JS que cambia resultados: claves del prototipo, orden de claves, `sort` de V8 con `NaN` (Sesión 5) | — | §5.6 |
| `catalogo/` | Subpaquete desde la Sesión 5 (2026-12-10; antes `catalogo.py`, pasaba de 400 líneas): `normalizacion.py` (paralelos, cursos, días, réplicas), `grilla.py` (forma de la grilla, ids de bloque), `salas.py` (salas, A3, réplicas; `pfSalas_` y `pfEsMarcaA3_` venían de `cambios.py` porque las necesita el catálogo), `construccion.py` (`construir_catalogo`), `ocupacion.py` | PF_Indice, `pfSalas_`, `pfEsMarcaA3_` | §4.1 |
| `fotografia.py` | Asignación de alumnos a paralelos, codificación PF1 | PF_Indice, PF_Io | §4.2, §5.1–5.2 |
| `metricas.py` | Ventanas, choques, desbalance, FO | PF_Metricas | §4.3, §5.3 |
| `resumen.py` | Cifras globales y tablas del resumen | PF_Io | §4.3 |
| `vigencia.py` | Huellas y vigencia de la fotografía | PF_Io | §4.4 |
| `recursos.py` | Profesores, disponibilidad | PF_Recursos | §4.5 |
| `movimientos.py` | Estimación incremental y sugerencias | PF_Delta | §4.6, §5.4 |
| `cambios.py` | Aplicar y validar cambios, deshacer | PF_Mover, PF_Nuevo, PF_App | §4.6–4.8, §4.10 |
| `diagnosticos.py` | Combinaciones, choques de malla, conflictos, salas, horas | PF_Delta, PF_App.html | §4.9 |
| `exportar.py` | Tabla de horarios, ResumenHorarios | PF_ResumenHorarios, PF_App.html | §4.11 |
| `prediccion.py` | Predicción de inscripciones: genera PREDICCION (componente D) | `Prediccion.gs` | §2.2 (D), §12 |
| `fo.py` | Evaluación de la FO (componente E) | `evaluar_fo.gs` | §4.3, §2.2 (E), V-12 |

Además, la importación de backend/app/ incluye la carga de la aprobación por sigla y de los paralelos del semestre anterior (componente G, que antes estaba escrito en `test.gs`) y la copia de cursos a CursosYProfes (F).

## Decisiones tomadas

| # | Decisión | Quién | Fuente |
|---|---|---|---|
| A1 | Angular + TypeScript para la interfaz; FastAPI + Python para el cálculo | Ignacio | Bitácora 07-12-2026 |
| A2 | Sin base de datos en v1 | Ignacio | Bitácora 07-12-2026 |
| A3 | Datos por importación de CSV o XLSX con formato definido | Equipo, con Ignacio | CLAUDE.md del proyecto |
| A4 | El motor es lógica pura, separada de la API, y se verifica con pruebas de paridad contra el código antiguo | Propuesta del equipo | Guía «Línea Aplicaciones» §6–7 |
| A5 | (Antes D1.) El Python corre como FastAPI en un servidor propio entregado al equipo; los datos de acceso están pendientes. Se descartan Pyodide y el motor en TypeScript | Ignacio | Respuesta del 2026-12-09 (HANDOFF V-15) |
| A6 | Alcance: se migra todo, A, B, C, D, E, F y G. C y F se migran como su equivalente web y G como importación, sin datos reales en el repositorio | Ignacio | Respuesta del 2026-12-09 (HANDOFF V-04, V-05) |

## Decisiones abiertas

| # | Pregunta | Opciones | Quién decide |
|---|---|---|---|
| D5 | ¿Dónde se publica el frontend? | GitHub Pages (y llama al servidor de A5) / el mismo servidor de A5 | Equipo, con los datos del servidor |
| D2 | ¿La estimación de movimientos se duplica en TypeScript para que sea inmediata? | Medir primero el tiempo en Python | Equipo |
| D3 | Persistencia del escenario sin base de datos | Archivo exportable + autoguardado en el navegador | Equipo |
| D4 | Autenticación y quién puede usarla | Ninguna en v1 / cuentas PUCV | Ignacio |

Más decisiones pendientes de negocio: HANDOFF §13.
