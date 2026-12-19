# SPEC — interfaz-diagnosticos-semana: diagnósticos en la semana y en el detalle

## Encargo
- Funcionalidad y responsable: lo que la 16f dejó en la página del horario (modo Combinación, A3 repetida, choques de malla de la clase, «Génesis libres» y «Alumnos con clase») y tres arreglos que dejó la revisión de planificación de la 16c4. Sofía, con Claude Code.
- Sesión: **16f2 · Diagnósticos en la semana y en el detalle** (`docs/sesiones/16f2.md`). Tipo: interfaz (`frontend/`).
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación revisa en Diagnósticos si un grupo de asignaturas se puede tomar junto y quiere ver la mejor combinación en la semana; al mirar una clase, quiere saber si choca con otra del mismo semestre y cuántos alumnos llevan las dos; al buscar un bloque para mover o agregar, quiere ver dónde quedan salas Génesis libres y cuántos alumnos de las asignaturas marcadas ya tienen clase ahí.
- Estado: acordada (2026-12-18). Lo marcado [PROP] es propuesta de esta sesión; [OBS], comportamiento observado en la app antigua.
- Fecha y resultado de la revisión: 2026-12-18, Sofía en otro chat. Tres correcciones (H1 a H3) y dos observaciones (abajo, «Revisión»).

## Comportamiento actual y cambio solicitado
- [OBS] `PF_App.html`: `verCombinacion` y `quitarCombinacion` (modo Combinación: solo esos paralelos y los del profesor marcado; la barra dice «Combinación k: n paralelos · c choques · v ventanas» y «Ver todos los paralelos»; marcar o desmarcar una asignatura lo quita), `pintarGrilla` («⚠ A3 pedida n veces» con más de una clase que pide A3 en el bloque; «Génesis libres» y «Alumnos con clase», dos casillas en la barra de la semana normal; nada de esto en los modos Mover y Asignar), `alumnosConClase` («👥 n de N con clase (p%)», con el fondo del bloque más oscuro cuanto más alto el porcentaje; solo con asignaturas marcadas) y `pintarDetalleClase` («En <bloque>: <textoChoqueMalla>», con «⚠» si no hay alternativa).
- **Cambia:** solo `frontend/`. Sin cálculo en el navegador (A12): las cifras salen de `GET …/diagnosticos`, `…/diagnosticos/combinaciones`, `…/diagnosticos/malla`, `…/genesis-libres` y `…/alumnos-con-clase`.
- **Fuera:** `backend/`, los modos Mover y Asignar (16d2, 16e2), editar desde Diagnósticos (16f3). El V4 no dibuja el modo Combinación ni estos controles: se diseñan con su lenguaje (barra de la semana, etiquetas en el bloque y secciones del detalle) [PROP].

## Datos e interfaces

### Unidades
| Dato | De dónde | Unidad |
|---|---|---|
| `total`, `porBloque[].alumnos` | `GET …/alumnos-con-clase` | **Alumnos simulados: se dividen por `replicas`**, una vez, en `conClaseEnAlumnos` (`horario/utils/capas.ts`). El porcentaje es el cociente de los dos y no depende de R |
| `texto` y `resaltados` | `GET …/diagnosticos/malla` | Frase ya dividida por R: se muestra tal cual |
| `mejores[].choques`, `.ventanas` | `GET …/diagnosticos/combinaciones` | Combinaciones y ventanas: no se dividen |
| `a3`, `malla` | `GET …/diagnosticos` | Clases y paralelos: no hay cifras de alumnos |
| `genesis-libres` | `GET …/genesis-libres` | Salas: se cuentan |

Ejemplo (`fixtures/diagnosticos-demo`): `a3` trae el bloque 17 con `CCC3003-01` y `LLL3303-01` → en Miércoles 7 - 8, «⚠ A3 pedida 2 veces: CCC3003-01, LLL3303-01»; el bloque 19 trae una sola y no se marca. Con R = 20, `alumnos-con-clase` con `total: 400` y `porBloque: [{bloque: 6, alumnos: 120}]` y `replicas: 20` se ve en Lunes 13 - 14 como «👥 6 de 20 con clase (30 %)».

