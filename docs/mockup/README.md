# Mockups de la interfaz

Maquetas navegables de la app de horarios. Cada una es un solo archivo HTML que se abre con doble clic, sin servidor ni conexión. **Todos los datos son inventados**: ninguna asignatura, sala o persona existe.

| Archivo | Qué es | Estado |
|---|---|---|
| `index.html` | **V4.** Junta lo mejor de la V2 y la V3 y corrige lo que chocaba con las reglas del proyecto | **Diseño de referencia del frontend** (decisión del equipo, 2026-12-16). Los cambios que vengan después serán ajustes menores |
| `v2.html` | V2. Primera versión navegable, hecha sobre el mockup original del equipo | Se conserva para comparar |
| `v3.html` | V3. Propuesta del equipo hecha sobre la V2: marco nuevo, paneles, panel de diagnóstico, arrastrar y soltar | Se conserva para comparar |

## Para qué sirve el V4 y para qué no

Sirve para decidir **cómo se ve y cómo se usa** la app: colores, letra, orden de la pantalla, qué muestra cada panel y qué pasa al pulsar cada cosa. Los colores y medidas están al comienzo del archivo, en `:root`.

No sirve como especificación de reglas ni como código:

- **Sus cálculos son una simplificación** hecha para que la maqueta responda. Las reglas están en `docs/HANDOFF.md` y los datos reales los entrega la API (`specs/escenario` y `specs/escenario-consultas`).
- **Su JavaScript no se copia a Angular.** El frontend no calcula nada (ARQUITECTURA A12): pide las cifras, los choques, las sugerencias y la verificación al servidor.
- La «verificación» de un destino es un temporizador y los «alumnos reubicados» son una cifra ilustrativa.

## Qué trae el V4

- **Una sola franja de cifras** arriba: el escenario, las cinco cifras (cada una se puede pulsar para ver qué significa), el estado de la fotografía, los cambios sin guardar, Deshacer y Guardar.
- **Semana que cabe en la pantalla.** En la vista Compacta los siete bloques se reparten el alto disponible; la vista Detallada muestra nombre, profesor y sala de cada clase. «Ampliar» oculta la cabecera y los paneles. Los dos paneles laterales se pueden plegar.
- **Panel derecho con tres usos:** sin nada elegido, el diagnóstico de todo el escenario (choques ordenados por alumnos, con salto a la clase, y otros controles); con una clase elegida, su ficha; con un bloque elegido, las salas de ese bloque.
- **Mover y asignar una clase:** cada destino muestra cuántos alumnos con choque quedarían (≈ estimado, ✓ verificado), los destinos sugeridos, la comparación antes y después, las dos formas de reasignar a los alumnos, la sala de destino y los avisos (profesor no disponible, clave protegida, sala que no alcanza).
- **Estados que la app real tiene que resolver:** sin predicción, fotografía desactualizada, otra persona guardó antes (conflicto de versión), rol de solo lectura y rol editor. Se activan desde «Ayuda».
- **Celular:** un día a la vez, filtros en un panel y las acciones abajo.

## Dónde el V4 se aparta de la V3, y por qué

| En la V3 | En el V4 | Motivo |
|---|---|---|
| Mover o deshacer marcaba la predicción como desactualizada | Mover no la desactualiza | R-VIG-02: los bloques no entran en la huella de la fotografía. Se desactualiza si cambia la predicción, la lista de paralelos o la configuración |
| Un destino sin capacidad quedaba bloqueado | Es un aviso; se puede aplicar igual | R-MOV-07 (comportamiento observado): la app actual ordena las salas, no bloquea |
| La capacidad se comparaba con los alumnos simulados | Se compara con la matrícula de la planilla (Est.) | Es la unidad que usa la app actual; los alumnos de la predicción se muestran aparte |
| Marcaba choques con clases ocultas por el filtro | En la semana, el choque se marca entre las clases visibles; el panel de diagnóstico lista los de todo el escenario | Así funciona la app actual (R-UI-01, R-UI-02). Queda como decisión del equipo |
| Cifras con punto decimal («−0.12») | Un decimal, coma decimal y «≈0» | R-MET-07, lo que ya hace `cifra` en el frontend |
| Elegido casi igual al no elegido en los filtros | Relleno verde oscuro | Contraste |

## Dónde la app manda sobre el V4

El V4 se hizo antes de que existieran la lista lateral y el detalle (Sesión 16c) y las reglas de la RC2. En estos puntos vale lo que ya está en la app, y el mockup no se corrige por ahora:

- **Rótulos de bloque:** la app muestra «1 - 2» con sus horas; el V4, solo las horas.
- **Ancho en que se pliegan los paneles:** 1280 px en la app; 1100 en el V4.
- **Motivo de la clave protegida:** el V4 lo pide como obligatorio; en la API es opcional y está preguntado a Ignacio (`docs/PREGUNTAS.md`, SPEC movimientos-confirmados 1).
- **Avisos de la importación y celdas excluidas:** la app los muestra en la página del horario; el V4 no los trae.

## Qué quedó fuera

No están en el V4 ni en ninguna sesión de la hoja de ruta. Si el equipo los quiere, cada uno es una sesión nueva después de «Mover una clase» (16d):

- **Arrastrar y soltar.** Duplica el modo mover y necesita su propia solución de teclado y de celular.
- **Rehacer.** No existe en la app actual ni en el motor (R-GUA-01 solo define deshacer).
- **Vistas favoritas, paneles de ancho ajustable y copia local del estado.**
- **Comparar dos escenarios** e **historial permanente de cambios.** Dependen de una respuesta de Ignacio.
- **Modo Combinación** y las pantallas Diagnósticos y Profesores: se diseñan en sus sesiones (16f y 16i).

## Preguntas que dejó el mockup

Están en `docs/PREGUNTAS.md` (MOCKUP 1 a 6).

## Cómo se comprobó

Recorrido automático con Playwright a 1920×1080, 1440×900, 1366×768, 1000×800 y 390×800: importar (también con una planilla que detiene la carga), predicción (también con un parámetro inválido), semana sin predicción, filtros, las dos vistas, «Ampliar», salto desde un choque, mover con verificación, profesor no disponible, clave protegida con motivo, asignar una hora que falta, conflicto de versión, deshacer, guardar, salas de un bloque, pestañas Profesores y Salas, fotografía desactualizada y los tres roles. Sin errores de página y sin desborde horizontal.

Los siete bloques se ven sin desplazarse con un semestre elegido en todos los tamaños de escritorio; con todos los semestres a la vez, desde 1440×900, y a 1366×768 usando «Ampliar».

El archivo no usa `innerHTML`: todo se arma con nodos y texto.
