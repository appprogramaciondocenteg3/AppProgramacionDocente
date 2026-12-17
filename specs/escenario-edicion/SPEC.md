# Edición del escenario: cambios, deshacer y regenerar

## Encargo
- Funcionalidad y responsable: editar un escenario desde la API. Sofía.
- Sesión: 13c (`docs/sesiones/13c.md`). Tipo: API.
- Usuario, situación concreta y decisión que necesita tomar: la coordinación mueve una clase, mira cómo queda el semestre y decide si la deja, la deshace o prueba otra cosa.
- Estado: acordada en el plan de la sesión (modo plan, 2026-12-17). Las cinco decisiones del equipo son del 2026-12-17; lo marcado [PROP] lo decidió la sesión.
- Fecha y resultado de la revisión: 2026-12-17, otro chat, con una corrección (H1). Ver «Revisión».

## Comportamiento actual y cambio solicitado
**App antigua [OBS]:** cada edición cambia la grilla en el navegador, queda en `pendientes` con su entrada en `pilaDeshacer` (R-GUA-01) y se escribe en la planilla al guardar.

**Antes de esta sesión:** la API importaba, predecía, fotografiaba y consultaba, pero no editaba. El motor ya tenía las ediciones (specs/cambios, otras-ediciones, movimientos-confirmados y reservas-bloqueo).

**Ahora:** cada edición se guarda en el servidor al aplicarla, con su lista de pendientes y su pila de deshacer (A11).

**Fuera de esta entrega:** guardar y exportar (13c2), la excepción de la clave protegida y los roles (13d), `frontend/` (16d y 16e), «Aplicar los n cambios» (specs/otras-ediciones, pregunta 3).

## Datos e interfaces

### Rutas
Produce la API; consumen la 16d, la 16e, la 16f y la 16g. Todas las que cambian algo piden `version` y responden 409 `version_desactualizada` si no es la actual, o `escenario_ocupado` si hay otro cambio en curso.

| Ruta | Entrada | Salida |
|---|---|---|
| `POST …/cambios` | `{version, cambio}` | La vista de `GET /escenarios/{id}`, ya con el cambio |
| `POST …/deshacer` | `{version}` | Ídem. Sin nada que deshacer: 409 `nada_que_deshacer` |
| `POST …/fotografia` | `{version, usarBusquedaLocal?}` | Ídem. Regenera la fotografía |
| `GET …/ediciones?paralelo&bloque&columna` | — | `{salasMismoBloque, puedeInvertir}` de esa clase |

`GET /escenarios/{id}` suma `edicion: {pendientes, porDeshacer}`. `pendientes` son los Cambios del motor en orden, cada uno con su `texto` para mostrar y su `fecha` (UTC, la pone el servidor). `porDeshacer` es cuántas veces se puede deshacer: puede ser distinto del largo de `pendientes`, porque regenerar se deshace sin ser un pendiente, y un paralelo nuevo son dos pendientes y un solo paso.

### El `cambio`
Bloques de 0 a 34. `columna` es la de la clase, base 0, como en `catalogo.entradas`; `salaDestino` es base 1, como en `/salas-libres` y `/simular`. Un campo que sobra es un 422: así se rechazan `excepcion` y `profesorSupuesto` al mover.

| `tipo` | Campos | Qué hace |
|---|---|---|
| `mover` | `paralelo, bloqueDesde, columna?, destino, salaDestino` | Mueve la clase (V-07, V-24) y reparte a todos |
| `sala` | `paralelo, bloque, columna, salaDestino` | Cambia de sala en el mismo bloque; solo la clase elegida |
| `agregar` | `paralelo, actividad, destino, salaDestino` | Agrega una clase y reparte a todos |
| `actividad` | `paralelo, bloque, columna, actividad` | Cambia el tipo |
| `a3` | `paralelo, bloque, columna` | Pide la sala A3, o la quita |
| `eliminar` | `paralelo, bloque, columna` | Elimina la clase y reparte a todos |
| `intercambio` | `bloque, a: {paralelo, columna}, b: {paralelo, columna}` | Intercambia las salas de dos clases |
| `profesores` | `paralelo` | Invierte cátedra ↔ taller |
| `eliminarVarios` | `fuera?: [texto], reservas?: [texto]` | Saca cursos fuera de la planilla y reservas, en un solo cambio |
| `disponibilidad` | `sigla, bloque` | El profesor queda disponible en el bloque |

