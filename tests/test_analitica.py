"""Analítica: funciones puras de conteo, métricas y exportación (sin Prolog ni Tk)."""

import csv
from datetime import datetime

import pytest

import analitica
from analitica import COLUMNAS, AnalizadorSalud
from pacientes import Paciente
from triaje import NivelTriaje

R, A, V = NivelTriaje.ROJA, NivelTriaje.AMARILLA, NivelTriaje.VERDE


def crear(id_, edad, triaje, sintomas, derivaciones=(), temp=36.8, nombre=None):
    p = Paciente(id_, nombre or f"Paciente {id_}", edad, "General", fecha_registro=datetime(2026, 11, 1, 10, 0))
    p.registrar_signos(saturacion_oxigeno=97, presion_sistolica=120, temperatura=temp,
                       frecuencia_cardiaca=80, frecuencia_respiratoria=16)
    for s in sintomas:
        p.agregar_sintoma(s)
    p.triaje = triaje
    p.derivar(list(derivaciones))
    return p


@pytest.fixture
def pacientes():
    return [
        crear("P-001", 2, R, ["tos", "dolor de cabeza"], ["emergencias"], temp=39),
        crear("P-002", 4, A, ["tos"], temp=38.2),
        crear("P-003", 5, V, ["diarrea"], ["gastroenterologia"]),
        crear("P-004", 17, V, ["tos", "diarrea"]),
        crear("P-005", 18, A, ["dolor de cabeza"], ["neumologia", "cardiologia"]),
        crear("P-006", 39, V, []),
        crear("P-007", 40, V, ["tos"], ["neumologia"]),
        crear("P-008", 64, A, ["mareo"]),
        crear("P-009", 65, R, ["tos", "mareo"], ["emergencias"], temp=38.5, nombre="José Muñoz"),
    ]


def legible(atomo):
    return atomo.replace("_", " ").capitalize()


# ---------------------------------------------------------------- conteos
def test_conteo_por_triaje(pacientes):
    c = analitica.conteo_por_triaje(pacientes)
    assert c == {"Roja": 2, "Amarilla": 3, "Verde": 4}
    assert list(c) == ["Roja", "Amarilla", "Verde"]


def test_conteo_por_triaje_ignora_sin_triaje(pacientes):
    pacientes[0].triaje = None
    assert analitica.conteo_por_triaje(pacientes) == {"Roja": 1, "Amarilla": 3, "Verde": 4}


def test_conteo_por_especialidad(pacientes):
    c = analitica.conteo_por_especialidad(pacientes)
    # P-005 cuenta en dos; a igual cantidad, orden alfabético
    assert list(c.items()) == [("Sin derivar", 4), ("emergencias", 2), ("neumologia", 2),
                               ("cardiologia", 1), ("gastroenterologia", 1)]


def test_conteo_por_especialidad_con_formato(pacientes):
    c = analitica.conteo_por_especialidad(pacientes, legible)
    assert c["Emergencias"] == 2 and c["Sin derivar"] == 4


def test_sintomas_mas_frecuentes(pacientes):
    assert analitica.sintomas_mas_frecuentes(pacientes, formatear=legible) == \
        {"Tos": 5, "Diarrea": 2, "Dolor cabeza": 2, "Mareo": 2}
    assert analitica.sintomas_mas_frecuentes(pacientes, n=1) == {"tos": 5}
    assert analitica.sintomas_mas_frecuentes(pacientes, n=0) == {}


def test_conteo_por_grupo_edad(pacientes):
    c = analitica.conteo_por_grupo_edad(pacientes)
    assert list(c.items()) == [("0-4", 2), ("5-17", 2), ("18-39", 2), ("40-64", 2), ("65+", 1)]


@pytest.mark.parametrize("edad,grupo", [(0, "0-4"), (4, "0-4"), (5, "5-17"), (17, "5-17"), (18, "18-39"),
                                        (39, "18-39"), (40, "40-64"), (64, "40-64"), (65, "65+"), (120, "65+")])
def test_grupo_edad_limites(edad, grupo):
    assert analitica.grupo_edad(edad) == grupo


def test_grupos_vulnerables_alineados_con_triaje():
    from triaje import EDAD_ADULTO_MAYOR, EDAD_NINO
    assert analitica.GRUPOS_VULNERABLES == (f"0-{EDAD_NINO - 1}", f"{EDAD_ADULTO_MAYOR}+")


def test_funciones_con_lista_vacia():
    assert analitica.conteo_por_triaje([]) == {"Roja": 0, "Amarilla": 0, "Verde": 0}
    assert analitica.conteo_por_especialidad([]) == {}
    assert analitica.sintomas_mas_frecuentes([]) == {}
    assert analitica.conteo_por_grupo_edad([]) == {"0-4": 0, "5-17": 0, "18-39": 0, "40-64": 0, "65+": 0}
    assert AnalizadorSalud.calcular_promedio_edad([]) == 0.0
    assert AnalizadorSalud.contar_total_sintomas([]) == 0
    assert list(AnalizadorSalud.generar_dataframe_pacientes([]).columns) == COLUMNAS


def test_funciones_puras_no_modifican_la_lista(pacientes):
    antes = [p.a_dict() for p in pacientes]
    for f in (analitica.conteo_por_triaje, analitica.conteo_por_especialidad,
              analitica.sintomas_mas_frecuentes, analitica.conteo_por_grupo_edad):
        assert f(pacientes) == f(pacientes)
    assert [p.a_dict() for p in pacientes] == antes


# --------------------------------------------------------------- métricas
def test_promedio_de_edad(pacientes):
    assert AnalizadorSalud.calcular_promedio_edad(pacientes) == pytest.approx(254 / 9)


def test_total_sintomas_y_fiebre(pacientes):
    assert AnalizadorSalud.contar_total_sintomas(pacientes) == 11
    assert [p.id_persona for p in AnalizadorSalud.obtener_pacientes_fiebre(pacientes)] == ["P-001", "P-002", "P-009"]
    assert len(AnalizadorSalud.obtener_pacientes_fiebre(pacientes, temp_corte=39)) == 1


# ------------------------------------------------------------ exportación
def test_exportar_csv(pacientes, tmp_path):
    ruta = tmp_path / "pacientes.csv"
    assert AnalizadorSalud.exportar_csv(pacientes, str(ruta), legible) == 9
    crudo = ruta.read_bytes()
    assert crudo.startswith(b"\xef\xbb\xbf")  # utf-8-sig para Excel
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert filas[0] == COLUMNAS and len(filas) == 10
    assert all(len(fila) == 13 for fila in filas)
    jose = filas[9]
    assert jose[2] == "José Muñoz" and jose[6] == "38.5"  # decimales con punto
    assert jose[12] == "Emergencias"


def test_exportar_excel(pacientes, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    ruta = tmp_path / "pacientes.xlsx"
    assert AnalizadorSalud.exportar_excel(pacientes, str(ruta), legible) == 9
    ws = openpyxl.load_workbook(ruta)["Pacientes"]
    assert [c.value for c in ws[1]] == COLUMNAS
    assert ws.max_row == 10 and ws.max_column == 13
    assert all(c.font.bold for c in ws[1])
    assert ws.freeze_panes == "A2"
    fila = [c.value for c in ws[10]]
    assert fila[2] == "José Muñoz"
    assert isinstance(fila[1], datetime)                   # fecha como fecha
    assert isinstance(fila[3], int) and fila[6] == 38.5    # números como números
