# diagnosticos-demo — planilla inventada para ver la pantalla Diagnósticos (Sesión 16f)

`planilla.xlsx` es la planilla **inventada** de `importacion-a` con lo que a esa le falta para que la pantalla Diagnósticos tenga algo en cada sección. Ningún dato es real. La genera `generar.py`, que parte de `../importacion-a/generar.py` (reproducible: el archivo sale idéntico cada vez):

```
backend/.venv/bin/python fixtures/diagnosticos-demo/generar.py
```

Uso: specs/interfaz-diagnosticos («Verificación de punta a punta»). Ninguna prueba automática la lee.

## Qué agrega a importacion-a
- **Choques de malla:** `AAA1001-02` y `KKK1101-01` (semestre 1 de ICI) en Lu 13 - 14, con alternativa (3 de 4 combinaciones no chocan); `CCC3003-01` y `LLL3303-01` (semestre 3) en Mi 7 - 8, sin alternativa: `CCC3003` tiene un solo paralelo.
- **Sala A3:** pedida por dos clases en Mi 7 - 8 y por una ayudantía en Mi 11 - 12.
- **Sobrecupo:** `AAA1001-02` con 55 en IBC 2-C (capacidad 40): faltan 15 puestos.
- **Profesores fuera de su disponibilidad:** BRUNO DIAZ y EVA LUNA en Mi 7 - 8, porque esa fila trae una fecha en Disponibilidad (caso de importacion-a) y queda vacía.
- Asignaturas `KKK1101` y `LLL3303` en CursosYProfes, Asignaturas2027-1 y MALLAS, y cuatro alumnos que las piden.

Con la predicción por defecto (20 réplicas), `GET …/diagnosticos/malla?a=CCC3003-01&b=LLL3303-01` dice que 2 alumnos llevan ambas y quedan con choque.
