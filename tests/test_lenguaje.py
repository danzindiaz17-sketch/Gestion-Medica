"""Lenguaje de reglas: lexer, parser, análisis semántico, generador y carga en el motor."""

import os

import pytest

from lenguaje import compilar
from lenguaje.errores import LEXICO, SEMANTICO, SINTACTICO
from lenguaje.lexer import tokenizar
from lenguaje.parser import parsear
from lenguaje.ast_nodos import DefEnfermedad, DefEspecialidad

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DENGUE = '''ESPECIALIDAD infectologia "Infectología"

ENFERMEDAD dengue "Dengue"
  SINTOMAS fiebre(3), dolor_muscular(4), sarpullido(4), dolor_cabeza(2)
  ESPECIALISTA infectologia
  PREVALENCIA comun
FIN
'''


def errores(texto):
    """[(etapa, línea, mensaje)] de compilar el texto."""
    return [(e.etapa, e.linea, e.mensaje) for e in compilar(texto).errores]


def enfermedad(cuerpo_sintomas="tos(1)", especialista="neumologia", extra="", nombre="x"):
    return f"ENFERMEDAD {nombre}\n  SINTOMAS {cuerpo_sintomas}\n  ESPECIALISTA {especialista}\n{extra}FIN\n"


# ------------------------------------------------------------------ lexer
def test_lexer_tokens_y_posiciones():
    tokens, errs = tokenizar('ENFERMEDAD dengue "Dengue"\n  SINTOMAS fiebre(3), tos(2)\nFIN # comentario')
    assert errs == []
    assert [(t.tipo, t.valor, t.linea, t.columna) for t in tokens] == [
        ("ENFERMEDAD", "ENFERMEDAD", 1, 1),
        ("IDENT", "dengue", 1, 12),
        ("CADENA", "Dengue", 1, 19),
        ("SINTOMAS", "SINTOMAS", 2, 3),
        ("IDENT", "fiebre", 2, 12),
        ("PAR_IZQ", "(", 2, 18),
        ("ENTERO", 3, 2, 19),
        ("PAR_DER", ")", 2, 20),
        ("COMA", ",", 2, 21),
        ("IDENT", "tos", 2, 23),
        ("PAR_IZQ", "(", 2, 26),
        ("ENTERO", 2, 2, 27),
        ("PAR_DER", ")", 2, 28),
        ("FIN", "FIN", 3, 1),
        ("EOF", "", 3, 17),  # justo después del último carácter
    ]


def test_lexer_comentarios_solo_si_se_piden():
    tokens, _ = tokenizar("# hola\nFIN", incluir_comentarios=True)
    assert tokens[0].tipo == "COMENTARIO" and tokens[0].linea == 1


def test_lexer_palabra_no_clave():
    tokens, _ = tokenizar("SINTOMA Dengue")
    assert [t.tipo for t in tokens[:2]] == ["PALABRA", "PALABRA"]


# ----------------------------------------------------------------- parser
def test_parser_ast_del_dengue():
    tokens, _ = tokenizar(DENGUE)
    programa, errs = parsear(tokens)
    assert errs == []
    esp, enf = programa.sentencias
    assert isinstance(esp, DefEspecialidad)
    assert (esp.nombre, esp.nombre_visible, esp.linea) == ("infectologia", "Infectología", 1)
    assert isinstance(enf, DefEnfermedad)
    assert (enf.nombre, enf.nombre_visible, enf.especialista, enf.prevalencia, enf.linea) == \
        ("dengue", "Dengue", "infectologia", "comun", 3)
    assert [(s.nombre, s.peso) for s in enf.sintomas] == \
        [("fiebre", 3), ("dolor_muscular", 4), ("sarpullido", 4), ("dolor_cabeza", 2)]
    assert all(s.linea == 4 for s in enf.sintomas)
    assert (enf.linea_especialista, enf.columna_especialista) == (5, 16)


def test_parser_prevalencia_y_nombre_visible_opcionales():
    tokens, _ = tokenizar(enfermedad())
    programa, errs = parsear(tokens)
    assert errs == []
    assert (programa.enfermedades[0].nombre_visible, programa.enfermedades[0].prevalencia) == (None, None)


# ------------------------------------------------------ errores léxicos
def test_error_lexico_caracter_invalido():
    errs = compilar(enfermedad("fiebre(2) @ tos(1)")).errores
    assert [(e.etapa, e.linea, e.columna) for e in errs] == [(LEXICO, 2, 22)]
    assert "'@'" in errs[0].mensaje


def test_error_lexico_cadena_sin_cerrar():
    errs = errores('ESPECIALIDAD infectologia "Infectología\n')
    assert errs and errs[0][:2] == (LEXICO, 1)


