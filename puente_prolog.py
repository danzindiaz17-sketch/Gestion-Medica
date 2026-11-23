"""Puente entre Python y el motor de inferencia Prolog (pyswip)."""

import os

from pyswip import Prolog
from excepciones import MotorInferenciaError
from pacientes import Paciente

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class MotorDiagnostico:
    def __init__(self, archivo_prolog: str = "motor_diagnostico.pl"):
        ruta = os.path.join(BASE_DIR, archivo_prolog)
        if not os.path.isfile(ruta):
            raise FileNotFoundError(f"No se encontró la base de conocimiento Prolog: {ruta}")
        try:
            self.prolog = Prolog()
            self.prolog.consult(ruta.replace("\\", "/"))
        except Exception as e:
            raise MotorInferenciaError(
                f"No se pudo cargar la base de conocimiento Prolog '{ruta}'. Detalle: {e}"
            ) from e
        self.ruta_base = ruta
        self.hechos_usuario: list[str] = []

    def _retirar(self, hechos: list[str]) -> None:
        # retract/1 quita una cláusula; como los hechos son cerrados, quita justo ese
        for hecho in hechos:
            self._consultar(f"retract({hecho})")

    def _agregar(self, hechos: list[str]) -> None:
        for hecho in hechos:
            self._consultar(f"assertz({hecho})")

    def cargar_reglas_usuario(self, hechos: list[str]) -> None:
        """Reemplaza las reglas del usuario cargadas antes por estas."""
        # assertz/retract sobre predicados dynamic: consultar otro .pl reemplazaría la base
        anteriores = self.hechos_usuario
        self._retirar(anteriores)
        self.hechos_usuario = []
        agregados: list[str] = []
        try:
            for hecho in hechos:
                self._agregar([hecho])
                agregados.append(hecho)
        except MotorInferenciaError:
            self._retirar(agregados)
            self._agregar(anteriores)
            self.hechos_usuario = anteriores
            raise
        self.hechos_usuario = list(hechos)

    def retirar_reglas_usuario(self) -> None:
        """Deja el motor solo con la base de motor_diagnostico.pl."""
        self._retirar(self.hechos_usuario)
        self.hechos_usuario = []

    def _consultar(self, query: str) -> list[dict]:
        """Todas las soluciones de la consulta; los errores de Prolog pasan a MotorInferenciaError."""
        try:
            return list(self.prolog.query(query))
        except Exception as e:
            raise MotorInferenciaError(f"Falló la consulta a Prolog '{query}'. Detalle: {e}") from e

    @staticmethod
    def _argumentos_triaje(paciente: Paciente) -> str:
        """Edad y signos en el orden de nivel_triaje/7 (valores normales si faltan)."""
        signos = paciente.signos_vitales
        sat = signos.get("saturacion", 98)
        presion = signos.get("presion_sistolica", 120)
        temp = signos.get("temperatura", 36.5)
        fc = signos.get("frecuencia_cardiaca", 75)
        fr = signos.get("frecuencia_respiratoria", 16)
        return f"{paciente.edad}, {sat}, {presion}, {temp}, {fc}, {fr}"

    def calcular_triaje(self, paciente: Paciente) -> str:
        query = f"nivel_triaje({self._argumentos_triaje(paciente)}, Nivel)"
        resultados = self._consultar(query)

        if resultados:
            return str(resultados[0]["Nivel"])
        return "Triaje Indefinido"

    def explicar_triaje(self, paciente: Paciente) -> dict:
        """Nivel, nivel base, motivos y ajuste por edad según triaje_explicado/10."""
        query = (
            f"triaje_explicado({self._argumentos_triaje(paciente)}, "
            "Nivel, Base, Motivos, Ajuste)"
        )
        resultados = self._consultar(query)
        if not resultados:
            raise MotorInferenciaError("Prolog no pudo explicar el triaje del paciente.")
        sol = resultados[0]
        ajuste = str(sol["Ajuste"])
        return {
            "nivel": str(sol["Nivel"]),
            "nivel_base": str(sol["Base"]),
            "motivos": [str(m) for m in sol["Motivos"]],
            "ajuste_edad": None if ajuste == "ninguno" else ajuste,
        }

    @staticmethod
    def _lista_sintomas(paciente: Paciente) -> str:
        """Síntomas efectivos como lista de Prolog: ['fiebre', 'tos']."""
        return "[" + ", ".join(f"'{s}'" for s in paciente.sintomas_efectivos) + "]"

    def diagnostico_presuntivo(self, paciente: Paciente) -> list[dict]:
        """Diagnósticos sobre el umbral, de más a menos probable, con su especialidad."""
        query = (
            f"diagnostico_ranking({self._lista_sintomas(paciente)}, "
            "Enfermedad, Porcentaje, Prevalencia)"
        )

        diagnosticos = []
        for solucion in self._consultar(query):
            enfermedad = str(solucion["Enfermedad"])
            diagnosticos.append({
                "enfermedad": enfermedad,
                "porcentaje": int(solucion["Porcentaje"]),
                "prevalencia": int(solucion["Prevalencia"]),
                "especialidad": self._especialidad_de(enfermedad),
            })

        # A igual porcentaje gana la más frecuente (prevalencia/2); luego, el nombre
        diagnosticos.sort(key=lambda d: (-d["porcentaje"], -d["prevalencia"], d["enfermedad"]))
        return diagnosticos

    def sintomas_desconocidos(self, paciente: Paciente) -> list[str]:
        """Síntomas que no aparecen en ninguna enfermedad (sintoma_desconocido/2)."""
        query = f"sintoma_desconocido({self._lista_sintomas(paciente)}, S)"
        return [str(sol["S"]) for sol in self._consultar(query)]

    def umbral_diagnostico(self) -> int:
        """Porcentaje mínimo para que un diagnóstico se muestre."""
        res = self._consultar("umbral_diagnostico(U)")
        return int(res[0]["U"]) if res else 0

    def nombres_visibles(self) -> dict[str, str]:
        """Átomo -> texto con tildes, según nombre_visible/2."""
        return {str(sol["A"]): str(sol["T"]) for sol in self._consultar("nombre_visible(A, T)")}

    def _especialidad_de(self, enfermedad: str) -> str:
        """Especialista recomendado por Prolog para una enfermedad."""
        res = self._consultar(f"especialista_recomendado('{enfermedad}', Esp)")
        return str(res[0]["Esp"]) if res else "medicina_general"

    def explicar_diagnostico(self, paciente: Paciente, enfermedad: str) -> dict:
        """Síntomas presentes y ausentes de un diagnóstico, con sus pesos."""
        query = (
            f"explicacion_diagnostico({self._lista_sintomas(paciente)}, '{enfermedad}', "
            "Puntos, Total, Porcentaje, Presentes, PesosPresentes, Ausentes, PesosAusentes)"
        )
        resultados = self._consultar(query)
        if not resultados:
            return {}

        sol = resultados[0]
        return {
            "enfermedad": enfermedad,
            "puntos": int(sol["Puntos"]),
            "total": int(sol["Total"]),
            "porcentaje": int(sol["Porcentaje"]),
            "presentes": [
                (str(s), int(p))
                for s, p in zip(sol["Presentes"], sol["PesosPresentes"])
            ],
            "ausentes": [
                (str(s), int(p))
                for s, p in zip(sol["Ausentes"], sol["PesosAusentes"])
            ],
        }

    def listar_especialidades(self) -> list[str]:
        """Especialidades declaradas, sin repetir y en orden alfabético."""
        query = "especialidad(Esp)"
        especialidades = {str(solucion["Esp"]) for solucion in self._consultar(query)}
        return sorted(especialidades)

    def especialidad_por_triaje(self, nivel) -> str | None:
        """Especialidad que impone el nivel de triaje (Roja -> emergencias), o None."""
        texto = getattr(nivel, "value", nivel)
        query = f"especialidad_por_triaje('{texto}', Esp)"
        resultados = self._consultar(query)
        if resultados:
            return str(resultados[0]["Esp"])
        return None
