# HANDOFF — App de horarios (Programación Docente PUCV) → versión web

Versión 2 (2026-12-08). Reemplaza a la versión 1 del mismo día.

## 0. Instrucciones para el agente (leer primero)

**Tu tarea.** Reconstruir la «app de horarios» (hoy en Google Sheets + Apps Script) como aplicación web: Angular + TypeScript para la interfaz y FastAPI + Python para el cálculo, con una base histórica en SQLite que Ignacio aceptó el 2026-12-22 (V-25). La fuente de verdad son este documento y la herramienta de paridad `tools/paridad/`, con sus resultados esperados. No necesitas el código antiguo salvo para resolver dudas de paridad.

**Referencias ejecutables (leerlas cuando se indique).** Reemplazan a los anexos de la v2 (`claude/motor-referencia-pf.js` y `claude/escenario-prueba-B.json`), que no se conservaron. Se rehicieron en la Sesión 2 (2026-12-09) a partir de `legacy/apps-script-2026-12-07/PF_Todo.gs`:

| Archivo | Qué es | Cuándo usarlo |
|---|---|---|
| `tools/paridad/` | Carga `PF_Todo.gs` completo desde `legacy/`, sin modificarlo, en un contexto `vm` de Node con stubs vacíos de las APIs de Google. `run-tests-pf.js` ejecuta `runTestsPF`; `generar-esperados.js` regenera los esperados; `comparar-handoff.js` los compara con §11. Ver su README | Para portar el motor a Python y para resolver cualquier ambigüedad de §5. **El código manda sobre la prosa** |
| `fixtures/escenario-b/` y `tools/paridad/esperados/` | Escenario B inventado (grilla y predicción, con la forma de las hojas antiguas) y los resultados G-01…G-12 que da hoy el motor | Pruebas de paridad (§11) |

**Reglas de trabajo** (de CLAUDE.md; aplican siempre):
1. Responde en español. Modifica archivos solo cuando el equipo lo pida.
2. Antes de implementar una funcionalidad, escribe su SPEC con la plantilla `SPEC.md` en `specs/<funcionalidad>/SPEC.md`, cita las reglas de este documento por su id (`R-MOV-03`) y registra la revisión con Ignacio.
3. **No decidas por tu cuenta lo marcado [VACÍO]** ni conviertas una [PROP] en hecho. Si una tarea depende de un vacío (lista en §13, ids `V-xx`), pregunta o déjalo explícito como supuesto en el SPEC.
4. Usa solo datos inventados en pruebas y repositorio. El RUT de los alumnos se guarda solo en la base del servidor (V-26, desde el 2026-12-22); nunca en el repositorio.
5. Si algo de este documento contradice el código de `legacy/` (o su ejecución en `tools/paridad/`), gana el código: avisa la contradicción y corrige este documento si el equipo lo pide.

**Orden sugerido para empezar:**
1. Leer §1–§4 (alcance, glosario y reglas).
2. Portar el motor (§5) a Python y pasar las pruebas doradas de §11.
3. Resolver con Ignacio los vacíos que bloquean la importación (V-04 se resolvió el 2026-12-09; V-01 el 2026-12-10; V-03 el 2026-12-14; V-02 la cerró el equipo el 2026-12-15).
4. Recién entonces diseñar con la propuesta de §9 como borrador.

**Etiquetas de estado** (obligatorias en cada regla):

| Etiqueta | Significado |
|---|---|
| [OBS] | Observado en el código del 2026-12-07; no confirmado con Ignacio |
| [CONF] | Confirmado por Ignacio, con su fuente |
| [PROP] | Propuesta, no aprobada |
| [VACÍO] | Falta definir (ver §13) |
| [NV] | Estructura de planilla deducida del código y **no verificada** contra la planilla real |
| [OBS-P] | Estructura vista en la copia anonimizada de la planilla 2027-1 (2026-12-10). [CONF Ignacio 2026-12-10]: la copia es de la planilla en uso, así que lo marcado [OBS-P] describe la planilla vigente (V-01) |

**Prefijos de id:** `R-` regla de negocio · `B-` caso borde · `G-` prueba dorada · `V-` vacío o decisión pendiente.

---

## 1. Fuentes y estado de verificación

**Revisado:**
- CLAUDE.md, SPEC.md y el README de `legacy/apps-script-2026-12-07/`.
- Los 10 archivos de código del proyecto.
- `PF_Todo.gs` (7.945 líneas) y `PF_App.html` (2.876 líneas), completos. Solo están en Drive, carpeta «Codigo App Script Original», como `.txt`.
- Bitácora del grupo (Doc «G3 – App programación docente», 07-12-2026).
- **Ejecución:** las funciones puras de `PF_Todo.gs` se cargaron en Node.
  - `runTestsPF` respondió «TODO OK (293 comprobaciones)», que son 292 afirmaciones más una línea vacía que también se cuenta. Se confirmó el 2026-12-09 con `tools/paridad/run-tests-pf.js` (V-17, resuelto).
  - Los resultados de §11 salen de esa ejecución.

**No revisado:**
- Planilla 2027-1: el conector devolvió «Permission denied». Por eso todo §7.1 lleva [NV]. El 2026-12-10 se revisó la estructura de la copia anonimizada ([OBS-P], §7.1), que Ignacio confirmó como la planilla en uso (V-01).
- App_de_horarios.pdf: no se encontró al escribir este documento; el equipo lo consiguió después (V-16, 2026-12-14).
- El script Python de `ProgramacionEnNavegador!K1`: Ignacio lo envió el 2026-12-22 como referencia; no está en el repositorio y no se porta en esta versión (V-06).

**Decisiones confirmadas:**

| Id | Decisión | Fuente |
|---|---|---|
| C-01 | Stack Angular + TS / FastAPI + Python; al principio, sin base de datos en v1. (2026-12-22) **Cambió:** Ignacio aceptó una base de datos para consultar por periodo (V-25) | Bitácora 07-12-2026: «Stack confirmado con Ignacio»; respuesta del 2026-12-22, relatada por el equipo |
| C-02 | Importación de archivos CSV o XLSX con un formato definido | CLAUDE.md §1 |
| C-03 | Respuestas a V-01…V-03, V-06…V-12, V-15, V-16 y V-18…V-22: ver cada fila de §13 y las reglas marcadas [CONF Ignacio 2026-12-10] | Respuesta de Ignacio del 2026-12-10 |

**Indicado por el equipo, sin confirmar con Ignacio:** lo que se migra es la app que abre `pfAbrirApp` (README de legacy, «Versión de referencia»).

---

## 2. Visión general y alcance

### 2.1 Propósito

Apoyar a quien programa la docencia de la Escuela de Ingeniería Informática a decidir **en qué bloque y sala va cada clase de cada paralelo** para que la menor cantidad de alumnos tenga choques. Debe respetar la disponibilidad de los profesores, las salas libres y su capacidad, y las horas que exige la malla.

Los choques se estiman con **alumnos simulados** (PREDICCION: qué asignaturas tomaría cada uno). Se reparten entre los paralelos con un algoritmo determinista (la **fotografía**) y cada movimiento se evalúa contra esa fotografía antes de guardarlo.

### 2.2 Componentes actuales y alcance

| # | Componente | Archivo › función | ¿Se migra? |
|---|---|---|---|
| A | **App de horarios**: interfaz de 3 paneles; el motor se ejecuta en el navegador | `PF_Todo.gs › pfAbrirApp, pfDatosApp, pfGuardarTodoApp`; `PF_App.html` | **Sí, es el núcleo** [OBS, indicado por el equipo] |
| B | Panel de sugerencias lateral (mismo motor) | `pfAbrirPanel`, `PF_Panel.html` embebido | **Sí** [CONF Ignacio, 2026-12-09] (V-05) |
| C | Menú «Panel de horario»: marcar o quitar choques, regenerar, resumen, restaurar estimación, ResumenHorarios | `pfMarcarChoques` … `pfActualizarResumenHorarios` | **Sí**, como su equivalente web: las marcas pasan a la grilla y no a la hoja [CONF Ignacio, 2026-12-09] (V-05) |
| D | Predicción de inscripciones (genera PREDICCION) | `Prediccion.gs › ejecutarPrediccion_` | **Sí**: la web también genera PREDICCION [CONF Ignacio, 2026-12-09] (V-04). [CONF Ignacio 2026-12-14] La genera siempre: la hoja PREDICCION no se importa |
| E | Evaluación FO | `evaluar_fo.gs › evaluarFuncionObjetivo` | **Sí** [CONF Ignacio, 2026-12-09] (V-05). V-12 parcial: la FO no se muestra en la app, sí los choques y las ventanas [CONF Ignacio 2026-12-10]. Semilla fija, 12345 [CONF Ignacio 2026-12-14]. El equipo pospuso E el 2026-12-21: la FO se calcula internamente (`metricas/`) y la Sesión 15 no entra en esta versión; falta que Ignacio lo acepte (`docs/PREGUNTAS.md`, V-12) |
| F | Copiar cursos a CursosYProfes | `copiarCursosAProfes.gs` | **Sí**, sobre los datos importados [CONF Ignacio, 2026-12-09] (V-05) |
| G | Carga de datos 2026-1 escritos en el código | `test.gs` | **Sí, como importación**: se migra la función de cargar la aprobación y los paralelos, y los datos los sube el usuario en un archivo. Los datos reales nunca van al repositorio [CONF Ignacio, 2026-12-09] (V-05) |
| H | Fórmulas `DEBUGHORARIO` y `CONTARACTIVIDADES` | `DebugHorario.gs`, `Código.gs` | [PROP] No (son vistas de la planilla) |
| I | Interruptor del script Python externo | `Código.gs › activarScriptPython` | V-06, parcial: es un programa de scraping de horarios reales de profesores que se podría incorporar; Ignacio enviará el archivo [CONF Ignacio 2026-12-10] |

### 2.3 Cadena de datos [OBS]

```
ALUMNOS + MALLAS + HorariosYSalas ──(D)──▶ PREDICCION (alumnos simulados × réplicas)
Asignaturas<sem> ──(F)──▶ CursosYProfes (paralelos, profesores, estimación)
PREDICCION + HorariosYSalas + Asignaturas<sem> + CursosYProfes + MALLAS
   ──(A) fotografía──▶ métricas, sugerencias y movimientos
   ──guardar──▶ HorariosYSalas (curso y actividad), CursosYProfes!K (estimación), _Fotografia
```

Orden de uso: Predicción → Fotografía → (opcional) Evaluación FO. Fuente: `Prediccion.gs › ejecutarPrediccion_`, texto final.

### 2.4 Roles

| Rol | Hoy [OBS] | Web |
|---|---|---|
| Programador/a de docencia (editor) | Cualquiera con edición sobre la planilla; no hay perfiles | [CONF Ignacio 2026-12-10] Acceso completo (leer, editar, modificar). [CONF Ignacio 2026-12-22, relatado por el equipo] Se llama **administrador**: además crea las cuentas y usa la IA |
| Consulta | Según permisos de Drive | [CONF Ignacio 2026-12-10] Ven lo que la coordinación les permita. [CONF Ignacio 2026-12-22, relatado por el equipo] Es la cuenta de **lector**: la crea un administrador, con un correo y una contraseña (V-15) |
| Concurrencia | Lock del documento + sello de la fotografía + huella de la grilla (R-GUA-02) | [PROP] §9.4 |

### 2.5 Casos de uso (app A)

| Id | Caso de uso | Reglas |
|---|---|---|
| CU-01 | Cargar el escenario | R-CAT-*, R-VIG-* |
| CU-02 | Generar o regenerar la fotografía | R-FOT-*, R-VIG-* |
| CU-03 | Filtrar la semana por asignaturas, profesores o salas | R-UI-02 |
| CU-04 | Ver el efecto de mover una clase a cada bloque | R-MOV-01 a R-MOV-05 |
| CU-05 | Verificar un destino con simulación completa | R-MOV-06 |
| CU-06 | Mover una clase | R-MOV-07 a R-MOV-10 |
| CU-07 | Cambiar sala o tipo, eliminar, pedir A3, invertir cátedra ↔ taller | R-EDI-* |
| CU-08 | Agregar clases a un paralelo sin horario o al que le faltan horas | R-ASG-* |
| CU-09 | Revisar diagnósticos | R-DIA-* |
| CU-10 | «¿Se pueden tomar juntas?» | R-DIA-01 |
| CU-11 | Deshacer | R-GUA-01 |
| CU-12 | Guardar | R-GUA-02 a R-GUA-05 |
| CU-13 | Exportar la tabla de horarios o copiar la semana | R-EXP-01, R-EXP-02 |
| CU-14 | Actualizar ResumenHorarios | R-EXP-03 |

---

## 3. Glosario

| Término | Definición | Fuente [OBS] |
|---|---|---|
| Bloque | Uno de 35: 5 días (Lu–Vi) × 7 bloques («1 - 2» … «13 - 14»). `id = díaIdx·7 + bloqueIdx` (Lu 1-2 = 0, Ma 1-2 = 7, Vi 13-14 = 34). Índices de mañana 0–3; de tarde 4–6 | `PF_DIAS`, `PF_BLOQUES`, `pfEtiquetaBloque_` |
| Horario del bloque | Inicios 08:50, 10:10, 11:30, 12:50, 15:00, 16:20, 17:40; 70 min cada uno | `PF_App.html › INICIOS` |
| Asignatura (clave) | `ICI1241`; puede llevar guion interno (`FIN100-14`) | — |
| Paralelo | Id normalizado `CLAVE-NN` (`ICI1241-01`). Asignatura = id sin sus 3 últimos caracteres | `pfNormalizarParalelo_`, `pfCursoDesdeParalelo_` |
| Clase («entrada») | Un paralelo en un bloque y una sala, con una actividad | `pfConstruirCatalogo_` |
| Actividad | `CATEDRA`, `AYUDANTIA`, `TALLER`, `LABORATORIO` | `PF_NOMBRE_ACTIVIDAD` |
| Curso de servicio (externo) | Paralelo que termina en `-XX` | `pfEsExterno_` |
| Prestación | Tipo de asignatura (columna B de la hoja de asignaturas) que contiene «PREST» | `PF_App.html › esPrestacion` |
| Otras escuelas | Asignatura que está en CursosYProfes pero no en la hoja de asignaturas | `pfSumarCursosFueraDeLista_` |
| Sala réplica | Columna de sala ficticia que duplica a otra (`IBC 2-B` → `IBC 2-C`) | `cfg.salasReplica` |
| Sala A3 | Sala especial que se pide escribiendo `A3*` en la celda Sala de la clase | `pfEsMarcaA3_` |
| Génesis | Sala con «GENESIS» en la fila 1 de su columna | `pfSalas_` |
| Pool (PISCIS) | Columna con «Tipo Sala» en el desplazamiento +3 de la fila 2 | `PF_App.html › armarSalas` |
| Salas propias | Salas cuyo tipo (primera palabra del nombre) es `IBC` o `SIB` | `SALAS_PROPIAS` |
| Clave protegida | Bloque sin clases de la Escuela; por defecto `Ju 7 - 8` (id 24) | `cfg.bloquesProtegidos` |
| Alumno simulado | Una fila de PREDICCION | — |
| Réplicas (R) | Semestres simulados en PREDICCION. Las cifras de alumnos y choques se muestran divididas por R; por defecto 20 | `PF_REPLICAS_POR_DEFECTO` |
| Fotografía | Asignación determinista alumno → un paralelo por asignatura | `pfConstruirFotografia_` |
| Mejora local | Paso optativo que reduce las ventanas de cada alumno sin agregar choques | `pfBusquedaLocal_` |
| Choque, ventana, desbalance | R-MET-01 a R-MET-04 | — |
| Choque de malla | Asignaturas distintas, mismo semestre de malla y una carrera en común, en el mismo bloque | `PF_App.html › choquesDeMalla` |

---

## 4. Reglas de negocio (fuente única; el resto del documento las cita)

Formato: **Id** · estado · regla · fuente.

### 4.1 Normalización y catálogo (R-NOR, R-CAT)

- **R-NOR-01** [OBS] Paralelo.
  - Se ignoran las celdas vacías, las de ≤ 6 caracteres y el texto `CLAVE PROTEGIDA`.
  - Sin guion: se separan los 2 últimos caracteres (`ICI124101` → `ICI1241-01`).
  - Con guion: el **último** separa el número (`FIN100-14-6` → `FIN100-14-06`).
  - Un número de 1 carácter se completa con un 0 a la izquierda (`-1` → `-01`, `-X` → `-0X`).
  - `pfNormalizarParalelo_`. Casos raros: B-02, B-03.
  - [CONF Ignacio 2026-12-10 y 2026-12-14] (V-09) B-03: `MAT1002-X` se lee como paralelo 01 y conserva la marca «de servicio». B-02: `IER010-100` es la asignatura `IER010`, paralelo 100. B-01: el paralelo de `FIN100-14` se escribe `FIN100-14-01`; `FIN100-1401` es un error de datos y se salta con aviso (V-03).
  - Antes [OBS]: `MAT1002-X` → `MAT1002-0X`, que no es de servicio. Es la referencia de paridad (G-03) y el motor la reproduce en el modo antiguo, que sigue por defecto.
  - Implementado como modo `"v09"` en la Sesión RC1 (`leer_paralelo`; specs/normalizacion-corregida). [PROP] Fuera de la lista de siglas con guion (`FIN100-14`), el último guion separa el paralelo; `MAT1002-01` guarda la marca de servicio aparte (`servicio=True`); `FIN100-1401` lanza `ParaleloInvalido`.
