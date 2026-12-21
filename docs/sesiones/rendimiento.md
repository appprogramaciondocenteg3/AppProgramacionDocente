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

(Al cerrar.)

## Para las siguientes

(Al cerrar.)

## Preguntas que deja

(Al cerrar.)
