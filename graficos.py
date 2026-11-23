"""
Gráficos de la analítica con matplotlib, dentro de la GUI.

Se usa la API orientada a objetos (matplotlib.figure.Figure +
FigureCanvasTkAgg) y NO pyplot: pyplot mantiene un registro global de
figuras que abre ventanas sueltas y no libera la memoria si no se cierran a
mano. Aquí hay una sola Figure que vive dentro de la pestaña y se vuelve a
dibujar sobre sí misma.

Este módulo solo DIBUJA: recibe los dicts ya calculados por las funciones
puras de analitica.py (conteo_por_triaje, conteo_por_especialidad, ...).
"""

from __future__ import annotations

import colorsys
import textwrap
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.colors import to_hex, to_rgb
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from analitica import ETIQUETA_TRIAJE, GRUPOS_VULNERABLES

MENSAJE_SIN_DATOS = "Sin datos: registra pacientes o carga los datos de ejemplo"
DPI_PNG = 150

TAMANO_TITULO = 12
TAMANO_EJES = 10
TAMANO_MARCAS = 9

COLOR_BARRAS = "#1565c0"       # especialidades, síntomas y edades no vulnerables
COLOR_VULNERABLE = "#e65100"   # grupos de edad 0-4 y 65+
COLOR_TEXTO_SUAVE = "#555555"


def intensificar(color: str, saturacion: float = 1.25, luminosidad: float = 0.9) -> str:
    """Versión más saturada y algo más oscura de un color (para que destaque en barras)."""
    h, l, s = colorsys.rgb_to_hls(*to_rgb(color))
    return to_hex(colorsys.hls_to_rgb(h, l * luminosidad, min(s * saturacion, 1.0)))


# "Roja" -> color intenso de NivelTriaje.ROJA, etc.
COLOR_TRIAJE = {etiqueta: intensificar(nivel.color) for nivel, etiqueta in ETIQUETA_TRIAJE.items()}


@dataclass
class DatosGraficos:
    """Lo que se dibuja: los 4 dicts de analitica.py y el total de pacientes."""
    total: int = 0
    triaje: dict[str, int] = field(default_factory=dict)
    especialidades: dict[str, int] = field(default_factory=dict)
    sintomas: dict[str, int] = field(default_factory=dict)
    edades: dict[str, int] = field(default_factory=dict)


# ==========================================
# DIBUJO (sin Tk: también sirve para generar el PNG en pruebas)
# ==========================================
def crear_figura() -> Figure:
    # layout="tight": tight_layout se vuelve a aplicar en cada dibujo, así la
    # figura se reacomoda cuando cambia el tamaño de la ventana y no se corta.
    return Figure(figsize=(10, 6.5), dpi=100, layout="tight", facecolor="white")


def _estilo_ejes(ax, titulo: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(titulo, fontsize=TAMANO_TITULO, fontweight="bold", pad=10)
    ax.set_xlabel(xlabel, fontsize=TAMANO_EJES)
    ax.set_ylabel(ylabel, fontsize=TAMANO_EJES)
    ax.tick_params(labelsize=TAMANO_MARCAS)
    ax.spines[["top", "right"]].set_visible(False)


def _etiquetas(textos, ancho: int = 28) -> list[str]:
    """Parte en dos líneas solo los nombres muy largos, para que no se coman el gráfico."""
    return [textwrap.fill(t, ancho) for t in textos]


def _barras_verticales(ax, datos: dict[str, int], colores, titulo: str, xlabel: str,
                       margen_superior: float = 0.15) -> None:
    barras = ax.bar(list(datos), list(datos.values()), color=colores, width=0.6)
    ax.bar_label(barras, padding=3, fontsize=TAMANO_MARCAS, fontweight="bold")
    _estilo_ejes(ax, titulo, xlabel, "Pacientes")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(y=margen_superior)  # espacio para el número encima de la barra más alta


def _barras_horizontales(ax, datos: dict[str, int], titulo: str, xlabel: str) -> None:
    if not datos:
        ax.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                color=COLOR_TEXTO_SUAVE, transform=ax.transAxes)
        ax.set_xticks([]); ax.set_yticks([])
        _estilo_ejes(ax, titulo)
        return
    barras = ax.barh(_etiquetas(datos), list(datos.values()), color=COLOR_BARRAS, height=0.6)
    ax.bar_label(barras, padding=3, fontsize=TAMANO_MARCAS)
    ax.invert_yaxis()  # el mayor arriba
    _estilo_ejes(ax, titulo, xlabel)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(x=0.12)  # espacio para el número al final de la barra más larga