- **R-NOR-02** [OBS] Asignatura de un token de PREDICCION, con `corregirSiglasConGuion = false` (vigente):
  - Si tiene guion, se toma lo anterior al **primer** guion.
  - Si no, y tiene ≤ 7 caracteres, queda igual.
  - Si no, y termina en 2 dígitos, se quitan.
  - Con `true`, una sigla que ya existe en el catálogo se respeta tal cual.
  - `pfNormalizarCurso_`. Caso raro: B-01.
  - [CONF Ignacio 2026-12-10] B-01: en `FIN100-14`, el número tras el guion es parte del nombre del ramo, no el paralelo: la asignatura es `FIN100-14`. [CONF Ignacio 2026-12-14] Es la única asignatura de ese tipo en la carrera.
  - Antes [OBS]: se corta en el primer guion (`FIN100-14` → `FIN100`); `corregirSiglasConGuion = true` lo corrige solo en parte. Es la referencia de paridad (G-03) y el motor la reproduce en el modo antiguo, que sigue por defecto.
  - Implementado como modo `"v09"` de `normalizar_curso` en la Sesión RC1: `FIN100-14` da `FIN100-14` sin depender de `corregirSiglasConGuion`. [PROP] `FIN100-14-01` también da `FIN100-14`, y `FIN100-1401` lanza `ParaleloInvalido` también como sigla de matrícula.
- **R-NOR-03** [OBS] Asignatura de un paralelo: el id sin sus 3 últimos caracteres. `pfCursoDesdeParalelo_`. Caso raro: B-02.
  - [CONF Ignacio 2026-12-14] (V-09) B-02: `IER010-100` es la asignatura `IER010`, paralelo 100. Antes [OBS]: da `IER010-`; es la referencia de paridad (G-03) y el motor la reproduce en el modo antiguo. Implementado como modo `"v09"` de `curso_desde_paralelo` en la Sesión RC1. [PROP] Regla general: lo anterior al último guion, tenga el paralelo los caracteres que tenga (Ignacio confirmó el caso de 3 dígitos).
- **R-NOR-04** [OBS] Comparación de nombres de profesor: mayúsculas, espacios colapsados, sin tildes, **conservando la Ñ**. `pfNombreComparable_`.
- **R-CAT-01** [OBS] Grilla.
  - Bloque: los 2 primeros caracteres de la columna A dan el día; la columna C da el bloque («1 - 2» o «1-2»). Se ignoran las filas que no calzan.
  - Salas: desde la columna D (índice 3), 5 columnas cada una (`Curso | Actividad | Profesores | Sala | Est.`), mientras la fila 2 diga «Curso».
  - `pfConstruirCatalogo_`, `pfColumnasDeSala_`. Validación de forma: `pfValidarColumnas_`.
  - [CONF Ignacio 2026-12-10] (V-03) La app no ignora nada en silencio: carga lo que puede y avisa de todo lo demás. Hoy una fila con bloque mal escrito se ignora **sin aviso**, lo que contradice esa regla. Se resuelve al portar la importación: el motor (`catalogo/grilla.py`) conserva el comportamiento antiguo por paridad y la importación agrega el aviso.
  - [CONF Ignacio 2026-12-14] (V-03) Regla mixta: un error en el bloque horario salta la fila completa; un error en una sola celda salta solo esa clase. En ambos casos se avisa. La aplica la importación (Sesión 13a).
- **R-CAT-02** [OBS] Filtros. Lo excluido no entra en la simulación y se informa.
  - Una asignatura fuera de la lista del semestre queda excluida con motivo `asignatura`.
  - Con `exigirParaleloEnCursos`, un paralelo que no está en CursosYProfes!D queda excluido con motivo `paralelo`.
  - Los filtros solo se aplican si las listas existen y no están vacías.
- **R-CAT-03** [OBS] **Orden canónico**:
  - `cursoParalelos[asig]` y `paralelos` siguen el orden de aparición al recorrer la grilla **por filas y luego por columnas de sala**.
  - `bloquesPorParalelo[p]` va sin repetidos y ordenado de menor a mayor.
  - Este orden afecta el resultado de la fotografía (§5.6).
- **R-CAT-04** [OBS] Clase en una columna réplica con el mismo paralelo que su sala real: `replica = true`. No es otra clase, no suma horas y no ata profesores.

### 4.2 Fotografía (R-FOT)

- **R-FOT-01** [OBS] Determinista: la misma PREDICCION, la misma grilla, la misma configuración y la misma semilla (12345) dan la misma fotografía. Algoritmo exacto en §5.2.
- **R-FOT-02** [OBS] Cada alumno recibe **un paralelo por cada una de sus asignaturas que tiene paralelos** en el catálogo; las demás se ignoran. Un alumno sin ninguna queda sin carga y no cuenta en las métricas.
- **R-FOT-03** [OBS] La mejora local nunca agrega choques. Solo acepta cambios que bajan estrictamente la ventana penalizada del alumno. Puede desbalancear los paralelos. `PF_TEXTO_MEJORA_LOCAL`.
- **R-FOT-04** [CONF Ignacio 2026-12-10] (V-11) El número de réplicas R se toma automáticamente de la predicción; la interfaz no lo pide.
  - Antes [OBS]: las réplicas (1–1000) las declara quien regenera; no se validan contra PREDICCION. Cambiar R sin regenerar solo cambia la escala de lo mostrado. `pfLeerReplicas_`, `pfCambiarReplicas` (se siguen portando por paridad).
  - [CONF Ignacio 2026-12-14] (V-04, V-11) La predicción la genera siempre la app, y R se guarda junto con ella. No hay celda de la planilla que lo guarde y PREDICCION no se importa.

### 4.3 Métricas (R-MET) — unidades y ejemplos en §5.3 y §11

- **R-MET-01** [OBS] **Ventana cruda por día.**
  - Con los índices 0–6 del día, **con repeticiones** y ordenados, cada par consecutivo suma `b2 − b1 − 1`; si da negativo (traslape), suma **7**.
  - Si el primero es ≤ 3 y el último ≥ 4, suma **1** (almuerzo).
  - Un día con menos de 2 clases suma 0.
  - La ventana cruda de un alumno es la suma de los 5 días.
  - [CONF Ignacio 2026-12-14] (V-23) Las clases en el mismo bloque cuentan como choque (R-MET-03), no como ventana: el traslape deja de sumar 7. Antes [OBS]: suma 7 por cada traslape (tres clases en un bloque, 14); es la referencia de paridad (G-02) y el motor la reproduce en el modo antiguo. Sesión RC3.
- **R-MET-02** [OBS] **Ventana penalizada** = cruda si cruda ≤ V; si no, `V + (cruda − V)²`. V = `ventanaIdeal` = 4; si no es un número positivo, se usa 4.
  - [CONF Ignacio 2026-12-14] (V-23) La ventana ideal tiene que ser al menos 1: un valor vacío, 0 o negativo no se acepta. Antes [OBS]: en las ventanas del alumno se reemplaza por 4, pero la FO (R-MET-06) lo usa tal cual y la razón de ventanas se multiplica por un millón.
- **R-MET-03** [OBS] **Choques de un alumno** = Σ por bloque de (clases en el bloque − 1). Alumno con choque = choques > 0.
- **R-MET-04** [OBS] **Desbalance de una asignatura con n ≥ 2 paralelos** = σ poblacional de los inscritos (divide por n). Con n ≤ 1 vale 0.
- **R-MET-05** [OBS] **Resumen global** (`pfArmarResumen_`):
  - Alumnos con carga, alumnos con choque, % de alumnos con choque y choques: divididos por R.
  - Ventanas por alumno = Σ crudas / alumnos con carga (**no** se divide por R).
  - Desbalance = promedio de σ **solo entre asignaturas con ≥ 2 paralelos**, / R.
  - Choques más conflictivos: top 10 pares de paralelos que coinciden en un bloque, por alumnos que los tienen a la vez. Un par que coincide en varios bloques va en una fila, con su máximo. Se omiten los pares de dos cursos de servicio. `pfChoquesPrincipales_`.
  - Mayor desbalance: top 8 asignaturas por σ.
- **R-MET-06** [OBS] **FO** (`pfRazones_`; igual que `evaluar_fo.gs`):
  - `razónDesbalance = (Σσ / N ÷ Σ(media·cvIdeal) / N)^α`, con N = **todas** las asignaturas del catálogo.
  - `razónVentana = Σ penalizadas / max(con carga × V, 1e-6)`.
  - FO = producto de ambas. α = 1, cvIdeal = 0,1.
  - La app no la muestra.
- **R-MET-07** [OBS] **Formato** (`pfFmt_`):
  - Un decimal, coma decimal y punto de miles.
  - Redondeo de `Math.round` sobre |x|·10 con el signo aparte (½ se aleja de 0).
  - «≈0» si el valor redondeado da 0 pero no es 0.

### 4.4 Vigencia de la fotografía (R-VIG)

- **R-VIG-01** [OBS] La fotografía queda desactualizada si cambia cualquiera de estas huellas:
  - `pred`: hash de PREDICCION!A:B.
  - `paralelos`: qué paralelos tiene cada asignatura.
  - `config`: semilla, corregirSiglasConGuion, usarBusquedaLocal, ventanaIdeal y nombre de la hoja de matrículas.
  - `pfRevisarFotografia_`, `pfCompararOrigen_`.
- **R-VIG-02** [OBS] **Los bloques no entran en la huella.** Mover una clase con la fotografía fija es lo que se mide. Se guarda aparte `bloques` (el horario con que se generó) para avisar qué cambió desde entonces (`pfCambiosDesdeFoto_`).
- **R-VIG-03** [OBS] Al cargar, la app actúa según el estado:
  - Fotografía al día y sin paralelos movidos a mano: la usa.
  - Desactualizada o con paralelos movidos: la **regenera en la app sin guardarla** y muestra el motivo.
  - `PF_App.html › cargar`.

### 4.5 Profesores y disponibilidad (R-PRO)

- **R-PRO-01** [OBS] Solo CATEDRA, TALLER y LABORATORIO atan al profesor. **Las ayudantías no.** `PF_ACTIVIDADES_CON_PROFESOR`.
- **R-PRO-02** [OBS] Texto de profesores «A, B» (se separa por comas y se descartan los vacíos y «()»):
  - Si el paralelo **tiene taller** (alguna clase TALLER no réplica de su asignatura en la grilla, o MALLAS con horas de taller): con dos nombres, A va a cátedra y laboratorio y B al taller; con un nombre, ese nombre va a todo.
  - Sin taller: todos los nombres son de la cátedra.
  - `pfProfesoresDeClase_`, `pfParalelosConTaller_`.
  - [CONF Ignacio 2026-12-10] (V-10) **Regla nueva:** el profesor se registra por actividad (por ejemplo, un profesor hace una cátedra y otro hace otra cátedra y un laboratorio). Reemplaza la convención «A, B» = cátedra y taller. Lo anterior de esta regla queda como «Antes [OBS]» y es la referencia de paridad.
  - [CONF Ignacio 2026-12-14] (V-10) Al importar, la regla antigua da para cada actividad un valor **deducido y corregible**; si el archivo trae la hoja «ProfesoresPorActividad» (paralelo, actividad, profesor), esa manda.
- **R-PRO-03** [OBS] Disponibilidad:
  - Las columnas «Disponibilidad» y «Disponibilidad Agregados» de la grilla traen, por fila de bloque, siglas separadas por comas.
  - El diccionario sigla ↔ nombre sale de las columnas «sigla» y «profesor», desde la fila 3.
  - `pfRecursos_`.
- **R-PRO-04** [OBS] ¿Puede en el bloque? (`pfPuedeEnBloque_`)
  - Sin columnas de disponibilidad: «sin dato» (no se valida).
  - Profesor sin sigla: **siempre disponible** (se avisa).
  - Bloque sin fila en la grilla: no disponible.
  - Si no, según la lista del bloque.
  - [CONF Ignacio 2026-12-10] (V-07) Si el profesor no está disponible en el destino, la app avisa y, si el usuario acepta, se modifica la disponibilidad del profesor (se agrega ese bloque). Antes [OBS]: la disponibilidad solo se editaba en la planilla; la app solo avisaba (R-MOV-11).
- **R-PRO-05** [OBS] El profesor de un paralelo se edita en CursosYProfes!H. La celda Profesores de la grilla es una fórmula que la lee. `pfAsignarProfesor`, `pfEscribirProfesores_`.
- **R-PRO-06** [OBS] Tipo PLANTA o AGREGADO: por la columna de disponibilidad donde aparece su sigla, o por DIRECTORIO!TIPO. Correo: DIRECTORIO.
- **R-PRO-07** [CONF Ignacio 2026-12-10 y 2026-12-14] (V-19) **Carga del profesor.** La app la calcula y la muestra en una tabla.
  - Se mide en horas: los bloques de sus actividades por las horas que vale un bloque, que es un parámetro configurable.
  - Una actividad compartida suma sus horas a cada profesor que participa, a todos por igual (no se divide).
  - Jerarquizados y asociados se calculan igual.
  - No entran actividades fuera de la grilla.
  - [PROP] del equipo, sin respuesta explícita: no cuentan las ayudantías ni las réplicas (R-PRO-01, R-CAT-04) y un laboratorio dividido cuenta una vez (B-07).
  - Sin referencia de paridad: el código antiguo no la calcula (en la planilla es una fórmula).

### 4.6 Mover una clase (R-MOV)

- **R-MOV-01** [OBS] **Destinos evaluados:** los 35 bloques, menos el de origen y los bloques donde el paralelo ya tiene clase. Los cursos de servicio no reciben sugerencias. `pfSugerencias_` (límite 35 en la app, 8 en el panel).
- **R-MOV-02** [OBS] **Estimación incremental:** solo cambian las cifras de los inscritos del paralelo; las de los demás alumnos no cambian. Algoritmo en §5.4.
- **R-MOV-03** [OBS] **Reubicación** (opción «estimar reubicando», activa por defecto):
  - El inscrito que empeora (más choques o más ventana penalizada) vuelve a elegir paralelos sobre el horario nuevo.
  - Se queda con la elección nueva solo si deja menos choques, o los mismos y menos ventana penalizada.
  - Algoritmo en §5.4.
- **R-MOV-04** [OBS] **Conflictos** (impedimentos **blandos**), en el orden en que se agregan:
  - Por cada profesor de las clases del paralelo en el bloque de origen: `"{P} no está disponible en ese bloque"` (tiene sigla y no está en la disponibilidad del destino) y `"{P} ya hace clases ahí ({paralelos})"`.
  - Si el destino es clave protegida: `"{Ju 7 - 8} es clave protegida de la Escuela"`.
  - Sin profesor en la hoja: no se valida.
  - `pfConflictos_`.
  - [CONF Ignacio 2026-12-10] (V-07) «Ya hace clases ahí» pasa a impedimento **duro** (ver R-MOV-11). «No está disponible» sigue blando, con la opción de modificar la disponibilidad (R-PRO-04). [CONF Ignacio 2026-12-14] La clave protegida **bloquea, salvo que el administrador lo confirme**, y el cambio queda registrado (R-MOV-11).
  - Hecho en el motor (Sesión RC2, modo `"v07"`; specs/movimientos-confirmados).
  - Antes [OBS]: los tres son blandos, en el orden de arriba; es la referencia de paridad de `pfConflictos_` y `pfSugerencias_`.
- **R-MOV-05** [OBS] **Orden de los destinos:**
  1. Sin conflictos antes que con conflictos.
  2. `deltaAlumnosConChoque` ascendente.
  3. `deltaVentanaCruda` ascendente.
  4. `deltaChoques` ascendente.
  - El orden es estable sobre el recorrido 0..34 (`pfCompararSugerencias_`).
  - Un destino «mejora» si `deltaAlumnosConChoque < 0`, o si es 0 y `deltaChoques < 0` (`pfSugerenciaMejora_`).
  - [CONF Ignacio 2026-12-14] (V-07) Los destinos bloqueados (profesor con dos clases a la vez, clave protegida) van **al final de la lista, deshabilitados y con su motivo**; no se quitan. Antes [OBS]: el orden de arriba, que sigue siendo la referencia de paridad (G-09, G-10). Hecho en la Sesión RC2, y `POST …/sugerencias` ya lo usa; dentro de cada grupo se conserva el orden de arriba [PROP]. Mostrarlos deshabilitados es de la 16d.
