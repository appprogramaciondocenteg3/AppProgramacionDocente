# Rendimiento · Verificación de destinos más rápida

- **Tipo:** Operación. **Módulo:** `fotografia/asignacion.py` o `backend/app/`.
- **Depende de:** nada. Espera la decisión D2 (`docs/PREGUNTAS.md`).

## Encargo

- **Alcance:** «Verificar todos» tarda unos 18 s en Python con 2 000 alumnos. Optimizar `asignar_alumno` (el 84 % del tiempo al reubicar) o repartir la verificación de destinos en paralelo, sin cambiar ningún resultado.
- **Necesita antes (equipo):** D2/V-13. Ignacio sugiere mantener todo en Python y optimizar.
- **Cierre:** todas las pruebas de paridad sin cambios y la medición antes y después en su entrada de `docs/progreso/`.
