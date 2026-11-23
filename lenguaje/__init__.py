"""
Mini-lenguaje de reglas para definir enfermedades (DSL) y su compilador a Prolog.

Etapas (un módulo por etapa):
    lexer.py      -> análisis léxico      (texto   -> tokens)
    parser.py     -> análisis sintáctico  (tokens  -> AST, ver ast_nodos.py)
    semantico.py  -> análisis semántico   (AST     -> errores / advertencias)
    generador.py  -> generación de código (AST     -> hechos Prolog)
    compilador.py -> encadena las 4 etapas: compilar(texto) -> ResultadoCompilacion

Escrito en Python puro: sin librerías de parsing.
"""

from lenguaje.compilador import ResultadoCompilacion, compilar
from lenguaje.errores import ErrorCompilacion

__all__ = ["compilar", "ResultadoCompilacion", "ErrorCompilacion"]
