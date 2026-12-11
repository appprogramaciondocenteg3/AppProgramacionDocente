# SPEC · Diagnósticos de la grilla y exportar lo útil

## Encargo
- Funcionalidad y responsable: Sesión 12 (diagnósticos y exportar), Samuel Astudillo. Se adelanta a la 11b (otras ediciones) porque no depende de ella.
- Tarjeta del tablero: «Sesión 12 · Diagnósticos y exportar».
- Usuario, situación y decisión: la coordinación revisa el horario antes de publicarlo: qué asignaturas del mismo semestre coinciden (choque de malla), qué profesores tienen dos clases a la vez o fuera de su disponibilidad, qué paralelos no tienen las horas de MALLAS, qué clases de PISCIS podrían ir a una sala propia, qué salas quedan sobre su capacidad, por qué un paralelo tiene pocos alumnos y si un conjunto de asignaturas se puede tomar junto. Después exporta el horario de lo que marcó y el ResumenHorarios.
- Estado: acordada en el plan de la sesión (modo plan, 2026-12-11). Las reglas son [OBS]; V-16, V-21 y V-07 son [CONF Ignacio 2026-12-10].
- Fecha y resultado de la revisión: pendiente (revisión de la Sesión 12 en una sesión nueva).

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento del código antiguo (`legacy/apps-script-2026-12-07/PF_Todo.gs`, PF_Delta, PF_Marcas, PF_Io y PF_ResumenHorarios; `PF_App.html`, paneles de diagnóstico y tabla de horarios), con paridad exacta. Lo nuevo va como **modo aparte** y el antiguo es el modo por defecto, igual que el modo `"v07"` de la Sesión 11:
- V-21: «RESERVADO …» se muestra como bloqueo de sala (modo `"v21"` de `tipo_fuera` y `bloqueos_de_sala`).
- V-07: en `conflictos_de_profesores` y `conflictos_profesor_asig`, el modo `"v07"` agrega el código y el tipo (duro o blando) de cada conflicto.

El motor no arma HTML: donde el original arma HTML (`textoChoqueMalla`), devuelve los datos y el texto sin marcado [PROP]. Tampoco escribe archivos: exportar devuelve filas y textos; el XLSX o CSV es de la API (Sesión 13).

Fuera de esta entrega: otras ediciones (11b), guardar, la API, los archivos y la importación (13), predicción (14), FO (15), interfaz y HTML de los paneles, lo que espera a Ignacio (clave protegida, destino deshabilitado, V-10, V-19) y la corrección de V-09.

## Datos e interfaces
Subpaquetes nuevos (lógica pura, módulos de menos de 400 líneas). Todo se importa desde `motor.diagnosticos` y `motor.exportar`.

| Módulo | Funciones | Origen |
|---|---|---|
| `diagnosticos/comun.py` | `semestre_de`, `nombre_de`, `carreras_de`, `es_prestacion`, `texto_paralelo`, `info_salas`, `es_a3_celda`, `es_a3`, `sala_para_texto`, `prioridad_act`, `grupo_sala`, `sobra`, `severidad` (+ `COLORES_SEVERIDAD`) | `PF_App.html` (ayudantes); `pfColorPorSeveridad_` |
| `diagnosticos/combinaciones.py` | `combinaciones` | `pfCombinaciones_` |
| `diagnosticos/reparto.py` | `por_que_reparto`, `diagnostico_reparto` | `pfPorQueReparto_`, `pfDiagnosticoReparto_` |
| `diagnosticos/horas.py` | `TIPOS_HORAS`, `horas_del_paralelo`, `compara_horas`, `revisar_horas`, `texto_horas`, `horas_de_mallas`, `paralelos_sin_clases`, `horas_faltantes` | PF_Delta, PF_Io; `paralelosSinHorario`, `horasFaltantes` |
| `diagnosticos/malla.py` | `choques_de_malla`, `choques_de_malla_todos`, `texto_choque_malla`, `chocan_entre` | `PF_App.html` |
| `diagnosticos/fuera.py` | `fuera_de_planilla`, `tipo_fuera`, `bloqueos_de_sala` | `PF_App.html`; V-21 |
| `diagnosticos/profesores.py` | `profesores_asig`, `conflictos_profesor_asig`, `conflictos_de_profesores` | `PF_App.html`; V-07 |
| `diagnosticos/salas.py` | `solicitudes_a3`, `sugerencias_salas_propias`, `clases_movibles_de_sala`, `sugerencias_distribucion`, `sobrecupo_total` | `PF_App.html` |
| `exportar/resumen_horarios.py` | `ORDEN_SALAS_RESUMEN`, `columnas_resumen`, `textos_resumen` | PF_ResumenHorarios |
| `exportar/tablas.py` | `codigo_tabla`, `carreras_tabla`, `audiencias_tabla`, `tabla_horarios`, `clases_visibles`, `semana_como_tabla` | `PF_App.html` |
| `cambios/guardado.py` | `celdas_cambiadas`, `marcas_a3_cambiadas` | `PF_App.html` (paquete de «Guardar») |
| `catalogo/grilla.py` | `numero_columna` | `pfNumeroColumna_` (PF_Io) |

