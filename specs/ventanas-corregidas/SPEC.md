# SPEC · Ventanas corregidas (V-23)

## Encargo
- Funcionalidad y responsable: cómo se cuentan las ventanas de un alumno cuando tiene dos o más clases en el mismo bloque, y qué valores acepta la «ventana ideal». Equipo con Claude Code.
- Sesión y tipo: **RC3 · Ventanas corregidas** (`docs/sesiones/RC3.md`). Regla confirmada (V-23).
- Usuario, situación concreta y decisión que necesita tomar: la coordinación compara horarios por choques y ventanas (las dos cifras se muestran, V-12). Hoy un alumno con dos clases a la vez suma 1 choque **y** 7 ventanas: la cifra de ventanas se infla con algo que ya es un choque, y con tres clases a la vez suma 14. Además, una ventana ideal vacía o en 0 multiplica por un millón la razón de ventanas de la FO.
- Estado: borrador del equipo. Lo marcado [PROP] es propuesta del equipo; las preguntas están al final.
- Fecha y resultado de la revisión: 2026-12-18, revisión independiente en otro chat: sin errores y sin correcciones; tres observaciones, ninguna frena (ver «Revisión»).

## Comportamiento actual y cambio solicitado

**Antes [OBS]** (HANDOFF R-MET-01, R-MET-02, B-06; specs/metricas, preguntas 1 y 2):
- Con los bloques del día ordenados y con repeticiones, cada par consecutivo suma `b2 − b1 − 1`; si da negativo (traslape: dos clases en el mismo bloque), suma **7**. `[0, 0]` → 7 ventanas crudas y 1 choque; `[0, 0, 0]` → 14 y 2 choques.
- Una ventana ideal que no es un número positivo se reemplaza por 4 en las ventanas del alumno; la FO la usa tal cual (con `""` el divisor queda en 1e-6).

**Cambia** [CONF Ignacio 2026-12-14] (V-23):
1. Las clases en el mismo bloque cuentan como **choque, no como ventana**: el traslape suma 0. Los choques no cambian (R-MET-03).
2. La ventana ideal tiene que ser **al menos 1**: un valor vacío, 0 o negativo no se acepta.

**Se conserva** (ARQUITECTURA A10): el modo antiguo sigue por defecto en todo el motor. G-02 y G-08 no cambian (`tests/test_metricas.py`, `tests/test_metricas_fo.py`, y otra vez en `tests/test_ventanas_v23.py`); ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia. El almuerzo (+1 si hay clases en la mañana y en la tarde) no es parte de V-23 y sigue igual en los dos modos.

**Fuera de esta entrega:** encender el modo en la API (`backend/app/`) y en la interfaz; la evaluación de la FO (componente E, Sesión 15, V-12).

## Datos e interfaces

### El modo [PROP]
Como el de la normalización (RC1b), el modo viaja en la configuración:

| Clave | Valores | Por defecto |
|---|---|---|
| `config["modoVentanas"]` | `"antiguo"` o `"v23"` | ausente o `None` = `"antiguo"`; **no** está en `config_por_defecto()`, así la configuración y sus huellas son las del original |

Módulo nuevo `backend/motor/metricas/modo.py` (se importa desde `motor.metricas`):

| Nombre | Qué hace |
|---|---|
| `VENTANAS_ANTIGUO`, `VENTANAS_V23`, `MODOS_VENTANAS`, `CLAVE_MODO_VENTANAS` | Los valores y la clave |
| `modo_ventanas_de_config(config)` | Lee el modo. En `"v23"` valida además `config["ventanaIdeal"]`, así el error sale al empezar y no a mitad de un cálculo. Un modo desconocido (`"V23"`, `"v09"`): `ValueError` |
| `validar_ventana_ideal(v)` | `v` si es un número finito de al menos 1; si no, `VentanaIdealInvalida` (subclase de `ValueError`) |

### Funciones con `modo_ventanas=`
Solo por palabra clave y por defecto `"antiguo"`: `ventana_cruda`, `ventana`, `ventana_dia`, `ventana_de_conteos`, `umbral_ventana`, `metricas_alumno`, `estado_desde_fotografia` (las de `motor.metricas`), `fotografia.busqueda_local` y `diagnosticos.combinaciones`. `penalizar_ventana` y `choques` no cambian.

En `"v23"`:
- el traslape suma 0 (en `ventana_cruda` y en `ventana_dia`, que siguen dando lo mismo entre sí);
- `umbral_ventana` devuelve la ventana ideal validada, sin reemplazarla por 4;
- `ventana` y `estado_desde_fotografia` validan la ventana ideal al empezar, aunque no haya clases.