### La combinación en la dirección [PROP]
`/horario?escenario=<id>&combinacion=<paralelo>,<paralelo>,…` (los paralelos, separados por coma, como los da `mejores[].paralelos`). Solo viajan los paralelos, no las cifras: la página pide `…/diagnosticos/combinaciones` con las asignaturas de esos paralelos y busca entre `mejores` la que tiene esos mismos paralelos; de ahí salen su número (posición + 1), sus choques y sus ventanas. Así las cifras son las del horario de ahora y la dirección se puede copiar. Si ya no está entre las mejores (el horario cambió), se ven los paralelos igual y la barra dice «ya no está entre las mejores». «Ver todos los paralelos» y cambiar la lista quitan `combinacion` de la dirección (`router.navigate` con `queryParamsHandling: 'merge'`).

### Módulos
| Archivo | Qué cambia |
|---|---|
| `diagnosticos/components/combinaciones/` | «Ver en el horario» en cada una de las mejores (enlace con `combinacion`) |
| `diagnosticos/components/salas/`, `profesores/`, `horas/` | Textos de «mientras tanto»: el sobrecupo por clase con enlace; «aquí no se ve nada» solo si `hayDatos` lo dice |
| `horario/pages/horario-page/` | Input `combinacion`; pide `/combinaciones`; barra del modo; visibles de la combinación; `PanelService.vencida` |
| `horario/services/panel.service.ts` | `diagnosticos` se pide siempre (la semana usa `a3` y el detalle `malla`); los choques de malla de la clase y su `/malla`; `pares` no se pide con la predicción vencida |
| `horario/services/capas.service.ts` (nuevo) | «Génesis libres» y «Alumnos con clase»: pedidos y su estado |
| `horario/services/vista.service.ts` | Las dos casillas (`genesis`, `conClase`) |
| `horario/utils/capas.ts` (nuevo) | Funciones puras: A3 repetida por bloque, Génesis por bloque, alumnos con clase divididos, malla de una clase |
| `horario/utils/filtros.ts` | `clasesDeCombinacion` |
| `horario/components/barra-combinacion/` (nuevo) | La barra del modo Combinación: número, choques, ventanas, paralelos y «Ver todos los paralelos» |
| `horario/components/semana/` (con `marcas.css` aparte, por el límite de 4 kB por estilo) | A3 repetida, Génesis libres y alumnos con clase en cada bloque |
| `horario/components/barra-semana/`, `detalle-clase/`, `panel-diagnostico/` | Las casillas; la malla de la clase; el salto del sobrecupo |
| `escenario/` | Tipos `GenesisLibres` y `AlumnosConClase`; `EscenarioService.genesisLibres` y `alumnosConClase` |
| `shared/utils/trozos.ts` | `trozos` sube de `diagnosticos/utils` (segundo uso: el detalle) |

## Funciones antiguas que cubre
`PF_App.html › verCombinacion`, `quitarCombinacion`, `clasesVisibles` (la parte de la combinación), `pintarGrilla` (A3 repetida, Génesis libres, alumnos con clase y la barra del modo), `alumnosConClase` (la cuenta la hace la API) y `pintarDetalleClase` (choques de malla). Son filas de la interfaz: el inventario no tiene filas propias para ellas.

## Reglas y decisiones abiertas

### Obligatorias
- Nada se calcula en el navegador: contar las salas Génesis que trae la API, filtrar los choques de malla de la clase y dividir por R sí; las cifras, no.
- «Alumnos con clase» se divide por `replicas` en un solo lugar (`conClaseEnAlumnos`).
- «Alumnos con clase» exige la fotografía al día (409): sin predicción o con ella vencida no se pide, y la barra dice por qué.
- Los textos importados van interpolados (sin `innerHTML`).

