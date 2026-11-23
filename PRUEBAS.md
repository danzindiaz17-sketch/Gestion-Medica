# Pruebas

El proyecto tiene dos baterías de pruebas automáticas:

- **Python**, con [pytest](https://docs.pytest.org): 288 pruebas en `tests/`.
- **Prolog**, con [plunit](https://www.swi-prolog.org/pldoc/package/plunit.html): 43 pruebas en `tests/test_motor.plt`.

Ninguna abre ventanas. Las de persistencia y exportación escriben en carpetas temporales: nunca tocan `datos/pacientes.json` ni los archivos de `reglas/`.

## Cómo ejecutarlas

Instala las dependencias de desarrollo una vez:

```bash
py -m pip install -r requirements-dev.txt
```

Todas las pruebas de Python, desde la raíz del proyecto:

```bash
py -m pytest -v
```

Con cobertura por archivo y las líneas que faltan:

```bash
py -m pytest --cov=. --cov-report=term-missing
```

Solo las pruebas de Prolog:

```bash
swipl -g run_tests -t halt tests/test_motor.plt
```

En Windows, si `swipl` no está en el PATH, usa `"C:\Program Files\swipl\bin\swipl.exe"`. `pytest` también ejecuta este comando (`tests/test_plunit.py`): busca `swipl` en el PATH y en `C:\Program Files\swipl\bin`.

Algunas opciones útiles:

| Comando | Para qué |
|---|---|
| `py -m pytest tests/test_triaje.py` | Un solo archivo |
| `py -m pytest -k dengue` | Pruebas cuyo nombre contiene «dengue» |
| `py -m pytest -m "not tk"` | Omitir las que importan la GUI (Tkinter), como en la integración continua |
| `py -m pytest -x` | Detenerse en el primer fallo |

**Sin SWI-Prolog:** las pruebas que necesitan el motor no fallan, se marcan como *skipped*. Sin pyswip quedan 186 pasadas y 102 saltadas. Las de pacientes, `TriajePython`, el lenguaje de reglas, el repositorio y la analítica no necesitan Prolog.

## Qué se prueba

| Archivo | Pruebas | Qué cubre |
|---|---:|---|
| `test_pacientes.py` | 66 | Validación de nombre y edad, y de cada signo vital en su mínimo y máximo exactos (pasan) y un paso fuera de ellos (`SignoVitalInvalidoError`). Encapsulamiento (ID de solo lectura, setter de edad, síntomas como tupla). `SignosVitales` inmutable. `normalizar_sintoma` con 11 ejemplos. Fiebre automática sin duplicar. Ida y vuelta `a_dict` / `desde_dict` y rechazo de datos inválidos. |
| `test_triaje.py` | 132 | 40 límites exactos, cada uno con `TriajePython`, con `TriajeProlog` y comparando ambos (nivel, nivel base, motivos y ajuste). Equivalencia en 1000 casos aleatorios con semilla 42. Explicación de motivos. `ProtocoloTriaje` no se puede instanciar. |
| `test_diagnostico.py` | 12 | Fiebre + tos → Gripe antes que Bronquitis (empate en 63 %, desempata la prevalencia). Dolor de cabeza + mareo → Crisis hipertensiva. Orden estable. Umbral del 20 %. Síntomas desconocidos. Urgencia Roja → Emergencias. Explicación del porcentaje. |
| `test_lenguaje.py` | 34 | Tokens del lexer con línea y columna. AST del dengue. Un caso por cada tipo de error: léxico, sintáctico con sugerencia y cada regla semántica, verificando etapa y línea. `ejemplo_errores.reglas` informa sus 8 errores. Hechos generados. Cargar el dengue cambia el diagnóstico, recompilar no duplica y quitarlo lo elimina. |
| `test_repositorio.py` | 20 | Guardar y cargar. Escritura atómica. JSON dañado → respaldo. Paciente inválido o con ID repetido → se omite con aviso. `ultimo_id`: un ID eliminado no se reutiliza (P-003 eliminado → P-004). JSON anterior sin `ultimo_id`. |
| `test_analitica.py` | 23 | Las 4 funciones de conteo con una lista conocida y con lista vacía. Grupos de edad en sus límites. Funciones puras (no modifican la lista). Promedio de edad, síntomas y fiebre. Exportar CSV (`;`, BOM, punto decimal) y Excel (13 columnas, negrita, fila congelada, números como números). |
| `test_plunit.py` | 1 | Ejecuta `tests/test_motor.plt` con `swipl` y exige que pase sin fallos ni avisos. |
| **Total** | **288** | |

Pruebas de Prolog (`tests/test_motor.plt`):

| Unidad | Pruebas | Qué cubre |
|---|---:|---|
| `triaje` | 25 | Límites 90/94 de saturación, 140/180 de presión, 90 de hipotensión, 38 de fiebre, 40 de hiperpirexia y 35 de hipotermia, y el ajuste por edad 4/5 y 64/65. Cada caso cuenta **todas** las soluciones con `findall` y exige exactamente una. Un nivel incorrecto falla. Explicación con sus motivos. |
| `diagnostico` | 11 | Fiebre + tos (gripe y bronquitis 63 %, gana la prevalencia). `setof` sin soluciones repetidas. Dolor de cabeza + mareo → crisis hipertensiva 56 %. `sintoma_desconocido` con `\+`. Explicación del porcentaje. Derivación a Emergencias. |
| `base` | 7 | Toda enfermedad tiene especialista, prevalencia y nombre visible. Todo peso está en `escala_peso/2` y toda prevalencia entre 1 y 3. Todo especialista es una especialidad. Hay 12 enfermedades. |

## Cobertura

Resultado de `py -m pytest --cov=. --cov-report=term-missing` (sin contar `tests/`):

| Archivo | Cobertura |
|---|---:|
| `excepciones.py` | 100 % |
| `lenguaje/compilador.py` | 100 % |
| `lenguaje/generador.py` | 100 % |
| `lenguaje/lexer.py` | 98 % |
| `analitica.py` | 97 % |
| `lenguaje/parser.py` | 97 % |
| `lenguaje/semantico.py` | 96 % |
| `triaje.py` | 95 % |
| `pacientes.py` | 94 % |
| `repositorio.py` | 93 % |
| `puente_prolog.py` | 88 % |
| `lenguaje/ast_nodos.py` | 71 % |
| `graficos.py` | 39 % |
| `datos_ejemplo.py` | 25 % |
| `gui_reglas.py` | 19 % |
| `gui_main.py` | 11 % |
| **Total** | **57 %** |

La lógica del programa (modelo, triaje, motor, lenguaje, persistencia y analítica) supera el 88 %. Los archivos de interfaz (`gui_main.py`, `gui_reglas.py`, `graficos.py`) tienen poca cobertura a propósito: las pruebas automáticas no abren ventanas. Las líneas sin cubrir en la lógica son sobre todo mensajes de error de casos que no ocurren con la base actual, como que Prolog no cargue o que se interrumpa una escritura.

## Tabla de casos de prueba

Casos representativos, ejecutados contra el programa real: el resultado obtenido es la salida de cada caso, no una copia del esperado. En los casos de triaje el resultado es el de `TriajeProlog` y `TriajePython`, que coinciden en todos.

| ID | Módulo | Caso | Entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|---|
| CP-01 | Triaje | Límite saturación | Sat 89.9 % | Roja | Roja | ✅ Pasa |
| CP-02 | Triaje | Límite saturación | Sat 90 % | Amarilla | Amarilla | ✅ Pasa |
| CP-03 | Triaje | Límite saturación | Sat 94 % | Amarilla | Amarilla | ✅ Pasa |
| CP-04 | Triaje | Límite saturación | Sat 95 % | Verde | Verde | ✅ Pasa |
| CP-05 | Triaje | Hipotensión | PAS 89 mmHg | Roja | Roja | ✅ Pasa |
| CP-06 | Triaje | Límite presión | PAS 139 mmHg | Verde | Verde | ✅ Pasa |
| CP-07 | Triaje | Límite presión | PAS 140 mmHg | Amarilla | Amarilla | ✅ Pasa |
| CP-08 | Triaje | Límite presión | PAS 180 mmHg | Amarilla | Amarilla | ✅ Pasa |
| CP-09 | Triaje | Límite presión | PAS 181 mmHg | Roja | Roja | ✅ Pasa |
| CP-10 | Triaje | Fiebre | Temp 37.9 °C | Verde | Verde | ✅ Pasa |
| CP-11 | Triaje | Fiebre | Temp 38.0 °C | Amarilla | Amarilla | ✅ Pasa |
| CP-12 | Triaje | Hiperpirexia | Temp 40 °C | Roja | Roja | ✅ Pasa |
| CP-13 | Triaje | Taquicardia grave | FC 131 lpm | Roja | Roja | ✅ Pasa |
| CP-14 | Triaje | Bradipnea | FR 11 rpm | Amarilla | Amarilla | ✅ Pasa |
| CP-15 | Triaje | Ajuste por edad | 64 años, 38.5 °C | Amarilla | Amarilla | ✅ Pasa |
| CP-16 | Triaje | Ajuste por edad | 65 años, 38.5 °C | Roja | Roja | ✅ Pasa |
| CP-17 | Triaje | Ajuste por edad | 4 años, 38.5 °C | Roja | Roja | ✅ Pasa |
| CP-18 | Triaje | Ajuste por edad | 5 años, 38.5 °C | Amarilla | Amarilla | ✅ Pasa |
| CP-19 | Triaje | Equivalencia Prolog = Python | 1000 casos aleatorios (semilla 42) | 0 diferencias (nivel y motivos) | 0 diferencias (nivel y motivos) | ✅ Pasa |
| CP-20 | Diagnóstico | Desempate por prevalencia | fiebre, tos | Gripe 63 % antes que Bronquitis 63 % | Gripe 63 % antes que Bronquitis 63 % | ✅ Pasa |
| CP-21 | Diagnóstico | Diagnóstico principal | dolor de cabeza, mareo | Crisis hipertensiva 56 % | Crisis hipertensiva 56 % | ✅ Pasa |
| CP-22 | Diagnóstico | Síntoma desconocido (\+) | tos, dolor de rodilla | ['dolor_rodilla'] | ['dolor_rodilla'] | ✅ Pasa |
| CP-23 | Diagnóstico | Derivación automática | Sat 85 % (Roja) | emergencias | emergencias | ✅ Pasa |
| CP-24 | Validación | Signo fuera de rango | Sat 49.9 % | SignoVitalInvalidoError | SignoVitalInvalidoError | ✅ Pasa |
| CP-25 | Validación | Signo en el límite | Sat 50 %, FR 60 rpm | sin error | sin error | ✅ Pasa |
| CP-26 | Validación | Edad fuera de rango | Edad 121 | EdadInvalidaError | EdadInvalidaError | ✅ Pasa |
| CP-27 | Validación | Nombre vacío | Nombre "   " | NombreInvalidoError | NombreInvalidoError | ✅ Pasa |
| CP-28 | Validación | Normalizar síntoma | "Pérdida de olfato" | perdida_olfato | perdida_olfato | ✅ Pasa |
| CP-29 | Validación | Fiebre automática sin duplicar | Temp 39 °C, síntomas: fiebre, tos | ('fiebre', 'tos') | ('fiebre', 'tos') | ✅ Pasa |
| CP-30 | Lenguaje | Error léxico | SINTOMAS fiebre(2) @ tos(1) | léxico línea 2 | léxico línea 2 | ✅ Pasa |
| CP-31 | Lenguaje | Error sintáctico con sugerencia | SINTOMA tos(1) | sintáctico línea 2, ¿quisiste decir SINTOMAS? | sintáctico línea 2, ¿quisiste decir SINTOMAS? | ✅ Pasa |
| CP-32 | Lenguaje | Peso fuera de escala | tos(7) | semántico línea 2 | semántico línea 2 | ✅ Pasa |
| CP-33 | Lenguaje | Especialista inexistente | ESPECIALISTA infectologia | semántico línea 3 | semántico línea 3 | ✅ Pasa |
| CP-34 | Lenguaje | Enfermedad ya existente | ENFERMEDAD gripe | semántico línea 1 | semántico línea 1 | ✅ Pasa |
| CP-35 | Lenguaje | Varios errores a la vez | reglas/ejemplo_errores.reglas | 8 errores (4 semánt., 3 sintáct., 1 léxico) | 8 errores (4 semánt., 3 sintáct., 1 léxico) | ✅ Pasa |
| CP-36 | Lenguaje | Cargar regla nueva | dengue + fiebre, dolor muscular, sarpullido | Dengue 85 % → infectologia | Dengue 85 % → infectologia | ✅ Pasa |
| CP-37 | Lenguaje | Recompilar no duplica | Compilar el dengue 2 veces | 4 hechos sintoma_peso(dengue,…) | 4 hechos sintoma_peso(dengue,…) | ✅ Pasa |
| CP-38 | Lenguaje | Retirar reglas | Quitar el dengue y recompilar | 0 hechos | 0 hechos | ✅ Pasa |
| CP-39 | Persistencia | Guardar y cargar | 3 pacientes | 3 pacientes idénticos | 3 pacientes idénticos | ✅ Pasa |
| CP-40 | Persistencia | ID eliminado no se reutiliza | P-001..P-003, eliminar P-003 | ultimo_id 3 → siguiente P-004 | ultimo_id 3 → siguiente P-004 | ✅ Pasa |
| CP-41 | Persistencia | Paciente inválido se omite | Sat 24 en P-002 | carga P-001, aviso de P-002 | carga P-001, aviso de P-002 | ✅ Pasa |
| CP-42 | Persistencia | JSON dañado | Texto que no es JSON | lista vacía + respaldo pacientes_dañado_* | lista vacía + respaldo pacientes_dañado_* | ✅ Pasa |
| CP-43 | Analítica | Exportar CSV | 20 pacientes | 21 líneas, 13 campos con «;», decimal «.» | 21 líneas, 13 campos con «;», decimal «.» | ✅ Pasa |
| CP-44 | Analítica | Exportar Excel | 20 pacientes | 13 columnas × 20 filas, edad numérica | 13 columnas × 20 filas, edad numérica | ✅ Pasa |

Resumen: **44 casos, 44 pasan, 0 fallan.**

## Integración continua

`.github/workflows/pruebas.yml` ejecuta ambas baterías en cada `push` y *pull request* en Ubuntu:

1. Instala SWI-Prolog con `apt` (`swi-prolog-nox`).
2. Instala las dependencias con `pip install -r requirements-dev.txt`.
3. Ejecuta `pytest -m "not tk"`, que omite las pruebas que importan la GUI de Tkinter.
4. Ejecuta plunit.
