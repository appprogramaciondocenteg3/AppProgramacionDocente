# ARQUITECTURA

Qué hace cada parte, cómo se comunican y qué decisiones se tomaron (y cuáles siguen abiertas). Las reglas de negocio no van aquí: están en `HANDOFF.md`.

## Vista general

```
frontend/ (Angular)  ──HTTP/JSON──▶  backend/app/ (FastAPI)  ──llamadas──▶  backend/motor/ (Python puro)
   interfaz, estado de la vista         importación, sesiones de escenario     catálogo, fotografía, métricas,
                                         en memoria, exportación               movimientos, diagnósticos
```

## Módulos del motor (propuesta inicial, según docs/INVENTARIO.md)

| Módulo | Qué hace | Viene de | Reglas del HANDOFF |
|---|---|---|---|
| `config.py` | Valores por defecto | `pfConfigPorDefecto` | HANDOFF v2, «Configuración por defecto» |
| `formato.py` | Números con coma decimal, ≈0 | `pfFmt_`, `pfMiles_` | R-MET-07 |
| `catalogo.py` | Normalización, catálogo del horario, salas | PF_Indice | R-NOR-01 a 04, R-CAT-01 a 04 |
| `fotografia.py` | Asignación de alumnos a paralelos, mulberry32, codificación PF1 | PF_Indice, PF_Io | R-FOT-01 a 04; HANDOFF v2, «Formatos que conviene conservar» (PF1) |
| `metricas.py` | Ventanas, choques, desbalance, FO | PF_Metricas | R-MET-01 a 06 |
| `resumen.py` | Cifras globales y tablas del resumen | PF_Io | R-MET-05 |
| `vigencia.py` | Huellas y vigencia de la fotografía | PF_Io | R-VIG-01 a 03 |
| `recursos.py` | Profesores, disponibilidad | PF_Recursos | R-PRO-01 a 06 |
| `movimientos.py` | Estimación incremental y sugerencias | PF_Delta | R-MOV-01 a 06 |
| `cambios.py` | Aplicar y validar cambios, deshacer | PF_Mover, PF_Nuevo, PF_App | R-MOV-07 a 11, R-EDI, R-ASG, R-GUA |
| `diagnosticos.py` | Combinaciones, choques de malla, conflictos, salas, horas | PF_Delta, PF_App.html | R-DIA-01 a 08, R-ASG-01 |
| `exportar.py` | Tabla de horarios, ResumenHorarios | PF_ResumenHorarios, PF_App.html | R-EXP-01 a 03 |

## Decisiones tomadas

| # | Decisión | Quién | Fuente |
|---|---|---|---|
| A1 | Angular + TypeScript para la interfaz; FastAPI + Python para el cálculo | Ignacio | Bitácora 07-12-2026 |
| A2 | Sin base de datos en v1 | Ignacio | Bitácora 07-12-2026 |
| A3 | Datos por importación de CSV o XLSX con formato definido | Equipo, con Ignacio | CLAUDE.md del proyecto |
| A4 | El motor es lógica pura, separada de la API, y se verifica con pruebas de paridad contra el código antiguo | Propuesta del equipo | Guía «Línea Aplicaciones» §6–7 |

## Decisiones abiertas

| # | Pregunta | Opciones | Quién decide |
|---|---|---|---|
| D1 | GitHub Pages solo publica archivos estáticos: ¿dónde corre el Python? | (a) FastAPI alojado aparte; (b) Python en el navegador con Pyodide; (c) motor en TypeScript | Ignacio |
| D2 | ¿La estimación de movimientos se duplica en TypeScript para que sea inmediata? | Medir primero el tiempo en Python | Equipo |
| D3 | Persistencia del escenario sin base de datos | Archivo exportable + autoguardado en el navegador | Equipo |
| D4 | Autenticación y quién puede usarla | Ninguna en v1 / cuentas PUCV | Ignacio |

Más decisiones pendientes de negocio: HANDOFF v2, «Vacíos y decisiones pendientes» (V-01 a V-17).
