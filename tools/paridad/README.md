# tools/paridad/ — resultados esperados del código antiguo

Las funciones del motor antiguo (`PF_Todo.gs`, módulos PF_Indice, PF_Metricas, PF_Recursos y PF_Delta) son JavaScript puro, sin APIs de Google. Un script en Node lee `legacy/apps-script-2026-12-07/PF_Todo.gs` y lo evalúa tal cual (no lo copia ni lo edita), lo ejecuta sobre los escenarios de `fixtures/` y guarda sus salidas en `fixtures/esperados/*.json`. Las pruebas de `backend/tests/` comparan la salida de Python con esos archivos y exigen igualdad exacta.

Reemplaza al anexo `claude/motor-referencia-pf.js` que cita el HANDOFF, que falta en el repositorio (ver `docs/PROGRESO.md`).

## Comando

```
node tools/paridad/generar_esperados.mjs
```

Termina con código 0 solo si todo calza:
- G-01: `mulberry32(12345)` da los tres valores del HANDOFF.
- `runTestsPF` responde «TODO OK (293 comprobaciones)» (V-17: la bitácora decía 153).
- El escenario B reconstruido (`fixtures/escenario-prueba-B.json`) da, en el código antiguo, los resultados de HANDOFF v2, «Pruebas doradas» (G-04 a G-12).

Solo si todo calza, escribe los resultados esperados (un caso por línea):

| Archivo | Contenido |
|---|---|
| `fixtures/esperados/unidades.json` | `mulberry32` con varias semillas, barajado, normalización de paralelos, asignaturas y días, formato de números y 212 casos de ventanas y choques |
| `fixtures/esperados/escenario-B.json` | Catálogo, recursos, fotografía (PF1) y resumen con y sin mejora local, conflictos, cada movimiento posible con sus deltas y reubicaciones, las sugerencias completas de cada bloque de cada paralelo (con y sin reubicar), salas libres y el reparto completo tras mover (V-08) |

Volver a correr el comando debe dar los mismos archivos (`git diff --exit-code fixtures/esperados`).

## Archivos

- `legacy.mjs`: carga `PF_Todo.gs` en un contexto `vm` de Node y entrega sus funciones globales.
- `escenario.mjs`: convierte un escenario en formato neutro (`fixtures/*.json`) en la grilla y la matriz de PREDICCION del código antiguo, y ejecuta su motor.
- `esperados.mjs`: arma los resultados esperados de cada caso, con su entrada y su salida.
- `generar_esperados.mjs`: el comando de arriba.
