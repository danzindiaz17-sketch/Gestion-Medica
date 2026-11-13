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

    def diagnostico_presuntivo(self, paciente: Paciente) -> dict:
        """
        Devuelve {enfermedad: especialista} ordenado por relevancia:
        más síntomas coincidentes primero, luego mayor proporción N/Total,
        y por último por nombre (orden estable entre ejecuciones).
        """
        # Convertir lista de Python a formato Prolog: ['fiebre', 'tos']
        # Se usan los síntomas efectivos: la fiebre se agrega sola por la temperatura
        sintomas_str = "[" + ", ".join(f"'{s}'" for s in paciente.sintomas_efectivos) + "]"

        query = f"diagnostico_con_puntaje({sintomas_str}, Enfermedad, N, Total)"

        # Explotamos el Indeterminismo de Prolog para encontrar todas las enfermedades coincidentes
        puntajes = []
        for solucion in self._consultar(query):
            enf = str(solucion["Enfermedad"])
            n = int(solucion["N"])
            total = int(solucion["Total"])
            puntajes.append((enf, n, total))

        puntajes.sort(key=lambda t: (-t[1], -(t[1] / t[2]), t[0]))

        # Para cada enfermedad encontrada, inferimos el especialista
        especialistas = {}
        for enf, _, _ in puntajes:
            query_esp = f"especialista_recomendado({enf}, Esp)"
            res = self._consultar(query_esp)
            especialistas[enf] = str(res[0]["Esp"]) if res else "medicina_general"

        return especialistas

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
