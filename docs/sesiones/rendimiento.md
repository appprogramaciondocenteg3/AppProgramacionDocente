# Rendimiento · Mover y verificar más rápido

- **Tipo:** Operación. **Carril:** Libre. **Módulo:** `backend/motor/` (`fotografia/asignacion.py`, `movimientos/`, `cambios/`).
- **Depende de:** nada. Puede ir en paralelo con las sesiones de `backend/app/` y de interfaz; no con otra que toque esos módulos del motor.
- **Lee antes:** `backend/CLAUDE.md`; ARQUITECTURA A17 y A10; specs/movimientos («Rendimiento»: dónde se va el tiempo), specs/cambios («Rendimiento») y specs/escenario-consultas (H4 de su revisión); specs/consultas-mover (los tiempos medidos); HANDOFF §5.6 (lo que la paridad exige reproducir).

## Encargo

**Decisión del equipo (2026-12-21, ARQUITECTURA A17):** la estimación no se duplica en TypeScript; todo el cálculo sigue en Python y se optimiza. SPEC en `specs/rendimiento/`.

Hoy, con todos los alumnos simulados (unos 26 000), mover una clase tarda unos 5 s y verificar un destino 11 a 12 s; «Verificar todos» repite la verificación en cada destino. Reubicando, el 84 % del tiempo está en `asignar_alumno` (la mejora local, sobre todo `ventana_dia`).

- **Primero mide**, con un escenario inventado de ese tamaño, dónde se va el tiempo en mover, en verificar un destino y en las sugerencias; anótalo en el SPEC antes de cambiar nada.
- **Optimiza sin cambiar ningún resultado:** el mismo orden de recorrido, la misma aritmética y los mismos desempates. Ideas que ya están anotadas: evitar trabajo repetido en `asignar_alumno`, no repartir dos veces, repartir la verificación de varios destinos en paralelo. Decide en el SPEC cuáles valen la pena con la medición.
- **Los dos modos:** el antiguo y los corregidos (`modoNormalizacion`, `modoVentanas`, V-07) siguen dando lo mismo que antes, cada uno.

**Cierre:** todas las pruebas, incluidas las de paridad, sin cambios; ningún archivo de `tools/paridad/esperados/` cambia; la medición de antes y después, en el SPEC y en la entrada de `docs/progreso/`, con la máquina en que se midió.

**Fuera de alcance:** `frontend/`; cambiar qué se calcula o cuándo lo pide la pantalla; responder antes y avisar al terminar (specs/despliegue, pregunta 4).

## Qué dejó

- **Estado:** hecha y revisada (2026-12-21); la revisión no corrigió nada y dejó tres observaciones en el SPEC. SPEC en `specs/rendimiento/`, con la medición de antes y después, el desglose y qué ideas valieron la pena; el script `specs/rendimiento/medir.py` la repite e imprime una huella de cada resultado.
- **Tiempos** (26 000 alumnos simulados, solo el motor, contenedor Linux con Xeon 2,30 GHz y Python 3.13.18; modo antiguo, el corregido es igual): mover **7,8 → 2,3 s**, verificar un destino **14,6 → 5,1 s** (2,5 s con `antes=`), sugerencias reubicando **3,7 → 1,1 s**, un reparto completo **6,7 → 1,8 s**. Mismas huellas en los dos modos: ningún resultado cambia.
- **Cómo:** vía rápida para conteos `int` en la mejora local (`fotografia/enteros.py`: la ventana de cada día sin las comprobaciones de tipos de JS y solo de los días tocados), memo por reparto de las ranuras y casillas de cada paralelo (`asignar_alumno(memo=nuevo_memo())`), y en `aplicar_movimiento` el memo, la asignatura de cada paralelo una vez y los histogramas reordenados solo cuando entra o sale una casilla. Ante cualquier dato raro, la función de antes. `mover_clase` ya no arma dos resúmenes completos para leer «alumnos con choque».
- **Nuevo:** `verificar_destino(..., antes=…)`, como `simular_destino`: si quien llama ya tiene el resumen de repartir la grilla de ahora, reparte una vez y no dos. Módulos nuevos `fotografia/enteros.py` y `fotografia/lectura.py` (salieron de `asignacion.py`, que pasaba de 400 líneas).
- **Verificación:** `pytest` 1 959 pasan y 1 se salta (antes 1 918); 35 nuevas en `tests/test_rendimiento.py`, que comparan cada vía rápida con la general en los dos modos. Esperados regenerados sin cambios. El diferencial de la Sesión 10 contra Node: 11 301 llamadas iguales.

## Para las siguientes

- **Para una sesión de `backend/app/` (la que tome `/simular`):** `/simular` con «repartir» reparte dos veces; el primer reparto («antes») es el mismo para todos los destinos mientras la grilla no cambie. Si el escenario guarda `simulacion_completa(e.grilla, …)["resumen"]` de su versión y lo pasa a `verificar_destino(antes=…)`, verificar baja de 5,1 a 2,5 s con el mismo resultado (`tests/test_rendimiento.py`, la última prueba). SPEC, pregunta 1.
- **Para quien toque `motor/metricas/` o `motor/resumen/`:** con el reparto ya rápido, `estado_desde_fotografia` (0,44 s) y `armar_resumen` (0,30 s, sobre todo `choques_principales`) son la cuarta parte o más de mover y verificar. La misma técnica (vía rápida para `int` con la general de respaldo y una prueba que compare las dos) los bajaría. SPEC, idea 4.
- **Para cualquier sesión del motor que reparta alumnos:** usa `asignar_alumno(..., memo=nuevo_memo())` con un memo por `bloques_por_paralelo`, como `construir_fotografia` y `aplicar_movimiento`. Para comprobar que una optimización no cambia nada, `medir.py` antes y después: las huellas tienen que ser iguales.

## Preguntas que deja

- specs/rendimiento, pregunta 1 (equipo): ¿la API guarda el «antes» de la verificación y lo pasa con `antes=`? No frena.
- specs/rendimiento, pregunta 2 (equipo): ¿«Verificar todos» en paralelo, con procesos, una vez guardado el «antes»? No frena.
