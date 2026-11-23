"""
ETAPA 1 — Análisis léxico.

Recorre el texto carácter a carácter y lo agrupa en tokens. Se escribe a mano
(sin expresiones regulares ni librerías) para que cada decisión sea visible:

    palabra   letra { letra | dígito | "_" }  -> palabra clave, IDENT o PALABRA
    número    dígito { dígito }               -> ENTERO
    cadena    '"' ... '"'                     -> CADENA (sin las comillas)
    símbolos  "(" ")" ","                     -> PAR_IZQ, PAR_DER, COMA
    "#" ...   hasta fin de línea              -> comentario (se descarta)
    espacios, tabuladores y saltos de línea   -> se descartan

Un carácter que no pertenece al lenguaje (p. ej. '@') produce un error léxico
con su línea y columna; el lexer sigue analizando para informar todos los
errores y deja un token ERROR en su lugar, que el parser salta sin repetir
el mensaje.
"""

from dataclasses import dataclass

from lenguaje.errores import LEXICO, ErrorCompilacion

# Tipos de token
PALABRAS_CLAVE = ("ESPECIALIDAD", "ENFERMEDAD", "SINTOMAS", "ESPECIALISTA", "PREVALENCIA", "FIN")
IDENT = "IDENT"          # [a-z][a-z0-9_]*
ENTERO = "ENTERO"        # [0-9]+
CADENA = "CADENA"        # "..."
PAR_IZQ = "PAR_IZQ"      # (
PAR_DER = "PAR_DER"      # )
COMA = "COMA"            # ,
PALABRA = "PALABRA"      # palabra que no es palabra clave ni IDENT válido (p. ej. "SINTOMA", "Dengue")
COMENTARIO = "COMENTARIO"  # solo si se piden (resaltado de sintaxis)
ERROR = "ERROR"          # carácter inválido (ya informado como error léxico)
EOF = "EOF"              # fin del archivo

SIMBOLOS = {"(": PAR_IZQ, ")": PAR_DER, ",": COMA}


@dataclass(frozen=True)
class Token:
    tipo: str       # una palabra clave ("FIN", ...) o IDENT, ENTERO, CADENA, ...
    valor: object   # texto del token; int para ENTERO; contenido sin comillas para CADENA
    linea: int      # empieza en 1
    columna: int    # empieza en 1
    longitud: int = 1  # caracteres que ocupa en el texto (para resaltar y señalar errores)

    def __str__(self) -> str:
        return f"{self.tipo:<13} {self.valor!r:<26} línea {self.linea}, col {self.columna}"


def es_ident_valido(palabra: str) -> bool:
    """IDENT ::= [a-z][a-z0-9_]*  (solo ASCII: los átomos de Prolog van sin tildes)."""
    if not palabra or not ("a" <= palabra[0] <= "z"):
        return False
    return all("a" <= c <= "z" or "0" <= c <= "9" or c == "_" for c in palabra)


class Lexer:
    def __init__(self, texto: str, incluir_comentarios: bool = False):
        self.texto = texto
        self.pos = 0
        self.linea = 1
        self.columna = 1
        self.incluir_comentarios = incluir_comentarios
        self.tokens: list[Token] = []
        self.errores: list[ErrorCompilacion] = []

    # --- lectura de caracteres -------------------------------------------
    def _actual(self) -> str:
        return self.texto[self.pos] if self.pos < len(self.texto) else ""

    def _avanzar(self) -> str:
        c = self.texto[self.pos]
        self.pos += 1
        if c == "\n":
            self.linea += 1
            self.columna = 1
        else:
            self.columna += 1
        return c

    def _error(self, linea: int, columna: int, mensaje: str) -> None:
        self.errores.append(ErrorCompilacion(LEXICO, linea, columna, mensaje))

    # --- análisis --------------------------------------------------------
    def analizar(self) -> list[Token]:
        """Devuelve la lista de tokens (terminada en EOF); los errores quedan en self.errores."""
        while self.pos < len(self.texto):
            c = self._actual()
            linea, columna = self.linea, self.columna

            if c in " \t\r\n":
                self._avanzar()
            elif c == "#":
                self._comentario(linea, columna)
            elif c.isalpha() or c == "_":
                self._palabra(linea, columna)
            elif c.isdigit():
                self._entero(linea, columna)
            elif c == '"':
                self._cadena(linea, columna)
            elif c in SIMBOLOS:
                self._avanzar()
                self.tokens.append(Token(SIMBOLOS[c], c, linea, columna))
            else:
                self._avanzar()
                pista = " (los pesos son enteros, sin decimales)" if c == "." else ""
                self._error(linea, columna, f"carácter inválido '{c}'{pista}")
                self.tokens.append(Token(ERROR, c, linea, columna))

        self.tokens.append(Token(EOF, "", self.linea, self.columna, 0))
        return self.tokens

    def _comentario(self, linea: int, columna: int) -> None:
        inicio = self.pos
        while self._actual() not in ("", "\n"):
            self._avanzar()
        if self.incluir_comentarios:
            texto = self.texto[inicio:self.pos]
            self.tokens.append(Token(COMENTARIO, texto, linea, columna, len(texto)))

    def _palabra(self, linea: int, columna: int) -> None:
        inicio = self.pos
        while self._actual() and (self._actual().isalnum() or self._actual() == "_"):
            self._avanzar()
        palabra = self.texto[inicio:self.pos]
        if palabra in PALABRAS_CLAVE:
            tipo = palabra                     # cada palabra clave es su propio tipo
        elif es_ident_valido(palabra):
            tipo = IDENT
        else:
            # Mayúsculas o tildes: no es léxicamente un error, pero ninguna regla
            # de la gramática la acepta; el parser lo informa con una sugerencia.
            tipo = PALABRA
        self.tokens.append(Token(tipo, palabra, linea, columna, len(palabra)))

    def _entero(self, linea: int, columna: int) -> None:
        inicio = self.pos
        while self._actual().isdigit():
            self._avanzar()
        texto = self.texto[inicio:self.pos]
        self.tokens.append(Token(ENTERO, int(texto), linea, columna, len(texto)))

    def _cadena(self, linea: int, columna: int) -> None:
        inicio = self.pos
        self._avanzar()  # comilla de apertura
        contenido = []
        while True:
            c = self._actual()
            if c in ("", "\n"):
                self._error(linea, columna, "cadena sin cerrar: falta la comilla '\"' final")
                self.tokens.append(Token(ERROR, '"', linea, columna, self.pos - inicio))
                return
            self._avanzar()
            if c == '"':
                break
            if c == "\\" and self._actual() in ('"', "\\"):
                c = self._avanzar()
            contenido.append(c)
        self.tokens.append(Token(CADENA, "".join(contenido), linea, columna, self.pos - inicio))


def tokenizar(texto: str, incluir_comentarios: bool = False) -> tuple[list[Token], list[ErrorCompilacion]]:
    """Atajo: devuelve (tokens, errores léxicos)."""
    lexer = Lexer(texto, incluir_comentarios)
    tokens = lexer.analizar()
    return tokens, lexer.errores
