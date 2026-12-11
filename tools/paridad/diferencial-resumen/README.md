# Comparador diferencial del resumen (segunda revisión de la Sesión 8)

Compara `motor.resumen` (y `ordenar_v8`, `cortar_lista_js`, `etiqueta_bloque`) con
`PF_Todo.gs` ejecutado en Node, con casos al azar de datos inventados. Ver
`specs/resumen/SPEC.md › Segunda revisión`.

- `correr.js`: corre los casos en el código antiguo. `NaN`, `-0`, `±Infinity` y
  `undefined` van marcados y los objetos como listas de pares (orden de claves).
- `comparar.py`: genera los casos, los corre en Python y compara. Un `int` de Python de
  más de 2⁵³ que no es un double va marcado (`$big`). Separa las diferencias que se
  explican por la versión de V8 (H8: coinciden si `ordenar_v8` usa el algoritmo de V8
  12.4) de las reales, y detecta si una función modifica lo que recibe.
- `v8_12_plugin.py`: plugin de pytest que cambia `ordenar_v8` y `ordenar_numeros` por el
  algoritmo de V8 12.4 (Node 22). Una prueba en vivo que pasa con él y sin él no depende
  de la versión de V8.

```bash
backend/.venv/bin/python tools/paridad/diferencial-resumen/comparar.py "$PWD" 3000 11
```

```bash
cd backend && PYTHONPATH=../tools/paridad/diferencial-resumen .venv/bin/python -m pytest -q -p v8_12_plugin -p no:cacheprovider
```
