"""Catálogo, normalización: identificadores de paralelo, asignatura y día, y réplicas.

HANDOFF §4.1 (R-NOR-01…03, R-CAT-01) y §4.2 (R-FOT-04). Sesiones 4 y 5. Reproduce el código antiguo
tal cual, rarezas B-01…B-03 incluidas (HANDOFF §10; su corrección es V-09, pendiente).

Diferencias JS/Python que se cuidan aquí (specs/catalogo-normalizacion/SPEC.md):
- ``trim()`` → ``recortar_js``; ``String(v)`` → ``texto_js``.
- ``length`` y ``slice`` de JS cuentan unidades UTF-16, no caracteres.
- ``\\d`` y ``$`` de JS: solo dígitos ASCII y final exacto del texto.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from motor.formato import cortar_js as _cortar_js
from motor.formato import largo_js as _largo_js
from motor.formato import recortar_js, texto_js

_EXTERNO = re.compile(r"-XX\Z", re.IGNORECASE | re.ASCII)
_DOS_DIGITOS = re.compile(r"[0-9]{2}")
_CLAVE_PROTEGIDA = "CLAVE PROTEGIDA"
_SOLO_DIGITOS = re.compile(r"[0-9]+")


# --- funciones portadas ---

def texto(v: object) -> str:
    """Celda → texto recortado: ``None`` → ``""``; si no, ``String(v).trim()`` de JS.

    Los números se escriben como en JS (``1234567`` → ``"1234567"``). Un tipo no
    previsto (lista, fecha…) lanza ``TypeError`` [PROP, SPEC catalogo-normalizacion].

    Origen: PF_Todo.gs › pfTexto_
    """
    if v is None:
        return ""
    return recortar_js(texto_js(v))


def normalizar_paralelo(materia: object) -> str | None:
    """Celda de sala → id de paralelo ``SIGLA-NN``; ``None`` si no parece paralelo.

    R-NOR-01 [OBS]: ``ICI1241-1`` → ``ICI1241-01``; ``ICI124101`` → ``ICI1241-01``;
    ``FIN100-14-6`` → ``FIN100-14-06`` (el último guion separa el número). Se ignoran
    las celdas vacías, de ≤ 6 caracteres y ``CLAVE PROTEGIDA``. Rarezas: ``MAT1002-X``
    → ``MAT1002-0X`` (B-03); ``IER010-100`` queda igual (B-02).

    Origen: PF_Todo.gs › pfNormalizarParalelo_
    """
    raw = texto(materia)
    if not raw:
        return None
    if _largo_js(raw) <= 6:
        return None
    if raw == _CLAVE_PROTEGIDA:
        return None
    if "-" not in raw:
        return _cortar_js(raw, 0, -2) + "-" + _cortar_js(raw, -2)
    partes = raw.split("-")
    if len(partes) > 2:
        partes = ["-".join(partes[:-1]), partes[-1]]
    curso = texto(partes[0])
    p = texto(partes[1])
    if not curso:
        return raw
    if not p:
        return curso
    return curso + "-" + (p if _largo_js(p) >= 2 else "0" + p)


def curso_desde_paralelo(id_paralelo: str | None) -> str:
    """Id de paralelo → asignatura: el id sin sus 3 últimos caracteres.

    R-NOR-03 [OBS]: ``ICI1241-01`` → ``ICI1241``. Rareza B-02: ``IER010-100`` → ``IER010-``.
    No recorta espacios. Vacío o ``None`` → ``""``.

    Origen: PF_Todo.gs › pfCursoDesdeParalelo_
    """
    return _cortar_js(id_paralelo, 0, -3) if id_paralelo else ""


def es_externo(id_paralelo: object) -> bool:
    """Paralelo de un curso de servicio: termina en ``-XX`` (sin distinguir mayúsculas).

    Cuentan para choques y ventanas, pero no se sugiere moverlos. Rareza B-03:
    ``MAT1002-0X`` no es externo.

    Origen: PF_Todo.gs › pfEsExterno_
    """
    return _EXTERNO.search(texto(id_paralelo)) is not None


def normalizar_curso(
    materia: object,
    asignaturas: Mapping[str, bool] | None,
    corregir: bool = False,
) -> str:
    """Sigla de la matrícula (PREDICCION) → sigla del catálogo.

    R-NOR-02 [OBS]: con guion, lo anterior al primer guion; si no, ≤ 7 caracteres queda
    igual; si no, y termina en 2 dígitos ASCII, se quitan (``ICI124101`` → ``ICI1241``).

    ``corregir`` es ``config["corregirSiglasConGuion"]``. Con ``True``, una sigla que ya
    está en ``asignaturas`` se respeta tal cual. Con ``False`` (vigente) se reproduce
    B-01: ``FIN100-14`` → ``FIN100``, que no está en el catálogo.

    Origen: PF_Todo.gs › pfNormalizarCurso_
    """
    raw = texto(materia)
    if not raw:
        return ""
    if corregir and asignaturas and asignaturas.get(raw):
        return raw
    if "-" in raw:
        return texto(raw.split("-")[0])
    if _largo_js(raw) <= 7:
        return raw
    if _largo_js(raw) >= 3 and _DOS_DIGITOS.fullmatch(_cortar_js(raw, -2)):
        return texto(_cortar_js(raw, 0, -2))
    return raw


def normalizar_dia(dia: object) -> str:
    """Celda de la columna A → día: los 2 primeros caracteres si tiene 3 o más.

    R-CAT-01 [OBS]: ``Lu 1 - 2`` → ``Lu``; ``Lu`` → ``Lu``; ``L`` → ``L``. Cuenta en
    unidades UTF-16, como JS.

    Origen: PF_Todo.gs › pfNormalizarDia_
    """
    raw = texto(dia)
    return _cortar_js(raw, 0, 2) if _largo_js(raw) >= 3 else raw


def leer_replicas(respuesta: object, sugerido: object) -> object:
    """Texto del usuario → réplicas: vacío da ``sugerido``; 1–1000 da el número; si no, ``None``.

    R-FOT-04 [OBS]: solo dígitos ASCII (``"2.5"``, ``"veinte"``, ``"-3"`` no valen;
    ``"0010"`` vale 10). ``sugerido`` se devuelve tal cual, sin validar.

    Origen: PF_Todo.gs › pfLeerReplicas_
    """
    t = texto(respuesta)
    if t == "":
        return sugerido
    if not _SOLO_DIGITOS.fullmatch(t):
        return None
    n = float(t)
    return int(n) if 1 <= n <= 1000 else None
