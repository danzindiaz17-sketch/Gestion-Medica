# Lenguaje de reglas: gramática y compilador

El lenguaje de reglas es un mini-lenguaje propio (DSL) para agregar enfermedades y especialidades al sistema experto sin escribir Prolog. Un compilador escrito en Python puro (carpeta `lenguaje/`) lo traduce a hechos con el mismo formato que `motor_diagnostico.pl`. El lexer y el parser están escritos a mano, sin librerías de parsing, para que cada etapa se pueda seguir.

```
texto ──► lexer.py ──► tokens ──► parser.py ──► AST ──► semantico.py ──► AST validado ──► generador.py ──► hechos Prolog
          (léxico)               (sintáctico)          (semántico)                       (generación)
                                       compilador.py: compilar(texto) -> ResultadoCompilacion
```

## 1. Escala de la base de conocimiento

El lenguaje usa la misma representación que `motor_diagnostico.pl`:

| Concepto | En la base (Prolog) | En el lenguaje |
|---|---|---|
| Peso de un síntoma | `sintoma_peso(Enf, Sintoma, Peso)`, entero. `escala_peso(1, 5)` fija la escala (la base usa de 1 a 4) | `sintoma(peso)`, entero de 1 a 5 |
| Prevalencia | `prevalencia(Enf, N)`: 1 = rara, 2 = común, 3 = muy común; si falta, `prevalencia_de/2` usa 1 | `PREVALENCIA rara \| comun \| muy_comun` (opcional; si falta, rara) |
| Especialista | `especialista_recomendado(Enf, Esp)` y catálogo `especialidad(Esp)` | `ESPECIALISTA esp` y `ESPECIALIDAD esp "Texto"` |
| Nombre visible | `nombre_visible(Atomo, 'Texto con tildes')` | La `CADENA` opcional tras el nombre |

`enfermedad_sintoma/2` no se escribe como hecho: en la base es una regla que se deriva de `sintoma_peso/3`. Por eso las enfermedades nuevas la cumplen automáticamente.

## 2. Tokens (análisis léxico)

| Token | Patrón | Ejemplo | Observación |
|---|---|---|---|
| Palabras clave | `ESPECIALIDAD` `ENFERMEDAD` `SINTOMAS` `ESPECIALISTA` `PREVALENCIA` `FIN` | `FIN` | Solo en mayúsculas; cada una es su propio tipo de token |
| `IDENT` | `[a-z][a-z0-9_]*` | `dolor_muscular` | Átomo de Prolog: sin tildes, mayúsculas ni espacios |
| `ENTERO` | `[0-9]+` | `4` | Peso del síntoma |
| `CADENA` | `"` cualquier carácter salvo salto de línea `"` | `"Infectología"` | Nombre visible; admite `\"` y `\\` |
| `PAR_IZQ` `PAR_DER` `COMA` | `(` `)` `,` | | |
| Comentario | `#` hasta el fin de la línea | `# nota` | Se descarta |
| Espacios | espacio, tabulador, salto de línea | | Se descartan |

Una palabra que no es palabra clave ni `IDENT` válido (por ejemplo `SINTOMA`, `Dengue` o `común`) se emite como token `PALABRA`. No es un error léxico: ninguna regla de la gramática la acepta, así que el parser la rechaza y sugiere la forma correcta. Cualquier otro carácter (`@`, `.`, `;`…) es un **error léxico**. El lexer informa su línea y columna, deja un token `ERROR` en su lugar y sigue analizando.

## 3. Gramática (BNF)

`{ x }` = cero o más repeticiones; `[ x ]` = opcional; `"x"` = terminal.

```
programa         ::= { sentencia }
sentencia        ::= def_especialidad | def_enfermedad
def_especialidad ::= "ESPECIALIDAD" IDENT [ CADENA ]
def_enfermedad   ::= "ENFERMEDAD" IDENT [ CADENA ]
                     "SINTOMAS" sintoma { "," sintoma }
                     "ESPECIALISTA" IDENT
                     [ "PREVALENCIA" ( "rara" | "comun" | "muy_comun" ) ]
                     "FIN"
sintoma          ::= IDENT "(" ENTERO ")"
```

La gramática es **LL(1)**: con un solo token de anticipación se sabe qué regla aplicar. `ESPECIALIDAD` o `ENFERMEDAD` eligen el tipo de sentencia; tras un síntoma, una `,` indica que viene otro; `PREVALENCIA` o `FIN` indican si está la cláusula opcional. `"rara" | "comun" | "muy_comun"` llegan como `IDENT` y el parser comprueba su valor.

### Parser descendente recursivo (`parser.py`)

Cada regla de la BNF es un método: `programa()`, `sentencia()`, `def_especialidad()`, `def_enfermedad()` y `sintoma()`. Cada método devuelve su nodo del AST (`ast_nodos.py`): `Programa`, `DefEspecialidad`, `DefEnfermedad` y `Sintoma`, todos `@dataclass` con su línea y columna.

