"""
Módulo de Gestión de Pacientes.
Aplica POO, Herencia y Estructuras de Datos.
"""

import re
import unicodedata

# Rangos válidos (mínimo, máximo), ambos inclusive
RANGO_EDAD = (0, 120)
RANGO_SATURACION = (50, 100)
RANGO_PRESION_SISTOLICA = (50, 300)
RANGO_TEMPERATURA = (30, 45)

# Conectores que se eliminan al normalizar un síntoma
CONECTORES = {"de", "del", "la", "el"}


def validar_rango(nombre_campo: str, valor: float, rango: tuple) -> None:
    """Lanza ValueError si el valor no está dentro del rango (mínimo, máximo)."""
    minimo, maximo = rango
    if not minimo <= valor <= maximo:
        raise ValueError(
            f"{nombre_campo} fuera de rango: {valor}. "
            f"Debe estar entre {minimo} y {maximo}."
        )


def normalizar_sintoma(texto: str) -> str:
    """
    Convierte un síntoma escrito libremente al formato de átomo de Prolog.
    Ej.: "Dolor de Cabeza" -> "dolor_cabeza", "Pérdida de olfato" -> "perdida_olfato".
    """
    texto = texto.strip().lower()
    # Quitar tildes: descomponer (NFD) y descartar las marcas diacríticas
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    texto = re.sub(r"[\s\-]+", "_", texto)
    texto = re.sub(r"[^a-z0-9_]", "", texto)
    palabras = [p for p in texto.split("_") if p and p not in CONECTORES]
    return "_".join(palabras)


class Persona:
    def __init__(self, id_persona: str, nombre: str, edad: int):
        if not nombre or not nombre.strip():
            raise ValueError("El campo 'Nombre' no puede estar vacío.")
        validar_rango("Edad", edad, RANGO_EDAD)
        self.id_persona = id_persona
        self.nombre = nombre.strip()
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
        validar_rango("Saturación de O2 (%)", saturacion_oxigeno, RANGO_SATURACION)
        validar_rango("Presión sistólica", presion_sistolica, RANGO_PRESION_SISTOLICA)
        validar_rango("Temperatura (°C)", temperatura, RANGO_TEMPERATURA)
        self.signos_vitales["saturacion"] = saturacion_oxigeno
        self.signos_vitales["presion_sistolica"] = presion_sistolica
        self.signos_vitales["temperatura"] = temperatura

    def agregar_sintoma(self, sintoma: str):
        normalizado = normalizar_sintoma(sintoma)
        if normalizado and normalizado not in self.sintomas:
            self.sintomas.append(normalizado)

    def derivar(self, especialidades: list[str]):
        """Guarda la lista de especialidades a las que se deriva al paciente."""
        self.derivaciones = list(especialidades)

    def obtener_resumen(self) -> tuple:
        """Retorna una tupla inmutable con el expediente resumido."""
        return (self.id_persona, self.nombre, self.edad, tuple(self.sintomas))
