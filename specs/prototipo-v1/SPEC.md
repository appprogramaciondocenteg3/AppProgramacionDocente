# SPEC — Prototipo v1 (primera versión de punta a punta)

## Encargo
- **Funcionalidad y responsable:** prototipo completo, que en esta sesión cuenta como una sola funcionalidad. Samuel Astudillo, con Claude Code.
- **Tarjeta del tablero:** pendiente (el tablero aún no existe).
- **Usuario, situación y decisión:** quien programa los horarios carga los datos del semestre, ve la semana con sus indicadores y decide si mover un paralelo a otro bloque, viendo el efecto antes de aplicarlo.
- **Estado:** borrador.
- **Fecha y resultado de la revisión:** —
- **Rama:** `prototipo-v1`. Plan aprobado por el equipo el 2026-12-09, etapas A a F.

### Encargo original (transcrito, con las citas al HANDOFF corregidas)

Una primera versión funcional de la app, que luego se irá puliendo funcionalidad por funcionalidad. Un flujo completo, en este orden de prioridad:

1. **Importar** los datos del semestre desde CSV o XLSX: horario, demanda simulada (equivalente a PREDICCION, con R réplicas), cursos y profesores, y disponibilidad docente. El formato es provisional [PROP] y está en `specs/importacion/SPEC.md` (V-02, V-03 y V-04). Una fila inválida se informa con su número de fila y motivo, sin que la app se caiga.
2. **Construir el catálogo y la fotografía:** qué paralelo toma cada alumno simulado, con semilla, igual que el código antiguo (R-CAT-01 a 04, R-FOT-01 a 04).
3. **Calcular las métricas:** alumnos con choque, choques, ventanas y desbalance (R-MET-01 a 05).
4. **Mostrar en Angular la grilla de 5 días × 7 bloques** con los paralelos y sus indicadores divididos por R (R-UI-01, modo normal).
5. **Mover un paralelo:** el usuario elige un paralelo y un bloque destino y ve el efecto antes de aplicarlo: Δ de alumnos con choque, Δ de ventanas, Δ de choques y conflictos de profesor o de bloque protegido (R-MOV-02 a 04). Luego lo aplica o lo descarta (R-MOV-08 a 11).
6. **Sugerir destinos** para un bloque de un paralelo, ordenados como en el código antiguo (R-MOV-01, R-MOV-05).
7. **Exportar** el horario modificado.

Reglas del encargo:
- Las reglas se toman del HANDOFF, del INVENTARIO y de `legacy/`; no se inventan.
- Paridad: se respetan los «Requisitos de paridad Python ↔ JS» de HANDOFF v2 y se reproducen tal cual los casos borde B-01 a B-03.
- Arquitectura hexagonal y SOLID: `docs/ARQUITECTURA.md`.

## Comportamiento actual y cambio solicitado

- **Se conserva [OBS]** el cálculo de la app que abre `pfAbrirApp`: catálogo, fotografía con semilla y mejora local, métricas, estimación incremental de movimientos con reubicación, sugerencias y su orden, conflictos y salas libres. Se reproduce con paridad exacta contra `legacy/apps-script-2026-12-07/PF_Todo.gs`.
- **Cambia [PROP]:**
  - Los datos se importan desde tablas normalizadas (`specs/importacion/SPEC.md`), no desde las hojas.
  - El trabajo se conserva exportando, porque v1 no tiene base de datos [CONF].
  - Se aplica un movimiento a la vez, sin «guardar en la planilla».
- **Fuera de la v1:**
  - FO (R-MET-06, G-08);
  - combinaciones (R-DIA-01, primera mitad de G-12) y los demás diagnósticos (R-DIA);
  - deshacer (R-GUA-01);
  - vigencia por huellas (R-VIG);
  - agregar clases (R-ASG), otras ediciones (R-EDI-01 a 05);
  - verificación completa (R-MOV-06): la app muestra la estimación incremental;
  - exportaciones R-EXP;
  - en la lista lateral (R-UI-02), las listas de Profesores y Salas y los filtros por carrera y tipo. Sí entra el filtro de asignaturas por semestre, con el primero marcado al iniciar;
  - los modos Asignar y Combinación de la semana (R-UI-01). Entran Normal y Mover;
  - panel B, predicción, evaluar_fo y los demás componentes (V-04, V-05).
