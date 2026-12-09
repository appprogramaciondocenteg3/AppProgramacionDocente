"""Paridad de pfConfigPorDefecto (PF_Todo.gs l. 40) → motor.config. HANDOFF §7.4."""

from motor.config import config_por_defecto


def test_igual_al_original_en_vivo(legacy_js):
    js = legacy_js("m.pfConfigPorDefecto()")
    py = config_por_defecto()
    assert py == js
    assert list(py) == list(js)  # mismo orden de claves (Object.keys)


def test_valores_de_handoff_7_4():
    c = config_por_defecto()
    assert c["ventanaIdeal"] == 4
    assert (c["cvIdeal"], c["alfa"]) == (0.1, 1)
    assert c["semilla"] == 12345
    assert c["usarBusquedaLocal"] is True
    assert c["corregirSiglasConGuion"] is False
    assert c["bloquesProtegidos"] == ["Ju 7 - 8"]
    assert c["salasReplica"] == {"IBC 2-B": "IBC 2-C"}
    assert c["exigirParaleloEnCursos"] is True
    assert c["reubicarAfectados"] is True
    assert c["columnasLimpiarCursos"] == ["H", "I", "R", "S", "T"]
    assert len(c) == 31


def test_sin_replicas_ni_alumnos():
    """runTestsPF l. 5891-5896: la configuración no guarda réplicas ni hojaAlumnos."""
    c = config_por_defecto()
    assert "hojaAlumnos" not in c
    assert not any("replicas" in k for k in c)


def test_cada_llamada_devuelve_un_objeto_nuevo():
    a = config_por_defecto()
    a["semilla"] = 1
    a["bloquesProtegidos"].clear()
    a["salasReplica"]["S2"] = "S1"
    a["hojasVista"].append("Otra")
    b = config_por_defecto()
    assert b["semilla"] == 12345
    assert b["bloquesProtegidos"] == ["Ju 7 - 8"]
    assert b["salasReplica"] == {"IBC 2-B": "IBC 2-C"}
    assert b["hojasVista"] == ["GeneraHorarios", "Sinópticos"]
