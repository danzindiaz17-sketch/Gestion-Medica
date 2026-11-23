"""
Triaje: límites exactos de cada criterio, ajuste por edad y equivalencia
entre TriajeProlog (nivel_triaje/7) y TriajePython.

Los valores salen de criterio_rojo/6 y criterio_amarillo/6 en
motor_diagnostico.pl. Paciente base: 30 años, Sat 98, PAS 120, 36.5 °C,
FC 75, FR 16 (Verde); cada caso cambia un solo valor.
"""

import random

import pytest

from pacientes import (RANGO_FRECUENCIA_CARDIACA, RANGO_FRECUENCIA_RESPIRATORIA, RANGO_PRESION_SISTOLICA,
                       RANGO_SATURACION, RANGO_TEMPERATURA)
from triaje import (MOTIVO_AJUSTE_ADULTO_MAYOR, MOTIVO_AJUSTE_NINO, NivelTriaje, ProtocoloTriaje,
                    TriajeProlog, TriajePython)

R, A, V = NivelTriaje.ROJA, NivelTriaje.AMARILLA, NivelTriaje.VERDE

# (id, cambios sobre el paciente base, nivel esperado)
LIMITES = [
    # Saturación de O2: Roja < 90 <= Amarilla <= 94 < Verde
    ("sat_89.9", {"sat": 89.9}, R),
    ("sat_90", {"sat": 90}, A),
    ("sat_94", {"sat": 94}, A),
    ("sat_95", {"sat": 95}, V),
    # Presión sistólica: Roja < 90 (hipotensión) | 140 <= Amarilla <= 180 < Roja
    ("pas_89", {"pas": 89}, R),
    ("pas_90", {"pas": 90}, V),
    ("pas_139", {"pas": 139}, V),
    ("pas_140", {"pas": 140}, A),
    ("pas_180", {"pas": 180}, A),
    ("pas_181", {"pas": 181}, R),
    # Temperatura: Roja < 35 | 38 <= Amarilla < 40 <= Roja
    ("temp_34.9", {"temp": 34.9}, R),
    ("temp_35", {"temp": 35}, V),
    ("temp_37.9", {"temp": 37.9}, V),
    ("temp_38", {"temp": 38.0}, A),
    ("temp_39.9", {"temp": 39.9}, A),
    ("temp_40", {"temp": 40}, R),
    # Frecuencia cardíaca: Roja < 40 | Amarilla < 50 | Verde 50..100 | Amarilla > 100 | Roja > 130
    ("fc_39", {"fc": 39}, R),
    ("fc_40", {"fc": 40}, A),
    ("fc_49", {"fc": 49}, A),
    ("fc_50", {"fc": 50}, V),
    ("fc_100", {"fc": 100}, V),
    ("fc_101", {"fc": 101}, A),
    ("fc_130", {"fc": 130}, A),
    ("fc_131", {"fc": 131}, R),
    # Frecuencia respiratoria: Roja < 8 | Amarilla < 12 | Verde 12..20 | Amarilla > 20 | Roja > 30
    ("fr_7", {"fr": 7}, R),
    ("fr_8", {"fr": 8}, A),
    ("fr_11", {"fr": 11}, A),
    ("fr_12", {"fr": 12}, V),
    ("fr_20", {"fr": 20}, V),
    ("fr_21", {"fr": 21}, A),
    ("fr_30", {"fr": 30}, A),
    ("fr_31", {"fr": 31}, R),
    # Ajuste por edad con fiebre (>= 38 °C): >= 65 o < 5 sube un nivel
    ("edad_64_fiebre", {"edad": 64, "temp": 38.5}, A),
    ("edad_65_fiebre", {"edad": 65, "temp": 38.5}, R),
    ("edad_5_fiebre", {"edad": 5, "temp": 38.5}, A),
    ("edad_4_fiebre", {"edad": 4, "temp": 38.5}, R),
    ("edad_65_sin_fiebre", {"edad": 65, "temp": 37.9}, V),
    ("edad_4_sin_fiebre", {"edad": 4, "temp": 37.9}, V),
    ("edad_65_fiebre_38_exacta", {"edad": 65, "temp": 38.0}, R),
    ("edad_90_hiperpirexia_se_mantiene_roja", {"edad": 90, "temp": 40.5}, R),
]
IDS = [caso[0] for caso in LIMITES]


def _explicacion(e):
    return (e.nivel, e.nivel_base, e.motivos, e.ajuste_edad)


@pytest.fixture(scope="module")
def prolog(motor):
    return TriajeProlog(motor)


# ------------------------------------------------------------ TriajePython
@pytest.mark.parametrize("_id,cambios,esperado", LIMITES, ids=IDS)
def test_limites_python(paciente_factory, _id, cambios, esperado):
    assert TriajePython().clasificar(paciente_factory(**cambios)) is esperado


