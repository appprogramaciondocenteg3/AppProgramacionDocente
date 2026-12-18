# SPEC — escenario-ventanas: las ventanas corregidas (V-23) en la API

## Encargo
- Funcionalidad y responsable: que la app cuente las ventanas como confirmó Ignacio (V-23). Samuel, con Claude Code.
- Sesión: **13g · Ventanas corregidas en la API** (`docs/sesiones/13g.md`). Tipo: API (`backend/app/escenarios/`). No toca `backend/motor/` ni `frontend/`.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación mira las ventanas por alumno para decidir dónde mover una clase. Hasta ahora, dos clases en el mismo bloque sumaban 7 ventanas además del choque: un alumno con un choque parecía tener un horario lleno de huecos, y sacar la clase del choque «ahorraba» 7 ventanas que no existían.
- Estado: acordada (la regla es [CONF Ignacio 2026-12-14], V-23; lo que decide este SPEC va marcado [PROP]).
- Fecha y resultado de la revisión: 2026-12-18, revisión independiente en otro chat: sin hallazgos que frenen; se agrega una prueba (ver «Revisión»).

## Comportamiento actual y cambio solicitado

**Motor (Sesión RC3, specs/ventanas-corregidas):** el modo `"v23"` ya existe y viaja en `config["modoVentanas"]` (ausente = antiguo). En v23 un traslape suma 0 ventanas (sigue siendo choque) y la ventana ideal tiene que ser un número de al menos 1 (`VentanaIdealInvalida`).

**Antes de esta sesión [OBS]:** la API calculaba todo en el modo antiguo. Además, la configuración del escenario no era lo único que fijaba el modo: `Escenario.trabajo` (`modelo.py`) armaba el `estado` con `estado_desde_fotografia` sin `modo_ventanas=`, y `diagnosticos.py` llamaba dos veces a `motor.combinaciones` sin él. Con `"modoVentanas": "v23"` en la configuración, el resumen salía en el modo antiguo y los movimientos (que leen el modo de la configuración) estimaban en v23 sobre ese estado: cifras mezcladas sin error.

**Cambia:**
1. Los escenarios nuevos (`servicio.crear`) llevan `"modoVentanas": "v23"` en su configuración, junto a `modoNormalizacion`.
2. `modelo.py` y `diagnosticos.py` pasan `modo_ventanas=modo_ventanas_de_config(config)`.
3. `VentanaIdealInvalida` responde 422 `ventana_ideal_invalida`, con `codigo` y `mensaje` (`rutas.py`).
4. El detector de la RC3 (`tests/test_ventanas_v23.py`) recorre también `backend/app/`.
5. De paso (pendiente de la 13e2): `GET …/agregar/estimacion` lee el paralelo como `agregar/simular`.

**Fuera de esta entrega:** `frontend/` (las cifras llegan por los mismos campos); `backend/motor/` (la RC3 no dejó ajustes anotados); la FO (15; specs/ventanas-corregidas, pregunta 2).

## Datos e interfaces

Ningún campo nuevo ni renombrado. Cambian los valores que dependen de las ventanas cuando el escenario está en v23:

| Dónde | Campo |
|---|---|
| `GET …/{id}`, `…/fotografia`, `PATCH …/configuracion`, `POST …/prediccion`, `…/cambios`, `…/deshacer` | `fotografia.resumen.ventanasPorAlumno` |
| `POST …/analisis` | `resumenFoto`, `distribucionVentanas`, `sugerencias[].deltaVentanaCruda…` |
| `POST …/sugerencias` | `deltaVentanaCruda`, `deltaVentanaCrudaSinReubicar`, `peorEmpeoramientoVentana` |
| `POST …/simular`, `…/agregar/simular` | `antes`/`despues.ventanasPorAlumno`, `deltaVentanas` |
| `GET …/diagnosticos/combinaciones` | `mejores[].ventanas` |
| `GET …/diagnosticos/reparto` | `filas[].ventanas` |
| `GET …/{id}` | `configuracion.modoVentanas`: `"v23"` en un escenario nuevo; ausente en uno anterior |

### Errores nuevos

| Estado | `codigo` | Cuándo |
|---|---|---|
| 422 | `ventana_ideal_invalida` | El escenario está en v23 y su `ventanaIdeal` no es un número de al menos 1. Hoy ninguna ruta la deja cambiar (la importación no la lee y `PATCH …/configuracion` solo acepta `usarBusquedaLocal`): solo llega así si el archivo guardado la trae mal. Responde igual cualquier ruta que la lea (un `exception_handler` en `rutas.py`) |
| 422 | `paralelo_invalido` | `GET …/agregar/estimacion` con un texto que no se lee como paralelo («hola», vacío) o mal escrito (`FIN100-1401` con `FIN100-14` como sigla con guion, en v09). Mensajes de `validar_agregar` |