- **R-MOV-06** [OBS] **Verificación completa** (`PF_App.html › simularDestino`):
  - «Antes» = fotografía **nueva** sobre la grilla actual; «después» = fotografía **nueva** sobre la grilla con la clase movida. Ninguna es la fotografía de trabajo.
  - Ambas con los mismos parámetros: un generador nuevo con la semilla y la mejora local de la fotografía vigente.
  - Δ = después − antes en alumnos con choque, ventanas por alumno y desbalance.
- **R-MOV-07** [OBS] **Sala de destino** (`pfSalasLibres_`):
  - Candidatas: salas vacías en ese bloque que no son réplica.
  - Orden: primero la misma sala de origen; luego las que «caben» (capacidad ≥ Est., o alguno de los dos desconocido), de menor a mayor capacidad (la desconocida cuenta como ∞); al final las que no caben, de mayor a menor.
- **R-MOV-08** [OBS] **Aplicar** (`PF_App.html › moverEnGrilla`):
  - Se mueven Curso, Actividad, Profesores y Est. (desplazamientos 0, 1, 2 y 4). **La celda Sala se queda.**
  - La marca A3 viaja con la clase y el origen recupera el nombre de su sala.
  - Réplica: se mueve con la clase si el destino es su sala real y la réplica está libre ahí; si no, se borra.
  - Colores y notas acompañan a la celda.
- **R-MOV-09** [CONF Ignacio 2026-12-10] (V-08) **Se implementan las dos formas** para compararlas: repartir de nuevo a todos los alumnos (como la app) y mover solo a los afectados (como el panel). ARQUITECTURA A8.
  - Antes [OBS]: en la app, reparto completo de todos los alumnos con la grilla nueva (`repartirDeNuevo`), que pasa a ser la fotografía de trabajo; en el panel B (`pfMoverParalelo`) solo se aplican las reubicaciones incrementales. Las dos son referencia de paridad.
  - [CONF Ignacio 2026-12-14] (V-24) Un laboratorio que ocupa dos salas en el mismo bloque se mueve con **las dos salas juntas**. Antes [OBS]: se mueve una sola clase y las dos formas dan bloques distintos, porque la otra sala sigue en la grilla (specs/cambios, pregunta 3).
  - Hecho en la Sesión RC2 (modo `"v07"`): al mover y al simular, las dos formas dejan los mismos bloques. [PROP] Vale para cualquier clase en varias salas del bloque; si faltan salas en el destino, no se mueve ninguna; cambiar de sala en el mismo bloque y eliminar tocan solo la clase elegida (specs/movimientos-confirmados).
- **R-MOV-10** [OBS] **Validaciones duras.** Si falla una, no se aplica nada:

| Validación | Mensaje |
|---|---|
| La celda de origen sigue conteniendo el paralelo | «La hoja cambió desde el análisis: vuelve a seleccionar {P}.» |
| La columna de origen es una sala | «Esa columna no es de una sala.» |
| El bloque de destino existe | «No encontré el bloque de destino en la hoja.» |
| La sala de destino es válida | «La sala de destino no es válida.» |
| La sala de destino no es réplica | «Esa sala es una réplica de otra: elige una sala de verdad.» |
| La sala de destino está vacía | «Esa sala se ocupó en {bloque} mientras elegías. Elige otra.» |
| El paralelo no tiene ya clase en el destino | «{P} ya tiene clases en {bloque}.» |

  Solo en la planilla, sin equivalente web: «La celda del curso tiene una fórmula: muévelo a mano.»
- **R-MOV-11** [CONF Ignacio 2026-12-10 y 2026-12-14] (V-07):
  - Profesor no disponible en el destino: aviso; si el usuario acepta, se mueve y se modifica la disponibilidad del profesor (R-PRO-04).
  - Profesor con dos clases a la vez: **no se permite** (bloquea, como las validaciones de R-MOV-10). Las ayudantías y las réplicas siguen sin atar al profesor (R-PRO-01, R-CAT-04).
  - Clave protegida [CONF Ignacio 2026-12-14]: **bloquea**, salvo que el administrador lo confirme explícitamente; el cambio queda registrado. [PROP] «El administrador» es el rol de coordinación (A7).
  - Hecho en el motor (Sesión RC2; specs/movimientos-confirmados): `validar_mover` y `mover_clase` con `modo="v07"` bloquean las dos cosas; la excepción levanta solo la clave protegida y queda en el Cambio con la regla, el bloque, quién, cuándo y el motivo (opcional) [PROP]. Simular un destino bloqueado se permite y la respuesta lo dice [PROP]. Falta aplicarlo por la API (13c) y comprobar el rol (13d).
  - Un destino que bloquea se muestra deshabilitado, al final de la lista y con su motivo [CONF Ignacio 2026-12-14] (R-MOV-05).
  - Preguntas para el equipo (V-07): ¿cómo se guarda y exporta la disponibilidad modificada? Si los datos importados ya traen un profesor con dos clases a la vez, ¿se avisa al importar (V-03) y se informa en R-DIA-03?
  - Antes [OBS]: los conflictos de R-MOV-04 **no impiden** mover; el botón pasa a «Mover de todos modos».

### 4.7 Otras ediciones (R-EDI)

- **R-EDI-01** [OBS] **Cambiar de sala en el mismo bloque:**
  - Candidatas según R-MOV-07; se mueve igual que en R-MOV-08.
  - No cambia la fotografía.
- **R-EDI-02** [OBS] **Cambiar tipo:**
  - Uno de los 4 tipos; también cambia el de la réplica.
  - No cambia la fotografía, pero sí las horas (R-ASG-01) y la lectura de profesores (R-PRO-02).
- **R-EDI-03** [OBS] **Eliminar una clase** (pide confirmación):
  - Borra Curso, Actividad, Profesores y Est., también en la réplica.
  - Si al paralelo le quedan clases: reparto completo.
  - Si era la última: regenera la fotografía y agrega el cambio «foto».
- **R-EDI-04** [OBS] **Pedir o quitar A3:**
  - Pedir escribe `A3*` en la celda Sala.
  - Quitar devuelve la fórmula del nombre de la sala (`=D$1`). En columnas sin nombre en la fila 1 (PISCIS), devuelve el texto del tipo.
  - Si un bloque pide A3 más de una vez, se avisa (no bloquea).
- **R-EDI-05** [OBS] **Invertir cátedra ↔ taller:**
  - Solo si el paralelo tiene taller y cátedra y taller tienen profesores distintos.
  - «A, B» pasa a «B, A»; en las ayudantías se escribe «(B, A)».
  - Al guardar se escribe CursosYProfes!H.

### 4.8 Agregar clases (R-ASG)

- **R-ASG-01** [OBS] **Horas según MALLAS:**
  - Tiene = 2 h × bloques distintos por tipo (sin réplicas).
  - Debe = las columnas CATEDRA, AYUDANTIA, TALLER y LABORATORIO de MALLAS (primera fila de la clave).
  - Se informa faltan/sobran.
  - «Impar» si alguna hora debida es impar y el total calza; en ese caso no se cuenta como faltante.
  - `pfHorasDelParalelo_`, `pfComparaHoras_`, `pfRevisarHoras_`.
- **R-ASG-02** [OBS] **Candidatos:**
  - Paralelos de CursosYProfes de asignaturas del catálogo **sin clases**.
  - Paralelos con clases a los que les faltan horas (sin contar los impares ni los de prestación).
  - Orden: primero los propios, por horas faltantes de mayor a menor; los de prestación van aparte.
- **R-ASG-03** [OBS] **Estimación por bloque:**
  - Si el paralelo ya tiene alumnos: cuántos **pasan a tener choque** (`estimarAgregar`).
  - Al pinchar un bloque: simulación completa con la clase agregada (`simularAgregar`).
- **R-ASG-04** [OBS] **Al agregar:**
  - Si el paralelo ya tenía clases: reparto completo.
  - Si es nuevo: regenerar la fotografía (cambio «foto»).
  - Validaciones: el paralelo está en CursosYProfes, la actividad es válida, la sala está libre y no es réplica, y el paralelo no tiene otra clase en el bloque. `pfAgregarClase_`.
- **R-ASG-05** [OBS] **Crear un paralelo copiando el horario de otro** (solo en el panel B):
  - Número = 1 + el mayor existente (CursosYProfes, grilla y excluidas).
  - Por cada clase del original se propone una sala libre del mismo bloque, sin repetir sala dentro del bloque.
  - Agrega al final de CursosYProfes una copia de la fila original con el número nuevo y limpia H, I, R, S y T.
  - No aplica a cursos de servicio.
  - `pfPropuestaParaleloNuevo`, `pfCrearParalelo`.

### 4.9 Diagnósticos (R-DIA)

- **R-DIA-01** [OBS] **¿Se pueden tomar juntas?** (`pfCombinaciones_`; con ≥ 2 asignaturas marcadas):
  - Un paralelo por asignatura; las asignaturas se ordenan por número de paralelos y luego por clave.
  - Búsqueda con poda, hasta 2·10⁶ nodos.
  - Cuenta las combinaciones sin choque y guarda las 5 mejores (menos choques y luego menos ventanas crudas).
  - Si no hay ninguna sin choque: sube el tope de choques de 1 a 20, lista los pares que chocan con cualquier paralelo y dice «sin qué asignatura sí se puede».
  - Avisa si las asignaturas no comparten carrera.
- **R-DIA-02** [OBS] **Choques de malla:** ver Glosario.
  - Es «grave» (sin alternativa) si una de las dos asignaturas tiene un solo paralelo; si no, informa cuántas combinaciones no chocan.
  - Respeta el filtro de carreras.
- **R-DIA-03** [OBS] **Conflictos de profesores:** por profesor, bloques con ≥ 2 paralelos distintos y clases fuera de su disponibilidad. Sin ayudantías.
- **R-DIA-04** [OBS] **Sala A3:** clases que la piden, por bloque; error si hay más de una en un bloque.
- **R-DIA-05** [OBS] **PISCIS → sala propia:**
  - Aplica a clases propias (no de servicio, no de prestación, no A3) en una sala de pool.
  - Se busca una sala IBC o SIB libre del mismo bloque **en la que quepa**.
  - Prioridad: cátedra y taller, luego laboratorio, luego ayudantía; dentro de cada una, más alumnos primero.
  - Una sala se sugiere una sola vez por bloque.
  - Talleres: Génesis primero. Cátedras: Génesis al final. Luego, menor capacidad.
- **R-DIA-06** [OBS] **Distribución por capacidad**, por bloque:
  - Proceso voraz de hasta 50 rondas: mover a una sala libre o intercambiar dos clases que reduzca más `Σ max(0, Est − capacidad)`.
  - Solo dentro del mismo grupo: Génesis con Génesis, el resto entre sí.
  - Solo clases propias sin réplica, en salas de capacidad conocida.
- **R-DIA-07** [OBS] **Fuera de la planilla:** las excluidas de R-CAT-02, en 5 grupos:
  - Paralelos que no están en CursosYProfes.
  - Servicio con otra numeración.
  - Optativos `OII`.
  - Asignaturas fuera de la hoja de asignaturas.
  - Reservas y textos sueltos (`RESERV`, `PEDIDA`).
  - Se pueden eliminar en lote.
  - [CONF Ignacio 2026-12-10] (V-21) Las celdas «RESERVADO …» se muestran como **bloqueo de sala**: la sala queda ocupada en ese bloque. Antes [OBS]: se excluyen con aviso, en el grupo «Reservas y textos sueltos» (`PF_App.html › tipoFuera`, `/^RESERV|PEDIDA/i`). `PEDIDA` y los textos sueltos siguen como excluidas. [CONF Ignacio 2026-12-14] Bloquea todo texto que empiece por «RESERV», sin importar mayúsculas; el bloqueo aparece como «Reservada» en la ocupación de salas exportada y se puede borrar en lote.
- **R-DIA-08** [OBS] **Reparto entre paralelos** (`pfPorQueReparto_`, `pfDiagnosticoReparto_`):
  - Por paralelo: asignados, % a quienes les chocaría, «mejor opción para» (los empates se reparten en fracciones) y las 3 causas principales.
  - Un paralelo tiene «pocos» alumnos si < 0,8 × el promedio, y «más» si > 1,2 × el promedio.
  - «Es por choques» si la diferencia de % es ≥ 5 puntos.

### 4.10 Edición, deshacer y guardar (R-GUA)

- **R-GUA-01** [OBS] **Cambios pendientes y deshacer:**
  - Todo cambio queda en `pendientes`, en orden, con su entrada de deshacer: las celdas tocadas (5 valores por sala), el estado y la fotografía anteriores, y cuántos pendientes quita.
  - Regenerar también se puede deshacer.
  - Tipos de cambio: `mover`, `agregar`, `actividad`, `eliminar`, `eliminarVarios`, `intercambio`, `a3`, `profesores`, `foto`, `marcasA3`.
- **R-GUA-02** [OBS] **Control de concurrencia al guardar**, en orden. Si alguno falla, no se escribe nada:
  1. Lock: espera hasta 30 s.
  2. El sello de la fotografía es el de la apertura.
  3. La huella de Curso y Actividad de toda la grilla es la de la apertura. Si no lo es, se ofrece «Guardar igual»: se escriben las celdas, pero no la fotografía.
  4. Cada celda a escribir tiene su valor «antes».
  - `pfGuardarTodoApp`.
- **R-GUA-03** [OBS] **Escritura:**
  - Solo Curso y Actividad de las salas que cambiaron.
  - Colores y notas de una vez.
  - Marcas A3 y CursosYProfes!H.
  - Al final, la fotografía, solo si cambió la asignación de algún alumno.
- **R-GUA-04** [OBS] **Estimación por paralelo:**
  - `Math.round(ocupación / R)` (½ hacia +∞) en CursosYProfes!K.
  - Se escribe si el encabezado es «Estimación» o está vacío.
  - La primera vez se respaldan las fórmulas originales.
  - La columna Est. de la grilla lee ese valor y lo usan la capacidad y la distribución.
  - [CONF Ignacio 2026-12-10] (V-22) La columna Est. tiene decimales porque es una estimación. No es necesaria en la planilla y se podría eliminar, pero la app debe poder calcular la estimación por su cuenta (este cálculo). Con la lectura por encabezado (V-02), Est. no es un encabezado obligatorio.
- **R-GUA-05** [OBS] **Ruta de respaldo** (con marcas de choques puestas en la hoja):
  - Repite los cambios de uno en uno y se detiene en el primero que falla.
  - No admite intercambios de sala.
  - `pfGuardarCambiosApp`. Es propia de la planilla.

### 4.11 Exportaciones (R-EXP)

[CONF Ignacio 2026-12-10] (V-16, parcial) La app exporta lo que sea útil: horarios seleccionados, el resumen, la ocupación de salas… No hace falta reproducir la forma completa de la planilla. Las reglas de abajo son el comportamiento antiguo [OBS] y siguen siendo la referencia de paridad.

- **R-EXP-01** [OBS] **Tabla de paralelos y horarios** (`tablaHorarios`):
  - Junta todas las clases de las asignaturas marcadas, las clases de los profesores marcados y las clases en las salas marcadas.
  - Un grupo por asignatura, ordenado por semestre y luego por clave; incluye los paralelos de CursosYProfes sin horario.
  - Columnas: Asignatura, Audiencias, Cátedra 1, Cátedra 2, Taller, Ayudantía, Laboratorio, Profesor, Correo.
  - Código con formato «ICI 1241-1»; todo como texto.
- **R-EXP-02** [OBS] **Copiar semana:** tabla de bloque × día con una clase por línea.
- **R-EXP-03** [OBS] **ResumenHorarios** (`pfTextosResumen_`):
  - Por cada código de la columna A (desde la fila 3) y cada tipo de clase: «Lu 5 - 6 (IBC 2-6)», una línea por clase.
  - Orden: bloque, y dentro del bloque el orden fijo `PF_ORDEN_SALAS_RESUMEN`.
  - Sin la réplica; las clases A3 salen como «sala/A3».

### 4.12 Interfaz (R-UI)

- **R-UI-01** [OBS] **Modos de la semana:**

| Modo | Se entra | Cada bloque muestra | Clic en un bloque |
|---|---|---|---|
| Normal | Al iniciar | Clases visibles, choques entre ellas, malla, A3, claves protegidas, profesores que no pueden | Ver las salas del bloque |
| Mover | Pinchar una clase | Δ estimado o ✓ verificado, salas libres, Génesis, conflictos (rayado ocre); clases con alumnos en común en rojo | Elegir destino; se verifica automáticamente |
| Asignar | Paralelo sin horario o «agregar clase» | Estimación o ✓, salas libres, conflictos del profesor | Elegir destino |
| Combinación | «Ver» una combinación | Solo esos paralelos | — |

- **R-UI-02** [OBS] **Filtros:**
  - Asignaturas por carrera, tipo (propia, prestación, otras escuelas), semestre y búsqueda.
  - Profesores (marcar planta o agregados); salas (Génesis, propias, PISCIS, A3).
  - Al iniciar se marca el primer semestre.
