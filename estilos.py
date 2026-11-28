"""Tema visual centralizado del sistema de gestión médica.

Solo contiene la paleta, la tipografía y la configuración de estilos ttk.
No depende de la lógica de triaje, diagnóstico ni persistencia.
"""

import tkinter as tk
from tkinter import ttk

from triaje import NivelTriaje

# --- Tipografía -----------------------------------------------------------
# Toda la escala vive aquí: ningún otro módulo escribe familias ni tamaños.
FUENTE = "Segoe UI"
FUENTE_MONO = "Consolas"

# Estructura de la ventana
FUENTE_TITULO = (FUENTE, 20, "bold")
FUENTE_PESTANA = (FUENTE, 11)
FUENTE_PESTANA_ACTIVA = (FUENTE, 11, "bold")
FUENTE_SUBTITULO = (FUENTE, 12, "bold")   # títulos de tarjeta (LabelFrame)
FUENTE_SECCION = FUENTE_SUBTITULO         # alias histórico

# Contenido
FUENTE_ETIQUETA = (FUENTE, 11)
FUENTE_ETIQUETA_FUERTE = (FUENTE, 11, "bold")
FUENTE_INDICACION = (FUENTE, 10)          # textos de ayuda, barra de estado
FUENTE_ENTRADA = (FUENTE, 12)
FUENTE_CHIP = (FUENTE, 11)
FUENTE_BOTON = (FUENTE, 11, "bold")
FUENTE_BOTON_PRINCIPAL = (FUENTE, 12, "bold")
FUENTE_TABLA = (FUENTE, 11)
FUENTE_TABLA_ENCABEZADO = (FUENTE, 11, "bold")
FUENTE_DATOS = (FUENTE, 11)
FUENTE_AYUDA = (FUENTE, 10)               # textos secundarios en gris
FUENTE_CIFRA = (FUENTE, 26, "bold")
FUENTE_METRICA_DESCRIPCION = (FUENTE, 11)

# Cuadro de resultados del Diagnóstico
FUENTE_RESULTADO = (FUENTE, 11)
FUENTE_RESULTADO_TITULO = (FUENTE, 11)
FUENTE_RESULTADO_SECCION = (FUENTE, 12, "bold")
FUENTE_RESULTADO_DIAGNOSTICO = (FUENTE, 11, "bold")
FUENTE_RESULTADO_DERIVACION = (FUENTE, 10)
FUENTE_FRANJA = (FUENTE, 14, "bold")

# Ventanas «¿Por qué?» e «Historial»
FUENTE_VENTANA_TITULO = (FUENTE, 16, "bold")
FUENTE_VENTANA_SUBTITULO = (FUENTE, 11, "bold")
FUENTE_VENTANA_CIFRA = (FUENTE, 14, "bold")

# Texto técnico y editor de Reglas
FUENTE_MONO_DATOS = (FUENTE_MONO, 11)
FUENTE_MONO_PEQUENA = (FUENTE_MONO, 10)
FUENTE_MONO_EDITOR = (FUENTE_MONO, 12)

# --- Paleta ---------------------------------------------------------------
FONDO = "#F3F5F9"
TARJETA = "#FFFFFF"
BORDE = "#E3E8F0"
BORDE_CAMPO = "#C9D1DE"

TEXTO = "#1B2433"
TEXTO_SECUNDARIO = "#4A5568"
TEXTO_DESACTIVADO = "#8A94A6"

PRIMARIO = "#0B5FD8"
PRIMARIO_ACTIVO = "#0A4FB3"
SECUNDARIO = "#475569"
SECUNDARIO_ACTIVO = "#334155"
PELIGRO = "#B3261E"
PELIGRO_ACTIVO = "#8E1E17"
NEUTRO = "#64748B"
NEUTRO_ACTIVO = "#4B5563"

SELECCION = "#DCE7FA"
CAMPO_DESACTIVADO = "#EDF0F5"

VERDE_FONDO = "#DDF3E1"
VERDE_TEXTO = "#1B5E2B"
AMBAR_FONDO = "#FFF0C7"
AMBAR_TEXTO = "#7A4B00"
ROJO_FONDO = "#FDE7E5"
ROJO_TEXTO = "#9B1C14"
AZUL_FONDO = "#E3EDFB"
MARRON_FONDO = "#F1E7E2"
MARRON_TEXTO = "#6D4C41"
SUAVE = "#F8FAFD"
GRIS_CHIP_FONDO = "#E9EDF3"
GRIS_CHIP_TEXTO = "#2D3748"
AZUL_CHIP_FONDO = "#E0ECFF"

