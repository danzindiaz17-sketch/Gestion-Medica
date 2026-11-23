"""Analítica del historial con programación funcional, NumPy y Pandas."""

from collections import Counter
from collections.abc import Callable
from functools import reduce
from itertools import chain
import numpy as np
import pandas as pd
from pacientes import Paciente
from triaje import EDAD_ADULTO_MAYOR, EDAD_NINO, NivelTriaje

COLUMNAS = ["ID", "Fecha", "Nombre", "Edad", "Sat. O2 (%)", "P. Sistólica", "Temp (°C)",
            "FC (lpm)", "FR (rpm)", "Triaje", "Síntomas", "Diagnóstico principal", "Derivación"]

FORMATO_FECHA = "%Y-%m-%d %H:%M"


def _sin_formato(atomo: str) -> str:
    return atomo


class AnalizadorSalud:
    @staticmethod
    def calcular_promedio_edad(pacientes: list[Paciente]) -> float:
        """Promedio de edad con NumPy (0.0 si no hay pacientes)."""
        if not pacientes:
            return 0.0
        edades = np.array([p.edad for p in pacientes])
        return float(np.mean(edades))

    @staticmethod
    def contar_total_sintomas(pacientes: list[Paciente]) -> int:
        """Total de síntomas registrados, con map y reduce."""
        if not pacientes:
            return 0
        cantidades = map(lambda p: len(p.sintomas), pacientes)
        return reduce(lambda acc, val: acc + val, cantidades, 0)

    @staticmethod
    def obtener_pacientes_fiebre(pacientes: list[Paciente], temp_corte: float | None = None) -> list[Paciente]:
        """Pacientes con fiebre (>= 38 °C, o >= temp_corte si se indica), con filter."""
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
        """DataFrame del historial; formatear convierte los átomos en texto legible."""
        if not pacientes:
            return pd.DataFrame(columns=COLUMNAS)
        fmt = formatear or _sin_formato

        def diagnostico_principal(p: Paciente) -> str:
            d = p.diagnostico_principal
            if d is None:
                return "Sin diagnóstico"
            # Se prefiere el nombre con que se mostró al evaluarlo: puede ya no estar en la base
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
        """Exporta el historial a CSV y devuelve la cantidad de filas."""
        df = AnalizadorSalud.generar_dataframe_pacientes(pacientes, formatear)
        # ";" y BOM: Excel en español usa la coma como decimal y sin BOM no muestra las tildes
        df.to_csv(ruta, index=False, sep=";", decimal=".", encoding="utf-8-sig")
        return len(df)

    @staticmethod
    def exportar_excel(pacientes: list[Paciente], ruta: str,
                       formatear: Callable[[str], str] | None = None) -> int:
        """Exporta el historial a .xlsx con formato y devuelve la cantidad de filas."""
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


# Datos de los gráficos: funciones puras, separadas del dibujo (graficos.py)
# para poder probarlas sin interfaz.

ETIQUETA_TRIAJE = {nivel: nivel.value.removeprefix("Urgencia ") for nivel in NivelTriaje}

SIN_DERIVAR = "Sin derivar"

# Alineados con el ajuste por edad del triaje; (etiqueta, mínima, máxima incluida o None)
GRUPOS_EDAD = [
    (f"0-{EDAD_NINO - 1}", 0, EDAD_NINO - 1),
    (f"{EDAD_NINO}-17", EDAD_NINO, 17),
    ("18-39", 18, 39),
    (f"40-{EDAD_ADULTO_MAYOR - 1}", 40, EDAD_ADULTO_MAYOR - 1),
    (f"{EDAD_ADULTO_MAYOR}+", EDAD_ADULTO_MAYOR, None),
]
GRUPOS_VULNERABLES = (GRUPOS_EDAD[0][0], GRUPOS_EDAD[-1][0])


def _ordenar_por_cantidad(conteo: Counter) -> dict[str, int]:
    """De mayor a menor; a igual cantidad, alfabético."""
    return dict(sorted(conteo.items(), key=lambda par: (-par[1], par[0])))


def conteo_por_triaje(pacientes: list[Paciente]) -> dict[str, int]:
    """Pacientes por nivel: siempre Roja, Amarilla y Verde, aunque sea 0."""
    conteo = Counter(map(lambda p: p.triaje, filter(lambda p: p.triaje is not None, pacientes)))
    return {etiqueta: conteo[nivel] for nivel, etiqueta in ETIQUETA_TRIAJE.items()}


def conteo_por_especialidad(pacientes: list[Paciente],
                            formatear: Callable[[str], str] | None = None) -> dict[str, int]:
    """Derivaciones por especialidad (incluida "Sin derivar"), de mayor a menor."""
    fmt = formatear or _sin_formato
    destinos = chain.from_iterable(
        map(lambda p: [fmt(e) for e in p.derivaciones] or [SIN_DERIVAR], pacientes))
    return _ordenar_por_cantidad(Counter(destinos))


def sintomas_mas_frecuentes(pacientes: list[Paciente], n: int = 10,
                            formatear: Callable[[str], str] | None = None) -> dict[str, int]:
    """Los n síntomas más frecuentes, de mayor a menor."""
    fmt = formatear or _sin_formato
    conteo = Counter(map(fmt, chain.from_iterable(map(lambda p: p.sintomas, pacientes))))
    return dict(list(_ordenar_por_cantidad(conteo).items())[:max(n, 0)])


def grupo_edad(edad: int) -> str:
    """Etiqueta del grupo de edad ("0-4", "5-17", "18-39", "40-64", "65+")."""
    return next(etiqueta for etiqueta, minimo, maximo in GRUPOS_EDAD
                if edad >= minimo and (maximo is None or edad <= maximo))


def conteo_por_grupo_edad(pacientes: list[Paciente]) -> dict[str, int]:
    """Pacientes por grupo de edad, siempre los 5 grupos en orden."""
    conteo = Counter(map(lambda p: grupo_edad(p.edad), pacientes))
    return {etiqueta: conteo[etiqueta] for etiqueta, _, _ in GRUPOS_EDAD}
