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

## 2026-12-09 · Felipe · sesion-1-higiene
- Hecho:
  - Hook de `legacy/` multiplataforma: usa `python3` si funciona y si no `python` (en Windows `python3` era el alias roto de la Store y el hook no bloqueaba nada). Mensaje en UTF-8.
  - Referencias al HANDOFF v2: el INVENTARIO y su generador citaban la numeración de la v1 (§3.x, §9.x). Ahora citan §4.x/§5.x y los vacíos V-xx. También se corrigieron ARQUITECTURA, CLAUDE.md y la skill (§5.6 para paridad; §10 B-01…B-03 para las rarezas).
  - HANDOFF §0, §5 y §11: los anexos `motor-referencia-pf.js` y `escenario-prueba-B.json` no se conservaron; ahora apuntan a `tools/paridad/` y `fixtures/escenario-b/`, que se rehacen en la Sesión 2.
  - `tools/paridad/README.md`: 153 → 293 comprobaciones, citando V-17. Python mínimo: 3.12 o superior.
- Verificado: el hook devuelve código 2 con una ruta en `legacy/` y 0 con una en `docs/`; un Write real en `legacy/` fue bloqueado. No quedan citas a §3.x ni a §9.x en INVENTARIO, ARQUITECTURA ni CLAUDE.md.
- Sigue: Sesión 2, harness de paridad. Cargar `PF_Todo.gs` en Node sin modificarlo, correr `runTestsPF` (resuelve V-17), crear `fixtures/escenario-b/` y generar `tools/paridad/esperados/` (G-01…G-12).
- Bloqueado: formato de importación (V-01…V-04, pendiente con Ignacio).

## 2026-12-09 · equipo · main
- Hecho: estructura inicial del repositorio; HANDOFF, INVENTARIO (borrador automático, 537 funciones), CLAUDE.md, plantilla de SPEC, hook que protege legacy/ y skill portar-funcion.
- Verificado: nada todavía (no hay código).
- Sigue:
  1. Crear el tablero en GitHub Projects y llevar a la revisión semanal la decisión de GitHub Pages frente a FastAPI (docs/ARQUITECTURA.md, D1).
  2. Revisar el INVENTARIO: las 42 filas «revisar destino» y las que mezclan lógica con lectura de hojas.
  3. Script de paridad (tools/paridad/) con los datos de prueba de `pfFixture_`.
  4. Prototipo de la semana 1: cargar datos inventados, mostrar la semana y las cifras globales.
- Bloqueado: formato de importación (HANDOFF §9.A, pendiente con Ignacio).