# --- Cabecera azul de las ventanas secundarias ---------------------------
CABECERA_FONDO = PRIMARIO
CABECERA_TEXTO = "#FFFFFF"
CABECERA_SUBTITULO = "#E6EEFC"

# --- Barras de porcentaje -------------------------------------------------
PISTA_BARRA = "#E3E8F0"
RELLENO_BARRA = PRIMARIO

# --- Franjas e insignias de triaje ---------------------------------------
# (texto, fondo) de cada insignia, asociados al nivel de triaje
INSIGNIA_NIVEL = {
    NivelTriaje.VERDE: (VERDE_TEXTO, VERDE_FONDO),
    NivelTriaje.AMARILLA: (AMBAR_TEXTO, AMBAR_FONDO),
    NivelTriaje.ROJA: (ROJO_TEXTO, ROJO_FONDO),
}

# Color del punto y del texto sobre el fondo de la franja (nivel.color)
FRANJA_TEXTO = {
    NivelTriaje.VERDE: "#FFFFFF",
    NivelTriaje.AMARILLA: "#3B2600",
    NivelTriaje.ROJA: "#FFFFFF",
}

# Colores de la barra de estado (se conservan los originales)
GUARDADO_OK = "#2e7d32"
GUARDADO_ERROR = "#c62828"

# Colores de las insignias de estado de la pestaña Reglas
COLORES_ESTADO = {
    "verde": (VERDE_TEXTO, VERDE_FONDO),
    "rojo": (ROJO_TEXTO, ROJO_FONDO),
    "azul": (PRIMARIO, AZUL_FONDO),
    "marron": (MARRON_TEXTO, MARRON_FONDO),
}


def crear_cabecera_ventana(padre, titulo: str, id_texto: str,
                           subtitulo: str | None = None,
                           etiqueta: str | None = None) -> tk.Frame:
    """Cabecera azul a todo el ancho: título, ID, subtítulo y etiqueta opcional."""
    cabecera = tk.Frame(padre, bg=CABECERA_FONDO, padx=20, pady=14)
    cabecera.pack(fill="x", side="top")

    fila = tk.Frame(cabecera, bg=CABECERA_FONDO)
    fila.pack(fill="x")
    # El ID se reserva primero a la derecha para que no lo desplace un título largo
    tk.Label(fila, text=id_texto, bg=CABECERA_FONDO, fg=CABECERA_TEXTO,
             font=FUENTE_INDICACION, anchor="e").pack(side="right")
    tk.Label(fila, text=titulo, bg=CABECERA_FONDO, fg=CABECERA_TEXTO,
             font=FUENTE_VENTANA_TITULO, anchor="w").pack(side="left")
    if etiqueta:
        tk.Label(fila, text=etiqueta, bg=CABECERA_TEXTO, fg=CABECERA_FONDO,
                 font=FUENTE_INDICACION, padx=10, pady=2).pack(
                     side="left", padx=(10, 0))

    if subtitulo:
        tk.Label(cabecera, text=subtitulo, bg=CABECERA_FONDO,
                 fg=CABECERA_SUBTITULO, font=FUENTE_INDICACION, anchor="w").pack(
                     fill="x", pady=(4, 0))
    return cabecera