Las cifras de alumnos (reparto, choques de malla) están en **alumnos simulados**; donde el original divide por `R()` (`texto_choque_malla`, `diagnostico_reparto`) el motor recibe `replicas` y divide igual. Produce el motor; consumirán la API (Sesión 13) y los paneles (16+).

Ejemplo (datos inventados) de `choques_de_malla_todos`:
```json
[{"a": "AAA1001-01", "b": "BBB2002-01", "semestre": "1", "carreras": ["ICI"], "sinAlternativa": false, "bloques": [0, 7]}]
```

### Estado global del navegador → parámetros [PROP]
Amplía el mapeo de `specs/cambios/SPEC.md`:

| Global | Parámetro |
|---|---|
| `cfg` | `config` (`semestresAsignaturas`, `carrerasAsignaturas`, `tiposAsignaturas`, `nombresAsignaturas`, `audienciasAsignaturas`, `horasMallas`, `paralelosCursos`, `asignaturasSemestre`, `hojaAsignaturasUsada`, `salasReplica`) |
| `catalogo`, `recursos`, `grilla` | `catalogo`, `recursos`, `grilla` |
| `salasInfo` | `salas_info`: `{columna: {columna, nombre, capacidad, marcas, genesis, tipo, pool}}` de `info_salas(grilla_cargada, catalogo)`. **Es el de la grilla cargada** (aviso H5 de la revisión de la Sesión 11) |
| `grillaOriginal` | `grilla_original` |
| `ctx.fotografia`, `ctx.indice`, `R()` | `fotografia`, `indice`, `replicas` (`replicas \|\| 1`) |
| `vista.carreras` | `carreras`: `{codigo: True}` (vacío = todas) |
| `asig.id`, `asig.tipo`, `asig.curso` | `paralelo`, `tipo`, `curso` |
| `D.profesoresCursos` | `profesores_cursos` |
| `D.directorio` | `directorio`: lista de `{nombre, correo, tipo}` |
| `vista.asignaturas`, `vista.salas`, `vista.profesores`, `vista.combinacion`, `fuentesTabla`, `camposTabla`, `mov`, `asig` | `seleccion` (exportar): `{asignaturas, salas, profesores, combinacion, fuentes, campos, paralelo_movido, paralelo_asignado}` |
| `piscisSinEspacio` (global que escribe `sugerenciasSalasPropias`) | se devuelve: `{sugerencias, piscisSinEspacio}` |

## Funciones antiguas que cubre
Filas de `docs/INVENTARIO.md`:
- Parte A (servidor): `pfCombinaciones_` (PF_Todo.gs:1722), `pfPorQueReparto_` (1564), `pfDiagnosticoReparto_` (1661), `pfHorasDelParalelo_` (1823), `pfComparaHoras_` (1835), `pfRevisarHoras_` (1851), `pfTextoHoras_` (1871), `pfHorasDeMallas_` (2320), `pfColorPorSeveridad_` (1910, motor), `pfAjustarMatriz_` (1923, «no migrar»).
- Parte B (navegador): `choquesDeMalla` (1190), `choquesDeMallaTodos` (1280), `textoChoqueMalla` (1325), `chocanEntre` (1347), `fueraDePlanilla` (1213), `tipoFuera` (1223), `paralelosSinHorario` (559), `horasFaltantes` (572), `profesoresAsig` (1717), `conflictosProfesorAsig` (1726), `conflictosDeProfesores` (2095), `solicitudesA3` (960), `marcasA3Cambiadas` (977), `sugerenciasSalasPropias` (2060), `clasesMoviblesDeSala` (2167), `sugerenciasDistribucion` (2184), `sobrecupoTotal` (2233), `celdasCambiadas` (2444).
- Ayudantes del navegador que los diagnósticos necesitan (pasan de «interfaz» al motor): `semestreDe` (551), `nombreDe` (552), `textoParalelo` (570), `esPrestacion` (581), `carrerasDe` (604), `armarSalas` (523, completo: `info_salas`), `esA3Celda` (953), `esA3` (954), `salaParaTexto` (958), `prioridadAct` (2052), `grupoSala` (2177), `sobra` (2178).
- Parte C (exportar): `pfColumnasResumen_` (4932), `pfTextosResumen_` (4944), `codigoTabla` (664), `carrerasTabla` (668), `audienciasTabla` (690), `tablaHorarios` (708), `semanaComoTabla` (1404) y `clasesVisibles` (1394), que la alimenta. `pfActualizarResumenHorarios` y `pfAvisarResumen_` siguen «no migrar».
- PF_Io «(revisar destino)»: de las 38, solo `pfNumeroColumna_` (3169) es parte de una exportación (`pfColumnasResumen_` traduce letras de columna): pasa a `catalogo/grilla.py`. Las otras 37 son lectura de hojas, caché, vista de la planilla o análisis por celda: quedan para la Sesión 13.

