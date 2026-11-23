"""Diagnóstico presuntivo con el motor Prolog (sintoma_peso/3, prevalencia/2)."""

import pytest

from triaje import NivelTriaje, TriajeProlog


def _ranking(diagnosticos):
    return [(d["enfermedad"], d["porcentaje"]) for d in diagnosticos]


def test_fiebre_tos_gripe_primero_por_prevalencia(motor, paciente_factory):
    d = motor.diagnostico_presuntivo(paciente_factory(sintomas=["fiebre", "tos"]))
    # gripe 5/8 y bronquitis 5/8 empatan en 63 %; desempata prevalencia (3 > 2)
    assert _ranking(d)[:2] == [("gripe", 63), ("bronquitis", 63)]
    assert d[0]["prevalencia"] > d[1]["prevalencia"]
    assert d[0]["especialidad"] == "medicina_general"


def test_dolor_cabeza_mareo_crisis_hipertensiva(motor, paciente_factory):
    d = motor.diagnostico_presuntivo(paciente_factory(sintomas=["dolor de cabeza", "mareo"]))
    assert d[0]["enfermedad"] == "hipertension_crisis"
    assert d[0]["porcentaje"] == 56  # (3 + 2) / 9
    assert d[0]["especialidad"] == "cardiologia"


def test_orden_estable_en_varias_ejecuciones(motor, paciente_factory):
    p = paciente_factory(sintomas=["fiebre", "tos", "dolor de cabeza", "nausea"])
    resultados = [_ranking(motor.diagnostico_presuntivo(p)) for _ in range(5)]
    assert all(r == resultados[0] for r in resultados)
    # Orden: porcentaje desc, luego prevalencia desc, luego nombre
    d = motor.diagnostico_presuntivo(p)
    claves = [(-x["porcentaje"], -x["prevalencia"], x["enfermedad"]) for x in d]
    assert claves == sorted(claves)


def test_umbral_minimo(motor, paciente_factory):
    umbral = motor.umbral_diagnostico()
    assert umbral == 20
    d = motor.diagnostico_presuntivo(paciente_factory(sintomas=["fiebre", "tos", "cansancio"]))
    assert d and all(x["porcentaje"] >= umbral for x in d)


def test_fiebre_automatica_entra_al_diagnostico(motor, paciente_factory):
    con_fiebre = motor.diagnostico_presuntivo(paciente_factory(temp=38.5, sintomas=["tos"]))
    escrita = motor.diagnostico_presuntivo(paciente_factory(sintomas=["tos", "fiebre"]))
    assert _ranking(con_fiebre) == _ranking(escrita)


def test_sintomas_desconocidos(motor, paciente_factory):
    p = paciente_factory(sintomas=["tos", "dolor de rodilla", "xyz"])
    assert motor.sintomas_desconocidos(p) == ["dolor_rodilla", "xyz"]
    assert motor.sintomas_desconocidos(paciente_factory(sintomas=["tos"])) == []


def test_sin_sintomas_no_hay_diagnostico(motor, paciente_factory):
    assert motor.diagnostico_presuntivo(paciente_factory()) == []


def test_roja_preselecciona_emergencias(motor, paciente_factory):
    p = paciente_factory(sat=85, sintomas=["tos"])
    nivel = TriajeProlog(motor).clasificar(p)
    assert nivel is NivelTriaje.ROJA
    assert motor.especialidad_por_triaje(nivel) == "emergencias"


@pytest.mark.parametrize("nivel", [NivelTriaje.AMARILLA, NivelTriaje.VERDE])
def test_amarilla_y_verde_no_derivan_solas(motor, nivel):
    assert motor.especialidad_por_triaje(nivel) is None


def test_explicacion_del_porcentaje(motor, paciente_factory):
    e = motor.explicar_diagnostico(paciente_factory(sintomas=["fiebre", "tos"]), "gripe")
    assert (e["puntos"], e["total"], e["porcentaje"]) == (5, 8, 63)
    assert e["presentes"] == [("fiebre", 3), ("tos", 2)]
    assert e["ausentes"] == [("dolor_cabeza", 2), ("malestar_general", 1)]


def test_especialidades_y_nombres_visibles(motor):
    especialidades = motor.listar_especialidades()
    assert "emergencias" in especialidades and especialidades == sorted(especialidades)
    nombres = motor.nombres_visibles()
    assert nombres["migrana"] == "Migraña"
    assert all(e in nombres for e in especialidades)
