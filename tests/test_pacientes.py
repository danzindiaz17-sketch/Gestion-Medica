"""Pacientes: validaciones, encapsulamiento, SignosVitales, síntomas y serialización."""

import dataclasses
from datetime import datetime

import pytest

from excepciones import (DatoPacienteInvalidoError, EdadInvalidaError, NombreInvalidoError,
                         SignoVitalInvalidoError)
from pacientes import (RANGO_EDAD, RANGO_FRECUENCIA_CARDIACA, RANGO_FRECUENCIA_RESPIRATORIA,
                       RANGO_PRESION_SISTOLICA, RANGO_SATURACION, RANGO_TEMPERATURA, Paciente,
                       SignosVitales, normalizar_sintoma)

NORMALES = dict(saturacion=98, presion_sistolica=120, temperatura=36.5,
                frecuencia_cardiaca=75, frecuencia_respiratoria=16)

# (campo de SignosVitales, rango, paso para salirse del rango)
SIGNOS = [
    ("saturacion", RANGO_SATURACION, 0.1),
    ("presion_sistolica", RANGO_PRESION_SISTOLICA, 1),
    ("temperatura", RANGO_TEMPERATURA, 0.1),
    ("frecuencia_cardiaca", RANGO_FRECUENCIA_CARDIACA, 1),
    ("frecuencia_respiratoria", RANGO_FRECUENCIA_RESPIRATORIA, 1),
]


def signos(**cambios) -> SignosVitales:
    return SignosVitales(**{**NORMALES, **cambios})


# ----------------------------------------------------------------- nombre
@pytest.mark.parametrize("nombre", ["", "   ", None, 123])
def test_nombre_invalido(nombre):
    with pytest.raises(NombreInvalidoError):
        Paciente("P-001", nombre, 30, "General")


def test_nombre_se_guarda_sin_espacios_extremos():
    assert Paciente("P-001", "  Ana Pérez ", 30, "General").nombre == "Ana Pérez"


# ------------------------------------------------------------------- edad
@pytest.mark.parametrize("edad", list(RANGO_EDAD))
def test_edad_en_limites_pasa(edad):
    assert Paciente("P-001", "Ana", edad, "General").edad == edad


@pytest.mark.parametrize("edad", [RANGO_EDAD[0] - 1, RANGO_EDAD[1] + 1, 30.5, "30", True, None])
def test_edad_invalida(edad):
    with pytest.raises(EdadInvalidaError):
        Paciente("P-001", "Ana", edad, "General")


def test_id_vacio_falla():
    with pytest.raises(DatoPacienteInvalidoError):
        Paciente("  ", "Ana", 30, "General")


# ----------------------------------------------------------- signos vitales
@pytest.mark.parametrize("campo,rango,_paso", SIGNOS)
@pytest.mark.parametrize("extremo", [0, 1], ids=["minimo", "maximo"])
def test_signo_en_su_limite_exacto_pasa(campo, rango, _paso, extremo):
    s = signos(**{campo: rango[extremo]})
    assert getattr(s, campo) == rango[extremo]


@pytest.mark.parametrize("campo,rango,paso", SIGNOS)
@pytest.mark.parametrize("extremo", [0, 1], ids=["bajo_minimo", "sobre_maximo"])
def test_signo_fuera_de_limite_falla(campo, rango, paso, extremo):
    valor = rango[0] - paso if extremo == 0 else rango[1] + paso
    with pytest.raises(SignoVitalInvalidoError) as info:
        signos(**{campo: valor})
    # La excepción propia trae el dato que falló
    assert info.value.valor == valor
    assert info.value.rango == rango
    assert isinstance(info.value, DatoPacienteInvalidoError)  # jerarquía propia
    assert isinstance(info.value, ValueError)


def test_registrar_signos_valida():
    p = Paciente("P-001", "Ana", 30, "General")
    with pytest.raises(SignoVitalInvalidoError):
        p.registrar_signos(saturacion_oxigeno=24, presion_sistolica=120, temperatura=36.5,
                           frecuencia_cardiaca=75, frecuencia_respiratoria=16)
    assert p.signos is None  # no quedó a medias


def test_signos_vitales_es_inmutable():
    s = signos()
    with pytest.raises(dataclasses.FrozenInstanceError):
        s.temperatura = 39  # type: ignore[misc]


@pytest.mark.parametrize("temp,fiebre", [(37.9, False), (38.0, True), (40.0, True)])
def test_tiene_fiebre(temp, fiebre):
    assert signos(temperatura=temp).tiene_fiebre is fiebre


# --------------------------------------------------------- encapsulamiento
def test_id_es_de_solo_lectura():
    p = Paciente("P-001", "Ana", 30, "General")
    with pytest.raises(AttributeError):
        p.id_persona = "P-999"  # type: ignore[misc]
    assert p.id_persona == "P-001"


def test_setter_de_edad_valida_al_asignar():
    p = Paciente("P-001", "Ana", 30, "General")
    with pytest.raises(EdadInvalidaError):
        p.edad = 150
    assert p.edad == 30
    p.edad = 31
    assert p.edad == 31