Ejemplo (escenario B, inventado): `{"version": 2, "cambio": {"tipo": "mover", "paralelo": "CCC3003-01", "bloqueDesde": 1, "destino": 14, "salaDestino": 14}}`.

Si se elige la columna de una réplica, se trabaja con la clase de la sala real, como la app antigua (`elegirClase`). Una columna donde el paralelo no está es un 422.

### Errores 422 (`codigo`)
| Código | Cuándo |
|---|---|
| `ocupado`, `clave_protegida`, `sin_sala_libre` | Los de `MovimientoBloqueado` |
| `movimiento_invalido` | Una validación de R-MOV-10 (sala ocupada o réplica, el paralelo ya tiene clase ahí…), un destino igual al origen, o un bloque que no está en la grilla |
| `paralelo_excluido`, `paralelo_desconocido`, `sin_clase_en_bloque` | Los de las consultas |
| `paralelo_invalido` | Al agregar, el paralelo no se puede leer |
| `sala_no_disponible` | Al cambiar de sala o agregar, la sala no existe, está ocupada o es una réplica |
| `no_intercambiable`, `no_se_puede_invertir` | La app antigua no ofrecería esa edición, o no haría nada |
| `grupo_desconocido` | Un texto de `fuera` o `reservas` que no está, o ninguno |
| `sigla_desconocida`, `sin_disponibilidad` | La sigla no está en el diccionario, o no hay columna donde escribirla |

### Cómo se guarda
- `Escenario.edicion`: `{horarios, pendientes, pila}`, o `None` si nunca se editó. `importacion.datos.horarios` conserva la grilla importada: la 13c2 la necesita para saber qué celdas cambiaron. `FORMATO` es 2; un archivo del 1 se lee igual.
- `Escenario.grilla` es la de ahora. De ella salen el catálogo, los recursos, las consultas y la predicción. Los nombres de sala salen de la importada.
- `estado` no se guarda: se calcula con la fotografía y los bloques de la grilla de ahora.
- La entrada de deshacer del motor trae la fotografía entera. Se guarda en `fotoAntes` solo lo que cambió (`cambios: [[alumno, paralelos]]`), más `bloquesFoto`, `busquedaLocal`, `origen` y `generada`; se rearma antes de llamar a `deshacer`.
- Deshacer un cambio de disponibilidad puede alargar con `None` una fila más corta que la sala ([OBS] de `motor.cambios.deshacer`): el contenido es el mismo, y quien compare con la grilla importada (13c2) debe tratar igual una celda vacía y una que falta.
- El cambio `foto` se guarda sin `codificada`: es la fotografía, que ya está en el escenario.

### Cambios fuera de las rutas nuevas
- **`POST …/simular`** recibe `profesorSupuesto` (decisión 3).
- **Importación** (`horarios.py`): une las filas de un bloque repetido (decisión 2).
- **Motor**, sin cambiar nada de lo portado: `reservasComoBloqueo` en `construir_catalogo` (decisión 5; ausente, el catálogo de antes) y `cambios.validar_agregar`.

## Funciones antiguas que cubre
- `pfRegenerarFotografia` y `generarFotografia`: `POST …/fotografia`, con su entrada de deshacer `regeneracion`.
- `pfAgregarClase_`: solo las validaciones, en `cambios.validar_agregar`. La escritura en la planilla no se migra.

## Reglas y decisiones abiertas

### Del equipo (2026-12-17)
1. La disponibilidad aceptada se escribe en la grilla; la fecha la pone el servidor.
2. Un bloque en dos filas queda en una. Vale la primera clase o reserva de cada sala; la otra se salta con `sala_doble`. El informe cita las filas del archivo.
3. `/sugerencias` y `/simular` reciben el profesor supuesto y responden lo mismo. Mover no lo recibe.
4. Una clase que no entra en la simulación no se mueve: 422 `paralelo_excluido`.
5. `reservasComoBloqueo`: las reservas no son clases del catálogo.