def aplicar_tema(root) -> ttk.Style:
    """Aplica el tema "clam" y configura todos los estilos de la aplicación."""
    root.configure(bg=FONDO)

    style = ttk.Style(root)
    style.theme_use("clam")

    # Base: todo texto usa Segoe UI y la paleta de la aplicación
    style.configure(".", font=FUENTE_ETIQUETA, background=FONDO, foreground=TEXTO)

    # --- Contenedores ---
    # Por defecto los frames son tarjetas blancas; las páginas usan el fondo global
    style.configure("TFrame", background=TARJETA)
    style.configure("Tarjeta.TFrame", background=TARJETA)
    style.configure("Pagina.TFrame", background=FONDO)

    style.configure("TLabelframe", background=TARJETA, bordercolor=BORDE,
                    lightcolor=BORDE, darkcolor=BORDE, relief="solid",
                    borderwidth=1, padding=(8, 4))
    style.configure("TLabelframe.Label", background=TARJETA,
                    foreground=TEXTO, font=FUENTE_SUBTITULO)

    # --- Etiquetas ---
    style.configure("TLabel", background=TARJETA, foreground=TEXTO,
                    font=FUENTE_ETIQUETA)
    style.configure("Tarjeta.TLabel", background=TARJETA, foreground=TEXTO,
                    font=FUENTE_METRICA_DESCRIPCION)
    style.configure("Pagina.TLabel", background=FONDO, foreground=TEXTO,
                    font=FUENTE_ETIQUETA)
    style.configure("Ayuda.TLabel", background=TARJETA,
                    foreground=TEXTO_SECUNDARIO, font=FUENTE_INDICACION)
    style.configure("Titulo.TLabel", background=TARJETA, foreground=TEXTO,
                    font=FUENTE_SUBTITULO)
    style.configure("Cifra.TLabel", background=TARJETA, foreground=PRIMARIO,
                    font=FUENTE_CIFRA)
    style.configure("Estado.TLabel", background=TARJETA,
                    foreground=TEXTO_SECUNDARIO, font=FUENTE_INDICACION,
                    padding=(8, 2))

    # --- Pestañas ---
    style.configure("TNotebook", background=FONDO, borderwidth=0,
                    tabmargins=(2, 4, 2, 0))
    style.configure("TNotebook.Tab", background=FONDO, foreground="#000000",
                    padding=(12, 4), borderwidth=0, font=FUENTE_PESTANA)
    style.map("TNotebook.Tab",
              background=[("selected", TARJETA)],
              foreground=[("selected", PRIMARIO)],
              font=[("selected", FUENTE_PESTANA_ACTIVA)])

    # --- Campos ---
    style.configure("TEntry", fieldbackground=TARJETA, background=TARJETA,
                    foreground=TEXTO, insertcolor=TEXTO,
                    bordercolor=BORDE_CAMPO, lightcolor=BORDE_CAMPO,
                    darkcolor=BORDE_CAMPO, borderwidth=1,
                    font=FUENTE_ENTRADA, padding=(6, 2))

    # --- Campos ---
    style.configure("TEntry", fieldbackground=TARJETA, background=TARJETA,
                    foreground=TEXTO, insertcolor=TEXTO,
                    bordercolor=BORDE_CAMPO, lightcolor=BORDE_CAMPO,
                    darkcolor=BORDE_CAMPO, borderwidth=1,
                    padding=(6, 4))
    style.map("TEntry",
              bordercolor=[("focus", PRIMARIO)],
              lightcolor=[("focus", PRIMARIO)],
              darkcolor=[("focus", PRIMARIO)],
              fieldbackground=[("disabled", CAMPO_DESACTIVADO)],
              foreground=[("disabled", TEXTO_DESACTIVADO)])

    # --- Tablas ---
    style.configure("Treeview", background=TARJETA, fieldbackground=TARJETA,
                    foreground=TEXTO, font=FUENTE_TABLA, rowheight=26,
                    bordercolor=BORDE, lightcolor=BORDE, darkcolor=BORDE,
                    borderwidth=1)
    style.map("Treeview",
              background=[("selected", SELECCION)],
              foreground=[("selected", TEXTO)])
    style.configure("Treeview.Heading", background=FONDO, foreground=TEXTO,
                    font=FUENTE_TABLA_ENCABEZADO, relief="flat",
                    padding=(4, 4), bordercolor=BORDE)
    style.map("Treeview.Heading", background=[("active", BORDE)])

    # --- Barras de desplazamiento ---
    style.configure("TScrollbar", background=BORDE, troughcolor=FONDO,
                    bordercolor=FONDO, arrowcolor=TEXTO_SECUNDARIO,
                    relief="flat", arrowsize=12, gripcount=0)
    style.map("TScrollbar", background=[("active", "#C2CBD8")])

    # --- Botones ttk (los botones de color siguen siendo tk.Button) ---
    style.configure("TButton", background=TARJETA, foreground=TEXTO,
                    bordercolor=BORDE_CAMPO, font=FUENTE_BOTON,
                    padding=(10, 4), relief="flat")
    style.map("TButton",
              background=[("active", SELECCION), ("disabled", CAMPO_DESACTIVADO)],
              foreground=[("disabled", TEXTO_DESACTIVADO)],
              bordercolor=[("active", PRIMARIO)])

    # --- Chips de especialidad y de filtro (ttk.Radiobutton) ---
    style.configure("Chip.Toolbutton", background=TARJETA, foreground=TEXTO,
                    font=FUENTE_CHIP, padding=(8, 2), borderwidth=1,
                    relief="solid", anchor="center", bordercolor=BORDE_CAMPO,
                    lightcolor=BORDE_CAMPO, darkcolor=BORDE_CAMPO)
    style.map("Chip.Toolbutton",
              background=[("disabled", CAMPO_DESACTIVADO),
                          ("selected", PRIMARIO),
                          ("active", SELECCION)],
              foreground=[("disabled", TEXTO_DESACTIVADO),
                          ("selected", TARJETA)],
              bordercolor=[("selected", PRIMARIO)],
              lightcolor=[("selected", PRIMARIO)],
              darkcolor=[("selected", PRIMARIO)])

    return style
