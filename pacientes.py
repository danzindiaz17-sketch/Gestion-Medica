"""
Módulo de Gestión de Pacientes.
Aplica POO, Herencia y Estructuras de Datos.
"""

class Persona:
    def __init__(self, id_persona: str, nombre: str, edad: int):
        self.id_persona = id_persona
        self.nombre = nombre
        self.edad = edad

    def obtener_identificacion(self) -> str:
        return f"{self.nombre} (ID: {self.id_persona})"


class Paciente(Persona):
    def __init__(self, id_persona: str, nombre: str, edad: int, seguro: str):
        super().__init__(id_persona, nombre, edad)
        self.seguro = seguro
        self.sintomas: list[str] = []
        # Diccionario para registros biométricos
        self.signos_vitales: dict[str, float] = {}
        # Nivel de triaje calculado por Prolog y especialidades de derivación
        self.triaje: str = ""
        self.derivaciones: list[str] = []
 

    def registrar_signos(self, saturacion_oxigeno: float, presion_sistolica: float, temperatura: float):
        self.signos_vitales["saturacion"] = saturacion_oxigeno
        self.signos_vitales["presion_sistolica"] = presion_sistolica
        self.signos_vitales["temperatura"] = temperatura

    def agregar_sintoma(self, sintoma: str):
        self.sintomas.append(sintoma.lower())

    def derivar(self, especialidades: list[str]):
        """Guarda la lista de especialidades a las que se deriva al paciente."""
        self.derivaciones = list(especialidades)

    def obtener_resumen(self) -> tuple:
        """Retorna una tupla inmutable con el expediente resumido."""
        return (self.id_persona, self.nombre, self.edad, tuple(self.sintomas))