def test_sintomas_es_una_tupla_no_modificable():
    p = Paciente("P-001", "Ana", 30, "General")
    p.agregar_sintoma("tos")
    assert isinstance(p.sintomas, tuple)
    with pytest.raises(AttributeError):
        p.sintomas.append("fiebre")  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        p.sintomas = ("fiebre",)  # type: ignore[misc]
    assert p.sintomas == ("tos",)


# ---------------------------------------------------------------- síntomas
@pytest.mark.parametrize("texto,esperado", [
    ("tos", "tos"),
    ("Dolor de Cabeza", "dolor_cabeza"),
    ("  FIEBRE  ", "fiebre"),
    ("Pérdida de olfato", "perdida_olfato"),
    ("náusea", "nausea"),
    ("Silbido al respirar", "silbido_al_respirar"),  # "al" no es conector
    ("dolor-de-pecho", "dolor_pecho"),
    ("Enrojecimiento de la piel", "enrojecimiento_piel"),
    ("dificultad   respiratoria", "dificultad_respiratoria"),
    ("vómito!!", "vomito"),
    ("", ""),
])
def test_normalizar_sintoma(texto, esperado):
    assert normalizar_sintoma(texto) == esperado


def test_agregar_sintoma_normaliza_y_no_duplica():
    p = Paciente("P-001", "Ana", 30, "General")
    for s in ["Dolor de cabeza", "dolor cabeza", "DOLOR DE CABEZA", "", "  "]:
        p.agregar_sintoma(s)
    assert p.sintomas == ("dolor_cabeza",)


def test_fiebre_automatica_por_temperatura(paciente_factory):
    p = paciente_factory(temp=38.5, sintomas=["tos"])
    assert p.sintomas == ("tos",)                       # lo escrito no cambia
    assert p.sintomas_efectivos == ("tos", "fiebre")    # se agrega para el diagnóstico


def test_fiebre_automatica_no_se_duplica(paciente_factory):
    p = paciente_factory(temp=39, sintomas=["fiebre", "tos"])
    assert p.sintomas_efectivos.count("fiebre") == 1


def test_sin_fiebre_no_se_agrega(paciente_factory):
    assert "fiebre" not in paciente_factory(temp=37.9, sintomas=["tos"]).sintomas_efectivos


# ---------------------------------------------------- a_dict / desde_dict
def _paciente_completo():
    from triaje import ExplicacionTriaje, NivelTriaje
    p = Paciente("P-007", "José Muñoz", 70, "General", fecha_registro=datetime(2026, 11, 1, 9, 30, 15, 999))
    p.registrar_signos(saturacion_oxigeno=93, presion_sistolica=150, temperatura=38.4,
                       frecuencia_cardiaca=105, frecuencia_respiratoria=22)
    for s in ["tos", "dolor de cabeza"]:
        p.agregar_sintoma(s)
    p.triaje = NivelTriaje.ROJA
    p.explicacion_triaje = ExplicacionTriaje(
        nivel=NivelTriaje.ROJA, nivel_base=NivelTriaje.AMARILLA,
        motivos=("Temperatura >= 38 °C (fiebre)",), ajuste_edad="Adulto mayor ...")
    p.diagnosticos = [{"enfermedad": "gripe", "porcentaje": 88, "especialidad": "medicina_general",
                       "nombre": "Gripe", "nombre_especialidad": "Medicina general"}]
    p.derivar(["emergencias"])
    p.es_ejemplo = True
    return p


def test_ida_y_vuelta_a_dict_desde_dict():
    original = _paciente_completo()
    copia = Paciente.desde_dict(original.a_dict())
    assert copia.a_dict() == original.a_dict()
    assert copia.fecha_registro == datetime(2026, 11, 1, 9, 30, 15)  # sin microsegundos
    assert copia.explicacion_triaje == original.explicacion_triaje
    assert copia.diagnostico_principal["enfermedad"] == "gripe"


def test_a_dict_usa_solo_tipos_json():
    import json
    d = _paciente_completo().a_dict()
    assert json.loads(json.dumps(d, ensure_ascii=False)) == d


@pytest.mark.parametrize("cambio,excepcion", [
    ({"edad": 200}, EdadInvalidaError),
    ({"nombre": ""}, NombreInvalidoError),
    ({"fecha_registro": "ayer"}, DatoPacienteInvalidoError),
    ({"triaje": {"nivel": "Urgencia Azul"}}, DatoPacienteInvalidoError),
    ({"diagnosticos": [{"enfermedad": "gripe", "porcentaje": "mucho"}]}, DatoPacienteInvalidoError),
    ({"derivaciones": "emergencias"}, DatoPacienteInvalidoError),
])
def test_desde_dict_rechaza_datos_invalidos(cambio, excepcion):
    d = {**_paciente_completo().a_dict(), **cambio}
    with pytest.raises(excepcion):
        Paciente.desde_dict(d)


def test_desde_dict_valida_signos():
    d = _paciente_completo().a_dict()
    d["signos"]["saturacion"] = 24
    with pytest.raises(SignoVitalInvalidoError):
        Paciente.desde_dict(d)
