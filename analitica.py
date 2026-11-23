"""
Módulo Analítico.
Aplica Funciones de Orden Superior (map, filter, reduce), Numpy y Pandas.
"""

from functools import reduce
import numpy as np
import pandas as pd
from pacientes import Paciente

COLUMNAS = ["ID", "Nombre", "Edad", "Sat. O2 (%)", "P. Sistólica", "Temp (°C)",
            "FC (lpm)", "FR (rpm)", "Triaje", "Síntomas"]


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
    def obtener_pacientes_fiebre(pacientes: list[Paciente], temp_corte: float | None = None) -> list[Paciente]:
        """
        Programación Funcional: filter() con una función predicado.
        Sin temp_corte usa SignosVitales.tiene_fiebre (>= 38 °C); con temp_corte usa ese umbral.
        """
        def con_fiebre(p: Paciente) -> bool:
            if p.signos is None:
                return False
            if temp_corte is None:
                return p.signos.tiene_fiebre
            return p.signos.temperatura >= temp_corte

        return list(filter(con_fiebre, pacientes))

    @staticmethod
    def generar_dataframe_pacientes(pacientes: list[Paciente]) -> pd.DataFrame:
        """Generación de dataset estructurado usando Pandas."""
        if not pacientes:
            return pd.DataFrame(columns=COLUMNAS)

        data = []
        for p in pacientes:
            data.append({
                "ID": p.id_persona,
                "Nombre": p.nombre,
                "Edad": p.edad,
                "Sat. O2 (%)": p.signos_vitales.get("saturacion", np.nan),
                "P. Sistólica": p.signos_vitales.get("presion_sistolica", np.nan),
                "Temp (°C)": p.signos_vitales.get("temperatura", np.nan),
                "FC (lpm)": p.signos_vitales.get("frecuencia_cardiaca", np.nan),
                "FR (rpm)": p.signos_vitales.get("frecuencia_respiratoria", np.nan),
                "Triaje": p.triaje.value if p.triaje else "Sin triaje",
                "Síntomas": ", ".join(p.sintomas) if p.sintomas else "Ninguno"
            })
        return pd.DataFrame(data)