## Reglas y decisiones abiertas

### Reglas portadas (obligatorias, [OBS])
- **R-DIA-01** `combinaciones`: un paralelo por asignatura; asignaturas sin paralelos van a `sinParalelos` (y no cuentan); las demás se ordenan por número de paralelos y luego por clave (`<`); sus paralelos con `sort()` sin comparador (UTF-16). Búsqueda en profundidad con poda (`choques + nuevos <= tope`), hasta `limiteNodos` (2·10⁶) nodos; `cortado` si se pasa. Cuenta las hojas con `choques <= tope` y guarda las `mejores` (5): orden por choques y luego ventanas crudas (`ventana_cruda` de los bloques con su multiplicidad), estable, y quita la última si hay más de K. Sin ninguna libre: tope de 1 a 20; `minChoques` el tope que dio alguna (o `null`), `conMinimo`, `siempreChocan` (pares que chocan con cualquier combinación de paralelos) y `sinEstaSePuede` (las asignaturas sin las que sí hay una sin choques). Con menos de 2 asignaturas con paralelos: `sinChoque = total`, `mejores = []`, `minChoques = 0` (sin `cortado`). Asignaturas repetidas cuentan dos veces (cada una con sus paralelos); no avisa si no comparten carrera (eso lo dice la interfaz, R-DIA-01).
- **R-DIA-02** choques de malla (glosario): en un bloque, dos clases (no réplica) de asignaturas distintas del mismo semestre (`semestre_de`, texto no vacío) y con una carrera en común (sin «sin carrera»). Un par por bloque (clave `a|b` ordenada), `sinAlternativa` si una de las dos tiene un solo paralelo en el catálogo. `choques_de_malla_todos` agrupa por par con sus bloques (0…34), filtra por `carreras` y ordena: sin alternativa primero, semestre (número), `a`.
- **R-DIA-03** `conflictos_de_profesores`: por profesor (nombre comparable), bloques con dos o más paralelos distintos (`dobles`) y bloques fuera de su disponibilidad (`noDisp`, `puede_en_bloque(...) is False`). Sin ayudantías ni réplicas (los `profesores` de la entrada ya las excluyen). Orden: más dobles, más no disponibles, nombre.
- **R-DIA-04** `solicitudes_a3`: clases (no réplica) cuya celda Sala pide A3, por bloque.
- **R-DIA-05** `sugerencias_salas_propias`: ver HANDOFF §4.9; `piscisSinEspacio` cuenta las clases con salas propias libres pero sin capacidad.
- **R-DIA-06** `sugerencias_distribucion`: por bloque, hasta 50 vueltas voraces; `sobrecupo_total` cuenta clases y alumnos sobre la capacidad.
- **R-DIA-07** `fuera_de_planilla`/`tipo_fuera`: grupos por texto de la celda Curso de las excluidas; 5 tipos.
- **R-DIA-08** `por_que_reparto`/`diagnostico_reparto`: ver HANDOFF §4.9.
- Horas: `revisar_horas` revisa los paralelos del catálogo y los de CursosYProfes sin clases (si su asignatura está en el catálogo); 2 horas por bloque y tipo (un bloque en dos salas cuenta una vez; sin réplicas); solo los que no calzan, ordenados por `impar`, desajuste total y paralelo.
- **R-EXP-01** `tabla_horarios`, **R-EXP-02** `semana_como_tabla`, **R-EXP-03** `textos_resumen`: ver HANDOFF §4.11.