### Propuestas [PROP]
1. **Combinación en la dirección:** solo los paralelos (ver arriba).
2. **Visibles en el modo Combinación:** los paralelos de la combinación, las clases de los profesores marcados y la clase elegida, como en la app antigua; las salas marcadas no. Al mover una clase se ve como en el modo normal (la app antigua tampoco filtra mientras mueve).
3. **«Alumnos con clase» en el modo Combinación** usa las asignaturas de la combinación; en el normal, las marcadas.
4. **Las casillas** van en la barra de la semana, a la derecha de «Compacta / Detallada», y se esconden al mover. En celular quedan en la misma barra, que ya se parte en dos líneas.
5. **A3 repetida y Génesis libres** se marcan en todos los bloques, se vean o no sus clases, como en la app antigua. Las clases que piden A3 se nombran en la etiqueta (el `title` no sirve en pantalla táctil).
6. **Choques de malla en el detalle:** de `diagnosticos.malla`, los pares donde está el paralelo, con sus bloques. Con la fotografía al día, cada uno pide `…/diagnosticos/malla` solo (como la app antigua, que lo calcula siempre); sin ella, se ve el par y «con la predicción se ve cuántos alumnos llevan ambas».
7. **El salto del sobrecupo** elige la clase de esa celda (`fila` y `columna`) en vez de la primera del paralelo en el bloque.
8. **`choques/pares` con la predicción vencida:** no se pide; el panel dice «sin datos: regenera la fotografía», como ya hace con los choques.

### Preguntas para el equipo
(Ninguna por ahora.)

## Criterios de aceptación
- Dado un escenario con predicción, cuando en Diagnósticos se revisa una combinación y se pulsa «Ver en el horario» en la segunda, entonces el horario muestra solo esos paralelos y la barra dice «Combinación 2: n paralelos · c choques · v ventanas»; «Ver todos los paralelos» vuelve a la vista de antes y quita `combinacion` de la dirección.
- Dado un bloque con dos clases que piden A3, entonces su bloque dice «⚠ A3 pedida 2 veces: <paralelos>»; con una sola, nada.
- Dada una clase con un choque de malla sin alternativa, cuando se abre su detalle, entonces dice «⚠ En <bloque>: <a> y <b> son del semestre …» y, con la predicción, la frase de la API con cuántos alumnos llevan ambas; sin predicción, que con ella se ve.
- Dada la casilla «Génesis libres» marcada, entonces cada bloque dice «n Génesis libres» o «sin Génesis libre».
- Dada la casilla «Alumnos con clase» marcada, con asignaturas marcadas y la fotografía al día, entonces cada bloque dice «👥 n de N con clase (p %)» con n y N divididos por R; sin predicción, la barra dice que hace falta.
- Dada una clase con sobrecupo en un paralelo que ocupa dos salas del bloque, cuando se pulsa en el panel, entonces se elige la de esa sala.
- Dada la predicción vencida, cuando se abre el panel de diagnóstico varias veces, entonces no sale ningún `GET …/choques/pares`.
- En Diagnósticos, la distribución lista cada clase con sobrecupo con su enlace, y «aquí no se ve nada» solo sale si la planilla no trae el dato (`hayDatos`).

## Verificación de punta a punta
Backend real con `fixtures/diagnosticos-demo` (y una copia fuera del repositorio con una sala marcada Génesis, porque ninguna planilla inventada tiene salas Génesis), sin y con predicción, a 1440×900, 1366×768 y 390 px; capturas en `capturas/` junto a la semana y el panel del V4.

## Entrega
Hecha el 2026-12-18 (Sofía, rama `sesion-16f2-sofia`). Todo el encargo; nada quedó fuera por falta de la 13e.