- **Sí entran** las salas libres (R-MOV-07, segunda mitad de G-12), porque mover necesita una sala de destino.

## Datos e interfaces

- **Entrada:** las tablas de `specs/importacion/SPEC.md` y R.
- **Motor** (`backend/motor/`):
  - `dominio/` recibe un `DatosSemestre` y devuelve el catálogo, la fotografía, el estado, el resumen, los deltas de un movimiento, las sugerencias y el horario modificado.
  - `aplicacion/` tiene los casos de uso `ImportarDatos`, `ConstruirFotografia`, `EvaluarMovimiento`, `AplicarMovimiento`, `SugerirDestinos` y `Exportar`.
- **API** (`backend/app/http/`): los endpoints del plan, etapa F1. Las cifras de alumnos van en alumnos simulados.
- **Interfaz** (`frontend/`): importación, grilla y panel de movimiento. Divide por R para mostrar.
- **Cifras:** se muestran con un decimal y coma decimal (R-MET-07).

Ejemplo de respuesta de una evaluación (escenario B, R = 1, G-09). Las cifras van en alumnos simulados:

```json
{"paralelo": "CCC3003-01", "bloqueDesde": 1, "bloqueHasta": 9,
 "deltaAlumnosConChoque": -1, "deltaChoques": -1, "deltaVentanaCruda": -7, "conflictos": []}
```

## Funciones antiguas que cubre

Filas de `docs/INVENTARIO.md`. El estado de cada una se actualiza al portarla y queda `con paridad` solo si pasa su prueba.

- **PF_Todo.gs › PF_Indice:** `pfConfigPorDefecto`, `pfFmt_`, `pfMiles_`, `pfTexto_`, `pfRandom_`, `pfBarajar_`, `pfNormalizarDia_`, `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_`, `pfEsExterno_`, `pfNormalizarCurso_`, `pfConstruirCatalogo_` (sin la lectura de la grilla), `pfCursosPorAlumno_`, `pfConstruirFotografia_`, `pfAsignarAlumno_`, `pfBacktrack_`, `pfBusquedaLocal_` y sus auxiliares de ocupación y conteos.
- **PF_Metricas:** de `pfVentana_` a `pfDesbalancePromedio_`, y `pfDistribucion_`. Sin `pfRazones_` (FO).
- **PF_Recursos:** `pfProfesoresDeClase_`, `pfParalelosConTaller_`, `pfNombreComparable_`, `pfRecursos_` (sin la lectura de columnas), `pfProfesorDelParalelo_`, `pfOtrosEn_`, `pfConflictos_`, `pfSiglaDeProfesor_`, `pfPuedeEnBloque_`.
- **PF_Delta:** de `pfIndiceInverso_` a `pfSugerenciaMejora_`, y `pfContexto_`.
- **PF_Io:** `pfChoquesPrincipales_` (2617), `pfArmarResumen_` (2669), `pfCodificarFotografia_` (3522).
- **PF_Mover:** `pfSalasLibres_` (4387).
- **PF_App.html:** `filasPrediccion` (403), `moverEnGrilla` (1867, en la versión web: mover la clase de bloque y sala) y `repartirDeNuevo` (1907).

## Reglas y decisiones abiertas

### Supuestos para avanzar [PROP], todos como preguntas para Ignacio

| Id | Pregunta | Supuesto | Qué ve el usuario |
|---|---|---|---|
| V-07 | ¿Los conflictos de profesor y de bloque protegido siguen siendo avisos, o alguno bloquea? | Solo avisos (R-MOV-11): el botón dice «Mover de todos modos» | Los conflictos en el panel; puede mover igual |
| V-08 | Después de aplicar un movimiento, ¿reparto completo (app) o solo reubicación (panel)? | Reparto completo, como la app (R-MOV-09, `repartirDeNuevo`) | Las cifras nuevas son las de una simulación completa; pueden diferir de la estimación que vio antes de aplicar |
| V-09 | ¿Se corrigen B-01, B-02 y B-03? | Se reproducen tal cual | Mismos resultados que la app actual |
| V-11 | Valores por defecto | Semilla 12345, R = 20, V = 4, mejora local activa, reubicar al estimar activo | — |

### Otras reglas a confirmar