### Cómo llega el modo a cada parte (lo que la ficha deja al SPEC) [PROP]
Quien tiene la configuración lee el modo con `modo_ventanas_de_config`; quien no, lo recibe como `modo_ventanas=`.

| Parte | Cómo recibe el modo |
|---|---|
| Mejora local de la fotografía (`fotografia.asignar_alumno` → `busqueda_local`) | De `config`, la misma configuración con que se arma la fotografía. Ver «La mejora local» abajo: decide lo mismo en los dos modos |
| Estado (`estado_desde_fotografia`) en `cambios.simulacion` y `cambios.pendientes` | De `config` |
| **Resumen** (`resumen.armar_resumen`) | No recibe el modo: usa el `estado` que le pasan (ventanas por alumno = Σ crudas / con carga). Si el estado viene en v23, el resumen está en v23 |
| **FO** (`metricas.razones`) | De su `config`. En v23 valida la ventana ideal (`VentanaIdealInvalida`), así el divisor nunca queda en 1e-6. El `estado` debe venir en el mismo modo (sus penalizadas) |
| Movimientos (`preparar_movimiento`, `metricas_tras_mover`, `aplicar_movimiento`) | `preparar_movimiento` lo lee de `contexto["config"]` y, solo en v23, lo deja en `prep["modoVentanas"]`; `metricas_tras_mover` lo lee de ahí. En el modo antiguo `prep` es igual al del original. `aplicar_movimiento` no reutiliza un `prep` armado en otro modo |
| Diagnósticos: reparto (`por_que_reparto`) | De `contexto["config"]` |
| Diagnósticos: combinaciones (`combinaciones`) | `modo_ventanas=` (no recibe la configuración). `texto_choque_malla` pasa el antiguo de forma explícita: solo usa `sinChoque` y `total`, que no dependen de las ventanas |
| Vigencia (`huella_estado`, `huella_config_foto`) | En v23 las dos huellas suman `"v23"`, porque el estado (y la configuración de la fotografía) cambian con el modo: cambiar de modo pide recalcular. En el modo antiguo son las del original. No validan (una huella no lanza) |

`tests/test_ventanas_v23.py` exige, recorriendo el código del motor, que **todo** llamado a una función con `modo_ventanas=` lo pase (`CON_MODO_VENTANAS`, como `tests/test_llamados_con_modo.py` de la RC1b) y que la lista esté completa.

### La mejora local decide igual en los dos modos [PROP, comprobado]
La mejora local (R-FOT-03) solo prueba paralelos cuyos bloques están todos libres y acepta si baja **estrictamente** la ventana penalizada. Los traslapes del alumno no cambian con ningún cambio que pruebe:
- un candidato nunca cae en un bloque ocupado, y `bloquesPorParalelo` va sin repetidos (R-CAT), así que no agrega traslapes;
- el paralelo que deja no puede estar en un traslape: si lo estuviera, cambiarlo por uno libre bajaría los choques, y el backtracking ya eligió la asignación con menos choques (`pfBacktrack_`, sin límite de nodos).

Con los mismos traslapes, la cruda antigua es la de v23 más 7 por traslape en cada día, y la penalización es estrictamente creciente: «baja estrictamente» da lo mismo en los dos modos. Por eso la fotografía es la misma (la prueba lo comprueba con el escenario B: en v23 sale G-04). Igual se le pasa el modo, para que el cálculo sea coherente si cambia R-CAT o el backtracking.

En general, con bloques válidos (0–34): **cruda v23 = cruda antigua − 7 × choques** (cada clase de más en un bloque es un choque y un par negativo). La penalizada no se puede deducir así.

## Funciones antiguas que cubre
No porta nada nuevo. Cambia, como modo aparte, las filas `pfVentana_`, `pfVentanaCruda_`, `pfVentanaDia_`, `pfVentanaDeConteos_`, `pfUmbralVentana_` y `pfRazones_` de `docs/INVENTARIO.md` (su paridad sigue en el modo antiguo).

## Reglas y decisiones abiertas

### R-MET-01 en v23 [CONF Ignacio 2026-12-14]
Obligatoria. Unidad: ventanas (bloques libres entre clases). Población: un alumno simulado. Cada par consecutivo de bloques del día suma `b2 − b1 − 1` si es ≥ 0 y **0** si es negativo; el almuerzo y la regla de «menos de 2 clases» no cambian.

