"""
Integración de Python con el motor de inferencia Prolog usando pyswip.
"""

from pyswip import Prolog
from pacientes import Paciente

class MotorDiagnostico:
    def __init__(self, archivo_prolog: str = "motor_diagnostico.pl"):
        self.prolog = Prolog()
        self.prolog.consult(archivo_prolog)

    def calcular_triaje(self, paciente: Paciente) -> str:
        sat = paciente.signos_vitales.get("saturacion", 98)
        presion = paciente.signos_vitales.get("presion_sistolica", 120)
        
        query = f"nivel_triaje({sat}, {presion}, Nivel)"
        resultados = list(self.prolog.query(query))
        
        if resultados:
            return resultados[0]["Nivel"]
        return "Triaje Indefinido"

    def diagnostico_presuntivo(self, paciente: Paciente) -> dict:
        # Convertir lista de Python a formato Prolog: ['fiebre', 'tos']
        sintomas_str = "[" + ", ".join(f"'{s}'" for s in paciente.sintomas) + "]"
        
        query = f"posible_diagnostico({sintomas_str}, Enfermedad)"
        
        # Explotamos el Indeterminismo de Prolog para encontrar todas las enfermedades coincidentes
        enfermedades = set()
        for solucion in self.prolog.query(query):
            enfermedades.add(solucion["Enfermedad"])

        # Para cada enfermedad encontrada, inferimos el especialista
        especialistas = {}
        for enf in enfermedades:
            query_esp = f"especialista_recomendado({enf}, Esp)"
            res = list(self.prolog.query(query_esp))
            especialistas[enf] = res[0]["Esp"] if res else "Medicina General"

        return especialistas

    def listar_especialidades(self) -> list[str]:
        """
        Obtiene todas las especialidades declaradas en el archivo .pl,
        sin repetir y en orden alfabético.
        """
        # Se aprovecha el indeterminismo de Prolog para recorrer todos los hechos
        query = "especialista_recomendado(_, Esp)"
        especialidades = {solucion["Esp"] for solucion in self.prolog.query(query)}
        return sorted(especialidades)