### Propuestas de la sesión [PROP]
1. **La edición regenera sola.** El motor ya reparte a todos al mover, agregar o eliminar. Si con eso aparece o desaparece un paralelo, la API actualiza además el `origen` de la fotografía: así las consultas no dan 409 después de una edición. `generada` es la fecha del último reparto. Deshacer devuelve las dos.
2. **Editar exige una fotografía** (409 `sin_fotografia`), como la app antigua, que la genera al cargar. Mover, agregar y eliminar exigen además que esté al día (409 `fotografia_desactualizada`): `verificado` compara contra ella.
3. **`PATCH …/configuracion`** conserva los pendientes y se puede deshacer, igual que regenerar en la app antigua. Al deshacer, `usarBusquedaLocal` vuelve con la fotografía.
4. **`POST …/prediccion`** usa la grilla editada y conserva los pendientes. Los cambios anteriores se pueden deshacer, pero no hay fotografía que devolver, porque la guardada es de otros alumnos: se reparte de nuevo sobre la grilla restaurada. Las regeneraciones anteriores salen de la pila.
5. **Regenerar no pide réplicas:** son las de la predicción. La app antigua las preguntaba porque la hoja PREDICCION no las dice.
6. **Las reservas siguen en `excluidas`,** con motivo `asignatura`, que es donde ya salían cuando hay hoja de asignaturas. La página del horario las lista desde ahí. Aceptado en el plan.
7. **La segunda fila de un bloque repetido queda vacía, no se borra** (sin Día ni Bloque, como una fila saltada): así la fila de una clase en el escenario es la de la planilla. Su sigla y profesor del diccionario se conservan.
8. **`intercambio`** solo entre clases de `clases_movibles_de_sala`, que son las que usa el diagnóstico de distribución: sin réplica, sin A3 y en salas de capacidad conocida. En otras, la réplica o la marca A3 quedarían en la clase equivocada.
9. **`verificado` es `None` al agregar,** como en la app antigua cuando no se verificó antes.
10. **`puedeInvertir` es falso si invertir no cambia nada.** La app antigua ofrece el botón cuando cátedra y taller tienen profesores distintos, pero `invertirProfesores` solo actúa si las celdas dicen «A, B». Con un profesor por clase, la API responde `no_se_puede_invertir` en vez de no hacer nada.
11. **`PATCH …/configuracion` y `POST …/prediccion`** devuelven también `edicion`, porque los dos cambian cuánto se puede deshacer.

### Preguntas para el equipo
1. Un texto que no es clase ni reserva («CLAVE PROTEGIDA», «ABC12») en una fila de un bloque repetido, y una clase en la misma sala de la otra. La decisión 2 solo nombra clases y reservas. Propuesta, ya aplicada: también ocupa la sala y vale la primera, con aviso, porque para las salas libres esa celda está ocupada.
2. Crear un paralelo que no está en CursosYProfes (R-ASG-05) no está en ninguna ficha. Hoy `agregar` lo rechaza, como `pfAgregarClase_`. ¿Se necesita en la web? ¿En qué sesión?

### Ya abiertas que tocan esta sesión
- Agregar una clase no revisa la clave protegida ni si el profesor está ocupado (specs/movimientos-confirmados, pregunta 4, Ignacio). No se agregó la regla.
- Con una sola réplica en la columna equivocada, eliminar una reserva de la sala réplica: specs/reservas-bloqueo, pregunta 6.

## Criterios de aceptación
1. Dado el escenario B con predicción, cuando se aplica un cambio de cada tipo y se deshacen todos, entonces la grilla, la fotografía, la configuración y los pendientes son los del comienzo, también si el servidor se reinicia entre medio.
2. Dado ese escenario, cuando se mueve una clase, entonces el resumen es el `despues` de `/simular` y el de importar la planilla ya movida.
3. Dado un destino con el profesor ocupado, en clave protegida o sin salas para todo el laboratorio, cuando se mueve, entonces 422 con `ocupado`, `clave_protegida` o `sin_sala_libre`, y nada cambia.
4. Dada la versión 3, cuando llega un cambio con `version: 2`, entonces 409 con la versión actual y nada cambia.
5. Dado un paralelo al que se le elimina la última clase, cuando se pide la vigencia, entonces la fotografía está al día; al deshacer, también.
6. Dada una predicción nueva con cambios pendientes, cuando se deshace el último, entonces la fotografía es la de repartir a los alumnos nuevos sobre la grilla restaurada.
7. Dado un archivo con un bloque en dos filas, cuando se importa, entonces la grilla tiene una sola fila para ese bloque y las salas de las dos filas salen ocupadas en `/salas-libres`.
8. **Caso límite:** dada una reserva en la primera fila y una clase en la misma sala de la segunda, cuando se importa, entonces queda la reserva y la clase sale en el informe con `sala_doble` y su celda original.
9. Dada una planilla sin hoja de asignaturas y con una reserva, cuando se crea el escenario, entonces la reserva no está entre las clases y borrarla no desactualiza la fotografía.

