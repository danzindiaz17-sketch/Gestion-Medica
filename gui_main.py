"""Interfaz gráfica (Tkinter) del sistema de gestión médica."""

import os
import re
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, font as tkfont, messagebox, ttk

import analitica
import estilos
import imagenes
from analitica import AnalizadorSalud
from datos_ejemplo import crear_pacientes_ejemplo
from graficos import DatosGraficos, PestanaGraficos
from gui_reglas import PestanaReglas
from pacientes import Paciente
from puente_prolog import MotorDiagnostico
from repositorio import RepositorioJSON, RepositorioPacientes
from triaje import ExplicacionTriaje, NivelTriaje, ProtocoloTriaje, TriajeProlog
from excepciones import DatoPacienteInvalidoError, MotorInferenciaError, NombreInvalidoError

_NOMBRES_VISIBLES: dict[str, str] = {}

TEXTO_PREVALENCIA = {1: "rara", 2: "común", 3: "muy común"}


def cargar_nombres_visibles(motor: MotorDiagnostico) -> None:
    """Carga los nombres para mostrar que declara la base de conocimiento."""
    _NOMBRES_VISIBLES.clear()
    _NOMBRES_VISIBLES.update(motor.nombres_visibles())


def formatear_nombre(texto: str, nombres: dict[str, str] | None = None) -> str:
    """Texto para mostrar de un átomo: nombre_visible/2 o "dolor_muscular" -> "Dolor muscular"."""
    tabla = _NOMBRES_VISIBLES if nombres is None else nombres
    if texto in tabla:
        return tabla[texto]
    return texto.replace("_", " ").strip().capitalize()


class ContenedorChips(tk.Frame):
    """Chips que se acomodan en filas según el ancho disponible y fijan su altura."""

    SEPARACION = 4
    SEPARACION_VERTICAL = 2

    def __init__(self, padre, fondo: str, chips: list[tuple[str, str, str]], **kwargs):
        super().__init__(padre, bg=fondo, **kwargs)
        self._ancho_previo = -1
        self._reintentos = 0
        self.chips = []
        for contenido, color_texto, color_fondo in chips:
            self.chips.append(
                tk.Label(self, text=contenido, bg=color_fondo, fg=color_texto,
                         font=estilos.FUENTE_CHIP, padx=8, pady=2)
            )
        self.bind("<Configure>", self._reacomodar)
        self.after_idle(self._reacomodar)

    def _reacomodar(self, evento=None):
        """Coloca los chips en filas y ajusta la altura a las filas usadas."""
        ancho = evento.width if evento is not None else self.winfo_width()
        if ancho <= 1:
            # Todavía no hay geometría: se reintenta un par de veces, sin bucles
            if self._reintentos < 2 and self.winfo_exists():
                self._reintentos += 1
                self.after_idle(self._reacomodar)
            return
        self._reintentos = 0
        if ancho == self._ancho_previo:
            return
        self._ancho_previo = ancho

        x = y = 0
        alto_fila = 0
        for chip in self.chips:
            ancho_chip = chip.winfo_reqwidth()
            if x and x + ancho_chip > ancho:
                x = 0
                y += alto_fila + self.SEPARACION_VERTICAL
                alto_fila = 0
            chip.place(x=x, y=y)
            x += ancho_chip + self.SEPARACION
            alto_fila = max(alto_fila, chip.winfo_reqheight())

        alto = y + alto_fila
        if int(self.cget("height")) != alto:
            self.configure(height=alto)


