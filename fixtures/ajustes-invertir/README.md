# ajustes-invertir — planilla inventada para «Invertir cátedra ↔ taller» (Sesión 16j)

`planilla.xlsx` es la planilla **inventada** de `importacion-a` con un paralelo cuyas cátedra y taller tienen profesores distintos. Ningún dato es real. La genera `generar.py`, que parte de `../importacion-a/generar.py`:

```
backend/.venv/bin/python fixtures/ajustes-invertir/generar.py
```

Uso: specs/interfaz-ajustes («Verificación de punta a punta»). Ninguna prueba automática la lee. Invertir pide la fotografía: genera la predicción después de importarla.

## Qué cambia respecto de importacion-a
- Las dos clases de **EEE5005-01** (la cátedra en Ma 3 - 4 y el taller en Mi 5 - 6) dicen «CARLA ROJAS, EVA LUNA», también en CursosYProfes. Con cátedra y taller, la cátedra es de CARLA ROJAS y el taller de EVA LUNA.
- Al abrir cualquiera de las dos, el detalle ofrece «Invertir cátedra ↔ taller»: después la cátedra queda con EVA LUNA y el taller con CARLA ROJAS, y se deshace como los demás cambios.
- Lo demás es igual que en `importacion-a`.
