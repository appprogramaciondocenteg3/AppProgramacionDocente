# SPEC · Mover con las consultas nuevas

## Encargo
- Funcionalidad y responsable: el modo mover de la página del horario, con lo que la 16d no podía mostrar. Equipo con Claude Code.
- Sesión: 16d2 (`docs/sesiones/16d2.md`). Tipo: Interfaz.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación mueve una clase. Además de la diferencia, quiere ver cuántos alumnos con choque quedarían en cada destino, qué otras clases comparten alumnos con ella (aunque no estén a la vista), si la sala de destino alcanza para la matrícula, y, al verificar, cuánto cambian los choques y a cuántos alumnos les cambia el paralelo.
- Estado: plan aprobado en modo plan (2026-12-18). Lo marcado [PROP] lo decidió la sesión con ese plan.
- Fecha y resultado de la revisión: (pendiente; va en otro chat).

## Comportamiento actual y cambio solicitado
**App antigua [OBS]:** al mover, cada clase que comparte alumnos con la que se mueve se marca en rojo con «⚠ n» (`pintarGrilla` con `mov.comunes`, ÷ R). Las salas de destino se ordenan por si caben (`pfSalasLibres_`, R-MOV-07) y el panel dice cuántos alumnos se reubican.

**Antes de esta sesión (16d):** cada destino mostraba solo la diferencia estimada; en la semana se veían los paralelos visibles de cada bloque, sin marcar los que comparten alumnos; la sala se mostraba con su capacidad y una nota de que la app no la comparaba con la matrícula; en la tabla, la diferencia de choques quedaba vacía, y con «repartir» no se decía cuántos cambian de paralelo. Eran los pedidos 1 a 4 de specs/interfaz-mover, que entregaron la 13e (`est`) y la 13e2 (specs/consultas-mover).

**Ahora:** lo del V4 (`docs/mockup/index.html`, modo mover), con las cifras de la API:
- Cada destino: «≈ 3 (-1)», los que quedarían y la diferencia, como el verificado «3 (-1) ✓ verificado».
- En cada bloque, en rojo, las clases que comparten alumnos con la que se mueve, en toda la semana: también las que el filtro no muestra y las del bloque de origen.
- La sala: «(no cabe)» en la lista y, bajo ella, «Cabe: Est. 44, capacidad 45.» o «No cabe: Est. 55, capacidad 40. Se puede aplicar igual; quedará con sobrecupo.» Avisa, no bloquea (R-MOV-07). Un destino donde ninguna sala libre alcanza lo avisa en la celda y en los sugeridos.
- La tabla de antes y después con la diferencia de choques, y con «repartir», «Cambiarían de paralelo n alumnos».

**Fuera de esta entrega:** `backend/`; la excepción de la clave protegida (13d); aplicar «solo a los afectados» (specs/interfaz-mover, pregunta 1); agregar una clase (16e2).

## Datos e interfaces

| Qué se ve | Ruta | Unidad |
|---|---|---|
| Cuántos quedarían en cada destino | `POST …/sugerencias`, `sugerencias[].alumnosConChoqueDespues` | Alumnos simulados: **÷ `replicas`** en `armarDestinos` |
| Clases en rojo | `GET …/alumnos-en-comun?paralelo=X`, `comunes[].alumnos` | Alumnos simulados: **÷ `replicas`** en `comunesPorBloque` |
| Si cabe la matrícula | `GET …/salas-libres?bloque&columna&estudiantes=<est>`, `salas[].cabe` y `capacidad` | `est` y `capacidad` son matrícula y cupos: no se dividen |
| Diferencia de choques; cuántos cambian de paralelo | `POST …/simular`, `deltaChoques` y `cambianDeParalelo` | **Ya divididos por R: no se dividen** |

- Las dos divisiones están en `horario/utils/destinos.ts` (`armarDestinos` y `comunesPorBloque`), una vez cada una. `deltaChoques` viene ya dividido en `/simular` y no pasa por ahí.
- `cabe` lo decide la API; la pantalla no compara la matrícula con la capacidad. «Ninguna sala libre alcanza» es que todas las salas libres que dio la API traen `cabe: false`.
- **Tipos** (`escenario/interfaces/escenario.ts`): `SalaLibre` suma `nombre`, `capacidad`, `genesis` y `cabe`, que la ruta ya entregaba; `AlumnosEnComun` (nuevo); `alumnosConChoqueAhora`, `alumnosConChoqueDespues`, `deltaChoques` y `cambianDeParalelo`, opcionales. Las guardas no exigen los campos nuevos: con un servidor anterior a la 13e2 la pantalla queda como en la 16d.
- **`EscenarioService`:** `alumnosEnComun(id, paralelo)` (nuevo) y `salasLibres(id, bloque, columna?, estudiantes?)`.
- **`MoverService`:** `enComun`, `comunes` (por bloque, ya dividido), `fallaEnComun` y `pedirEnComun()`. Manda `est` a `salas-libres`.
- **Componentes:** `app-destino` recibe `comunes`; `app-semana`, el mapa `comunes`; `app-panel-mover` y `app-barra-mover`, los textos nuevos.

