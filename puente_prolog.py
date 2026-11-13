"""
Integración de Python con el motor de inferencia Prolog usando pyswip.
"""

import os

from pyswip import Prolog
from excepciones import MotorInferenciaError
from pacientes import Paciente

# Carpeta donde está este archivo (independiente del directorio de ejecución)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class MotorDiagnostico:
    def __init__(self, archivo_prolog: str = "motor_diagnostico.pl"):
        ruta = os.path.join(BASE_DIR, archivo_prolog)
        if not os.path.isfile(ruta):
            raise FileNotFoundError(f"No se encontró la base de conocimiento Prolog: {ruta}")
        try:
            self.prolog = Prolog()
            # Prolog espera "/" como separador, también en Windows
            self.prolog.consult(ruta.replace("\\", "/"))
        except Exception as e:
            raise MotorInferenciaError(
                f"No se pudo cargar la base de conocimiento Prolog '{ruta}'. Detalle: {e}"
            ) from e

    def _consultar(self, query: str) -> list[dict]:
        """Ejecuta una consulta y devuelve todas sus soluciones; traduce los errores de Prolog."""
        try:
            return list(self.prolog.query(query))
        except Exception as e:
            raise MotorInferenciaError(f"Falló la consulta a Prolog '{query}'. Detalle: {e}") from e

    def calcular_triaje(self, paciente: Paciente) -> str:
        # Si falta algún signo se usa un valor normal, como antes
        sat = paciente.signos_vitales.get("saturacion", 98)
        presion = paciente.signos_vitales.get("presion_sistolica", 120)
        temp = paciente.signos_vitales.get("temperatura", 36.5)
        fc = paciente.signos_vitales.get("frecuencia_cardiaca", 75)
        fr = paciente.signos_vitales.get("frecuencia_respiratoria", 16)

        query = (
            f"nivel_triaje({paciente.edad}, {sat}, {presion}, {temp}, {fc}, {fr}, Nivel)"
        )
        resultados = self._consultar(query)

        if resultados:
            return str(resultados[0]["Nivel"])
        return "Triaje Indefinido"

    @staticmethod
    def _lista_sintomas(paciente: Paciente) -> str:
        """Convierte los síntomas efectivos a una lista de Prolog: ['fiebre', 'tos']."""
        # Se usan los síntomas efectivos: la fiebre se agrega sola por la temperatura
        return "[" + ", ".join(f"'{s}'" for s in paciente.sintomas_efectivos) + "]"

    def diagnostico_presuntivo(self, paciente: Paciente) -> list[dict]:
        """
        Devuelve los diagnósticos ordenados de más a menos probable:
        [{"enfermedad": "gripe", "porcentaje": 72, "especialidad": "medicina_general"}, ...]
        El porcentaje lo calcula Prolog con los pesos de sintoma_peso/3 y solo
        se devuelven los que superan el umbral mínimo de la base de conocimiento.
        """
        query = f"diagnostico_probable({self._lista_sintomas(paciente)}, Enfermedad, Porcentaje)"

        # Explotamos el Indeterminismo de Prolog para encontrar todas las enfermedades coincidentes
        diagnosticos = []
        for solucion in self._consultar(query):
            enfermedad = str(solucion["Enfermedad"])
            diagnosticos.append({
                "enfermedad": enfermedad,
                "porcentaje": int(solucion["Porcentaje"]),
                "especialidad": self._especialidad_de(enfermedad),
            })

        # Orden estable: mayor porcentaje primero y, a igualdad, nombre alfabético
        diagnosticos.sort(key=lambda d: (-d["porcentaje"], d["enfermedad"]))
        return diagnosticos

    def _especialidad_de(self, enfermedad: str) -> str:
        """Especialista recomendado por Prolog para una enfermedad."""
        res = self._consultar(f"especialista_recomendado({enfermedad}, Esp)")
        return str(res[0]["Esp"]) if res else "medicina_general"

    def explicar_diagnostico(self, paciente: Paciente, enfermedad: str) -> dict:
        """
        Justificación de un diagnóstico: qué síntomas coinciden, cuáles faltan
        y con qué peso contribuye cada uno al porcentaje calculado por Prolog.
        """
        query = (
            f"explicacion_diagnostico({self._lista_sintomas(paciente)}, {enfermedad}, "
            "Puntos, Total, Porcentaje, Presentes, PesosPresentes, Ausentes, PesosAusentes)"
        )
        resultados = self._consultar(query)
        if not resultados:
            return {}

        sol = resultados[0]
        return {
            "enfermedad": enfermedad,
            "puntos": int(sol["Puntos"]),
            "total": int(sol["Total"]),
            "porcentaje": int(sol["Porcentaje"]),
            "presentes": [
                (str(s), int(p))
                for s, p in zip(sol["Presentes"], sol["PesosPresentes"])
            ],
            "ausentes": [
                (str(s), int(p))
                for s, p in zip(sol["Ausentes"], sol["PesosAusentes"])
            ],
        }

    def listar_especialidades(self) -> list[str]:
        """
        Obtiene todas las especialidades declaradas en el archivo .pl,
        sin repetir y en orden alfabético.
        """
        # Se aprovecha el indeterminismo de Prolog para recorrer todos los hechos
        query = "especialidad(Esp)"
        especialidades = {str(solucion["Esp"]) for solucion in self._consultar(query)}
        return sorted(especialidades)

    def especialidad_por_triaje(self, nivel) -> str | None:
        """
        Devuelve la especialidad que impone el nivel de triaje según Prolog
        (p. ej. 'Urgencia Roja' -> emergencias) o None si no hay derivación automática.
        """
        texto = getattr(nivel, "value", nivel)
        query = f"especialidad_por_triaje('{texto}', Esp)"
        resultados = self._consultar(query)
        if resultados:
            return str(resultados[0]["Esp"])
        return None