- **R-UI-03** [OBS] **Cifras de la barra superior:** las de R-MET-05 con su diferencia contra la fotografía inicial (verde si baja, rojo si sube; se muestra con |dif| ≥ 0,05 y hay pendientes).
- **R-UI-04** [OBS] **Color de una asignatura:** hash `h = (h·31 + código) mod 9973` sobre una paleta fija de 12 colores (`tono`).

---

## 5. Motor: algoritmos exactos

La implementación de referencia es `PF_Todo.gs` en `legacy/`, ejecutado con `tools/paridad/`. El pseudocódigo (estilo Python) sigue el código línea a línea en lo que cambia resultados. Las líneas citadas son de `PF_Todo.gs`.

**Comprobado:** una traducción directa a Python de §5.1–§5.3, más la lectura de la grilla de R-CAT-01 y la normalización de R-NOR-01/02, reproduce exactamente G-01, G-02, G-04 y G-05 (2026-12-08). El pseudocódigo de §5.4 no se ejecutó; para ese paso manda el código de referencia.

### 5.1 Generador `mulberry32` (`pfRandom_`, l. 144)

```python
def mulberry32(semilla):
    a = semilla & 0xFFFFFFFF
    def rnd():
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a
        t = imul(t ^ (t >> 15), t | 1)
        t ^= (t + imul(t ^ (t >> 7), t | 61)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296
    return rnd
# imul(x, y) = ((x * y) & 0xFFFFFFFF) con x, y tratados como uint32 (equivale a Math.imul >>> 0)
# Comprobación G-01: semilla 12345 → 0.9797282677609473, 0.3067522644996643, 0.484205421525985
```

`pfBarajar_(arr, rnd)` es Fisher-Yates desde el final: `for i = n-1..1: j = floor(rnd()*(i+1)); swap(i, j)`.

### 5.2 Fotografía (`pfConstruirFotografia_` l. 381, `pfAsignarAlumno_` l. 402, `pfBacktrack_` l. 485, `pfBusquedaLocal_` l. 519)

```python
def fotografia(cursos_por_alumno, cat, cfg):
    ocup = {p: 0 for p in cat.paralelos}           # en orden del catálogo
    rnd = mulberry32(cfg.semilla)                  # UNO para toda la fotografía
    return [asignar(c, cat.cursoParalelos, cat.bloquesPorParalelo, ocup, cfg, rnd)
            for c in cursos_por_alumno]           # en el orden de PREDICCION

def asignar(crudos, cp, bpp, ocup, cfg, rnd):
    cursos = [c for c in crudos if cp.get(c)]      # crudos: sin repetir, orden de PREDICCION
    if not cursos: return []
    cursos = sorted(cursos, key=lambda c: len(cp[c]))   # ESTABLE
    mejor = {'ch': inf, 'path': None}
    backtrack(0, set_vacio, 0, {}, cursos, cp, bpp, ocup, mejor)
    path = mejor['path'] or {}
    counts = [0]*35; asig = {}
    for c in cursos:
        p = path.get(c)
        if p: asig[c] = p; ocup[p] += 1; sumar(counts, bpp[p], +1)
    if cfg.usarBusquedaLocal:
        busqueda_local(cursos, asig, counts, ocup, cp, bpp, cfg.ventanaIdeal, rnd)
    return [asig[c] for c in cursos if c in asig]  # orden = cursos ordenados

def backtrack(pos, ocupados, choques, path, cursos, cp, bpp, ocup, mejor):
    if pos == len(cursos): mejor['ch'] = choques; mejor['path'] = path; return
    c = cursos[pos]
    for p in sorted(cp[c], key=lambda q: ocup.get(q, 0)):     # ESTABLE; ocup no cambia durante la búsqueda
        nuevos = sum(1 for b in bpp[p] if b in ocupados)
        if choques + nuevos >= mejor['ch']: continue           # poda
        backtrack(pos+1, ocupados | set(bpp[p]), choques + nuevos, {**path, c: p}, ...)

def busqueda_local(cursos, asig, counts, ocup, cp, bpp, V, rnd):
    orden = barajar(list(cursos), rnd)             # consume len-1 números del generador (0 si hay un solo curso)
    mejora = True
    while mejora:
        mejora = False
        for c in orden:
            act = asig.get(c)
            if not act: continue
            v_act = penalizada(ventana_de_conteos(counts), V)
            sumar(counts, bpp[act], -1)
            aceptado = False
            for q in cp[c]:                        # orden del catálogo, NO por ocupación
                if q == act: continue
                if any(counts[b] > 0 for b in bpp[q]): continue   # sin choques nuevos
                sumar(counts, bpp[q], +1)
                if penalizada(ventana_de_conteos(counts), V) < v_act:   # estricto
                    asig[c] = q; ocup[act] -= 1; ocup[q] += 1
                    mejora = aceptado = True; break
                sumar(counts, bpp[q], -1)
            if not aceptado: sumar(counts, bpp[act], +1)
```

### 5.3 Ventanas (`pfVentanaDia_` l. 686, `pfVentana_` l. 628)

```python
def ventana_dia(counts, desde):                    # counts: clases por bloque (35)
    previo = -1; total = 0; primero = ultimo = -1; n = 0
    for b in range(7):
        k = counts[desde + b]
        if not k: continue
        if primero < 0: primero = b
        ultimo = b
        for _ in range(k):
            if previo >= 0:
                v = b - previo - 1
                total += 7 if v < 0 else v
            previo = b; n += 1
    if n < 2: return 0
    return total + (1 if primero <= 3 and ultimo >= 4 else 0)

ventana_de_conteos = lambda counts: sum(ventana_dia(counts, d*7) for d in range(5))   # cruda
penalizada = lambda cruda, V: cruda if cruda <= V else V + (cruda - V)**2   # V inválido → 4
```

### 5.4 Movimiento incremental (`pfPrepararMovimiento_` l. 1165, `pfMetricasTrasMover_` l. 1201, `pfAplicarMovimiento_` l. 1228, `pfSugerencias_` l. 1348)

```python
def aplicar_movimiento(estado, ctx, P, desde, hasta, reubicar):
    afectados = ctx.indice[P]                       # alumnos con P, en orden de la fotografía
    actuales = ctx.bpp[P]
    quitar = desde in actuales
    agregar = (hasta == desde or hasta not in actuales) and 0 <= hasta < 35
    bpp_nuevo = copia(ctx.bpp); bpp_nuevo[P] = sorted(set(actuales) - {desde} | {hasta})
    if reubicar:
        ocup = copia(ctx.ocupacion); rnd = mulberry32(cfg.semilla)   # NUEVO por cada llamada
        memo = {}
    for i in afectados:
        antes = metricas(ctx.fotografia[i], ctx.bpp)              # choques, cruda, penalizada
        despues = metricas_tras_mover(antes, conteos_i, desde if quitar else None, hasta if agregar else None)
        final = despues
        if reubicar and (despues.choques > antes.choques or despues.pen > antes.pen):
            cursos = [asignatura(p) for p in ctx.fotografia[i]]
            restar_ocupacion(ocup, ctx.fotografia[i])
            firma = ",".join(sorted(cursos))
            if firma in memo: otra, m = memo[firma]; sumar_ocupacion(ocup, otra)
            else: otra = asignar(cursos, cp, bpp_nuevo, ocup, cfg, rnd); m = metricas(otra, bpp_nuevo); memo[firma] = (otra, m)
            if m.choques < despues.choques or (m.choques == despues.choques and m.pen < despues.pen):
                final = m; reubicaciones.append((i, otra))
            else:
                restar_ocupacion(ocup, otra); sumar_ocupacion(ocup, ctx.fotografia[i])
        acumular deltas (choques, cruda, penalizada, alumnos con choque) e histogramas
    return deltas, reubicaciones, bpp_nuevo

def sugerencias(estado, ctx, P, desde, limite, reubicar):
    res = []
    for d in range(35):
        if d == desde or d in ctx.bpp[P]: continue
        s = aplicar_movimiento(estado, ctx, P, desde, d, reubicar)
        s.conflictos = conflictos(P, desde, d) + (["… es clave protegida de la Escuela"] if d protegido else [])
        res.append(s)
    return sorted(res, key=orden_R_MOV_05)[:limite]          # ESTABLE
```

`metricas_tras_mover` resta 1 en el bloque de origen y suma 1 en el destino sobre los conteos del alumno. Solo recalcula `ventana_dia` de los días tocados. Choques: −1 si el origen tenía > 1 clase; +1 si el destino tenía ≥ 1.

El pseudocódigo de arriba no se ejecutó y difiere del código en detalles: `antes` sale de la preparación; los bloques nuevos no pasan por `set` (se quitan todas las copias del origen y se conservan otros repetidos); la `firma` se ordena con `sort()` de JS (unidades UTF-16, no puntos de código), y el corte es `slice(0, limite || 10)` (0 o vacío → 10; negativo cuenta desde el final). Como dice el pseudocódigo, la memoria por `firma` reutiliza la elección aunque la ocupación haya cambiado. Manda el código: ver `specs/movimientos/SPEC.md` (Sesión 10 y su revisión), que lo porta con paridad.

### 5.5 Mapa de funciones

| Tema | `PF_Todo.gs` (línea) | `PF_App.html` (línea) |
|---|---|---|
| Configuración | `pfConfigPorDefecto` 40 | — |
| Normalización | `pfNormalizarParalelo_` 169, `pfNormalizarCurso_` 202 | — |
| Catálogo | `pfColumnasDeSala_` 213, `pfConstruirCatalogo_` 272, `pfCursosPorAlumno_` 357 | `cargar` 343 |
| Fotografía | `pfConstruirFotografia_` 381, `pfAsignarAlumno_` 402, `pfBacktrack_` 485, `pfBusquedaLocal_` 519 | `generarFotografia` 418 |
| Métricas | `pfVentana_` 628, `pfVentanaDia_` 686, `pfEstadoDesdeFotografia_` 750, `pfDesbalanceAsignatura_` 773, `pfRazones_` 810, `pfChoquesPrincipales_` 2617, `pfArmarResumen_` 2669 | — |
| Recursos | `pfProfesoresDeClase_` 879, `pfRecursos_` 934, `pfConflictos_` 1038, `pfSalas_` 4333, `pfSalasLibres_` 4387 | — |
| Movimiento | `pfPrepararMovimiento_` 1165, `pfMetricasTrasMover_` 1201, `pfAplicarMovimiento_` 1228, `pfSugerencias_` 1348, `pfCompararSugerencias_` 1379 | `elegirClase` 1622, `tocarBloque` 1838, `moverEnGrilla` 1867, `simularCompleto` 1890, `repartirDeNuevo` 1907, `simularDestino` 1929, `aplicarMovimiento` 1992 |
| Diagnósticos | `pfPorQueReparto_` 1564, `pfDiagnosticoReparto_` 1661, `pfCombinaciones_` 1722, `pfRevisarHoras_` 1851 | `tablaHorarios` 708, `choquesDeMalla` 1190, `fueraDePlanilla` 1213, `sugerenciasSalasPropias` 2060, `conflictosDeProfesores` 2095, `sugerenciasDistribucion` 2184 |
| Edición y guardado | `pfRevisarFotografia_` 2541, `pfRegenerarFotografia_` 2917, `pfEscribirEstimacion_` 3266, `pfCodificarFotografia_` 3522, `pfMoverParalelo` 4517, `pfCrearParalelo` 4763, `pfDatosApp` 5182, `pfGuardarTodoApp` 5469 | `agregarClase` 1798, `eliminarClase` 2358, `deshacerUltimo` 2422, `guardar` 2457, `pintarGrilla` 1446 |
| Pruebas | `pfFixture_` 5648, `runTestsPF` 5696 | — |

### 5.6 Requisitos de paridad Python ↔ JS

1. **Órdenes que deciden el resultado:**
   - Alumnos en el orden de PREDICCION.
   - Asignaturas de cada alumno en orden de aparición y sin repetir.
   - `cursoParalelos` según R-CAT-03.
   - Los dos ordenamientos estables de §5.2. El `sorted` de Python es estable, como `Array.sort` en V8.
   - **Nada más depende del orden de iteración de los objetos.** Los recorridos `for…in` sobre claves numéricas (bloques, histogramas) se ordenan antes de usarse o no cambian el resultado; en Python basta con recorrer los bloques de forma ascendente.
2. **Uso del generador:**
   - La fotografía usa un único generador y solo lo consume `barajar` (con mejora local activa).
   - Cada `aplicar_movimiento` con reubicación crea uno nuevo.
   - La verificación completa (R-MOV-06) crea uno nuevo por cada simulación.
3. **Redondeos:**
   - `Math.round` de JS redondea ½ hacia +∞; el `round` de Python redondea al par. Para R-GUA-04 y para `pfFmt_` sobre |x|·10, usa `motor.formato.redondear_js`: `f = floor(x)`, y da `f + 1` si `x − f ≥ 0.5`, si no `f`.
   - No uses `floor(x + 0.5)`: la suma redondea antes del `floor`. Con `0.49999999999999994` da 1 y `Math.round` da 0 (comprobado en Node el 2026-12-09). Corregido en la Sesión 3; antes este punto recomendaba esa fórmula. Ningún resultado G-xx cambia.
   - G-03 cubre `2,35 → 2,4` y `1.234.567,25 → 1.234.567,3`.
4. **Enteros de 32 bits:** solo los usa `mulberry32`. Las máscaras de bloques de la versión JS son un detalle de implementación (B-20).

---

## 6. Flujos de usuario (paso a paso)

Cada paso cita las reglas que aplica.

**F-01 Cargar (CU-01)**
1. Leer la configuración (§7.4) y las listas del semestre: asignaturas, nombres, semestres, carreras, tipos, audiencias, paralelos de CursosYProfes y horas de MALLAS.
2. Leer la grilla y construir el catálogo (R-CAT-01 a R-CAT-04) y los recursos (R-PRO-03).
3. Revisar la vigencia de la fotografía y actuar (R-VIG-01 a R-VIG-03).
4. Avisar qué cambió en la grilla desde la última apertura: clases eliminadas o nuevas, con bloque y sala.
5. Marcar el primer semestre y pintar las cifras (R-UI-03), la barra lateral, la semana y los diagnósticos.

**F-02 Regenerar (CU-02)**
1. Pedir las réplicas (1–1000; sugerida: la última usada o 20, con el texto «PREDICCION tiene N filas: con R réplicas son N/R alumnos por semestre») y si usar mejora local.
2. «Generar en la app» (no guarda) o «Generar y guardar».
3. Es un paso que se puede deshacer (R-GUA-01).

**F-03 Mover (CU-04 a CU-06)**
1. Pinchar una clase: se calculan los alumnos en común con cada paralelo, las sugerencias (R-MOV-01 a R-MOV-05) y las salas libres por bloque.
2. Pinchar un destino: vista previa (estimación), salas (R-MOV-07) y verificación automática (R-MOV-06). «Verificar todos» recorre los destinos de a uno.
3. «Mover» (o «Mover de todos modos», R-MOV-11): R-MOV-08, R-MOV-09 y R-MOV-10; queda un cambio pendiente con «simulación completa: ±n».

**F-04 Agregar clases (CU-08):** R-ASG-01 a R-ASG-04.

**F-05 Guardar (CU-12):** R-GUA-02 a R-GUA-04. Después de guardar se recarga todo (F-01). Al cerrar con pendientes, se pregunta si guardar antes.

**Estados de la fotografía:**

| Estado | Se llega | Lo que ve el usuario |
|---|---|---|
| Guardada y al día | Lectura válida | Cifras normales |
| Generada en la app, sin guardar | F-02 «en la app», o F-01 con la fotografía desactualizada | Botón «Guardar fotografía» y aviso |
| Con pendientes | Cualquier cambio | «Guardar N cambios» y diferencias en las cifras |
| Desactualizada en la fuente | R-VIG-01 | Se regenera al cargar y se muestra el motivo |

**Mensajes de error al guardar (R-GUA-02):**
- «Otra persona está modificando la planilla. Intenta de nuevo.»
- «La fotografía de la planilla cambió desde que se abrió la app…»
- «{hoja} cambió desde que abriste la app… puedes guardar igual…»
- «La hoja cambió desde que abriste la app en n celdas (…): no se guardó nada.»

---

## 7. Modelo de datos

### 7.1 Fuentes actuales [NV en todas las filas: deducidas del código, sin contrastar con la planilla]