### Rarezas que se reproducen [OBS]
- Comparadores que desempatan con `a < b ? -1 : 1` aunque haya repetidos (`choquesDeMallaTodos`, por la misma `a` con distinta `b`; la semana, por un paralelo en dos salas del mismo bloque): dan 1 en los dos sentidos. V8 y Python solo preguntan `< 0`, así que es un empate estable y el resultado está definido; comprobado en Node con 125 y 176 choques de malla (más de 64: TimSort). Con `NaN` en el semestre no se usa `sorted` (`total=False`).
- `tablaHorarios`: con semestre «Infinity» en dos asignaturas, `Infinity - Infinity` es `NaN`, que es falso, y desempata la clave (el motor lo reproduce; escenario B de las pruebas).
- Choque de malla **no es** el choque de `metricas`/`resumen`: aquél cuenta alumnos de la fotografía con dos clases en el mismo bloque; éste es curricular (semestre y carrera de MALLAS), no mira alumnos. Puede haber choque de malla sin alumnos con choque (la simulación los manda a otro paralelo) y choque de alumnos sin choque de malla (asignaturas de distinto semestre). `chocan_entre` cuenta alumnos de la fotografía con dos o más de los paralelos de la lista (cualquier bloque).
- `paralelosSinHorario` (navegador) no es `pfParalelosSinHorario_` (ya en `cambios/nuevo.py`): uno recorre `cfg.paralelosCursos` filtrando por semestre y externos y devuelve ids con `sort()`; el otro, la columna D de CursosYProfes de una asignatura, y devuelve `{texto, numero}` por número. No se reutiliza.

### Decisiones [PROP, Sesión 12]
- `pfColorPorSeveridad_` → motor (`diagnosticos/comun.py › severidad`): los umbrales (½ y ⅕ de los inscritos) son una regla; devuelve `"alto"`, `"medio"`, `"bajo"` o `None` y `COLORES_SEVERIDAD` guarda los colores de referencia, que la interfaz puede usar.
- `pfAjustarMatriz_` → «no migrar (plataforma Sheets)»: solo la usa `pfQuitarMarcas` para devolver colores y notas a la hoja.
- `celdasCambiadas` y `marcasA3Cambiadas` → `cambios/guardado.py`: arman el paquete de «Guardar» (R-GUA-02…05), que la Sesión 13 lleva a la API. `solicitudesA3` (R-DIA-04) sí es un diagnóstico.
- Sin HTML en el motor: `texto_choque_malla` devuelve `{texto, resaltados}`; el texto es el del original sin etiquetas ni entidades.

### V-21: reservas como bloqueo de sala [CONF Ignacio 2026-12-10]
- Modo `"antiguo"` (por defecto, paridad): `tipo_fuera` igual que el original.
- Modo `"v21"`: un texto que empieza por «RESERV» (sin distinguir mayúsculas, como el original) es «Bloqueos de sala», no un grupo de excluidas; `bloqueos_de_sala` lista cada celda (bloque, sala, texto). La sala ya cuenta como ocupada en `salas_libres` (la celda Curso no está vacía) [OBS].
- Preguntas abiertas: ver abajo.

### V-07: dos clases a la vez es duro [CONF Ignacio 2026-12-10]
- Modo `"antiguo"` (paridad): como el original, todo informativo.
- Modo `"v07"`: los mismos datos en el mismo orden con `codigo`/`tipo` de `recursos.conflictos_con_codigo` y `movimientos/detalle.py` (`ocupado` → duro, `no_disponible` → blando). La pregunta de HANDOFF §4.6 (¿un choque que ya viene en los datos importados se informa en R-DIA-03?) sigue abierta: el modo no la decide.

### Preguntas para Ignacio o el equipo
1. (Ignacio, V-21) ¿Solo «RESERVADO …» bloquea la sala, o también «RESERVA …» y «PEDIDA»? Hoy el modo `"v21"` toma todo lo que empieza por «RESERV» (como el grupo antiguo) y deja «PEDIDA» como excluida.
2. (Ignacio, V-21) ¿El bloqueo aparece en la ocupación de salas exportada y se puede borrar en lote como las excluidas? Hoy no se exporta ni se borra en lote en el modo `"v21"`.
3. (Ignacio, HANDOFF §4.6, sigue abierta) Un choque de profesor que ya viene en los datos importados, ¿se informa en R-DIA-03?

