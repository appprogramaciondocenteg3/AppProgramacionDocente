# SPEC — vigencia de la fotografía y recursos (profesores, disponibilidad, conflictos)

## Encargo
- Funcionalidad y responsable: `backend/motor/vigencia.py` y `backend/motor/recursos.py`. Sesión 9, equipo con Claude Code.
- Tarjeta del tablero: Sesión 9 — vigencia y recursos.
- Usuario, situación concreta y decisión que necesita tomar:
  - Vigencia: al abrir el escenario, la coordinación necesita saber si la fotografía guardada sigue sirviendo o si hay que regenerarla (cambió la predicción, se agregó o quitó un paralelo, o cambió la configuración), y por qué.
  - Recursos: al pensar en mover una clase, necesita saber qué profesor la dicta, si puede en el bloque de destino y si ya tiene otra clase ahí (Sesiones 10 y 11).
- Estado: borrador del equipo. La parte A porta el comportamiento **antiguo** con paridad. La parte B registra las propuestas del equipo para V-07, V-10 y V-19, enviadas a Ignacio el 2026-12-11 en un documento aparte: son [PROP], no reglas confirmadas, y no se implementan aquí.
- Fecha y resultado de la revisión: 2026-12-11, Sesión 9. El plan se aprobó en modo plan.

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs` (PF_Recursos, l. 872-1095, y PF_Io, l. 2444-2556 y 3617-3631), rarezas incluidas. Lo marcado «Antes [OBS]» en HANDOFF es la referencia de paridad:
- R-PRO-02, antes [OBS]: el texto «A, B» se reparte entre cátedra y taller. La regla nueva de V-10 (profesor por actividad) [CONF Ignacio 2026-12-10] **no** se implementa todavía: falta saber de dónde se lee al importar.
- R-MOV-04, antes [OBS]: los conflictos son avisos de texto, en el orden en que se agregan. Que «ya hace clases ahí» sea duro [CONF Ignacio 2026-12-10, V-07 parcial] se implementa en las Sesiones 10 y 11, sin cambiar `conflictos` (ver «Pendiente de respuesta de Ignacio»).
- La clave protegida no está en `pfConflictos_`: la agrega `pfSugerencias_` (Sesión 10) y `pfArmarAnalisis_` como advertencia.

Ejemplo observado (fixture de runTestsPF, datos inventados: ANA con sigla A dicta ICI1111-01 en Lu 1-2 y ICI4444-01 en Vi 13-14):
- `conflictos(rec, "ICI1111-01", 0, 4)` → `["ANA no está disponible en ese bloque"]` (Lu 9-10 solo lista a C).
- `conflictos(rec, "ICI4444-01", 34, 0)` → `["ANA ya hace clases ahí (ICI1111-01)"]`.
- `hash_filas([["a", 1], ["b", 2]])` → `h1.h2.largo` en base 36; `huella_paralelos` no cambia si un paralelo cambia de bloque y sí si se agrega uno.

Escenario B (G-09/G-10, para la Sesión 10): `conflictos(rec, "CCC3003-01", 1, d)` da «EVA no está disponible en ese bloque» en varios destinos; la prueba compara los 35 destinos y los recursos completos con Node.

Fuera de esta entrega: sugerencias y movimientos (Sesión 10), cambios y validaciones duras (Sesión 11), diagnósticos y exportar (Sesión 12), lectura de la planilla, caché y endpoints (Sesión 13), y todo lo de la parte B.

## Datos e interfaces
Lógica pura, sin E/S. Las salidas conservan las claves camelCase de JS y su orden.

### Recursos (`construir_recursos(datos, catalogo, horas_mallas=None)`)
Ejemplo con el fixture (datos inventados), resumido:
```
{
  "disponibilidad": {0: {"A": True, "B": True}, 1: {"A": True, "B": True, "C": True}, 4: {"C": True}, …},  # ids int
  "siglaPorNombre": {"ANA": "A", "BETO": "B", "CARLA": "C"},
  "nombrePorSigla": {"A": "ANA", "B": "BETO", "C": "CARLA"},
  "profesorEnBloque": {"0|ANA": ["ICI1111-01"], "1|BETO": ["ICI2222-01"], …},
  "entradasPorParalelo": {"ICI1111-01": [{paralelo, bloque, actividad, profesor, sala, fila, columna, replica, profesores: ["ANA"]}], …},
  "conTaller": {},
  "tieneDisponibilidad": True
}
```
Produce: `construir_recursos` (motor), con la grilla y el catálogo de la importación. Consumen: `conflictos`, `puede_en_bloque`, `profesor_del_paralelo` (Sesiones 10-12) y la interfaz (lista de profesores, aviso de «sin profesor»).

### Funciones
| Función (motor) | Devuelve |
|---|---|
| `profesores_de_clase(texto, actividad, con_taller)` | nombres de la clase (R-PRO-01/02) |
| `paralelos_con_taller(entradas, horas_mallas)` | `{paralelo: True}` |
| `nombre_comparable(nombre)` | «MARIA GONZALEZ» (conserva la Ñ) |
| `buscar_columna(encabezado, texto)` · `separar_iniciales(celda)` | índice o −1 · siglas |
| `profesor_del_paralelo(recursos, paralelo)` | `{profesores, sinProfesor, porActividad}` |
| `otros_en(mapa, clave, paralelo)` | otros paralelos del profesor en el bloque |
| `conflictos(recursos, paralelo, desde, hasta, profesor_supuesto=None)` | textos de aviso |
| `sigla_de_profesor` · `puede_en_bloque` · `lista_profesores` | sigla o «» · `True/False/None` · `[{sigla, nombre}]` |
| `hash_filas(filas)` · `hash_texto(texto)` | `h1.h2.largo` · djb2, en base 36 |
| `huella_paralelos(catalogo)` · `huella_config_foto(cfg)` · `huella_estado(catalogo, marca, cfg)` | huellas |
| `comparar_origen(guardado, actual)` | motivos separados por «; » o «» |
| `revisar_fotografia(leida, huella_prediccion, catalogo, cfg)` | `{alDia, motivo[, marca, sello, meta]}` |

Ayudantes nuevos: `objeto_js.stringify_js` (`JSON.stringify`, sin importar `json`, prohibido en el motor), `objeto_js.igual_estricto` (`===`), `formato.base36_js` (sale de `fotografia/codificacion`) y `formato.unidades_utf16`.

## Funciones antiguas que cubre

| Función | Destino | Estado |
|---|---|---|
| `pfProfesoresDeClase_`, `pfParalelosConTaller_`, `pfNombreComparable_`, `pfBuscarColumna_`, `pfSepararIniciales_`, `pfRecursos_`, `pfProfesorDelParalelo_`, `pfOtrosEn_`, `pfConflictos_`, `pfSiglaDeProfesor_`, `pfPuedeEnBloque_`, `pfListaProfesores_` | `motor/recursos.py` | con paridad |
| `pfHashFilas_`, `pfHuellaParalelos_`, `pfHuellaConfigFoto_`, `pfCompararOrigen_`, `pfHash_`, `pfHuellaEstado_` | `motor/vigencia.py` | con paridad |
| `pfRevisarFotografia_` | `motor/vigencia.py › revisar_fotografia` (la decisión) + backend/app/ (leer la meta, Sesión 13) [PROP] | con paridad (la parte pura) |
| `pfHuellaPrediccion_` | backend/app/ (Sesión 13) [PROP]: la importación calcula `hash_filas` de PREDICCION A:B una vez; sin la caché de 10 minutos | pendiente |
| `pfClaveHuellaPrediccion_` | no migrar [PROP]: clave de CacheService | — |
| `pfOlvidarMeta_` | no migrar [PROP]: vacía `PF_MEMO` (caché de Sheets) | — |

## Reglas y decisiones abiertas

### Reglas portadas (obligatorias, [OBS])
R-VIG-01 y 02 (huellas sin bloques), R-PRO-01…04, R-MOV-04 en su forma antigua (tres avisos, en orden, sin repetir). Ver HANDOFF §4.4-4.6.

### Decisiones de traducción [PROP, Sesión 9]
1. `construir_recursos` **no muta** el catálogo. El original escribe `it.profesores` en las entradas del catálogo; aquí `entradasPorParalelo` lleva copias con `profesores` al final. El JSON es el mismo; las réplicas se comparten sin copiar (no llevan `profesores`, como en JS).
2. El respaldo `PF_MEMO.config.horasMallas` (cuando no llega `horasMallas`) no existe en el motor: quien llama pasa `cfg["horasMallas"]`. En Node, `generar-esperados.js` llama `pfRecursos_(HORARIO, cat)` con `PF_MEMO` vacío, que equivale a `horas_mallas=None`.
3. Claves de `disponibilidad`: ids `int`; las demás, texto, con el orden de JS (`ordenar_claves`; siglas numéricas como «10» van primero). `conflictos` y `puede_en_bloque` aceptan `4`, `4.0` o `"4"` como el mismo bloque (en JS es la misma clave).
4. Un paralelo que es clave del prototipo de JS (`constructor`) en `entradasPorParalelo` o `profesorEnBloque` lanza `NotImplementedError` (como P-01): inalcanzable desde el catálogo, porque los paralelos llevan guion y las claves de `profesorEnBloque`, «|». `porActividad` con una actividad del prototipo lanza `TypeError`, como JS.
5. `revisar_fotografia` recibe lo que el original leía de Sheets: la meta de la fotografía (`leida`) y la huella de PREDICCION. La prueba de paridad sustituye en Node `pfLeerMetaFotografia_` y `pfHuellaPrediccion_` por esos valores.
6. `hash_filas` recorre las filas como JS (`length` y `x[i]`, también dicts «array-like»; un índice que falta se escribe «undefined»). `huella_config_foto` escribe «undefined» para una clave ausente (no «null»). Los nombres se pasan a mayúsculas con `str.upper()` y se descomponen con `unicodedata` (NFD): pueden diferir de V8 solo en caracteres nuevos de una versión de Unicode que una de las dos no conozca.

### Pendiente de respuesta de Ignacio → respondido el 2026-12-14
**Respuestas** [CONF Ignacio 2026-12-14] (detalle en HANDOFF §13). V-07 está hecho en el motor desde la Sesión RC2 (2026-12-16, specs/movimientos-confirmados); lo demás, ver su sesión. Las sesiones son las de la HOJA-DE-RUTA y reemplazan a las que cita cada punto de abajo («Sesión 10», «Sesión 11»…), que ya pasaron.
- **V-07, clave protegida (punto 1):** se elige el bloqueo con excepción, no el modo configurable: bloquea, salvo que el administrador lo confirme, y el cambio queda registrado. No queda un modo «aviso» fuera del modo antiguo de paridad. → Sesión RC2.
- **V-10 (punto 2):** se combinan (A) y (C): la regla antigua como valor deducido y corregible, y la hoja «ProfesoresPorActividad» manda si viene. → Sesión RC5 (motor) y 13a (lectura de la hoja).
- **V-19 (punto 3):** en horas; una actividad compartida suma sus horas a cada profesor que participa, a todos por igual (`compartida="completa"`; la variante «dividida» se descarta); jerarquizados y asociados se calculan igual; no entran actividades fuera de la grilla (el parámetro `fuera_de_grilla` sobra); las horas por bloque son un parámetro configurable. Siguen [PROP]: sin ayudantías ni réplicas, y el laboratorio dividido cuenta una vez. → Sesión RC6.
- **V-07, propuesta del equipo (punto 4):** confirmado que un destino que bloquea se muestra deshabilitado, al final y con su motivo. Sigue con el equipo: dónde se guarda la disponibilidad modificada (specs/cambios, pregunta 1) y el aviso de los choques de profesor importados.

Lo que sigue es el texto original de la Sesión 9, como referencia de lo que hay que implementar.

Propuestas del equipo (2026-12-11) [PROP], enviadas a Ignacio el 2026-12-11 en un documento aparte. **No son reglas confirmadas y no se implementan en esta sesión.** La parte A deja los datos listos para agregarlas sin romper la paridad: lo nuevo va en funciones o parámetros nuevos con un «modo antiguo» por defecto, como en la normalización (V-09).

#### 1. V-07 · Clave protegida
- Propuesta: configurable por escenario, en dos modos: «aviso» (inicial, como hoy: el destino se ofrece con el aviso «… es clave protegida de la Escuela») o «bloqueo con excepción» (no se mueve, salvo que el usuario escriba un motivo; el motivo queda en el Cambio).
- Por defecto mientras no haya respuesta: «aviso» (comportamiento antiguo).
- Qué implementar cuando llegue:
  - `bloquesProtegidos` del escenario con modo: `{"modo": "aviso" | "bloqueo_con_excepcion", "bloques": [24]}` (hoy `ids_bloques(cfg["clavesProtegidas"])`) — configuración del escenario, backend/app/, Sesión 13.
  - `conflictos_detallados(recursos, paralelo, desde, hasta, profesor_supuesto=None, protegidos=None)` → `[{codigo: "no_disponible" | "ocupado" | "clave_protegida", tipo: "duro" | "blando", texto, profesor?, paralelos?}]`, con los mismos textos y el mismo orden que `conflictos` + la clave protegida — `motor/recursos.py` o `movimientos.py`, Sesión 10. `conflictos` no cambia (modo antiguo, paridad).
  - Validación con motivo en `cambios.py` (Sesión 11) y el motivo en la exportación (Sesión 12).

#### 2. V-10 · Profesor por actividad al importar
- Propuesta: (A) la regla antigua R-PRO-02 como base: cada asignación se marca «deducida» y se puede corregir en la app; el informe de importación lista los casos dudosos (más de 2 nombres, o varios nombres sin taller). (C) Una hoja opcional «ProfesoresPorActividad» (paralelo, actividad, profesor) que, si existe, manda sobre la regla. Se descartó (B), etiquetas dentro de la columna H, porque rompe la fórmula de Correos.
- Por defecto mientras no haya respuesta: R-PRO-02 tal cual (lo que ya hace `construir_recursos`).
- Qué implementar cuando llegue:
  - `profesores_por_actividad(entradas, con_taller, tabla=None)` → `{paralelo: {actividad: [{nombre, origen: "deducida" | "hoja" | "editada"}]}}` — `motor/recursos.py`, Sesión 13 (con la importación).
  - `construir_recursos(..., profesores_por_actividad=None)`: con `None`, el camino antiguo (paridad); con la tabla, `profesores` de cada entrada sale de ella — `motor/recursos.py`, Sesión 13.
  - Lectura de la hoja opcional y casos dudosos en el informe de validación (A3, V-03) — backend/app/, Sesión 13.
  - Corregir el profesor de una actividad como Cambio (deshacer, exportar) — `cambios.py`, Sesión 11; pantalla — Sesión 16+.

#### 3. V-19 · Carga del profesor
- Propuesta: bloques semanales de cátedra, taller y laboratorio por semestre, sin ayudantías ni réplicas; un laboratorio dividido (mismo paralelo en dos salas del mismo bloque) cuenta una vez. Conversión a horas configurable, y columnas de apoyo con los créditos y las horas de la malla.
- Preguntas enviadas: ¿en qué unidad se mide y cuántas horas vale un bloque? Una actividad compartida, ¿suma completa a cada profesor («compartida») o se divide? ¿Jerarquizados y asociados se calculan igual? ¿Entran actividades fuera de la grilla?
- Un integrante del equipo comparará el cálculo con la fórmula de la planilla real **fuera del repositorio**. Al repositorio no se suben datos ni cifras reales; solo el resultado de la comparación en palabras («coincide» o «difiere en …»).
- Por defecto mientras no haya respuesta: no se calcula la carga.
- Qué implementar cuando llegue:
  - `carga_profesor(recursos, catalogo, *, horas_por_bloque, compartida="completa" | "dividida", tipos=None, fuera_de_grilla=None)` → `[{profesor, sigla, tipo, catedra, taller, laboratorio, bloques, horas}]`; el laboratorio dividido se cuenta una vez por `(paralelo, bloque, actividad)` — módulo nuevo `motor/carga.py` (`recursos.py` ya tiene 364 líneas), en la sesión que se acuerde tras la respuesta (propuesta: Sesión 12, con los diagnósticos).
  - Columnas de apoyo desde MALLAS (`horasMallas`) y créditos — importación, Sesión 13; tabla en la interfaz, Sesión 16+.

#### 4. V-07 · Lo que propone el equipo (para validar con Ignacio)
- Un destino que bloquea se muestra **deshabilitado**, al final de la lista y con su motivo (no se quita).
- La disponibilidad modificada es un **Cambio** del escenario (sigla, bloque, motivo, fecha): se puede deshacer y se exporta con `origen` (`importada` | `agregada en la app`).
- Un choque de profesor que ya viene en la planilla se **avisa** al importar y en los diagnósticos, sin bloquear; solo se bloquea crear uno nuevo.
- Por defecto mientras no haya respuesta: el comportamiento antiguo (todo aviso, R-MOV-11 antes [OBS]).
- Qué implementar cuando llegue (junto con lo ya confirmado el 2026-12-10: «ya hace clases ahí» es duro y «no disponible» es blando con la opción de agregar la disponibilidad):
  - Sugerencias con `bloqueado` y `motivo` por destino, ordenadas al final sin cambiar el orden de los demás; el modo antiguo queda para G-09/G-10 — `movimientos.py`, Sesión 10.
  - `agregar_disponibilidad(recursos, sigla, bloque)` que devuelve recursos nuevos (sin mutar) y el Cambio `{tipo: "disponibilidad", sigla, bloque, motivo, fecha, origen}` con deshacer — `cambios.py`, Sesión 11; `origen` en la exportación — Sesión 12.
  - `choques_de_profesor(recursos)`: las claves de `profesorEnBloque` con 2 o más paralelos — `motor/recursos.py` o `diagnosticos.py`, Sesión 12 (R-DIA-03), y el aviso en el informe de importación, Sesión 13.

## Criterios de aceptación
- Dado el fixture de runTestsPF, cuando se piden los conflictos de mover ICI1111-01 de Lu 1-2 a Mi 1-2, entonces no hay ninguno; a Lu 9-10, «ANA no está disponible en ese bloque».
- Dado un laboratorio dividido (ICI1111-01 en dos salas de Lu 1-2 con ANA), cuando se mueve a Lu 9-10, entonces el aviso aparece una sola vez.
- Dada una grilla con la tabla de siglas pero sin columnas de disponibilidad, entonces `tieneDisponibilidad` es falso y no hay avisos de disponibilidad; `puede_en_bloque` da `None`.
- Dado el escenario B, cuando se arman los recursos con Python y con Node, entonces el JSON completo es idéntico, y los conflictos de CCC3003-01 desde el bloque 1 hacia los 35 destinos coinciden con los de G-09 y G-10 (sin la clave protegida).
- Dada una fotografía con su origen guardado, cuando se agrega un paralelo, entonces `revisar_fotografia` da `alDia` falso y «se agregaron o quitaron paralelos»; si solo cambia de bloque, sigue al día.

## Verificación de punta a punta
- `cd backend && .venv/bin/python -m pytest -rs`: `tests/test_recursos.py` (32) y `tests/test_vigencia.py` (35) comparan en vivo con Node: los asertos de runTestsPF l. 5743-5756, 5809-5822, 5853-5858, 5895, 5912-5928, 6146, 6206-6242 y 6423-6456, un barrido de conflictos (cada paralelo × origen × 35 destinos × 7 profesores supuestos) en 9 grillas, los recursos completos con su orden, y hashes con emoji, sustitutos sueltos, controles y filas «array-like».
- `node tools/paridad/run-tests-pf.js`: el código antiguo sigue en verde.

## Entrega
- 2026-12-11: 667 pruebas en verde (596 + 32 de recursos + 35 de vigencia + 4 de `test_motor_puro` sobre los módulos nuevos). runTestsPF: 292 afirmaciones, 0 fallas. `generar-esperados.js` sin cambios. Módulos bajo 400 líneas (`recursos.py` 364, `objeto_js.py` 356).
- Mutaciones a mano (21), una por una y revertidas: 19 detectadas (desplazamiento de djb2, `\n`→`\r`, `len` en vez de unidades UTF-16, `abs` en vez de `>>> 0`, `^` en pfHash_, «null» por «undefined», orden de claves y escapes de `stringify_js`, avisos repetidos, sin `tieneDisponibilidad`, `vistos` vaciado, el supuesto sobre el profesor de la hoja, `otros_en` sin excluir el paralelo, sin filtrar el bloque de origen, `!=` en vez de `===`, taller con el primer nombre, orden de `entradasPorParalelo`, `sort` por puntos de código y el orden de los dos avisos). Las 2 no detectadas son equivalentes: quitar un `| 0` intermedio en djb2 o sdbm no cambia el resultado módulo 2³², porque solo hay sumas y desplazamientos y el resultado final pasa por `>>> 0`.
- Revisión: hecha el 2026-12-11 (ver «Revisión»).

## Revisión
2026-12-11, sesión aparte (`claude/tender-hypatia-y6b97r`) sobre `main` en `c68146c` (PR #11 fusionado). Sin hallazgos: no se cambió código.
- Lectura línea por línea de `recursos.py` y `vigencia.py` contra `PF_Todo.gs` (l. 872-1095, 2444-2556 y 3617-3631). Bien reproducidos: veracidad de JS (`[]` y `{}` verdaderos en `it.profesores || …` y `recursos.conTaller || {}`), `===` con el bloque de origen, `4`/`4.0`/`"4"` como la misma clave, hashes con 32 bits, unidades UTF-16, base 36 y «undefined», orden estable de `lista_profesores` y avisos sin repetir.
- Decisión de traducción 1 (copias en lugar de mutar el catálogo): segura para la Sesión 10. `pfAplicarMovimiento_` y `pfSugerencias_` no modifican las entradas, y `pfArmarAnalisis_` lee `it.profesores` desde `recursos.entradasPorParalelo`, que lleva las copias.
- Comparador al azar fuera del repositorio: 40 grillas inventadas (tildes y Ñ, «()», ayudantías, siglas numéricas, encabezados en otras mayúsculas, con y sin `horasMallas`). Idénticos a Node, con el orden de las claves: los recursos completos; `conflictos` de cada paralelo y origen a los 35 destinos, sin supuesto y con dos supuestos; `profesor_del_paralelo`, `puede_en_bloque`, `sigla_de_profesor` y `lista_profesores`; `huella_paralelos`, `huella_estado`, `huella_config_foto` y `hash_filas`.
- Verificado: `pytest` 667 en verde (Python 3.13.18, Node 22.23.5, Linux); runTestsPF 292/0; `comparar-handoff.js` 112/112; `generar-esperados.js` sin cambios; GitHub Actions en verde en las 4 combinaciones sobre `c68146c`. INVENTARIO (75 con paridad) cuadra con sus filas; `recursos.py` 364 líneas.
- Para la Sesión 10: (1) la clave protegida la agrega `pfSugerencias_` después de `conflictos`, en modo antiguo para G-09/G-10; (2) `pfCompararSugerencias_` va con `ordenar_v8` (`total=True` solo sin `NaN`); (3) los ids de bloque deben llegar como `int`: con `"4"`, el `===` del origen no encuentra entradas y no hay conflictos; (4) al aplicar un movimiento de verdad (Sesión 11) hay que volver a armar los recursos, como el original; (5) medir en Python las sugerencias de 35 destinos (D2/V-13); (6) decidir en el SPEC dónde va `pfResumenTrasMovimiento_`.