### R-MET-02 en v23 [CONF Ignacio 2026-12-14]
Obligatoria. La ventana ideal tiene que ser al menos 1. El motor lanza `VentanaIdealInvalida` (un `ValueError`); lo que vea el usuario lo decide la API (por ejemplo, un 422 al guardar la configuración) [PROP]. Detalles [PROP] de esta sesión:
- Se acepta un número de Python (`int` o `float`) finito y ≥ 1, **decimales incluidos** (2,5). La regla solo dice «al menos 1» (pregunta 1).
- No se aceptan: `None`, `""`, 0, negativos, 0,5, `NaN`, ±∞, un texto (`"4"`) ni un `bool`. El texto se rechaza en el motor; si la API recibe la configuración como texto, la convierte antes.

### Casos calculados a mano (V = 4 salvo que se diga)
| Bloques del alumno | Cruda antigua | Cruda v23 | Penalizada antigua | Penalizada v23 | Choques |
|---|---|---|---|---|---|
| `[0, 0]` (G-02) | 7 | **0** | 4 + 3² = 13 | 0 | 1 |
| `[0, 0, 0]` | 7 + 7 = 14 | **0** | 4 + 10² = 104 | 0 | 2 |
| `[0, 0, 2]` | 7 + 1 = 8 | **1** | 4 + 4² = 20 | 1 | 1 |
| `[3, 3, 4]` | 7 + 0 + almuerzo 1 = 8 | **1** (almuerzo) | 20 | 1 | 1 |
| `[4, 4]` | 7 | **0** (sin almuerzo: solo tarde) | 13 | 0 | 1 |
| `[0, 0, 7, 9]` | lunes 7 + martes 1 = 8 | **1** | 20 | 1 | 1 |
| `[0, 2, 4]` (G-02) | 3 | 3 | 3 | 3 | 0 |
| `[0, 6]` (G-02) | 6 | 6 | 8 | 8 | 0 |
| `[0, 3]`, V = 1 | 2 | 2 | 1 + 1² = 2 | 2 | 0 |
| `[0, 6]`, V = 1 | 6 | 6 | 1 + 5² = 26 | 26 | 0 |
| `[0, 6]`, V = 2,5 | 6 | 6 | 2,5 + 3,5² = 14,75 | 14,75 | 0 |

**Estado y FO.** Bloques `AAA1001-01: [0]`, `BBB2002-01: [0]`, `CCC3003-01: [2]`; alumnos `[AAA, BBB]` (bloques `[0, 0]`), `[AAA, CCC]` (`[0, 2]`), `[AAA, BBB, CCC]` (`[0, 0, 2]`) y dos sin carga.
- v23: crudas 0, 1, 1 → `totVentanaCruda` 2; penalizadas iguales → `totVentana` 2; choques 1, 0, 1 → 2; con carga 3; histograma de crudas `{0: 1, 1: 2}`. `razónVentana` = 2 / (3 × 4) = 1/6.
- Antiguo: crudas 7, 1, 8 → 16; penalizadas 13, 1, 20 → 34; choques 2; `razónVentana` = 34 / 12.
- `razones` con `ventanaIdeal` `""`, 0, −1 o `None` en v23: `VentanaIdealInvalida` (antiguo, con `""`: 3 / 1e-6, como en specs/metricas).

### Preguntas para Ignacio y el equipo
1. (Ignacio) ¿La ventana ideal puede ser decimal (2,5)? La regla dice «al menos 1»; el motor acepta decimales [PROP]. Si debe ser entera, es un cambio de una línea en `validar_ventana_ideal`. No frena a ninguna sesión.
2. (Ignacio y el equipo, con V-12 y la Sesión 15) En el modo antiguo, el 7 del traslape era la única forma en que la FO castigaba los choques: la FO es desbalance × ventanas y no mira los choques. En v23 la FO ya no ve los choques: un horario con más choques puede tener mejor FO. La app no muestra la FO (V-12), así que hoy no afecta a nada visible, pero sí a la evaluación de la FO (componente E) si entra al alcance. ¿Se agrega un término de choques a la FO, o se acepta? No frena a ninguna sesión; frena la decisión de la Sesión 15.

