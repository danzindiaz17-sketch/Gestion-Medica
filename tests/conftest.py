"""
Configuración común de las pruebas.

- Agrega la raíz del proyecto al sys.path (también lo hace pytest.ini con
  pythonpath = .; esto cubre ejecutar un archivo suelto).
- Busca SWI-Prolog (PATH o C:\\Program Files\\swipl\\bin) para pyswip y para
  la prueba que ejecuta plunit.
- Fixture "motor" (una sola instancia por sesión): si pyswip o SWI-Prolog no
  están disponibles, las pruebas que lo piden se marcan skip, no fallan.
- Las reglas del usuario que cargue una prueba se retiran al terminar, así una
  prueba no contamina a las siguientes.
"""

from __future__ import annotations

import os
import shutil
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

CARPETAS_SWIPL = [r"C:\Program Files\swipl\bin", r"C:\Program Files (x86)\swipl\bin"]


def ruta_swipl() -> str | None:
    """Ejecutable de SWI-Prolog: el del PATH o el de la instalación por defecto en Windows."""
    encontrado = shutil.which("swipl")
    if encontrado:
        return encontrado
    for carpeta in CARPETAS_SWIPL:
        exe = os.path.join(carpeta, "swipl.exe")
        if os.path.isfile(exe):
            return exe
    return None


# pyswip necesita encontrar la DLL de SWI-Prolog: se agrega su carpeta al PATH
_swipl = ruta_swipl()
if _swipl:
    _carpeta = os.path.dirname(_swipl)
    if _carpeta not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = _carpeta + os.pathsep + os.environ.get("PATH", "")


@pytest.fixture(scope="session")
def motor():
    """MotorDiagnostico con motor_diagnostico.pl, o skip si no hay Prolog."""
    try:
        from puente_prolog import MotorDiagnostico
        m = MotorDiagnostico("motor_diagnostico.pl")
    except Exception as e:  # ImportError de pyswip, DLL no encontrada, .pl que no carga...
        pytest.skip(f"SWI-Prolog / pyswip no disponible: {e}")
    yield m
    m.retirar_reglas_usuario()


@pytest.fixture(autouse=True)
def _retirar_reglas_usuario(request):
    """Tras cada prueba que usa el motor, deja solo la base de motor_diagnostico.pl."""
    yield
    if "motor" in request.fixturenames:
        request.getfixturevalue("motor").retirar_reglas_usuario()


@pytest.fixture
def paciente_factory():
    """Crea pacientes con signos normales; cada argumento reemplaza un valor."""
    from pacientes import Paciente

    def crear(edad=30, sat=98, pas=120, temp=36.5, fc=75, fr=16, sintomas=(), id_="P-001",
              nombre="Paciente Prueba"):
        p = Paciente(id_, nombre, edad, "General")
        p.registrar_signos(saturacion_oxigeno=sat, presion_sistolica=pas, temperatura=temp,
                           frecuencia_cardiaca=fc, frecuencia_respiratoria=fr)
        for s in sintomas:
            p.agregar_sintoma(s)
        return p

    return crear
