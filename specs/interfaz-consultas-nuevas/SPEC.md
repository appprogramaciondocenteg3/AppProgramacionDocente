# SPEC — interfaz-consultas-nuevas: el panel y el detalle con las consultas de la 13e

## Encargo
- Funcionalidad y responsable: el panel de diagnóstico, las salas del bloque, el detalle de una clase y la predicción usan los datos que entregó la 13e y dejan los textos de «mientras tanto». Equipo con Claude Code.
- Sesión: **16c4 · El panel y el detalle con las consultas nuevas** (`docs/sesiones/16c4.md`). Tipo: interfaz (`frontend/`).
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación mira el panel del horario para decidir qué corregir. Hasta ahora veía solo 10 pares de choques («puede haber otros»), el sobrecupo en total sin saber de qué clases, «No disponible» en una réplica vacía y un 0 que podía ser falta de datos. Ahora ve la lista completa, cada clase con sobrecupo con su salto, la réplica dicha como tal y «sin datos» cuando la planilla no trae lo que el control necesita.
- Estado: acordada (plan aprobado el 2026-12-18). Lo marcado [PROP] es propuesta de esta sesión.
- Fecha y resultado de la revisión: 2026-12-18, sin hallazgos que corregir; dos observaciones. Ver «Revisión».

## Comportamiento actual y cambio solicitado
- [OBS] `pintarDetalleResumen`, `pintarDetalleBloque` y `pintarDetalleClase` (PF_App.html) calculaban en el navegador lo que aquí pide la API (13e, specs/consultas-interfaz). La ventana de parámetros de la app antigua tiene «Valores por defecto» (`obtenerValoresPorDefectoPrediccion`).
- **Cambia:** solo `frontend/`. Sin pantallas nuevas, sin cálculo en el navegador y sin tocar `backend/`.
- **Fuera:** mover (16d), «Asignar» y agregar (16e), lo de la 16f2 (modo Combinación, A3 repetida, choques de malla de la clase, Génesis libres, «Alumnos con clase») y lo de la lista lateral que usa los mismos campos («Marcar planta» y «Marcar agregados», bloques rayados del profesor marcado, grupos Génesis/Propias: 16i y lista; ver «Para las siguientes» de la ficha).

## Datos e interfaces

### Unidades
| Dato | De dónde | Unidad |
|---|---|---|
| Pares con choque (`pares[].alumnos`, `pares[].bloques[].alumnos`) | `GET …/choques/pares` | **Alumnos simulados: se dividen por `replicas`**, una vez, en `PanelDiagnostico.pares` |
| Choques por bloque | `POST …/choques` | Alumnos simulados, como antes |
| `sobrecupoPorClase[].est`, `.faltan`; `sobrecupo.alumnos` | `GET …/diagnosticos` | Matrícula de la planilla (Est.): **no se divide** |
| `sobrecupoPorClase[].capacidad` | `GET …/diagnosticos` | Cupos de la sala: no se divide |
| `catalogo.entradas[].est` | `GET /escenarios/{id}` | Matrícula: no se divide |
| `parametrosPorDefecto` | `GET …/prediccion` | Parámetros, tal cual |

Ejemplo (`fixtures/diagnosticos-demo`, 20 réplicas): `sobrecupoPorClase = [{paralelo: "AAA1001-02", bloque: 6, est: 55, capacidad: 40, faltan: 15, …}]` se ve como «AAA1001-02 · Lunes 13 - 14 · faltan 15 / IBC 2-C: Est. 55, capacidad 40», y «faltan 15 puestos en total». Las pruebas usan R = 7: 21 alumnos simulados de un par se ven como «3».

