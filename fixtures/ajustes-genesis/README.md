# ajustes-genesis — planilla inventada con salas Génesis (Sesión 16j)

`planilla.xlsx` es la planilla **inventada** de `importacion-a` con dos salas marcadas GENESIS en la fila 1. Ningún dato es real. La genera `generar.py`, que parte de `../importacion-a/generar.py`:

```
backend/.venv/bin/python fixtures/ajustes-genesis/generar.py
```

Uso: specs/interfaz-ajustes («Verificación de punta a punta»). Ninguna prueba automática la lee.

## Qué cambia respecto de importacion-a
- **IBC 2-B** (capacidad 40) y **LAB 1** (sin capacidad) llevan la marca `GENESIS`: `salas[].genesis` es verdadero para las dos.
- Se ve en el detalle de una clase en esas salas, en las salas libres al mover o agregar («· Génesis») y en la capa «Génesis libres» de la semana.
- Lo demás, incluido el informe de la importación, es igual que en `importacion-a`.
