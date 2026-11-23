"""Persistencia de pacientes con el patrón Repository."""

from __future__ import annotations

import json
import os
import tempfile
from abc import ABC, abstractmethod
from datetime import datetime

from excepciones import DatoPacienteInvalidoError
from pacientes import Paciente

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_PACIENTES = os.path.join(BASE_DIR, "datos", "pacientes.json")

VERSION_FORMATO = 1


class RepositorioPacientes(ABC):
    """Interfaz del almacenamiento de pacientes."""

    def __init__(self):
        self.advertencias: list[str] = []
        # Se conserva aunque ese paciente se elimine, para no reutilizar IDs
        self.ultimo_id: int = 0

    @abstractmethod
    def cargar(self) -> list[Paciente]:
        """Devuelve los pacientes guardados; los avisos quedan en self.advertencias."""

    @abstractmethod
    def guardar(self, pacientes: list[Paciente], ultimo_id: int = 0) -> None:
        """Reemplaza lo guardado por estos pacientes y el último ID asignado."""


class RepositorioJSON(RepositorioPacientes):
    """Pacientes en un JSON: {"version", "guardado", "ultimo_id", "pacientes"}."""

    def __init__(self, ruta: str = RUTA_PACIENTES):
        super().__init__()
        self.ruta = ruta

    def cargar(self) -> list[Paciente]:
        self.advertencias = []
        self.ultimo_id = 0
        if not os.path.isfile(self.ruta):
            return []

        try:
            with open(self.ruta, encoding="utf-8") as f:
                datos = json.load(f)
            registros = self._validar_estructura(datos)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as e:
            respaldo = self._respaldar_danado()
            self.advertencias.append(
                f"El archivo de pacientes estaba dañado ({e}).\n"
                f"Se guardó una copia en '{os.path.basename(respaldo)}' y se empezó con la lista vacía."
            )
            return []

        self.ultimo_id = self._leer_ultimo_id(datos)

        pacientes: list[Paciente] = []
        ids: set[str] = set()
        for i, registro in enumerate(registros, start=1):
            etiqueta = self._etiqueta(registro, i)
            try:
                paciente = Paciente.desde_dict(registro)
            except DatoPacienteInvalidoError as e:
                self.advertencias.append(f"Se omitió {etiqueta}: {e}")
                continue
            if paciente.id_persona in ids:
                self.advertencias.append(f"Se omitió {etiqueta}: el ID está repetido.")
                continue
            ids.add(paciente.id_persona)
            pacientes.append(paciente)
        return pacientes

    @staticmethod
    def _validar_estructura(datos) -> list:
        if not isinstance(datos, dict) or not isinstance(datos.get("pacientes"), list):
            raise ValueError("no tiene la lista 'pacientes'")
        version = datos.get("version")
        if version != VERSION_FORMATO:
            raise ValueError(f"versión de formato no soportada: {version!r}")
        return datos["pacientes"]

    def _leer_ultimo_id(self, datos: dict) -> int:
        valor = datos.get("ultimo_id", 0)  # los JSON anteriores no lo tienen
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            self.advertencias.append(
                f"'ultimo_id' inválido ({valor!r}): se calculará con el ID más alto de los pacientes.")
            return 0
        return valor

    @staticmethod
    def _etiqueta(registro, posicion: int) -> str:
        if isinstance(registro, dict):
            return f"el paciente {registro.get('id', '?')} ({registro.get('nombre', 'sin nombre')})"
        return f"el registro n.º {posicion}"

    def _respaldar_danado(self) -> str:
        """Renombra el archivo dañado a pacientes_dañado_<fecha>.json."""
        carpeta = os.path.dirname(self.ruta)
        base = os.path.splitext(os.path.basename(self.ruta))[0]
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        respaldo = os.path.join(carpeta, f"{base}_dañado_{sello}.json")
        n = 1
        while os.path.exists(respaldo):
            respaldo = os.path.join(carpeta, f"{base}_dañado_{sello}_{n}.json")
            n += 1
        os.replace(self.ruta, respaldo)
        return respaldo

    def guardar(self, pacientes: list[Paciente], ultimo_id: int = 0) -> None:
        """Guarda los pacientes con escritura atómica."""
        datos = {
            "version": VERSION_FORMATO,
            "guardado": datetime.now().replace(microsecond=0).isoformat(),
            "ultimo_id": ultimo_id,
            "pacientes": [p.a_dict() for p in pacientes],
        }
        carpeta = os.path.dirname(os.path.abspath(self.ruta))
        os.makedirs(carpeta, exist_ok=True)
        # Atómica: temporal + os.replace; si se corta a mitad, queda el JSON anterior entero
        descriptor, temporal = tempfile.mkstemp(dir=carpeta, prefix=".pacientes_", suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporal, self.ruta)
        except BaseException:
            if os.path.exists(temporal):
                os.remove(temporal)
            raise
