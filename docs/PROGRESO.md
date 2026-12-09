# PROGRESO

Registro de cada sesión de trabajo con Claude Code: qué se hizo, qué sigue y qué está bloqueado. La entrada más reciente va arriba. Al empezar una sesión, Claude lee este archivo y `git log` para saber dónde quedó el trabajo.

Formato:

```
## AAAA-MM-DD · integrante · rama
- Hecho: …
- Verificado: (pruebas que corrieron y su resultado)
- Sigue: …
- Bloqueado: … (o «nada»)
```

---

## 2026-12-09 · equipo · main
- Hecho: estructura inicial del repositorio; HANDOFF, INVENTARIO (borrador automático, 537 funciones), CLAUDE.md, plantilla de SPEC, hook que protege legacy/ y skill portar-funcion.
- Verificado: nada todavía (no hay código).
- Sigue:
  1. Crear el tablero en GitHub Projects y llevar a la revisión semanal la decisión de GitHub Pages frente a FastAPI (docs/ARQUITECTURA.md, D1).
  2. Revisar el INVENTARIO: las 42 filas «revisar destino» y las que mezclan lógica con lectura de hojas.
  3. Script de paridad (tools/paridad/) con los datos de prueba de `pfFixture_`.
  4. Prototipo de la semana 1: cargar datos inventados, mostrar la semana y las cifras globales.
- Bloqueado: formato de importación (V-02, V-03 y V-04 del HANDOFF, pendientes con Ignacio).