def dibujar_graficos(figura: Figure, datos: DatosGraficos) -> None:
    """Redibuja la figura completa: 2x2 gráficos, o el mensaje si no hay pacientes."""
    figura.clear()
    if datos.total == 0:
        figura.text(0.5, 0.5, MENSAJE_SIN_DATOS, ha="center", va="center",
                    fontsize=14, color=COLOR_TEXTO_SUAVE)
        return

    (ax_triaje, ax_esp), (ax_sint, ax_edad) = figura.subplots(2, 2)

    _barras_verticales(ax_triaje, datos.triaje,
                       [COLOR_TRIAJE[nivel] for nivel in datos.triaje],
                       "Pacientes por nivel de triaje", "Nivel de urgencia")

    _barras_horizontales(ax_esp, datos.especialidades,
                         "Derivaciones por especialidad", "Pacientes")

    _barras_horizontales(ax_sint, datos.sintomas,
                         f"Síntomas más frecuentes (top {len(datos.sintomas)})", "Pacientes")

    _barras_verticales(ax_edad, datos.edades,
                       [COLOR_VULNERABLE if g in GRUPOS_VULNERABLES else COLOR_BARRAS
                        for g in datos.edades],
                       "Pacientes por grupo de edad", "Edad (años)",
                       margen_superior=0.35)  # más alto: deja lugar a la leyenda
    ax_edad.legend(handles=[Patch(color=COLOR_VULNERABLE, label="Vulnerables en el triaje (suben con fiebre)"),
                            Patch(color=COLOR_BARRAS, label="Resto")],
                   fontsize=TAMANO_MARCAS - 1, frameon=False, loc="upper center", ncol=2)


# ==========================================
# PESTAÑA DE LA GUI
# ==========================================
class PestanaGraficos:
    """
    Pestaña "📈 Gráficos": la figura embebida con FigureCanvasTkAgg y los
    botones Actualizar y Guardar como PNG. obtener_datos() la provee la GUI
    principal y devuelve un DatosGraficos con el historial actual.
    """

    def __init__(self, contenedor: ttk.Frame, obtener_datos: Callable[[], DatosGraficos]):
        self.obtener_datos = obtener_datos

        barra = ttk.Frame(contenedor)
        barra.pack(fill="x", padx=10, pady=(8, 0))
        for texto, color, comando in [("🔄 Actualizar", "#1565c0", self.actualizar),
                                      ("🖼 Guardar como PNG", "#2e7d32", self.guardar_png)]:
            tk.Button(barra, text=texto, bg=color, fg="white", activebackground=color,
                      activeforeground="white", font=("Arial", 10, "bold"), cursor="hand2",
                      command=comando).pack(side="left", padx=(0, 6))
        ttk.Label(barra, text="Se actualiza sola al registrar, derivar o eliminar pacientes",
                  foreground=COLOR_TEXTO_SUAVE).pack(side="right")

        self.figura = crear_figura()
        self.canvas = FigureCanvasTkAgg(self.figura, master=contenedor)
        self._dibujo_pendiente: str | None = None
        widget = self.widget = self.canvas.get_tk_widget()
        # Tamaño pedido modesto: la ventana no crece por la figura; luego el
        # lienzo ocupa todo el espacio y la figura se redimensiona con él.
        widget.configure(width=760, height=460, highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=10, pady=8)
        widget.bind("<Destroy>", self._cancelar_pendientes, add="+")
        self.actualizar()

    def actualizar(self) -> None:
        dibujar_graficos(self.figura, self.obtener_datos())
        # El rasterizado se hace una sola vez cuando Tk queda libre: si en la
        # misma acción se actualiza varias veces, se dibuja una vez.
        if self._dibujo_pendiente is None:
            self._dibujo_pendiente = self.widget.after_idle(self._dibujar)

    def _dibujar(self) -> None:
        self._dibujo_pendiente = None
        self.canvas.draw()

    def _cancelar_pendientes(self, evento) -> None:
        """
        Al cerrar la ventana se cancelan los dibujos pendientes (el nuestro y el
        que matplotlib programa al redimensionar); si no, Tk intenta ejecutarlos
        sobre un widget destruido ("invalid command name ...idle_draw").
        """
        if evento.widget is not self.widget:
            return
        for id_pendiente in (self._dibujo_pendiente, getattr(self.canvas, "_idle_draw_id", None)):
            if id_pendiente:
                try:
                    self.widget.after_cancel(id_pendiente)
                except tk.TclError:
                    pass
        self._dibujo_pendiente = None

    def guardar_png(self) -> None:
        ruta = filedialog.asksaveasfilename(
            title="Guardar gráficos como PNG",
            defaultextension=".png",
            filetypes=[("Imagen PNG (*.png)", "*.png")],
            initialfile=f"graficos_pacientes_{datetime.now():%Y-%m-%d}.png",
        )
        if not ruta:
            return  # el usuario canceló
        try:
            self.figura.savefig(ruta, dpi=DPI_PNG, facecolor="white")
        except OSError as e:
            messagebox.showerror("Guardar como PNG", f"No se pudo guardar la imagen.\nDetalle: {e}")
            return
        messagebox.showinfo("Guardar como PNG", f"Gráficos guardados en:\n{ruta}")