- **Pruebas:** `npm test -- --watch=false`, 409 en verde (25 nuevas: `horario/pages/horario-page/diagnosticos-semana.spec.ts`, `horario/utils/capas.spec.ts` y dos en `diagnosticos-page.spec.ts`). `npm run build` sin avisos. Como `/diagnosticos` ahora se pide siempre en el horario, las pruebas del horario que no lo miran lo descartan en su `afterEach`, y dos de `panel-derecho.spec.ts` lo responden.
- **De punta a punta** con el backend real (`ESCENARIOS_DIR` fuera del repositorio), en el navegador:
  - `fixtures/diagnosticos-demo` **sin predicción:** «⚠ A3 pedida 2 veces: CCC3003-01, LLL3303-01» en Miércoles 7 - 8; «Génesis libres» dice «sin Génesis libre» en los 35 bloques (la planilla no tiene salas Génesis); «Alumnos con clase» dice que necesita la predicción y no pide nada; el detalle de CCC3003-01 muestra el par con LLL3303-01 y «Con la predicción se ve…».
  - **Con predicción** (R = 20): la frase de `/malla` en el detalle («2 alumnos llevan ambas asignaturas: 2 quedan en estos dos paralelos, con choque»); «Alumnos con clase» en los 35 bloques, comparado con la respuesta de la API (total 72 / 20 = 3,6; bloque 0, 36 → 1,8, 50 %). En Diagnósticos, revisar AAA1001 + KKK1101 + BBB2002 y «Ver en el horario» en la segunda lleva a `combinacion=BBB2002-01,AAA1001-01,KKK1101-01`, con «Combinación 2: 3 paralelos · sin choques · 8 ventanas» y solo esos paralelos; «Ver todos los paralelos» quita el parámetro y deja el foco en el título. El salto del sobrecupo abre AAA1001-02 en IBC 2-C (Est. 55). Diagnósticos lista «AAA1001-02 Lunes 13 - 14 · IBC 2-C: Est. 55, capacidad 40 · faltan 15».
  - **Predicción vencida** (`fixtures/diagnosticos-edicion` con la predicción generada y su archivo editado en la carpeta de escenarios para que la fotografía sea de otra predicción): ningún `GET …/choques/pares` al plegar y abrir el panel cuatro veces; `/malla` no se pide; el detalle y la barra dicen por qué.
  - **Génesis, caso positivo:** una copia de diagnosticos-demo fuera del repositorio con LAB 1 marcada `GENESIS` en la fila 1: «1 Génesis libre» en 21 bloques y «sin Génesis libre» en 14 (11 sin LAB 1 libre y 3 que no están en la grilla), igual que `GET …/genesis-libres`.
- **Capturas** (`capturas/`), con esa copia y su predicción: `comparacion-1440.jpg`, `-1366.jpg` y `-390.jpg` (la semana del V4 a la izquierda y la de la app con las dos casillas y el detalle de CCC3003-01 a la derecha), `combinacion-*.png` (el V4 no dibuja el modo) y `detalle-390.png`. La barra del modo Combinación va en su propia línea sobre los controles; en celular sus botones y casillas miden 44 px.
- **Sin comprobar:** lectores de pantalla.

## Revisión

Hecha el 2026-12-18 por Sofía en otro chat (`docs/progreso/2026-12-18-16f2-revision.md`). Miró solo el cambio, el código antiguo que cubre (`verCombinacion`, `quitarCombinacion`, `clasesVisibles`, `pintarGrilla`, `alumnosConClase`, `pintarDetalleClase`), el V4 y el criterio de cierre de la ficha.

**Corregido**
- H1. **Un 409 de `choques/pares` después de que `choques` dijo «al día» dejaba el panel en «Buscando los pares de clases con choque…» para siempre** (la O1 de la revisión de la 16c4, que esta sesión no tocó). El 409 no trae versión, así que la contradicción entre dos respuestas de la misma versión ahora cuenta como horario cambiado: `PanelService.cambiado` (`paresContradicen`) y el panel dice «cambiaron desde que lo abriste» con «Cargar de nuevo». Prueba: `diagnosticos-semana.spec.ts › un 409 de los pares después de que los choques dijeron «al día»…`.
- H2. **Si fallaba la frase de `/malla` en el detalle, no había cómo volver a pedirla:** decía «No se pudo ver…» sin «Reintentar» (el de editar la clase solo sale si fallan sus opciones). Ahora la línea trae su «Reintentar», que deja el foco en el título del detalle y llama a `panel.reintentar()` (salida `reintentarMallaAlumnos` de `app-detalle-clase`). Prueba: `› si la frase falla, «Reintentar» la vuelve a pedir`.
- H3. **`?combinacion=` con paralelos que no existen** pedía `/combinaciones` sin asignaturas: la API responde 422 sin `mensaje` y la barra decía «El servidor respondió algo que esta pantalla no reconoce. Avisa al equipo de la app.»; con una sola asignatura, «Elige dos o más asignaturas distintas.» y «1 paralelos». Con menos de dos asignaturas conocidas ya no se pide y la barra dice «ya no está entre las mejores»; «1 paralelo» en singular. Prueba: `› con paralelos que no existen no pide /combinaciones…` (y la de «Alumnos con clase» en la combinación, que usaba una de un solo paralelo, ya no responde ese pedido).

