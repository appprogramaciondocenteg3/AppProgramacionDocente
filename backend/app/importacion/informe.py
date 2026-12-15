"""Informe de validación de la importación: avisos con hoja y celda, y conteos por hoja.

HANDOFF §9.1 (b) y V-03: se carga lo que se puede y se avisa de todo lo demás.
Códigos y niveles: specs/importacion/SPEC.md, «Tabla de HANDOFF §9.1 → informe».
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Nivel = Literal["error", "salto_fila", "salto_clase", "advertencia"]


@dataclass(frozen=True)
class Aviso:
    nivel: Nivel
    codigo: str
    hoja: str
    celda: str
    mensaje: str
    texto: str = ""


@dataclass
class ConteoHoja:
    hoja: str
    filasCargadas: int = 0  # noqa: N815 — nombres de la API en camelCase, como el resto del JSON
    filasSaltadas: int = 0  # noqa: N815
    clasesCargadas: int | None = None  # noqa: N815 — solo HorariosYSalas
    clasesSaltadas: int | None = None  # noqa: N815


@dataclass
class Informe:
    errores: list[Aviso] = field(default_factory=list)
    avisos: list[Aviso] = field(default_factory=list)
    hojas: dict[str, ConteoHoja] = field(default_factory=dict)
    hojas_no_leidas: list[str] = field(default_factory=list)
    aprobacion: dict[str, Any] | None = None

    @property
    def cargada(self) -> bool:
        return not self.errores

    def error(self, codigo: str, hoja: str, celda: str, mensaje: str, texto: str = "") -> None:
        self.errores.append(Aviso("error", codigo, hoja, celda, mensaje, texto))

    def avisar(self, nivel: Nivel, codigo: str, hoja: str, celda: str, mensaje: str, texto: str = "") -> None:
        self.avisos.append(Aviso(nivel, codigo, hoja, celda, mensaje, texto))

    def conteo(self, hoja: str) -> ConteoHoja:
        if hoja not in self.hojas:
            self.hojas[hoja] = ConteoHoja(hoja)
        return self.hojas[hoja]

    def a_dict(self) -> dict[str, Any]:
        """El informe como JSON de la API."""
        hojas = []
        for c in self.hojas.values():
            d = asdict(c)
            hojas.append({k: v for k, v in d.items() if v is not None})
        return {
            "cargada": self.cargada,
            "errores": [asdict(a) for a in self.errores],
            "avisos": [asdict(a) for a in self.avisos],
            "hojas": hojas,
            "hojasNoLeidas": list(self.hojas_no_leidas),
            "aprobacion": self.aprobacion,
        }
