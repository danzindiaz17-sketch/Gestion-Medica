"""
Clasificación de triaje con el patrón Strategy.

Strategy permite cambiar el protocolo de triaje sin tocar la GUI (se inyecta
por constructor) y sirve para comparar el paradigma lógico (reglas en Prolog)
con el imperativo (las mismas reglas en Python).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING

from excepciones import DatoPacienteInvalidoError, MotorInferenciaError

if TYPE_CHECKING:  # solo para anotaciones; evita importaciones circulares
    from pacientes import Paciente, SignosVitales
    from puente_prolog import MotorDiagnostico


class NivelTriaje(Enum):
    ROJA = "Urgencia Roja"
    AMARILLA = "Urgencia Amarilla"
    VERDE = "Urgencia Verde"

    @property
    def color(self) -> str:
        """Color hexadecimal asociado al nivel."""
        return {
            NivelTriaje.ROJA: "#d32f2f",
            NivelTriaje.AMARILLA: "#f9a825",
            NivelTriaje.VERDE: "#388e3c",
        }[self]

    @classmethod
    def desde_texto(cls, texto: str) -> NivelTriaje:
        """Convierte el texto que devuelve Prolog (p. ej. 'Urgencia Roja') en un NivelTriaje."""
        limpio = str(texto).strip()
        for nivel in cls:
            if nivel.value == limpio:
                return nivel
        raise ValueError(f"Nivel de triaje desconocido: {texto!r}")


class ProtocoloTriaje(ABC):
    """Estrategia abstracta de clasificación de triaje."""

    @property
    @abstractmethod
    def nombre(self) -> str:
        """Nombre descriptivo del protocolo."""

    @abstractmethod
    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        """Devuelve el nivel de triaje del paciente."""

    @staticmethod
    def _signos(paciente: Paciente) -> SignosVitales:
        if paciente.signos is None:
            raise DatoPacienteInvalidoError("El paciente no tiene signos vitales registrados.")
        return paciente.signos


class TriajeProlog(ProtocoloTriaje):
    """Paradigma lógico: delega en nivel_triaje/3 del motor Prolog."""

    def __init__(self, motor: MotorDiagnostico):
        self.motor = motor

    @property
    def nombre(self) -> str:
        return "Prolog (nivel_triaje/3)"

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        self._signos(paciente)
        texto = self.motor.calcular_triaje(paciente)
        try:
            return NivelTriaje.desde_texto(texto)
        except ValueError as e:
            raise MotorInferenciaError(f"Prolog devolvió un triaje no reconocido: {texto!r}") from e


class TriajePython(ProtocoloTriaje):
    """Paradigma imperativo: las MISMAS reglas que nivel_triaje/3, en Python puro."""

    @property
    def nombre(self) -> str:
        return "Python (reglas imperativas)"

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        s = self._signos(paciente)
        # Igual que los cortes de Prolog: se evalúa de mayor a menor gravedad
        if s.saturacion < 90 or s.presion_sistolica > 180:
            return NivelTriaje.ROJA
        if s.saturacion <= 94 or s.presion_sistolica >= 140:
            return NivelTriaje.AMARILLA
        return NivelTriaje.VERDE