**Comprobado, sin cambios**
- **Unidades, contra la API real** (`fixtures/diagnosticos-demo`, R = 20): `alumnos-con-clase` de AAA1001 + BBB2002 + KKK1101 da `total` 100 y, por ejemplo, el bloque 3 con 28: la semana dice «1,4 de 5 con clase (28 %)»; el bloque 8, 60 → «3 de 5 (60 %)». Se divide solo en `conClaseEnAlumnos` y la parte es el cociente de dos cifras de la API. La frase de `/malla` dice «2 alumnos llevan ambas» y `choques/pares` trae 40 para ese par: ya viene dividida y se muestra tal cual. Est., capacidad y faltan del sobrecupo, choques y ventanas de las combinaciones, sin dividir.
- **Nada se calcula en el navegador:** se filtran los choques de malla de la clase, se cuentan las salas Génesis que trae la API, se busca la combinación entre las mejores y se divide por R.
- **Modo Combinación:** vacíos y repetidos se quitan (`leerCombinacion`); con profesores marcados se ven también sus clases, las salas marcadas no, como en `clasesVisibles`; al mover se ve lo marcado; «Ver todos los paralelos» quita el parámetro y deja el foco en el título (comprobado en el navegador); cambiar la lista también lo quita.
- **`/diagnosticos` siempre:** un solo pedido al abrir `/horario` (red del navegador), se cancela al cambiar de versión (`consultar`) y una de otra versión ofrece «Cargar de nuevo».
- **Predicción vencida** (copia del escenario con `fotografia.origen.pred` cambiado en la carpeta de escenarios): `/malla`, que sale antes de la vigencia, se cancela al llegar; `alumnos-con-clase` no sale; ningún `choques/pares` al plegar y abrir el panel cuatro veces; el detalle y la barra dicen por qué. No queda nada en «Buscando…» salvo el caso de H1.
- **`/malla` por par:** se cancelan al cambiar de clase (`alCambiar`) y no se repiten para otra sesión del mismo paralelo.
- **Sobrecupo con dos salas:** el panel abre AAA1001-02 en IBC 2-C (Est. 55), la de esa celda.
- **Génesis, caso positivo:** copia de la planilla fuera del repositorio con `GENESIS` en P1 (LAB 1): 21 bloques con «1 Génesis libre» y 14 «sin Génesis libre», como `GET …/genesis-libres`.
- **Convenciones:** sin `innerHTML` ni `bypassSecurityTrust*`; los componentes sin HTTP ni router; `diagnosticos/` y `horario/` no se importan; la compilación no avisa de estilos sobre 4 kB.
- **En el navegador** a 1440×900, 1366×768 y 375 px (el ancho de celular del navegador de prueba): igual que las capturas de la sesión.
- **Cierre:** `npm test -- --watch=false`, 412 pasan (3 nuevas); `npm run build`, sin avisos; `npx prettier --check src` y `tools/revisar_documentos.py`, bien.

**Observaciones, sin corrección**
- O1. En la pantalla Diagnósticos, el enlace de cada clase con sobrecupo va con `clase` y `bloque` (`app-enlace-clase`) y abre la primera clase del paralelo en ese bloque: si ocupa dos salas, puede no ser la de la línea. Es lo que la propuesta 7 de esta sesión arregló en el panel; arreglarlo aquí pide que la dirección lleve la celda.
- O2. Un 409 de `/malla` o de `alumnos-con-clase` con la página creyendo la predicción al día (otra pestaña cambió algo entre la vigencia y ese pedido) muestra el mensaje de la API, que ya dice que la fotografía no está al día, pero no marca la página como vencida: `prediccionVencida` lo vuelve a poner según `choques` en el mismo `effect`. No se queda en «Buscando…» y se arregla recargando.
