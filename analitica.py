"""
Módulo Analítico.
Aplica Funciones de Orden Superior (map, filter, reduce), Numpy y Pandas.
"""

from collections.abc import Callable
from functools import reduce
import numpy as np
import pandas as pd
from pacientes import Paciente

COLUMNAS = ["ID", "Fecha", "Nombre", "Edad", "Sat. O2 (%)", "P. Sistólica", "Temp (°C)",
            "FC (lpm)", "FR (rpm)", "Triaje", "Síntomas", "Diagnóstico principal", "Derivación"]

FORMATO_FECHA = "%Y-%m-%d %H:%M"


def _sin_formato(atomo: str) -> str:
    return atomo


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
    def generar_dataframe_pacientes(pacientes: list[Paciente],
                                    formatear: Callable[[str], str] | None = None) -> pd.DataFrame:
        """
        Generación de dataset estructurado usando Pandas.
        formatear convierte átomos en texto legible ("dolor_cabeza" -> "Dolor de cabeza");
        sin él, síntomas, diagnóstico y derivación quedan como átomos de Prolog.
        """
        if not pacientes:
            return pd.DataFrame(columns=COLUMNAS)
        fmt = formatear or _sin_formato

        def diagnostico_principal(p: Paciente) -> str:
            d = p.diagnostico_principal
            if d is None:
                return "Sin diagnóstico"
            # Con formato se usa el nombre con que se mostró al evaluarlo (historial)
            nombre = d.get("nombre") if formatear and d.get("nombre") else fmt(d["enfermedad"])
            return f"{nombre} ({d['porcentaje']} %)"

        data = []
        for p in pacientes:
            data.append({
                "ID": p.id_persona,
                "Fecha": p.fecha_registro.strftime(FORMATO_FECHA),
                "Nombre": p.nombre,
                "Edad": p.edad,
                "Sat. O2 (%)": p.signos_vitales.get("saturacion", np.nan),
                "P. Sistólica": p.signos_vitales.get("presion_sistolica", np.nan),
                "Temp (°C)": p.signos_vitales.get("temperatura", np.nan),
                "FC (lpm)": p.signos_vitales.get("frecuencia_cardiaca", np.nan),
                "FR (rpm)": p.signos_vitales.get("frecuencia_respiratoria", np.nan),
                "Triaje": p.triaje.value if p.triaje else "Sin triaje",
                "Síntomas": ", ".join(map(fmt, p.sintomas)) if p.sintomas else "Ninguno",
                "Diagnóstico principal": diagnostico_principal(p),
                "Derivación": ", ".join(map(fmt, p.derivaciones)) if p.derivaciones else "Sin derivar",
            })
        return pd.DataFrame(data, columns=COLUMNAS)

    @staticmethod
    def exportar_csv(pacientes: list[Paciente], ruta: str,
                     formatear: Callable[[str], str] | None = None) -> int:
        """
        Exporta el dataset a CSV con nombres legibles.
        - Separador ";": Excel con configuración regional en español usa la coma
          como separador decimal y espera ";" entre columnas. Con "," lo abre
          todo en la columna A.
        - utf-8-sig (UTF-8 con BOM) para que Excel reconozca la codificación y
          muestre las tildes.
        - Decimales con punto (36.8).
        Devuelve la cantidad de filas exportadas.
        """
        df = AnalizadorSalud.generar_dataframe_pacientes(pacientes, formatear)
        df.to_csv(ruta, index=False, sep=";", decimal=".", encoding="utf-8-sig")
        return len(df)

    @staticmethod
    def exportar_excel(pacientes: list[Paciente], ruta: str,
                       formatear: Callable[[str], str] | None = None) -> int:
        """
        Exporta el dataset a .xlsx con pandas + openpyxl:
        - encabezados en negrita y fila de encabezado congelada;
        - ancho de columnas ajustado al contenido;
        - edad y signos vitales como números y la fecha como fecha de Excel,
          no como texto, para poder ordenar, filtrar y calcular.
        Devuelve la cantidad de filas exportadas.
        """
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter

        df = AnalizadorSalud.generar_dataframe_pacientes(pacientes, formatear)
        df["Fecha"] = pd.to_datetime(df["Fecha"], format=FORMATO_FECHA)
        hoja = "Pacientes"
        with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name=hoja, index=False)
            ws = writer.sheets[hoja]
            ws.freeze_panes = "A2"
            formatos = {"Fecha": "yyyy-mm-dd hh:mm", "Temp (°C)": "0.0"}
            for i, columna in enumerate(df.columns, start=1):
                letra = get_column_letter(i)
                ws[f"{letra}1"].font = Font(bold=True)
                if columna in formatos:
                    for (celda,) in ws.iter_rows(min_row=2, min_col=i, max_col=i):
                        celda.number_format = formatos[columna]
                textos = [str(columna)] + [
                    "0000-00-00 00:00" if columna == "Fecha" else ("" if pd.isna(v) else str(v))
                    for v in df[columna]]
                ws.column_dimensions[letra].width = min(max(map(len, textos)) + 2, 60)
        return len(df)