## Funciones antiguas que cubre
`pintarGrilla` (las clases con alumnos en común del modo mover) y `elegirSala` (la sala propuesta). Estados en `docs/INVENTARIO.md`.

## Reglas y decisiones abiertas

### Obligatorias
- A12: ninguna cifra ni decisión de capacidad se calcula en el navegador. Se divide por R una vez y en un solo lugar.
- R-MOV-07: una sala donde no cabe la matrícula avisa, no bloquea.
- Ficha, «Dos cuidados»: `deltaChoques` no pasa por la misma conversión en `/sugerencias` (alumnos simulados) y en `/simular` (ya dividido); una respuesta que llega tarde no pisa a una más nueva; `alumnos-en-comun` pinta sin esperar.

### Propuestas de la sesión [PROP]
1. **«≈ 3 (-1)»:** sin verificar, los que quedarían y, entre paréntesis, la diferencia, con el mismo formato que el verificado. El V4 escribe «≈ 6 −25». Reemplaza la propuesta 1 de specs/interfaz-mover.
2. **En rojo van primero; los demás paralelos visibles siguen en gris,** como en la 16d. El V4 solo muestra los rojos. Un paralelo en rojo no se repite en gris.
3. **La cifra en común se escribe con `| cifra`**: con R = 20, 29 alumnos simulados se leen «1,5 alumnos en común». Es la unidad del resto de la pantalla; el V4 muestra enteros porque sus datos no tienen réplicas. «alumno» va en singular cuando lo que se lee es «1» (también 0,95).
4. **La sala se propone:** la misma si está libre (como en la 16d); si no, la primera que ordena la API cuando se conoce la matrícula, cabe y tiene capacidad. La API cuenta como que «cabe» una sala sin capacidad y la deja al final de esas, así que si la primera no tiene capacidad, ninguna con capacidad alcanza: no se propone y la persona elige. Sin matrícula no se propone nada (la primera sería la más chica). Reemplaza la propuesta 3 de specs/interfaz-mover.
5. **«Ninguna sala libre alcanza» pinta el destino como aviso** (rayado), como el V4. No cambia el orden, que es el de la API.
6. **La misma sala va primero aunque no quepa** (así la ordena la API) y se propone; la nota dice «No cabe».
7. **Si falla `alumnos-en-comun`,** el modo sigue: se dice y se ofrece «Preguntar de nuevo». No bloquea mover.
8. **«Cambiarían de paralelo» sale de `cambianDeParalelo` con «repartir» y de `reubicados` con «afectados».** `reubicados` sigue en `null` con «repartir» (13e2, propuesta 1).

### Respuestas que llegan tarde
- Todas las consultas del modo (`alumnos-en-comun`, `sugerencias`, `salas-libres`, `simular`) se cancelan al cancelar, al cambiar de clase o al suponer otro profesor (`cortar()`), y las que llegan con otra `version` se descartan (`esDeOtra`).
- Las simulaciones van de a una y se guardan por destino y forma: la de un destino anterior que termina después de elegir otro queda guardada para su destino y no aparece en el panel del nuevo (prueba «una verificación que llega tarde no pisa la del destino que se ve»).
- `alumnos-en-comun` se pide a la vez que `/sugerencias` y pinta las clases en rojo antes de que lleguen los destinos (prueba «salen al instante, sin esperar los destinos»).

### Pedidos a la API
Ninguno nuevo. Lo que pedía specs/interfaz-mover (1 a 4) está entregado; la 13e2 no dejó nada sin entregar para esta pantalla.

### Preguntas para el equipo
1. Con R > 1 las cifras en común y las de «cambian de paralelo» salen con decimales («0,6 alumnos en común», «0,9 alumnos»), como el resto de la app. ¿Se prefiere redondear a entero en estas dos frases? No frena.

## Criterios de aceptación
1. Dada una clase con predicción y R = 7, cuando se pulsa «Mover esta clase», entonces cada destino muestra «≈ quedarían (diferencia)», con `alumnosConChoqueDespues ÷ 7`, y lo mismo en los sugeridos.
2. Dado el mismo caso, cuando responde `alumnos-en-comun` y `/sugerencias` todavía no, entonces las clases que comparten alumnos ya se ven en rojo con su cifra ÷ 7, también una de otro semestre que no está a la vista, y sin repetir su réplica.
3. Dada una clase con Est. 30, cuando se piden las salas libres, entonces el pedido lleva `estudiantes=30`; se propone la primera que cabe; al elegir una que no cabe, la lista dice «(no cabe)», la nota dice «No cabe: …» y «Aplicar» sigue habilitado.
4. Dado un destino verificado, entonces la fila «Choques» muestra `deltaChoques` sin dividir, y con «repartir» se lee «Cambiarían de paralelo n alumnos» con `cambianDeParalelo` sin dividir.
5. **Caso límite:** dada una verificación en curso para un destino, cuando se elige otro y la primera responde después, entonces el panel sigue esperando la del destino elegido y no muestra la otra.