**Mensajes**: `Línea 6, col 1: se esperaba 'FIN' pero se encontró 'ENFERMEDAD'`. Si la palabra encontrada se parece a la esperada (`difflib.get_close_matches`), se agrega una sugerencia: `se esperaba 'SINTOMAS' pero se encontró 'SINTOMA' — ¿quisiste decir SINTOMAS?`.

**Recuperación de errores (modo pánico)**: ante un error se abandona la sentencia, se avanza hasta su `FIN` o hasta la siguiente `ENFERMEDAD`/`ESPECIALIDAD` y se sigue analizando. Así se informan todos los errores de una pasada. Si el error está en un token `ERROR`, no se repite el mensaje, porque ya lo dio el lexer.

**Tolerancia deliberada**: `SINTOMAS` seguido directamente de `ESPECIALISTA` se acepta con la lista vacía. Lo rechaza el análisis semántico con un mensaje más claro: "la enfermedad 'x' no tiene síntomas".

## 4. Reglas semánticas (`semantico.py`)

El analizador recorre todo el AST y junta **todos** los errores. La base existente se lee de `motor_diagnostico.pl` y no del motor en memoria: así, las reglas que el usuario ya cargó no cuentan como "ya existentes" al recompilar.

| # | Regla | Tipo | Ejemplo de mensaje |
|---|---|---|---|
| S1 | El peso está en la escala `escala_peso(Min, Max)` de la base (1-5) | Error | `Línea 3, col 27: peso 7 fuera de rango (1-5) en el síntoma 'tos'` |
| S2 | Un síntoma no se repite dentro de la misma enfermedad | Error | `síntoma 'fiebre' repetido en la enfermedad 'x' (ya aparece en la línea 2)` |
| S3 | Una enfermedad no se define dos veces en el archivo | Error | `enfermedad 'x' repetida (ya se definió en la línea 4)` |
| S4 | Una enfermedad no existe ya en `motor_diagnostico.pl` | Error | `la enfermedad 'gripe' ya existe en motor_diagnostico.pl` |
| S5 | El especialista existe en la base o se declaró con `ESPECIALIDAD` (en cualquier parte del archivo) | Error | `la especialidad 'infectologia' no existe en la base; declárala con: ESPECIALIDAD infectologia "Nombre visible"` |
| S6 | Una especialidad no se declara dos veces ni redeclara una de la base | Error | `la especialidad 'neumologia' ya existe en la base de conocimiento` |
| S7 | Toda enfermedad tiene al menos un síntoma | Error | `la enfermedad 'x' no tiene síntomas` |
| A1 | Un síntoma nuevo (fuera de la base) que no usa ninguna otra enfermedad del archivo | Advertencia | `síntoma nuevo 'sarpullido': no lo usa ninguna otra enfermedad (¿está bien escrito?)` |

Las especialidades se recogen en una primera pasada (tabla de símbolos) y las enfermedades se validan en una segunda. Las advertencias no impiden compilar.

## 5. Esquema de traducción a Prolog (`generador.py`)

| Construcción | Hechos generados |
|---|---|
| `ESPECIALIDAD e "Texto"` | `especialidad(e).` y `nombre_visible(e, 'Texto').` |
| `ENFERMEDAD x "Texto"` | `nombre_visible(x, 'Texto').` |
| `SINTOMAS s1(p1), …, sn(pn)` | `sintoma_peso(x, s1, p1).` … `sintoma_peso(x, sn, pn).` |
| `ESPECIALISTA e` | `especialista_recomendado(x, e).` |
| `PREVALENCIA rara / comun / muy_comun` | `prevalencia(x, 1)` / `prevalencia(x, 2)` / `prevalencia(x, 3)` (si se omite: `prevalencia(x, 1)`) |
| síntoma nuevo `s` | `nombre_visible(s, 'S con formato').` |

Si falta la `CADENA`, el nombre visible es el formato de respaldo de `formatear_nombre`: `dolor_muscular` se convierte en `'Dolor muscular'`. El texto se escribe como átomo entre comillas simples, escapando `'` y `\`.

El código se guarda en `reglas/reglas_generadas.pl`, con el encabezado `% Generado automáticamente desde enfermedades.reglas — no editar`. Ese archivo solo sirve de consulta; **no se consulta**. Los hechos se cargan con `assertz`, por esta razón: si se consultara un segundo `.pl` con cláusulas de `sintoma_peso/3`, SWI-Prolog reemplazaría las de `motor_diagnostico.pl`. Por eso esos predicados se declaran `:- dynamic` en la base, y `puente_prolog.py` (`cargar_reglas_usuario`) hace lo siguiente:

1. Retira con `retract` los hechos que agregó en la compilación anterior.
2. Agrega los nuevos con `assertz` y los recuerda.

Así, compilar dos veces no duplica nada, y una enfermedad borrada del archivo desaparece del motor al recompilar. Si la compilación tiene errores, el motor no cambia.

## 6. Ejemplo completo

Entrada (`reglas/enfermedades.reglas`):

```
# Enfermedad tropical transmitida por mosquitos
ESPECIALIDAD infectologia "Infectología"