# ------------------------------------------------------------ TriajeProlog
@pytest.mark.parametrize("_id,cambios,esperado", LIMITES, ids=IDS)
def test_limites_prolog(prolog, paciente_factory, _id, cambios, esperado):
    assert prolog.clasificar(paciente_factory(**cambios)) is esperado


# ---------------------------------------------------------- Equivalencia
@pytest.mark.parametrize("_id,cambios,_esperado", LIMITES, ids=IDS)
def test_equivalencia_en_limites(prolog, paciente_factory, _id, cambios, _esperado):
    p = paciente_factory(**cambios)
    assert _explicacion(prolog.explicar(p)) == _explicacion(TriajePython().explicar(p))


# Banda normal de cada signo (Verde). Si se sorteara cada signo en todo su
# rango válido, casi nunca saldrían los cinco normales a la vez y no habría
# casos Verdes; por eso cada signo cae en su banda normal con probabilidad 0.7
# y, si no, en cualquier punto de su rango válido (incluidos los extremos).
NORMAL = {"sat": (95, 100), "pas": (90, 139), "temp": (35.0, 37.9), "fc": (50, 100), "fr": (12, 20)}
RANGOS = {"sat": RANGO_SATURACION, "pas": RANGO_PRESION_SISTOLICA, "temp": RANGO_TEMPERATURA,
          "fc": RANGO_FRECUENCIA_CARDIACA, "fr": RANGO_FRECUENCIA_RESPIRATORIA}
DECIMALES = {"sat": 1, "pas": 0, "temp": 1, "fc": 0, "fr": 0}


def _casos_aleatorios(n=1000, semilla=42):
    rnd = random.Random(semilla)  # equivale a random.seed(42), sin tocar el estado global

    def valor(signo):
        rango = NORMAL[signo] if rnd.random() < 0.7 else RANGOS[signo]
        return round(rnd.uniform(*rango), DECIMALES[signo]) if DECIMALES[signo] else rnd.randint(*rango)

    return [dict(edad=rnd.randint(0, 120), **{signo: valor(signo) for signo in NORMAL}) for _ in range(n)]


def test_equivalencia_1000_casos_aleatorios(prolog, paciente_factory):
    casos = _casos_aleatorios()
    python = TriajePython()
    distintos = []
    niveles = set()
    for caso in casos:
        p = paciente_factory(**caso)
        esperado = _explicacion(python.explicar(p))
        obtenido = _explicacion(prolog.explicar(p))
        niveles.add(esperado[0])
        if obtenido != esperado:
            distintos.append((caso, esperado, obtenido))
    assert not distintos, f"{len(distintos)} casos difieren; el primero: {distintos[0]}"
    assert niveles == {R, A, V}  # la muestra cubre los tres niveles


def test_clasificar_coincide_con_explicar(prolog, paciente_factory):
    p = paciente_factory(edad=70, temp=38.2)
    assert prolog.clasificar(p) is prolog.explicar(p).nivel is TriajePython().clasificar(p) is R


# ------------------------------------------------------- Explicación
def test_motivos_y_ajuste_adulto_mayor(paciente_factory):
    e = TriajePython().explicar(paciente_factory(edad=70, temp=38.2))
    assert e.nivel_base is A and e.nivel is R
    assert e.motivos == ("Temperatura >= 38 °C (fiebre)",)
    assert e.ajuste_edad == MOTIVO_AJUSTE_ADULTO_MAYOR


def test_ajuste_nino(paciente_factory):
    assert TriajePython().explicar(paciente_factory(edad=2, temp=38.6)).ajuste_edad == MOTIVO_AJUSTE_NINO


def test_roja_reune_todos_los_motivos_rojos(paciente_factory):
    e = TriajePython().explicar(paciente_factory(sat=85, pas=190, fc=140))
    assert e.nivel is R and len(e.motivos) == 3


def test_verde_sin_motivos(paciente_factory):
    e = TriajePython().explicar(paciente_factory())
    assert (e.nivel, e.motivos, e.ajuste_edad) == (V, (), None)


# ------------------------------------------------------- Strategy
def test_protocolo_triaje_no_se_puede_instanciar():
    with pytest.raises(TypeError):
        ProtocoloTriaje()  # type: ignore[abstract]


def test_paciente_sin_signos_falla():
    from excepciones import DatoPacienteInvalidoError
    from pacientes import Paciente
    with pytest.raises(DatoPacienteInvalidoError):
        TriajePython().clasificar(Paciente("P-001", "Ana", 30, "General"))


@pytest.mark.parametrize("nivel,siguiente", [(V, A), (A, R), (R, R)])
def test_subir_nivel(nivel, siguiente):
    assert nivel.subir_nivel() is siguiente


def test_nivel_desde_texto():
    assert NivelTriaje.desde_texto(" Urgencia Roja ") is R
    with pytest.raises(ValueError):
        NivelTriaje.desde_texto("Urgencia Azul")
