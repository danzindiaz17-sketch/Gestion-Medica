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

# ==========================================
# UMBRALES DE TRIAJE
# Los mismos valores que usa nivel_triaje/7 en motor_diagnostico.pl
# ==========================================

# Saturación de O2 (%)
SATURACION_ROJA = 90          # por debajo de este valor: Roja
SATURACION_AMARILLA = 94      # entre SATURACION_ROJA y este valor: Amarilla

# Presión sistólica (mmHg)
PRESION_ROJA = 180            # por encima de este valor: Roja
PRESION_AMARILLA = 140        # entre PRESION_AMARILLA y PRESION_ROJA: Amarilla

# Temperatura (°C)
TEMPERATURA_ROJA_ALTA = 40.0  # a partir de aquí: Roja
TEMPERATURA_ROJA_BAJA = 35.0  # por debajo de aquí: Roja
TEMPERATURA_AMARILLA = 39.0   # a partir de aquí: Amarilla
TEMPERATURA_RIESGO_ANCIANO = 38.5  # con edad avanzada sube un nivel

# Frecuencia cardíaca (lpm)
FRECUENCIA_CARDIACA_ROJA_ALTA = 130
FRECUENCIA_CARDIACA_ROJA_BAJA = 40
FRECUENCIA_CARDIACA_AMARILLA_ALTA = 100
FRECUENCIA_CARDIACA_AMARILLA_BAJA = 50

# Frecuencia respiratoria (rpm)
FRECUENCIA_RESPIRATORIA_ROJA_ALTA = 30
FRECUENCIA_RESPIRATORIA_ROJA_BAJA = 8
FRECUENCIA_RESPIRATORIA_AMARILLA_ALTA = 20
FRECUENCIA_RESPIRATORIA_AMARILLA_BAJA = 12

# Edad (años) a partir de la cual la fiebre agrava el triaje
EDAD_ADULTO_MAYOR = 65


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

    def subir_nivel(self) -> NivelTriaje:
        """Sube un nivel de gravedad: Verde -> Amarilla -> Roja (Roja se mantiene)."""
        return {
            NivelTriaje.VERDE: NivelTriaje.AMARILLA,
            NivelTriaje.AMARILLA: NivelTriaje.ROJA,
            NivelTriaje.ROJA: NivelTriaje.ROJA,
        }[self]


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
    """Paradigma lógico: delega en nivel_triaje/7 del motor Prolog."""

    def __init__(self, motor: MotorDiagnostico):
        self.motor = motor

    @property
    def nombre(self) -> str:
        return "Prolog (nivel_triaje/7)"

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        self._signos(paciente)
        texto = self.motor.calcular_triaje(paciente)
        try:
            return NivelTriaje.desde_texto(texto)
        except ValueError as e:
            raise MotorInferenciaError(f"Prolog devolvió un triaje no reconocido: {texto!r}") from e


class TriajePython(ProtocoloTriaje):
    """Paradigma imperativo: las MISMAS reglas que nivel_triaje/7, en Python puro."""

    @property
    def nombre(self) -> str:
        return "Python (reglas imperativas)"

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        s = self._signos(paciente)

        # Igual que los cortes de Prolog: se evalúa de mayor a menor gravedad,
        # así el nivel base es el más grave de todos los criterios cumplidos.
        if (
            s.saturacion < SATURACION_ROJA
            or s.presion_sistolica > PRESION_ROJA
            or s.temperatura >= TEMPERATURA_ROJA_ALTA
            or s.temperatura < TEMPERATURA_ROJA_BAJA
            or s.frecuencia_cardiaca > FRECUENCIA_CARDIACA_ROJA_ALTA
            or s.frecuencia_cardiaca < FRECUENCIA_CARDIACA_ROJA_BAJA
            or s.frecuencia_respiratoria > FRECUENCIA_RESPIRATORIA_ROJA_ALTA
            or s.frecuencia_respiratoria < FRECUENCIA_RESPIRATORIA_ROJA_BAJA
        ):
            base = NivelTriaje.ROJA
        elif (
            SATURACION_ROJA <= s.saturacion <= SATURACION_AMARILLA
            or PRESION_AMARILLA <= s.presion_sistolica <= PRESION_ROJA
            or s.temperatura >= TEMPERATURA_AMARILLA
            or s.frecuencia_cardiaca > FRECUENCIA_CARDIACA_AMARILLA_ALTA
            or s.frecuencia_cardiaca < FRECUENCIA_CARDIACA_AMARILLA_BAJA
            or s.frecuencia_respiratoria > FRECUENCIA_RESPIRATORIA_AMARILLA_ALTA
            or s.frecuencia_respiratoria < FRECUENCIA_RESPIRATORIA_AMARILLA_BAJA
        ):
            base = NivelTriaje.AMARILLA
        else:
            base = NivelTriaje.VERDE

        # Ajuste por edad: un adulto mayor con fiebre sube un nivel
        if paciente.edad >= EDAD_ADULTO_MAYOR and s.temperatura >= TEMPERATURA_RIESGO_ANCIANO:
            return base.subir_nivel()
        return base