### Qué se usa de la 13e
| Punto 13e | Dónde se ve |
|---|---|
| 1 `choques/pares` | Panel: «Choques entre clases · N», todos; diez a la vista y «Ver los N pares restantes». Un par de dos cursos de servicio lleva la etiqueta «cursos de servicio» |
| 2 `sobrecupoPorClase` | Panel: «Sala con sobrecupo», una línea por clase con salto (`ir`), la sala sale de `catalogo.entradas` por fila y columna |
| 3 `entradas[].est` | Salas del bloque («Est. N» junto a la clase) y ficha de la clase («Matrícula de la planilla (Est.)», solo si la celda lo trae) |
| 4 `salas[].replicaDe` | Salas del bloque: «Réplica de <sala real>» en vez de «No disponible» |
| 5 `hayDatos` | Panel: `capacidades` → sobrecupo, `disponibilidad` → profesor no disponible, `horasMallas` → horas que faltan. Con `false`, «· sin datos» y el porqué, en vez de «· 0» |
| 6 `salas[].genesis` | Salas del bloque («Génesis» en vez de «se pide») y ficha («· Génesis» junto a la sala) |
| 7 `profesores[].tipo` y 8 `noPuede` | Ficha: bajo el profesor, «planta» o «agregado» y «no puede en Lunes 1 - 2, …» |
| 9 `destinos: false` | `EscenarioService.analizar` siempre lo envía: el detalle no usa los destinos |
| 10 `parametrosPorDefecto` | Predicción: botón «Valores por defecto» junto a «Generar predicción» |

| Pieza | Archivo |
|---|---|
| Tipos y validación | `escenario/interfaces/escenario.ts`, `escenario/services/escenario.service.ts` (`pares`, guardas) |
| Pedido de los pares | `horario/services/panel.service.ts` (`pares`, misma condición que los choques) |
| Panel | `horario/components/panel-diagnostico/` |
| Salas del bloque | `horario/components/salas-bloque/`, `horario/utils/salas-bloque.ts` (`real`) |
| Ficha | `horario/components/detalle-clase/` (`quienes`) |
| Predicción | `prediccion/components/formulario-parametros/` (`porDefecto`), `prediccion/pages/prediccion-page/` |

## Funciones antiguas que cubre
`pintarDetalleResumen`, `pintarDetalleBloque` y `pintarDetalleClase` siguen «pendiente» (UI), con lo de esta sesión anotado en su fila; `obtenerValoresPorDefectoPrediccion` pasa a «portada (UI)».

## Reglas y decisiones abiertas
**Obligatorias:** sin cálculo en el navegador (A12); textos importados solo con interpolación; todo con teclado; con la predicción vencida no se muestran choques.

**Propuestas [PROP]:**
- **Diez pares a la vista y un botón para el resto.** La lista puede tener cientos (293 en la prueba de la 13e). El botón alterna con «Ver solo los 10 con más alumnos» y lleva `aria-expanded`: no desaparece, así el foco no se pierde.
- **El 409 de los pares con la predicción vencida no es una falla:** ya lo explica el mensaje de los choques; no se muestra error ni «Reintentar».
- **«Todos los bloques con choque» se queda:** sirve para ir a las salas del bloque. Su texto ya no dice que faltan los pares de servicio.
- **La ficha no dice «faltan N puestos»** (el V4 sí): el detalle no pide los diagnósticos y restar Est. y capacidad sería cálculo. Se ve en el panel, con salto a la clase.
- **Sin Est. en la celda, la ficha no muestra la fila** (no «0» ni «sin datos»).
- **Tipo y «no puede» bajo el profesor,** solo de quien tenga algo que decir; con varios profesores, con su nombre. El detalle no recibe `hayDatos`: sin columnas de disponibilidad, `noPuede` llega vacío y no se dice nada. Que el profesor no pueda en el bloque de la clase ya lo dice el análisis (advertencia de la API).
- **«Valores por defecto» no genera:** pone los valores en el formulario; se generan con «Generar predicción». Mientras genera, no hace nada (`aria-disabled`).

### Preguntas para el equipo
Ninguna nueva.

