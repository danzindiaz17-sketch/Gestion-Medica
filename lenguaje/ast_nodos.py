"""
Nodos del árbol de sintaxis abstracta (AST).

El parser construye estos objetos; el análisis semántico y el generador solo
trabajan con ellos (ya no ven tokens ni texto). Cada nodo guarda la línea y
columna donde empieza, para que los errores semánticos señalen el lugar exacto.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Sintoma:
    """sintoma ::= IDENT "(" ENTERO ")"      p. ej. fiebre(3)"""
    nombre: str
    peso: int
    linea: int
    columna: int
    columna_peso: int = 0  # para señalar el número cuando el peso está fuera de rango


@dataclass
class DefEspecialidad:
    """def_especialidad ::= "ESPECIALIDAD" IDENT [ CADENA ]"""
    nombre: str
    nombre_visible: str | None
    linea: int
    columna: int


@dataclass
class DefEnfermedad:
    """
    def_enfermedad ::= "ENFERMEDAD" IDENT [ CADENA ]
                       "SINTOMAS" sintoma { "," sintoma }
                       "ESPECIALISTA" IDENT
                       [ "PREVALENCIA" ( "rara" | "comun" | "muy_comun" ) ]
                       "FIN"
    """
    nombre: str
    nombre_visible: str | None
    sintomas: list[Sintoma]
    especialista: str
    prevalencia: str | None   # "rara", "comun", "muy_comun" o None si se omite
    linea: int
    columna: int
    linea_especialista: int = 0
    columna_especialista: int = 0


@dataclass
class Programa:
    """programa ::= { sentencia }"""
    sentencias: list[DefEspecialidad | DefEnfermedad] = field(default_factory=list)
    linea: int = 1

    @property
    def especialidades(self) -> list[DefEspecialidad]:
        return [s for s in self.sentencias if isinstance(s, DefEspecialidad)]

    @property
    def enfermedades(self) -> list[DefEnfermedad]:
        return [s for s in self.sentencias if isinstance(s, DefEnfermedad)]


def ast_a_texto(programa: Programa) -> str:
    """Dibuja el AST como árbol de texto (para depurar y para el informe)."""
    lineas = [f"Programa ({len(programa.sentencias)} sentencias)"]
    for i, s in enumerate(programa.sentencias):
        ultima = i == len(programa.sentencias) - 1
        rama, sangria = ("└── ", "    ") if ultima else ("├── ", "│   ")
        if isinstance(s, DefEspecialidad):
            lineas.append(f"{rama}DefEspecialidad '{s.nombre}' nombre_visible={s.nombre_visible!r}  [línea {s.linea}]")
            continue
        lineas.append(f"{rama}DefEnfermedad '{s.nombre}' nombre_visible={s.nombre_visible!r}  [línea {s.linea}]")
        hijos = [f"Sintomas ({len(s.sintomas)})"]
        hijos += [f"    Sintoma '{x.nombre}' peso={x.peso}  [línea {x.linea}]" for x in s.sintomas]
        hijos.append(f"Especialista '{s.especialista}'  [línea {s.linea_especialista}]")
        hijos.append(f"Prevalencia {s.prevalencia!r}")
        for h in hijos:
            lineas.append(f"{sangria}│ {h}")
    return "\n".join(lineas)