**Contraste con la planilla (2026-12-10, V-01).** Se revisó la estructura (encabezados y fórmulas, no los datos) de la copia anonimizada «Copia Programacion Docencia 2027-1 Anon», en el Drive del equipo. Lo marcado **[OBS-P]** se vio en esa copia; el resto sigue [NV]. Ningún dato de la planilla entra al repositorio.
- [CONF Ignacio 2026-12-10] (V-01) La copia anonimizada es de la planilla que se usa hoy: las marcas [OBS-P] de esta sección representan la planilla en uso.
- [OBS-P] HorariosYSalas, CursosYProfes y PREDICCION tienen la forma descrita abajo, con las diferencias anotadas en cada tabla.
- [OBS-P] La columna C de la grilla tiene los 35 bloques como texto (`1 - 2` … `13 - 14`); no hay celdas de fecha en esa columna (B-22).
- [OBS-P] Hojas que el código no menciona: `HORARIOS`, `CalendarioProgramación`, `ProgramacionEnNavegador`, `Tabla horarios` y `Hoja 31` → V-18.
  - [CONF Ignacio 2026-12-10] `HORARIOS`, `CalendarioProgramación`, `ProgramacionEnNavegador` y `Hoja 31` no son necesarias para la app: la importación no las lee. `Tabla horarios` tampoco se usa ni se importa [CONF Ignacio 2026-12-14] (V-18).

**HorariosYSalas** (`pfConstruirCatalogo_`, `pfSalas_`, `pfRecursos_`)

| Zona | Contenido | Edición |
|---|---|---|
| Fila 1, por sala | Nombre («IBC 2-1»), capacidad (`^cap[a-z]*\.?\s*:?\s*(\d+)`, por ejemplo «capac: 80»), marcas («GENESIS») | Fija |
| Fila 2 | A: clave de bloque; C: «Bloque»; desde D, 5 columnas por sala: `Curso, Actividad, Profesores, Sala, Est` (o `Tipo Sala` en +3 para el pool); después: `Disponibilidad`, `Disponibilidad Agregados`, …, `sigla`, `profesor` | Fija |
| Filas 3+, una por bloque | A «Lu 1 - 2», C «1 - 2» | — |
| Celda Curso | Texto del paralelo | **Editable** |
| Celda Actividad | Texto | **Editable** |
| Celda Profesores | Fórmula ← CursosYProfes!H (busca por Clave & Par., columnas B y C; entre paréntesis si la actividad es AYUDANTIA [OBS-P]) | Derivada |
| Celda Sala | Fórmula `=D$1`, o `A3*` | Derivada / marca |
| Celda Est. | Fórmula ← CursosYProfes!**J** (busca por Paralelo, columna D) [OBS-P]. El código antiguo escribe la estimación en K: ver CursosYProfes y V-19. [CONF Ignacio 2026-12-10]: tiene decimales porque es una estimación; no es necesaria y la app la calcula por su cuenta (V-22) | Derivada |
| Disponibilidad | Siglas separadas por comas, por bloque | Editable |

[OBS-P] Detalles de la grilla: la capacidad aparece con y sin espacio (`capac: 80`, `capac:80`; ambas calzan con la expresión). Las salas del pool no tienen nombre ni capacidad en la fila 1 y usan `Tipo Sala` en +3. El encabezado `Est` aparece también como `Est.`, y uno de ellos tiene `#REF!` (fórmula rota; el código no lee esa celda). Al final están `Disponibilidad`, `sigla` y `profesor`. Las horas de CursosYProfes (M–P) restan las clases de la columna de la sala réplica IBC 2-B, lo que confirma R-CAT-04.

**PREDICCION:** solo se lee A:B (la hoja tiene ~140 columnas). A = correlativo; B = «ICI1241, MAT1002». ~25.700 filas = alumnos × réplicas (réplica como orden principal) + ingresos.
- [OBS-P] El encabezado de A dice `rut`, pero en la copia trae el correlativo. Desde la columna E hay una tabla de resultados por sigla (`Sigla, Créditos, Malla, Total sin HOM, HOM, max_real, Reprueban` y una columna por asignatura) con valores, no fórmulas: la escribe la predicción y no es entrada de la importación.
- [OBS-P] La columna B trae, además de siglas, marcadores de optativos como `OPT_4CR_0` → V-20.
  - [CONF Ignacio 2026-12-10] `OPT_4CR_0`, `OPT_4CR_1` y `OPT_4CR_2` representan **optativos faltantes**. El archivo «Alumnos 2026-2» no los trae: se obtienen del porcentaje de avance y de la cantidad de optativos de cada carrera (generalmente 4). [CONF Ignacio 2026-12-14] (V-20) La columna P es el porcentaje de avance y, en los optativos, el porcentaje de créditos optativos; el sufijo es la cantidad de optativos que le faltan al alumno; en la simulación sí deben aparecer. Lo que falta está en V-20 (§13).

**Asignaturas⟨año⟩-⟨n⟩:** con «auto» se usa la hoja de nombre mayor que calce con `^Asignaturas\s*\d{4}-\d$`.

| Columna | Contenido |
|---|---|
| A | Clave |
| B | Tipo |
| C | Nombre |
| D | Semestre |
| F | Carreras («ICD, ICI, INF») |
| G | Audiencias |
| Q | Número de paralelos (lo usa copiarCursosAProfes) |
| «Paralelos 2026» | Dato histórico |

**CursosYProfes:**

| Columna | Contenido |
|---|---|
| B | Clave |
| C | Número de paralelo |
| D | Paralelo (cruce con la grilla) |
| H | Profesores |
| K | Estimación [NV]. En la copia, K es `Real` y la estimación está en J (ver abajo) |
| I, R, S, T | Ver abajo [OBS-P] |
| Encabezados NOMBRE, CARRERA, SEM* | Asignaturas de otras escuelas |

[OBS-P] Encabezados de la copia, en orden (fila 1):

| Col. | Encabezado | Contenido |
|---|---|---|
| A | (tipo) | `NORMAL` en las filas vistas |
| B, C, D | Clave, Par., Paralelo | Como arriba |
| E, F, G | Nombre asignatura, Cr., Carrera | Texto |
| H | Profesores | Texto, separados por coma |
| I | Correos | Fórmula ← DIRECTORIO, a partir de H |
| J | Estimación | Número (lo lee la celda Est. de la grilla) |
| K | Real | Fórmula ← ResumenHorarios!P |
| L | Sem | Fórmula ← MALLAS!F |
| M, N, O, P | C, A, T, L | Fórmula: horas de cátedra, ayudantía, taller y laboratorio en la grilla, con las de la malla entre paréntesis («4 (4)») |
| Q | Observaciones | Texto |
| R, S | (sin encabezado) | No son datos por paralelo: hay una tabla aparte, «Profesores Jerarquizados» y «Profesores Asociados», con un número por profesor → V-19. [CONF Ignacio 2026-12-10]: el número es la **carga del profesor**; la app debe calcularla y mostrarla en una tabla como esa o en una presentación más clara. Falta saber cómo se calcula (V-19) |
| T | (sin encabezado) | Vacía |

[CONF Ignacio 2026-12-10] (V-19) Con la lectura de columnas por encabezado (V-02a), la posición de la estimación (J o K) deja de importar.

[OBS] Consecuencias para el código antiguo, con esta copia: (1) `columnaEstimacion: "K"` con `encabezadoEstimacion: "Estimación"` hace que «escribir la estimación» se niegue, porque K dice `Real` (PF_Todo.gs l. 3275). (2) Al crear un paralelo, `columnasLimpiarCursos` (H, I, R, S, T) no borra I porque es fórmula, y la fila nueva va al final, así que no toca la tabla de R y S.

**MALLAS:** `Clave, Cr., Pre-requisitos, Semestre, Homologaciones, SeDicta? (SI | NO | HOM), Se Dicta Homologable?, Carrera, prob_aprob, CATEDRA, AYUDANTIA, TALLER, LABORATORIO` (horas). Una fila por (clave, carrera).

**ALUMNOS** (solo para la predicción): `carrera, codigo, claves_cursando, claves_no_aprobadas, opt_faltantes`. Tiene RUT, pero no se lee.

**DIRECTORIO:** Profesores o Nombre, Correos, TIPO.

**ResumenHorarios:** fila 2 con CATEDRA, AYUDANTIA, TALLER y LABORATORIO; columna A desde la fila 3 con los códigos.

**Estado técnico que no se migra como hoja:**
- `_Fotografia`: A2+ con los paralelos de cada alumno; B1 marca; C1 metadatos JSON `{pred, paralelos, config, bloques, replicas, busquedaLocal, generada, reubicaciones}`.
- `_EstimacionOriginal`, `_MarcasPrevias`, `_Excluidas`, `_UltimaGrillaApp`.
- Propiedades `PF_CONFIG_JSON`, `FO_CONFIG_JSON`, `PRED_PARAMETROS`.

### 7.2 Entidades del dominio (atributos [OBS]; normalización [PROP])

| Entidad | Clave | Atributos |
|---|---|---|
| Bloque | id 0–34 | dia, indice, etiqueta, inicio, fin, protegido |
| Sala | id | nombre, tipo, capacidad (o null), genesis, pool, replicaDe, orden |
| Asignatura | clave | nombre, semestre, carreras[], audiencias[], tipo, horasMalla{4 tipos} |
| Paralelo | `CLAVE-NN` | clave, numero, textoOriginal, externo, enCursos, estimacion (derivada). Antes [OBS]: además profesoresTexto («A, B») |
| Clase | (paralelo, bloque, sala) | actividad, pideA3, esReplica, profesores (por actividad, [CONF Ignacio 2026-12-10], V-10) |
| Profesor | nombre comparable | nombre, sigla, tipo, correo |
| Disponibilidad | (sigla, bloque) | origen (planta o agregados) |
| AlumnoSimulado | índice | asignaturas[] |
| Fotografía | sello | asignacion[i] = paralelos[], origen (§7.1) |
| Cambio | orden | tipo (R-GUA-01), datos, texto, verificado, reubicados |

**Relaciones:**
- Asignatura 1–N Paralelo; Paralelo 1–N Clase; Clase N–1 Bloque; Clase N–1 Sala; Sala réplica 0..1 → Sala real.
- Paralelo N–M Profesor por actividad: [CONF Ignacio 2026-12-10] (V-10) se registra el profesor de cada actividad, en lugar de deducirlo de «A, B» (R-PRO-02). Antes [OBS]: un texto por paralelo. Profesor N–M Bloque (disponibilidad; editable desde la app al aceptar un aviso, V-07). Profesor → carga (calculada, V-19).
- AlumnoSimulado N–M Paralelo (fotografía).

**Invariantes [OBS]:**
- Una sala tiene como máximo una clase por bloque (la réplica la ocupa con el mismo paralelo).
- Un paralelo tiene como máximo una clase por bloque (R-MOV-10, R-ASG-04). Un mismo paralelo en dos salas del mismo bloque (laboratorio dividido) se acepta y cuenta una vez (B-07).

### 7.3 Formatos que conviene conservar

**Fotografía `PF1`** (`pfCodificarFotografia_`):

```
PF1;<ancho>;<n>;<paralelos separados por coma, en orden de primera aparición>\n<fila1>,<fila2>,…
```

- Cada fila concatena índices en base 36, rellenados con ceros al ancho.
- Ancho = 2 si hay ≤ 1296 paralelos; 3 si hay más.
- Ejemplo real: G-04.

**PREDICCION comprimida para el transporte:** `{tokens[], listas:"a.b;c.d", indices:"0,0,1"}` en base 36 (`pfDatosApp`). Es un detalle de transporte y no hace falta conservarlo.

### 7.4 Configuración por defecto (`pfConfigPorDefecto` [OBS])

| Clave | Valor | Regla |
|---|---|---|
| ventanaIdeal | 4 | R-MET-02 |
| cvIdeal / alfa | 0,1 / 1 | R-MET-06 |
| semilla | 12345 | R-FOT-01 |
| usarBusquedaLocal | true (se pregunta al regenerar) | R-FOT-03 |
| corregirSiglasConGuion | false | R-NOR-02, B-01 |
| bloquesProtegidos | ["Ju 7 - 8"] | R-MOV-04 |
| salasReplica | {"IBC 2-B": "IBC 2-C"} | R-CAT-04 |
| exigirParaleloEnCursos | true | R-CAT-02 |
| reubicarAfectados | true | R-MOV-03 |
| columnasLimpiarCursos | H, I, R, S, T | R-ASG-05 |
| Réplicas por defecto | 20 (1–1000) | R-FOT-04 |

---

## 8. Requisitos obligatorios de la versión web

Lo que sigue es confirmado (C-xx) o se desprende de conservar la lógica actual. La propuesta de diseño está aparte, en §9.

1. **Stack y persistencia** según C-01; entrada por importación según C-02.
2. **Conservar sin cambios** las reglas R-NOR, R-CAT, R-FOT, R-MET, R-VIG, R-PRO y R-MOV-01 a R-MOV-08, salvo lo que se decida en V-07, V-08 y V-09.
3. **Paridad:** el motor en Python debe reproducir exactamente las pruebas doradas G-01 a G-12 (§11) y, con datos reales, la misma fotografía `PF1` y el mismo resumen que la versión actual con la misma semilla y R (CLAUDE.md: registrar datos, semilla y réplicas).
4. **Separación de responsabilidades:**

| Lógica de negocio (migrar) | Propio de Apps Script y Sheets (no migrar) |
|---|---|
| Bloques, normalización, catálogo | `getDataRange`, corte por «Curso» cada 5 columnas (solo si se importa el formato antiguo) |
| Fotografía, métricas, FO | Lock, Cache (trozos de 90 KB), Properties |
| Vigencia por huellas | Hojas ocultas `_*` |
| Movimiento incremental, reubicación, verificación completa | Respetar fórmulas, colores, notas, fórmulas R1C1 |
| Profesores, disponibilidad, salas, réplica, A3, Génesis, PISCIS | `google.script.run`, el motor enviado como texto |
| Horas MALLAS, choques de malla, combinaciones, diagnósticos | Menús, `onOpen`, `pfInstalar`; `DEBUGHORARIO` y `CONTARACTIVIDADES` |
| Validaciones de R-MOV-10 y R-ASG-04 | Ruta de respaldo R-GUA-05; límite de 6 min; corte a los 240 s de `pfMarcarChoques` |

5. **Datos personales:** el RUT se guarda solo en la base del servidor (V-26, [CONF Ignacio 2026-12-22, relatado por el equipo]; antes, no se pedía ni se guardaba). Datos inventados en las pruebas.

---

## 9. Propuesta de diseño web — [PROP], NO APROBADA

Es un borrador para discutir. No implementar sin el SPEC correspondiente revisado con Ignacio.

### 9.1 Importación

- Archivos normalizados (CSV o una hoja de XLSX cada uno), con ejemplos inventados:

```text
bloques.csv        id,dia,indice,etiqueta,protegido          0,Lu,0,"Lu 1 - 2",false
salas.csv          id,nombre,tipo,capacidad,genesis,pool,replica_de,orden
asignaturas.csv    clave,nombre,tipo,semestre,carreras,audiencias,cat_h,ayu_h,tal_h,lab_h
paralelos.csv      paralelo,clave,numero,profesores           ICI1111-1,ICI1111,1,"ANA, BETO"
clases.csv         paralelo,bloque,sala,actividad,pide_a3     ICI1111-1,"Lu 1 - 2",S1,CATEDRA,false
profesores.csv     sigla,nombre,tipo,correo
disponibilidad.csv sigla,bloque
prediccion.csv     alumno,asignaturas                         1,"ICI1111, ICI2222"
```

- [CONF Ignacio 2026-12-10] (V-02) **Se usa la opción A:** se carga la planilla actual descargada como Excel (XLSX con la forma actual). Si da muchos problemas, se evalúa la opción B (los archivos normalizados de arriba). La carga la hace la coordinación (rol de V-15). Exigencias:
  - a) Las columnas se leen por su encabezado, no por su posición. Si falta un encabezado obligatorio, la carga se detiene e indica cuál.
  - b) Al final de cada carga, un informe de validación: filas cargadas y saltadas, y advertencias, con hoja y celda.
  - c) La copia anonimizada 2027-1 como caso de prueba fijo, con su resultado esperado guardado. **Pregunta para el equipo (V-02):** CLAUDE.md prohíbe datos reales en el repositorio y en GitHub Pages; la copia anonimizada sigue teniendo horarios, salas y siglas reales. ¿Dónde se guarda con su resultado esperado (por ejemplo, fuera del repositorio, con acceso restringido, y una prueba que se activa con una ruta local)? ¿Basta la anonimización? No se agrega al repositorio mientras no se decida. Sugerencia de Ignacio (2026-12-14) [PROP]: un caso inventado con la forma de la planilla en el repositorio y la copia real solo en local.
  - d) [CONF Ignacio 2026-12-14] No se importan la hoja PREDICCION (V-04: la predicción la genera siempre la app) ni «Tabla horarios» (V-18). Si viene la hoja opcional «ProfesoresPorActividad», manda sobre la regla «A, B» (V-10).
- Antes [PROP]: alternativa o complemento, importar el XLSX con la forma actual de la planilla.
- **Informe de importación:**

