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