### Módulos
`backend/app/escenarios/`: `servicio.py` (el modo en `crear`), `modelo.py` (el estado), `diagnosticos.py` (combinaciones; la función de la API pasa a llamarse `combinaciones_de`, para que el detector no la confunda con la del motor), `rutas.py` (el 422), `rutas_consultas.py` (el nombre nuevo) y `agregar.py` (la estimación). Pruebas: `tests/test_escenario_ventanas.py` (nuevo), `tests/test_consultas_mover.py` (R = 3 y la estimación), `tests/test_ventanas_v23.py` (el detector) y `tests/apoyo_escenario.py` (`sin_modo_ventanas`, `b_antiguo`).

## Funciones antiguas que cubre

Ninguna fila nueva de `docs/INVENTARIO.md`: es una regla confirmada (V-23) que la RC3 dejó en el motor y esta sesión enciende en la API.

## Reglas y decisiones abiertas

### Obligatorias
- **V-23** [CONF Ignacio 2026-12-14]: dos clases en el mismo bloque son un choque y no una ventana; la ventana ideal vale al menos 1.
- El modo antiguo sigue por defecto en el motor; ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia (ARQUITECTURA A10).
- La API solo traduce: el cálculo es del motor.

### Cómo no se mezclan los modos [PROP]
El modo sale **solo** de la configuración del escenario. Quien tiene la configuración lo lee con `modo_ventanas_de_config`; los tres llamados de la API que lo recibían por parámetro ahora lo pasan. Para que no vuelva a pasar, el detector de la RC3 (`test_llamados_del_motor_con_modo_ventanas`) recorre ahora `backend/motor/` y `backend/app/`: un llamado a una función de `CON_MODO_VENTANAS` sin `modo_ventanas=` en la API falla la prueba. Sin los cambios de esta sesión, el detector marca los tres (`modelo.py` l. 126 y `diagnosticos.py` l. 26 y 100). Se descartó un control en tiempo de ejecución (que el `estado` recuerde su modo): habría que cambiar el motor, que está fuera de alcance, y el detector cubre lo mismo antes de fusionar.

Lo demás (fotografía, cambios, movimientos, reparto, huellas) ya lo lee de la configuración, como dejó la RC3; las pruebas lo comprueban por HTTP (criterios 2 a 5).

### Los escenarios que ya existen [PROP]
**Se dejan en el modo antiguo.** Su configuración no tiene `modoVentanas` y la API no se la agrega: se abren sin error y muestran las cifras de siempre, coherentes entre sí (todos los caminos leen la misma configuración). Para verlos en v23 se importa la planilla de nuevo.

Por qué no pasarlos al modo nuevo: cambiar el modo cambia las dos huellas (specs/ventanas-corregidas), así que la vigencia pediría regenerar y todas las consultas responderían 409 hasta hacerlo, aunque la fotografía sale igual en los dos modos. Además, deshacer una regeneración anterior volvería a una fotografía con la huella del modo antiguo y pediría regenerar otra vez. Los escenarios guardados hasta hoy son de prueba, con datos inventados (la planilla real espera la 13d), así que el costo de reimportar es bajo. Si un archivo cambia de modo a mano, la vigencia lo nota y las consultas responden 409: no se muestran cifras mezcladas (criterio 7).

### La estimación de agregar lee el paralelo [PROP]
Antes, `GET …/agregar/estimacion?paralelo=CCC3003-1` respondía 200 con `existente: false` y `bloques: null`, igual que un paralelo sin clases. Ahora el texto se lee con la normalización del escenario, como en `agregar/simular` (`norm.paralelo`): `CCC3003-1` y ` CCC3003-01 ` responden lo mismo que `CCC3003-01` (con `paralelo: "CCC3003-01"`); un texto que no se lee como paralelo o mal escrito es un 422 `paralelo_invalido`. Un paralelo bien escrito que no está en la grilla (`ZZZ9999-1`) sigue respondiendo 200 con `existente: false` y `bloques: null`, como un candidato sin horario (specs/consultas-mover). Los casos que ya funcionaban (el id exacto, un excluido, sin fotografía) responden igual: sus pruebas no cambian.

### Cuánto cambian las cifras
Con bloques válidos, cruda v23 = cruda antigua − 7 × choques (specs/ventanas-corregidas). La fotografía es la misma en los dos modos (comprobado en B y en `fixtures/importacion-a`).

| Escenario | R | Con carga | Choques (alumnos simulados) | Crudas antigua → v23 | Penalizadas antigua → v23 | `ventanasPorAlumno` antigua → v23 |
|---|---|---|---|---|---|---|
| B (`fixtures/escenario-b`) | 1 | 9 | 1 | 11 → 4 | — | 11/9 ≈ 1,22 → 4/9 ≈ 0,44 |
| `fixtures/importacion-a` | 20 | 60 | 20 | 280 → 140 | 880 → 140 | 14/3 ≈ 4,67 → 7/3 ≈ 2,33 |