ENFERMEDAD dengue "Dengue"
  SINTOMAS fiebre(3), dolor_muscular(4), sarpullido(4), dolor_cabeza(2)
  ESPECIALISTA infectologia
  PREVALENCIA comun
FIN
```

Tokens (extracto):

```
ESPECIALIDAD  'ESPECIALIDAD'   línea 2, col 1
IDENT         'infectologia'   línea 2, col 14
CADENA        'Infectología'   línea 2, col 27
ENFERMEDAD    'ENFERMEDAD'     línea 4, col 1
IDENT         'dengue'         línea 4, col 12
CADENA        'Dengue'         línea 4, col 19
SINTOMAS      'SINTOMAS'       línea 5, col 3
IDENT         'fiebre'         línea 5, col 12
PAR_IZQ       '('              línea 5, col 18
ENTERO        3                línea 5, col 19
PAR_DER       ')'              línea 5, col 20
COMA          ','              línea 5, col 21
...
FIN           'FIN'            línea 8, col 1
EOF           ''               línea 9, col 1
```

AST:

```
Programa (2 sentencias)
├── DefEspecialidad 'infectologia' nombre_visible='Infectología'  [línea 2]
└── DefEnfermedad 'dengue' nombre_visible='Dengue'  [línea 4]
    │ Sintomas (4)
    │     Sintoma 'fiebre' peso=3  [línea 5]
    │     Sintoma 'dolor_muscular' peso=4  [línea 5]
    │     Sintoma 'sarpullido' peso=4  [línea 5]
    │     Sintoma 'dolor_cabeza' peso=2  [línea 5]
    │ Especialista 'infectologia'  [línea 6]
    │ Prevalencia 'comun'
```

Advertencias:

```
Línea 5, col 23: síntoma nuevo 'dolor_muscular': no lo usa ninguna otra enfermedad (¿está bien escrito?)
Línea 5, col 42: síntoma nuevo 'sarpullido': no lo usa ninguna otra enfermedad (¿está bien escrito?)
```

Salida (`reglas/reglas_generadas.pl`):

```prolog
% Generado automáticamente desde enfermedades.reglas — no editar
:- encoding(utf8).

% --- Especialidades ---
% ESPECIALIDAD infectologia (línea 2)
especialidad(infectologia).
nombre_visible(infectologia, 'Infectología').

% --- ENFERMEDAD dengue (línea 4) ---
sintoma_peso(dengue, fiebre, 3).
sintoma_peso(dengue, dolor_muscular, 4).
sintoma_peso(dengue, sarpullido, 4).
sintoma_peso(dengue, dolor_cabeza, 2).
especialista_recomendado(dengue, infectologia).
prevalencia(dengue, 2).
nombre_visible(dengue, 'Dengue').

% --- Síntomas nuevos (nombre visible por defecto) ---
nombre_visible(dolor_muscular, 'Dolor muscular').
nombre_visible(sarpullido, 'Sarpullido').
```

Efecto: con fiebre, dolor muscular y sarpullido, el primer diagnóstico es **Dengue — 85 %** (100 × 11 ÷ 13), se preselecciona Infectología, y esos síntomas ya no salen como "no reconocidos".

## 7. Ejemplo de errores

`reglas/ejemplo_errores.reglas` contiene errores a propósito, de las tres etapas. El compilador los informa todos en una sola pasada:

```
semántico  Línea 5, col 39: peso 7 fuera de rango (1-5) en el síntoma 'dolor_abdominal'
semántico  Línea 5, col 43: síntoma 'fiebre' repetido en la enfermedad 'fiebre_tifoidea' (ya aparece en la línea 5)
semántico  Línea 6, col 16: la especialidad 'infectologia' no existe en la base; declárala con: ESPECIALIDAD infectologia "Nombre visible"
semántico  Línea 10, col 1: la enfermedad 'gripe' ya existe en motor_diagnostico.pl
sintáctico Línea 16, col 3: se esperaba 'SINTOMAS' pero se encontró 'SINTOMA' — ¿quisiste decir SINTOMAS?
léxico     Línea 21, col 40: carácter inválido '@'
sintáctico Línea 29, col 1: se esperaba 'FIN' pero se encontró 'ENFERMEDAD'
sintáctico Línea 32, col 15: se esperaba 'rara', 'comun' o 'muy_comun' pero se encontró 'común' — ¿quisiste decir comun?
```

## 8. Uso desde Python

```python
from lenguaje import compilar

r = compilar(open("reglas/enfermedades.reglas", encoding="utf-8").read())
r.ok             # True si no hubo errores
r.errores        # [ErrorCompilacion(etapa, linea, columna, mensaje), ...]
r.advertencias   # igual, pero no impiden compilar
r.codigo_prolog  # texto del .pl generado
r.ast            # Programa (raíz del AST)
r.hechos         # términos listos para assertz
```