# --------------------------------------------------- errores sintácticos
@pytest.mark.parametrize("texto,linea,sugerencia", [
    ("ENFERMEDAD x\n  SINTOMA tos(1)\n  ESPECIALISTA neumologia\nFIN\n", 2, "¿quisiste decir SINTOMAS?"),
    ("ENFERMEDAD x\n  SINTOMAS tos(1)\n  ESPECIALISTAS neumologia\nFIN\n", 3, "¿quisiste decir ESPECIALISTA?"),
    (enfermedad(extra="  PREVALENCIA común\n"), 4, "¿quisiste decir comun?"),
    (enfermedad(extra="  PREVALENCIA Comun\n"), 4, "¿quisiste decir comun?"),
])
def test_error_sintactico_con_sugerencia(texto, linea, sugerencia):
    errs = errores(texto)
    assert len(errs) == 1
    etapa, l, mensaje = errs[0]
    assert (etapa, l) == (SINTACTICO, linea)
    assert sugerencia in mensaje


def test_error_sintactico_falta_fin():
    texto = "ENFERMEDAD x\n  SINTOMAS tos(1)\n  ESPECIALISTA neumologia\n\n" + enfermedad(nombre="y")
    errs = errores(texto)
    assert errs == [(SINTACTICO, 5, "se esperaba 'FIN' pero se encontró 'ENFERMEDAD'")]


def test_error_sintactico_identificador_con_mayuscula():
    (etapa, linea, mensaje), = errores(enfermedad(nombre="Dengue"))
    assert (etapa, linea) == (SINTACTICO, 1)
    assert "minúsculas y sin tildes" in mensaje


def test_error_sintactico_peso_no_numerico():
    (etapa, linea, _), = errores(enfermedad("tos(alto)"))
    assert (etapa, linea) == (SINTACTICO, 2)


# ---------------------------------------------------- errores semánticos
@pytest.mark.parametrize("texto,linea,fragmento", [
    (enfermedad("tos(7)"), 2, "peso 7 fuera de rango (1-5)"),
    (enfermedad("tos(0)"), 2, "peso 0 fuera de rango (1-5)"),
    (enfermedad("tos(2),\n           tos(1)"), 3, "síntoma 'tos' repetido"),
    (enfermedad(especialista="infectologia"), 3, "la especialidad 'infectologia' no existe"),
    (enfermedad(nombre="gripe"), 1, "la enfermedad 'gripe' ya existe"),
    (enfermedad() + enfermedad(), 5, "enfermedad 'x' repetida (ya se definió en la línea 1)"),
    ("ESPECIALIDAD neumologia\n", 1, "la especialidad 'neumologia' ya existe"),
    ("ESPECIALIDAD a\nESPECIALIDAD a\n", 2, "especialidad 'a' repetida"),
    ("ENFERMEDAD x\n  SINTOMAS\n  ESPECIALISTA neumologia\nFIN\n", 1, "no tiene síntomas"),
], ids=["peso_alto", "peso_cero", "sintoma_repetido", "especialista_inexistente",
        "enfermedad_existente", "enfermedad_repetida", "especialidad_existente",
        "especialidad_repetida", "sin_sintomas"])
def test_error_semantico(texto, linea, fragmento):
    errs = errores(texto)
    assert len(errs) == 1, errs
    etapa, l, mensaje = errs[0]
    assert (etapa, l) == (SEMANTICO, linea)
    assert fragmento in mensaje


def test_especialista_declarado_mas_abajo_es_valido():
    r = compilar(enfermedad(especialista="infectologia") + 'ESPECIALIDAD infectologia "Infectología"\n')
    assert r.ok, r.errores


def test_advertencia_sintoma_nuevo():
    r = compilar(DENGUE)
    assert r.ok
    assert [(a.linea, a.columna) for a in r.advertencias] == [(4, 23), (4, 42)]
    assert "dolor_muscular" in r.advertencias[0].mensaje


def test_archivo_con_varios_errores_los_reporta_todos():
    with open(os.path.join(RAIZ, "reglas", "ejemplo_errores.reglas"), encoding="utf-8") as f:
        r = compilar(f.read())
    assert not r.ok and r.codigo_prolog == "" and r.hechos == []
    assert [(e.etapa, e.linea) for e in r.errores] == [
        (SEMANTICO, 5),    # peso 7
        (SEMANTICO, 5),    # fiebre repetida
        (SEMANTICO, 6),    # infectologia no existe
        (SEMANTICO, 10),   # gripe ya existe
        (SINTACTICO, 16),  # SINTOMA -> SINTOMAS
        (LEXICO, 21),      # '@'
        (SINTACTICO, 29),  # falta FIN
        (SINTACTICO, 32),  # común -> comun
    ]
    assert r.resumen() == "8 errores de compilación"


