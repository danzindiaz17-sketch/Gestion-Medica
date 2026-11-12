# Sistema de Gestión Médica

Aplicación de escritorio (Tkinter) para registrar pacientes, clasificarlos por triaje y obtener diagnósticos presuntivos mediante un motor de inferencia en Prolog. Incluye derivación a especialidades y una pestaña de analítica con NumPy y Pandas.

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

## Diseño

```
Persona                      (pacientes.py)
 └─ Paciente                 ── tiene ── SignosVitales (dataclass inmutable)
                             ── tiene ── NivelTriaje (Enum, triaje.py)

ProtocoloTriaje (ABC)        (triaje.py)
 ├─ TriajeProlog             → nivel_triaje/3 en motor_diagnostico.pl
 └─ TriajePython             → mismas reglas en Python

DatoPacienteInvalidoError(ValueError)   (excepciones.py)
 ├─ NombreInvalidoError
 ├─ EdadInvalidaError
 └─ SignoVitalInvalidoError
MotorInferenciaError(Exception)
```

- **Herencia**: `Paciente` extiende `Persona`; jerarquía de excepciones propias.
- **Encapsulamiento**: `nombre` y `edad` son `@property` con setters que validan; `id_persona` es de solo lectura; `sintomas` devuelve una tupla y solo cambia con `agregar_sintoma()`.
- **Value Object**: `SignosVitales` es inmutable (`frozen=True`) y se valida al crearse.
- **Enum**: `NivelTriaje` reemplaza los textos sueltos ("Urgencia Roja", ...) y aporta su color.
- **Strategy**: `ProtocoloTriaje` permite cambiar el protocolo de triaje sin tocar la GUI y comparar el paradigma lógico (Prolog) con el imperativo (Python).
- **Inyección de dependencias**: `MediLogicGUI(root, protocolo_triaje=...)` recibe el protocolo por constructor; por defecto usa `TriajeProlog`.