| Situación | Clasificación propuesta |
|---|---|
| Faltan columnas requeridas | Error que bloquea |
| Bloque desconocido o ilegible | [CONF Ignacio 2026-12-14] (V-03): se salta la fila completa (todas las salas de ese bloque) y se avisa |
| Actividad desconocida u otro error en una sola celda | [CONF Ignacio 2026-12-14] (V-03): se salta solo esa clase y se avisa |
| Dos clases en la misma sala y bloque | Error |
| Paralelo o asignatura fuera de las listas | Advertencia; queda excluido, como en R-CAT-02 |
| Profesor sin sigla | Advertencia |
| Sala sin capacidad | Advertencia |
| Un campo con un valor de otro tipo | [CONF Ignacio 2026-12-10] (V-03): un dato en la columna equivocada o una celda que Sheets convirtió en fecha («1-2» leído como 1 de febrero) → **se salta la fila y se avisa**. [CONF Ignacio 2026-12-14]: «la fila» es todo el bloque solo si el error está en el bloque horario; si está en una celda, es solo esa clase |

[CONF Ignacio 2026-12-10] (V-03) Ignacio está de acuerdo con «su tabla», que probablemente es esta (la única que clasifica qué bloquea y qué avisa; §10 también tiene una columna «Decisión»): **falta confirmar a cuál se refiere** antes de quitar el [PROP] de las filas de arriba (el 2026-12-14 eligió la regla mixta sin confirmarlo de palabra: se sigue con esta tabla). Reglas confirmadas:
- La app es flexible: carga lo que puede y avisa de todo lo demás, sin ignorar nada en silencio.
- Convive con V-02a: un encabezado obligatorio que falta detiene la carga; un dato malo solo salta la fila.
- [CONF Ignacio 2026-12-14] (V-03) Regla mixta en HorariosYSalas: si el error está en el bloque horario, se salta la fila completa; si está en una sola celda, se salta solo esa clase (las 5 columnas de esa sala). En ambos casos se avisa.

### 9.2 Endpoints FastAPI

Valores en alumnos simulados; la interfaz divide por R.

La Sesión 13b implementó la importación, la configuración, la predicción y la fotografía, con algunas diferencias con esta tabla (sin PF1, y la fotografía se regenera sola). La 13b2 agregó los recursos, la vigencia, los diagnósticos, las sugerencias y la simulación. Mandan specs/escenario y specs/escenario-consultas.

| Endpoint | Entrada | Salida |
|---|---|---|
| `POST /escenarios/importar` | Archivos | `{escenarioId, version, informe, catalogo, recursos}` |
| `POST /escenarios/{id}/fotografia` | `{replicas, busquedaLocal}` | `{fotografiaPF1, resumen, origen}` |
| `POST /escenarios/{id}/sugerencias` | `{paralelo, bloqueDesde, reubicar}` | Lista ordenada (R-MOV-05) con deltas y conflictos |
| `POST /escenarios/{id}/simular` | `{cambios[]}` | `{antes, despues, segundos}` (R-MOV-06) |
| `POST /escenarios/{id}/cambios` | `Cambio`, `version` | Escenario actualizado; 409 si la versión no coincide |
| `POST /escenarios/{id}/deshacer` | — | Escenario anterior |
| `GET /escenarios/{id}/diagnosticos` | — | Secciones R-DIA |
| `GET /escenarios/{id}/exportar?formato=` | — | Escenario, tabla, ResumenHorarios, horarios seleccionados, resumen, ocupación de salas ([CONF Ignacio 2026-12-10], V-16: no hace falta la forma completa de la planilla). Antes [PROP]: también el XLSX con la forma de la planilla |

### 9.3 Vistas (Angular)

- `/importar`
- `/horario`: 3 paneles, como hoy; los modos de R-UI-01; enlaces profundos `?clase=ICI1241-01&bloque=7` y `?asignar=ICI1241-03`.
- `/tabla` (R-EXP-01), `/configuracion` (§7.4), `/exportar`.

### 9.4 Sesión y persistencia

- Un escenario en memoria del servidor por `escenarioId`, con copia exportable en el cliente (IndexedDB) para retomarlo.
- Control optimista por `version` en lugar del sello y la huella de R-GUA-02.
- «Exportar escenario» reemplaza a «Guardar en la planilla».
- **Respondida (2026-12-15, equipo), V-14:** el escenario se guarda en el servidor, en un archivo JSON con versión, y no en el navegador (IndexedDB). Lo implementado está en specs/escenario.
- Autenticación y despliegue: V-15. [CONF Ignacio 2026-12-10]: correo institucional y un rol de coordinación. Desde el 2026-12-22, cuentas de administrador y de lector que crea un administrador (§2.4, ARQUITECTURA A7). D5 sigue abierta; el equipo ya tiene los datos del servidor (2026-12-14).

### 9.5 Rendimiento

- PREDICCION tiene ~25.700 filas; hoy una fotografía con mejora local tarda segundos en el navegador.
- Opción: duplicar en TypeScript la estimación incremental (§5.4) para que el mapa sea instantáneo y dejar en Python la fotografía y la verificación. Decidir con una prueba de rendimiento (V-13).

---

## 10. Casos borde

| Id | Caso | Comportamiento actual [OBS] | Decisión |
|---|---|---|---|
| B-01 | Sigla con guion en PREDICCION (`FIN100-14`) | R-NOR-02 la corta a `FIN100`, que no existe en el catálogo (`FIN100-14`): **esos alumnos pierden la asignatura** (G-03) | [CONF Ignacio 2026-12-10] (V-09): el número tras el guion es parte del nombre del ramo; `FIN100-14` es la asignatura. Corregido como modo `"v09"` en la Sesión RC1; G-03 no cambia. [CONF Ignacio 2026-12-14]: es la única asignatura de ese tipo; su paralelo se escribe `FIN100-14-01`, y `FIN100-1401` es un error de datos (se salta esa clase y se avisa, V-03) |
| B-02 | Paralelo de 3 dígitos (`IER010-100`) | R-NOR-03 da la asignatura `IER010-` (G-03) | [CONF Ignacio 2026-12-14] (V-09): asignatura `IER010`, paralelo 100. Corregido como modo `"v09"` en la Sesión RC1; G-03 no cambia |
| B-03 | `MAT1002-X` | Se normaliza a `MAT1002-0X` y **no** es de servicio (solo `-XX` lo es) (G-03) | [CONF Ignacio 2026-12-10] (V-09): se lee como paralelo 1. [CONF Ignacio 2026-12-14]: da el paralelo 01 y conserva la marca «de servicio». Corregido como modo `"v09"` en la Sesión RC1; G-03 no cambia |
| B-04 | ≤ 6 caracteres o `CLAVE PROTEGIDA` | Se ignoran | Mantener |
| B-05 | Reservas o textos sueltos | Excluidos (R-DIA-07) | [CONF Ignacio 2026-12-10] (V-21): «RESERVADO …» se muestra como bloqueo de sala. [CONF Ignacio 2026-12-14]: vale para todo texto que empiece por «RESERV», sin importar mayúsculas; sale como «Reservada» en la ocupación exportada y se puede borrar en lote. Los demás textos sueltos: advertencia [PROP] |
| B-06 | Dos clases en el mismo bloque | +7 en la ventana y 1 choque (G-02) | [CONF Ignacio 2026-12-14] (V-23): cuenta como choque y no como ventana. G-02 no cambia (modo antiguo); Sesión RC3 |
| B-07 | Mismo paralelo en dos salas del mismo bloque | Cuenta una vez | Mantener |
| B-08 | Sala réplica | R-CAT-04, R-MOV-08 | Mantener |
| B-09 | Sala sin capacidad | Siempre «cabe»; va al final de las que caben | Advertencia |
| B-10 | Profesor sin sigla | Disponible siempre (R-PRO-04) | Mantener y avisar |
| B-11 | Paralelo sin profesor | No se valida (en el panel B se puede suponer uno) | Mantener y avisar |
| B-12 | Grilla sin columnas de disponibilidad | No se valida | Mantener |
| B-13 | Destino sin fila de bloque en la grilla | Se evalúa igual; el profesor sale «no disponible»; hay 0 salas libres | [PROP] En la web los 35 bloques existen siempre |
| B-14 | Mejora local | Puede desbalancear los paralelos (G-05) | Mantener con advertencia |
| B-15 | Réplicas mal declaradas | No se validan (R-FOT-04) | [CONF Ignacio 2026-12-10] (V-11): R se toma automáticamente de la predicción; el usuario no lo declara. [CONF Ignacio 2026-12-14]: la app guarda R junto con la predicción que genera |
| B-16 | Asignatura con todos sus paralelos excluidos | Aviso «sus choques no se están contando» | Advertencia |
| B-17 | Más de 1296 paralelos | `PF1` pasa a ancho 3 | Mantener |
| B-18 | Horas impares | R-ASG-01 | Mantener |
| B-19 | A3 pedida dos veces en un bloque | Aviso | Mantener |
| B-20 | Bloques 32–34 | La versión JS usa 2 máscaras de 32 bits (antes había superposición con 0–2) | Python sin límite; probar Vi 9-10 a 13-14 |
| B-21 | Tildes, espacios y Ñ en los nombres | R-NOR-04 | Mantener |
| B-22 | Fechas en celdas | Se pasan a texto | [CONF Ignacio 2026-12-10] (V-03): una celda que Sheets convirtió en fecha → se salta la fila y se avisa. Antes [PROP]: importar todo como texto. Responde el paso 0 y la pregunta 1 de specs/catalogo-grilla y la pregunta 3 de specs/catalogo-normalizacion; «fila» en HorariosYSalas sigue la regla mixta [CONF Ignacio 2026-12-14] (V-03). Hoy el motor ignora sin avisar las filas con bloque mal escrito (R-CAT-01): contradice «nada en silencio» y se resuelve al portar la importación. [OBS-P] La columna Bloque de la copia 2027-1 no tiene fechas (§7.1); el resto de las celdas no se revisó |
| B-23 | `evaluar_fo` | `Math.random` sin semilla; sus mensajes citan I8 e I9 pero lee de I7 e I8 | [CONF Ignacio 2026-12-14] (V-12): semilla fija, 12345 |

---

## 11. Pruebas doradas (resultados del motor actual)

Obtenidas ejecutando las funciones originales en Node el 2026-12-08. El detalle completo estaba en el anexo `escenario-prueba-B.json`, que no se conservó; se rehizo en `fixtures/escenario-b/` y `tools/paridad/esperados/`. **Reverificado el 2026-12-09:** `node tools/paridad/comparar-handoff.js` compara 112 cifras de esta sección con los esperados regenerados y no hay diferencias. Si cambian, mandan `tools/paridad/esperados/`. Configuración: R = 1, semilla 12345, V = 4, sin listas del semestre (sin filtros de R-CAT-02) y `reubicar` según cada caso.

**Escenario B (inventado).**
- Salas: S1 (capac. 40), S2 (30), S3 (20).
- Est. = 20 en toda clase.
- Disponibilidad: «A, B, C, D» en todos los bloques; además E en Lu 3-4, Vi 1-2 y Ma 5-6.
- Diccionario: A ANA, B BETO, C CARLA, D DANI, E EVA.

| Paralelo | Clases (bloque, sala) | Profesor |
|---|---|---|
| AAA1001-1 | Lu 1-2 S1, Mi 1-2 S1 | ANA |
| AAA1001-2 | Lu 3-4 S1, Mi 3-4 S1 | BETO |
| BBB2002-1 | Lu 1-2 S2, Ju 5-6 S2 | CARLA |
| BBB2002-2 | Lu 3-4 S2, Ju 9-10 S2 | DANI |
| CCC3003-1 | Lu 3-4 S3, Vi 1-2 S3 | EVA |
| DDD4004-1 | Mi 5-6 S2 | ANA |
| MAT1000-XX | Ma 1-2 S1, Ju 1-2 S1 | — |

PREDICCION (9 alumnos):

| Alumno | Asignaturas |
|---|---|
| 1 | AAA1001, BBB2002 |
| 2 | AAA1001, BBB2002, CCC3003 |
| 3 | AAA1001, CCC3003 |
| 4 | BBB2002, CCC3003 |
| 5 | AAA1001, MAT1000 |
| 6 | AAA1001, BBB2002, MAT1000 |
| 7 | CCC3003 |
| 8 | AAA1001, BBB2002 |
| 9 | AAA1001, DDD4004 |

| Id | Caso | Resultado esperado |
|---|---|---|
| G-01 | `mulberry32(12345)`, 3 primeros valores | 0.9797282677609473, 0.3067522644996643, 0.484205421525985 |
| G-02 | Ventanas (R-MET-01/02), V = 4 | Bloques [0,2,4] → 3. [0,6] → cruda 6, penalizada 8. [0,0] → cruda 7, penalizada **13**, choques 1 |
| G-03 | Normalización y formato | `ICI1241-1`→`ICI1241-01`; `ICI124101`→`ICI1241-01`; `FIN100-14-6`→`FIN100-14-06` (asig. `FIN100-14`); `MAT1002-X`→`MAT1002-0X` (asig. `MAT1002`); `IER010-100`→ asig. `IER010-`; `ABC12` y `CLAVE PROTEGIDA` → null. Token `FIN100-14` → `FIN100` (sin corregir) / `FIN100-14` (corregido). `pfFmt_`: 2.35→«2,4»; −2.35→«-2,4»; 0.04→«≈0»; 25700.5→«25.700,5»; 1234567.25→«1.234.567,3» |
| G-04 | Fotografía **con** mejora local | `PF1;2;9;AAA1001-01,BBB2002-02,CCC3003-01,AAA1001-02,BBB2002-01,MAT1000-XX,DDD4004-01` + `\n0001,020304,0200,0204,0503,050001,02,0304,0603` |
| G-05 | Fotografía **sin** mejora local | Igual que G-04 salvo el alumno 9: `…,0600` (queda en AAA1001-01; la mejora local lo pasa a -02 porque le quita 1 ventana el miércoles) |
| G-06 | Estado y resumen con mejora local | totVentana 17; cruda 11; choques 1; con carga 9; histCruda {0:7, 4:1, 7:1}; histChoques {0:8, 1:1}. Resumen: alumnos 9, con choque 1 (11,1 %), choques 1, ventanas/alumno 1,2222…, desbalance 0,5. choquesTop = [AAA1001-02 con CCC3003-01, Lu 3-4, 1 alumno] |
| G-07 | Lo mismo sin mejora local | totVentana 18; cruda 12; histCruda {0:6, 1:1, 4:1, 7:1}; ventanas/alumno 1,3333…; el resto igual que G-06 |
| G-08 | FO (R-MET-06) | Con mejora local: razónDesbalance 1,6666…, razónVentana 0,47222…, FO 0,787037…. Sin mejora: 1,6666…, 0,5, 0,83333… |
| G-09 | Sugerencias para CCC3003-01 desde Lu 3-4 (id 1), con mejora local, sin reubicar: 5 primeras | 1) Ma 5-6 (id 9): ΔalumCh −1, Δch −1, Δcruda −7, sin conflicto. 2–5) Ma 1-2, Ma 3-4, Ma 7-8, Ma 9-10: mismos deltas, conflicto «EVA no está disponible en ese bloque» |
| G-10 | Lo mismo **reubicando** | 1) Ma 5-6 (igual que G-09). 2) Lu 5-6 (id 2): ΔalumCh −1, sin reubicar −1, reubicados 2, conflicto de EVA. 3–5) Ma 1-2, Ma 3-4, Ma 7-8 |
| G-11 | Verificación completa: mover CCC3003-1 de Lu 3-4 a Mi 1-2 (S3) | Después, con mejora local: alumnos con choque 0, choques 0, ventanas/alumno 0,4444…, desbalance 0,5, FO 0,185185…. Sin mejora: ventanas/alumno 0,5555…. Δ alumnos con choque contra G-06 = **−1** |
| G-12 | `pfCombinaciones_` y salas libres | [AAA1001, BBB2002]: total 4, sin choque 2; mejores AAA1001-01+BBB2002-02 y AAA1001-02+BBB2002-01. [AAA, BBB, CCC]: total 4, sin choque 0, mínimo 1 choque (3 combinaciones), siempreChocan [], sinEstaSePuede [CCC3003, AAA1001, BBB2002]. Salas libres en Ju 7-8 (id 24) con Est. 25: S2 (cabe), S1 (cabe), S3 (no cabe) |

**Criterios de aceptación iniciales** (formato SPEC.md):
1. Dado el escenario B, cuando se genera la fotografía con mejora local, entonces el texto `PF1` es idéntico a G-04 y el resumen a G-06.
2. Dado el escenario B, cuando se eligen CCC3003-01 en Lu 3-4 y el destino Ma 1-2, entonces aparece el conflicto «EVA no está disponible en ese bloque», el destino queda después de Ma 5-6 y se puede mover igual (R-MOV-11, sujeto a V-07).
3. Dado un destino con la sala ocupada, cuando se intenta aplicar, entonces se rechaza con el mensaje de R-MOV-10 y el escenario no cambia.
4. Dado un movimiento aplicado, cuando se deshace, entonces la grilla, la fotografía y las cifras vuelven exactamente al estado anterior.
5. **Caso límite:** dado un archivo cuyo campo semestre contiene el nombre de un profesor, cuando se importa, entonces → V-03.

