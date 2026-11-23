"""Compilador: encadena lexer, parser, análisis semántico y generador."""

from __future__ import annotations

from dataclasses import dataclass, field

from lenguaje.ast_nodos import Programa
from lenguaje.errores import ErrorCompilacion
from lenguaje.generador import GeneradorProlog, escribir_archivo
from lenguaje.lexer import Lexer
from lenguaje.parser import Parser
from lenguaje.semantico import AnalizadorSemantico, ContextoBase


@dataclass
class ResultadoCompilacion:
    ok: bool
    errores: list[ErrorCompilacion] = field(default_factory=list)
    advertencias: list[ErrorCompilacion] = field(default_factory=list)
    codigo_prolog: str = ""
    ast: Programa | None = None
    hechos: list[str] = field(default_factory=list)  # para assertz, sin el punto final

    @property
    def num_enfermedades(self) -> int:
        return len(self.ast.enfermedades) if self.ast else 0

    @property
    def num_especialidades(self) -> int:
        return len(self.ast.especialidades) if self.ast else 0

    def resumen(self) -> str:
        if not self.ok:
            n = len(self.errores)
            return f"{n} error{'es' if n != 1 else ''} de compilación"
        enf, esp = self.num_enfermedades, self.num_especialidades
        return (f"Compilado: {enf} enfermedad{'es' if enf != 1 else ''}, "
                f"{esp} especialidad{'es' if esp != 1 else ''}")


def compilar(texto: str, contexto: ContextoBase | None = None,
             ruta_salida: str | None = None) -> ResultadoCompilacion:
    """Compila el texto; si no hay errores y se da ruta_salida, guarda el .pl generado."""
    contexto = contexto or ContextoBase.desde_archivo_pl()

    lexer = Lexer(texto)
    tokens = lexer.analizar()

    parser = Parser(tokens)
    ast = parser.programa()

    # Gracias a la recuperación de errores se analiza todo y se informan todos los errores
    semantico = AnalizadorSemantico(contexto)
    semantico.analizar(ast)

    errores = sorted(lexer.errores + parser.errores + semantico.errores,
                     key=lambda e: (e.linea, e.columna))
    advertencias = sorted(semantico.advertencias, key=lambda e: (e.linea, e.columna))
    if errores:
        return ResultadoCompilacion(False, errores, advertencias, ast=ast)

    hechos, codigo = GeneradorProlog(contexto).generar(ast)
    if ruta_salida:
        escribir_archivo(codigo, ruta_salida)
    return ResultadoCompilacion(True, [], advertencias, codigo, ast, hechos)
