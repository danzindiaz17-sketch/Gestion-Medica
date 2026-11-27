"""Pestaña Reglas: editor del lenguaje de reglas, panel de errores y Prolog generado."""

from __future__ import annotations

import os
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont
from tkinter import messagebox, ttk

import estilos
from excepciones import MotorInferenciaError
from lenguaje import ErrorCompilacion, ResultadoCompilacion, compilar
from lenguaje import lexer as lx
from lenguaje.generador import escribir_archivo
from lenguaje.semantico import ContextoBase
from puente_prolog import MotorDiagnostico

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RUTA_REGLAS = os.path.join(BASE_DIR, "reglas", "enfermedades.reglas")
RUTA_GENERADO = os.path.join(BASE_DIR, "reglas", "reglas_generadas.pl")

FUENTE = estilos.FUENTE_MONO_EDITOR

ESTILOS = {
    "clave": {"foreground": "#0033b3", "font": FUENTE + ("bold",)},
    "comentario": {"foreground": "#8c8c8c", "font": FUENTE + ("italic",)},
    "numero": {"foreground": "#c2185b"},
    "cadena": {"foreground": "#067d17"},
    "invalido": {"foreground": "white", "background": "#d32f2f"},
}

# Color recibido por _estado() -> (texto, fondo claro de la insignia)
COLORES_ESTADO = {
    "#2e7d32": (estilos.VERDE_TEXTO, estilos.VERDE_FONDO),
    "#c62828": (estilos.ROJO_TEXTO, estilos.ROJO_FONDO),
    "#0052cc": (estilos.PRIMARIO, estilos.AZUL_FONDO),
    "#6d4c41": (estilos.MARRON_TEXTO, estilos.MARRON_FONDO),
}
# El resaltado usa el lexer del compilador: colorea los mismos tokens que verá el compilador
TAG_DE_TOKEN = {lx.COMENTARIO: "comentario", lx.ENTERO: "numero", lx.CADENA: "cadena", lx.ERROR: "invalido"}
TAG_DE_TOKEN.update({clave: "clave" for clave in lx.PALABRAS_CLAVE})


