# diagnosticos-edicion — planilla inventada para editar desde Diagnósticos (Sesión 16f3)

`planilla.xlsx` es la planilla **inventada** de `diagnosticos-demo` con algo que aplicar en la pantalla Diagnósticos. Ningún dato es real. La genera `generar.py`, que parte de `../diagnosticos-demo/generar.py`:

```
backend/.venv/bin/python fixtures/diagnosticos-edicion/generar.py
```

Uso: specs/interfaz-diagnosticos-edicion («Verificación de punta a punta»). Ninguna prueba automática la lee. Los cambios piden la fotografía: genera la predicción después de importarla.

## Qué agrega a diagnosticos-demo
- **Sala propia:** `BBB2002-02` (25 est.) en la sala del pool en Vi 1 - 2, con IBC 2-C libre: «Cambiar a IBC 2-C».
- **Distribución:** LAB 1 pasa a capacidad 60. En Lu 13 - 14, `AAA1001-02` (55 en IBC 2-C, de 40) y `KKK1101-01` (20 en LAB 1) pueden intercambiar sus salas: el sobrecupo baja de 15 a 0.
- Fuera de la planilla y la reserva siguen como en `diagnosticos-demo`.
