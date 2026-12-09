# ARQUITECTURA

Qué hace cada parte, cómo se comunican y qué decisiones se tomaron (y cuáles siguen abiertas). Las reglas de negocio no van aquí: están en `HANDOFF.md`.

Etiquetas: **[CONF]** confirmada por Ignacio (con su fuente) · **[EQUIPO]** decidida por el equipo · **[PROP]** propuesta, no aprobada.

## Vista general (hexagonal) [EQUIPO]

```
frontend/ (Angular)
   core/modelo, core/puertos ◀── features/ (importacion, grilla, panel-movimiento, horario)
   infraestructura/http ──HTTP/JSON──┐
                                     ▼
backend/app/  (adaptadores)
   http/ (FastAPI) · importacion/ · exportacion/ · sesion/ (en memoria) · contenedor.py (composition root)
                                     │ llama a casos de uso; implementa puertos
                                     ▼
backend/motor/aplicacion/  casos_uso/ (uno por clase) · puertos/ (Protocol, lectura y escritura separadas)
                                     │
                                     ▼
backend/motor/dominio/     lógica pura portada desde legacy/: catálogo, fotografía, métricas, movimientos
```

- **Regla de dependencias:** `app → motor.aplicacion → motor.dominio`, nunca al revés. Una prueba de pytest (import-linter) lo comprueba. `motor/` no importa FastAPI, Pydantic, Starlette, openpyxl ni pandas.
- **`motor/dominio/`:** solo biblioteca estándar de Python, sin E/S ni estado global. Así puede correr en el navegador con Pyodide si se elige esa opción para V-15. Módulos de menos de 400 líneas.
- **`motor/aplicacion/`:** encadena el dominio en casos de uso. No lee archivos: recibe estructuras de datos (por ejemplo, `DatosSemestre`) a través de puertos.
- **`app/`:** adaptadores, sin reglas de negocio.
  - `importacion/` y `exportacion/` son los **únicos** módulos que conocen el formato de archivo, que es provisional [PROP] hasta que Ignacio revise `specs/importacion/SPEC.md` (V-01 a V-04). Si el formato cambia, solo se reescriben esos adaptadores.
  - `contenedor.py` es el único lugar que conecta adaptadores con puertos.
- **Frontend:** los componentes dependen de los puertos de `core/puertos` (clases abstractas usadas como tokens de inyección); `infraestructura/http` los implementa.

## Estado sin base de datos

- v1 no tiene base de datos [CONF: bitácora 07-12-2026, C-01].
- La sesión de trabajo (escenario importado, fotografía y movimientos aplicados) vive en la memoria del servidor, identificada por `escenarioId`, con un número de `version` para rechazar cambios hechos sobre una versión vieja (409) [PROP].
- **Al reiniciar el servidor, la sesión se pierde.** El trabajo se conserva exportando el horario, que se puede volver a importar [PROP].

## Módulos del motor (destino de las funciones de docs/INVENTARIO.md) [PROP]

