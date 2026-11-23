"""Análisis semántico: valida el AST frente a la base de conocimiento."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from lenguaje.ast_nodos import DefEnfermedad, DefEspecialidad, Programa
from lenguaje.errores import SEMANTICO, ErrorCompilacion

RUTA_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor_diagnostico.pl")


@dataclass
class ContextoBase:
    """Lo que ya define la base; se lee del .pl y no del motor, para no contar las reglas del usuario."""
    enfermedades: set[str] = field(default_factory=set)
    especialidades: set[str] = field(default_factory=set)
    sintomas: set[str] = field(default_factory=set)
    peso_min: int = 1
    peso_max: int = 5

    @classmethod
    def desde_archivo_pl(cls, ruta: str = RUTA_BASE) -> ContextoBase:
        with open(ruta, encoding="utf-8") as f:
            texto = "\n".join(linea.split("%", 1)[0] for linea in f)  # ignora hechos comentados
        ctx = cls()
        for enf, sin in re.findall(r"^\s*sintoma_peso\(\s*(\w+)\s*,\s*(\w+)\s*,\s*\d+\s*\)\.", texto, re.M):
            ctx.enfermedades.add(enf)
            ctx.sintomas.add(sin)
        ctx.especialidades.update(re.findall(r"^\s*especialidad\(\s*(\w+)\s*\)\.", texto, re.M))
        escala = re.search(r"^\s*escala_peso\(\s*(\d+)\s*,\s*(\d+)\s*\)\.", texto, re.M)
        if escala:
            ctx.peso_min, ctx.peso_max = int(escala.group(1)), int(escala.group(2))
        return ctx


class AnalizadorSemantico:
    def __init__(self, contexto: ContextoBase):
        self.ctx = contexto
        self.errores: list[ErrorCompilacion] = []
        self.advertencias: list[ErrorCompilacion] = []

    def _error(self, linea: int, columna: int, mensaje: str) -> None:
        self.errores.append(ErrorCompilacion(SEMANTICO, linea, columna, mensaje))

    def _advertencia(self, linea: int, columna: int, mensaje: str) -> None:
        self.advertencias.append(ErrorCompilacion(SEMANTICO, linea, columna, mensaje))

    def analizar(self, programa: Programa) -> None:
        # Primera pasada: un ESPECIALISTA puede usar una especialidad declarada más abajo
        declaradas: dict[str, DefEspecialidad] = {}
        for esp in programa.especialidades:
            if esp.nombre in self.ctx.especialidades:
                self._error(esp.linea, esp.columna,
                            f"la especialidad '{esp.nombre}' ya existe en la base de conocimiento")
            elif esp.nombre in declaradas:
                self._error(esp.linea, esp.columna,
                            f"especialidad '{esp.nombre}' repetida (ya se declaró en la línea "
                            f"{declaradas[esp.nombre].linea})")
            else:
                declaradas[esp.nombre] = esp

        uso_sintomas: dict[str, int] = {}
        for enf in programa.enfermedades:
            for nombre in {s.nombre for s in enf.sintomas}:
                uso_sintomas[nombre] = uso_sintomas.get(nombre, 0) + 1

        vistas: dict[str, DefEnfermedad] = {}
        for enf in programa.enfermedades:
            self._enfermedad(enf, vistas, declaradas, uso_sintomas)
            vistas.setdefault(enf.nombre, enf)

    def _enfermedad(self, enf: DefEnfermedad, vistas, declaradas, uso_sintomas) -> None:
        if enf.nombre in self.ctx.enfermedades:
            self._error(enf.linea, enf.columna,
                        f"la enfermedad '{enf.nombre}' ya existe en motor_diagnostico.pl")
        elif enf.nombre in vistas:
            self._error(enf.linea, enf.columna,
                        f"enfermedad '{enf.nombre}' repetida (ya se definió en la línea "
                        f"{vistas[enf.nombre].linea})")

        if not enf.sintomas:
            self._error(enf.linea, enf.columna, f"la enfermedad '{enf.nombre}' no tiene síntomas")

        minimo, maximo = self.ctx.peso_min, self.ctx.peso_max
        primera_vez: dict[str, int] = {}
        for s in enf.sintomas:
            if not minimo <= s.peso <= maximo:
                self._error(s.linea, s.columna_peso or s.columna,
                            f"peso {s.peso} fuera de rango ({minimo}-{maximo}) en el síntoma '{s.nombre}'")
            if s.nombre in primera_vez:
                self._error(s.linea, s.columna,
                            f"síntoma '{s.nombre}' repetido en la enfermedad '{enf.nombre}' "
                            f"(ya aparece en la línea {primera_vez[s.nombre]})")
            else:
                primera_vez[s.nombre] = s.linea
                if s.nombre not in self.ctx.sintomas and uso_sintomas.get(s.nombre, 0) == 1:
                    self._advertencia(s.linea, s.columna,
                                      f"síntoma nuevo '{s.nombre}': no lo usa ninguna otra enfermedad "
                                      f"(¿está bien escrito?)")

        if enf.especialista not in self.ctx.especialidades and enf.especialista not in declaradas:
            self._error(enf.linea_especialista or enf.linea, enf.columna_especialista or enf.columna,
                        f"la especialidad '{enf.especialista}' no existe en la base; "
                        f"declárala con: ESPECIALIDAD {enf.especialista} \"Nombre visible\"")


def analizar(programa: Programa, contexto: ContextoBase | None = None):
    """Atajo: devuelve (errores, advertencias)."""
    analizador = AnalizadorSemantico(contexto or ContextoBase.desde_archivo_pl())
    analizador.analizar(programa)
    return analizador.errores, analizador.advertencias
