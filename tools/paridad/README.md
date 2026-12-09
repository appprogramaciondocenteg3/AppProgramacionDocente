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
- El escenario B reconstruido (`fixtures/escenario-prueba-B.json`) da, en el código antiguo, los resultados de HANDOFF v2, «Pruebas doradas».

## Archivos

- `legacy.mjs`: carga `PF_Todo.gs` en un contexto `vm` de Node y entrega sus funciones globales.
- `generar_esperados.mjs`: el comando de arriba.
