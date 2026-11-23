"""
Excepciones propias del sistema.

Jerarquía:
    DatoPacienteInvalidoError(ValueError)     # base de los datos de entrada
      ├─ NombreInvalidoError
      ├─ EdadInvalidaError
      └─ SignoVitalInvalidoError
    MotorInferenciaError(Exception)            # fallos al cargar o consultar Prolog

DatoPacienteInvalidoError hereda de ValueError para que el código que ya
captura ValueError siga funcionando.
"""


class DatoPacienteInvalidoError(ValueError):
    """Un dato del paciente no es válido."""


class NombreInvalidoError(DatoPacienteInvalidoError):
    """El nombre está vacío o no es texto."""

    def __init__(self, mensaje: str = "El campo 'Nombre' no puede estar vacío."):
        super().__init__(mensaje)


class EdadInvalidaError(DatoPacienteInvalidoError):
    """La edad no es un entero o está fuera de rango."""


class SignoVitalInvalidoError(DatoPacienteInvalidoError):
    """Un signo vital está fuera del rango permitido."""

    def __init__(self, campo: str, valor: float, rango: tuple):
        self.campo = campo
        self.valor = valor
        self.rango = rango
        minimo, maximo = rango
        super().__init__(
            f"{campo} fuera de rango: {valor}. Debe estar entre {minimo} y {maximo}."
        )


class MotorInferenciaError(Exception):
    """No se pudo cargar la base de conocimiento o falló una consulta a Prolog."""