También existe la batería `runTestsPF` (`pfFixture_`: salas S1 y S2, profesores ANA, BETO y CARLA). Se recomienda portarla. Responde «TODO OK (293 comprobaciones)»: son 292 afirmaciones, porque también se cuenta una línea vacía (V-17). Se comprueba con `node tools/paridad/run-tests-pf.js`.

---

## 12. Dependencias externas

| Dependencia | Uso | Para la web |
|---|---|---|
| Google Sheets y Apps Script | Datos, concurrencia, caché, interfaz | Se reemplazan (C-01, C-02) |
| Script Python de `ProgramacionEnNavegador!K1` | Se pone en TRUE; algo externo lo vuelve a FALSE | V-06 |
| Navegador Académico PUCV | Origen de los % de aprobación y paralelos 2026-1 escritos en `test.gs` | Se importará como archivo (V-05, resuelto) |
| Notebook «Predictor2026» | Base conceptual de `Prediccion.gs` | Referencia |
| Google Fonts (IBM Plex) | Tipografía | Opcional |

Resumen del componente D (predicción), que se migra (V-04, resuelto) [OBS]:
- 20 réplicas, semilla 12345, `mulberry32`; ruido de ±0,1 en la probabilidad de aprobar.
- Cada alumno de ALUMNOS (carrera traducida a su malla con expresiones regulares) aprueba o reprueba lo que cursa.
- Sus pendientes disponibles son los que se dictan y tienen los prerrequisitos aprobados. Los ramos HOM se toman por su curso de reemplazo, elegido al azar.
- Prioridad `(13 − semestre) + 0,1·dependientes` con ±10 %. Se toman hasta 23 créditos.
- Un ramo de servicio que choca siempre con otro ya tomado se posterga.
- Los ingresos toman los ramos de 1.er semestre.
- Escribe PREDICCION!A:B y una matriz de co-ocurrencia con columnas de demanda.

---

## 13. Vacíos y decisiones pendientes

**Bloquean la importación**

| Id | Pregunta | Responsable |
|---|---|---|
| V-01 | **Resuelto (2026-12-10).** Contrastar §7.1 con la planilla real; significado de CursosYProfes!I, R, S y T → Se revisó la estructura de la copia anonimizada 2027-1 [OBS-P] (§7.1): I = Correos (fórmula), R y S = tabla aparte de profesores, T vacía. **La copia es de la planilla que se usa hoy** [CONF Ignacio 2026-12-10]: las marcas [OBS-P] representan la planilla en uso. Lo que salió de la revisión sigue en sus propias filas (V-18 a V-20). | Equipo |
| V-02 | **Resuelto (2026-12-15).** ¿Archivos normalizados (§9.1), XLSX con la forma actual, o ambos? → **Opción A: la planilla actual descargada como XLSX**; si da muchos problemas, se evalúa la B [CONF Ignacio 2026-12-10]. La carga la hace la coordinación. Exigencias: (a) columnas leídas por encabezado, y si falta uno obligatorio la carga se detiene e indica cuál; (b) informe de validación con filas cargadas y saltadas y advertencias, con hoja y celda; (c) la copia anonimizada 2027-1 como caso de prueba fijo con su resultado esperado (§9.1; ARQUITECTURA A3). Falta: **equipo**: (c) choca con CLAUDE.md («Solo datos inventados»), porque la copia tiene horarios, salas y siglas reales. ¿Dónde se guardan la copia y su resultado esperado (fuera del repositorio, con acceso restringido, y una prueba que se activa con una ruta local)? ¿Basta la anonimización? No se agrega al repositorio. (2026-12-14) Lo que quedaba de V-04 está resuelto: PREDICCION no se importa. Para (c) hay una sugerencia de Ignacio (2026-12-14), que no es una decisión [PROP]: combinar un caso inventado con la forma de la planilla en el repositorio y la copia real solo en local. Decide el equipo. **Decisión del equipo (2026-12-15), no de Ignacio:** se sigue esa sugerencia. El caso de prueba del repositorio es un XLSX inventado con la forma de la planilla (`fixtures/`); la copia real y su resultado esperado quedan solo en local, fuera del repositorio, y su prueba se activa con una ruta local y no corre en el CI. Sesión 13a. | Equipo |
| V-03 | **Resuelto (2026-12-14).** ¿Qué errores bloquean y cuáles avisan? (incluye «semestre con el nombre de un profesor») → Ignacio está de acuerdo con «su tabla» [CONF Ignacio 2026-12-10], probablemente la de §9.1 (Informe de importación). Reglas: un dato en la columna equivocada o una celda convertida en fecha se salta y se avisa; la app carga lo que puede y avisa de todo lo demás, sin ignorar nada en silencio; un encabezado obligatorio que falta detiene la carga (V-02a). Afecta a R-CAT-01, B-22 y las preguntas de specs/catalogo-grilla y catalogo-normalizacion. (2026-12-14) **Regla mixta** [CONF Ignacio 2026-12-14]: si el error está en el bloque horario (la columna del bloque: «1 a 2», una fecha, un bloque ilegible), se salta la fila completa, porque no se sabe a qué hora van esas clases; si está en una sola celda, se salta solo esa clase (las 5 columnas de esa sala). En ambos casos se avisa, con hoja y celda. Responde también la pregunta 3 de specs/fotografia (el bloque `NaN`). Ignacio eligió esta propuesta sin confirmar de palabra que «su tabla» es la de §9.1: se sigue con esa tabla [PROP] y, si hace falta, se confirma en la revisión semanal; no frena la Sesión 13a. | Ignacio |
| V-04 | **Resuelto (2026-12-09).** ¿PREDICCION se importa ya hecha, o la web también la genera (componente D)? → **La web también la genera: se migra D** [CONF Ignacio]. (2026-12-14) **La predicción la genera siempre la herramienta; no se importa la hoja PREDICCION** [CONF Ignacio 2026-12-14]. Consecuencia: sin el componente D no hay fotografía con datos importados (ARQUITECTURA A9), y R se guarda junto con la predicción que genera la app (V-11). | Ignacio |

**Alcance**

| Id | Pregunta | Responsable |
|---|---|---|
| V-05 | **Resuelto (2026-12-09).** Confirmar que se migra A; decidir sobre B, C, E, F y G → **Se migra todo: A, B, C, D, E, F y G** [CONF Ignacio]. C y F se migran como su equivalente web. G se migra como importación, sin datos reales en el repositorio (ver §2.2). H queda fuera ([PROP]) e I depende de V-06. | Ignacio |
| V-06 | **Resuelto (2026-12-22).** ¿Qué hace el script Python de K1, dónde corre y sigue en uso? → Es un programa de scraping de horarios reales de profesores; se podría incorporar [CONF Ignacio 2026-12-10]. Ignacio lo enviará en unos días (lo repitió el 2026-12-14). (2026-12-22) [CONF Ignacio 2026-12-22, por escrito] Envió el archivo (`programacionDocencia.py`) y aclaró que **no es necesario usarlo**: sirve para entender cómo se obtienen los datos. [OBS, leído el 2026-12-22] Corre en Linux con Chrome, fuera de la planilla, y revisa la celda K1 de `ProgramacionEnNavegador` cada 5 s; cuando pasa a TRUE entra al Navegador Académico con la cuenta de Ignacio, que se escribe por teclado, recorre los cursos del año y semestre pedidos y escribe una fila por paralelo en esa hoja, columnas A a K: código, nombre, profesores, cupo, ocupado, audiencia, cátedra, ayudantía, taller, laboratorio (cada una con sus bloques y sala) y la fecha de revisión; el estado va en K2 y al terminar K1 vuelve a FALSE. Usa además una credencial de Google que no viene con el archivo. No trae credenciales ni datos de personas. El archivo no entra al repositorio (decisión del equipo, 2026-12-22): lo tiene el equipo. La app no lee `ProgramacionEnNavegador` (V-18). La sesión Scraping queda pospuesta por el equipo. | Ignacio |

**Reglas de negocio**

| Id | Pregunta | Responsable |
|---|---|---|
| V-07 | **Resuelto en lo de Ignacio (2026-12-14); queda una parte del equipo.** ¿Los conflictos de profesor y la clave protegida siguen siendo avisos, o alguno bloquea? (R-MOV-11) → Profesor no disponible: la app avisa y, si el usuario acepta, se modifica la disponibilidad del profesor. Profesor con dos clases a la vez: no se permite (bloquea) [CONF Ignacio 2026-12-10]. Ver R-PRO-04, R-MOV-04 y R-MOV-11. Falta: **Ignacio**: la clave protegida. **Equipo**: ¿un destino que bloquea se quita de la lista o se muestra deshabilitado (R-MOV-05)? ¿Cómo se guarda y exporta la disponibilidad modificada? Un choque de profesor que ya viene en los datos importados, ¿se avisa al importar (V-03)? Propuesta del equipo (2026-12-11) [PROP]: (1) la clave protegida, configurable por escenario, en modo «aviso» (inicial, como hoy) o «bloqueo con excepción» (mover de todos modos con un motivo escrito); (2) para validar con Ignacio: un destino que bloquea se muestra deshabilitado, al final y con el motivo; la disponibilidad modificada es un Cambio del escenario (sigla, bloque, motivo, fecha), se puede deshacer y se exporta con `origen` (importada o agregada en la app); un choque de profesor que ya viene en la planilla se avisa al importar y en los diagnósticos, sin bloquear, y solo bloquea crear uno nuevo. Detalle y lo que habrá que implementar: specs/vigencia-recursos/SPEC.md; enviada a Ignacio el 2026-12-11. (2026-12-14) [CONF Ignacio 2026-12-14]: **la clave protegida bloquea, salvo que el administrador lo confirme, y el cambio queda registrado**; los destinos bloqueados aparecen **al final de la lista, deshabilitados y con su motivo**. No es configurable: fuera del modo antiguo de paridad no queda el modo «aviso». [PROP] «El administrador» se toma como el rol de coordinación (A7). Falta, **equipo**: dónde se guarda y cómo se exporta la disponibilidad modificada (specs/cambios, pregunta 1) y si los choques de profesor que ya vienen en la planilla se avisan al importar. Sesión RC2 de la HOJA-DE-RUTA. **Decisión del equipo (2026-12-15):** un choque de profesor que ya viene en la planilla se avisa en el informe de importación (Sesión 13a) y en R-DIA-03, y no bloquea la carga. Sigue abierta la pregunta 1 de specs/cambios. **Sesión RC2 (2026-12-16):** la clave protegida que bloquea, su excepción registrada y los bloqueados al final están hechos en el motor y en las consultas de la API; quedan preguntas menores para Ignacio (specs/movimientos-confirmados). | Equipo |
| V-08 | **Resuelto (2026-12-10).** Después de mover: ¿reparto completo (app) o solo reubicación (panel)? (R-MOV-09) → **Se implementan las dos formas para compararlas** [CONF Ignacio 2026-12-10]. ARQUITECTURA A8. | Ignacio |
| V-09 | **Resuelto (2026-12-14).** ¿Se corrigen B-01, B-02 y B-03, aunque cambie la serie histórica de la FO? → B-01: en `FIN100-14` el número tras el guion es parte del nombre del ramo, no el paralelo. B-03: `MAT1002-X` se lee como paralelo 1 [CONF Ignacio 2026-12-10]. Choca con el código ya portado: la Sesión 4 portó B-01…B-03 tal cual, con paridad en G-03, y `corregirSiglasConGuion` corrige B-01 solo en parte. Se corrige en una sesión futura de «normalización corregida» (specs/catalogo-normalizacion); los esperados G-03 no cambian. (2026-12-14) [CONF Ignacio 2026-12-14]: B-02, `IER010-100` se lee como asignatura `IER010`, paralelo 100. B-03, `MAT1002-X` se lee como paralelo 01 y **conserva la marca «de servicio»**. B-01, `FIN100-14` es la única asignatura de ese tipo en la carrera; su paralelo se escribe `FIN100-14-01` (asignatura `FIN100-14`, paralelo 01), y `FIN100-1401` es un error de datos: se trata con la regla de V-03 (se salta esa clase y se avisa). Se implementa como modo aparte en la Sesión RC1 «Normalización corregida»; los esperados G-03 no cambian. **Decisión del equipo (2026-12-14), no de Ignacio:** la app usa el modo corregido; el modo antiguo se conserva solo para las pruebas de paridad y para comparar con la app antigua. En el motor el modo antiguo sigue por defecto y la importación (Sesión 13a) pide el corregido de forma explícita. **Hecho en la Sesión RC1:** modo `"v09"` de `motor/catalogo/normalizacion.py` (`leer_paralelo`, `ParaleloInvalido` y el parámetro `modo` de las cuatro funciones); los tres puntos [PROP] y las preguntas que quedan (I1 a I5) están en specs/normalizacion-corregida. **Decisión del equipo (2026-12-15), no de Ignacio:** (E1) el modo corregido se lleva al resto del motor en una sesión aparte, la RC1b, antes de la 13b; (E2) la lista de siglas con guion es configuración del escenario, con `("FIN100-14",)` por defecto. | Ignacio y equipo |
| V-10 | **Resuelto (2026-12-14).** ¿Se mantiene «A, B» = cátedra y taller, o se registra el profesor por actividad? → **El profesor se registra por actividad** (por ejemplo, un profesor hace una cátedra y otro hace otra cátedra y un laboratorio) [CONF Ignacio 2026-12-10]. Ver R-PRO-02 y §7.2. Falta: **Ignacio y equipo**: con la opción A de V-02, CursosYProfes!H trae un solo texto «A, B» por paralelo. ¿De dónde se lee el profesor de cada actividad al importar? Propuesta del equipo (2026-12-11) [PROP]: (A) la regla antigua R-PRO-02 como base, cada asignación marcada «deducida» y corregible en la app, y el informe de importación lista los casos dudosos (más de 2 nombres, o varios nombres sin taller); (C) una hoja opcional «ProfesoresPorActividad» (paralelo, actividad, profesor) que manda sobre la regla. Se descartó (B), etiquetas en la columna H, porque rompe la fórmula de Correos. Detalle: specs/vigencia-recursos/SPEC.md; enviada a Ignacio el 2026-12-11. (2026-12-14) [CONF Ignacio 2026-12-14]: **se combinan las dos propuestas**. La regla antigua R-PRO-02 sirve como valor deducido y corregible y, si viene la hoja «ProfesoresPorActividad», esa manda. Motor: Sesión RC5; lectura de la hoja: Sesión 13a. | Ignacio |
| V-11 | **Resuelto (2026-12-10).** Valores por defecto (semilla, R, V, mejora local). ¿R se calcula desde la predicción? → Los valores por defecto de la simulación se mantienen (§7.4). R se toma automáticamente desde la predicción; no se escribe a mano [CONF Ignacio 2026-12-10]. `pfLeerReplicas_` y `pfSugerenciaReplicas_` se siguen portando por paridad, pero la interfaz no pide R (R-FOT-04, B-15). (2026-12-14) No hay una celda de la planilla que guarde las réplicas: **la app guarda R junto con la predicción que genera** [CONF Ignacio 2026-12-14]. Como PREDICCION no se importa (V-04), R nunca se lee de un archivo. [OBS, lectura rápida; se confirma en la Sesión 14a] En `Prediccion.gs` las réplicas son el parámetro `N_SIMULACIONES` (20). | Ignacio |
| V-12 | **Resuelto en lo de Ignacio (2026-12-14); queda una decisión del equipo.** ¿La falta de semilla en evaluar_fo es intencional? ¿Se muestra la FO en la web? → No hace falta mostrar la FO en la app, pero sí los choques y las ventanas [CONF Ignacio 2026-12-10]. (2026-12-14) **Semilla fija, 12345** [CONF Ignacio 2026-12-14] (B-23): el resultado debe ser reproducible. **Equipo (2026-12-21):** basta con calcular la FO internamente (`metricas/`, con paridad); el componente E (`fo.py`, 46 funciones) se pospone y la Sesión 15 no entra en esta versión. Como Ignacio dijo que E se migra (V-05, A6), falta avisarle y que lo acepte: `docs/PREGUNTAS.md`. A6 no cambia mientras tanto. | Equipo; falta Ignacio |

**Arquitectura y operación**

