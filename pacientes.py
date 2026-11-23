"""
Módulo de Gestión de Pacientes.
Aplica POO (herencia, encapsulamiento, objetos de valor) y Estructuras de Datos.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from excepciones import (DatoPacienteInvalidoError, EdadInvalidaError, NombreInvalidoError,
                         SignoVitalInvalidoError)

if TYPE_CHECKING:  # solo para anotaciones; evita importaciones circulares
    from triaje import ExplicacionTriaje, NivelTriaje

# Rangos válidos (mínimo, máximo), ambos inclusive
RANGO_EDAD = (0, 120)
RANGO_SATURACION = (50, 100)
RANGO_PRESION_SISTOLICA = (50, 300)
RANGO_TEMPERATURA = (30, 45)
RANGO_FRECUENCIA_CARDIACA = (20, 250)
RANGO_FRECUENCIA_RESPIRATORIA = (4, 60)

# Temperatura (°C) a partir de la cual se considera fiebre
UMBRAL_FIEBRE = 38.0

# Conectores que se eliminan al normalizar un síntoma
CONECTORES = {"de", "del", "la", "el", "a"}


def validar_rango(nombre_campo: str, valor: float, rango: tuple) -> None:
    """Lanza SignoVitalInvalidoError si el valor no está dentro del rango (mínimo, máximo)."""
    minimo, maximo = rango
    if not minimo <= valor <= maximo:
        raise SignoVitalInvalidoError(nombre_campo, valor, rango)


def normalizar_sintoma(texto: str) -> str:
    """
    Convierte un síntoma escrito libremente al formato de átomo de Prolog.
    Ej.: "Dolor de Cabeza" -> "dolor_cabeza", "Pérdida de olfato" -> "perdida_olfato".
    """
    texto = texto.strip().lower()
    # Quitar tildes: descomponer (NFD) y descartar las marcas diacríticas
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    texto = re.sub(r"[\s\-]+", "_", texto)
    texto = re.sub(r"[^a-z0-9_]", "", texto)
    palabras = [p for p in texto.split("_") if p and p not in CONECTORES]
    return "_".join(palabras)


@dataclass(frozen=True)
class SignosVitales:
    """
    Objeto de valor (Value Object): inmutable y siempre válido.
    Para cambiar un signo se crea un objeto nuevo.
    """
    saturacion: float
    presion_sistolica: float
    temperatura: float
    frecuencia_cardiaca: float
    frecuencia_respiratoria: float

    def __post_init__(self):
        validar_rango("Saturación de O2 (%)", self.saturacion, RANGO_SATURACION)
        validar_rango("Presión sistólica", self.presion_sistolica, RANGO_PRESION_SISTOLICA)
        validar_rango("Temperatura (°C)", self.temperatura, RANGO_TEMPERATURA)
        validar_rango("Frecuencia cardíaca (lpm)", self.frecuencia_cardiaca, RANGO_FRECUENCIA_CARDIACA)
        validar_rango("Frecuencia respiratoria (rpm)", self.frecuencia_respiratoria, RANGO_FRECUENCIA_RESPIRATORIA)

    @property
    def tiene_fiebre(self) -> bool:
        return self.temperatura >= UMBRAL_FIEBRE

    def como_dict(self) -> dict[str, float]:
        return {
            "saturacion": self.saturacion,
            "presion_sistolica": self.presion_sistolica,
            "temperatura": self.temperatura,
            "frecuencia_cardiaca": self.frecuencia_cardiaca,
            "frecuencia_respiratoria": self.frecuencia_respiratoria,
        }


class Persona:
    def __init__(self, id_persona: str, nombre: str, edad: int):
        self._id_persona = id_persona
        # Las asignaciones pasan por los setters, que validan
        self.nombre = nombre
        self.edad = edad

    @property
    def id_persona(self) -> str:
        """Identificador de solo lectura."""
        return self._id_persona

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str):
        if not isinstance(valor, str) or not valor.strip():
            raise NombreInvalidoError()
        self._nombre = valor.strip()

    @property
    def edad(self) -> int:
        return self._edad

    @edad.setter
    def edad(self, valor: int):
        minimo, maximo = RANGO_EDAD
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise EdadInvalidaError("La edad debe ser un número entero.")
        if not minimo <= valor <= maximo:
            raise EdadInvalidaError(
                f"Edad fuera de rango: {valor}. Debe estar entre {minimo} y {maximo}."
            )
        self._edad = valor

    def obtener_identificacion(self) -> str:
        return f"{self.nombre} (ID: {self.id_persona})"

    def __str__(self) -> str:
        return self.obtener_identificacion()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id_persona={self.id_persona!r}, nombre={self.nombre!r}, edad={self.edad!r})"


class Paciente(Persona):
    def __init__(self, id_persona: str, nombre: str, edad: int, seguro: str,
                 fecha_registro: datetime | None = None):
        if not isinstance(id_persona, str) or not id_persona.strip():
            raise DatoPacienteInvalidoError("El ID del paciente no puede estar vacío.")
        super().__init__(id_persona, nombre, edad)
        self.seguro = seguro
        self._sintomas: list[str] = []
        # Registro biométrico (None hasta llamar a registrar_signos)
        self.signos: SignosVitales | None = None
        # Nivel de triaje calculado y especialidades de derivación
        self.triaje: NivelTriaje | None = None
        self.derivaciones: list[str] = []
        # Historial: por qué se asignó el triaje y qué diagnósticos se mostraron
        # (se guardan tal cual; al cargar el paciente NO se vuelve a consultar Prolog)
        self.explicacion_triaje: ExplicacionTriaje | None = None
        self.diagnosticos: list[dict] = []
        # Momento del registro (sin microsegundos: se guarda en ISO 8601)
        self.fecha_registro: datetime = (fecha_registro or datetime.now()).replace(microsecond=0)
        # Paciente generado con "Cargar datos de ejemplo"
        self.es_ejemplo = False

    def registrar_signos(
        self,
        saturacion_oxigeno: float,
        presion_sistolica: float,
        temperatura: float,
        frecuencia_cardiaca: float,
        frecuencia_respiratoria: float,
    ):
        # SignosVitales valida los rangos al construirse
        self.signos = SignosVitales(
            saturacion=saturacion_oxigeno,
            presion_sistolica=presion_sistolica,
            temperatura=temperatura,
            frecuencia_cardiaca=frecuencia_cardiaca,
            frecuencia_respiratoria=frecuencia_respiratoria,
        )

    @property
    def signos_vitales(self) -> dict[str, float]:
        """Vista de solo lectura en forma de dict (compatibilidad con analitica.py y el puente)."""
        return self.signos.como_dict() if self.signos else {}

    @property
    def sintomas(self) -> tuple[str, ...]:
        """Copia inmutable; los síntomas solo se agregan con agregar_sintoma()."""
        return tuple(self._sintomas)

    @property
    def sintomas_efectivos(self) -> tuple[str, ...]:
        """
        Síntomas que se usan para el diagnóstico: si la temperatura indica fiebre
        y no se escribió el síntoma, se agrega 'fiebre' automáticamente.
        """
        if self.signos and self.signos.tiene_fiebre and "fiebre" not in self._sintomas:
            return self.sintomas + ("fiebre",)
        return self.sintomas

    def agregar_sintoma(self, sintoma: str):
        normalizado = normalizar_sintoma(sintoma)
        if normalizado and normalizado not in self._sintomas:
            self._sintomas.append(normalizado)

    def derivar(self, especialidades: list[str]):
        """Guarda la lista de especialidades a las que se deriva al paciente."""
        self.derivaciones = list(especialidades)

    @property
    def diagnostico_principal(self) -> dict | None:
        """El diagnóstico más probable que se mostró al evaluarlo (o None)."""
        return self.diagnosticos[0] if self.diagnosticos else None

    # ==========================================
    # SERIALIZACIÓN (persistencia en JSON)
    # ==========================================
    def a_dict(self) -> dict[str, Any]:
        """Representación con tipos de JSON (str, int, float, list, dict, None)."""
        exp = self.explicacion_triaje
        return {
            "id": self.id_persona,
            "nombre": self.nombre,
            "edad": self.edad,
            "seguro": self.seguro,
            "fecha_registro": self.fecha_registro.isoformat(),
            "signos": self.signos.como_dict() if self.signos else None,
            "sintomas": list(self.sintomas),
            "triaje": None if self.triaje is None else {
                "nivel": self.triaje.value,
                "nivel_base": exp.nivel_base.value if exp else self.triaje.value,
                "motivos": list(exp.motivos) if exp else [],
                "ajuste_edad": exp.ajuste_edad if exp else None,
            },
            "diagnosticos": [dict(d) for d in self.diagnosticos],
            "derivaciones": list(self.derivaciones),
            "ejemplo": self.es_ejemplo,
        }

    @classmethod
    def desde_dict(cls, d: dict[str, Any]) -> Paciente:
        """
        Reconstruye un paciente guardado con a_dict(). Pasa por las mismas
        validaciones que un registro nuevo (setters de nombre y edad,
        SignosVitales, agregar_sintoma), así un JSON editado a mano con datos
        imposibles se rechaza con DatoPacienteInvalidoError.
        """
        # Importación diferida: triaje.py importa este módulo
        from triaje import ExplicacionTriaje, NivelTriaje

        if not isinstance(d, dict):
            raise DatoPacienteInvalidoError("El registro del paciente no es un objeto JSON.")
        try:
            fecha = datetime.fromisoformat(d["fecha_registro"])
        except (KeyError, TypeError, ValueError):
            raise DatoPacienteInvalidoError(
                f"Fecha de registro inválida: {d.get('fecha_registro')!r}") from None

        p = cls(d.get("id"), d.get("nombre"), d.get("edad"), d.get("seguro", "General"), fecha)

        signos = d.get("signos")
        if signos is not None:
            try:
                p.registrar_signos(
                    saturacion_oxigeno=float(signos["saturacion"]),
                    presion_sistolica=float(signos["presion_sistolica"]),
                    temperatura=float(signos["temperatura"]),
                    frecuencia_cardiaca=float(signos["frecuencia_cardiaca"]),
                    frecuencia_respiratoria=float(signos["frecuencia_respiratoria"]),
                )
            except (KeyError, TypeError, ValueError) as e:
                if isinstance(e, DatoPacienteInvalidoError):
                    raise
                raise DatoPacienteInvalidoError(f"Signos vitales incompletos o no numéricos: {e}") from None

        for sintoma in d.get("sintomas", []):
            if not isinstance(sintoma, str):
                raise DatoPacienteInvalidoError(f"Síntoma inválido: {sintoma!r}")
            p.agregar_sintoma(sintoma)

        triaje = d.get("triaje")
        if triaje is not None:
            try:
                p.triaje = NivelTriaje.desde_texto(triaje["nivel"])
                p.explicacion_triaje = ExplicacionTriaje(
                    nivel=p.triaje,
                    nivel_base=NivelTriaje.desde_texto(triaje.get("nivel_base", triaje["nivel"])),
                    motivos=tuple(str(m) for m in triaje.get("motivos", [])),
                    ajuste_edad=triaje.get("ajuste_edad"),
                )
            except (KeyError, TypeError, ValueError) as e:
                raise DatoPacienteInvalidoError(f"Triaje inválido: {e}") from None

        diagnosticos = d.get("diagnosticos", [])
        if not isinstance(diagnosticos, list) or not all(
                isinstance(x, dict) and isinstance(x.get("enfermedad"), str)
                and isinstance(x.get("porcentaje"), int) for x in diagnosticos):
            raise DatoPacienteInvalidoError("Diagnósticos con formato inválido.")
        p.diagnosticos = [dict(x) for x in diagnosticos]

        derivaciones = d.get("derivaciones", [])
        if not isinstance(derivaciones, list) or not all(isinstance(e, str) for e in derivaciones):
            raise DatoPacienteInvalidoError("Derivaciones con formato inválido.")
        p.derivar(derivaciones)
        p.es_ejemplo = bool(d.get("ejemplo", False))
        return p

    def obtener_resumen(self) -> tuple:
        """Retorna una tupla inmutable con el expediente resumido."""
        return (self.id_persona, self.nombre, self.edad, self.sintomas)

    def __str__(self) -> str:
        nivel = self.triaje.value if self.triaje else "sin triaje"
        return f"{self.obtener_identificacion()} - {nivel}"

    def __repr__(self) -> str:
        return (
            f"Paciente(id_persona={self.id_persona!r}, nombre={self.nombre!r}, edad={self.edad!r}, "
            f"seguro={self.seguro!r}, signos={self.signos!r}, sintomas={self.sintomas!r}, "
            f"triaje={self.triaje!r}, derivaciones={self.derivaciones!r})"
        )