En `importacion-a` el único campo del resumen que cambia es `ventanasPorAlumno`: los choques, los alumnos con choque y el desbalance no dependen de las ventanas. El alumno con el choque (CCC3003-01 y EEE5005-01 en Ma 3-4) pasa de 10 ventanas crudas a 3, y su penalizada de 4 + 6² = 40 a 3.

### Preguntas
Ninguna nueva. Siguen abiertas las de specs/ventanas-corregidas (1: la ventana ideal decimal, hoy aceptada [PROP]; 2: la FO en v23, para la 15).

## Criterios de aceptación

Escenario B (un choque: el alumno 2 lleva AAA1001-02 y CCC3003-01 en Lu 3-4). Todas en `tests/test_escenario_ventanas.py` salvo donde se dice.

1. Dado un escenario recién importado, cuando se lee, entonces su configuración trae `"modoVentanas": "v23"`.
2. **Resumen.** Dado B nuevo con su predicción, cuando se lee el escenario, entonces `choques` = 1, `alumnosConChoque` = 1 y `ventanasPorAlumno` = 4/9 (no las 11/9 de G-06); el estado tiene 4 crudas.
3. **Detalle.** Dado lo mismo, cuando se pide `/analisis` de CCC3003-01 en Lu 3-4, entonces `resumenFoto` es el resumen del punto 2, y mover a Ma 5-6 da `deltaChoques` −1 y `deltaVentanaCruda` 0 (en el antiguo, −7). Igual en `/sugerencias`.
4. **Diagnósticos.** Las combinaciones de AAA1001, BBB2002 y CCC3003 (ninguna sin choque) dan `ventanas` 0 en sus mejores, no 7 (bloques 0, 0, 1 y 28: solo el traslape). El reparto de AAA1001 da 5/7 y 4/7 ventanas (en el antiguo, 19/7 y 32/7: 7 de más por cada uno de los 2 y 4 alumnos que chocarían).
5. **Movimiento.** Mover CCC3003-01 a Ma 5-6: `/simular` da `despues` con 0 choques, 4/9 y `deltaVentanas` 0; aplicarlo con `/cambios` da el mismo resumen, y otra aplicación que lee el archivo, también. Moverla a Lu 1-2 suma 2 choques y 0 ventanas por los dos caminos (sugerencias y simulación; en el antiguo, +14). Agregar una ayudantía de CCC3003-01 en Lu 1-2 (`agregar/simular`): 4 choques, 2 alumnos con choque más y 0 ventanas de más (no 21).
6. **Escenario anterior.** Dado B guardado sin `modoVentanas`, cuando se abre, entonces responde 200 con 11/9 (G-06), la vigencia está al día y mover funciona con cifras del modo antiguo coherentes entre `/simular` y `/cambios`.
7. Dado B en v23 cuyo archivo pierde `modoVentanas`, cuando se pide la vigencia, entonces no está al día y `/simular` responde 409 `fotografia_desactualizada`; tras regenerar la fotografía, vuelve a estar al día.
8. Dado B en v23 con `ventanaIdeal` 0, −1, `null`, `""` o `"4"` en el archivo, cuando se lee el escenario, la fotografía o las combinaciones, entonces 422 `ventana_ideal_invalida`. En el modo antiguo, 0 no es error (se reemplaza por 4); 2,5 se acepta.
9. **Ningún llamado sin modo** (`tests/test_ventanas_v23.py`): el detector recorre `backend/motor/` y `backend/app/` y no encuentra ninguno.
10. **Pendientes de la 13e2** (`tests/test_consultas_mover.py`). Con R = 3: `alumnosConChoqueAhora` = 3 alumnos simulados (= resumen × 3), `comunes[].alumnos` = 4, 6 y 2 contados en la fotografía, `cambianDeParalelo` = 8/3 (8 alumnos simulados cambian, que es el `reubicados` del Cambio), `deltaChoques` = −1 y `agregar/estimacion` = `estimar_agregar(…, 1) / 3` (Lu 1-2: 2). La estimación con `CCC3003-1` da lo mismo que con `CCC3003-01`; «hola» y el texto vacío, 422 `paralelo_invalido`.

Las pruebas que comparan con esperados del modo antiguo (G-06, G-07, G-09 a G-12 en `test_escenario.py`, `test_consultas.py` y `test_consultas_diagnosticos.py`) usan B guardado sin `modoVentanas` (`b_antiguo`): comparan con los mismos esperados, sin tocarlos. Dos pruebas con cifras escritas a mano pasan a v23 con el cálculo anotado (`test_consultas_confirmados.py`, 16/9 → 9/9; `test_escenario_persistencia.py`, 12/9 → 5/9 y 11/9 → 4/9).