def test_archivo_del_usuario_compila():
    with open(os.path.join(RAIZ, "reglas", "enfermedades.reglas"), encoding="utf-8") as f:
        assert compilar(f.read()).ok


# -------------------------------------------------------------- generador
def test_generador_hechos_del_dengue():
    r = compilar(DENGUE)
    assert r.hechos == [
        "especialidad(infectologia)",
        "nombre_visible(infectologia, 'Infectología')",
        "sintoma_peso(dengue, fiebre, 3)",
        "sintoma_peso(dengue, dolor_muscular, 4)",
        "sintoma_peso(dengue, sarpullido, 4)",
        "sintoma_peso(dengue, dolor_cabeza, 2)",
        "especialista_recomendado(dengue, infectologia)",
        "prevalencia(dengue, 2)",
        "nombre_visible(dengue, 'Dengue')",
        "nombre_visible(dolor_muscular, 'Dolor muscular')",
        "nombre_visible(sarpullido, 'Sarpullido')",
    ]
    # El .pl generado tiene cada hecho terminado en punto
    assert all(h + "." in r.codigo_prolog for h in r.hechos)
    assert r.resumen() == "Compilado: 1 enfermedad, 1 especialidad"


def test_generador_prevalencia_omitida_es_rara():
    assert "prevalencia(x, 1)" in compilar(enfermedad()).hechos


def test_compilar_escribe_archivo_solo_si_se_pide(tmp_path):
    salida = tmp_path / "generado.pl"
    compilar(DENGUE, ruta_salida=str(salida))
    assert salida.read_text(encoding="utf-8").startswith("% Generado automáticamente")
    compilar(enfermedad(nombre="gripe"), ruta_salida=str(tmp_path / "no.pl"))
    assert not (tmp_path / "no.pl").exists()


# ----------------------------------------------- carga en el motor (Prolog)
def _contar(motor, consulta):
    return len(list(motor.prolog.query(consulta)))


def test_cargar_dengue_cambia_el_diagnostico(motor, paciente_factory):
    p = paciente_factory(sintomas=["fiebre", "dolor muscular", "sarpullido"])
    antes = motor.diagnostico_presuntivo(p)
    assert "dengue" not in [d["enfermedad"] for d in antes]
    assert motor.sintomas_desconocidos(p) == ["dolor_muscular", "sarpullido"]

    motor.cargar_reglas_usuario(compilar(DENGUE).hechos)
    despues = motor.diagnostico_presuntivo(p)
    assert (despues[0]["enfermedad"], despues[0]["porcentaje"]) == ("dengue", 85)  # 11 / 13
    assert despues[0]["especialidad"] == "infectologia"
    assert motor.sintomas_desconocidos(p) == []
    assert "infectologia" in motor.listar_especialidades()
    assert motor.nombres_visibles()["infectologia"] == "Infectología"


def test_recompilar_no_duplica(motor):
    total_base = _contar(motor, "sintoma_peso(_, _, _)")
    for _ in range(3):
        motor.cargar_reglas_usuario(compilar(DENGUE).hechos)
    assert _contar(motor, "sintoma_peso(dengue, _, _)") == 4
    assert _contar(motor, "especialidad(infectologia)") == 1
    assert _contar(motor, "sintoma_peso(_, _, _)") == total_base + 4


def test_quitar_la_enfermedad_la_elimina(motor, paciente_factory):
    total_base = _contar(motor, "sintoma_peso(_, _, _)")
    motor.cargar_reglas_usuario(compilar(DENGUE).hechos)
    # Se recompila un archivo sin el dengue (solo otra enfermedad)
    motor.cargar_reglas_usuario(compilar(enfermedad("tos(1), fiebre(1)", nombre="otra")).hechos)
    assert _contar(motor, "sintoma_peso(dengue, _, _)") == 0
    assert _contar(motor, "especialidad(infectologia)") == 0
    assert _contar(motor, "sintoma_peso(otra, _, _)") == 2
    motor.retirar_reglas_usuario()
    assert _contar(motor, "sintoma_peso(_, _, _)") == total_base
    p = paciente_factory(sintomas=["fiebre", "dolor muscular", "sarpullido"])
    assert "dengue" not in [d["enfermedad"] for d in motor.diagnostico_presuntivo(p)]


def test_las_reglas_se_retiran_entre_pruebas(motor):
    # Las pruebas anteriores cargaron el dengue; el fixture lo retiró
    assert _contar(motor, "sintoma_peso(dengue, _, _)") == 0
    assert motor.hechos_usuario == []