## Criterios de aceptación
- Dado el catálogo del escenario B, cuando se piden las combinaciones de AAA1001+BBB2002 y AAA1001+BBB2002+CCC3003, entonces el resultado es igual a G-12 con `==` y con el orden de las claves.
- Dada una grilla inventada con dos asignaturas del semestre 1 de ICI en el mismo bloque, cuando se piden los choques de malla, entonces aparecen con sus bloques y el mismo orden que `PF_App.html`; con un filtro de carrera que no las incluye, no aparecen.
- Dado un profesor con dos clases a la vez, cuando se piden los conflictos en modo `"v07"`, entonces el bloque sale con `tipo: "duro"`; en modo antiguo, sin tipo y como el original.
- Caso límite: combinaciones con asignaturas repetidas, inexistentes o una sola; grillas con réplicas, A3 dobles, laboratorios divididos y celdas fuera de la planilla.

## Verificación de punta a punta
Con `fixtures/escenario-b/` y grillas inventadas (`tests/apoyo_movimientos.py`), cada función se compara con el original en Node (`cargar-legacy.js` y `cargar-cliente.js`) con las mismas entradas: igualdad exacta y orden de claves. Ver «Entrega».

## Entrega
2026-12-11, rama `sesion-12-diagnosticos` (desde `main` con las Sesiones 11 y su revisión fusionadas). **Partes A, B y C completas: no hace falta una 12b.**

- Código: `backend/motor/diagnosticos/` (8 módulos, de 105 a 237 líneas), `backend/motor/exportar/` (2 módulos, 62 y 345 líneas), `backend/motor/cambios/guardado.py`, `catalogo.numero_columna`. 57 filas del INVENTARIO con paridad (34 del motor, 22 ayudantes del navegador que pasan de interfaz al motor y `pfColorPorSeveridad_`); `pfAjustarMatriz_` a «no migrar».
- Pruebas (Python 3.13.14, Node 26.13.0, Windows):
  - `test_diagnosticos_pf.py` (8): G-12 `combinaciones` con `==` y con el orden de las claves desde el catálogo de Python, los asertos de runTestsPF (severidad, reparto, `cambiosDesdeFoto`, frases, combinaciones, horas y MALLAS) y los impares al final de `revisar_horas` contra Node.
  - `test_diagnosticos_vivo.py` (11): 6 grillas inventadas (`tests/apoyo_diagnosticos.py`: semestres con uno «Electivo», carreras, MALLAS, CursosYProfes con paralelos sin clases, A3 con dos por bloque, reservas, «PEDIDA», optativo `OII`, servicio `-XX`, paralelo fuera de CursosYProfes, PISCIS sin capacidad, IBC/SIB/GENESIS, réplicas en 2 de las 6, sobrecupo, profesores «A, B», laboratorios en dos salas del mismo bloque) y el escenario B: todos los diagnósticos de las partes A y B, réplicas 1/3/20, combinaciones con repetidas, inexistentes, una sola y `limiteNodos` 40, el reparto con y sin `bloquesFoto`, `marcasA3Cambiadas` y `celdasCambiadas` sobre una grilla editada; 3 filtros de carreras; la grilla grande (176 choques de malla).
  - `test_diagnosticos_modos.py` (19): `"v07"` y `"v21"` dan lo mismo que el modo antiguo más lo que agregan, en el mismo orden; una reserva no aparece en `salas_libres`.
  - `test_exportar.py` (11): runTestsPF de ResumenHorarios, `pfNumeroColumna_`, `pfColumnasResumen_`/`pfTextosResumen_` en 4 grillas, y la tabla, «una sola tabla» y la semana con 8 selecciones (asignaturas, profesores con y sin correo en el directorio, salas, A3, combinación, clase que se mueve, paralelo asignado, fuentes y campos) en 4 grillas y el escenario B.
- 16 mutaciones a mano en órdenes, cortes, umbrales y textos: 15 detectadas; la viva (orden de los impares en `revisar_horas`) llevó a una prueba nueva y ahora también se detecta.
- Rendimiento (D2/V-13, sin optimizar), Python / Node: escenario B, todo en 1 ms o menos. Grilla inventada grande (18 salas, 60 asignaturas, 129 paralelos, 900 alumnos): `choques_de_malla_todos` 8 / 1 ms; `conflictos_de_profesores` 1 / 0 ms; `por_que_reparto` + `diagnostico_reparto` de todas las asignaturas 54 / 14 ms.
- Sin cambios: ningún esperado ni prueba de las Sesiones 3-11; `legacy/`; `tools/paridad/esperados/`.

