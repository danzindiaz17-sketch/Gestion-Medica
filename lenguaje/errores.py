"""Error (o advertencia) de compilación común a todas las etapas."""

from dataclasses import dataclass

LEXICO = "léxico"
SINTACTICO = "sintáctico"
SEMANTICO = "semántico"


@dataclass(frozen=True)
class ErrorCompilacion:
    etapa: str
    linea: int
    columna: int
    mensaje: str

    def __str__(self) -> str:
        return f"Línea {self.linea}, col {self.columna}: {self.mensaje}"
