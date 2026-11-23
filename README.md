# Sistema de Gestión Médica

Aplicación de escritorio (Tkinter) para registrar pacientes, clasificarlos por triaje y obtener diagnósticos presuntivos mediante un motor de inferencia en Prolog. Incluye derivación a especialidades, una pestaña de analítica con NumPy y Pandas y gráficos con matplotlib.

## Requisitos

- [SWI-Prolog](https://www.swi-prolog.org/download/stable) (en Windows, marca la opción de agregarlo al PATH durante la instalación).
- Python 3.10 o superior.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
```

## Ejecución

```bash
python gui_main.py
```

## Pruebas

```bash
py -m pip install -r requirements-dev.txt
py -m pytest -v                                    # 288 pruebas de Python (pytest)
swipl -g run_tests -t halt tests/test_motor.plt    # 43 pruebas de Prolog (plunit)
```

Las pruebas cubren las validaciones, los límites exactos del triaje, la equivalencia entre Prolog y Python en 1000 casos aleatorios, el diagnóstico, el lenguaje de reglas, la persistencia y la analítica. Si SWI-Prolog no está instalado, las pruebas que lo necesitan se saltan en vez de fallar.

Cómo medir la cobertura, qué cubre cada archivo y la tabla de casos de prueba con los resultados: **[PRUEBAS.md](PRUEBAS.md)**.

## Diseño

```
Persona                      (pacientes.py)
 └─ Paciente                 ── tiene ── SignosVitales (dataclass inmutable)
                             ── tiene ── NivelTriaje (Enum, triaje.py)

ProtocoloTriaje (ABC)        (triaje.py)
 ├─ TriajeProlog             → nivel_triaje/7 en motor_diagnostico.pl
 └─ TriajePython             → mismas reglas en Python

DatoPacienteInvalidoError(ValueError)   (excepciones.py)
 ├─ NombreInvalidoError
 ├─ EdadInvalidaError
 └─ SignoVitalInvalidoError
MotorInferenciaError(Exception)

RepositorioPacientes (ABC)   (repositorio.py)
 └─ RepositorioJSON          → datos/pacientes.json
```

- **Herencia**: `Paciente` extiende `Persona`; jerarquía de excepciones propias.
- **Encapsulamiento**: `nombre` y `edad` son `@property` con setters que validan; `id_persona` es de solo lectura; `sintomas` devuelve una tupla y solo cambia con `agregar_sintoma()`.
- **Value Object**: `SignosVitales` es inmutable (`frozen=True`) y se valida al crearse.
- **Enum**: `NivelTriaje` reemplaza los textos sueltos ("Urgencia Roja", ...) y aporta su color.
- **Strategy**: `ProtocoloTriaje` permite cambiar el protocolo de triaje sin tocar la GUI y comparar el paradigma lógico (Prolog) con el imperativo (Python).
- **Inyección de dependencias**: `MediLogicGUI(root, protocolo_triaje=..., repositorio=...)` recibe el protocolo y el repositorio por constructor; por defecto usa `TriajeProlog` y `RepositorioJSON`.
- **Repository**: `RepositorioPacientes` aísla la GUI del formato de almacenamiento (`cargar()` / `guardar()`).

## Persistencia

El historial de pacientes se guarda en **`datos/pacientes.json`**. La carpeta está en el `.gitignore`, porque son datos de pacientes y no se suben; solo se versiona `datos/.gitkeep`.

- **Cuándo se guarda**: automáticamente al registrar un paciente, al derivarlo y al eliminarlo. La barra inferior muestra «💾 N pacientes guardados». Al iniciar se carga el historial, y la numeración continúa desde el mayor entre `ultimo_id` y el ID más alto (si existe P-007, el siguiente es P-008). `ultimo_id` se conserva aunque se elimine ese paciente, así un ID eliminado nunca se reutiliza. Los JSON anteriores, que no lo tienen, se cargan igual: el contador se calcula con el ID más alto.
- **Qué se guarda**: es un historial, así que al cargar **no** se vuelve a consultar Prolog. Se conserva lo que se determinó en su momento:
  - datos personales, los 5 signos vitales y los síntomas;
  - triaje con sus motivos y el ajuste por edad;
  - diagnósticos con su porcentaje, especialista y nombre visible;
  - derivación y fecha de registro (ISO 8601).

  Doble clic en una fila de Analítica muestra el registro guardado.
- **Formato**: JSON en UTF-8, legible (`indent=2`, tildes sin escapar), con número de versión:

  ```json
  {"version": 1, "guardado": "2026-11-22T20:36:41", "ultimo_id": 1, "pacientes": [
    {"id": "P-001", "nombre": "Ana Pérez", "edad": 34, "fecha_registro": "2026-11-22T20:36:41",
     "signos": {...}, "sintomas": ["tos"], "triaje": {"nivel": "Urgencia Amarilla", "motivos": [...]},
     "diagnosticos": [{"enfermedad": "gripe", "porcentaje": 63, "especialidad": "medicina_general", ...}],
     "derivaciones": ["medicina_general"], "ejemplo": false}
  ]}
  ```
- **Seguridad de los datos**:
  - Escritura atómica: primero se escribe un archivo temporal y luego `os.replace` lo pone en lugar del anterior. Un cierre a mitad de escritura no corrompe el JSON.
  - Si el archivo está dañado, se renombra a `pacientes_dañado_<fecha>.json`, el programa arranca vacío y avisa.
  - Cada paciente se reconstruye con `Paciente.desde_dict()`, que pasa por las mismas validaciones que un registro nuevo. Un paciente con datos imposibles (p. ej. saturación 24) se omite con aviso y los demás se cargan.
- **Exportar**: en Analítica, «📤 Exportar» guarda el historial con nombres legibles. Incluye 13 columnas: ID, fecha, nombre, edad, los 5 signos, triaje, síntomas, diagnóstico principal con % y derivación. El diálogo ofrece dos tipos:
  - **Excel (\*.xlsx)**, el predeterminado. Se genera con `pandas.to_excel` y `openpyxl`, con encabezados en negrita, la fila de encabezado congelada y el ancho de columnas ajustado. La edad y los signos quedan como números y la fecha como fecha, así se puede ordenar, filtrar y calcular.
  - **CSV (\*.csv)**: separador `;` y codificación `utf-8-sig`, para que Excel con configuración en español lo abra en columnas y con tildes. Los decimales van con punto (`36.8`).
- **Otras acciones en Analítica**:
  - «🗑 Eliminar paciente» borra el seleccionado, con confirmación.
  - «🧪 Cargar datos de ejemplo» agrega 20 pacientes variados, de 2 a 86 años, con los 3 niveles de triaje y fechas de los últimos 30 días. Se evalúan con el motor Prolog real y quedan marcados como ejemplo: pulsarlo de nuevo no los duplica.

## Gráficos

La pestaña **📈 Gráficos** resume el historial en una figura de 2×2. Se actualiza sola al iniciar, al registrar, derivar o eliminar un paciente y al cargar los datos de ejemplo. «🔄 Actualizar» la redibuja a mano y «🖼 Guardar como PNG» la guarda a 150 dpi.

| Gráfico | Qué muestra |
|---|---|
| Pacientes por nivel de triaje | Barras Roja / Amarilla / Verde, siempre las 3 aunque alguna sea 0, con los colores del triaje en un tono más intenso y el número encima de cada barra. |
| Derivaciones por especialidad | Barras horizontales de mayor a menor, incluida «Sin derivar». Un paciente derivado a dos especialidades cuenta en ambas. |
| Síntomas más frecuentes | Top 10 de síntomas, con nombres legibles. |
| Pacientes por grupo de edad | Grupos 0-4, 5-17, 18-39, 40-64 y 65+. Los grupos 0-4 y 65+ van en naranja porque son los que el triaje sube de nivel cuando hay fiebre. |

Si no hay pacientes, se muestra «Sin datos: registra pacientes o carga los datos de ejemplo».

**Diseño**:
- Los datos y el dibujo están separados. Los datos salen de `conteo_por_triaje`, `conteo_por_especialidad`, `sintomas_mas_frecuentes` y `conteo_por_grupo_edad` en `analitica.py`: funciones puras, hechas con `Counter`, `map`, `filter` y `sorted`, que se pueden probar sin abrir la interfaz.
- `graficos.py` solo recibe esos dicts y los dibuja.
- Usa `matplotlib.figure.Figure` con `FigureCanvasTkAgg` y no `pyplot`: pyplot abre ventanas sueltas y retiene las figuras en memoria. Se reutiliza una sola figura.
- La figura usa `layout="tight"`: se reacomoda en cada dibujo y se adapta al tamaño de la ventana sin cortarse.

## Criterios de triaje

`nivel_triaje(Edad, Sat, Pres, Temp, FC, FR, Nivel)` en `motor_diagnostico.pl` y `TriajePython` en `triaje.py` aplican exactamente las mismas reglas. Se evalúa de mayor a menor gravedad: basta **un** criterio para asignar el nivel.

| Signo | Urgencia Roja | Urgencia Amarilla |
|---|---|---|
| Saturación de O2 | < 90 % | 90 – 94 % |
| Presión sistólica | > 180 mmHg o < 90 mmHg (hipotensión) | 140 – 180 mmHg |
| Temperatura | ≥ 40 °C o < 35 °C | ≥ 38 °C (fiebre) |
| Frecuencia cardíaca | > 130 o < 40 lpm | > 100 o < 50 lpm |
| Frecuencia respiratoria | > 30 o < 8 rpm | > 20 o < 12 rpm |

Si no se cumple ningún criterio, el nivel es **Urgencia Verde**.

**Ajuste por edad:** un adulto mayor (≥ 65 años) o un niño menor de 5 años con temperatura ≥ 38 °C sube un nivel (Verde → Amarilla, Amarilla → Roja; Roja se mantiene). El umbral de 38 °C es el mismo con el que se detecta la fiebre automáticamente.

Cada criterio lleva su motivo (`criterio_rojo/6`, `criterio_amarillo/6`, `ajuste_por_edad/3`), que se muestra en el reporte y en la ventana **¿Por qué?**. Urgencia Roja deriva automáticamente a Emergencias (`especialidad_por_triaje/2`).

## Sistema experto de diagnóstico

- 12 enfermedades con síntomas ponderados (`sintoma_peso/3`); el porcentaje es `100 × puntos presentes ÷ puntos totales` y se muestran los diagnósticos ≥ 20 %.
- Orden: mayor porcentaje; a igual porcentaje, mayor `prevalencia/2`; luego por nombre. Se preselecciona la especialidad del primero.
- `sintoma_desconocido/2` (negación `\+`) avisa de los síntomas que no están en la base.
- `nombre_visible/2` da el texto con tildes de enfermedades, síntomas y especialidades.

## Lenguaje de reglas

Las enfermedades y especialidades nuevas se escriben en un mini-lenguaje propio, en `reglas/enfermedades.reglas`, sin tocar el `.pl`:

```
ESPECIALIDAD infectologia "Infectología"

ENFERMEDAD dengue "Dengue"
  SINTOMAS fiebre(3), dolor_muscular(4), sarpullido(4), dolor_cabeza(2)
  ESPECIALISTA infectologia
  PREVALENCIA comun          # rara | comun | muy_comun (opcional)
FIN
```

- Los pesos son enteros de 1 a 5, en la misma escala que `sintoma_peso/3` (`escala_peso/2` en el `.pl`).
- El compilador está en `lenguaje/`, escrito en Python puro: lexer → parser descendente recursivo → análisis semántico → generador de hechos Prolog. Informa todos los errores con su etapa, línea y columna, y sugiere correcciones (`SINTOMA` → ¿quisiste decir SINTOMAS?).
- Los hechos se cargan con `assertz` (los predicados son `:- dynamic`) y se retiran con `retract` al recompilar: no se duplican, y lo que se borra del archivo desaparece del motor. El código generado se guarda en `reglas/reglas_generadas.pl`.
- Al iniciar, el programa compila `reglas/enfermedades.reglas`. Si tiene errores, arranca con la base original y lo avisa.
- Pestaña **📝 Reglas**: editor con números de línea y resaltado de sintaxis, «▶ Compilar y cargar», «💾 Guardar», «↺ Recargar archivo», panel de errores (al hacer clic, el cursor va a la línea) y el Prolog generado. Una especialidad nueva aparece en la derivación y en la pestaña Especialidades sin reiniciar.
- `reglas/ejemplo_errores.reglas` contiene errores a propósito para demostrar el análisis.

Gramática BNF, tabla de tokens, reglas semánticas y esquema de traducción: **[GRAMATICA.md](GRAMATICA.md)**.