## Criterios de aceptación
- Dado un alumno con dos clases en el mismo bloque y nada más ese día, cuando se calculan sus ventanas en v23, entonces tiene 0 ventanas y 1 choque (antes, 7 y 1).
- Dado un alumno con tres clases en el mismo bloque, cuando se calculan en v23, entonces 0 ventanas y 2 choques (antes, 14 y 2).
- Dada una configuración en v23 con `ventanaIdeal` vacía, 0 o negativa, cuando se arma la fotografía, el estado o la FO, entonces el motor lanza `VentanaIdealInvalida` y no calcula nada.
- Dada la configuración por defecto (sin `modoVentanas`), entonces todo es como antes: G-02, G-04 a G-08 y el resto de la suite sin cambios.
- Dado el escenario B en v23, cuando se arma la fotografía, entonces es la misma de G-04; las ventanas crudas bajan 7 por cada choque y los choques no cambian.
- Dado un movimiento en v23, entonces el estado incremental es igual al recálculo completo en v23 (con y sin reubicación), y `metricas_tras_mover` da lo mismo que recalcular, en los 35 destinos.

## Verificación de punta a punta
No hay pantalla en esta sesión. `cd backend && pytest tests/test_ventanas_v23.py` corre los casos de arriba (70 pruebas). La comprobación en la app queda para la sesión que encienda el modo en la API: con el escenario B, ventanas por alumno del resumen en v23 = (Σ crudas − 7 × choques) / con carga.

## Entrega
- 2026-12-18, Sesión RC3: `pytest` completo, 1829 pasan y 1 se salta (la copia real, solo en local); las 1759 de antes no cambiaron. Sin cambios en `tools/paridad/esperados/`, `backend/app/` ni `frontend/`.

## Revisión
2026-12-18, revisión independiente en otro chat. Miró solo el cambio, `PF_Todo.gs` (`pfVentanaCruda_`, `pfVentanaDia_`, `pfVentanaDeConteos_`, `pfUmbralVentana_`) y el criterio de cierre de la ficha RC3. Sin correcciones.

Comprobado:

- **El modo antiguo no cambió.** Además de la suite (1829 pasan y 1 se salta, como en la entrega), fuera del repositorio se compararon `ventana_cruda`, `ventana`, `ventana_dia`, `ventana_de_conteos` y `umbral_ventana` de esta rama, sin `modo_ventanas=`, con las de `main`: 20 000 casos al azar (bloques de −2 a 36 con repeticiones; ventanas ideales 4, 1, 2,5, `""`, `None`, 0, −1, `"4"`, `True` e ∞), todos iguales. En el modo antiguo `prep` no lleva `modoVentanas` y las dos huellas son las de antes. Que `ventana_de_conteos` calcule ahora el umbral antes del ciclo no cambia nada: las dos funciones son puras.
- **En v23, dos clases en el mismo bloque son choque y no ventana.** `[0, 0]` da 0 ventanas y 1 choque (antiguo: 7); `[0, 0, 0]`, 0 y 2 (antiguo: 14); `[5, 5, 5, 5]`, 0 y 3 (antiguo: 21). `ventana_cruda`, la suma de `ventana_dia` y `ventana_de_conteos` dan lo mismo en todos los casos de la tabla del SPEC. El estado del caso «Estado y FO» sale como dice el SPEC (crudas 2, choques 2, histograma `{0: 1, 1: 2}`). Una ventana ideal `""`, 0, −1, `None`, 0,5, `"4"`, `True` o `NaN` lanza `VentanaIdealInvalida`, y un modo desconocido lanza `ValueError`.
- **Ningún archivo de `tools/paridad/esperados/` cambió**, ni de `tools/`, `legacy/`, `backend/app/` o `frontend/`. Todos los llamados del motor a las funciones con modo lo pasan (búsqueda en el código, aparte de la prueba `CON_MODO_VENTANAS`). `tools/revisar_documentos.py`, sin nada por corregir.

Observaciones, sin corrección:

- R1. La API sigue en el modo antiguo: `app/escenarios/modelo.py` (`estado_desde_fotografia`) y `app/escenarios/diagnosticos.py` (las dos llamadas a `motor.combinaciones`) no pasan el modo. Está fuera de esta entrega y la ficha lo deja anotado para la 13e2 y la 13f.
- R2. En v23 `razones` pasa la ventana ideal a `float`: con `ventanaIdeal` 4 el valor es el mismo, pero sale como `4.0` si alguna vez se serializa. La app no muestra la FO (V-12); conviene recordarlo si la Sesión 15 la expone.
- R3. La pregunta 2 (en v23 la FO no castiga los choques) es real y la revisión la comparte: sin el 7, nada en la FO mira los choques. No frena esta sesión.

