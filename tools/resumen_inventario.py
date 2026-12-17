"""Cuenta las filas de docs/INVENTARIO.md por estado e imprime la tabla del «Resumen».

Uso: python3 tools/resumen_inventario.py [ruta del inventario]
No modifica nada: quien planifica copia la tabla al inventario.
"""
import re
import sys
from pathlib import Path

ruta = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/INVENTARIO.md")
texto = ruta.read_text(encoding="utf-8")
cuerpo = texto[texto.index("\n## ", texto.index("## Resumen") + 1):]

ESTADOS = [  # (nombre en el resumen, cómo empieza la columna Estado)
    ("Con paridad", "con paridad"),
    ("Probada (interfaz)", "probada (ui"),
    ("Probada, sin paridad en vivo (API)", "probada"),
    ("Portada (interfaz)", "portada (ui"),
    ("Portada (motor o API)", "portada"),
    ("Pendiente (interfaz)", "pendiente (ui"),
    ("Pendiente (motor o API)", "pendiente"),
    ("No migrar", "no migrar"),
    ("Decisión pendiente", "decisión pendiente"),
    ("Portar como pruebas", "portar como pruebas"),
]
# La columna Estado es la última. Una celda puede traer «|» dentro del texto, así que se busca
# el último «| <estado conocido>» de la fila en vez de partirla por columnas.
BUSCA = re.compile(r"\|\s*(" + "|".join(re.escape(c) for _, c in ESTADOS) + ")", re.IGNORECASE)
cuenta = {nombre: 0 for nombre, _ in ESTADOS}
otras = []
total = 0
for linea in cuerpo.splitlines():
    if not linea.startswith("| ") or linea.startswith("| Función"):
        continue
    total += 1
    hallados = list(BUSCA.finditer(linea))
    estado = linea[hallados[-1].start() + 1:].strip().lower() if hallados else ""
    for nombre, comienzo in ESTADOS:
        if estado.startswith(comienzo):
            cuenta[nombre] += 1
            break
    else:
        otras.append(linea[:80] + " … " + linea[-60:])

print("| | Funciones |\n|---|---|")
print(f"| Total | {total} |")
for nombre, _ in ESTADOS:
    print(f"| {nombre} | {cuenta[nombre]} |")
if otras:
    print(f"\n{len(otras)} filas con un estado que no se reconoce:", file=sys.stderr)
    for o in otras:
        print("  " + o, file=sys.stderr)