| Módulo | Qué hace | Viene de | Reglas del HANDOFF |
|---|---|---|---|
| `dominio/modelo.py` | Entidades inmutables: bloque, sala, clase, profesor, `DatosSemestre` (con el orden explícito de la grilla) | — | HANDOFF v2, «Entidades del dominio» |
| `dominio/semana.py` | Ids de bloque 0–34 y sus etiquetas | `pfIdsBloques_`, `pfEtiquetaBloque_` | HANDOFF v2, «Entidades del dominio» |
| `dominio/config.py` | Configuración tipada con los valores por defecto | `pfConfigPorDefecto` | HANDOFF v2, «Configuración por defecto» |
| `dominio/formato.py` | Números con coma decimal, ≈0 | `pfFmt_`, `pfMiles_` | R-MET-07 |
| `dominio/azar.py` | Generador con semilla (mulberry32) y barajado | `pfRandom_`, `pfBarajar_` | HANDOFF v2, «Requisitos de paridad Python ↔ JS» |
| `dominio/normalizacion.py` | Normalización de paralelos, asignaturas y días | PF_Indice | R-NOR-01 a 03, B-01 a B-03 |
| `dominio/catalogo.py` | Catálogo del horario, filtros, réplicas | PF_Indice | R-CAT-01 a 04 |
| `dominio/fotografia.py` | Asignación de alumnos a paralelos, codificación PF1 | PF_Indice, PF_Io | R-FOT-01 a 04; HANDOFF v2, «Formatos que conviene conservar» (PF1) |
| `dominio/ventanas.py` | Ventana por día, umbral y penalización, choques por conteo | PF_Metricas | R-MET-01 a 03 |
| `dominio/metricas.py` | Métricas por alumno, estado global, desbalance, razones, FO | PF_Metricas | R-MET-01 a 06 |
| `dominio/resumen.py` | Cifras globales y tablas del resumen | PF_Io | R-MET-05 |
| `dominio/vigencia.py` | Huellas y vigencia de la fotografía | PF_Io | R-VIG-01 a 03 |
| `dominio/recursos.py` | Profesores, disponibilidad, conflictos | PF_Recursos | R-PRO-01 a 06, R-MOV-04 |
| `dominio/salas.py` | Salas libres en un bloque de destino | PF_Recursos | R-MOV-07 |
| `dominio/movimientos.py` | Estimación incremental, aplicar con reubicación, sugerencias y mejor destino | PF_Delta | R-MOV-01 a 06 |
| `dominio/cambios.py` | Mover una clase (validaciones y réplica); en el futuro, deshacer | PF_Mover, PF_Nuevo, PF_App | R-MOV-07 a 11, R-EDI, R-ASG, R-GUA |
| `dominio/simulacion.py` | Simulación completa de un horario y alumnos que cambian al repartir de nuevo | PF_App.html (`simularCompleto`, `repartirDeNuevo`) | R-MOV-06, R-MOV-09 |
| `dominio/diagnosticos.py` | Combinaciones, choques de malla, conflictos, salas, horas | PF_Delta, PF_App.html | R-DIA-01 a 08, R-ASG-01 |
| `dominio/exportar.py` | Contenido de la tabla de horarios y ResumenHorarios | PF_ResumenHorarios, PF_App.html | R-EXP-01 a 03 |

Solo se crean los módulos que la v1 usa (ver `specs/prototipo-v1/SPEC.md`). Los demás son el destino previsto: en v1 no existen `vigencia.py`, `diagnosticos.py` ni `exportar.py`.

### Capa de aplicación (v1) [PROP]

| Módulo | Qué contiene |
|---|---|
| `aplicacion/escenario.py` | `Escenario`: id, `version`, datos, configuración y simulación vigente |
| `aplicacion/errores.py` | `EscenarioNoEncontrado` (404), `ConflictoDeVersion` (409), `ClaseNoEncontrada` (404) |
| `aplicacion/puertos/escenarios.py` | `LectorEscenarios` (`cantidad`, `obtener`) y `EscritorEscenarios` (`agregar`, `reemplazar` con versión esperada) |
| `aplicacion/puertos/archivos.py` | `FuenteDatosSemestre` (una importación ya recibida → `DatosSemestre` + informe por fila) y `FormatoExportacion` |
| `aplicacion/casos_uso/escenarios.py` | `ImportarDatos` (importa y simula: hace la fotografía), `ConsultarEscenario`, `EvaluarMovimiento`, `SugerirDestinos`, `AplicarMovimiento` (mueve y reparte de nuevo, V-08) y `Exportar` |

Cada puerto tiene su suite de contrato en `backend/tests/contratos/`. En v1, `app/sesion/memoria.py` implementa los dos puertos de escenarios con un solo repositorio.

### Adaptadores de archivos (v1) [PROP]