## Criterios de aceptación
1. Dado un escenario con predicción y 12 pares, cuando se abre el panel, entonces dice «Choques entre clases · 12», muestra 10 y «Ver los 2 pares restantes» los muestra todos, con las cifras divididas por las réplicas.
2. Dado un par de dos cursos de servicio, entonces sale en la lista con «cursos de servicio».
3. Dadas dos clases con sobrecupo, entonces cada una sale con su Est., capacidad y faltan, sin dividir, y su salto abre esa clase en ese bloque.
4. Dada una planilla sin disponibilidad, sin horas en MALLAS y sin capacidades, entonces los tres controles dicen «sin datos» y por qué, y ninguno «· 0».
5. Dada una réplica vacía, entonces las salas del bloque dicen «Réplica de IBC 2-C».
6. Dada una clase con Est. 41 en una sala Génesis y un profesor agregado que no puede en dos bloques, entonces la ficha lo dice; y el análisis se pide con `destinos: false`.
7. Dados parámetros guardados distintos de los por defecto, cuando se pulsa «Valores por defecto», entonces el formulario muestra los de la API, no sale ningún pedido, y al generar se envían esos.
8. Con la predicción vencida, los pares responden 409 y el panel no muestra error ni choques.

## Verificación de punta a punta
- `cd frontend && npm test -- --watch=false` y `npm run build`.
- `app.sitio` con la interfaz compilada y `ESCENARIOS_DIR` en una carpeta temporal; `fixtures/importacion-a` y `fixtures/diagnosticos-demo` importadas, sin y con predicción; recorrido en Chromium a 1440×900, 1366×768 y 390 px: panel, salas del bloque, detalle (desde un par) y predicción. Capturas en `capturas/`, junto a las del V4 a los mismos anchos.

## Entrega
- `npm test -- --watch=false`: 337 pruebas pasan (331 en `main`; 6 más: 2 del panel, 2 del detalle y 2 de la predicción; en el panel, dos pruebas que miraban los 10 de `choquesTop` y «solo cursos de servicio» se reescribieron para la lista completa, y las demás se ajustaron a los campos nuevos y al pedido de pares). `npm run build`, bien.
- Recorrido: sin errores de consola; el cuerpo de `/analisis` lleva `"destinos": false`; las cifras coinciden con el JSON de la API (par «1 con choque» con 20 réplicas; sobrecupo «faltan 15», Est. 55). «Sin datos» no se pudo ver con los fixtures (todos traen los datos): lo cubre la prueba 4.
- Comparación con el V4 (`capturas/`): el panel sigue su orden (choques, «Otros controles» plegados con su cifra, nota a Diagnósticos); las salas del bloque, su lista de sala, tipo y capacidad con la clase y su Est.; la ficha, sus filas («Matrícula de la planilla (Est.)»). Diferencias: el V4 no tiene «Ver los N pares restantes» (su demo tiene dos), ni «sin datos», ni «faltan N puestos» fuera de la ficha; la ficha no lo muestra ([PROP] arriba).
- Revisión independiente: hecha el 2026-12-18. Ver «Revisión».

## Revisión

Hecha el 2026-12-18 en otro chat (`docs/progreso/2026-12-18-16c4-revision.md`). Miró solo el cambio, el mockup V4 y el criterio de cierre de la ficha, con tres preguntas: la unidad de cada cifra, «faltan datos» frente a un 0, y si algo se calcula en el navegador. No encontró nada que corregir: el código no cambia.

