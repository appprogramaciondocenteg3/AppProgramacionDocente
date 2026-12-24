"""La API en el puerto 8000 con una IA simulada, para probar la pantalla sin llave ni internet (Sesión BD5).

    .venv/bin/python tests/servidor_ia_simulada.py

Carpetas temporales, ``importacion-a`` archivada en 2027-1 y una cuenta inventada de cada tipo. La respuesta depende
de una palabra de la pregunta (``CASOS``); con cualquier otra, el script de las salas.
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1])]

from apoyo_escenario import CLAVE, ingresar, predecir  # noqa: E402
from apoyo_historico import archivado, crear  # noqa: E402
from app.historico.claude import ErrorProveedor, Respuesta  # noqa: E402
from app.main import crear_app  # noqa: E402

SALAS = """-- Bloques ocupados por sala en el último periodo archivado. Sin las réplicas.
SELECT s.nombre_visible AS sala, COUNT(x.bloque) AS bloques_ocupados
FROM salas s LEFT JOIN celdas x USING (periodo, columna)
WHERE s.periodo = (SELECT MAX(periodo) FROM cargas) AND s.replica_de IS NULL
GROUP BY s.columna
ORDER BY bloques_ocupados DESC"""

CASOS = {
    "roto": {"sql": "-- Con un error a propósito.\nSELECT sala FROM salas", "motivo": ""},
    "interna": {"sql": "SELECT count(*) AS clases FROM t_clases", "motivo": ""},
    "egresaron": {"sql": "", "motivo": "El histórico no guarda qué alumnos egresaron."},
}


def entorno(llave: Path, **cambios: str) -> dict[str, str]:
    """Las variables ``IA_*`` con una llave inventada, como las pone ``deploy/comun.sh``."""
    llave.write_text("llave-inventada\n", encoding="utf-8")
    llave.chmod(0o600)
    return {"IA_LLAVE": str(llave), "IA_MODELO": "claude-haiku-5-5", "IA_ESFUERZO": "medium", "IA_TOPE_USD": "10",
            "IA_PRECIO_ENTRADA": "0.10", "IA_PRECIO_SALIDA": "0.50", **cambios}


def pedir_simulado(_llave: str, pedido: dict[str, Any]) -> Respuesta:
    time.sleep(2)  # para que se vea la espera
    pregunta = pedido["messages"][0]["content"].lower()
    if "caída" in pregunta:
        raise ErrorProveedor
    cuerpo = next((c for palabra, c in CASOS.items() if palabra in pregunta), {"sql": SALAS, "motivo": ""})
    return Respuesta(json.dumps(cuerpo), 5000, 1500)


if __name__ == "__main__":
    import uvicorn

    with tempfile.TemporaryDirectory(prefix="pd-ia-") as carpeta:
        raiz = Path(carpeta)
        app = crear_app(raiz / "escenarios", raiz / "bases", entorno(raiz / "llave.txt"), pedir_simulado)
        c = ingresar(app)
        ingresar(app, "lector")
        url = crear(c)
        assert predecir(c, url, 1, N_SIMULACIONES=4).status_code == 200
        archivado(c, url, 2)
        print(f"Cuentas: administrador@ejemplo.invalid y lector@ejemplo.invalid, con la contraseña «{CLAVE}»")
        print("La pregunta puede traer: " + ", ".join(f"«{p}»" for p in (*CASOS, "caída")))
        uvicorn.run(app, port=8000)
