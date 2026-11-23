"""Análisis sintáctico: parser descendente recursivo LL(1) con recuperación de errores en modo pánico."""

import difflib

from lenguaje import lexer as lx
from lenguaje.ast_nodos import DefEnfermedad, DefEspecialidad, Programa, Sintoma
from lenguaje.errores import SINTACTICO, ErrorCompilacion
from lenguaje.lexer import Token

PREVALENCIAS = ("rara", "comun", "muy_comun")
INICIO_SENTENCIA = ("ENFERMEDAD", "ESPECIALIDAD")


class _ErrorSintactico(Exception):
    """Interrumpe la sentencia en curso; programa() la recoge y se recupera."""


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0
        self.errores: list[ErrorCompilacion] = []

    @property
    def actual(self) -> Token:
        return self.tokens[self.pos]

    def _avanzar(self) -> Token:
        token = self.actual
        if token.tipo != lx.EOF:
            self.pos += 1
        return token

    @staticmethod
    def _describir(token: Token) -> str:
        if token.tipo == lx.EOF:
            return "el fin del archivo"
        if token.tipo == lx.CADENA:
            return f'la cadena "{token.valor}"'
        return f"'{token.valor}'"

    @staticmethod
    def _sugerencia(token: Token, candidatos) -> str:
        """' — ¿quisiste decir X?' si la palabra se parece a una esperada."""
        if token.tipo not in (lx.IDENT, lx.PALABRA) + lx.PALABRAS_CLAVE:
            return ""
        texto = str(token.valor)
        # Palabras clave en mayúsculas (sintomas -> SINTOMAS), valores en minúsculas (Comun -> comun)
        normalizado = texto.upper() if any(c.isupper() for c in candidatos[0]) else texto.lower()
        parecidas = difflib.get_close_matches(normalizado, candidatos, n=1, cutoff=0.6)
        if parecidas and parecidas[0] != texto:
            return f" — ¿quisiste decir {parecidas[0]}?"
        return ""

    def _error(self, esperado: str, candidatos=(), token: Token | None = None):
        token = token or self.actual
        if token.tipo == lx.ERROR:
            # Ya se informó como error léxico: solo se abandona la sentencia
            raise _ErrorSintactico()
        mensaje = f"se esperaba {esperado} pero se encontró {self._describir(token)}"
        if candidatos:
            mensaje += self._sugerencia(token, list(candidatos))
        elif esperado.startswith("un identificador") and token.tipo == lx.PALABRA:
            mensaje += " (los identificadores van en minúsculas y sin tildes: [a-z][a-z0-9_]*)"
        self.errores.append(ErrorCompilacion(SINTACTICO, token.linea, token.columna, mensaje))
        raise _ErrorSintactico()

    def _esperar_clave(self, clave: str) -> Token:
        if self.actual.tipo != clave:
            self._error(f"'{clave}'", [clave])
        return self._avanzar()

    def _esperar(self, tipo: str, descripcion: str) -> Token:
        if self.actual.tipo != tipo:
            self._error(descripcion)
        return self._avanzar()

    def _sincronizar(self) -> None:
        """Modo pánico: salta hasta después de FIN o hasta la siguiente sentencia."""
        while self.actual.tipo not in (lx.EOF, "FIN") + INICIO_SENTENCIA:
            self._avanzar()
        if self.actual.tipo == "FIN":
            self._avanzar()

    def programa(self) -> Programa:
        """programa ::= { sentencia }"""
        prog = Programa()
        while self.actual.tipo != lx.EOF:
            inicio = self.pos
            try:
                prog.sentencias.append(self.sentencia())
            except _ErrorSintactico:
                if self.pos == inicio:
                    self._avanzar()  # garantiza progreso si el error fue en el primer token
                self._sincronizar()
        return prog

    def sentencia(self):
        """sentencia ::= def_especialidad | def_enfermedad"""
        if self.actual.tipo == "ESPECIALIDAD":
            return self.def_especialidad()
        if self.actual.tipo == "ENFERMEDAD":
            return self.def_enfermedad()
        self._error("'ENFERMEDAD' o 'ESPECIALIDAD'", INICIO_SENTENCIA)

    def def_especialidad(self) -> DefEspecialidad:
        """def_especialidad ::= "ESPECIALIDAD" IDENT [ CADENA ]"""
        inicio = self._esperar_clave("ESPECIALIDAD")
        nombre = self._esperar(lx.IDENT, "un identificador (nombre de la especialidad)")
        visible = self._avanzar().valor if self.actual.tipo == lx.CADENA else None
        return DefEspecialidad(nombre.valor, visible, inicio.linea, inicio.columna)

    def def_enfermedad(self) -> DefEnfermedad:
        """def_enfermedad ::= "ENFERMEDAD" IDENT [ CADENA ] "SINTOMAS" ... "FIN"."""
        inicio = self._esperar_clave("ENFERMEDAD")
        nombre = self._esperar(lx.IDENT, "un identificador (nombre de la enfermedad)")
        visible = self._avanzar().valor if self.actual.tipo == lx.CADENA else None

        self._esperar_clave("SINTOMAS")
        sintomas = []
        # Lista vacía tolerada: el análisis semántico da un mensaje más claro ("no tiene síntomas")
        if self.actual.tipo != "ESPECIALISTA":
            sintomas.append(self.sintoma())
            while self.actual.tipo == lx.COMA:
                self._avanzar()
                sintomas.append(self.sintoma())

        self._esperar_clave("ESPECIALISTA")
        especialista = self._esperar(lx.IDENT, "un identificador (nombre de la especialidad)")

        prevalencia = None
        if self.actual.tipo == "PREVALENCIA":
            self._avanzar()
            token = self.actual
            if token.tipo == lx.IDENT and token.valor in PREVALENCIAS:
                prevalencia = self._avanzar().valor
            else:
                self._error("'rara', 'comun' o 'muy_comun'", PREVALENCIAS)

        self._esperar_clave("FIN")
        return DefEnfermedad(
            nombre=nombre.valor, nombre_visible=visible, sintomas=sintomas,
            especialista=especialista.valor, prevalencia=prevalencia,
            linea=inicio.linea, columna=inicio.columna,
            linea_especialista=especialista.linea, columna_especialista=especialista.columna,
        )

    def sintoma(self) -> Sintoma:
        """sintoma ::= IDENT "(" ENTERO ")" """
        nombre = self._esperar(lx.IDENT, "un síntoma (identificador en minúsculas)")
        self._esperar(lx.PAR_IZQ, f"'(' después de '{nombre.valor}' (formato: sintoma(peso))")
        peso = self._esperar(lx.ENTERO, "un peso entero")
        self._esperar(lx.PAR_DER, "')'")
        return Sintoma(nombre.valor, peso.valor, nombre.linea, nombre.columna, peso.columna)


def parsear(tokens: list[Token]) -> tuple[Programa, list[ErrorCompilacion]]:
    """Atajo: devuelve (AST, errores sintácticos)."""
    parser = Parser(tokens)
    programa = parser.programa()
    return programa, parser.errores
