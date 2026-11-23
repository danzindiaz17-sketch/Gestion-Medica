"""RepositorioJSON con archivos temporales (tmp_path): nunca toca datos/ real."""

import json
import types

import pytest

from pacientes import Paciente
from repositorio import RUTA_PACIENTES, RepositorioJSON, RepositorioPacientes


def crear(id_, nombre="Ana Pérez", edad=30):
    p = Paciente(id_, nombre, edad, "General")
    p.registrar_signos(saturacion_oxigeno=97, presion_sistolica=120, temperatura=36.8,
                       frecuencia_cardiaca=80, frecuencia_respiratoria=16)
    p.agregar_sintoma("tos")
    return p


@pytest.fixture
def ruta(tmp_path):
    return tmp_path / "datos" / "pacientes.json"


@pytest.fixture
def repo(ruta):
    r = RepositorioJSON(str(ruta))
    assert r.ruta != RUTA_PACIENTES
    return r


def test_repositorio_pacientes_es_abstracto():
    with pytest.raises(TypeError):
        RepositorioPacientes()  # type: ignore[abstract]


def test_primera_ejecucion_sin_archivo(repo):
    assert repo.cargar() == [] and repo.advertencias == [] and repo.ultimo_id == 0


def test_guardar_y_cargar(repo, ruta):
    originales = [crear("P-001"), crear("P-002", "José Muñoz", 70)]
    repo.guardar(originales, ultimo_id=2)
    assert ruta.exists()  # crea la carpeta si falta

    cargados = RepositorioJSON(str(ruta)).cargar()
    assert [p.a_dict() for p in cargados] == [p.a_dict() for p in originales]

    texto = ruta.read_text(encoding="utf-8")
    assert "José Muñoz" in texto           # tildes sin escapar (ensure_ascii=False)
    datos = json.loads(texto)
    assert (datos["version"], datos["ultimo_id"], len(datos["pacientes"])) == (1, 2, 2)


def test_escritura_atomica_no_deja_temporales(repo, ruta):
    repo.guardar([crear("P-001")], 1)
    repo.guardar([crear("P-001"), crear("P-002")], 2)
    assert [f.name for f in ruta.parent.iterdir()] == ["pacientes.json"]


@pytest.mark.parametrize("contenido", ["esto no es JSON {{{ ]]", '{"version": 1}', '{"version": 99, "pacientes": []}', "[]"])
def test_json_danado_se_respalda(repo, ruta, contenido):
    ruta.parent.mkdir(parents=True)
    ruta.write_text(contenido, encoding="utf-8")
    assert repo.cargar() == []
    assert len(repo.advertencias) == 1 and "dañado" in repo.advertencias[0]
    respaldos = [f.name for f in ruta.parent.iterdir()]
    assert len(respaldos) == 1 and respaldos[0].startswith("pacientes_dañado_")
    assert (ruta.parent / respaldos[0]).read_text(encoding="utf-8") == contenido  # no se pierde nada
    assert not ruta.exists()


def test_paciente_invalido_se_omite(repo, ruta):
    repo.guardar([crear("P-001"), crear("P-002", "José Muñoz"), crear("P-003")], 3)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["pacientes"][1]["signos"]["saturacion"] = 24
    ruta.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")

    cargados = repo.cargar()
    assert [p.id_persona for p in cargados] == ["P-001", "P-003"]
    assert len(repo.advertencias) == 1
    assert "P-002 (José Muñoz)" in repo.advertencias[0] and "24" in repo.advertencias[0]


def test_id_repetido_se_omite(repo, ruta):
    repo.guardar([crear("P-001"), crear("P-001", "Otra")], 1)
    assert [p.nombre for p in repo.cargar()] == ["Ana Pérez"]
    assert "repetido" in repo.advertencias[0]


# ------------------------------------------------------------- ultimo_id
def test_ultimo_id_se_conserva_al_eliminar(repo):
    p1, p2, p3 = crear("P-001"), crear("P-002"), crear("P-003")
    repo.guardar([p1, p2, p3], ultimo_id=3)
    repo.guardar([p1, p2], ultimo_id=3)        # se eliminó P-003
    cargados = repo.cargar()
    assert [p.id_persona for p in cargados] == ["P-001", "P-002"]
    assert repo.ultimo_id == 3


def test_json_anterior_sin_ultimo_id(repo, ruta):
    repo.guardar([crear("P-001")], 1)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    del datos["ultimo_id"]
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    assert len(repo.cargar()) == 1
    assert repo.ultimo_id == 0 and repo.advertencias == []


@pytest.mark.parametrize("valor", ["muchos", -1, True, 2.5])
def test_ultimo_id_invalido_avisa(repo, ruta, valor):
    repo.guardar([crear("P-001")], 1)
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["ultimo_id"] = valor
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    assert len(repo.cargar()) == 1
    assert repo.ultimo_id == 0 and "ultimo_id" in repo.advertencias[0]


@pytest.mark.tk
@pytest.mark.parametrize("ids,ultimo_id,siguiente", [
    (["P-001", "P-002"], 3, 4),      # P-003 eliminado -> P-004
    (["P-001", "P-004"], 0, 5),      # JSON anterior: el ID más alto
    (["P-001", "P-005"], 1, 6),      # ultimo_id menor (editado a mano): gana el mayor
    ([], 0, 1),
])
def test_siguiente_id_no_reutiliza_eliminados(repo, ids, ultimo_id, siguiente):
    """La regla del contador de la GUI, sin abrir ventanas (importa gui_main, que usa Tk)."""
    # exc_type=ImportError: también salta si gui_main no importa porque falta pyswip o Tk
    gui_main = pytest.importorskip("gui_main", exc_type=ImportError)
    repo.guardar([crear(i) for i in ids], ultimo_id=ultimo_id)
    cargados = repo.cargar()
    falsa_gui = types.SimpleNamespace(lista_pacientes=cargados)
    assert gui_main.MediLogicGUI.siguiente_numero_paciente(falsa_gui, repo.ultimo_id) == siguiente