**Comprobado, sin cambios**
- **Cada cifra usa la unidad de specs/consultas-interfaz.** Se dividen por `replicas` solo `pares[].alumnos` y `pares[].bloques[].alumnos`, una vez, en `PanelDiagnostico.pares` (los choques por bloque, como antes, en `bloques`). No se dividen `entradas[].est` (salas del bloque y ficha), `sobrecupoPorClase[].est`, `.capacidad` y `.faltan`, ni `sobrecupo.alumnos`. Por HTTP, con `fixtures/importacion-a` y `fixtures/diagnosticos-demo` a 20 réplicas: `choques/pares` dividido por R es `choquesTop` par por par (2 y 1 en `diagnosticos-demo`), y `sobrecupoPorClase` da `AAA1001-02`, bloque 6, Est. 55, capacidad 40, faltan 15, lo mismo que la captura `1440-panel-sobrecupo.png`. Las pruebas usan R = 7, donde un número sin dividir no pasaría.
- **«Faltan datos» no se ve como un 0.** Los tres controles que dependen de la planilla (sobrecupo, profesor no disponible, horas que faltan) miran `hayDatos` antes de escribir «· 0»; la nota de «no revisa N salas» solo sale con `capacidades`. En la ficha, sin Est. no hay fila, y sin columnas de disponibilidad `noPuede` llega vacío y no se dice nada. La sesión no pudo verlo en el navegador; la revisión sí: el escenario B sin columnas de disponibilidad ni capacidades (la grilla de `test_5_hay_datos`), importado en `app.sitio` y abierto en Chromium a 1440×900, muestra los tres «· sin datos» con su motivo, ningún «· 0» salvo «Clases en clave protegida» (que no depende de la planilla), y la consola sin errores.
- **Nada se calcula en el navegador.** Lo único que se hace con las cifras es dividir por las réplicas (la regla del proyecto) y el ancho del medidor. El sobrecupo por clase, `faltan`, el tipo del profesor, `noPuede`, Génesis y la réplica vienen de la API; el navegador solo busca la sala o el profesor por fila, columna o nombre y da formato (`nombreBloque`, `cifra`). La ficha no resta Est. y capacidad ([PROP] de arriba). «Valores por defecto» pone `parametrosPorDefecto` tal cual.
- **Criterio de cierre:** `npm test -- --watch=false`, 337 pasan; `npm run build`, bien; `python3 tools/revisar_documentos.py`, sin nada por corregir. Capturas a los tres anchos junto al V4: el panel sigue su orden y sus etiquetas.

**Observaciones, sin corrección**
- O1. Si `choques` dice que la predicción está al día y `choques/pares` responde después con el 409 (otra pestaña generó o cambió algo entre los dos pedidos), el panel queda en «Buscando los pares de clases con choque…» sin error ni «Reintentar»: `fallaPares` calla ese 409 a propósito. Es una carrera poco probable y se arregla recargando; si la 16f2 toca ese pedido, conviene que ese caso diga que la predicción cambió.
- O2. Los pares dicen «N con choque» y el V4 «N alumnos»: viene de la 16c2, no de este cambio.

### Revisión de planificación (2026-12-18)

Segunda lectura, después de fusionar (`docs/progreso/2026-12-18-planificacion.md`). Una corrección:

- **P1 (alta, corregida). Generar desde la pantalla Predicción fallaba con el servidor real.** `esPrediccionGuardada` pasó a exigir `parametrosPorDefecto`, que la API entregaba en `GET …/prediccion` y no en el `POST`: la predicción se generaba y se guardaba, pero la pantalla decía «El servidor respondió algo que esta pantalla no reconoce», y el segundo intento daba 409. Las pruebas no lo veían porque sus respuestas del `POST` están escritas a mano con ese campo, y el recorrido de la sesión no generó desde esa pantalla. Corregido en la API, que ahora lo entrega también en el `POST` (`backend/app/escenarios/rutas.py`), con una prueba que exige que el `POST` traiga todo lo del `GET` (`backend/tests/test_consultas_interfaz.py`). Reproducido antes y comprobado después en un navegador, con `fixtures/importacion-a`.

Sin corregir, para la 16f2 (su ficha): el salto de una línea de sobrecupo abre la primera clase del paralelo en ese bloque, que puede no ser la de esa sala si la clase ocupa dos; con la predicción vencida, `choques/pares` se vuelve a pedir y responde 409 cada vez que el panel vuelve a verse; y la pantalla Diagnósticos conserva tres textos de «mientras tanto» que los puntos 2 y 5 de la 13e ya permiten cambiar. Para el equipo (`docs/PREGUNTAS.md`): la ficha no dice «faltan N puestos» ni distingue «no puede en…» de «no hay datos», y la fila de una réplica muestra el Est. de la sala real.