class PestanaReglas:
    def __init__(self, padre: ttk.Frame, motor: MotorDiagnostico,
                 al_cargar: Callable[[ResultadoCompilacion], None],
                 ruta_reglas: str = RUTA_REGLAS, ruta_generado: str = RUTA_GENERADO):
        self.padre = padre
        self.motor = motor
        self.al_cargar = al_cargar
        self.ruta_reglas = ruta_reglas
        self.ruta_generado = ruta_generado
        self.ultimo_resultado: ResultadoCompilacion | None = None
        self._resaltado_pendiente = None
        self._dibujo_pendiente = None
        self._errores_por_item: dict[str, ErrorCompilacion] = {}

        self._construir_barra()
        self._construir_paneles()
        self.cargar_archivo()

    def _construir_barra(self):
        barra = ttk.Frame(self.padre, style="Pagina.TFrame")
        barra.pack(fill="x", padx=10, pady=(6, 3))

        botones = [
            ("Compilar y cargar", estilos.PRIMARIO, estilos.PRIMARIO_ACTIVO, self.compilar_y_cargar),
            ("Guardar", estilos.SECUNDARIO, estilos.SECUNDARIO_ACTIVO, self.guardar),
            ("Recargar archivo", estilos.NEUTRO, estilos.NEUTRO_ACTIVO, self.recargar_archivo),
        ]
        for texto, color, color_activo, comando in botones:
            tk.Button(barra, text=texto, bg=color, fg="white", activebackground=color_activo,
                      activeforeground="white", font=estilos.FUENTE_BOTON,
                      relief="flat", bd=0, padx=12, pady=2, cursor="hand2",
                      command=comando).pack(side="left", padx=(0, 6))

        self.lbl_estado = tk.Label(barra, text="", font=estilos.FUENTE_BOTON,
                                   anchor="w", padx=10, pady=3)
        self.lbl_estado.pack(side="left", padx=10)

        self.lbl_archivo = ttk.Label(barra, text="", style="Pagina.TLabel",
                                     font=estilos.FUENTE_INDICACION,
                                     foreground=estilos.TEXTO_SECUNDARIO)
        self.lbl_archivo.pack(side="right")

    def _construir_paneles(self):
        paneles = ttk.Panedwindow(self.padre, orient="vertical")
        paneles.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        marco_editor = ttk.LabelFrame(paneles, text="Editor — reglas/enfermedades.reglas")
        self.numeros = tk.Canvas(marco_editor, width=40, bg=estilos.FONDO, highlightthickness=0)
        self.editor = tk.Text(marco_editor, height=9, font=FUENTE, wrap="none", undo=True,
                              tabs=("1c",))
        scroll_y = ttk.Scrollbar(marco_editor, orient="vertical", command=self._desplazar)
        scroll_x = ttk.Scrollbar(marco_editor, orient="horizontal", command=self.editor.xview)
        self.editor.configure(yscrollcommand=lambda *a: (scroll_y.set(*a), self._dibujar_numeros()),
                              xscrollcommand=scroll_x.set)
        scroll_x.pack(side="bottom", fill="x")
        self.numeros.pack(side="left", fill="y")
        scroll_y.pack(side="right", fill="y")
        self.editor.pack(side="left", fill="both", expand=True)

        for tag, opciones in ESTILOS.items():
            self.editor.tag_configure(tag, **opciones)
        self.editor.tag_configure("linea_marcada", background="#fff3b0")
        self.editor.tag_raise("invalido")

        self.editor.bind("<<Modified>>", self._al_modificar)
        # <<Modified>> se dispara una sola vez: el resaltado se programa en cada tecla
        self.editor.bind("<KeyRelease>", self._programar_resaltado)
        self.editor.bind("<Configure>", lambda e: self._dibujar_numeros())
        # Cancela los redibujos pendientes: Tk fallaría al ejecutarlos tras destruir el widget
        self.editor.bind("<Destroy>", self._cancelar_pendientes)
        paneles.add(marco_editor, weight=3)

        abajo = ttk.Panedwindow(paneles, orient="horizontal")

        marco_err = ttk.LabelFrame(abajo, text="Errores y advertencias (clic para ir a la línea)")
        columnas = ("Tipo", "Etapa", "Línea", "Mensaje")
        self.tabla_errores = ttk.Treeview(marco_err, columns=columnas, show="headings", height=5)
        for col, ancho in zip(columnas, (105, 85, 50, 520)):
            self.tabla_errores.heading(col, text=col)
            self.tabla_errores.column(col, width=ancho, minwidth=40,
                                      anchor="w" if col == "Mensaje" else "center",
                                      stretch=col == "Mensaje")
        # Las columnas se recalculan al cambiar el ancho del panel
        self.tabla_errores.bind("<Configure>", self._ajustar_columnas_errores)
        self.tabla_errores.tag_configure("error", foreground=estilos.ROJO_TEXTO,
                                         background=estilos.ROJO_FONDO)
        self.tabla_errores.tag_configure("advertencia", foreground=estilos.AMBAR_TEXTO,
                                         background=estilos.AMBAR_FONDO)
        self.tabla_errores.bind("<<TreeviewSelect>>", self._ir_a_error)
        self.scroll_err_errores = scroll_err = ttk.Scrollbar(
            marco_err, orient="vertical", command=self.tabla_errores.yview)
        # Barra horizontal: solo se muestra si el panel no deja leer el mensaje
        self.scroll_h_errores = ttk.Scrollbar(
            marco_err, orient="horizontal", command=self.tabla_errores.xview)
        self.tabla_errores.configure(yscrollcommand=scroll_err.set,
                                     xscrollcommand=self.scroll_h_errores.set)
        self.lbl_detalle = ttk.Label(marco_err, text="", foreground=estilos.TEXTO,
                                     wraplength=700, justify="left")
        self.lbl_detalle.pack(side="bottom", fill="x", padx=4, pady=(2, 2))
        scroll_err.pack(side="right", fill="y")
        self.tabla_errores.pack(fill="both", expand=True)
        abajo.add(marco_err, weight=3)

        marco_pl = ttk.LabelFrame(abajo, text="Código Prolog generado")
        self.txt_prolog = tk.Text(marco_pl, height=6, width=40,
                                  font=estilos.FUENTE_MONO_PEQUENA, wrap="none",
                                  state="disabled", bg="#F8FAFD", fg=estilos.TEXTO,
                                  relief="flat", bd=0)
        scroll_pl = ttk.Scrollbar(marco_pl, orient="vertical", command=self.txt_prolog.yview)
        self.txt_prolog.configure(yscrollcommand=scroll_pl.set)
        scroll_pl.pack(side="right", fill="y")
        self.txt_prolog.pack(fill="both", expand=True)
        abajo.add(marco_pl, weight=2)

        paneles.add(abajo, weight=2)

    def _ajustar_columnas_errores(self, _evento=None):
        """Reparte el ancho del panel: Tipo, Etapa y Línea muestran su texto completo
        y Mensaje ocupa todo el espacio restante."""
        total = self.tabla_errores.winfo_width()
        if total <= 1 or total == getattr(self, "_ancho_tabla_errores", None):
            return
        self._ancho_tabla_errores = total
        normal = tkfont.Font(font=estilos.FUENTE_TABLA)
        negrita = tkfont.Font(font=estilos.FUENTE_TABLA_ENCABEZADO)
        relleno = 24
        minimos = {
            "Tipo": max(normal.measure("Advertencia"), negrita.measure("Tipo")) + relleno,
            "Etapa": max(normal.measure("sintáctico"), negrita.measure("Etapa")) + relleno,
            "Línea": max(normal.measure("9999"), negrita.measure("Línea")) + relleno,
        }
        ancho_legible = 320
        ancho_mensaje = total - 2 - sum(minimos.values())
        necesita_scroll = ancho_mensaje < ancho_legible
        ancho_mensaje = max(ancho_legible, ancho_mensaje)
        for col, ancho in minimos.items():
            self.tabla_errores.column(col, width=ancho, minwidth=ancho)
        self.tabla_errores.column("Mensaje", width=ancho_mensaje, minwidth=ancho_legible)
        # Si el panel es muy estrecho, la barra horizontal da acceso al mensaje completo
        if necesita_scroll and not self.scroll_h_errores.winfo_manager():
            self.scroll_h_errores.pack(side="bottom", fill="x",
                                       before=self.scroll_err_errores)
        elif not necesita_scroll and self.scroll_h_errores.winfo_manager():
            self.scroll_h_errores.pack_forget()
        # El detalle inferior envuelve el texto según el ancho real del panel
        ancho_panel = self.tabla_errores.master.winfo_width()
        if ancho_panel > 1:
            self.lbl_detalle.config(wraplength=max(200, ancho_panel - 24))

    def _cancelar_pendientes(self, _evento=None):
        for pendiente in (self._resaltado_pendiente, self._dibujo_pendiente):
            if pendiente:
                try:
                    self.editor.after_cancel(pendiente)
                except tk.TclError:
                    pass
        self._resaltado_pendiente = self._dibujo_pendiente = None

    def _desplazar(self, *args):
        self.editor.yview(*args)
        self._dibujar_numeros()

    def _dibujar_numeros(self):
        self._dibujo_pendiente = None
        self.numeros.delete("all")
        indice = self.editor.index("@0,0")
        while True:
            info = self.editor.dlineinfo(indice)
            if info is None:
                break
            linea = indice.split(".")[0]
            self.numeros.create_text(36, info[1], anchor="ne", text=linea,
                                     font=FUENTE, fill=estilos.TEXTO_DESACTIVADO)
            indice = self.editor.index(f"{indice}+1line")
            if indice.split(".")[0] == linea:
                break

    def _al_modificar(self, _evento=None):
        self._actualizar_etiqueta_archivo()

    def _programar_resaltado(self, _evento=None):
        if self._resaltado_pendiente:
            self.editor.after_cancel(self._resaltado_pendiente)
        self._resaltado_pendiente = self.editor.after(120, self.resaltar)
        self._dibujar_numeros()

    def resaltar(self):
        """Colorea palabras clave, comentarios, números, cadenas y caracteres inválidos."""
        self._resaltado_pendiente = None
        for tag in ESTILOS:
            self.editor.tag_remove(tag, "1.0", "end")
        tokens, _ = lx.tokenizar(self.texto(), incluir_comentarios=True)
        for t in tokens:
            tag = TAG_DE_TOKEN.get(t.tipo)
            if tag and t.longitud:
                inicio = f"{t.linea}.{t.columna - 1}"
                self.editor.tag_add(tag, inicio, f"{inicio}+{t.longitud}c")

    def texto(self) -> str:
        return self.editor.get("1.0", "end-1c")

    def poner_texto(self, texto: str):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", texto)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.tag_remove("linea_marcada", "1.0", "end")
        self.resaltar()
        self._actualizar_etiqueta_archivo()
        if self._dibujo_pendiente:
            self.editor.after_cancel(self._dibujo_pendiente)
        self._dibujo_pendiente = self.editor.after_idle(self._dibujar_numeros)

    def _actualizar_etiqueta_archivo(self):
        nombre = os.path.relpath(self.ruta_reglas, BASE_DIR)
        cambios = " • sin guardar" if self.editor.edit_modified() else ""
        self.lbl_archivo.config(text=f"{nombre}{cambios}")

    def existe_archivo(self) -> bool:
        return os.path.isfile(self.ruta_reglas)

    def cargar_archivo(self):
        texto = ""
        if self.existe_archivo():
            with open(self.ruta_reglas, encoding="utf-8") as f:
                texto = f.read()
        self.poner_texto(texto)

    def guardar(self):
        os.makedirs(os.path.dirname(self.ruta_reglas), exist_ok=True)
        with open(self.ruta_reglas, "w", encoding="utf-8") as f:
            f.write(self.texto())
        self.editor.edit_modified(False)
        self._actualizar_etiqueta_archivo()
        self._estado("Guardado", "#0052cc")

    def recargar_archivo(self):
        if self.editor.edit_modified() and not messagebox.askyesno(
                "Recargar archivo", "Hay cambios sin guardar que se perderán. ¿Recargar el archivo?",
                parent=self.padre):
            return
        self.cargar_archivo()
        self._estado("Archivo recargado (pulsa Compilar para aplicarlo)", "#6d4c41")

    def _estado(self, texto: str, color: str):
        """Muestra el estado como insignia; conserva la firma (texto, color)."""
        color_texto, color_fondo = COLORES_ESTADO.get(color, (color, estilos.FONDO))
        self.lbl_estado.config(text=texto, fg=color_texto, bg=color_fondo)

    def compilar_y_cargar(self) -> ResultadoCompilacion:
        """Compila el editor y, si no hay errores, reemplaza las reglas del usuario en el motor."""
        contexto = ContextoBase.desde_archivo_pl(self.motor.ruta_base)
        resultado = compilar(self.texto(), contexto)
        self.ultimo_resultado = resultado

        if resultado.ok:
            try:
                self.motor.cargar_reglas_usuario(resultado.hechos)
            except MotorInferenciaError as e:
                self._estado("Prolog rechazó las reglas", "#c62828")
                messagebox.showerror("Error al cargar en Prolog", str(e), parent=self.padre)
                return resultado
            escribir_archivo(resultado.codigo_prolog, self.ruta_generado)
            self._estado(resultado.resumen(), "#2e7d32")
            self.al_cargar(resultado)
        else:
            self._estado(resultado.resumen() + " (el motor no cambió)", "#c62828")

        self._mostrar_errores(resultado)
        self._mostrar_prolog(resultado)
        return resultado

    def _mostrar_errores(self, resultado: ResultadoCompilacion):
        self.tabla_errores.delete(*self.tabla_errores.get_children())
        self._errores_por_item.clear()
        self.editor.tag_remove("linea_marcada", "1.0", "end")
        self.lbl_detalle.config(text="")
        filas = [("Error", "error", e) for e in resultado.errores]
        filas += [("Advertencia", "advertencia", a) for a in resultado.advertencias]
        for tipo, tag, e in filas:
            item = self.tabla_errores.insert("", "end", values=(tipo, e.etapa, e.linea, e.mensaje),
                                             tags=(tag,))
            self._errores_por_item[item] = e
        if resultado.ok and not resultado.advertencias:
            self.lbl_detalle.config(text="Sin errores ni advertencias.",
                                    foreground=estilos.VERDE_TEXTO)

    def _mostrar_prolog(self, resultado: ResultadoCompilacion):
        self.txt_prolog.config(state="normal")
        self.txt_prolog.delete("1.0", "end")
        if resultado.ok:
            self.txt_prolog.insert("1.0", resultado.codigo_prolog)
        else:
            self.txt_prolog.insert("1.0", "% No se generó código: corrige los errores y vuelve a compilar.")
        self.txt_prolog.config(state="disabled")

    def _ir_a_error(self, _evento=None):
        seleccion = self.tabla_errores.selection()
        if not seleccion:
            return
        e = self._errores_por_item[seleccion[0]]
        self.lbl_detalle.config(text=f"[{e.etapa}] {e}")
        self.ir_a_linea(e.linea, e.columna)

    def ir_a_linea(self, linea: int, columna: int = 1):
        """Lleva el cursor a la línea indicada y la resalta."""
        self.editor.tag_remove("linea_marcada", "1.0", "end")
        self.editor.tag_add("linea_marcada", f"{linea}.0", f"{linea}.0 lineend +1c")
        self.editor.mark_set("insert", f"{linea}.{max(columna - 1, 0)}")
        self.editor.see("insert")
        self.editor.focus_set()
        self._dibujar_numeros()