class MediLogicGUI:
    def __init__(self, root, protocolo_triaje: ProtocoloTriaje | None = None,
                 repositorio: RepositorioPacientes | None = None):
        self.root = root
        self.root.title("Sistema de Diagnóstico y Analítica")
        estilos.aplicar_tema(self.root)

        self.repositorio = repositorio or RepositorioJSON()

        self.lista_pacientes: list[Paciente] = []
        self.contador_pacientes = 1
        self.paciente_actual: Paciente | None = None
        self.explicacion_actual: dict | None = None
        self.inicializado = False
        self._after_redibujar_cabecera = None
        self._after_centrar_estado_vacio = None
        self._ancho_cabecera = 0
        self._item_fondo_cabecera = None
        self._imagen_fondo_cabecera = None
        self._imagen_logo_cabecera = None
        self._item_logo_cabecera = None
        self._item_titulo_cabecera = None
        self._imagen_estado_vacio = None

        try:
            self.motor = MotorDiagnostico("motor_diagnostico.pl")
            cargar_nombres_visibles(self.motor)
        except Exception as e:
            messagebox.showerror("Error de Inicialización",
                                 f"No se pudo conectar con SWI-Prolog.\nVerifique que SWI-Prolog y 'pyswip' estén instalados.\nDetalle: {e}")
            self.root.destroy()
            return

        self.protocolo_triaje = protocolo_triaje or TriajeProlog(self.motor)

        self.crear_interfaz()
        self.ajustar_tamano_ventana()
        self.inicializado = True
        self.cargar_reglas_usuario_al_iniciar()
        self.cargar_pacientes_guardados()

    def cargar_pacientes_guardados(self):
        """Carga el historial guardado (sin volver a consultar Prolog) y continúa la numeración."""
        try:
            self.lista_pacientes = self.repositorio.cargar()
        except OSError as e:
            self.lista_pacientes = []
            messagebox.showerror("Pacientes guardados",
                                 f"No se pudo leer el historial de pacientes.\nDetalle: {e}")
        self.contador_pacientes = self.siguiente_numero_paciente(self.repositorio.ultimo_id)
        self.actualizar_vistas()
        self.mostrar_estado_guardado()
        if self.repositorio.advertencias:
            messagebox.showwarning("Pacientes guardados", "\n\n".join(self.repositorio.advertencias))

    def actualizar_vistas(self):
        """Refresca Analítica, Gráficos y Especialidades."""
        self.actualizar_pestana_analitica()
        self.pestana_graficos.actualizar()
        self.actualizar_pestana_especialidades()

    def datos_graficos(self) -> DatosGraficos:
        """Datos de la pestaña Gráficos."""
        pacientes = self.lista_pacientes
        nombres_guardados = self.nombres_especialidad_guardados()
        return DatosGraficos(
            total=len(pacientes),
            triaje=analitica.conteo_por_triaje(pacientes),
            especialidades=analitica.conteo_por_especialidad(
                pacientes, lambda e: self.nombre_especialidad(e, nombres_guardados)),
            sintomas=analitica.sintomas_mas_frecuentes(pacientes, 10, formatear_nombre),
            edades=analitica.conteo_por_grupo_edad(pacientes),
        )

    def siguiente_numero_paciente(self, ultimo_id: int = 0) -> int:
        """Próximo número de ID: el mayor entre ultimo_id y el ID más alto, más 1."""
        numeros = [int(m.group(1)) for p in self.lista_pacientes
                   if (m := re.fullmatch(r"P-(\d+)", p.id_persona))]
        return max(ultimo_id, *numeros, 0) + 1

    def guardar_pacientes(self) -> bool:
        """Guarda todo el historial."""
        try:
            # contador_pacientes es el próximo número: el último asignado es el anterior
            self.repositorio.guardar(self.lista_pacientes, ultimo_id=self.contador_pacientes - 1)
        except OSError as e:
            self.lbl_guardado.config(text="No se pudieron guardar los pacientes",
                                     foreground=estilos.GUARDADO_ERROR)
            messagebox.showerror("Error al guardar",
                                 f"No se pudo guardar el historial de pacientes.\nDetalle: {e}")
            return False
        self.mostrar_estado_guardado()
        return True

    def mostrar_estado_guardado(self):
        n = len(self.lista_pacientes)
        texto = f"{n} paciente guardado" if n == 1 else f"{n} pacientes guardados"
        self.lbl_guardado.config(text=texto, foreground=estilos.GUARDADO_OK)

    def cargar_reglas_usuario_al_iniciar(self):
        """Compila reglas/enfermedades.reglas; si tiene errores, sigue con la base original."""
        if not self.pestana_reglas.existe_archivo():
            return
        resultado = self.pestana_reglas.compilar_y_cargar()
        if not resultado.ok:
            messagebox.showwarning(
                "Reglas del usuario",
                f"reglas/enfermedades.reglas tiene {len(resultado.errores)} error(es) y no se cargó.\n"
                "El programa funciona con la base de conocimiento original.\n"
                "Revisa los errores en la pestaña «Reglas»."
            )

    def al_cargar_reglas(self, resultado):
        """Tras compilar las reglas, muestra las especialidades nuevas sin reiniciar."""
        cargar_nombres_visibles(self.motor)
        self.especialidades = self.motor.listar_especialidades()
        self.construir_radios_especialidad()
        self.actualizar_pestana_especialidades()
        self.pestana_graficos.actualizar()

    def ajustar_tamano_ventana(self):
        """Dimensiona la ventana a su contenido; si no cabe en la pantalla, la maximiza."""
        self.root.update_idletasks()
        ancho = max(self.root.winfo_reqwidth(), 780)
        alto = self.root.winfo_reqheight()
        alto_disponible = self.root.winfo_screenheight() - 80  # barra de tareas y título
        if alto > alto_disponible:
            self.root.geometry(f"{ancho}x{alto_disponible}+0+0")
            try:
                self.root.state("zoomed")  # Windows
            except tk.TclError:
                pass
        else:
            self.root.geometry(f"{ancho}x{alto}")
        self.root.minsize(700, min(alto, alto_disponible))

    def crear_interfaz(self):
        padding_vertical_titulo = 4
        alto_cabecera = (
            tkfont.Font(root=self.root, font=estilos.FUENTE_TITULO).metrics("linespace")
            + 2 * padding_vertical_titulo
        )
        lbl_titulo = tk.Canvas(
            self.root, height=alto_cabecera, bg=estilos.PRIMARIO,
            highlightthickness=0, bd=0
        )
        lbl_titulo.pack(fill="x")
        self._canvas_cabecera = lbl_titulo
        self._imagen_logo_cabecera = imagenes.logo_cruz(30)
        if self._imagen_logo_cabecera is not None:
            self._item_logo_cabecera = lbl_titulo.create_image(
                14, alto_cabecera / 2, image=self._imagen_logo_cabecera,
                anchor="w", tags=("logo_cabecera",)
            )
            x_titulo = 14 + 30 + 12
        else:
            x_titulo = 14
        self._item_titulo_cabecera = lbl_titulo.create_text(
            x_titulo, alto_cabecera / 2, text="Sistema de Gestión Médica",
            font=estilos.FUENTE_TITULO, fill="white", anchor="w",
            tags=("texto_cabecera",)
        )
        lbl_titulo.bind("<Configure>", self._programar_redibujado_cabecera, add="+")
        lbl_titulo.bind("<Destroy>", self._cancelar_redibujado_cabecera, add="+")

        # Se empaqueta antes del Notebook para que nunca quede tapada
        barra_estado = tk.Frame(self.root, bg=estilos.TARJETA,
                                highlightthickness=1, highlightbackground=estilos.BORDE)
        barra_estado.pack(side="bottom", fill="x")
        self.lbl_guardado = ttk.Label(barra_estado, text="", style="Estado.TLabel")
        self.lbl_guardado.pack(side="left")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(8, 6))

        self.especialidades = self.motor.listar_especialidades()

        self.tab_diagnostico = ttk.Frame(self.notebook, style="Pagina.TFrame")
        self.tab_analitica = ttk.Frame(self.notebook, style="Pagina.TFrame")
        self.tab_graficos = ttk.Frame(self.notebook, style="Pagina.TFrame")
        self.tab_especialidades = ttk.Frame(self.notebook, style="Pagina.TFrame")
        self.tab_reglas = ttk.Frame(self.notebook, style="Pagina.TFrame")

        self.notebook.add(self.tab_diagnostico, text=" Diagnóstico y Clasificación ")
        self.notebook.add(self.tab_analitica, text=" Analítica y Estadísticas ")
        self.notebook.add(self.tab_graficos, text=" Gráficos ")
        self.notebook.add(self.tab_especialidades, text=" Especialidades ")
        self.notebook.add(self.tab_reglas, text=" Reglas ")

        self.build_tab_diagnostico()
        self.build_tab_analitica()
        self.build_tab_especialidades()
        self.pestana_graficos = PestanaGraficos(self.tab_graficos, self.datos_graficos)
        self.pestana_reglas = PestanaReglas(self.tab_reglas, self.motor, self.al_cargar_reglas)
        self.mostrar_estado_vacio()

    def _programar_redibujado_cabecera(self, evento):
        if evento.widget is not self._canvas_cabecera or evento.width <= 1:
            return
        if evento.width == self._ancho_cabecera:
            if self._after_redibujar_cabecera is not None:
                self._canvas_cabecera.after_cancel(self._after_redibujar_cabecera)
                self._after_redibujar_cabecera = None
            return
        if self._after_redibujar_cabecera is not None:
            self._canvas_cabecera.after_cancel(self._after_redibujar_cabecera)
        self._after_redibujar_cabecera = self._canvas_cabecera.after(
            80, self._redibujar_cabecera
        )

    def _redibujar_cabecera(self):
        self._after_redibujar_cabecera = None
        canvas = self._canvas_cabecera
        ancho, alto = canvas.winfo_width(), canvas.winfo_height()
        if ancho <= 1 or alto <= 1 or ancho == self._ancho_cabecera:
            return

        imagen = imagenes.degradado_cabecera(ancho, alto)
        if imagen is not None:
            if self._item_fondo_cabecera is None:
                self._item_fondo_cabecera = canvas.create_image(
                    0, 0, image=imagen, anchor="nw", tags=("fondo_cabecera",)
                )
            else:
                canvas.itemconfigure(self._item_fondo_cabecera, image=imagen)
            canvas.tag_lower(self._item_fondo_cabecera)
            if self._item_logo_cabecera is not None:
                canvas.tag_raise(self._item_logo_cabecera)
            canvas.tag_raise(self._item_titulo_cabecera)
            self._imagen_fondo_cabecera = imagen
        self._ancho_cabecera = ancho

    def _cancelar_redibujado_cabecera(self, evento):
        if (evento.widget is self._canvas_cabecera
                and self._after_redibujar_cabecera is not None):
            self._canvas_cabecera.after_cancel(self._after_redibujar_cabecera)
            self._after_redibujar_cabecera = None

    def _agregar_degradado_cabecera_ventana(self, cabecera):
        lienzo = tk.Canvas(
            cabecera, bg=estilos.CABECERA_FONDO, highlightthickness=0, bd=0
        )
        lienzo.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(lienzo)

    def build_tab_diagnostico(self):
        """Pestaña de captura en dos columnas: datos a la izquierda, resultado a la derecha."""
        self.tab_diagnostico.columnconfigure(0, weight=1)
        self.tab_diagnostico.columnconfigure(1, weight=1)
        self.tab_diagnostico.rowconfigure(0, weight=1)

        columna_izq = ttk.Frame(self.tab_diagnostico, style="Pagina.TFrame")
        columna_izq.grid(row=0, column=0, sticky="nsew", padx=(10, 5), pady=(8, 2))
        columna_der = ttk.Frame(self.tab_diagnostico, style="Pagina.TFrame")
        columna_der.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=8)
        columna_der.columnconfigure(0, weight=1)
        columna_der.rowconfigure(1, weight=1)

        # Distribuye el alto sobrante entre las tarjetas y mantiene el botón al final.
        columna_izq.columnconfigure(0, weight=1)
        columna_izq.rowconfigure(0, weight=2)
        columna_izq.rowconfigure(1, weight=3)
        columna_izq.rowconfigure(2, weight=2)

        frame_datos = ttk.LabelFrame(columna_izq, text="Datos del paciente")
        frame_datos.grid(row=0, column=0, sticky="nsew")
        frame_datos.columnconfigure(0, weight=1)

        ttk.Label(frame_datos, text="Nombre").grid(row=0, column=0, padx=(2, 6), pady=2, sticky="w")
        ttk.Label(frame_datos, text="Edad").grid(row=0, column=1, padx=(8, 0), pady=2, sticky="w")
        self.ent_nombre = ttk.Entry(frame_datos, width=28)
        self.ent_nombre.grid(row=1, column=0, padx=(2, 12), pady=2, ipady=2, sticky="ew")

        self.ent_edad = ttk.Entry(frame_datos, width=6)
        self.ent_edad.grid(row=1, column=1, padx=(8, 4), pady=2, ipady=2, sticky="w")

        frame_vitales = ttk.LabelFrame(columna_izq, text="Constantes vitales")
        frame_vitales.grid(row=1, column=0, sticky="nsew", pady=(3, 0))
        for columna in range(3):
            frame_vitales.columnconfigure(columna, weight=1, uniform="constante")

        campos = [
            ("Sat. O2 (%)", "ent_sat"),
            ("Presión sistólica (mmHg)", "ent_presion"),
            ("Temperatura (°C)", "ent_temp"),
            ("Frec. cardíaca (lpm)", "ent_fc"),
            ("Frec. respiratoria (rpm)", "ent_fr"),
        ]
        for i, (texto, atributo) in enumerate(campos):
            fila, col = divmod(i, 3)
            fila *= 2
            ttk.Label(frame_vitales, text=texto).grid(row=fila, column=col,
                                                      padx=(2, 6), pady=2, sticky="w")
            entrada = ttk.Entry(frame_vitales, width=7)
            entrada.grid(row=fila + 1, column=col, padx=(2, 30), pady=2,
                         ipady=2, sticky="ew")
            setattr(self, atributo, entrada)

        frame_sintomas = ttk.LabelFrame(columna_izq, text="Síntomas")
        frame_sintomas.grid(row=2, column=0, sticky="nsew", pady=(3, 0))

        ttk.Label(frame_sintomas, text="Separados por coma. Ejemplo: tos, dolor de cabeza, mareo",
                  style="Ayuda.TLabel").pack(anchor="w", padx=2)
        ttk.Label(frame_sintomas, text="La fiebre se detecta sola con la temperatura registrada.",
                  style="Ayuda.TLabel").pack(anchor="w", padx=2)
        self.ent_sintomas = ttk.Entry(frame_sintomas)
        self.ent_sintomas.pack(fill="x", padx=2, ipady=6, pady=(4, 2))

        btn_analizar = tk.Button(columna_izq, text="Evaluar en Prolog & Guardar Paciente",
                                 bg=estilos.PRIMARIO, fg="white",
                                 activebackground=estilos.PRIMARIO_ACTIVO, activeforeground="white",
                                 font=estilos.FUENTE_BOTON_PRINCIPAL, relief="flat", bd=0,
                                 padx=12, pady=4, cursor="hand2",
                                 command=self.procesar_paciente)
        btn_analizar.grid(row=3, column=0, sticky="sew", pady=(6, 0))

        self.frame_derivacion = ttk.LabelFrame(columna_der, text="Derivar a especialidad")
        self.frame_derivacion.grid(row=0, column=0, sticky="ew")
        self.frame_derivacion.columnconfigure(0, weight=1)

        self.var_especialidad = tk.StringVar(value="")
        self.radios_especialidad: list[ttk.Radiobutton] = []
        self.radios_habilitados = True
        # Frame propio: los radios se reconstruyen cuando las reglas agregan especialidades
        self.frame_radios = ttk.Frame(self.frame_derivacion)
        self.frame_radios.grid(row=0, column=0, sticky="ew", pady=(0, 0))
        for columna in range(3):
            self.frame_radios.columnconfigure(columna, weight=1, uniform="especialidad")
        self.construir_radios_especialidad()

        frame_botones = ttk.Frame(self.frame_derivacion)
        frame_botones.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        for columna in range(2):
            frame_botones.columnconfigure(columna, weight=1, uniform="boton_derivacion")

        self.colores_boton: dict[tk.Button, tuple[str, str]] = {}

        self.btn_derivar = tk.Button(
            frame_botones, text="Derivar paciente",
            font=estilos.FUENTE_BOTON_PRINCIPAL, relief="flat", bd=0,
            padx=12, pady=2, cursor="hand2", command=self.derivar_paciente
        )
        self.colores_boton[self.btn_derivar] = (estilos.PRIMARIO, estilos.PRIMARIO_ACTIVO)
        self.btn_derivar.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_por_que = tk.Button(
            frame_botones, text="¿Por qué?",
            font=estilos.FUENTE_BOTON, relief="flat", bd=0,
            padx=12, pady=2, cursor="hand2", command=self.mostrar_por_que
        )
        self.colores_boton[self.btn_por_que] = (estilos.SECUNDARIO, estilos.SECUNDARIO_ACTIVO)
        self.btn_por_que.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.establecer_estado_boton(self.btn_derivar, False)
        self.establecer_estado_boton(self.btn_por_que, False)

        frame_res = ttk.LabelFrame(columna_der, text="Resultado")
        frame_res.grid(row=1, column=0, sticky="nsew", pady=(3, 0))

        self.txt_resultados = tk.Text(frame_res, height=16, width=46, state="disabled",
                                      font=estilos.FUENTE_RESULTADO, wrap="word",
                                      bg=estilos.TARJETA, fg=estilos.TEXTO,
                                      relief="flat", bd=0, padx=8, pady=6,
                                      highlightthickness=0, spacing1=0, spacing3=1)
        # Widgets (franja y barras) incrustados en el Text; se destruyen al repintar
        self._widgets_resultado: list[tk.Widget] = []
        self._franja: tuple[tk.Canvas, NivelTriaje] | None = None
        self._franja_ancho = 0
        self.txt_resultados.bind("<Configure>", self._dibujar_franja_triaje)
        self.txt_resultados.bind(
            "<Configure>", self._programar_centrado_estado_vacio, add="+"
        )
        self.txt_resultados.bind(
            "<Destroy>", self._cancelar_centrado_estado_vacio, add="+"
        )
        self.txt_resultados.tag_configure("id", font=estilos.FUENTE_RESULTADO_TITULO,
                                          foreground=estilos.TEXTO_SECUNDARIO)
        self.txt_resultados.tag_configure("motivo", font=estilos.FUENTE_RESULTADO,
                                          foreground=estilos.TEXTO_SECUNDARIO,
                                          lmargin1=10, lmargin2=10, spacing1=1)
        self.txt_resultados.tag_configure("seccion", font=estilos.FUENTE_RESULTADO_SECCION,
                                          foreground=estilos.TEXTO, spacing1=3, spacing3=2)
        self.txt_resultados.tag_configure("secundario", font=estilos.FUENTE_INDICACION,
                                          foreground=estilos.TEXTO_SECUNDARIO)
        self.txt_resultados.tag_configure("diagnostico", font=estilos.FUENTE_RESULTADO,
                                          lmargin1=10, lmargin2=20, spacing1=1)
        self.txt_resultados.tag_configure("nota", font=estilos.FUENTE_AYUDA,
                                          foreground=estilos.TEXTO_SECUNDARIO, spacing1=2)
        self.txt_resultados.tag_configure("derivacion", font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
                                          foreground=estilos.PRIMARIO, spacing1=4)
        scrollbar_res = ttk.Scrollbar(frame_res, orient="vertical", command=self.txt_resultados.yview)
        self.txt_resultados.configure(yscrollcommand=scrollbar_res.set)
        self.txt_resultados.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scrollbar_res.pack(side="right", fill="y")

    # --- Piezas visuales incrustadas en el cuadro de resultados ---

    @staticmethod
    def _rectangulo_redondeado(lienzo: tk.Canvas, x1, y1, x2, y2, radio: float, **opciones):
        """Rectángulo de esquinas redondeadas dibujado con un polígono suavizado."""
        puntos = (
            x1 + radio, y1, x2 - radio, y1, x2, y1, x2, y1 + radio,
            x2, y2 - radio, x2, y2, x2 - radio, y2, x1 + radio, y2,
            x1, y2, x1, y2 - radio, x1, y1 + radio, x1, y1,
        )
        return lienzo.create_polygon(puntos, smooth=True, **opciones)

    def _barra_porcentaje(self, padre, porcentaje: int, ancho: int = 160,
                          alto: int = 10, fondo: str = estilos.TARJETA) -> tk.Canvas:
        """Barra con el relleno proporcional al porcentaje."""
        lienzo = tk.Canvas(padre, width=ancho, height=alto, bg=fondo,
                           highlightthickness=0, bd=0)
        self._rectangulo_redondeado(lienzo, 0, 0, ancho, alto, alto / 2,
                                    fill=estilos.PISTA_BARRA, outline=estilos.PISTA_BARRA)
        proporcion = max(0, min(100, int(porcentaje)))
        relleno = max(alto, round(ancho * proporcion / 100))
        self._rectangulo_redondeado(lienzo, 0, 0, relleno, alto, alto / 2,
                                    fill=estilos.RELLENO_BARRA, outline=estilos.RELLENO_BARRA)
        return lienzo

    def _dibujar_franja_triaje(self, _evento=None):
        """(Re)dibuja la franja al ancho actual del cuadro de resultados."""
        if self._franja is None:
            return
        lienzo, nivel = self._franja
        ancho = max(self.txt_resultados.winfo_width() - 24, 120)
        if self._franja_ancho != ancho:
            self._franja_ancho = ancho
            lienzo.configure(width=ancho)
        alto = 40
        lienzo.delete("all")
        self._rectangulo_redondeado(lienzo, 0, 0, ancho, alto, 10,
                                    fill=nivel.color, outline=nivel.color)
        color = estilos.FRANJA_TEXTO[nivel]
        lienzo.create_oval(16, alto / 2 - 5, 26, alto / 2 + 5, fill=color, outline=color)
        lienzo.create_text(38, alto / 2, text=nivel.value.upper(), anchor="w",
                           fill=color, font=estilos.FUENTE_FRANJA)

    def _insertar_franja_triaje(self, nivel: NivelTriaje):
        """Incrusta en el Text la franja del nivel de triaje."""
        lienzo = tk.Canvas(self.txt_resultados, height=40, width=200,
                           bg=estilos.TARJETA, highlightthickness=0, bd=0)
        self.txt_resultados.window_create(tk.END, window=lienzo, padx=6, pady=2)
        self.txt_resultados.insert(tk.END, "\n")
        self._widgets_resultado.append(lienzo)
        self._franja = (lienzo, nivel)
        self._franja_ancho = 0
        self._dibujar_franja_triaje()

    def _ancho_barra_diagnosticos(self, diagnosticos: list[dict]) -> int:
        """Ancho de barra que deja el diagnóstico completo en una sola línea."""
        disponible = self.txt_resultados.winfo_width() - 2 * 8 - 2 * 8  # padx del Text y de la ventana
        if disponible < 200:  # aún sin geometría: se usa el máximo previsto
            return 160
        fuente_nombre = tkfont.Font(font=estilos.FUENTE_RESULTADO_DIAGNOSTICO)
        fuente_porcentaje = tkfont.Font(font=estilos.FUENTE_RESULTADO_DIAGNOSTICO)
        fuente_derivacion = tkfont.Font(font=estilos.FUENTE_RESULTADO_DERIVACION)
        ancho_nombre = max(fuente_nombre.measure(formatear_nombre(d["enfermedad"]))
                           for d in diagnosticos)
        ancho_porcentaje = fuente_porcentaje.measure("100 %")
        ancho_derivacion = max(
            fuente_derivacion.measure(f"Derivar a: {formatear_nombre(d['especialidad'])}")
            for d in diagnosticos)
        huecos = 8 + 8 + 10  # nombre→barra, barra→porcentaje, porcentaje→derivación
        sobrante = disponible - ancho_nombre - ancho_porcentaje - ancho_derivacion - huecos
        return max(60, min(160, sobrante))

    def _insertar_diagnostico(self, d: dict, ancho_barra: int = 160):
        """Incrusta un diagnóstico en una línea: nombre, barra, porcentaje y derivación."""
        fila = tk.Frame(self.txt_resultados, bg=estilos.TARJETA)
        tk.Label(fila, text=formatear_nombre(d["enfermedad"]), bg=estilos.TARJETA,
                 fg=estilos.TEXTO, font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
                 pady=0, anchor="w").grid(row=0, column=0, sticky="w", padx=(0, 8))
        barra = self._barra_porcentaje(fila, d["porcentaje"], ancho=ancho_barra)
        barra.grid(row=0, column=1, sticky="w", padx=(0, 8))
        self._widgets_resultado.append(barra)
        tk.Label(fila, text=f"{d['porcentaje']} %", bg=estilos.TARJETA,
                 fg=estilos.TEXTO, font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
                 pady=0, anchor="w").grid(row=0, column=2, sticky="w")
        tk.Label(fila, text=f"Derivar a: {formatear_nombre(d['especialidad'])}",
                 bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO,
                 font=estilos.FUENTE_RESULTADO_DERIVACION, pady=0, anchor="w").grid(
                     row=0, column=3, sticky="w", padx=(10, 0))
        self.txt_resultados.window_create(tk.END, window=fila, padx=8, pady=0)
        self.txt_resultados.insert(tk.END, "\n")
        self._widgets_resultado.append(fila)

    def _limpiar_widgets_resultado(self):
        """Destruye la franja y las barras incrustadas antes de cada repintado."""
        for widget in self._widgets_resultado:
            try:
                widget.destroy()
            except tk.TclError:
                pass  # ya se destruyó junto con el Text
        self._widgets_resultado = []
        self._franja = None
        self._franja_ancho = 0

    def construir_radios_especialidad(self, columnas: int = 3):
        """(Re)crea un botón de radio por cada especialidad de self.especialidades."""
        for radio in self.radios_especialidad:
            radio.destroy()
        self.radios_especialidad = []
        if self.var_especialidad.get() not in self.especialidades:
            self.var_especialidad.set("")
        estado = tk.NORMAL if self.radios_habilitados else tk.DISABLED
        for i, esp in enumerate(self.especialidades):
            radio = ttk.Radiobutton(
                self.frame_radios,
                text=formatear_nombre(esp),
                value=esp,
                variable=self.var_especialidad,
                state=estado,
                style="Chip.Toolbutton",
            )
            radio.grid(row=i // columnas, column=i % columnas, padx=2, pady=1, sticky="ew")
            self.radios_especialidad.append(radio)

    @staticmethod
    def leer_numero(entrada: ttk.Entry, tipo: type, mensaje_error: str):
        """Convierte un campo a int/float o lanza DatoPacienteInvalidoError con el mensaje dado."""
        try:
            return tipo(entrada.get().strip())
        except ValueError:
            raise DatoPacienteInvalidoError(mensaje_error) from None

    def procesar_paciente(self):
        try:
            nombre = self.ent_nombre.get().strip()
            if not nombre:
                raise NombreInvalidoError()

            edad = self.leer_numero(self.ent_edad, int, "La edad debe ser un número entero.")
            sat = self.leer_numero(self.ent_sat, float, "La saturación de O2 debe ser un número.")
            presion = self.leer_numero(self.ent_presion, float, "La presión sistólica debe ser un número.")
            temp = self.leer_numero(self.ent_temp, float, "La temperatura debe ser un número.")
            fc = self.leer_numero(self.ent_fc, float, "La frecuencia cardíaca debe ser un número.")
            fr = self.leer_numero(self.ent_fr, float, "La frecuencia respiratoria debe ser un número.")
            sintomas_raw = self.ent_sintomas.get().split(',')

            id_pac = f"P-{self.contador_pacientes:03d}"
            p = Paciente(id_persona=id_pac, nombre=nombre, edad=edad, seguro="General")
            p.registrar_signos(
                saturacion_oxigeno=sat,
                presion_sistolica=presion,
                temperatura=temp,
                frecuencia_cardiaca=fc,
                frecuencia_respiratoria=fr,
            )

            for s in sintomas_raw:
                p.agregar_sintoma(s)

            datos = self.evaluar_paciente(p)
            diagnosticos = datos["diagnosticos"]
            especialidad_auto = datos["especialidad_auto"]

            self.mostrar_resultado_texto(p, datos["triaje"], diagnosticos, datos["desconocidos"],
                                         especialidad_auto)

            self.lista_pacientes.append(p)
            self.contador_pacientes += 1

            self.paciente_actual = p
            self.explicacion_actual = datos
            self.establecer_estado_boton(self.btn_por_que, True)
            if especialidad_auto:
                p.derivar([especialidad_auto])
                self.var_especialidad.set(especialidad_auto)
                self.habilitar_derivacion(False)
            else:
                self.habilitar_derivacion(True)
                self.preseleccionar_especialidades(diagnosticos)

            self.guardar_pacientes()
            self.actualizar_vistas()
            self.limpiar_campos()

        except DatoPacienteInvalidoError as ve:
            self.reiniciar_evaluacion()
            messagebox.showwarning("Dato Inválido", f"Revisa los campos ingresados.\nDetalle: {ve}")
        except MotorInferenciaError as me:
            self.reiniciar_evaluacion()
            messagebox.showerror("Error del Motor de Inferencia", f"Falló la consulta a Prolog.\nDetalle: {me}")
        except Exception as e:
            self.reiniciar_evaluacion()
            messagebox.showerror("Error", f"Ocurrió un error inesperado:\n{e}")

    def evaluar_paciente(self, p: Paciente) -> dict:
        """Triaje y diagnóstico; deja el resultado en el paciente y devuelve los datos de ¿Por qué?."""
        explicacion_triaje = self.protocolo_triaje.explicar(p)

        diagnosticos = self.motor.diagnostico_presuntivo(p)
        explicaciones = [
            self.motor.explicar_diagnostico(p, d["enfermedad"])
            for d in diagnosticos
        ]
        desconocidos = self.motor.sintomas_desconocidos(p)

        p.triaje = explicacion_triaje.nivel
        p.explicacion_triaje = explicacion_triaje
        p.diagnosticos = [
            {**d, "nombre": formatear_nombre(d["enfermedad"]),
             "nombre_especialidad": formatear_nombre(d["especialidad"])}
            for d in diagnosticos
        ]

        especialidad_auto = self.motor.especialidad_por_triaje(p.triaje.value)

        return {
            "paciente": p,
            "triaje": explicacion_triaje,
            "diagnosticos": diagnosticos,
            "explicaciones": explicaciones,
            "desconocidos": desconocidos,
            "especialidad_auto": especialidad_auto,
        }

    def reiniciar_evaluacion(self):
        """Descarta el último análisis para no derivar ni explicar un paciente previo."""
        self.paciente_actual = None
        self.explicacion_actual = None
        self.var_especialidad.set("")
        self.habilitar_derivacion(False)
        self.establecer_estado_boton(self.btn_por_que, False)
        self.txt_resultados.config(state="normal")
        self._limpiar_widgets_resultado()
        self.txt_resultados.delete(1.0, tk.END)
        self.txt_resultados.config(state="disabled")
        self.mostrar_estado_vacio()

    def mostrar_estado_vacio(self):
        texto = self.txt_resultados
        if self._after_centrar_estado_vacio is not None:
            texto.after_cancel(self._after_centrar_estado_vacio)
            self._after_centrar_estado_vacio = None
        after_idle = getattr(self, "_after_estado_vacio_idle", None)
        if after_idle is not None:
            texto.after_cancel(after_idle)
            self._after_estado_vacio_idle = None

        alto_texto = texto.winfo_height()
        fuente_titulo = tkfont.Font(
            root=self.root, font=estilos.FUENTE_RESULTADO_DIAGNOSTICO
        )
        fuente_descripcion = tkfont.Font(
            root=self.root, font=estilos.FUENTE_RESULTADO
        )
        alto_titulo = fuente_titulo.metrics("linespace")
        alto_linea_descripcion = fuente_descripcion.metrics("linespace")
        descripcion = (
            "Completa los datos del paciente y pulsa "
            "«Evaluar en Prolog & Guardar Paciente»."
        )
        ancho_texto = texto.winfo_width()
        ancho_disponible = max(
            1,
            ancho_texto
            - 2 * int(texto.cget("padx"))
            - 2 * int(texto.cget("bd"))
            - 2 * int(texto.cget("highlightthickness")),
        )
        lineas_descripcion = (
            1 if fuente_descripcion.measure(descripcion) <= ancho_disponible else 2
        )
        alto_descripcion = alto_linea_descripcion * lineas_descripcion
        if alto_texto <= 1:
            alto_imagen = 180
        else:
            alto_imagen = alto_texto - alto_titulo - alto_descripcion - 24
            alto_imagen = max(100, min(240, int(round(alto_imagen / 10) * 10)))

        texto.config(state="normal")
        texto.delete("1.0", tk.END)
        texto.yview_moveto(0)
        texto.tag_configure("vacio_centro", justify="center")
        texto.tag_configure(
            "vacio_titulo", font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
            foreground="#1B2433", spacing3=6,
        )
        texto.tag_configure(
            "vacio_texto", font=estilos.FUENTE_RESULTADO, foreground="#4A5568"
        )
        self._imagen_estado_vacio = imagenes.estado_vacio(alto_imagen)

        if self._imagen_estado_vacio is not None:
            texto.image_create("1.0", image=self._imagen_estado_vacio, align="top")
            texto.insert("1.1", "\n")
            texto.tag_add("vacio_centro", "1.0", "2.0")
            texto.tag_add("vacio_inicio", "1.0", "2.0")
            texto.tag_configure("vacio_inicio", spacing1=0, spacing3=6)
            indice_titulo = "2.0"
            tags_titulo = ("vacio_centro", "vacio_titulo")
            alto_bloque = alto_imagen + 12 + alto_titulo + alto_descripcion
        else:
            indice_titulo = "1.0"
            tags_titulo = (
                "vacio_centro", "vacio_titulo", "vacio_inicio"
            )
            texto.tag_configure("vacio_inicio", spacing1=0)
            alto_bloque = alto_titulo + alto_descripcion + 6

        texto.insert(indice_titulo, "Aún no hay una evaluación\n", tags_titulo)
        texto.insert(
            "end-1c",
            descripcion,
            ("vacio_centro", "vacio_texto"),
        )
        if alto_texto > 1:
            espacio_superior = max(0, (alto_texto - alto_bloque) // 2)
            texto.tag_configure("vacio_inicio", spacing1=espacio_superior)
        texto.config(state="disabled")
        self._alto_estado_vacio = alto_texto

        if alto_texto <= 1:
            self._after_estado_vacio_idle = texto.after_idle(
                self._recalcular_estado_vacio_despues_de_idle
            )

    def _programar_centrado_estado_vacio(self, _evento=None):
        texto = self.txt_resultados
        if not texto.tag_ranges("vacio_centro"):
            self._cancelar_actualizacion_estado_vacio()
            return
        alto_actual = texto.winfo_height()
        alto_anterior = getattr(self, "_alto_estado_vacio", None)
        if (
            alto_actual <= 1
            or alto_anterior is None
            or abs(alto_actual - alto_anterior) <= 10
        ):
            return
        if self._after_centrar_estado_vacio is not None:
            texto.after_cancel(self._after_centrar_estado_vacio)
        self._after_centrar_estado_vacio = texto.after(
            80, self._centrar_estado_vacio
        )

    def _centrar_estado_vacio(self):
        self._after_centrar_estado_vacio = None
        texto = self.txt_resultados
        if not texto.tag_ranges("vacio_centro"):
            self._cancelar_actualizacion_estado_vacio()
            return
        alto_actual = texto.winfo_height()
        alto_anterior = getattr(self, "_alto_estado_vacio", None)
        if (
            alto_actual > 1
            and alto_anterior is not None
            and abs(alto_actual - alto_anterior) > 10
        ):
            self.mostrar_estado_vacio()

    def _recalcular_estado_vacio_despues_de_idle(self):
        self._after_estado_vacio_idle = None
        texto = self.txt_resultados
        if not texto.tag_ranges("vacio_centro"):
            self._cancelar_actualizacion_estado_vacio()
            return
        if texto.winfo_height() > 1:
            self.mostrar_estado_vacio()

    def _cancelar_actualizacion_estado_vacio(self):
        texto = self.txt_resultados
        if self._after_centrar_estado_vacio is not None:
            texto.after_cancel(self._after_centrar_estado_vacio)
            self._after_centrar_estado_vacio = None
        after_idle = getattr(self, "_after_estado_vacio_idle", None)
        if after_idle is not None:
            texto.after_cancel(after_idle)
            self._after_estado_vacio_idle = None

    def _cancelar_centrado_estado_vacio(self, evento):
        if evento.widget is self.txt_resultados:
            self._cancelar_actualizacion_estado_vacio()

    def mostrar_resultado_texto(self, paciente: Paciente, explicacion_triaje: ExplicacionTriaje,
                                diagnosticos: list[dict], desconocidos: list[str],
                                especialidad_automatica: str | None = None):
        """Resumen con franja de triaje, sus motivos y los diagnósticos con su porcentaje."""
        self.txt_resultados.config(state="normal")
        self._limpiar_widgets_resultado()
        self.txt_resultados.delete(1.0, tk.END)

        nivel = explicacion_triaje.nivel
        self.txt_resultados.insert(
            tk.END, f"REPORTE MÉDICO · {paciente.obtener_identificacion()}\n", ("id",))
        self._insertar_franja_triaje(nivel)

        motivos = list(explicacion_triaje.motivos)
        if explicacion_triaje.ajuste_edad:
            motivos.append(explicacion_triaje.ajuste_edad)
        if motivos:
            self.txt_resultados.insert(tk.END, "Motivos: " + "; ".join(motivos), ("motivo",))
        else:
            self.txt_resultados.insert(
                tk.END, "Motivos: constantes vitales dentro de rangos normales", ("motivo",))
        self.txt_resultados.insert(tk.END, "\n")

        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            self.txt_resultados.insert(
                tk.END, "• Fiebre detectada automáticamente según la temperatura registrada.",
                ("nota",))
            self.txt_resultados.insert(tk.END, "\n")

        if desconocidos:
            self.txt_resultados.insert(
                tk.END,
                "• Síntomas no reconocidos: "
                + ", ".join(formatear_nombre(s) for s in desconocidos),
                ("nota",))
            self.txt_resultados.insert(tk.END, "\n")

        if not diagnosticos:
            self.txt_resultados.insert(
                tk.END, "No se hallaron coincidencias específicas de enfermedades en Prolog.\n",
                ("diagnostico",))
        else:
            self.txt_resultados.insert(tk.END, "DIAGNÓSTICOS PRESUNTIVOS", ("seccion",))
            self.txt_resultados.insert(
                tk.END, "  (de mayor a menor probabilidad)\n", ("secundario",))
            ancho_barra = self._ancho_barra_diagnosticos(diagnosticos)
            for d in diagnosticos:
                self._insertar_diagnostico(d, ancho_barra)

        if especialidad_automatica:
            self.txt_resultados.insert(
                tk.END, f"DERIVACIÓN AUTOMÁTICA: {formatear_nombre(especialidad_automatica)}",
                ("derivacion",))
            self.txt_resultados.insert(tk.END, "\n")

        self.txt_resultados.insert(
            tk.END, "Pulsa «¿Por qué?» para ver la justificación completa.", ("nota",))
        self.txt_resultados.config(state="disabled")

    def texto_por_que(self) -> str:
        """Arma la justificación del triaje y de cada diagnóstico del último análisis."""
        datos = self.explicacion_actual
        paciente: Paciente = datos["paciente"]
        exp_triaje: ExplicacionTriaje = datos["triaje"]

        t = f"¿POR QUÉ? — {paciente.obtener_identificacion()}\n"
        t += "=" * 60 + "\n\n"

        t += "1. NIVEL DE TRIAJE\n"
        t += f"   Protocolo: {self.protocolo_triaje.nombre}\n"
        t += ("   Regla: nivel_triaje/7 = nivel_base/6 (criterio_rojo/6, si no "
              "criterio_amarillo/6, si no Verde; con corte) + nivel_ajustado_por_edad/4\n")
        t += f"   Nivel por constantes vitales: {exp_triaje.nivel_base.value}\n"
        if exp_triaje.motivos:
            t += "   Criterios cumplidos:\n"
            for m in exp_triaje.motivos:
                t += f"     • {m}\n"
        else:
            t += "   Criterios cumplidos: ninguno (constantes en rangos normales)\n"
        if exp_triaje.ajuste_edad:
            t += f"   Ajuste por edad: {exp_triaje.ajuste_edad}\n"
            if exp_triaje.nivel_base is exp_triaje.nivel:
                t += f"     ({exp_triaje.nivel.value} ya es el nivel máximo: se mantiene)\n"
            else:
                t += f"     ({exp_triaje.nivel_base.value} → {exp_triaje.nivel.value})\n"
        else:
            t += "   Ajuste por edad: no aplica\n"
        t += f"   Nivel final: {exp_triaje.nivel.value}\n"
        if datos["especialidad_auto"]:
            t += (f"   Derivación automática (especialidad_por_triaje/2): "
                  f"{formatear_nombre(datos['especialidad_auto'])}\n")
        t += "\n"

        t += "2. DIAGNÓSTICOS PRESUNTIVOS\n"
        t += ("   Regla: diagnostico_probable/3 — porcentaje = round(100 × puntos de los "
              "síntomas presentes ÷ puntos totales de la enfermedad).\n")
        t += f"   Solo se muestran los diagnósticos con al menos {self.motor.umbral_diagnostico()} %.\n"
        t += "   Empates: gana la de mayor prevalencia (prevalencia/2) y luego el nombre.\n"

        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            t += "   Nota: 'Fiebre' se agregó por la temperatura registrada (>= 38 °C).\n"
        if datos["desconocidos"]:
            t += ("   Síntomas no reconocidos (no suman puntos): "
                  + ", ".join(formatear_nombre(s) for s in datos["desconocidos"]) + "\n")
        t += "\n"

        if not datos["diagnosticos"]:
            t += "   No hubo diagnósticos que superaran el umbral.\n"

        for i, (d, exp) in enumerate(zip(datos["diagnosticos"], datos["explicaciones"]), start=1):
            prevalencia = TEXTO_PREVALENCIA.get(d["prevalencia"], str(d["prevalencia"]))
            t += (f"   {i}. {formatear_nombre(d['enfermedad'])} — {d['porcentaje']} % "
                  f"(prevalencia: {prevalencia}; derivar a: {formatear_nombre(d['especialidad'])})\n")
            if not exp:
                continue
            if exp["presentes"]:
                coinciden = ", ".join(f"{formatear_nombre(s)} ({p})" for s, p in exp["presentes"])
                t += f"      Coinciden: {coinciden} → {exp['puntos']} puntos\n"
            if exp["ausentes"]:
                faltan = ", ".join(f"{formatear_nombre(s)} ({p})" for s, p in exp["ausentes"])
                t += f"      Faltan:    {faltan} → {exp['total'] - exp['puntos']} puntos\n"
            exacto = 100 * exp["puntos"] / exp["total"]
            t += (f"      Cálculo:   100 × {exp['puntos']} ÷ {exp['total']} = "
                  f"{exacto:.1f} → {exp['porcentaje']} %\n\n")

        return t

    def texto_por_que_clinico(self) -> str:
        """Justificación del último análisis en lenguaje para personal de salud."""
        datos = self.explicacion_actual
        paciente: Paciente = datos["paciente"]
        exp_triaje: ExplicacionTriaje = datos["triaje"]
        umbral = self.motor.umbral_diagnostico()

        t = f"¿POR QUÉ? — {paciente.obtener_identificacion()}\n"
        t += "=" * 60 + "\n\n"

        t += "1. NIVEL DE URGENCIA\n"
        t += f"   Resultado: {exp_triaje.nivel.value}\n"
        signos = paciente.signos
        if signos:
            t += "   Constantes vitales registradas:\n"
            t += f"     • Saturación de oxígeno: {signos.saturacion:g} %\n"
            t += f"     • Presión sistólica: {signos.presion_sistolica:g} mmHg\n"
            t += f"     • Temperatura: {signos.temperatura:g} °C\n"
            t += f"     • Frecuencia cardíaca: {signos.frecuencia_cardiaca:g} lpm\n"
            t += f"     • Frecuencia respiratoria: {signos.frecuencia_respiratoria:g} rpm\n"
        if exp_triaje.motivos:
            t += "   Signos que determinan el nivel:\n"
            for m in exp_triaje.motivos:
                t += f"     • {m}\n"
        else:
            t += ("   Signos que determinan el nivel: ninguno; todas las constantes "
                  "están en rangos normales.\n")
        if exp_triaje.ajuste_edad:
            t += f"   Ajuste por edad: {exp_triaje.ajuste_edad}.\n"
            if exp_triaje.nivel_base is exp_triaje.nivel:
                t += (f"   El nivel ya era el máximo ({exp_triaje.nivel.value}), "
                      "así que se mantiene.\n")
            else:
                t += (f"   Por ese motivo, el nivel pasa de {exp_triaje.nivel_base.value} "
                      f"a {exp_triaje.nivel.value}.\n")
        else:
            t += "   Ajuste por edad: no aplica.\n"
        t += f"   Nivel final: {exp_triaje.nivel.value}.\n"
        if datos["especialidad_auto"]:
            t += ("   Por protocolo, el paciente se deriva automáticamente a "
                  f"{formatear_nombre(datos['especialidad_auto'])}.\n")
        t += "\n"

        t += "2. POSIBLES DIAGNÓSTICOS\n"
        t += ("   Solo se muestran las enfermedades en las que el paciente reúne al menos "
              f"el {umbral} % de los puntos de importancia.\n")
        t += ("   Si dos enfermedades empatan, se muestra primero la más frecuente en la "
              "población.\n")
        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            t += ("   La fiebre se añadió automáticamente por la temperatura registrada "
                  "(≥ 38 °C).\n")
        if datos["desconocidos"]:
            t += ("   Los síntomas no reconocidos no suman puntos: "
                  + ", ".join(formatear_nombre(s) for s in datos["desconocidos"]) + ".\n")
        t += "\n"

        if not datos["diagnosticos"]:
            t += ("   Ninguna enfermedad alcanzó el umbral con los síntomas de este "
                  "paciente.\n")
            return t

        for i, (d, exp) in enumerate(zip(datos["diagnosticos"], datos["explicaciones"]), start=1):
            prevalencia = TEXTO_PREVALENCIA.get(d["prevalencia"], str(d["prevalencia"]))
            t += (f"   {i}. {formatear_nombre(d['enfermedad'])} — {d['porcentaje']} % "
                  f"(frecuencia en la población: {prevalencia}; derivar a: "
                  f"{formatear_nombre(d['especialidad'])})\n")
            if not exp:
                continue
            if exp["presentes"]:
                coinciden = ", ".join(f"{formatear_nombre(s)} ({p})" for s, p in exp["presentes"])
                t += (f"      Síntomas que coinciden: {coinciden} → "
                      f"{exp['puntos']} puntos de importancia.\n")
            if exp["ausentes"]:
                faltan = ", ".join(f"{formatear_nombre(s)} ({p})" for s, p in exp["ausentes"])
                t += (f"      Síntomas que faltan: {faltan} → "
                      f"{exp['total'] - exp['puntos']} puntos de importancia.\n")
            exacto = 100 * exp["puntos"] / exp["total"]
            t += (f"      El paciente cumple {exp['puntos']} de {exp['total']} puntos de "
                  f"importancia: {exp['puntos']} ÷ {exp['total']} = {exacto:.1f} %.\n\n")
        return t

    # --- Piezas de la ventana «¿Por qué?» ---

    def _tarjeta_por_que(self, padre, titulo: str, separacion: int = 10) -> tk.Frame:
        """Tarjeta blanca con título pequeño en mayúsculas; devuelve su interior."""
        marco = tk.Frame(padre, bg=estilos.TARJETA, highlightthickness=1,
                         highlightbackground=estilos.BORDE)
        marco.pack(fill="x", pady=(0, separacion))
        interior = tk.Frame(marco, bg=estilos.TARJETA)
        interior.pack(fill="both", expand=True, padx=14, pady=12)
        tk.Label(interior, text=titulo.upper(), bg=estilos.TARJETA,
                 fg=estilos.TEXTO_SECUNDARIO, font=estilos.FUENTE_VENTANA_SUBTITULO,
                 anchor="w").pack(fill="x", pady=(0, 8))
        # Cuerpo aparte: la tarjeta 1 usa grid y la 2 usa pack
        cuerpo = tk.Frame(interior, bg=estilos.TARJETA)
        cuerpo.pack(fill="both", expand=True)
        return cuerpo

    @staticmethod
    def _insignia_nivel(padre, nivel: NivelTriaje) -> tk.Label:
        """Insignia sólida con el color del nivel de triaje."""
        return tk.Label(padre, text=nivel.value, bg=nivel.color,
                        fg=estilos.FRANJA_TEXTO[nivel],
                        font=estilos.FUENTE_BOTON, padx=12, pady=4)

    @staticmethod
    def _fila_por_que(padre, fila: int, etiqueta: str) -> tk.Frame:
        """Etiqueta a la izquierda y devuelve la celda de la derecha."""
        tk.Label(padre, text=etiqueta, bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO,
                 font=estilos.FUENTE_ETIQUETA, anchor="nw").grid(
                     row=fila, column=0, sticky="nw", padx=(0, 16), pady=3)
        celda = tk.Frame(padre, bg=estilos.TARJETA)
        celda.grid(row=fila, column=1, sticky="ew", pady=3)
        return celda

    @staticmethod
    def _texto_en_celda(celda: tk.Frame, texto: str) -> tk.Label:
        """Texto que se ajusta al ancho disponible de la celda."""
        lbl = tk.Label(celda, text=texto, bg=estilos.TARJETA, fg=estilos.TEXTO,
                       font=estilos.FUENTE_ETIQUETA, anchor="w", justify="left",
                       wraplength=520)
        lbl.pack(fill="x")
        celda.bind("<Configure>",
                   lambda e: lbl.config(wraplength=max(e.width - 4, 200)))
        return lbl

    def _fila_chips(self, padre, fondo: str, etiqueta: str,
                    chips: list[tuple[str, str, str]]) -> ContenedorChips:
        """Etiqueta y chips que se acomodan en filas según el ancho disponible."""
        tk.Label(padre, text=etiqueta, bg=fondo, fg=estilos.TEXTO_SECUNDARIO,
                 font=estilos.FUENTE_ETIQUETA_FUERTE, anchor="w").pack(
                     fill="x", pady=(8, 2))
        contenedor = ContenedorChips(padre, fondo, chips)
        contenedor.pack(fill="x")
        return contenedor

    def _detalle_diagnostico(self, padre, d: dict, exp: dict):
        """Sub-recuerdo con el desglose de un diagnóstico."""
        marco = tk.Frame(padre, bg=estilos.SUAVE, highlightthickness=1,
                         highlightbackground=estilos.BORDE)
        marco.pack(fill="x", pady=(0, 8))
        interior = tk.Frame(marco, bg=estilos.SUAVE)
        interior.pack(fill="both", expand=True, padx=12, pady=10)

        cabecera = tk.Frame(interior, bg=estilos.SUAVE)
        cabecera.pack(fill="x")
        tk.Label(cabecera, text=formatear_nombre(d["enfermedad"]), bg=estilos.SUAVE,
                 fg=estilos.TEXTO, font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
                 anchor="w").pack(side="left")
        self._barra_porcentaje(cabecera, d["porcentaje"], ancho=200,
                               fondo=estilos.SUAVE).pack(side="left", padx=(12, 8))
        tk.Label(cabecera, text=f"{d['porcentaje']} %", bg=estilos.SUAVE,
                 fg=estilos.TEXTO,
                 font=estilos.FUENTE_RESULTADO_DIAGNOSTICO).pack(side="left")

        prevalencia = TEXTO_PREVALENCIA.get(d["prevalencia"], str(d["prevalencia"]))
        tk.Label(interior,
                 text=(f"Frecuencia en la población: {prevalencia} · "
                       f"Derivar a: {formatear_nombre(d['especialidad'])}"),
                 bg=estilos.SUAVE, fg=estilos.TEXTO_SECUNDARIO,
                 font=estilos.FUENTE_AYUDA, anchor="w").pack(fill="x", pady=(4, 0))

        if not exp:
            return
        if exp["presentes"]:
            self._fila_chips(
                interior, estilos.SUAVE, "Síntomas que coinciden",
                [(f"{formatear_nombre(s)} (importancia {p})", estilos.VERDE_TEXTO,
                  estilos.VERDE_FONDO) for s, p in exp["presentes"]])
        if exp["ausentes"]:
            self._fila_chips(
                interior, estilos.SUAVE, "Síntomas que faltan",
                [(f"{formatear_nombre(s)} ({p})", estilos.GRIS_CHIP_TEXTO,
                  estilos.GRIS_CHIP_FONDO) for s, p in exp["ausentes"]])
        exacto = 100 * exp["puntos"] / exp["total"]
        tk.Label(interior,
                 text=(f"Cómo se calcula: el paciente cumple {exp['puntos']} de "
                       f"{exp['total']} puntos de importancia: {exp['puntos']} ÷ "
                       f"{exp['total']} = {exacto:.1f} → {d['porcentaje']} %"),
                 bg=estilos.SUAVE, fg=estilos.TEXTO_SECUNDARIO,
                 font=estilos.FUENTE_AYUDA, anchor="w", justify="left",
                 wraplength=560).pack(fill="x", pady=(8, 0))

    @staticmethod
    def _area_desplazable(padre) -> tuple[tk.Canvas, tk.Frame]:
        """Lienzo con barra vertical; devuelve el lienzo y el marco de contenido."""
        lienzo = tk.Canvas(padre, bg=estilos.FONDO, highlightthickness=0, bd=0)
        scroll = ttk.Scrollbar(padre, orient="vertical", command=lienzo.yview)
        lienzo.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        lienzo.pack(side="left", fill="both", expand=True)

        contenido = tk.Frame(lienzo, bg=estilos.FONDO)
        ventana_id = lienzo.create_window((0, 0), window=contenido, anchor="nw")
        contenido.bind("<Configure>",
                       lambda _e: lienzo.configure(scrollregion=lienzo.bbox("all")))
        lienzo.bind("<Configure>",
                    lambda e: lienzo.itemconfigure(ventana_id, width=e.width))
        return lienzo, contenido

    @staticmethod
    def _conectar_rueda(ventana: tk.Toplevel, lienzo: tk.Canvas):
        """Rueda del mouse sobre el lienzo solo mientras el cursor está en la ventana."""
        def desplazar(evento):
            lienzo.yview_scroll(-1 if evento.delta > 0 else 1, "units")

        def al_entrar(_evento):
            lienzo.bind_all("<MouseWheel>", desplazar)

        def al_salir(evento):
            # Ignora el paso del cursor a un widget hijo (sigue dentro de la ventana)
            dentro = (0 <= evento.x_root - ventana.winfo_rootx() < ventana.winfo_width()
                      and 0 <= evento.y_root - ventana.winfo_rooty() < ventana.winfo_height())
            if not dentro:
                lienzo.unbind_all("<MouseWheel>")

        ventana.bind("<Enter>", al_entrar)
        ventana.bind("<Leave>", al_salir)
        ventana.bind("<Destroy>", lambda _e: lienzo.unbind_all("<MouseWheel>"))

    def construir_por_que_visual(self, ventana: tk.Toplevel):
        """Justificación clínica del último análisis en tarjetas desplazables."""
        datos = self.explicacion_actual
        paciente: Paciente = datos["paciente"]
        exp_triaje: ExplicacionTriaje = datos["triaje"]
        umbral = self.motor.umbral_diagnostico()

        # El pie se reserva primero (side="bottom") para que nunca se corte
        pie = tk.Frame(ventana, bg=estilos.FONDO)
        pie.pack(side="bottom", fill="x")

        estilos.crear_cabecera_ventana(
            ventana, f"¿Por qué? — {paciente.nombre}", f"ID: {paciente.id_persona}"
        )

        contenedor = tk.Frame(ventana, bg=estilos.FONDO)
        contenedor.pack(fill="both", expand=True, padx=14, pady=10)
        lienzo, contenido = self._area_desplazable(contenedor)
        self._conectar_rueda(ventana, lienzo)

        # Tarjeta 1: nivel de urgencia
        tarjeta = self._tarjeta_por_que(contenido, "Nivel de urgencia")
        tarjeta.columnconfigure(1, weight=1)

        fila = 0
        if exp_triaje.ajuste_edad is None:
            # Sin ajuste por edad el resultado ya es el nivel final: una sola insignia
            self._insignia_nivel(self._fila_por_que(tarjeta, fila, "Nivel de urgencia"),
                                 exp_triaje.nivel).pack(anchor="w")
            fila += 1
        else:
            self._insignia_nivel(
                self._fila_por_que(tarjeta, fila, "Nivel por constantes vitales"),
                exp_triaje.nivel_base).pack(anchor="w")
            fila += 1
            self._texto_en_celda(self._fila_por_que(tarjeta, fila, "Ajuste por edad"),
                                 exp_triaje.ajuste_edad)
            fila += 1
            self._insignia_nivel(self._fila_por_que(tarjeta, fila, "Nivel final"),
                                 exp_triaje.nivel).pack(anchor="w")
            fila += 1

        signos = paciente.signos
        if signos:
            constantes = (f"Sat {signos.saturacion:g} % · "
                          f"PA {signos.presion_sistolica:g} mmHg · "
                          f"T {signos.temperatura:g} °C · "
                          f"FC {signos.frecuencia_cardiaca:g} lpm · "
                          f"FR {signos.frecuencia_respiratoria:g} rpm")
        else:
            constantes = "sin constantes registradas"
        self._texto_en_celda(
            self._fila_por_que(tarjeta, fila, "Constantes vitales registradas"), constantes)
        fila += 1

        criterios = ("; ".join(exp_triaje.motivos) if exp_triaje.motivos
                     else "ninguno: todas las constantes están en rangos normales")
        self._texto_en_celda(self._fila_por_que(tarjeta, fila, "Criterios cumplidos"), criterios)
        fila += 1

        if exp_triaje.ajuste_edad is None:
            self._texto_en_celda(self._fila_por_que(tarjeta, fila, "Ajuste por edad"),
                                 "no aplica")
            fila += 1

        # Tarjeta 2: posibles diagnósticos
        tarjeta = self._tarjeta_por_que(contenido, "Posibles diagnósticos")
        tk.Label(tarjeta,
                 text=("Solo se muestran las enfermedades en las que el paciente reúne al menos "
                       f"el {umbral} % de los puntos de importancia. Si dos enfermedades "
                       "empatan, se muestra primero la más frecuente en la población."),
                 bg=estilos.TARJETA, fg=estilos.TEXTO, font=estilos.FUENTE_ETIQUETA,
                 anchor="w", justify="left", wraplength=600).pack(fill="x")

        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            tk.Label(tarjeta,
                     text=("La fiebre se añadió automáticamente por la temperatura "
                           "registrada (≥ 38 °C)."),
                     bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO,
                     font=estilos.FUENTE_AYUDA, anchor="w", justify="left",
                     wraplength=600).pack(fill="x", pady=(6, 0))
        if datos["desconocidos"]:
            tk.Label(tarjeta,
                     text=("Los síntomas no reconocidos no suman puntos: "
                           + ", ".join(formatear_nombre(s) for s in datos["desconocidos"])
                           + "."),
                     bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO,
                     font=estilos.FUENTE_AYUDA, anchor="w", justify="left",
                     wraplength=600).pack(fill="x", pady=(6, 0))

        if not datos["diagnosticos"]:
            tk.Label(tarjeta,
                     text=("Ninguna enfermedad alcanzó el umbral con los síntomas de este "
                           "paciente."),
                     bg=estilos.TARJETA, fg=estilos.TEXTO,
                     font=estilos.FUENTE_ETIQUETA, anchor="w", justify="left",
                     wraplength=600).pack(fill="x", pady=(10, 2))
        else:
            tk.Frame(tarjeta, bg=estilos.TARJETA, height=10).pack(fill="x")
            for d, exp in zip(datos["diagnosticos"], datos["explicaciones"]):
                self._detalle_diagnostico(tarjeta, d, exp)

        # Pie: botones y panel de detalle técnico (oculto hasta pulsar el botón)
        barra = tk.Frame(pie, bg=estilos.FONDO)
        barra.pack(side="bottom", fill="x", padx=14, pady=(0, 12))

        panel = tk.Frame(pie, bg=estilos.TARJETA, highlightthickness=1,
                         highlightbackground=estilos.BORDE)
        caja = tk.Text(panel, height=10, font=estilos.FUENTE_MONO_DATOS, wrap="word",
                       bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO, relief="flat",
                       bd=0, padx=10, pady=8, highlightthickness=0)
        scroll_caja = ttk.Scrollbar(panel, orient="vertical", command=caja.yview)
        caja.configure(yscrollcommand=scroll_caja.set)
        scroll_caja.pack(side="right", fill="y")
        caja.pack(side="left", fill="both", expand=True)
        caja.insert("1.0", self.texto_por_que())
        caja.config(state="disabled")

        def alternar_detalle():
            if panel.winfo_manager():
                panel.pack_forget()
                btn_detalle.config(text="Ver detalle técnico")
            else:
                panel.pack(side="bottom", fill="x", padx=14, pady=(0, 8))
                btn_detalle.config(text="Ocultar detalle técnico")

        btn_detalle = tk.Button(barra, text="Ver detalle técnico",
                                bg=estilos.SECUNDARIO, fg="white",
                                activebackground=estilos.SECUNDARIO_ACTIVO,
                                activeforeground="white", font=estilos.FUENTE_BOTON,
                                relief="flat", bd=0, padx=12, pady=2, cursor="hand2",
                                command=alternar_detalle)
        btn_detalle.pack(side="left")
        tk.Button(barra, text="Cerrar", bg=estilos.NEUTRO, fg="white",
                  activebackground=estilos.NEUTRO_ACTIVO, activeforeground="white",
                  font=estilos.FUENTE_BOTON, relief="flat", bd=0,
                  padx=12, pady=2, cursor="hand2",
                  command=ventana.destroy).pack(side="right")

    def mostrar_por_que(self):
        """Abre una ventana con la justificación clínica del último análisis."""
        if self.explicacion_actual is None:
            messagebox.showwarning("Sin evaluación", "Primero evalúa un paciente en Prolog.")
            return

        ventana = tk.Toplevel(self.root)
        ventana.title("¿Por qué? — Justificación del análisis")
        ventana.geometry("800x600")
        ventana.minsize(640, 420)
        ventana.configure(bg=estilos.FONDO)
        ventana.transient(self.root)

        self.construir_por_que_visual(ventana)
        self.ventana_por_que = ventana

    def limpiar_campos(self):
        self.ent_nombre.delete(0, tk.END)
        self.ent_edad.delete(0, tk.END)
        self.ent_sat.delete(0, tk.END)
        self.ent_presion.delete(0, tk.END)
        self.ent_temp.delete(0, tk.END)
        self.ent_fc.delete(0, tk.END)
        self.ent_fr.delete(0, tk.END)
        self.ent_sintomas.delete(0, tk.END)

    def preseleccionar_especialidades(self, diagnosticos: list[dict]):
        """Marca la especialidad del diagnóstico más probable (ya vienen ordenados)."""
        sugeridas = [d["especialidad"] for d in diagnosticos]
        elegida = next((e for e in sugeridas if e in self.especialidades), "")
        self.var_especialidad.set(elegida)

    def habilitar_derivacion(self, habilitado: bool):
        """Habilita o deshabilita los radios de especialidad y el botón de derivar."""
        self.radios_habilitados = habilitado
        estado = tk.NORMAL if habilitado else tk.DISABLED
        for radio in self.radios_especialidad:
            radio.config(state=estado)
        self.establecer_estado_boton(self.btn_derivar, habilitado)

    def establecer_estado_boton(self, boton: tk.Button, habilitado: bool):
        """Habilita o deshabilita un botón con sus colores."""
        # En Windows tk.Button no siempre respeta fg al cambiar de estado: se fijan los colores
        fondo, fondo_activo = self.colores_boton[boton]
        if habilitado:
            boton.config(state=tk.NORMAL, bg=fondo, fg="white",
                         activebackground=fondo_activo, activeforeground="white",
                         cursor="hand2")
        else:
            boton.config(state=tk.DISABLED, bg="#e0e0e0", disabledforeground="#9e9e9e",
                         cursor="arrow")

    def derivar_paciente(self):
        if self.paciente_actual is None:
            messagebox.showwarning("Sin paciente", "Primero evalúa un paciente en Prolog.")
            return

        especialidad = self.var_especialidad.get()

        if not especialidad:
            messagebox.showwarning(
                "Sin especialidad",
                "Debes seleccionar una especialidad para derivar al paciente."
            )
            return

        self.paciente_actual.derivar([especialidad])
        self.guardar_pacientes()
        self.actualizar_vistas()

        messagebox.showinfo(
            "Derivación registrada",
            f"Paciente {self.paciente_actual.nombre} ({self.paciente_actual.id_persona}) derivado a:\n"
            f" • {formatear_nombre(especialidad)}"
        )

    def build_tab_analitica(self):
        frame_metricas = ttk.Frame(self.tab_analitica, style="Pagina.TFrame")
        frame_metricas.pack(fill="x", padx=10, pady=(8, 4))
        for col in range(4):
            frame_metricas.columnconfigure(col, weight=1, uniform="metrica")

        metricas = [
            ("lbl_total_pacientes", "Pacientes atendidos"),
            ("lbl_promedio_edad", "Edad promedio (años)"),
            ("lbl_total_sintomas", "Síntomas acumulados"),
            ("lbl_fiebre", "Con fiebre ≥ 38 °C"),
        ]
        for col, (atributo, descripcion) in enumerate(metricas):
            tarjeta = tk.Frame(frame_metricas, bg=estilos.TARJETA,
                               highlightbackground=estilos.BORDE, highlightthickness=1)
            tarjeta.grid(row=0, column=col, sticky="nsew",
                         padx=(0 if col == 0 else 6, 0))
            cifra = ttk.Label(tarjeta, text="0", style="Cifra.TLabel", anchor="w")
            cifra.grid(row=0, column=0, sticky="w", padx=14, pady=(8, 2))
            ttk.Label(tarjeta, text=descripcion, style="Tarjeta.TLabel",
                      anchor="w").grid(row=1, column=0, sticky="w", padx=14, pady=(2, 8))
            setattr(self, atributo, cifra)

        frame_acciones = ttk.Frame(self.tab_analitica, style="Pagina.TFrame")
        frame_acciones.pack(fill="x", padx=10, pady=(2, 4))
        acciones = [
            ("Exportar", estilos.PRIMARIO, estilos.PRIMARIO_ACTIVO, self.exportar),
            ("Cargar datos de ejemplo", estilos.SECUNDARIO, estilos.SECUNDARIO_ACTIVO,
             self.cargar_datos_ejemplo),
            ("Eliminar paciente", estilos.PELIGRO, estilos.PELIGRO_ACTIVO,
             self.eliminar_paciente),
        ]
        for texto, fondo, activo, comando in acciones:
            tk.Button(frame_acciones, text=texto, bg=fondo, fg="white",
                      activebackground=activo, activeforeground="white",
                      font=estilos.FUENTE_BOTON, relief="flat", bd=0,
                      padx=12, pady=2, cursor="hand2",
                      command=comando).pack(side="left", padx=(0, 6))
        ttk.Label(frame_acciones, text="Doble clic en una fila: ver su historial",
                  style="Pagina.TLabel", font=estilos.FUENTE_INDICACION,
                  foreground=estilos.TEXTO_SECUNDARIO).pack(side="right")

        frame_busqueda = ttk.Frame(self.tab_analitica, style="Pagina.TFrame")
        frame_busqueda.pack(fill="x", padx=10, pady=(0, 4))

        ttk.Label(frame_busqueda, text="Buscar:",
                  style="Pagina.TLabel").pack(side="left", padx=(0, 6))
        self.var_busqueda = tk.StringVar()
        self.ent_busqueda = ttk.Entry(frame_busqueda, textvariable=self.var_busqueda, width=26)
        self.ent_busqueda.pack(side="left")
        self.ent_busqueda.bind("<Escape>", self.limpiar_busqueda)

        self.var_filtro_triaje = tk.StringVar(value="")
        frame_chips = ttk.Frame(frame_busqueda, style="Pagina.TFrame")
        frame_chips.pack(side="left", padx=(12, 0))
        for texto, valor in [("Todos", ""), ("Roja", NivelTriaje.ROJA.value),
                             ("Amarilla", NivelTriaje.AMARILLA.value),
                             ("Verde", NivelTriaje.VERDE.value)]:
            ttk.Radiobutton(frame_chips, text=texto, value=valor,
                            variable=self.var_filtro_triaje, style="Chip.Toolbutton",
                            command=self.actualizar_pestana_analitica).pack(side="left", padx=(0, 4))

        self.var_busqueda.trace_add("write", lambda *_: self.actualizar_pestana_analitica())
        self.lbl_mostrando = ttk.Label(frame_busqueda, text="", style="Pagina.TLabel",
                                       font=estilos.FUENTE_INDICACION,
                                       foreground=estilos.TEXTO_SECUNDARIO)
        self.lbl_mostrando.pack(side="right")

        frame_tabla = ttk.LabelFrame(self.tab_analitica, text="Historial de pacientes")
        frame_tabla.pack(fill="both", expand=True, padx=10, pady=(2, 8))

        leyenda = ttk.Frame(frame_tabla, style="Tarjeta.TFrame")
        leyenda.pack(side="bottom", fill="x", padx=6, pady=(0, 6))
        ttk.Label(leyenda, text="Color de fila:", style="Ayuda.TLabel").pack(side="left", padx=(0, 6))
        for nivel in NivelTriaje:
            tk.Label(leyenda, text=f" {nivel.value} ", bg=nivel.color_fondo, fg=estilos.TEXTO,
                     font=estilos.FUENTE_INDICACION, padx=6, pady=1).pack(side="left", padx=(0, 4))

        # columna visible -> (columna del DataFrame, ancho)
        self.columnas_tabla = {
            "ID": ("ID", 55),
            "Fecha": ("Fecha", 110),
            "Nombre": ("Nombre", 110),
            "Edad": ("Edad", 45),
            "Sat. O2": ("Sat. O2 (%)", 60),
            "Presión": ("P. Sistólica", 70),
            "Temp (°C)": ("Temp (°C)", 80),
            "FC": ("FC (lpm)", 45),
            "FR": ("FR (rpm)", 45),
            "Triaje": ("Triaje", 120),
            "Síntomas": ("Síntomas", 160),
        }
        columnas = tuple(self.columnas_tabla)
        self.tabla_df = ttk.Treeview(frame_tabla, columns=columnas, show="headings")

        for col, (_, ancho) in self.columnas_tabla.items():
            self.tabla_df.heading(col, text=col)
            self.tabla_df.column(col, width=ancho, minwidth=40, anchor="center",
                                 stretch=(col == "Síntomas"))

        for nivel in NivelTriaje:
            self.tabla_df.tag_configure(nivel.value, background=nivel.color_fondo)

        scrollbar_y = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tabla_df.yview)
        scrollbar_x = ttk.Scrollbar(frame_tabla, orient="horizontal", command=self.tabla_df.xview)
        self.tabla_df.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)

        scrollbar_x.pack(side="bottom", fill="x")
        self.tabla_df.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_y.pack(side="right", fill="y")
        self.tabla_df.bind("<Double-1>", self.mostrar_historial_seleccionado)

    def actualizar_pestana_analitica(self):
        """Recalcula las métricas (sobre todo el historial) y reaplica los filtros de la tabla."""
        total_p = len(self.lista_pacientes)
        prom_edad = AnalizadorSalud.calcular_promedio_edad(self.lista_pacientes)
        tot_sintomas = AnalizadorSalud.contar_total_sintomas(self.lista_pacientes)
        pacientes_fiebre = AnalizadorSalud.obtener_pacientes_fiebre(self.lista_pacientes)

        self.lbl_total_pacientes.config(text=f"{total_p}")
        self.lbl_promedio_edad.config(text=f"{prom_edad:.1f}")
        self.lbl_total_sintomas.config(text=f"{tot_sintomas}")
        self.lbl_fiebre.config(text=f"{len(pacientes_fiebre)}")

        consulta = self._normalizar(self.var_busqueda.get().strip())
        filtro = self.var_filtro_triaje.get()
        df = AnalizadorSalud.generar_dataframe_pacientes(self.lista_pacientes)

        for item in self.tabla_df.get_children():
            self.tabla_df.delete(item)

        mostrados = 0
        for _, fila in df.iterrows():
            if filtro and fila["Triaje"] != filtro:
                continue
            sintomas = self.sintomas_para_mostrar(fila["Síntomas"])
            if consulta and consulta not in self._normalizar(
                    f"{fila['ID']} {fila['Nombre']} {fila['Triaje']} {sintomas}"):
                continue
            valores = {col_df: fila[col_df] for col_df, _ in self.columnas_tabla.values()}
            valores["Síntomas"] = sintomas
            self.tabla_df.insert(
                "", tk.END,
                iid=fila["ID"],
                values=tuple(valores.values()),
                tags=(fila["Triaje"],),
            )
            mostrados += 1
        self.lbl_mostrando.config(text=f"Mostrando {mostrados} de {total_p}")

    @staticmethod
    def _normalizar(texto: str) -> str:
        """Minúsculas y sin tildes, para comparar la búsqueda con lo mostrado."""
        tabla = str.maketrans("áéíóúüàèìòùâêîôûäëïöñç", "aeiouuaeiouaeiouaeionc")
        return str(texto).lower().translate(tabla)

    def limpiar_busqueda(self, _evento=None):
        """Vacía la búsqueda y el filtro de triaje (tecla Escape)."""
        self.var_busqueda.set("")
        self.var_filtro_triaje.set("")
        self.actualizar_pestana_analitica()
        return "break"

    def paciente_seleccionado(self) -> Paciente | None:
        seleccion = self.tabla_df.selection()
        if not seleccion:
            return None
        return next((p for p in self.lista_pacientes if p.id_persona == seleccion[0]), None)

    def exportar(self):
        """Exporta el historial a Excel (predeterminado) o a CSV según la extensión elegida."""
        if not self.lista_pacientes:
            messagebox.showwarning("Exportar", "No hay pacientes para exportar.")
            return
        ruta = filedialog.asksaveasfilename(
            title="Exportar pacientes",
            defaultextension=".xlsx",
            filetypes=[("Excel (*.xlsx)", "*.xlsx"), ("CSV (*.csv)", "*.csv")],
            initialfile=f"pacientes_{datetime.now():%Y-%m-%d}",
        )
        if not ruta:
            return
        es_csv = os.path.splitext(ruta)[1].lower() == ".csv"
        if not es_csv and os.path.splitext(ruta)[1].lower() != ".xlsx":
            ruta += ".xlsx"
        exportador = AnalizadorSalud.exportar_csv if es_csv else AnalizadorSalud.exportar_excel
        try:
            filas = exportador(self.lista_pacientes, ruta, formatear_nombre)
        except ImportError:
            messagebox.showerror("Exportar", "Para exportar a Excel falta el paquete openpyxl.\n"
                                             "Instálalo con: pip install -r requirements.txt")
            return
        except PermissionError:
            messagebox.showerror("Exportar", f"No se pudo escribir el archivo:\n{ruta}\n\n"
                                             "¿Está abierto en Excel? Ciérralo e inténtalo de nuevo.")
            return
        except OSError as e:
            messagebox.showerror("Exportar", f"No se pudo escribir el archivo.\nDetalle: {e}")
            return
        messagebox.showinfo("Exportar", f"Se exportaron {filas} pacientes a:\n{ruta}")

    def eliminar_paciente(self):
        """Elimina el paciente seleccionado, con confirmación."""
        p = self.paciente_seleccionado()
        if p is None:
            messagebox.showwarning("Eliminar paciente", "Selecciona un paciente en la tabla.")
            return
        if not messagebox.askyesno(
                "Eliminar paciente",
                f"¿Eliminar a {p.obtener_identificacion()} del historial?\n"
                "Esta acción no se puede deshacer."):
            return
        self.lista_pacientes.remove(p)
        if self.paciente_actual is p:
            self.reiniciar_evaluacion()
        self.guardar_pacientes()
        self.actualizar_vistas()

    def cargar_datos_ejemplo(self):
        """Agrega los pacientes de ejemplo, una sola vez, evaluados con el motor real."""
        ya_cargados = sum(p.es_ejemplo for p in self.lista_pacientes)
        if ya_cargados:
            messagebox.showinfo(
                "Datos de ejemplo",
                f"Los datos de ejemplo ya están cargados ({ya_cargados} pacientes).\n"
                "Elimínalos si quieres volver a generarlos.")
            return
        if not messagebox.askyesno(
                "Datos de ejemplo",
                "Se agregarán 20 pacientes de ejemplo, evaluados con el motor Prolog actual, "
                "y se guardarán en el historial. ¿Continuar?"):
            return
        try:
            nuevos = crear_pacientes_ejemplo(self.evaluar_paciente, self.contador_pacientes)
        except (MotorInferenciaError, DatoPacienteInvalidoError) as e:
            messagebox.showerror("Datos de ejemplo", f"No se pudieron generar los pacientes.\nDetalle: {e}")
            return
        self.lista_pacientes.extend(nuevos)
        self.contador_pacientes += len(nuevos)
        self.guardar_pacientes()
        self.actualizar_vistas()
        messagebox.showinfo("Datos de ejemplo", f"Se agregaron {len(nuevos)} pacientes de ejemplo.")

    def texto_historial(self, p: Paciente) -> str:
        """Registro guardado de un paciente, tal como se determinó al evaluarlo."""
        t = f"{p.obtener_identificacion()} — {p.edad} años"
        t += " (ejemplo)\n" if p.es_ejemplo else "\n"
        t += f"Registrado: {p.fecha_registro:%d/%m/%Y %H:%M}\n" + "=" * 56 + "\n"
        sv = p.signos
        if sv:
            t += (f"Signos: Sat {sv.saturacion:g} % · PA {sv.presion_sistolica:g} mmHg · "
                  f"T {sv.temperatura:g} °C · FC {sv.frecuencia_cardiaca:g} lpm · "
                  f"FR {sv.frecuencia_respiratoria:g} rpm\n")
        sintomas = ", ".join(formatear_nombre(s) for s in p.sintomas) or "ninguno"
        t += f"Síntomas: {sintomas}\n\n"

        t += f"TRIAJE: {p.triaje.value if p.triaje else 'sin triaje'}\n"
        exp = p.explicacion_triaje
        if exp:
            for m in exp.motivos or ["constantes vitales dentro de rangos normales"]:
                t += f"  • {m}\n"
            if exp.ajuste_edad:
                t += f"  • {exp.ajuste_edad}\n"
        t += "\nDIAGNÓSTICOS (tal como se mostraron):\n"
        if not p.diagnosticos:
            t += "  Sin diagnósticos sobre el umbral\n"
        for d in p.diagnosticos:
            nombre = d.get("nombre") or formatear_nombre(d["enfermedad"])
            especialidad = d.get("nombre_especialidad") or formatear_nombre(d.get("especialidad", ""))
            t += f"  • {nombre} — {d['porcentaje']} % (derivar a: {especialidad})\n"
        derivacion = ", ".join(formatear_nombre(e) for e in p.derivaciones) or "sin derivar"
        t += f"\nDERIVACIÓN: {derivacion}\n"
        return t

    def construir_historial_visual(self, ventana: tk.Toplevel, p: Paciente):
        """Registro guardado del paciente en tarjetas desplazables."""
        # El pie se reserva primero (side="bottom") para que nunca se corte
        pie = tk.Frame(ventana, bg=estilos.FONDO)
        pie.pack(side="bottom", fill="x")
        tk.Button(pie, text="Cerrar", bg=estilos.NEUTRO, fg="white",
                  activebackground=estilos.NEUTRO_ACTIVO, activeforeground="white",
                  font=estilos.FUENTE_BOTON, relief="flat", bd=0,
                  padx=12, pady=2, cursor="hand2",
                  command=ventana.destroy).pack(side="right", padx=14, pady=10)

        estilos.crear_cabecera_ventana(
            ventana, p.nombre, f"ID: {p.id_persona}",
            f"{p.edad} años · Registrado: {p.fecha_registro:%d/%m/%Y %H:%M}",
            "Ejemplo" if p.es_ejemplo else None)

        contenedor = tk.Frame(ventana, bg=estilos.FONDO)
        contenedor.pack(fill="both", expand=True, padx=14, pady=12)
        lienzo, contenido = self._area_desplazable(contenedor)
        self._conectar_rueda(ventana, lienzo)

        # Signos vitales: cinco mosaicos que se reparten el ancho por igual
        tarjeta = self._tarjeta_por_que(contenido, "Signos vitales", separacion=12)
        sv = p.signos
        if sv is None:
            tk.Label(tarjeta, text="Sin signos registrados", bg=estilos.TARJETA,
                     fg=estilos.TEXTO, font=estilos.FUENTE_ETIQUETA,
                     anchor="w").pack(fill="x")
        else:
            mosaicos = (
                ("Saturación de O2", f"{sv.saturacion:g}", "%"),
                ("Presión sistólica", f"{sv.presion_sistolica:g}", "mmHg"),
                ("Temperatura", f"{sv.temperatura:g}", "°C"),
                ("Frec. cardíaca", f"{sv.frecuencia_cardiaca:g}", "lpm"),
                ("Frec. respiratoria", f"{sv.frecuencia_respiratoria:g}", "rpm"),
            )
            for columna, (nombre, valor, unidad) in enumerate(mosaicos):
                tarjeta.columnconfigure(columna, weight=1, uniform="signo")
                celda = tk.Frame(tarjeta, bg=estilos.SUAVE, highlightthickness=1,
                                 highlightbackground=estilos.BORDE)
                celda.grid(row=0, column=columna, sticky="nsew",
                           padx=(0 if columna == 0 else 6, 0))
                tk.Label(celda, text=valor, bg=estilos.SUAVE, fg=estilos.TEXTO,
                         font=estilos.FUENTE_VENTANA_CIFRA, anchor="w").pack(
                             fill="x", padx=6, pady=(6, 0))
                tk.Label(celda, text=f"{nombre} ({unidad})",
                         bg=estilos.SUAVE, fg=estilos.TEXTO_SECUNDARIO,
                         font=estilos.FUENTE_AYUDA, anchor="w", justify="left",
                         wraplength=100).pack(fill="x", padx=6, pady=(0, 6))

        # Síntomas
        tarjeta = self._tarjeta_por_que(contenido, "Síntomas", separacion=12)
        if p.sintomas:
            ContenedorChips(
                tarjeta, estilos.TARJETA,
                [(formatear_nombre(s), estilos.GRIS_CHIP_TEXTO, estilos.GRIS_CHIP_FONDO)
                 for s in p.sintomas]).pack(fill="x")
        else:
            tk.Label(tarjeta, text="Ninguno", bg=estilos.TARJETA, fg=estilos.TEXTO,
                     font=estilos.FUENTE_ETIQUETA, anchor="w").pack(fill="x")

        # Triaje
        tarjeta = self._tarjeta_por_que(contenido, "Triaje", separacion=12)
        if p.triaje is None:
            tk.Label(tarjeta, text="Sin triaje", bg=estilos.TARJETA,
                     fg=estilos.TEXTO, font=estilos.FUENTE_ETIQUETA,
                     anchor="w").pack(fill="x")
        else:
            self._insignia_nivel(tarjeta, p.triaje).pack(anchor="w")
            criterios = []
            exp = p.explicacion_triaje
            if exp:
                criterios = list(exp.motivos) or [
                    "Constantes vitales dentro de rangos normales"]
                if exp.ajuste_edad:
                    criterios.append(exp.ajuste_edad)
            for criterio in criterios:
                tk.Label(tarjeta, text=f"• {criterio}", bg=estilos.TARJETA,
                         fg=estilos.TEXTO, font=estilos.FUENTE_ETIQUETA,
                         anchor="w", justify="left", wraplength=600).pack(
                             fill="x", pady=(6, 0))

        # Diagnósticos
        tarjeta = self._tarjeta_por_que(contenido, "Diagnósticos", separacion=12)
        if not p.diagnosticos:
            tk.Label(tarjeta, text="Sin diagnósticos sobre el umbral",
                     bg=estilos.TARJETA, fg=estilos.TEXTO,
                     font=estilos.FUENTE_ETIQUETA, anchor="w").pack(fill="x")
        else:
            for d in p.diagnosticos:
                nombre = d.get("nombre") or formatear_nombre(d["enfermedad"])
                especialidad = (d.get("nombre_especialidad")
                                or formatear_nombre(d.get("especialidad", "")))
                grupo = tk.Frame(tarjeta, bg=estilos.TARJETA)
                grupo.pack(fill="x", pady=(0, 10))
                tk.Label(grupo, text=nombre, bg=estilos.TARJETA, fg=estilos.TEXTO,
                         font=estilos.FUENTE_RESULTADO_DIAGNOSTICO,
                         anchor="w").pack(fill="x")
                linea = tk.Frame(grupo, bg=estilos.TARJETA)
                linea.pack(fill="x", pady=(2, 0))
                self._barra_porcentaje(linea, d["porcentaje"], ancho=160).pack(
                    side="left")
                tk.Label(linea, text=f"{d['porcentaje']} %", bg=estilos.TARJETA,
                         fg=estilos.TEXTO,
                         font=estilos.FUENTE_RESULTADO_DIAGNOSTICO).pack(
                             side="left", padx=(8, 0))
                tk.Label(grupo, text=f"Derivar a: {especialidad}",
                         bg=estilos.TARJETA, fg=estilos.TEXTO_SECUNDARIO,
                         font=estilos.FUENTE_AYUDA, anchor="w").pack(
                             fill="x", pady=(2, 0))

        # Derivación
        tarjeta = self._tarjeta_por_que(contenido, "Derivación", separacion=12)
        if p.derivaciones:
            ContenedorChips(
                tarjeta, estilos.TARJETA,
                [(formatear_nombre(e), estilos.PRIMARIO, estilos.AZUL_CHIP_FONDO)
                 for e in p.derivaciones]).pack(fill="x")
        else:
            tk.Label(tarjeta, text="Sin derivar", bg=estilos.TARJETA,
                     fg=estilos.TEXTO, font=estilos.FUENTE_ETIQUETA,
                     anchor="w").pack(fill="x")

    def mostrar_historial_seleccionado(self, _evento=None):
        p = self.paciente_seleccionado()
        if p is None:
            return
        ventana = tk.Toplevel(self.root)
        ventana.title(f"Historial — {p.id_persona}")
        ventana.geometry("720x600")
        ventana.minsize(560, 420)
        ventana.configure(bg=estilos.FONDO)
        ventana.transient(self.root)

        self.construir_historial_visual(ventana, p)

    @staticmethod
    def sintomas_para_mostrar(celda: str) -> str:
        """Síntomas de la celda con su nombre visible ("dolor_cabeza" -> "Dolor de cabeza")."""
        if celda == "Ninguno":
            return celda
        return ", ".join(formatear_nombre(s) for s in celda.split(", "))

    def build_tab_especialidades(self):
        barra = ttk.Frame(self.tab_especialidades, style="Pagina.TFrame")
        barra.pack(fill="x", padx=10, pady=(8, 0))

        tk.Button(barra, text="Expandir todo", bg=estilos.SECUNDARIO, fg="white",
                  activebackground=estilos.SECUNDARIO_ACTIVO, activeforeground="white",
                  font=estilos.FUENTE_BOTON, relief="flat", bd=0,
                  padx=12, pady=2, cursor="hand2",
                  command=lambda: self.abrir_nodos(True)).pack(side="left", padx=(0, 6))
        tk.Button(barra, text="Contraer todo", bg=estilos.NEUTRO, fg="white",
                  activebackground=estilos.NEUTRO_ACTIVO, activeforeground="white",
                  font=estilos.FUENTE_BOTON, relief="flat", bd=0,
                  padx=12, pady=2, cursor="hand2",
                  command=lambda: self.abrir_nodos(False)).pack(side="left")
        self.lbl_resumen_especialidades = ttk.Label(barra, text="", style="Pagina.TLabel",
                                                    font=estilos.FUENTE_INDICACION,
                                                    foreground=estilos.TEXTO_SECUNDARIO)
        self.lbl_resumen_especialidades.pack(side="right")

        frame_arbol = ttk.LabelFrame(self.tab_especialidades, text="Especialidades y pacientes derivados")
        frame_arbol.pack(fill="both", expand=True, padx=10, pady=(6, 8))

        columnas = ("ID", "Edad", "Triaje")
        self.arbol_especialidades = ttk.Treeview(frame_arbol, columns=columnas, show="tree headings")

        self.arbol_especialidades.heading("#0", text="Especialidad / Paciente")
        self.arbol_especialidades.column("#0", width=260, anchor="w")
        for col in columnas:
            self.arbol_especialidades.heading(col, text=col)
            self.arbol_especialidades.column(col, width=110, anchor="center")

        for nivel in NivelTriaje:
            self.arbol_especialidades.tag_configure(nivel.value, background=nivel.color_fondo)
        self.arbol_especialidades.tag_configure("vacia", foreground=estilos.TEXTO_DESACTIVADO)

        scrollbar_y = ttk.Scrollbar(frame_arbol, orient="vertical", command=self.arbol_especialidades.yview)
        self.arbol_especialidades.configure(yscrollcommand=scrollbar_y.set)

        self.arbol_especialidades.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_y.pack(side="right", fill="y")

    def abrir_nodos(self, abierto: bool):
        """Abre o cierra todos los nodos de especialidades."""
        for item in self.arbol_especialidades.get_children(""):
            self.arbol_especialidades.item(item, open=abierto)

    @staticmethod
    def nombre_especialidad(esp: str, nombres_guardados: dict[str, str]) -> str:
        """Nombre visible actual; si la base ya no lo declara, el guardado en el historial."""
        if esp in _NOMBRES_VISIBLES:
            return _NOMBRES_VISIBLES[esp]
        return nombres_guardados.get(esp) or formatear_nombre(esp)

    def nombres_especialidad_guardados(self) -> dict[str, str]:
        """Nombre con que se mostró cada especialidad en el historial."""
        return {d["especialidad"]: d["nombre_especialidad"]
                for p in self.lista_pacientes for d in p.diagnosticos
                if d.get("especialidad") and d.get("nombre_especialidad")}

    def actualizar_pestana_especialidades(self):
        """Reconstruye el árbol de especialidades y pacientes derivados."""
        for item in self.arbol_especialidades.get_children():
            self.arbol_especialidades.delete(item)

        # Incluye derivaciones a especialidades que ya no están en la base (reglas borradas)
        en_historial = {e for p in self.lista_pacientes for e in p.derivaciones}
        nombres_guardados = self.nombres_especialidad_guardados()
        especialidades_mostradas = self.especialidades + sorted(
            en_historial - set(self.especialidades))
        for esp in especialidades_mostradas:
            derivados = list(filter(lambda p: esp in p.derivaciones, self.lista_pacientes))
            etiqueta = "paciente" if len(derivados) == 1 else "pacientes"

            nodo_padre = self.arbol_especialidades.insert(
                "", tk.END,
                text=f"{self.nombre_especialidad(esp, nombres_guardados)} ({len(derivados)} {etiqueta})",
                open=bool(derivados),
                tags=() if derivados else ("vacia",),
            )
            for p in derivados:
                self.arbol_especialidades.insert(
                    nodo_padre, tk.END,
                    text=p.nombre,
                    values=(p.id_persona, p.edad, p.triaje.value if p.triaje else "Sin triaje"),
                    tags=(p.triaje.value,) if p.triaje else (),
                )

        derivados_unicos = sum(1 for p in self.lista_pacientes if p.derivaciones)
        self.lbl_resumen_especialidades.config(
            text=f"{len(especialidades_mostradas)} especialidades · "
                 f"{derivados_unicos} pacientes derivados")

if __name__ == "__main__":
    root = tk.Tk()
    app = MediLogicGUI(root)
    if app.inicializado:  # si Prolog no cargó, la ventana ya se destruyó
        root.mainloop()