## Verificación de punta a punta
Con el servidor y la interfaz levantados, importar `fixtures/importacion-a/planilla.xlsx` y generar la predicción: el panel muestra 2,33 ventanas por alumno (antes 4,67) y el mismo alumno con choque. Abrir un escenario importado antes de esta sesión: se abre sin error con las cifras de antes.

## Revisión
Revisión independiente (2026-12-18), en otro chat, desde la rama de la sesión (`9109f40`). Miró solo el cambio (`git diff origin/main...`), el motor que llama la API y el criterio de cierre de la ficha. No hay función antigua nueva: V-23 cambia el comportamiento antiguo, y las pruebas con esperados G-xx siguen comparando en el modo antiguo.

- **El modo sale solo de la configuración.** Los tres llamados que lo recibían por parámetro (`modelo.py` y las dos combinaciones de `diagnosticos.py`) lo leen con `modo_ventanas_de_config(e.config_motor)`. Lo demás que usa la API ya lo leía: `trabajo_inicial` y la simulación (`motor/cambios`), los movimientos (`motor/movimientos`, que además rehacen la preparación si cambia el modo), el reparto y la asignación de la fotografía. El cambio de nombre a `combinaciones_de` hace falta: el detector reconoce el llamado por su nombre, y `diagnosticos.combinaciones(e, …)` en `rutas_consultas.py` habría sido marcado.
- **Las pruebas nuevas prueban el cambio.** Con la API de `main` (`backend/app/` de `main` y las pruebas de la rama) fallan 25 de `test_escenario_ventanas.py`, `test_consultas_mover.py` y `test_ventanas_v23.py`, entre ellas el detector en `app/`. El SPEC dice 9; la diferencia son las de la estimación y las que usan `b_antiguo`, que en `main` no tiene clave que borrar. No cambia la conclusión.
- **Las cifras de `fixtures/importacion-a`**, medidas de nuevo fuera del repositorio con la planilla importada y la predicción por defecto: 7/3 ≈ 2,33 en v23 y, tras quitar `modoVentanas` y regenerar, 14/3 ≈ 4,67; 1 choque y 1 alumno con choque en los dos. Del resumen solo cambia `ventanasPorAlumno`, como dice la tabla.
- **`VentanaIdealInvalida`** hereda de `ValueError`, pero los dos `except ValueError` de la API no la alcanzan: en `ediciones._disponibilidad` el trabajo (y su `estado`) ya se armó en `_editar`, y en `servicio.predecir` solo envuelven los parámetros y `generar_prediccion`, que no cuenta ventanas. Las pruebas de la sesión solo leían; se agrega `test_revision_ventana_ideal_invalida_al_escribir_no_cambia_el_archivo`: `POST …/prediccion`, `POST …/fotografia`, `PATCH …/configuracion` y `POST …/simular` responden 422 `ventana_ideal_invalida` y el archivo guardado no cambia.
- **Los escenarios anteriores [PROP]:** de acuerdo con dejarlos en el modo antiguo. Importar siempre crea un escenario nuevo (`servicio.crear`), así que «reimportando quedan en v23» es cierto. `PATCH …/configuracion` solo acepta `usarBusquedaLocal`: no hay cómo cambiar el modo por la API.
- **Observaciones, sin corregir (no frenan):** R1. `_leer_paralelo` (`agregar.py`) repite la lectura del paralelo de `validar_agregar` (`motor/cambios/nuevo.py`) en vez de compartirla, y con «hola» su mensaje («hola no se puede leer como un paralelo.») no es el de `agregar/simular` («Falta el paralelo.»), aunque la tabla de errores diga «Mensajes de `validar_agregar`»; el código es el mismo. R2. El detector de `test_ventanas_v23.py` busca los llamados por su nombre: un import con alias o un `getattr` se le escapan, como no se le escapan al de `test_llamados_con_modo.py` (RC1b, H2). Viene de la RC3; hoy ningún archivo de `app/` lo hace. R3. Con la ventana ideal inválida, `GET …/vigencia` responde 200 (la huella no valida, a propósito desde la RC3); no muestra cifras.
- `pytest`: 1 902 pasan y 1 se salta (la copia real; 1 901 antes de la revisión). `tools/revisar_documentos.py`, sin nada por corregir. No se volvió a levantar la interfaz.

## Entrega
- `pytest` (backend): 1901 pasan, 1 se salta. Sin los cambios de la API, 9 pruebas nuevas fallan (resumen, combinaciones, movimiento, ventana ideal y el detector).
- `tools/paridad/esperados/` y las pruebas de paridad: sin cambios.
- Revisión independiente: pendiente.