## Verificación de punta a punta
- `cd backend && .venv/Scripts/python -m pytest tests/test_escenario_edicion.py tests/test_importacion_bloque_repetido.py`.
- Con uvicorn: importar `fixtures/importacion-a/planilla.xlsx`, predecir, mover una clase y deshacer (comandos en `backend/CLAUDE.md`).

## Entrega
- **Archivos:** `backend/app/escenarios/{ediciones,rutas_ediciones}.py` (nuevos), el resto de `app/escenarios/`, `app/importacion/horarios.py`, `motor/catalogo/{modo,construccion}.py`, `motor/diagnosticos/fuera.py` y `motor/cambios/nuevo.py`.
- **Pruebas:** `pytest`, 1645 pasan y 1 se salta (la copia real, solo en local). Antes, 1593. Cambiaron cuatro expectativas de la API y de la importación, ninguna de paridad: la configuración guardada, el número de formato, dónde queda la clase de la fila repetida de `importacion-a` y una sugerencia de sala propia que ya no sale, porque proponía una sala ocupada en la otra fila del bloque.
- **Con uvicorn** (Windows, Python 3.12): importar, predecir, mover y deshacer sobre `importacion-a`, en menos de 0,5 s cada uno.
- **Tiempos con 675 alumnos inventados y 20 réplicas** (13.500 simulados, 5 asignaturas): predecir 4,8 s, mover 5,1 a 5,3 s, marcar A3 0,9 s, deshacer 1,1 s. El archivo pasa de 809 KB a 1.860 KB con seis movimientos, unos 175 KB cada uno.
- **Límites conocidos:** mover reparte a todos y tarda lo mismo que repartir (Rendimiento, D2). La pila no tiene tope: el archivo crece con cada cambio que reparte.

## Revisión

Hecha el 2026-12-17 en otro chat (`docs/progreso/2026-12-17-13c-revision.md`). Miró solo el cambio, los originales (`pfAgregarClase_`, `pfRegenerarFotografia_`, `generarFotografia`, `elegirClase` y `deshacerUltimo`) y el criterio de cierre de la ficha.

**Corregido**
- **H1 (grave). Unir un bloque en dos filas podía perder clases.** El lector del XLSX recorta las celdas vacías del final de cada fila. Si la fila repetida terminaba antes que las 5 celdas de su última sala (una reserva, o una clase sin Est.), `_unir_repetidas` reemplazaba 5 celdas de la primera fila por menos, y todo lo que estaba a la derecha se corría: las clases de las otras salas, la disponibilidad, la sigla y el profesor. No salía ningún aviso. Ahora copia siempre las 5. Prueba: `test_una_fila_repetida_mas_corta_que_su_sala_no_corre_las_demas`, que falla sin el arreglo.

**Comprobado, sin cambios**
- **Mover usa siempre `"v07"`:** el único llamado a `mover_clase` en `app/` es el de `ediciones._mover`, con `modo="v07"` fijo y sin `excepcion`. Un `modo` en el pedido es un 422.
- **La excepción de la clave protegida no se acepta:** `excepcion` completa (`autorizadoPor`, `fecha`, `motivo`) o nula, dentro del cambio o junto a `version`, y también `confirmar`, dan 422. Sin ella, el destino protegido da `clave_protegida` y la versión no sube.
- **Un bloque en dos filas, con H1 corregido:** 150 planillas inventadas al azar, con el bloque en dos o tres filas de distinto largo. Cada clase y cada reserva queda en su sala de la primera fila o sale en el informe con `sala_doble`; las filas repetidas quedan sin Día, Bloque ni salas.
- **Paridad:** ningún archivo de `tools/` (tampoco `tools/paridad/esperados/`), `legacy/` ni `fixtures/` cambia. Las expectativas que cambiaron son de la API y de la importación.

**Observación, sin corrección**
- O1. `agregar` deja poner una clase en un bloque de clave protegida (200, sin aviso). Es el comportamiento antiguo y sigue abierto (specs/movimientos-confirmados, pregunta 4, Ignacio). Mientras no se responda, agregar ahí y eliminar la clase de origen da lo mismo que el movimiento que `mover` bloquea.
