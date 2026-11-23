"""Gráficos de la analítica con matplotlib; solo dibuja los datos que calcula analitica.py."""

from __future__ import annotations

import colorsys
import textwrap
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

# Figure + FigureCanvasTkAgg y no pyplot: pyplot abre ventanas sueltas y retiene las figuras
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

COLOR_BARRAS = "#1565c0"
COLOR_VULNERABLE = "#e65100"
COLOR_TEXTO_SUAVE = "#555555"


def intensificar(color: str, saturacion: float = 1.25, luminosidad: float = 0.9) -> str:
    """Versión más saturada y algo más oscura de un color."""
    h, l, s = colorsys.rgb_to_hls(*to_rgb(color))
    return to_hex(colorsys.hls_to_rgb(h, l * luminosidad, min(s * saturacion, 1.0)))


COLOR_TRIAJE = {etiqueta: intensificar(nivel.color) for nivel, etiqueta in ETIQUETA_TRIAJE.items()}


@dataclass
class DatosGraficos:
    """Los 4 conteos de analitica.py y el total de pacientes."""
    total: int = 0
    triaje: dict[str, int] = field(default_factory=dict)
    especialidades: dict[str, int] = field(default_factory=dict)
    sintomas: dict[str, int] = field(default_factory=dict)
    edades: dict[str, int] = field(default_factory=dict)


def crear_figura() -> Figure:
    # layout="tight" se reaplica en cada dibujo: la figura se adapta al tamaño de la ventana
    return Figure(figsize=(10, 6.5), dpi=100, layout="tight", facecolor="white")


def _estilo_ejes(ax, titulo: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(titulo, fontsize=TAMANO_TITULO, fontweight="bold", pad=10)
    ax.set_xlabel(xlabel, fontsize=TAMANO_EJES)
    ax.set_ylabel(ylabel, fontsize=TAMANO_EJES)
    ax.tick_params(labelsize=TAMANO_MARCAS)
    ax.spines[["top", "right"]].set_visible(False)


def _etiquetas(textos, ancho: int = 28) -> list[str]:
    """Parte en dos líneas los nombres muy largos."""
    return [textwrap.fill(t, ancho) for t in textos]


def _barras_verticales(ax, datos: dict[str, int], colores, titulo: str, xlabel: str,
                       margen_superior: float = 0.15) -> None:
    barras = ax.bar(list(datos), list(datos.values()), color=colores, width=0.6)
    ax.bar_label(barras, padding=3, fontsize=TAMANO_MARCAS, fontweight="bold")
    _estilo_ejes(ax, titulo, xlabel, "Pacientes")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(y=margen_superior)  # deja lugar al número sobre la barra más alta


def _barras_horizontales(ax, datos: dict[str, int], titulo: str, xlabel: str) -> None:
    if not datos:
        ax.text(0.5, 0.5, "Sin datos", ha="center", va="center",
                color=COLOR_TEXTO_SUAVE, transform=ax.transAxes)
        ax.set_xticks([]); ax.set_yticks([])
        _estilo_ejes(ax, titulo)
        return
    barras = ax.barh(_etiquetas(datos), list(datos.values()), color=COLOR_BARRAS, height=0.6)
    ax.bar_label(barras, padding=3, fontsize=TAMANO_MARCAS)
    ax.invert_yaxis()
    _estilo_ejes(ax, titulo, xlabel)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(x=0.12)


def dibujar_graficos(figura: Figure, datos: DatosGraficos) -> None:
    """Redibuja la figura: 2x2 gráficos, o el mensaje si no hay pacientes."""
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
                       margen_superior=0.35)
    ax_edad.legend(handles=[Patch(color=COLOR_VULNERABLE, label="Vulnerables en el triaje (suben con fiebre)"),
                            Patch(color=COLOR_BARRAS, label="Resto")],
                   fontsize=TAMANO_MARCAS - 1, frameon=False, loc="upper center", ncol=2)


class PestanaGraficos:
    """Pestaña Gráficos: la figura embebida y los botones Actualizar y Guardar como PNG."""

    def __init__(self, contenedor: ttk.Frame, obtener_datos: Callable[[], DatosGraficos]):
        self.obtener_datos = obtener_datos

        barra = ttk.Frame(contenedor)
        barra.pack(fill="x", padx=10, pady=(8, 0))
        for texto, color, comando in [("Actualizar", "#1565c0", self.actualizar),
                                      ("Guardar como PNG", "#2e7d32", self.guardar_png)]:
            tk.Button(barra, text=texto, bg=color, fg="white", activebackground=color,
                      activeforeground="white", font=("Arial", 10, "bold"), cursor="hand2",
                      command=comando).pack(side="left", padx=(0, 6))
        ttk.Label(barra, text="Se actualiza sola al registrar, derivar o eliminar pacientes",
                  foreground=COLOR_TEXTO_SUAVE).pack(side="right")

        self.figura = crear_figura()
        self.canvas = FigureCanvasTkAgg(self.figura, master=contenedor)
        self._dibujo_pendiente: str | None = None
        widget = self.widget = self.canvas.get_tk_widget()
        # Tamaño pedido modesto para que la figura no agrande la ventana
        widget.configure(width=760, height=460, highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=10, pady=8)
        widget.bind("<Destroy>", self._cancelar_pendientes, add="+")
        self.actualizar()

    def actualizar(self) -> None:
        dibujar_graficos(self.figura, self.obtener_datos())
        # Se rasteriza una sola vez cuando Tk queda libre, aunque se actualice varias veces
        if self._dibujo_pendiente is None:
            self._dibujo_pendiente = self.widget.after_idle(self._dibujar)

    def _dibujar(self) -> None:
        self._dibujo_pendiente = None
        self.canvas.draw()

    def _cancelar_pendientes(self, evento) -> None:
        """Cancela los dibujos pendientes al cerrar (evita "invalid command name ...idle_draw")."""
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
            return
        try:
            self.figura.savefig(ruta, dpi=DPI_PNG, facecolor="white")
        except OSError as e:
            messagebox.showerror("Guardar como PNG", f"No se pudo guardar la imagen.\nDetalle: {e}")
            return
        messagebox.showinfo("Guardar como PNG", f"Gráficos guardados en:\n{ruta}")
