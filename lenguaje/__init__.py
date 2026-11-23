"""Lenguaje de reglas para definir enfermedades y su compilador a Prolog."""

from lenguaje.compilador import ResultadoCompilacion, compilar
from lenguaje.errores import ErrorCompilacion

__all__ = ["compilar", "ResultadoCompilacion", "ErrorCompilacion"]
