"""Catálogo, normalización: identificadores de paralelo, asignatura y día, y réplicas.

HANDOFF §4.1 (R-NOR-01…03, R-CAT-01) y §4.2 (R-FOT-04). Sesiones 4 y 5. Por defecto (modo
``"antiguo"``) reproduce el código antiguo tal cual, rarezas B-01…B-03 incluidas (HANDOFF §10),
que es la referencia de paridad (G-03, runTestsPF). El modo ``"v09"`` (Sesión RC1,
specs/normalizacion-corregida) aplica lo que Ignacio confirmó en V-09; la app lo pide de forma
explícita (decisión del equipo, 2026-12-14). ARQUITECTURA A10.

Diferencias JS/Python que se cuidan aquí (specs/catalogo-normalizacion/SPEC.md):
- ``trim()`` → ``recortar_js``; ``String(v)`` → ``texto_js``.
- ``length`` y ``slice`` de JS cuentan unidades UTF-16, no caracteres.
- ``\\d`` y ``$`` de JS: solo dígitos ASCII y final exacto del texto.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from motor.formato import cortar_js as _cortar_js
from motor.formato import largo_js as _largo_js
from motor.formato import recortar_js, texto_js

_EXTERNO = re.compile(r"-XX\Z", re.IGNORECASE | re.ASCII)
_DOS_DIGITOS = re.compile(r"[0-9]{2}")
_CLAVE_PROTEGIDA = "CLAVE PROTEGIDA"
_SOLO_DIGITOS = re.compile(r"[0-9]+")

MODOS_NORMALIZACION = ("antiguo", "v09")

# [CONF Ignacio 2026-12-14] FIN100-14 es la única asignatura con guion en el nombre.
SIGLAS_CON_GUION: tuple[str, ...] = ("FIN100-14",)


class ParaleloInvalido(ValueError):
    """Error de datos en modo ``"v09"`` (B-01: ``FIN100-1401``). La importación salta la clase y avisa (V-03)."""

    def __init__(self, texto: str, motivo: str) -> None:
        super().__init__(f"{texto!r}: {motivo}")
        self.texto = texto
        self.motivo = motivo


@dataclass(frozen=True)
class LecturaParalelo:
    """Lectura de una celda de sala en modo ``"v09"``: id, asignatura, número y marca de servicio."""

    id: str
    asignatura: str
    numero: str
    servicio: bool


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


def normalizar_paralelo(
    materia: object,
    modo: str = "antiguo",
    siglas_con_guion: Sequence[str] = SIGLAS_CON_GUION,
) -> str | None:
    """Celda de sala → id de paralelo ``SIGLA-NN``; ``None`` si no parece paralelo.

    R-NOR-01 [OBS]: ``ICI1241-1`` → ``ICI1241-01``; ``ICI124101`` → ``ICI1241-01``;
    ``FIN100-14-6`` → ``FIN100-14-06`` (el último guion separa el número). Se ignoran
    las celdas vacías, de ≤ 6 caracteres y ``CLAVE PROTEGIDA``. Rarezas: ``MAT1002-X``
    → ``MAT1002-0X`` (B-03); ``IER010-100`` queda igual (B-02).

    Con ``modo="v09"`` devuelve el ``id`` de ``leer_paralelo`` (``MAT1002-X`` → ``MAT1002-01``)
    y lanza ``ParaleloInvalido`` con un error de datos (``FIN100-1401``).

    Origen: PF_Todo.gs › pfNormalizarParalelo_
    """
    if _modo(modo) == "v09":
        lectura = leer_paralelo(materia, siglas_con_guion)
        return None if lectura is None else lectura.id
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


def curso_desde_paralelo(id_paralelo: str | None, modo: str = "antiguo") -> str:
    """Id de paralelo → asignatura: el id sin sus 3 últimos caracteres.

    R-NOR-03 [OBS]: ``ICI1241-01`` → ``ICI1241``. Rareza B-02: ``IER010-100`` → ``IER010-``.
    No recorta espacios. Vacío o ``None`` → ``""``.

    Con ``modo="v09"``: lo anterior al último guion (``IER010-100`` → ``IER010``,
    ``FIN100-14-01`` → ``FIN100-14``); sin guion o sin nada antes de él, como el antiguo.

    Origen: PF_Todo.gs › pfCursoDesdeParalelo_
    """
    if _modo(modo) == "v09" and id_paralelo:
        i = id_paralelo.rfind("-")
        if i > 0:
            return id_paralelo[:i]
    return _cortar_js(id_paralelo, 0, -3) if id_paralelo else ""


def es_externo(id_paralelo: object, modo: str = "antiguo", servicio: Collection[str] = ()) -> bool:
    """Paralelo de un curso de servicio: termina en ``-XX`` (sin distinguir mayúsculas).

    Cuentan para choques y ventanas, pero no se sugiere moverlos. Rareza B-03:
    ``MAT1002-0X`` no es externo.

    Con ``modo="v09"`` también lo es un id que está en ``servicio``: los paralelos que
    ``leer_paralelo`` marcó (``MAT1002-X`` → ``MAT1002-01``, B-03). El modo antiguo ignora
    ``servicio``. Un texto en ``servicio`` (en vez de un conjunto de ids) → ``ValueError``.

    Origen: PF_Todo.gs › pfEsExterno_
    """
    v09 = _modo(modo) == "v09"
    if v09 and isinstance(servicio, str):
        raise ValueError("servicio es un conjunto de ids, no un texto")
    t = texto(id_paralelo)
    if _EXTERNO.search(t) is not None:
        return True
    return v09 and t in servicio


def normalizar_curso(
    materia: object,
    asignaturas: Mapping[str, bool] | None,
    corregir: bool = False,
    modo: str = "antiguo",
    siglas_con_guion: Sequence[str] = SIGLAS_CON_GUION,
) -> str:
    """Sigla de la matrícula (PREDICCION) → sigla del catálogo.

    R-NOR-02 [OBS]: con guion, lo anterior al primer guion; si no, ≤ 7 caracteres queda
    igual; si no, y termina en 2 dígitos ASCII, se quitan (``ICI124101`` → ``ICI1241``).

    ``corregir`` es ``config["corregirSiglasConGuion"]``. Con ``True``, una sigla que ya
    está en ``asignaturas`` se respeta tal cual. Con ``False`` (vigente) se reproduce
    B-01: ``FIN100-14`` → ``FIN100``, que no está en el catálogo.

    Con ``modo="v09"`` (B-01 corregido): una sigla de ``siglas_con_guion`` queda igual
    (``FIN100-14``), también con su paralelo (``FIN100-14-01`` → ``FIN100-14``), sin depender
    de ``corregir`` ni del catálogo; ``FIN100-1401`` lanza ``ParaleloInvalido``. El resto,
    como el antiguo.

    Origen: PF_Todo.gs › pfNormalizarCurso_
    """
    v09 = _modo(modo) == "v09"
    raw = texto(materia)
    if not raw:
        return ""
    if v09:
        siglas = _partes_siglas(siglas_con_guion)
        if raw in siglas:
            return raw
        if "-" in raw:
            curso, p = _cortar_en_ultimo_guion(raw)
            if curso in siglas:
                return curso
            _revisar_sigla_pegada(raw, curso, p, siglas)
    if corregir and asignaturas and asignaturas.get(raw):
        return raw
    if "-" in raw:
        return texto(raw.split("-")[0])
    if _largo_js(raw) <= 7:
        return raw
    if _largo_js(raw) >= 3 and _DOS_DIGITOS.fullmatch(_cortar_js(raw, -2)):
        return texto(_cortar_js(raw, 0, -2))
    return raw


# --- modo "v09" (Sesión RC1, V-09; specs/normalizacion-corregida) ---

def leer_paralelo(materia: object, siglas_con_guion: Sequence[str] = SIGLAS_CON_GUION) -> LecturaParalelo | None:
    """Celda de sala → lectura corregida (modo ``"v09"``); ``None`` si la celda se ignora.

    [CONF Ignacio 2026-12-14] B-01: ``FIN100-14-01`` es la asignatura ``FIN100-14``, paralelo 01,
    y ``FIN100-1401`` es un error de datos (``ParaleloInvalido``). B-02: ``IER010-100`` es la
    asignatura ``IER010``, paralelo 100. B-03: ``MAT1002-X`` es el paralelo ``MAT1002-01`` y
    conserva la marca de servicio (``servicio=True``). [PROP] Fuera de ``siglas_con_guion``, el
    último guion separa el paralelo; ``-x`` vale como ``-X``. Lo demás, como el antiguo.
    """
    siglas = _partes_siglas(siglas_con_guion)
    raw = texto(materia)
    if not raw or _largo_js(raw) <= 6 or raw == _CLAVE_PROTEGIDA:
        return None
    if "-" not in raw:
        curso, numero = _cortar_js(raw, 0, -2), _cortar_js(raw, -2)
        return LecturaParalelo(curso + "-" + numero, curso, numero, numero.upper() == "XX")
    curso, p = _cortar_en_ultimo_guion(raw)
    _revisar_sigla_pegada(raw, curso, p, siglas)
    if curso in siglas and not p:
        raise ParaleloInvalido(raw, f"falta el paralelo: se escribe {curso}-NN")
    if not curso or not p:
        id_viejo = raw if not curso else curso
        return LecturaParalelo(id_viejo, curso_desde_paralelo(id_viejo, "v09"), "", False)
    servicio = p.upper() == "X"
    numero = "01" if servicio else (p if _largo_js(p) >= 2 else "0" + p)
    servicio = servicio or numero.upper() == "XX"
    return LecturaParalelo(curso + "-" + numero, curso, numero, servicio)


def _modo(modo: str) -> str:
    if modo not in MODOS_NORMALIZACION:
        raise ValueError(f"modo desconocido: {modo!r} (se espera uno de {MODOS_NORMALIZACION})")
    return modo


def _cortar_en_ultimo_guion(raw: str) -> tuple[str, str]:
    """Como el antiguo: lo anterior y lo posterior al último guion, recortados."""
    i = raw.rfind("-")
    return texto(raw[:i]), texto(raw[i + 1:])


def _partes_siglas(siglas_con_guion: Sequence[str]) -> dict[str, tuple[str, str]]:
    """Sigla con guion → (base, sufijo): ``FIN100-14`` → (``FIN100``, ``14``)."""
    if isinstance(siglas_con_guion, str):
        raise ValueError("siglas_con_guion es una lista de siglas, no un texto")
    partes: dict[str, tuple[str, str]] = {}
    for s in siglas_con_guion:
        base, _, sufijo = s.rpartition("-")
        if not base or not sufijo:
            raise ValueError(f"sigla con guion mal escrita: {s!r} (se espera BASE-SUFIJO)")
        partes[s] = (base, sufijo)
    return partes


def _revisar_sigla_pegada(raw: str, curso: str, p: str, siglas: dict[str, tuple[str, str]]) -> None:
    """B-01: ``FIN100-1401``, ``FIN100-14`` o ``FIN100-140`` → ``ParaleloInvalido``."""
    for sigla, (base, sufijo) in siglas.items():
        if curso == base and p.startswith(sufijo):
            raise ParaleloInvalido(
                raw, f"{sigla} es una asignatura con guion: el paralelo se escribe {sigla}-NN")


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
