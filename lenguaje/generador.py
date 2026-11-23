"""Generación de código: traduce el AST a hechos Prolog con el formato de motor_diagnostico.pl."""

from __future__ import annotations

import os

from lenguaje.ast_nodos import Programa
from lenguaje.semantico import ContextoBase

VALOR_PREVALENCIA = {"rara": 1, "comun": 2, "muy_comun": 3}
ENCABEZADO = "% Generado automáticamente desde enfermedades.reglas — no editar"


def nombre_por_defecto(atomo: str) -> str:
    """Mismo formato de respaldo que formatear_nombre (gui_main.py)."""
    return atomo.replace("_", " ").strip().capitalize()


def atomo_citado(texto: str) -> str:
    """Texto como átomo Prolog entre comillas simples: Infección -> 'Infección'."""
    return "'" + texto.replace("\\", "\\\\").replace("'", "\\'") + "'"


class GeneradorProlog:
    def __init__(self, contexto: ContextoBase):
        self.ctx = contexto

    def generar(self, programa: Programa) -> tuple[list[str], str]:
        """Devuelve (hechos para assertz, texto del archivo .pl)."""
        hechos: list[str] = []
        lineas: list[str] = [ENCABEZADO, ":- encoding(utf8).", ""]

        def emitir(hecho: str) -> None:
            hechos.append(hecho)
            lineas.append(hecho + ".")

        if programa.especialidades:
            lineas.append("% --- Especialidades ---")
            for esp in programa.especialidades:
                lineas.append(f"% ESPECIALIDAD {esp.nombre} (línea {esp.linea})")
                emitir(f"especialidad({esp.nombre})")
                emitir(f"nombre_visible({esp.nombre}, "
                       f"{atomo_citado(esp.nombre_visible or nombre_por_defecto(esp.nombre))})")
            lineas.append("")

        sintomas_nuevos: list[str] = []
        for enf in programa.enfermedades:
            lineas.append(f"% --- ENFERMEDAD {enf.nombre} (línea {enf.linea}) ---")
            # enfermedad_sintoma/2 no se genera: la base la deriva de sintoma_peso/3
            for s in enf.sintomas:
                emitir(f"sintoma_peso({enf.nombre}, {s.nombre}, {s.peso})")
                if s.nombre not in self.ctx.sintomas and s.nombre not in sintomas_nuevos:
                    sintomas_nuevos.append(s.nombre)
            emitir(f"especialista_recomendado({enf.nombre}, {enf.especialista})")
            if enf.prevalencia is None:
                lineas.append("% PREVALENCIA omitida: se usa rara (1)")
            emitir(f"prevalencia({enf.nombre}, {VALOR_PREVALENCIA.get(enf.prevalencia, 1)})")
            emitir(f"nombre_visible({enf.nombre}, "
                   f"{atomo_citado(enf.nombre_visible or nombre_por_defecto(enf.nombre))})")
            lineas.append("")

        if sintomas_nuevos:
            lineas.append("% --- Síntomas nuevos (nombre visible por defecto) ---")
            for s in sintomas_nuevos:
                emitir(f"nombre_visible({s}, {atomo_citado(nombre_por_defecto(s))})")
            lineas.append("")

        return hechos, "\n".join(lineas)


def escribir_archivo(codigo: str, ruta: str) -> None:
    """Guarda el código generado."""
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(codigo)