| Id | Pregunta | Responsable |
|---|---|---|
| V-13 | **Resuelto (2026-12-21).** ¿Motor solo en Python o estimación también en TS? Tiempos objetivo. Las mediciones de las Sesiones 7, 10 y 11 están en `docs/PREGUNTAS.md` (D2). Sugerencia de Ignacio (2026-12-14), que no es una decisión [PROP]: mantener todo en Python y optimizar antes de duplicar código en TypeScript. → **Todo en Python; no se duplica en TypeScript**, y lo que tarda se optimiza en el motor (sesión Rendimiento) [decisión del equipo, 2026-12-21; ARQUITECTURA A17]. | Equipo |
| V-14 | **Resuelto (2026-12-15).** Formato del archivo «escenario», autoguardado, reinicio del servidor → **Respondida (2026-12-15, equipo), no de Ignacio:** un archivo JSON por escenario en el servidor, con autoguardado y número de versión. La carpeta va fuera del repositorio y su ruta es configuración del servidor: los escenarios tienen datos reales y nunca se suben. ARQUITECTURA A11; specs/escenario. Queda abierta cuánto se conservan los archivos (specs/escenario, pregunta 7). | Equipo |
| V-15 | **Resuelto (2026-12-22).** Autenticación, roles de consulta, despliegue (GitHub Pages + hosting de FastAPI). (2026-12-09) FastAPI corre en un servidor propio que entregaron al equipo [CONF Ignacio]; faltan los datos de acceso. (2026-12-10) Los docentes entran con el correo institucional; una persona de la coordinación tiene acceso completo (leer, editar, modificar) y puede dar permisos extra a otros usuarios [CONF Ignacio 2026-12-10]. Se registra el rol, no el nombre ni el dominio del correo (CLAUDE.md: sin datos de profesores en el repositorio). §2.4, ARQUITECTURA A7. Falta: dónde se publica el frontend (D5); los datos de acceso del servidor. **Equipo**: si se anota el nombre de esa persona o el dominio del correo. (2026-12-14) Ignacio entregó los datos del servidor a un integrante del equipo, fuera del repositorio; no se anotan aquí. Ya no falta nada de Ignacio: queda D5, que decide el equipo. (2026-12-17) D5 se decidió: ARQUITECTURA A15. (2026-12-22) La parte del equipo crece: la misma decisión, si el servidor guarda a la persona o solo el rol, resuelve también `autorizadoPor` (Sesión 13d), el dueño de una consulta guardada (BD4), el historial de «quién movió qué» (MOCKUP 2) y el permiso de la IA, que Ignacio pidió solo para él (V-25). (2026-12-22) [CONF Ignacio 2026-12-22, relatado por el equipo]: no se usa el inicio de sesión institucional. Hay cuentas de **administrador** y de **lector**; un administrador las crea en una pestaña propia y pone el correo y la contraseña. La IA es de los administradores, así que su permiso ya no depende de esta pregunta. Quedaba abierto, del equipo: si las acciones se registran con la persona o solo con su rol. (2026-12-22) [CONF Ignacio 2026-12-22, por escrito]: **se registra a la persona, visible solo para administradores.** Vale para `autorizadoPor` (13d) y para el dueño de una consulta guardada (BD4). Si además hace falta un historial permanente de quién movió qué sigue abierto (MOCKUP 2). | Ignacio |
| V-16 | **Resuelto (2026-12-14).** ¿Hace falta exportar el XLSX con la forma de HorariosYSalas durante la transición? ¿Se consigue App_de_horarios.pdf? → La app exporta lo que sea útil (horarios seleccionados, el resumen, la ocupación de salas…); no hace falta reproducir la forma completa de la planilla [CONF Ignacio 2026-12-10] (§4.11, §9.2). El equipo ya tiene App_de_horarios.pdf, el manual de la app actual (2026-12-14). | Ignacio / Equipo |
| V-18 | **Resuelto (2026-12-14).** ¿Se usan las hojas `HORARIOS`, `CalendarioProgramación`, `ProgramacionEnNavegador`, `Tabla horarios` y `Hoja 31`? El código antiguo no las lee (§7.1) → `HORARIOS`, `CalendarioProgramación`, `ProgramacionEnNavegador` y `Hoja 31` no son necesarias para la app [CONF Ignacio 2026-12-10]. (2026-12-14) `Tabla horarios` no se usa y no hace falta importarla [CONF Ignacio 2026-12-14]. | Ignacio |
| V-19 | **Resuelto (2026-12-14).** En CursosYProfes, la estimación está en J y K dice `Real`, pero el código escribe la estimación en K y se niega si K no dice «Estimación» (§7.1). ¿Se movió la columna? ¿Qué es el número de la tabla «Profesores Jerarquizados / Asociados» de R y S, y la web lo necesita? → (1) Ignacio preguntó a qué hoja nos referimos y dijo que, si se leen las columnas por encabezado (V-02a), la posición deja de importar. Respuesta para Ignacio: la hoja es **CursosYProfes**; con la lectura por encabezado se resuelve. (2) El número es la **carga del profesor**; la app debe poder calcularla y mostrarla en una tabla como esa o en una presentación más clara [CONF Ignacio 2026-12-10]. Falta: **Ignacio**: ¿cómo se calcula la carga (horas o créditos, por semestre)? Se resuelve sin preguntar si las fórmulas de la planilla lo dejan claro. Propuesta del equipo (2026-12-11) [PROP]: la carga son los bloques semanales de cátedra, taller y laboratorio por semestre (sin ayudantías ni réplicas; un laboratorio dividido cuenta una vez), con conversión a horas configurable y columnas de apoyo (créditos y horas de la malla). Preguntas: unidad y horas por bloque; si una actividad compartida suma completa a cada profesor o se divide; si jerarquizados y asociados se calculan igual; si entran actividades fuera de la grilla. Un integrante del equipo compara el cálculo con la fórmula de la planilla real fuera del repositorio (sin subir datos ni cifras reales). Detalle: specs/vigencia-recursos/SPEC.md; enviada a Ignacio el 2026-12-11. (2026-12-14) [CONF Ignacio 2026-12-14]: la carga **se mide en horas**; una actividad compartida **suma sus horas a cada profesor que participa, a todos por igual** (no se divide); jerarquizados y asociados **se calculan igual**; **no entran** actividades fuera de la grilla; cuántas horas vale un bloque es un **parámetro configurable**. Siguen como [PROP] del equipo los detalles que Ignacio no mencionó: sin ayudantías ni réplicas, y un laboratorio dividido cuenta una vez (coherente con R-PRO-01, R-CAT-04 y B-07). Regla R-PRO-07; Sesión RC6. | Ignacio |
| V-20 | **Parcial (2026-12-14).** ¿Qué son los marcadores `OPT_…` (por ejemplo `OPT_4CR_0`) de PREDICCION!B: optativos sin asignar? ¿Cómo los trata la simulación? → `OPT_4CR_0`, `OPT_4CR_1` y `OPT_4CR_2` representan optativos faltantes. El archivo «Alumnos 2026-2» no los trae: se obtienen del porcentaje de avance y de la cantidad de optativos de cada carrera, que generalmente es 4 [CONF Ignacio 2026-12-10]. Afecta a la predicción (componente D, `prediccion.py`). (2026-12-14) [CONF Ignacio 2026-12-14]: la columna P es el porcentaje de avance y, en los optativos, el porcentaje de créditos optativos; el número final (`_0`, `_1`, `_2`) es la cantidad de optativos que le faltan al alumno; **en la simulación sí deben aparecer**. Encargo de Ignacio al equipo: revisar en el código antiguo por qué el máximo es 2 y no 4, y qué significa `_0` (Sesión 14a). [OBS, lectura rápida del 2026-12-14; se confirma en la Sesión 14a] En `Prediccion.gs` (l. 57, 289, 331 y 400-403) la cantidad es el parámetro editable `N_OPTATIVOS` (4, «Optativos máximos por alumno»), lo que le falta a cada alumno se lee de la columna `opt_faltantes` y se le descuentan los optativos `OII` que ya cursa, y el sufijo parece un **índice**: a quien le faltan n se le agregan `OPT_4CR_0` … `OPT_4CR_(n−1)`. Con esa lectura, `_0` sería «el primer optativo que falta» y no «le faltan 0»: la diferencia con la respuesta se confirma en la Sesión 14a y, si se mantiene, se le consulta a Ignacio. **[OBS, confirmado en la Sesión 14a, 2026-12-14]** El sufijo es un índice desde 0: `leerMallas_` crea `OPT_4CR_0 … OPT_4CR_(N_OPTATIVOS−1)` en cada malla (`_0…_3` con 4) y a quien le faltan n (recortado a `N_OPTATIVOS`) se le agregan `_0 … _(n−1)`. El código no limita a `_2`: los optativos van al final por prioridad (semestre 13), ocupan 4 créditos cada uno y con el tope de 23 un `_3` solo entra si el resto suma 7 créditos o menos; en datos inventados sí aparece (G-16). «4CR» son los créditos, escritos fijos en el nombre. No se corrige (paridad); va como pregunta para Ignacio en specs/prediccion (pregunta 1). Falta: **Ignacio** no dijo dónde se configura la cantidad de optativos por carrera (propuestas del equipo: parámetro editable, 4 por defecto, o tabla de mallas por carrera) ni de qué hoja es la columna P. | Ignacio / Equipo |
| V-17 | **Resuelto (2026-12-09).** ¿Cuántas comprobaciones tiene `runTestsPF`? La cifra distinta que anotó la bitácora venía de una ejecución cortada y se descarta [CONF por el equipo]. Comprobado con `node tools/paridad/run-tests-pf.js`, con `PF_Todo.gs` sin modificar: «TODO OK (293 comprobaciones)» y 0 fallas. [OBS] El número incluye una línea vacía que `runTestsPF` agrega antes de contar (l. 6474-6475), así que son **292 afirmaciones**. | Equipo |
| V-21 | **Resuelto (2026-12-10).** (Preguntado sin número junto a B-05 y R-DIA-07.) ¿Qué se hace con las celdas «RESERVADO …»? → Se muestran como **bloqueo de sala** [CONF Ignacio 2026-12-10]. Antes [OBS]: se excluyen con un aviso (B-05, R-DIA-07). (2026-12-14) [CONF Ignacio 2026-12-14]: bloquea todo texto que empiece por «RESERV», sin importar mayúsculas; el bloqueo aparece como «Reservada» en la ocupación de salas exportada y se puede borrar en lote. Sesión RC4. | Ignacio |
| V-22 | **Resuelto (2026-12-10).** (Preguntado sin número junto a la columna Est.) ¿Por qué Est. tiene decimales y hace falta? → Tiene decimales porque es una estimación. No es necesaria en la planilla y se podría eliminar, pero la app debe poder calcular la estimación por su cuenta [CONF Ignacio 2026-12-10] (R-GUA-04, §7.1). | Ignacio |
| V-23 | **Resuelto (2026-12-14).** (Preguntado sin número: specs/metricas, preguntas 1 y 2.) Una ventana ideal vacía o 0 multiplica por un millón la razón de ventanas de la FO, y tres clases en el mismo bloque suman 14 ventanas: ¿se corrige? → **La ventana ideal tiene que ser al menos 1, y las clases en el mismo bloque cuentan como choque**, no como ventana [CONF Ignacio 2026-12-14]. Cambia R-MET-01 y R-MET-02 fuera del modo antiguo; G-02 y G-08 no cambian. Sesión RC3. | Ignacio |
| V-24 | **Resuelto (2026-12-14).** (Preguntado sin número: specs/cambios, pregunta 3.) Al mover una de las dos clases de un laboratorio que ocupa dos salas en el mismo bloque, las dos formas de A8 dan bloques distintos: ¿cuál es la correcta? → **Las dos salas se mueven juntas** [CONF Ignacio 2026-12-14]. Con eso las dos formas vuelven a coincidir. R-MOV-09; Sesión RC2 (hecha, 2026-12-16). | Ignacio |
| V-25 | **Resuelto (2026-12-22).** Base de datos e IA de consultas. [CONF Ignacio 2026-12-22, relatado por el equipo]: (1) **sí a la base de datos**, para consultar por semestre, de distintos años o el actual. (2) En la app hay un apartado donde se escribe la consulta en código y el resultado sale en una tabla. (3) El **chatbot entrega el código** de la consulta que pide el usuario; la persona la corre. (4) El proveedor es **Claude** (Anthropic) e Ignacio entrega la llave de la API. (5) Lo usan **solo las cuentas de administrador** (el pedido inicial decía solo Ignacio). El código es SQL sobre SQLite: lo eligió el equipo (ARQUITECTURA A19). Falta: el tope de gasto, que se define con Ignacio, y si la universidad permite enviar a un proveedor externo la estructura de los datos y las preguntas. Nunca se envían filas. Sesiones BD1 a BD5, 16l y 16m. [CONF Ignacio 2026-12-22, por escrito]: (6) se usa la **API de Claude con el modelo Haiku 5.5 (`claude-haiku-5-5`) y razonamiento medio** (effort medium). (7) **El permiso para enviar las preguntas y la estructura de la base está.** (8) **El tope de gasto es de unos US$10 al mes y tiene que poder cambiarse**; en las pruebas se puede pasar. (9) La llave la tiene Ignacio: se guarda solo en el servidor, fuera del código, nunca en el repositorio, en un chat ni en el documento del grupo; si queda expuesta, se le avisa de inmediato para anularla. Dónde va exactamente lo fija la BD5. (10) Ejemplos de lo que quiere consultar: qué alumnos cursan una asignatura por segunda vez o más; qué alumnos cursaban el semestre pasado, no aparecen en este y no han egresado; cuántos alumnos tuvo cada asignatura y paralelo por semestre, y cuánto se alejó de la predicción; qué asignaturas y cuántas horas dictó cada profesor por semestre; qué salas y bloques se usan más y cuáles quedan libres; qué alumnos están por egresar y qué asignaturas les faltan. [OBS] Hoy no se lee si un alumno egresó ni los inscritos reales por paralelo: `docs/PREGUNTAS.md`, Histórico 6 y 7. | Ignacio |
| V-26 | **Resuelto (2026-12-22).** Identidad del alumno entre periodos. [CONF Ignacio 2026-12-22, relatado por el equipo]: idealmente se sigue al alumno, y **el RUT se guarda en la base de datos**, porque a la app y a la base entran solo ciertas personas. Cambia la regla anterior de §0 y §8. Se descartan el seudónimo y no seguir al alumno. [OBS] Hoy la importación no lee el RUT (`backend/app/importacion/hojas.py › leer_alumnos`, 5 columnas), aunque la hoja ALUMNOS lo trae. Falta: qué columnas trae el archivo de alumnos de la universidad y qué significa «los mejores alumnos» ([OBS] no se lee ninguna nota, promedio ni ranking). Sesión BD2. [CONF Ignacio 2026-12-22, por escrito]: el RUT se guarda solo en la base del servidor, visible solo para administradores, y no se envía a la IA. **En la hoja de alumnos el RUT es la primera columna**; las demás son las mismas de la copia anonimizada que tiene el equipo, donde esa columna se llama `id_anonimo`. **«Los mejores alumnos» se mide con «Prom. Ponderado», dentro de cada carrera y año de ingreso.** Los encabezados exactos están en esa copia, fuera del repositorio: Histórico 8. | Ignacio |
| V-27 | **Abierta (2026-12-22).** (Menor.) Una fecha en una columna de alumnos que la predicción no usa: ¿se salta al alumno, como hoy en las columnas leídas (V-03), o se vacía la celda con aviso? [OBS] Hoy una columna que no se lee no se examina. Sesión BD2. | Ignacio |

**Decisiones del equipo del 2026-12-15 para la API (Sesión 13b), no de Ignacio**

| Pregunta | Respondida (2026-12-15, equipo) |
|---|---|
| D3 / V-14 | Un archivo JSON por escenario en el servidor, con autoguardado y versión, en una carpeta fuera del repositorio |
| SPEC fotografia 2 | No se porta `pfSugerenciaReplicas_`; R sale de la predicción |
| SPEC fotografia 4 | El formato PF1 no se usa para guardar; el escenario se guarda como JSON |
| SPEC resumen 1 | La pantalla muestra el número real del paralelo (`IER010-100` → 100), no los 2 últimos caracteres. Lo entrega la API (13b2); el motor no cambia |
| SPEC resumen 2 | La API quita `servicio` de `choquesTop`. El motor no cambia |
| SPEC prediccion-salida 2 | Encabezado `["alumno", "asignaturas"]` y huella sobre `matriz_prediccion` |
| SPEC prediccion-salida 3 | La API regenera la fotografía después de la predicción y no muestra «Recuerda regenerar la Fotografía…». El texto del motor no cambia |
| SPEC prediccion-salida 4 | `validar_parametros` sigue rechazando las listas |
| SPEC prediccion-salida 5 | Sin alumnos simulados, la API responde con el mensaje de error y conserva la predicción anterior del escenario |
| SPEC importacion R4 | La importación vacía también Día y Bloque de una fila saltada: no cuenta para la disponibilidad |
| E5 (SPEC modo-corregido-motor) | La importación deja vacía la celda inválida y la informa; ya era así desde la 13a |
| SPEC importacion R5 | `siglas_con_guion` sin ninguna sigla vale la lista por defecto |
| SPEC interfaz-importar 1 y pedido 4 | El informe muestra las fechas como `03-02-2026` y deja `texto` vacío si falta la hoja o el encabezado |
| Funciones de PF_Io sin sesión | A la 13b2; de `pfTextoFiltroAsignaturas_`, los datos y no el texto |
