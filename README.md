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
 ├─ TriajeProlog             → nivel_triaje/7 en motor_diagnostico.pl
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
