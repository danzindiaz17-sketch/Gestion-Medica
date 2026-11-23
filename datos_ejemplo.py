"""
Pacientes de ejemplo para demostrar la analítica.

Aquí solo se definen los DATOS DE ENTRADA (edad, signos, síntomas): el
triaje, los diagnósticos y la especialidad se obtienen evaluando cada caso
con el motor real (Prolog), igual que un registro hecho a mano. Así los
resultados son coherentes con la base de conocimiento vigente.

Los casos cubren de niños a adultos mayores, los tres niveles de triaje,
varias enfermedades y especialidades, pacientes derivados y sin derivar, y
fechas repartidas en los últimos 30 días.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

from pacientes import Paciente

# (nombre, edad, (sat, presión, temp, FC, FR), síntomas, ¿derivar?, hace_días, hora)
# ¿derivar? = True: se deriva a la especialidad del diagnóstico principal.
# (Urgencia Roja se deriva sola a Emergencias, como en la GUI.)
CASOS = [
    ("Mateo Rojas", 3, (96, 95, 38.6, 120, 28), "tos", False, 29, 9),
    ("Valentina Cruz", 8, (98, 105, 37.0, 90, 18), "diarrea, vómito, náusea", True, 27, 11),
    ("Sofía Mendoza", 15, (97, 110, 36.8, 80, 16), "picazón, enrojecimiento de la piel", False, 26, 16),
    ("Diego Torres", 22, (97, 118, 38.4, 96, 18), "dolor de garganta, dificultad para tragar", True, 24, 10),
    ("Camila Vargas", 27, (98, 115, 36.6, 72, 14), "ardor al orinar, orina turbia", True, 22, 15),
    ("Andrés Castillo", 34, (99, 125, 36.9, 78, 15), "dolor de cabeza, náusea, sensibilidad a la luz", False, 21, 18),
    ("Lucía Herrera", 41, (93, 130, 37.2, 98, 22), "tos, dificultad respiratoria, silbido al respirar", True, 19, 8),
    ("Javier Morales", 52, (98, 190, 36.8, 95, 18), "dolor de cabeza, mareo, presión alta", False, 18, 13),
    ("Gabriela Ruiz", 47, (98, 135, 36.7, 85, 16), "sed excesiva, orina frecuente, cansancio", True, 16, 9),
    ("Fernando Silva", 68, (88, 150, 38.9, 112, 26), "tos, dificultad respiratoria, dolor de pecho", False, 15, 22),
    ("Rosa Jiménez", 74, (96, 145, 37.0, 88, 18), "tos, malestar general", False, 13, 12),
    ("Carlos Navarro", 80, (95, 130, 38.3, 92, 19), "tos, dolor de cabeza", False, 12, 7),
    ("Martina Paredes", 2, (97, 95, 37.5, 110, 24), "diarrea, vómito", True, 10, 17),
    ("Pablo Guerrero", 30, (97, 120, 38.2, 95, 18), "pérdida de olfato, tos", True, 9, 11),
    ("Elena Ortiz", 58, (97, 125, 36.5, 76, 16), "cansancio, pérdida de peso, sed excesiva", False, 7, 14),
    ("Ricardo Flores", 63, (98, 170, 36.9, 88, 17), "dolor de cabeza, mareo", True, 6, 10),
    ("Daniela Ramos", 19, (98, 112, 36.7, 74, 15), "fiebre, tos", True, 4, 19),
    ("Tomás Aguilar", 11, (97, 108, 38.1, 105, 22), "dolor de garganta, ganglios inflamados", False, 3, 9),
    ("Isabel Peña", 86, (91, 100, 36.2, 58, 14), "cansancio, malestar general", False, 1, 16),
    ("Hugo Salazar", 45, (97, 122, 37.0, 80, 16), "picazón, descamación", True, 0, 8),
]


def crear_pacientes_ejemplo(evaluar: Callable[[Paciente], dict], numero_inicial: int,
                            ahora: datetime | None = None) -> list[Paciente]:
    """
    Crea y evalúa los pacientes de ejemplo con IDs consecutivos desde numero_inicial.
    evaluar(paciente) es la misma evaluación que usa la GUI (triaje + diagnóstico
    con Prolog); debe dejar el resultado en el paciente y devolver
    {"especialidad_auto": ..., "diagnosticos": [...]}.
    """
    ahora = ahora or datetime.now()
    pacientes = []
    for i, (nombre, edad, signos, sintomas, derivar, dias, hora) in enumerate(CASOS):
        fecha = (ahora - timedelta(days=dias)).replace(hour=hora, minute=(i * 7) % 60, second=0)
        fecha = min(fecha, ahora)  # el caso de "hoy" no puede quedar en el futuro
        p = Paciente(f"P-{numero_inicial + i:03d}", nombre, edad, "General", fecha_registro=fecha)
        sat, presion, temp, fc, fr = signos
        p.registrar_signos(saturacion_oxigeno=sat, presion_sistolica=presion, temperatura=temp,
                           frecuencia_cardiaca=fc, frecuencia_respiratoria=fr)
        for s in sintomas.split(","):
            p.agregar_sintoma(s)
        p.es_ejemplo = True

        resultado = evaluar(p)
        if resultado["especialidad_auto"]:
            p.derivar([resultado["especialidad_auto"]])
        elif derivar and resultado["diagnosticos"]:
            p.derivar([resultado["diagnosticos"][0]["especialidad"]])
        pacientes.append(p)
    return pacientes