## Verificación de punta a punta
Backend con `ESCENARIOS_DIR` en una carpeta temporal y `npm start`. Importar `fixtures/importacion-a/planilla.xlsx` en `/importar`, «Ver la semana», «Generar predicción» (R = 20). Abrir `CCC3003-01` de Martes 3 - 4 y «Mover esta clase»: en rojo BBB2002-01 (1,5), EEE5005-01 (1, de otro semestre) y AAA1001-02 (0,6). Elegir Martes 5 - 6: «Choques 1 → 0, -1» y «Ningún alumno cambiaría de paralelo». Elegir «Sala grande» y aplicar: la franja queda en 0 alumnos con choque; «Deshacer» la devuelve a 1. Para «No cabe»: `fixtures/diagnosticos-demo`, `AAA1001-02` de Lunes 13 - 14 (Est. 55), destino Lunes 3 - 4, sala IBC 2-C (40).

## Entrega
- **Archivos:** los de «Datos e interfaces», `horario-page.html` y `mover.spec.ts` (solo su `afterEach`). `backend/` no cambia.
- **Pruebas:** 382 en verde (369 antes): 11 en `horario/pages/horario-page/mover-consultas.spec.ts`, con 7 réplicas, y 2 en `horario/utils/destinos.spec.ts`. Las de `mover.spec.ts` siguen pasando con respuestas sin los campos nuevos: es el caso de un servidor anterior. Detectan los 10 errores puestos a propósito: no dividir los que quedarían, no dividir los en común, repetir la réplica en rojo, no avisar «ninguna alcanza», no mandar la matrícula, proponer la primera sala sin mirar si cabe, dejar vacía la diferencia de choques, dividir `cambianDeParalelo`, repetir en gris una clase roja y no pedir los en común. `npm run build` sin avisos; Prettier.
- **De punta a punta** (2026-12-18), en Chromium con Playwright, con el backend real y R = 20: el recorrido de arriba con `importacion-a` y el de «No cabe» con `diagnosticos-demo`, cada uno con «Aplicar» y «Deshacer». Cada cifra de la pantalla se comparó con la respuesta cruda de la API dividida por R (en común, quedarían, diferencia) o sin dividir (`deltaChoques`, `cambianDeParalelo`). Después de aplicar, la franja es el «Después» de `/simular`. Sin desborde lateral en los tres tamaños. Los únicos errores en la consola son tres 422 de `salas-libres` en bloques que esas planillas no traen, que se muestran «Bloqueado» (ya anotados en specs/interfaz-mover y specs/consultas-mover).
- **Sin comprobar:** tiempos con todos los alumnos, la planilla real, Firefox, Safari, un celular real y un lector de pantalla.

### Comparación con el V4
Capturas de la app en `capturas/`, con `diagnosticos-demo` y R = 20, a 1440×900, 1366×768 y 390 px: `<ancho>-destinos`, `<ancho>-verificado` (con «No cabe») y `<ancho>-aplicado`; a 390 px también `390-destinos-martes`, con clases en rojo. Las del V4 no cambiaron y están en `specs/interfaz-mover/capturas/` (`<ancho>-v4-destinos` y `<ancho>-v4-verificado`).

| | V4 | App | Por qué |
|---|---|---|---|
| Destino sin verificar | «≈ 6 −25» | «≈ 3 (0)» | Propuesta 1 |
| Clases del bloque | Solo las rojas, «60 alumnos en común» | Rojas con la cifra ÷ R, y los demás visibles en gris | Propuestas 2 y 3 |
| Sala | «Cabe: Est. 44, capacidad 45.» / «No cabe: …» | Igual; `cabe` de la API | — |
| Sala propuesta | La primera libre | La misma, o la primera que cabe con capacidad | Propuesta 4 |
| Ninguna sala alcanza | Aviso en la celda | Igual, y en los sugeridos | Propuesta 5 |
| Diferencia de choques | Sí | Sí | — |
| Cambian de paralelo | «unos 33 (cifra ilustrativa)» | La cifra de la API | — |
| Clave protegida | Se puede elegir, con aviso | Bloqueada | specs/interfaz-mover, propuesta 5 (13d) |
| Guardar | Sí | No está | specs/interfaz-mover, propuesta 6 (MOCKUP 5) |

## Revisión
(Pendiente; va en otro chat.)
