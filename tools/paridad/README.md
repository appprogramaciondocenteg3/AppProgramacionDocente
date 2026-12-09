# tools/paridad/ — resultados esperados del código antiguo

Por construir (PROGRESO.md, «Sigue» 3).

Idea: las funciones del motor antiguo (`PF_Todo.gs`, módulos PF_Indice, PF_Metricas, PF_Recursos y PF_Delta) son JavaScript puro, sin APIs de Google. Un script en Node las carga desde `legacy/` sin modificarlas, las ejecuta sobre los datos de `fixtures/` y guarda sus salidas en `esperados/*.json`. Las pruebas de `backend/tests/` comparan la salida de Python con esos archivos.

- Primer caso: el horario de prueba de `pfFixture_` y `pfMatriculaFixture_` (datos inventados: salas S1 y S2, profesores ANA, BETO y CARLA).
- Después: un escenario inventado más grande, con semilla 12345 y R = 20, para comparar la fotografía PF1 completa.
- Las comprobaciones de `runTestsPF` se portan a pytest como primera batería. Esta copia responde «TODO OK (293 comprobaciones)» según HANDOFF §1; la bitácora dice 153 (V-17): confirmarlo al correr el harness.
- Este harness reemplaza los anexos que cita HANDOFF §0 (`motor-referencia-pf.js` y `escenario-prueba-B.json`), que no se conservaron y se rehacen aquí.
