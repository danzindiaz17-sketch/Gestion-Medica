"""
Interfaz Gráfica Avanzada para Sistema de Clasificación y Diagnostico Digital usando Tkinter y Pandas.
Incluye Pestaña de Clasificación e Inferencia + Pestaña de Analítica y Estadísticas.
"""

import tkinter as tk
from tkinter import ttk, messagebox

from pacientes import Paciente
from puente_prolog import MotorDiagnostico
from triaje import NivelTriaje, ProtocoloTriaje, TriajeProlog
from excepciones import DatoPacienteInvalidoError, MotorInferenciaError, NombreInvalidoError


def formatear_nombre(texto: str) -> str:
    """
    Convierte un átomo de Prolog en texto legible SOLO para mostrarlo en pantalla.
    Ej.: "medicina_general" -> "Medicina general", "hipertension_crisis" -> "Hipertension crisis".
    Los valores internos se mantienen con guion bajo.
    """
    return texto.replace("_", " ").strip().capitalize()
from analitica import AnalizadorSalud

class MediLogicGUI:
    def __init__(self, root, protocolo_triaje: ProtocoloTriaje | None = None):
        self.root = root
        self.root.title("Sistema de Diagnóstico y Analítica")
        self.root.geometry("750x770")

        # Historial en memoria de pacientes registrados en la sesión
        self.lista_pacientes: list[Paciente] = []
        self.contador_pacientes = 1
        # Paciente evaluado en el último análisis (destino de la derivación)
        self.paciente_actual: Paciente | None = None
        # Indica si la ventana quedó lista para ejecutar mainloop()
        self.inicializado = False

        # Cargar el motor de Prolog
        try:
            self.motor = MotorDiagnostico("motor_diagnostico.pl")
        except Exception as e:
            messagebox.showerror("Error de Inicialización",
                                 f"No se pudo conectar con SWI-Prolog.\nVerifique que SWI-Prolog y 'pyswip' estén instalados.\nDetalle: {e}")
            self.root.destroy()
            return

        # Inyección de dependencias: el protocolo de triaje se recibe por constructor
        # (por defecto, las reglas de Prolog)
        self.protocolo_triaje = protocolo_triaje or TriajeProlog(self.motor)

        self.crear_interfaz()
        self.inicializado = True

    def crear_interfaz(self):
        # Título Superior
        lbl_titulo = tk.Label(self.root, text="🏥Sistema de Gestión Médica", font=("Arial", 16, "bold"), bg="#0052cc", fg="white", pady=10)
        lbl_titulo.pack(fill="x")

        # Contenedor de Pestañas (Notebook)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Especialidades disponibles según la base de conocimiento Prolog
        self.especialidades = self.motor.listar_especialidades()

        # Crear las 3 pestañas
        self.tab_diagnostico = ttk.Frame(self.notebook)
        self.tab_analitica = ttk.Frame(self.notebook)
        self.tab_especialidades = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_diagnostico, text=" 🩺 Diagnóstico y Clasificación ")
        self.notebook.add(self.tab_analitica, text=" 📊 Analítica y Estadísticas ")
        self.notebook.add(self.tab_especialidades, text=" 🏥 Especialidades ")

        # Construir contenido de cada pestaña
        self.build_tab_diagnostico()
        self.build_tab_analitica()
        self.build_tab_especialidades()

    # ==========================================
    # PESTAÑA 1: DIAGNÓSTICO Y TRIAJE
    # ==========================================
    def build_tab_diagnostico(self):
        # Frame Datos Personales
        frame_datos = ttk.LabelFrame(self.tab_diagnostico, text="Datos del Paciente")
        frame_datos.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_datos, text="Nombre:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.ent_nombre = ttk.Entry(frame_datos, width=25)
        self.ent_nombre.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_datos, text="Edad:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.ent_edad = ttk.Entry(frame_datos, width=10)
        self.ent_edad.grid(row=0, column=3, padx=5, pady=5)

        # Frame Constantes Vitales
        frame_vitales = ttk.LabelFrame(self.tab_diagnostico, text="Constantes Vitales")
        frame_vitales.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_vitales, text="Sat. O2 (%):").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.ent_sat = ttk.Entry(frame_vitales, width=10)
        self.ent_sat.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(frame_vitales, text="Presión Sistólica:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.ent_presion = ttk.Entry(frame_vitales, width=10)
        self.ent_presion.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(frame_vitales, text="Temperatura (°C):").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.ent_temp = ttk.Entry(frame_vitales, width=10)
        self.ent_temp.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(frame_vitales, text="Frec. Cardíaca (lpm):").grid(row=1, column=2, padx=5, pady=5, sticky="e")
        self.ent_fc = ttk.Entry(frame_vitales, width=10)
        self.ent_fc.grid(row=1, column=3, padx=5, pady=5)

        ttk.Label(frame_vitales, text="Frec. Respiratoria (rpm):").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.ent_fr = ttk.Entry(frame_vitales, width=10)
        self.ent_fr.grid(row=2, column=1, padx=5, pady=5)

        # Frame Síntomas
        frame_sintomas = ttk.LabelFrame(self.tab_diagnostico, text="Síntomas (separados por coma)")
        frame_sintomas.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_sintomas, text="Ejemplo: tos, dolor de cabeza, mareo (la fiebre se detecta sola con la temperatura)").pack(anchor="w", padx=5)
        self.ent_sintomas = ttk.Entry(frame_sintomas, width=70)
        self.ent_sintomas.pack(padx=5, pady=5)

        # Botón
        btn_analizar = tk.Button(self.tab_diagnostico, text="🧠 Evaluar en Prolog & Guardar Paciente", 
                                 bg="#0052cc", fg="white", font=("Arial", 11, "bold"), 
                                 command=self.procesar_paciente)
        btn_analizar.pack(pady=10)

        # Frame Derivación a Especialidades
        self.frame_derivacion = ttk.LabelFrame(self.tab_diagnostico, text="Derivar paciente a especialidad")
        self.frame_derivacion.pack(fill="x", padx=10, pady=5)

        # Una sola opción de derivación: botones de radio con una variable compartida
        self.var_especialidad = tk.StringVar(value="")
        # Se guardan para poder habilitarlos o deshabilitarlos (derivación automática)
        self.radios_especialidad: list[ttk.Radiobutton] = []
        for i, esp in enumerate(self.especialidades):
            radio = ttk.Radiobutton(
                self.frame_derivacion,
                text=formatear_nombre(esp),
                value=esp,
                variable=self.var_especialidad
            )
            radio.grid(row=i // 3, column=i % 3, padx=10, pady=2, sticky="w")
            self.radios_especialidad.append(radio)

        # El botón permanece deshabilitado hasta que se evalúe un paciente
        self.btn_derivar = tk.Button(
            self.frame_derivacion, text="➡️ Derivar paciente",
            bg="#0052cc", fg="white", font=("Arial", 10, "bold"),
            state=tk.DISABLED, command=self.derivar_paciente
        )
        self.btn_derivar.grid(row=(len(self.especialidades) // 3) + 1, column=0, columnspan=3, pady=8)

        # Frame Resultados
        frame_res = ttk.LabelFrame(self.tab_diagnostico, text="Resultados de Inferencia (Prolog)")
        frame_res.pack(fill="both", expand=True, padx=10, pady=5)

        self.txt_resultados = tk.Text(frame_res, height=8, state="disabled", font=("Consolas", 10))
        scrollbar_res = ttk.Scrollbar(frame_res, orient="vertical", command=self.txt_resultados.yview)
        self.txt_resultados.configure(yscrollcommand=scrollbar_res.set)
        self.txt_resultados.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_res.pack(side="right", fill="y")

    @staticmethod
    def leer_numero(entrada: ttk.Entry, tipo: type, mensaje_error: str):
        """Convierte el texto de un campo a int/float con un mensaje de error en español."""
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

            # Crear Paciente (POO)
            id_pac = f"P-{self.contador_pacientes:03d}"
            p = Paciente(id_persona=id_pac, nombre=nombre, edad=edad, seguro="General")
            p.registrar_signos(
                saturacion_oxigeno=sat,
                presion_sistolica=presion,
                temperatura=temp,
                frecuencia_cardiaca=fc,
                frecuencia_respiratoria=fr,
            )

            # agregar_sintoma normaliza y descarta vacíos y repetidos
            for s in sintomas_raw:
                p.agregar_sintoma(s)

            # Triaje con el protocolo inyectado (Strategy) y diagnóstico con Prolog
            triaje = self.protocolo_triaje.clasificar(p)
            diagnosticos = self.motor.diagnostico_presuntivo(p)

            # Justificación de cada diagnóstico ("¿Por qué?")
            explicaciones = [
                self.motor.explicar_diagnostico(p, d["enfermedad"])
                for d in diagnosticos
            ]

            # Guardar el NivelTriaje calculado en el paciente
            p.triaje = triaje

            # Derivación automática: la decide Prolog según el nivel de triaje
            especialidad_auto = self.motor.especialidad_por_triaje(triaje.value)

            # Mostrar resultado en texto
            self.mostrar_resultado_texto(p, triaje, diagnosticos, explicaciones, especialidad_auto)

            # Almacenar paciente en la lista global para la analítica
            self.lista_pacientes.append(p)
            self.contador_pacientes += 1

            # Preparar la derivación del paciente recién evaluado
            self.paciente_actual = p
            if especialidad_auto:
                # El nivel de triaje ya impone la especialidad: se deriva solo
                p.derivar([especialidad_auto])
                self.var_especialidad.set(especialidad_auto)
                self.habilitar_derivacion(False)
            else:
                self.habilitar_derivacion(True)
                self.preseleccionar_especialidades(diagnosticos)

            # Actualizar automáticamente las pestañas dependientes
            self.actualizar_pestana_analitica()
            self.actualizar_pestana_especialidades()

            # Limpiar entradas de texto
            self.limpiar_campos()

        except DatoPacienteInvalidoError as ve:
            messagebox.showwarning("Dato Inválido", f"Revisa los campos ingresados.\nDetalle: {ve}")
        except MotorInferenciaError as me:
            messagebox.showerror("Error del Motor de Inferencia", f"Falló la consulta a Prolog.\nDetalle: {me}")
        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error inesperado:\n{e}")

    def mostrar_resultado_texto(self, paciente: Paciente, triaje: NivelTriaje,
                                diagnosticos: list[dict], explicaciones: list[dict],
                                especialidad_automatica: str | None = None):
        self.txt_resultados.config(state="normal")
        self.txt_resultados.delete(1.0, tk.END)

        res = f"--- REPORTE MÉDICO: {paciente.obtener_identificacion()} ---\n"
        res += f"► TRIAJE DETERMINADO: {triaje.value}\n"
        res += "-"*50 + "\n"

        # Fiebre detectada con la temperatura y no escrita como síntoma
        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            res += "• Fiebre detectada automáticamente según la temperatura registrada.\n"

        if not diagnosticos:
            res += "No se hallaron coincidencias específicas de enfermedades en Prolog.\n"
        else:
            res += "DIAGNÓSTICOS PRESUNTIVOS (de mayor a menor probabilidad):\n"
            for d in diagnosticos:
                res += (
                    f" • {formatear_nombre(d['enfermedad'])} — {d['porcentaje']} %"
                    f" (derivar a: {formatear_nombre(d['especialidad'])})\n"
                )

            # "¿Por qué?": reglas y síntomas que sostienen cada porcentaje
            res += "-"*50 + "\n"
            res += "¿POR QUÉ? (reglas y síntomas que explican cada diagnóstico):\n"
            for exp in explicaciones:
                if not exp:
                    continue
                res += (
                    f" • {formatear_nombre(exp['enfermedad'])}: "
                    f"{exp['puntos']} de {exp['total']} puntos ({exp['porcentaje']} %)\n"
                )
                if exp["presentes"]:
                    coinciden = ", ".join(
                        f"{formatear_nombre(s)} ({p})" for s, p in exp["presentes"]
                    )
                    res += f"    Coinciden: {coinciden}\n"
                if exp["ausentes"]:
                    faltan = ", ".join(
                        f"{formatear_nombre(s)} ({p})" for s, p in exp["ausentes"]
                    )
                    res += f"    Faltan: {faltan}\n"

        if especialidad_automatica:
            res += "-"*50 + "\n"
            res += f"DERIVACIÓN AUTOMÁTICA: {formatear_nombre(especialidad_automatica)}\n"

        self.txt_resultados.insert(tk.END, res)
        self.txt_resultados.config(state="disabled")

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
        """
        Marca automáticamente la especialidad del diagnóstico más probable.
        Los diagnósticos ya vienen ordenados de mayor a menor porcentaje desde
        Prolog, así que el primero es el que se preselecciona.
        """
        sugeridas = [d["especialidad"] for d in diagnosticos]
        # Solo se puede derivar a una especialidad: se marca la primera sugerida
        elegida = next((e for e in sugeridas if e in self.especialidades), "")
        self.var_especialidad.set(elegida)

    def habilitar_derivacion(self, habilitado: bool):
        """Habilita o deshabilita los radios de especialidad y el botón de derivar."""
        estado = tk.NORMAL if habilitado else tk.DISABLED
        for radio in self.radios_especialidad:
            radio.config(state=estado)
        self.btn_derivar.config(state=estado)

    def derivar_paciente(self):
        if self.paciente_actual is None:
            messagebox.showwarning("Sin paciente", "Primero evalúa un paciente en Prolog.")
            return

        # Selección única: solo una especialidad de destino
        especialidad = self.var_especialidad.get()

        if not especialidad:
            messagebox.showwarning(
                "Sin especialidad",
                "Debes seleccionar una especialidad para derivar al paciente."
            )
            return

        # Guardar la derivación en el objeto Paciente
        self.paciente_actual.derivar([especialidad])
        self.actualizar_pestana_especialidades()

        messagebox.showinfo(
            "Derivación registrada",
            f"Paciente {self.paciente_actual.nombre} ({self.paciente_actual.id_persona}) derivado a:\n"
            f" • {formatear_nombre(especialidad)}"
        )

    # ==========================================
    # PESTAÑA 2: ANALÍTICA Y ESTADÍSTICAS (PANDAS/NUMPY)
    # ==========================================
    def build_tab_analitica(self):
        # Frame Estadísticas Métricas (Numpy & Funcional)
        frame_metricas = ttk.LabelFrame(self.tab_analitica, text="Métricas Estadísticas (Numpy / Prog. Funcional)")
        frame_metricas.pack(fill="x", padx=10, pady=5)

        self.lbl_total_pacientes = ttk.Label(frame_metricas, text="Total Pacientes Atendidos: 0", font=("Arial", 10, "bold"))
        self.lbl_total_pacientes.grid(row=0, column=0, padx=15, pady=8, sticky="w")

        self.lbl_promedio_edad = ttk.Label(frame_metricas, text="Promedio de Edad (NumPy): 0.0 años", font=("Arial", 10, "bold"))
        self.lbl_promedio_edad.grid(row=0, column=1, padx=15, pady=8, sticky="w")

        self.lbl_total_sintomas = ttk.Label(frame_metricas, text="Total Síntomas Acumulados (reduce): 0", font=("Arial", 10, "bold"))
        self.lbl_total_sintomas.grid(row=1, column=0, padx=15, pady=8, sticky="w")

        self.lbl_fiebre = ttk.Label(frame_metricas, text="Pacientes con Fiebre >=38°C (filter): 0", font=("Arial", 10, "bold"))
        self.lbl_fiebre.grid(row=1, column=1, padx=15, pady=8, sticky="w")

        # Frame Tabla DataFrame (Pandas)
        frame_tabla = ttk.LabelFrame(self.tab_analitica, text="Dataset de Pacientes (Pandas DataFrame)")
        frame_tabla.pack(fill="both", expand=True, padx=10, pady=5)

        # Crear Treeview para simular la vista del DataFrame
        columnas = ("ID", "Nombre", "Edad", "Sat. O2", "Presion", "Temp (°C)", "Sintomas")
        self.tabla_df = ttk.Treeview(frame_tabla, columns=columnas, show="headings")

        for col in columnas:
            self.tabla_df.heading(col, text=col)
            self.tabla_df.column(col, width=90 if col not in ("Nombre", "Sintomas") else 140, anchor="center")

        scrollbar_y = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tabla_df.yview)
        self.tabla_df.configure(yscroll=scrollbar_y.set)

        self.tabla_df.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_y.pack(side="right", fill="y")

    def actualizar_pestana_analitica(self):
        # 1. Calcular Métricas mediante AnalizadorSalud (NumPy y Funcional)
        total_p = len(self.lista_pacientes)
        prom_edad = AnalizadorSalud.calcular_promedio_edad(self.lista_pacientes)
        tot_sintomas = AnalizadorSalud.contar_total_sintomas(self.lista_pacientes)
        pacientes_fiebre = AnalizadorSalud.obtener_pacientes_fiebre(self.lista_pacientes)

        # Actualizar Labels de la Interfaz
        self.lbl_total_pacientes.config(text=f"Total Pacientes Atendidos: {total_p}")
        self.lbl_promedio_edad.config(text=f"Promedio de Edad (NumPy): {prom_edad:.1f} años")
        self.lbl_total_sintomas.config(text=f"Total Síntomas Acumulados (reduce): {tot_sintomas}")
        self.lbl_fiebre.config(text=f"Pacientes con Fiebre >=38°C (filter): {len(pacientes_fiebre)}")

        # 2. Generar DataFrame con Pandas
        df = AnalizadorSalud.generar_dataframe_pacientes(self.lista_pacientes)

        # 3. Limpiar y Poblar la Tabla Visual con las filas del DataFrame
        for item in self.tabla_df.get_children():
            self.tabla_df.delete(item)

        for _, fila in df.iterrows():
            self.tabla_df.insert("", tk.END, values=(
                fila["ID"],
                fila["Nombre"],
                fila["Edad"],
                fila["Sat. O2 (%)"],
                fila["P. Sistólica"],
                fila["Temp (°C)"],
                fila["Síntomas"]
            ))

    # ==========================================
    # PESTAÑA 3: ESPECIALIDADES Y DERIVACIONES
    # ==========================================
    def build_tab_especialidades(self):
        frame_arbol = ttk.LabelFrame(self.tab_especialidades, text="Especialidades y Pacientes Derivados")
        frame_arbol.pack(fill="both", expand=True, padx=10, pady=5)

        columnas = ("ID", "Edad", "Triaje")
        # show="tree headings" permite el nodo jerárquico + columnas de datos
        self.arbol_especialidades = ttk.Treeview(frame_arbol, columns=columnas, show="tree headings")

        self.arbol_especialidades.heading("#0", text="Especialidad / Paciente")
        self.arbol_especialidades.column("#0", width=260, anchor="w")
        for col in columnas:
            self.arbol_especialidades.heading(col, text=col)
            self.arbol_especialidades.column(col, width=110, anchor="center")

        scrollbar_y = ttk.Scrollbar(frame_arbol, orient="vertical", command=self.arbol_especialidades.yview)
        self.arbol_especialidades.configure(yscroll=scrollbar_y.set)

        self.arbol_especialidades.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_y.pack(side="right", fill="y")

    def actualizar_pestana_especialidades(self):
        """Reconstruye el árbol con TODAS las especialidades de Prolog y sus derivados."""
        for item in self.arbol_especialidades.get_children():
            self.arbol_especialidades.delete(item)

        for esp in self.especialidades:
            # Programación funcional: filter sobre el historial de pacientes
            derivados = list(filter(lambda p: esp in p.derivaciones, self.lista_pacientes))
            etiqueta = "paciente" if len(derivados) == 1 else "pacientes"

            nodo_padre = self.arbol_especialidades.insert(
                "", tk.END,
                text=f"{formatear_nombre(esp)} ({len(derivados)} {etiqueta})",
                open=True
            )
            for p in derivados:
                self.arbol_especialidades.insert(
                    nodo_padre, tk.END,
                    text=p.nombre,
                    values=(p.id_persona, p.edad, p.triaje.value if p.triaje else "Sin triaje")
                )

if __name__ == "__main__":
    root = tk.Tk()
    app = MediLogicGUI(root)
    # Si Prolog no cargó, la ventana ya fue destruida: no se entra al mainloop
    if app.inicializado:
        root.mainloop()