| Módulo | Qué hace |
|---|---|
| `app/importacion/lectores.py` | Lectores CSV, XLSX y ZIP registrados por extensión (patrón estrategia). Convierten un archivo en tablas de texto; no conocen las columnas |
| `app/importacion/formato_prop.py` | Las columnas del formato provisional (`COLUMNAS`) y la conversión a `DatosSemestre`, con el informe por fila |
| `app/importacion/fuente.py` | `FuenteArchivos`: implementa `FuenteDatosSemestre` con los archivos subidos |
| `app/exportacion/formato_prop.py` | `FormatoCsvZip` y `FormatoXlsx`: implementan `FormatoExportacion` con las mismas columnas, para que lo exportado se vuelva a importar igual |

Si Ignacio cambia el formato (V-02), solo cambian `formato_prop.py` de importación y de exportación.

### API REST (v1) [PROP]

`app/http/escenarios.py`, prefijo `/escenarios`. Las cifras de alumnos van en alumnos simulados (la interfaz divide por R), salvo `resumen` y `deltaAlumnosConChoque` al aplicar, que ya son por semestre.

| Endpoint | Qué hace |
|---|---|
| `POST /importar` | multipart `archivos` y `replicas` → 201 `{escenarioId, version, informe}`, o 422 con el informe si algo bloquea; 413 sobre 20 MB |
| `GET /{id}` | bloques, salas, clases, paralelos, asignaturas, resumen y R |
| `POST /{id}/evaluar` | `{paralelo, bloqueDesde, bloqueHasta}` → deltas, avisos, salas libres y Est. |
| `POST /{id}/sugerencias` | `{paralelo, bloqueDesde, limite}` → destinos en el orden de R-MOV-05 |
| `POST /{id}/movimientos` | `{…, sala, version}` → escenario nuevo; 409 si la versión cambió, 422 si falla R-MOV-10 |
| `GET /{id}/exportar?formato=csv\|xlsx` | descarga `horario-vN.zip` o `.xlsx` |

### Frontend (v1) [PROP]

Angular 22 con componentes standalone, señales y sin zone.js. No calcula nada del motor: muestra, filtra y envía cambios.

| Carpeta | Qué contiene |
|---|---|
| `core/modelo/` | Tipos de la API (`escenario.ts`) y `formato.ts`: `fmt`, `signo` y `tono` copiados de legacy/ (pfFmt_, R-UI-04), con paridad contra `fixtures/esperados/unidades.json` |
| `core/puertos/` | `EscenariosPuerto`, clase abstracta usada como token de inyección |
| `infraestructura/http/` | `EscenariosHttp`, su implementación con `HttpClient`; se conecta solo en `app.config.ts` |
| `features/horario/` | `HorarioStore` (estado con señales: vista, modo Normal/Mover, sugerencias, evaluación), cifras (R-UI-03), filtro por semestre (R-UI-02) e informe de importación |
| `features/importacion/`, `grilla/`, `panel-movimiento/`, `comun/` | Carga de archivos, la semana 5 × 7 (R-UI-01), el detalle con la vista previa y los pipes `fmt` y `signo` (dividen por R) |

En desarrollo, `proxy.conf.json` envía `/escenarios` y `/salud` al backend (`:8000`). Las pruebas del frontend usan un puerto falso (`vista-de-prueba.ts`).

### Ruta antigua → ruta nueva

Hasta el 2026-12-09, los documentos proponían un motor plano. Con la arquitectura hexagonal, las rutas cambian así:

| Ruta antigua | Ruta nueva |
|---|---|
| `backend/motor/config.py` | `backend/motor/dominio/config.py`. El encargo del prototipo la ponía en `motor/aplicacion/config.py`, pero el dominio necesita esos valores y no puede depender de la capa de aplicación [EQUIPO] |
| `backend/motor/formato.py` | `backend/motor/dominio/formato.py` |
| `backend/motor/catalogo.py` | `backend/motor/dominio/catalogo.py`. La normalización va a `dominio/normalizacion.py` y `pfBarajar_` a `dominio/azar.py` |
| `backend/motor/fotografia.py` | `backend/motor/dominio/fotografia.py`. `pfRandom_` va a `dominio/azar.py` |
| `backend/motor/metricas.py` | `backend/motor/dominio/metricas.py` |
| `backend/motor/resumen.py` | `backend/motor/dominio/resumen.py` |
| `backend/motor/vigencia.py` | `backend/motor/dominio/vigencia.py` |
| `backend/motor/recursos.py` | `backend/motor/dominio/recursos.py` |
| `backend/motor/movimientos.py` | `backend/motor/dominio/movimientos.py` |
| `backend/motor/cambios.py` | `backend/motor/dominio/cambios.py` |
| `backend/motor/diagnosticos.py` | `backend/motor/dominio/diagnosticos.py` |
| `backend/motor/exportar.py` | `backend/motor/dominio/exportar.py` (contenido) y `backend/app/exportacion/` (archivo) |
| `backend/motor/prediccion.py` | `backend/motor/dominio/prediccion.py` |
| `backend/motor/fo.py` | `backend/motor/dominio/fo.py` |
| `backend/motor/fotografia_io.py` (revisar destino) | `backend/motor/dominio/` (revisar destino) |
| `backend/app/ (API)` | `backend/app/http/` (API) y `backend/motor/aplicacion/casos_uso/` |

## Decisiones tomadas

| # | Decisión | Estado | Fuente |
|---|---|---|---|
| A1 | Angular + TypeScript para la interfaz; FastAPI + Python para el cálculo | [CONF] | Bitácora 07-12-2026 (C-01) |
| A2 | Sin base de datos en v1 | [CONF] | Bitácora 07-12-2026 (C-01) |
| A3 | Datos por importación de CSV o XLSX con formato definido | [CONF] el medio; el formato concreto es [PROP] (V-02) | CLAUDE.md del proyecto (C-02) |
| A4 | El motor es lógica pura, separada de la API, y se verifica con pruebas de paridad contra el código antiguo | [EQUIPO] | Guía «Línea Aplicaciones» §6–7 |
| A5 | Arquitectura hexagonal con capas `dominio`, `aplicacion` y adaptadores en `app/` | [EQUIPO] | Encargo prototipo-v1 (2026-12-09) |
| A6 | `motor/dominio` usa solo la biblioteca estándar, para no cerrar la opción de Pyodide (V-15) | [EQUIPO] | Decisión del equipo, 2026-12-09 |
| A7 | El código antiguo de `legacy/` se ejecuta en Node para generar los resultados esperados; nunca se edita | [EQUIPO] | `tools/paridad/README.md` |
| A8 | El orden canónico del catálogo (R-CAT-03) viene explícito en el archivo importado (`bloques.fila_planilla`, `salas.columna_planilla`) y no depende del orden de las filas del archivo | [PROP] | `specs/importacion/SPEC.md` |

## Decisiones abiertas

| # | Pregunta | Opciones | Quién decide | HANDOFF |
|---|---|---|---|---|
| D1 | GitHub Pages solo publica archivos estáticos: ¿dónde corre el Python? | (1) motor en el navegador con Pyodide; (2) backend alojado en otro servidor; (3) demos locales en la v1. Por ahora el prototipo corre en local | Ignacio | V-15 |
| D2 | ¿La estimación de movimientos se duplica en TypeScript para que sea inmediata? | Medir primero el tiempo en Python | Equipo | V-13 |
| D3 | Persistencia del escenario sin base de datos | Archivo exportable + autoguardado en el navegador | Equipo | V-14 |
| D4 | Autenticación y quién puede usarla | Ninguna en v1 / cuentas PUCV | Ignacio | V-15 |
| D5 | Formato de importación definitivo | Ver `specs/importacion/SPEC.md` | Ignacio | V-01 a V-04 |

Más decisiones pendientes de negocio: HANDOFF v2, «Vacíos y decisiones pendientes» (V-01 a V-17).
