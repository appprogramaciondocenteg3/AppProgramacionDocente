"""Formato de importación provisional [PROP]: tablas normalizadas → ``DatosSemestre`` e informe por fila.

Es, junto con ``app/exportacion``, el único módulo que conoce los nombres de las columnas. Las
columnas y la clasificación de problemas están en ``specs/importacion/SPEC.md`` (V-01 a V-04, sin
revisar por Ignacio). Ninguna fila inválida hace caer la importación: se informa y se sigue.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.importacion.lectores import Fila, Tabla
from motor.aplicacion.puertos.archivos import Gravedad, LecturaSemestre, Problema
from motor.dominio.catalogo import config_con_listas, construir_catalogo, cursos_por_alumno
from motor.dominio.config import Config
from motor.dominio.modelo import Asignatura, Bloque, Clase, DatosSemestre, ParaleloCurso, Profesor, Sala
from motor.dominio.normalizacion import normalizar_paralelo
from motor.dominio.recursos import nombre_comparable
from motor.dominio.semana import TOTAL_BLOQUES, etiqueta_bloque, id_bloque

# tabla → (columnas obligatorias, columnas opcionales), en el orden en que se exportan
COLUMNAS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "bloques": (("bloque", "fila_planilla"), ("protegido",)),
    "salas": (("sala", "columna_planilla"), ("capacidad", "genesis", "tipo", "replica_de")),
    "asignaturas": (("clave",), ("nombre", "semestre", "tipo", "carreras", "horas_taller")),
    "paralelos": (("paralelo",), ("profesores",)),
    "clases": (("paralelo", "bloque", "sala", "actividad"), ("pide_a3",)),
    "profesores": (("sigla", "nombre"), ("tipo",)),
    "disponibilidad": (("sigla", "bloque"), ()),
    "prediccion": (("alumno", "asignaturas"), ()),
}
OBLIGATORIAS = ("bloques", "salas", "clases", "prediccion")
ACTIVIDADES = ("CATEDRA", "AYUDANTIA", "TALLER", "LABORATORIO")
_SI = {"true", "verdadero", "sí", "si", "x", "1"}
_NO = {"false", "falso", "no", "0", ""}


class _Rechazo(Exception):  # noqa: N818 - es un aviso de control, no un error del programa
    def __init__(self, columna: str, motivo: str) -> None:
        super().__init__(motivo)
        self.columna, self.motivo = columna, motivo


def _valor(f: Fila, columna: str, obligatorio: bool = False) -> str:
    t = f.valores.get(columna, "").strip()
    if obligatorio and not t:
        raise _Rechazo(columna, f"{columna} está vacío")
    return t


def _entero(f: Fila, columna: str, obligatorio: bool = False) -> int | None:
    t = _valor(f, columna, obligatorio)
    if not t:
        return None
    try:
        return int(t)
    except ValueError:
        raise _Rechazo(columna, f"{columna} no es un número: «{t}»") from None


def _booleano(f: Fila, columna: str) -> bool:
    t = _valor(f, columna).lower()
    if t in _SI or t in _NO:
        return t in _SI
    raise _Rechazo(columna, f"{columna} no es sí o no: «{t}»")


def _bloque(f: Fila, columna: str = "bloque") -> str:
    """Etiqueta canónica del bloque («Lu 1-2» → «Lu 1 - 2»)."""
    t = _valor(f, columna, True)
    id_ = id_bloque(t)
    if id_ is None:
        raise _Rechazo(columna, f"Bloque desconocido: «{t}»")
    return etiqueta_bloque(id_)


@dataclass
class _Conversion:
    tablas: dict[str, Tabla]
    informe: list[Problema]

    def problema(self, tabla: str | Tabla, fila: int | None, columna: str | None, motivo: str,
                 gravedad: Gravedad) -> None:
        archivo = tabla.archivo if isinstance(tabla, Tabla) else tabla
        self.informe.append(Problema(archivo, fila, columna, motivo, gravedad))

    def filas(self, nombre: str) -> list[tuple[Fila, Tabla]]:
        t = self.tablas.get(nombre)
        return [(f, t) for f in t.filas] if t else []

    def bloques(self) -> tuple[Bloque, ...]:
        vistos: dict[str, int] = {}
        resultado = []
        for f, t in self.filas("bloques"):
            try:
                etiqueta = _bloque(f)
                if etiqueta in vistos:
                    raise _Rechazo("bloque", f"Bloque repetido: «{etiqueta}» ya está en la fila {vistos[etiqueta]}")
                resultado.append(Bloque(etiqueta, _entero(f, "fila_planilla", True) or 0, _booleano(f, "protegido")))
                vistos[etiqueta] = f.numero
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        faltan = [etiqueta_bloque(i) for i in range(TOTAL_BLOQUES) if etiqueta_bloque(i) not in vistos]
        if resultado and faltan:
            self.problema(self.tablas["bloques"], None, "bloque",
                          f"Faltan {len(faltan)} bloques: {', '.join(faltan)}", "aviso")
        return tuple(resultado)

    def salas(self) -> tuple[Sala, ...]:
        vistas: dict[str, int] = {}
        leidas: list[tuple[Sala, Fila, Tabla]] = []
        for f, t in self.filas("salas"):
            try:
                nombre = _valor(f, "sala", True)
                if nombre in vistas:
                    raise _Rechazo("sala", f"Sala repetida: «{nombre}» ya está en la fila {vistas[nombre]}")
                sala = Sala(nombre, _entero(f, "columna_planilla", True) or 0, _entero(f, "capacidad"),
                            _booleano(f, "genesis"), _valor(f, "tipo"), _valor(f, "replica_de") or None)
                vistas[nombre] = f.numero
                leidas.append((sala, f, t))
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        resultado = []
        for sala, f, t in leidas:
            if sala.replica_de is not None and (sala.replica_de not in vistas or sala.replica_de == sala.nombre):
                self.problema(t, f.numero, "replica_de", f"replica_de no es otra sala de la tabla: «{sala.replica_de}»",
                              "rechaza fila")
                continue
            if sala.capacidad is None and sala.replica_de is None:
                self.problema(t, f.numero, "capacidad",
                              f"Sala sin capacidad: «{sala.nombre}» se trata como «cabe siempre» (B-09)", "aviso")
            resultado.append(sala)
        return tuple(resultado)

    def asignaturas(self) -> tuple[tuple[Asignatura, ...] | None, dict[str, int]]:
        if "asignaturas" not in self.tablas:
            return None, {}
        vistas: dict[str, int] = {}
        resultado, horas = [], {}
        for f, t in self.filas("asignaturas"):
            try:
                clave = _valor(f, "clave", True)
                if clave in vistas:
                    raise _Rechazo("clave", f"Clave repetida: «{clave}» ya está en la fila {vistas[clave]}")
                semestre, taller = _entero(f, "semestre"), _entero(f, "horas_taller")
                resultado.append(Asignatura(clave, _valor(f, "nombre"), semestre, _valor(f, "tipo"),
                                            _valor(f, "carreras")))
                if taller is not None:
                    horas[clave] = taller
                vistas[clave] = f.numero
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        return tuple(resultado), horas

    def paralelos(self) -> tuple[ParaleloCurso, ...] | None:
        if "paralelos" not in self.tablas:
            return None
        vistos: dict[str, int] = {}
        resultado = []
        for f, t in self.filas("paralelos"):
            try:
                texto = _valor(f, "paralelo", True)
                id_ = normalizar_paralelo(texto)
                if not id_:
                    raise _Rechazo("paralelo", f"No es un paralelo: «{texto}»")
                if id_ in vistos:
                    raise _Rechazo("paralelo", f"Paralelo repetido: «{id_}» ya está en la fila {vistos[id_]}")
                resultado.append(ParaleloCurso(texto, _valor(f, "profesores")))
                vistos[id_] = f.numero
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        return tuple(resultado)

    def profesores(self) -> tuple[Profesor, ...]:
        vistas: dict[str, int] = {}
        resultado = []
        for f, t in self.filas("profesores"):
            try:
                sigla = _valor(f, "sigla", True)
                if sigla.upper() in vistas:
                    raise _Rechazo("sigla", f"Sigla repetida: «{sigla}» ya está en la fila {vistas[sigla.upper()]}")
                resultado.append(Profesor(sigla, _valor(f, "nombre", True), _valor(f, "tipo")))
                vistas[sigla.upper()] = f.numero
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        return tuple(resultado)

    def disponibilidad(self, profesores: Sequence[Profesor]) -> dict[str, tuple[str, ...]] | None:
        siglas = {p.sigla.upper() for p in profesores}
        por_bloque: dict[str, list[str]] = {}
        for f, t in self.filas("disponibilidad"):
            try:
                sigla, etiqueta = _valor(f, "sigla", True), _bloque(f)
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
                continue
            if "profesores" in self.tablas and sigla.upper() not in siglas:
                self.problema(t, f.numero, "sigla", f"La sigla «{sigla}» no está en profesores", "aviso")
            lista = por_bloque.setdefault(etiqueta, [])
            if sigla not in lista:
                lista.append(sigla)
        return {b: tuple(s) for b, s in por_bloque.items()} if por_bloque else None

    def clases(self, bloques: Sequence[Bloque], salas: Sequence[Sala],
               paralelos: Sequence[ParaleloCurso] | None) -> tuple[tuple[Clase, ...], dict[tuple[int, str], int]]:
        etiquetas = {b.etiqueta for b in bloques}
        nombres = {s.nombre for s in salas}
        profesores = {normalizar_paralelo(p.paralelo): p.profesores for p in paralelos or ()}
        ocupadas: dict[tuple[str, str], int] = {}
        resultado = []
        for f, t in self.filas("clases"):
            try:
                texto = _valor(f, "paralelo", True)
                etiqueta = _bloque(f)
                if etiqueta not in etiquetas:
                    raise _Rechazo("bloque", f"El bloque «{etiqueta}» no está en la tabla bloques")
                sala = _valor(f, "sala", True)
                if sala not in nombres:
                    raise _Rechazo("sala", f"Sala desconocida: «{sala}»")
                actividad = _valor(f, "actividad", True)
                if actividad.upper() not in ACTIVIDADES:
                    raise _Rechazo("actividad", f"Actividad desconocida: «{actividad}»")
                if (etiqueta, sala) in ocupadas:
                    primera = ocupadas[(etiqueta, sala)]
                    raise _Rechazo("sala", f"Ya hay una clase en {sala}, {etiqueta} (fila {primera})")
                resultado.append(Clase(texto, etiqueta, sala, actividad,
                                       profesores.get(normalizar_paralelo(texto), ""), _booleano(f, "pide_a3")))
                ocupadas[(etiqueta, sala)] = f.numero
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        filas = {(id_bloque(b) or 0, s): n for (b, s), n in ocupadas.items()}
        return tuple(resultado), filas

    def prediccion(self) -> tuple[str, ...]:
        resultado = []
        for f, t in self.filas("prediccion"):
            try:
                _entero(f, "alumno", True)
                resultado.append(f.valores.get("asignaturas", ""))
            except _Rechazo as r:
                self.problema(t, f.numero, r.columna, r.motivo, "rechaza fila")
        return tuple(resultado)

    def avisos_del_motor(self, datos: DatosSemestre, filas_clases: dict[tuple[int, str], int]) -> None:
        """Lo que el motor deja fuera, dicho con la fila del archivo (R-CAT-02, R-FOT-02, R-PRO-04)."""
        config = config_con_listas(datos, Config())
        catalogo = construir_catalogo(datos, config)
        for e in catalogo.excluidas:
            lista = "paralelos" if e.motivo == "paralelo" else "asignaturas"
            self.problema(self.tablas["clases"], filas_clases.get((e.bloque, e.sala)), "paralelo",
                          f"«{e.texto}» no está en la tabla {lista}: queda fuera de la simulación", "aviso")
        sin_carga = sum(1 for c in cursos_por_alumno(datos.prediccion, catalogo, config) if not c)
        if sin_carga:
            self.problema(self.tablas["prediccion"], None, "asignaturas",
                          f"{sin_carga} filas sin ninguna asignatura del horario: esos alumnos no cuentan", "aviso")
        if datos.disponibilidad is not None and datos.paralelos is not None:
            conocidos = {nombre_comparable(p.nombre) for p in datos.profesores}
            for f, t in self.filas("paralelos"):
                for nombre in (n.strip() for n in f.valores.get("profesores", "").split(",")):
                    if nombre and nombre_comparable(nombre) not in conocidos:
                        self.problema(t, f.numero, "profesores", f"«{nombre}» no está en profesores: "
                                      "se considera disponible siempre (R-PRO-04)", "aviso")


def convertir(tablas: Sequence[Tabla]) -> LecturaSemestre:
    """Tablas leídas → ``DatosSemestre`` e informe. Si algo bloquea, ``datos`` es ``None``."""
    conv = _Conversion({}, [])
    for t in tablas:
        if t.nombre not in COLUMNAS:
            conv.problema(t, None, None, f"Tabla desconocida «{t.nombre}»: se ignora", "aviso")
        elif t.nombre in conv.tablas:
            conv.problema(t, None, None, f"La tabla {t.nombre} viene dos veces: se usa {conv.tablas[t.nombre].archivo}",
                          "aviso")
        else:
            conv.tablas[t.nombre] = t
    for nombre in OBLIGATORIAS:
        if nombre not in conv.tablas:
            conv.problema(nombre, None, None, f"Falta la tabla {nombre}", "bloquea")
    for t in conv.tablas.values():
        obligatorias, opcionales = COLUMNAS[t.nombre]
        for c in obligatorias:
            if c not in t.encabezado:
                conv.problema(t, None, c, f"Falta la columna {c}", "bloquea")
        for c in t.encabezado:
            if c and c not in obligatorias + opcionales:
                conv.problema(t, 1, c, f"Columna desconocida «{c}»: se ignora", "aviso")
    if any(p.gravedad == "bloquea" for p in conv.informe):
        return LecturaSemestre(None, conv.informe)

    bloques, salas = conv.bloques(), conv.salas()
    asignaturas, horas_taller = conv.asignaturas()
    paralelos = conv.paralelos()
    profesores = conv.profesores()
    disponibilidad = conv.disponibilidad(profesores)
    clases, filas_clases = conv.clases(bloques, salas, paralelos)
    prediccion = conv.prediccion()
    for nombre, filas in (("bloques", bloques), ("salas", salas), ("clases", clases), ("prediccion", prediccion)):
        if not filas:
            conv.problema(conv.tablas[nombre], None, None, f"La tabla {nombre} no tiene filas válidas", "bloquea")
    if any(p.gravedad == "bloquea" for p in conv.informe):
        return LecturaSemestre(None, conv.informe)
    datos = DatosSemestre(bloques, salas, clases, prediccion, profesores, disponibilidad, horas_taller,
                          asignaturas, paralelos)
    conv.avisos_del_motor(datos, filas_clases)
    return LecturaSemestre(datos, conv.informe)
