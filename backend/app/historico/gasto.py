"""Cuánto se gastó en la IA cada mes, en ``app.db``. Solo cifras: ni la pregunta ni quién la hizo.

En millonésimas de dólar: tokens por dólares el millón. specs/historico-ia/SPEC.md, sección 3.
"""

from __future__ import annotations

from datetime import UTC, datetime

from app.cuentas.base import Base


def mes_actual() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


class Gasto:
    def __init__(self, base: Base) -> None:
        self._base = base

    def reservar(self, maximo: int, tope: int) -> str | None:
        """Anota ``maximo`` antes de enviar y da el mes; ``None``, sin anotar nada, si no cabe en el tope. En una
        sola transacción: dos preguntas a la vez no lo pasan."""
        mes = mes_actual()
        with self._base.escribir() as con:
            fila = con.execute("SELECT microdolares FROM gasto_ia WHERE mes = ?", (mes,)).fetchone()
            if (fila[0] if fila else 0) + maximo > tope:
                return None
            con.execute("INSERT INTO gasto_ia (mes, microdolares, pedidos) VALUES (?, ?, 1) ON CONFLICT (mes) DO UPDATE "
                        "SET microdolares = microdolares + excluded.microdolares, pedidos = pedidos + 1", (mes, maximo))
        return mes

    def ajustar(self, mes: str, reservado: int, real: int) -> None:
        """Cambia lo reservado por lo que costó, en el mes en que se reservó."""
        with self._base.escribir() as con:
            con.execute("UPDATE gasto_ia SET microdolares = microdolares + ? WHERE mes = ?", (real - reservado, mes))