- **Orden explícito de la grilla:** ver `specs/importacion/SPEC.md`.
- **Validaciones duras al mover (R-MOV-10), en la versión web:**
  - el paralelo tiene una clase en el bloque de origen;
  - el bloque destino existe;
  - la sala de destino existe, no es réplica y está libre;
  - el paralelo no tiene ya una clase en el destino.

  Si falla una, no se aplica nada y se muestra el mensaje de R-MOV-10.
- **Réplica al mover (R-MOV-08):** se mueve con la clase si el destino es su sala real y la réplica está libre ahí; si no, se borra.
- **Sala de destino por defecto:** la primera de R-MOV-07. El usuario puede elegir otra de la lista.

## Criterios de aceptación

1. Dado el escenario B (`fixtures/escenario-prueba-B.json`), cuando se genera la fotografía con mejora local, entonces el texto PF1 es idéntico a G-04 y el resumen a G-06.
2. Dado el escenario B, cuando se eligen CCC3003-01 en Lu 3-4 y el destino Ma 1-2, entonces aparece el conflicto «EVA no está disponible en ese bloque», el destino queda después de Ma 5-6 y se puede mover igual (G-09, R-MOV-11, sujeto a V-07).
3. Dado un destino con la sala ocupada, cuando se intenta aplicar, entonces se rechaza con el mensaje de R-MOV-10 y el escenario no cambia.
4. Dado el escenario demo, cuando se piden sugerencias para un paralelo, entonces la lista y sus deltas son idénticos a los del código antiguo (`fixtures/esperados/`).
5. **Caso límite:** dado un movimiento evaluado sobre una versión del escenario que otra pestaña ya cambió, cuando se intenta aplicar, entonces la API responde 409 y la interfaz no aplica nada, vuelve a cargar el horario vigente y lo explica con el mensaje del servidor. [PROP: el encargo decía «pide volver a cargar»; la interfaz lo hace sola.]

## Verificación de punta a punta

Con el escenario demo (`fixtures/escenario-demo/`, R = 20, semilla 12345, mejora local activa):

1. **Correr la app:** ver «Cómo correrla en local» en el README.
2. **Importar** los ocho CSV de `fixtures/escenario-demo/` con R = 20. El informe trae una sola observación: el aviso de que «Lab D-1» no tiene capacidad (B-09). La barra muestra 24,3 alumnos con choque, 40,5 %, 33,1 choques, 12,1 ventanas por alumno y 3,2 de desbalance.
3. **Elegir** DMO1101-01 en Martes 3-4 (bloque 8, sala D-202). Es del semestre 1, que ya viene marcado en la lista lateral.
4. **Destino** Viernes 9-10 (bloque 32). Sin avisos. Las salas libres se ofrecen con D-202 primero («la misma»), y Est. es 5.

| Δ de la vista previa (reubicando, R-MOV-02) | Código antiguo (`PF_Todo.gs › pfSugerencias_`) | Motor nuevo (`POST /evaluar`) | Lo que muestra la app (÷R) |
|---|---|---|---|
| Alumnos con choque | −22 | −22 | **−1,1** |
| Choques | −102 | −102 | −5,1 |
| Ventanas | −808 | −808 | −40,4 |
| Reubicados | 1 | 1 | 0,1 |

5. **Aplicar** con la sala D-202. La réplica D-202 B se mueve con la clase (R-MOV-08) y se reparte de nuevo (V-08). El mensaje dice que cambian 5,4 alumnos (107 simulados ÷ 20) y que los alumnos con choque cambian en **−1,6**: la barra pasa de 24,3 a 22,7, y la versión pasa a 2.
   - La cifra de la vista previa (−1,1) y la de después de aplicar (−1,6) difieren a propósito: la primera es la estimación incremental; la segunda, una simulación completa (V-08, pregunta abierta).
   - El −1,6 lo calcula solo el motor nuevo. La paridad del reparto tras mover con el código antiguo (`repartirDeNuevo`) está comprobada en el escenario B, no en el demo.
6. **Exportar** XLSX o CSV: descarga `horario-v2.xlsx` o `horario-v2.zip`, que se vuelven a importar igual.

Prueba automática del mismo recorrido: `backend/tests/test_api.py › test_movimiento_del_spec_prototipo_v1`. La tabla viene de `fixtures/esperados/escenario-demo.json` (código antiguo) y de la API.

## Entrega

- Comprobaciones: por etapa, en `docs/PROGRESO.md`.
- Diferencias pendientes: las de «Reglas y decisiones abiertas».
- Revisó: —
