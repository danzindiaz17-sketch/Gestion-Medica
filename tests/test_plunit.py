"""Ejecuta las pruebas de Prolog (tests/test_motor.plt) con plunit."""

import os
import re
import subprocess

import pytest

from conftest import RAIZ, ruta_swipl

PLT = os.path.join("tests", "test_motor.plt")


def test_plunit_motor_diagnostico():
    swipl = ruta_swipl()
    if swipl is None:
        pytest.skip("No se encontró swipl (ni en el PATH ni en C:\\Program Files\\swipl\\bin)")
    proceso = subprocess.run([swipl, "-g", "run_tests", "-t", "halt", PLT], cwd=RAIZ,
                             capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=120)
    salida = proceso.stdout + proceso.stderr
    assert proceso.returncode == 0, salida
    # Sin fallos ni avisos (p. ej. "succeeded with choicepoint")
    assert not re.search(r"\bfailed\b|ERROR|Warning", salida), salida
    assert re.search(r"All \d+ tests passed|\d+ tests passed", salida), salida
