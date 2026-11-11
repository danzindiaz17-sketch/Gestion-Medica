"""
Módulo Analítico.
Aplica Funciones de Orden Superior (map, filter, reduce), Numpy y Pandas.
"""

from functools import reduce
import numpy as np
import pandas as pd
from pacientes import Paciente

class AnalizadorSalud:
    @staticmethod
    def calcular_promedio_edad(pacientes: list[Paciente]) -> float:
        """Uso de Numpy para cálculo estadístico de edades."""
        if not pacientes:
            return 0.0
        edades = np.array([p.edad for p in pacientes])
        return float(np.mean(edades))

    @staticmethod
    def contar_total_sintomas(pacientes: list[Paciente]) -> int:
        """Programación Funcional: reduce() y map() para acumular todos los síntomas."""
        if not pacientes:
            return 0
        cantidades = map(lambda p: len(p.sintomas), pacientes)
        return reduce(lambda acc, val: acc + val, cantidades, 0)

    @staticmethod
    def obtener_pacientes_fiebre(pacientes: list[Paciente], temp_corte: float = 38.0) -> list[Paciente]:
        """Programación Funcional: filter() con lambda."""
        return list(
            filter(
                lambda p: p.signos_vitales.get("temperatura", 0.0) >= temp_corte,
                pacientes
            )
        )

    @staticmethod
    def generar_dataframe_pacientes(pacientes: list[Paciente]) -> pd.DataFrame:
        """Generación de dataset estructurado usando Pandas."""
        if not pacientes:
            return pd.DataFrame(columns=["ID", "Nombre", "Edad", "Sat. O2 (%)", "P. Sistólica", "Temp (°C)", "Síntomas"])

        data = []
        for p in pacientes:
            data.append({
                "ID": p.id_persona,
                "Nombre": p.nombre,
                "Edad": p.edad,
                "Sat. O2 (%)": p.signos_vitales.get("saturacion", np.nan),
                "P. Sistólica": p.signos_vitales.get("presion_sistolica", np.nan),
                "Temp (°C)": p.signos_vitales.get("temperatura", np.nan),
                "Síntomas": ", ".join(p.sintomas) if p.sintomas else "Ninguno"
            })
        return pd.DataFrame(data)