"""
Clasificación de triaje con el patrón Strategy.

Strategy permite cambiar el protocolo de triaje sin tocar la GUI (se inyecta
por constructor) y sirve para comparar el paradigma lógico (reglas en Prolog)
con el imperativo (las mismas reglas en Python).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from excepciones import DatoPacienteInvalidoError, MotorInferenciaError
from pacientes import UMBRAL_FIEBRE

if TYPE_CHECKING:  # solo para anotaciones; evita importaciones circulares
    from pacientes import Paciente, SignosVitales
    from puente_prolog import MotorDiagnostico

# ==========================================
# UMBRALES DE TRIAJE
# Los mismos valores que usan criterio_rojo/6 y criterio_amarillo/6
# en motor_diagnostico.pl
# ==========================================

# Saturación de O2 (%)
SATURACION_ROJA = 90          # por debajo de este valor: Roja
SATURACION_AMARILLA = 94      # entre SATURACION_ROJA y este valor: Amarilla

# Presión sistólica (mmHg)
PRESION_ROJA = 180            # por encima de este valor: Roja
PRESION_AMARILLA = 140        # entre PRESION_AMARILLA y PRESION_ROJA: Amarilla
PRESION_HIPOTENSION = 90      # por debajo de este valor: Roja

# Temperatura (°C)
TEMPERATURA_ROJA_ALTA = 40.0  # a partir de aquí: Roja
TEMPERATURA_ROJA_BAJA = 35.0  # por debajo de aquí: Roja
TEMPERATURA_AMARILLA = UMBRAL_FIEBRE  # 38 °C, el mismo de la detección automática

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

# Edades vulnerables: con fiebre (>= UMBRAL_FIEBRE) suben un nivel
EDAD_ADULTO_MAYOR = 65        # a partir de esta edad
EDAD_NINO = 5                 # por debajo de esta edad

# Motivos: textos idénticos a los de motor_diagnostico.pl, para que la
# explicación de ambos protocolos sea la misma
MOTIVO_AJUSTE_ADULTO_MAYOR = "Adulto mayor (>= 65 años) con fiebre (>= 38 °C): sube un nivel"
MOTIVO_AJUSTE_NINO = "Niño menor de 5 años con fiebre (>= 38 °C): sube un nivel"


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

    @property
    def color_fondo(self) -> str:
        """Color claro para resaltar filas de tablas."""
        return {
            NivelTriaje.ROJA: "#ffcdd2",
            NivelTriaje.AMARILLA: "#fff9c4",
            NivelTriaje.VERDE: "#c8e6c9",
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


@dataclass(frozen=True)
class ExplicacionTriaje:
    """Por qué el paciente recibió su nivel de triaje."""
    nivel: NivelTriaje              # nivel final
    nivel_base: NivelTriaje         # nivel solo por constantes vitales
    motivos: tuple[str, ...]        # criterios del nivel base que se cumplen
    ajuste_edad: str | None         # motivo del ajuste por edad, o None


def _criterios_rojos(s: SignosVitales) -> list[str]:
    """Mismo orden y textos que criterio_rojo/6."""
    criterios = [
        (s.saturacion < SATURACION_ROJA, "Saturación de O2 < 90 % (hipoxemia grave)"),
        (s.presion_sistolica > PRESION_ROJA, "Presión sistólica > 180 mmHg (crisis hipertensiva)"),
        (s.presion_sistolica < PRESION_HIPOTENSION, "Presión sistólica < 90 mmHg (hipotensión)"),
        (s.temperatura >= TEMPERATURA_ROJA_ALTA, "Temperatura >= 40 °C (hiperpirexia)"),
        (s.temperatura < TEMPERATURA_ROJA_BAJA, "Temperatura < 35 °C (hipotermia)"),
        (s.frecuencia_cardiaca > FRECUENCIA_CARDIACA_ROJA_ALTA, "Frecuencia cardíaca > 130 lpm (taquicardia grave)"),
        (s.frecuencia_cardiaca < FRECUENCIA_CARDIACA_ROJA_BAJA, "Frecuencia cardíaca < 40 lpm (bradicardia grave)"),
        (s.frecuencia_respiratoria > FRECUENCIA_RESPIRATORIA_ROJA_ALTA, "Frecuencia respiratoria > 30 rpm (taquipnea grave)"),
        (s.frecuencia_respiratoria < FRECUENCIA_RESPIRATORIA_ROJA_BAJA, "Frecuencia respiratoria < 8 rpm (bradipnea grave)"),
    ]
    return [motivo for cumple, motivo in criterios if cumple]


def _criterios_amarillos(s: SignosVitales) -> list[str]:
    """Mismo orden y textos que criterio_amarillo/6."""
    criterios = [
        (SATURACION_ROJA <= s.saturacion <= SATURACION_AMARILLA, "Saturación de O2 entre 90 y 94 % (hipoxemia moderada)"),
        (PRESION_AMARILLA <= s.presion_sistolica <= PRESION_ROJA, "Presión sistólica entre 140 y 180 mmHg (presión elevada)"),
        (s.temperatura >= TEMPERATURA_AMARILLA, "Temperatura >= 38 °C (fiebre)"),
        (s.frecuencia_cardiaca > FRECUENCIA_CARDIACA_AMARILLA_ALTA, "Frecuencia cardíaca > 100 lpm (taquicardia)"),
        (s.frecuencia_cardiaca < FRECUENCIA_CARDIACA_AMARILLA_BAJA, "Frecuencia cardíaca < 50 lpm (bradicardia)"),
        (s.frecuencia_respiratoria > FRECUENCIA_RESPIRATORIA_AMARILLA_ALTA, "Frecuencia respiratoria > 20 rpm (taquipnea)"),
        (s.frecuencia_respiratoria < FRECUENCIA_RESPIRATORIA_AMARILLA_BAJA, "Frecuencia respiratoria < 12 rpm (bradipnea)"),
    ]
    return [motivo for cumple, motivo in criterios if cumple]


class ProtocoloTriaje(ABC):
    """Estrategia abstracta de clasificación de triaje."""

    @property
    @abstractmethod
    def nombre(self) -> str:
        """Nombre descriptivo del protocolo."""

    @abstractmethod
    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        """Devuelve el nivel de triaje del paciente."""

    @abstractmethod
    def explicar(self, paciente: Paciente) -> ExplicacionTriaje:
        """Devuelve el nivel junto con los criterios y el ajuste que lo justifican."""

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

    @staticmethod
    def _a_nivel(texto: str) -> NivelTriaje:
        try:
            return NivelTriaje.desde_texto(texto)
        except ValueError as e:
            raise MotorInferenciaError(f"Prolog devolvió un triaje no reconocido: {texto!r}") from e

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        self._signos(paciente)
        return self._a_nivel(self.motor.calcular_triaje(paciente))

    def explicar(self, paciente: Paciente) -> ExplicacionTriaje:
        self._signos(paciente)
        datos = self.motor.explicar_triaje(paciente)
        return ExplicacionTriaje(
            nivel=self._a_nivel(datos["nivel"]),
            nivel_base=self._a_nivel(datos["nivel_base"]),
            motivos=tuple(datos["motivos"]),
            ajuste_edad=datos["ajuste_edad"],
        )


class TriajePython(ProtocoloTriaje):
    """Paradigma imperativo: las MISMAS reglas que nivel_triaje/7, en Python puro."""

    @property
    def nombre(self) -> str:
        return "Python (reglas imperativas)"

    def clasificar(self, paciente: Paciente) -> NivelTriaje:
        return self.explicar(paciente).nivel

    def explicar(self, paciente: Paciente) -> ExplicacionTriaje:
        s = self._signos(paciente)

        # Igual que los cortes de Prolog: se evalúa de mayor a menor gravedad,
        # así el nivel base es el más grave de todos los criterios cumplidos.
        motivos = _criterios_rojos(s)
        if motivos:
            base = NivelTriaje.ROJA
        else:
            motivos = _criterios_amarillos(s)
            base = NivelTriaje.AMARILLA if motivos else NivelTriaje.VERDE

        # Ajuste por edad: adulto mayor o niño pequeño con fiebre sube un nivel
        ajuste = None
        if s.temperatura >= UMBRAL_FIEBRE:
            if paciente.edad >= EDAD_ADULTO_MAYOR:
                ajuste = MOTIVO_AJUSTE_ADULTO_MAYOR
            elif paciente.edad < EDAD_NINO:
                ajuste = MOTIVO_AJUSTE_NINO

        nivel = base.subir_nivel() if ajuste else base
        return ExplicacionTriaje(nivel=nivel, nivel_base=base, motivos=tuple(motivos), ajuste_edad=ajuste)
