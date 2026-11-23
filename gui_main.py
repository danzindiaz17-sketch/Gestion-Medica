"""Interfaz gráfica (Tkinter) del sistema de gestión médica."""

import os
import re
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import analitica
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


class MediLogicGUI:
    def __init__(self, root, protocolo_triaje: ProtocoloTriaje | None = None,
                 repositorio: RepositorioPacientes | None = None):
        self.root = root
        self.root.title("Sistema de Diagnóstico y Analítica")

        self.repositorio = repositorio or RepositorioJSON()

        self.lista_pacientes: list[Paciente] = []
        self.contador_pacientes = 1
        self.paciente_actual: Paciente | None = None
        self.explicacion_actual: dict | None = None
        self.inicializado = False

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
            self.lbl_guardado.config(text="No se pudieron guardar los pacientes", foreground="#c62828")
            messagebox.showerror("Error al guardar",
                                 f"No se pudo guardar el historial de pacientes.\nDetalle: {e}")
            return False
        self.mostrar_estado_guardado()
        return True

    def mostrar_estado_guardado(self):
        n = len(self.lista_pacientes)
        texto = f"{n} paciente guardado" if n == 1 else f"{n} pacientes guardados"
        self.lbl_guardado.config(text=texto, foreground="#2e7d32")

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
        lbl_titulo = tk.Label(self.root, text="Sistema de Gestión Médica", font=("Arial", 14, "bold"), bg="#0052cc", fg="white", pady=6)
        lbl_titulo.pack(fill="x")

        # Se empaqueta antes del Notebook para que nunca quede tapada
        barra_estado = ttk.Frame(self.root, relief="sunken")
        barra_estado.pack(side="bottom", fill="x")
        self.lbl_guardado = ttk.Label(barra_estado, text="", font=("Arial", 9))
        self.lbl_guardado.pack(side="left", padx=8, pady=1)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=6)

        self.especialidades = self.motor.listar_especialidades()

        self.tab_diagnostico = ttk.Frame(self.notebook)
        self.tab_analitica = ttk.Frame(self.notebook)
        self.tab_graficos = ttk.Frame(self.notebook)
        self.tab_especialidades = ttk.Frame(self.notebook)
        self.tab_reglas = ttk.Frame(self.notebook)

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

    def build_tab_diagnostico(self):
        frame_datos = ttk.LabelFrame(self.tab_diagnostico, text="Datos del Paciente")
        frame_datos.pack(fill="x", padx=10, pady=3)

        ttk.Label(frame_datos, text="Nombre:").grid(row=0, column=0, padx=5, pady=3, sticky="e")
        self.ent_nombre = ttk.Entry(frame_datos, width=25)
        self.ent_nombre.grid(row=0, column=1, padx=5, pady=3)

        ttk.Label(frame_datos, text="Edad:").grid(row=0, column=2, padx=5, pady=3, sticky="e")
        self.ent_edad = ttk.Entry(frame_datos, width=10)
        self.ent_edad.grid(row=0, column=3, padx=5, pady=3)

        frame_vitales = ttk.LabelFrame(self.tab_diagnostico, text="Constantes Vitales")
        frame_vitales.pack(fill="x", padx=10, pady=3)

        campos = [
            ("Sat. O2 (%):", "ent_sat"),
            ("Presión Sistólica:", "ent_presion"),
            ("Temperatura (°C):", "ent_temp"),
            ("Frec. Cardíaca (lpm):", "ent_fc"),
            ("Frec. Respiratoria (rpm):", "ent_fr"),
        ]
        for i, (texto, atributo) in enumerate(campos):
            fila, col = divmod(i, 3)
            ttk.Label(frame_vitales, text=texto).grid(row=fila, column=col * 2, padx=5, pady=3, sticky="e")
            entrada = ttk.Entry(frame_vitales, width=8)
            entrada.grid(row=fila, column=col * 2 + 1, padx=5, pady=3, sticky="w")
            setattr(self, atributo, entrada)

        frame_sintomas = ttk.LabelFrame(self.tab_diagnostico, text="Síntomas (separados por coma)")
        frame_sintomas.pack(fill="x", padx=10, pady=3)

        ttk.Label(frame_sintomas, text="Ejemplo: tos, dolor de cabeza, mareo (la fiebre se detecta sola con la temperatura)").pack(anchor="w", padx=5)
        self.ent_sintomas = ttk.Entry(frame_sintomas, width=70)
        self.ent_sintomas.pack(padx=5, pady=3)

        btn_analizar = tk.Button(self.tab_diagnostico, text="Evaluar en Prolog & Guardar Paciente",
                                 bg="#0052cc", fg="white", font=("Arial", 11, "bold"),
                                 command=self.procesar_paciente)
        btn_analizar.pack(pady=5)

        self.frame_derivacion = ttk.LabelFrame(self.tab_diagnostico, text="Derivar paciente a especialidad")
        self.frame_derivacion.pack(fill="x", padx=10, pady=3)

        self.frame_derivacion.columnconfigure(0, weight=1)

        self.var_especialidad = tk.StringVar(value="")
        self.radios_especialidad: list[ttk.Radiobutton] = []
        self.radios_habilitados = True
        # Frame propio: los radios se reconstruyen cuando las reglas agregan especialidades
        self.frame_radios = ttk.Frame(self.frame_derivacion)
        self.frame_radios.grid(row=0, column=0, sticky="w")
        self.construir_radios_especialidad()

        frame_botones = ttk.Frame(self.frame_derivacion)
        frame_botones.grid(row=1, column=0, pady=5)

        self.colores_boton: dict[tk.Button, tuple[str, str]] = {}

        self.btn_derivar = tk.Button(
            frame_botones, text="Derivar paciente",
            font=("Arial", 10, "bold"), command=self.derivar_paciente
        )
        self.colores_boton[self.btn_derivar] = ("#0052cc", "#003d99")
        self.btn_derivar.pack(side="left", padx=6)

        self.btn_por_que = tk.Button(
            frame_botones, text="¿Por qué?",
            font=("Arial", 10, "bold"), command=self.mostrar_por_que
        )
        self.colores_boton[self.btn_por_que] = ("#5e35b1", "#4527a0")
        self.btn_por_que.pack(side="left", padx=6)

        self.establecer_estado_boton(self.btn_derivar, False)
        self.establecer_estado_boton(self.btn_por_que, False)

        frame_res = ttk.LabelFrame(self.tab_diagnostico, text="Resultados de Inferencia (Prolog)")
        frame_res.pack(fill="both", expand=True, padx=10, pady=3)

        self.txt_resultados = tk.Text(frame_res, height=9, state="disabled", font=("Consolas", 10), wrap="word")
        for nivel in NivelTriaje:
            self.txt_resultados.tag_configure(
                nivel.value,
                background=nivel.color,
                foreground="black" if nivel is NivelTriaje.AMARILLA else "white",
                font=("Consolas", 10, "bold"),
            )
        scrollbar_res = ttk.Scrollbar(frame_res, orient="vertical", command=self.txt_resultados.yview)
        self.txt_resultados.configure(yscrollcommand=scrollbar_res.set)
        self.txt_resultados.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar_res.pack(side="right", fill="y")

    def construir_radios_especialidad(self, columnas: int = 4):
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
            )
            radio.grid(row=i // columnas, column=i % columnas, padx=8, pady=1, sticky="w")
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
        self.txt_resultados.delete(1.0, tk.END)
        self.txt_resultados.config(state="disabled")

    def mostrar_resultado_texto(self, paciente: Paciente, explicacion_triaje: ExplicacionTriaje,
                                diagnosticos: list[dict], desconocidos: list[str],
                                especialidad_automatica: str | None = None):
        """Resumen: triaje con sus motivos y diagnósticos con su porcentaje."""
        self.txt_resultados.config(state="normal")
        self.txt_resultados.delete(1.0, tk.END)

        nivel = explicacion_triaje.nivel
        self.txt_resultados.insert(tk.END, f"--- REPORTE MÉDICO: {paciente.obtener_identificacion()} ---\n")
        # Tag en tupla: como cadena, Tk separaría "Urgencia Roja" en dos tags
        self.txt_resultados.insert(tk.END, f" TRIAJE DETERMINADO: {nivel.value} ", (nivel.value,))
        self.txt_resultados.insert(tk.END, "\n")

        res = ""
        motivos = list(explicacion_triaje.motivos)
        if explicacion_triaje.ajuste_edad:
            motivos.append(explicacion_triaje.ajuste_edad)
        if motivos:
            res += "  Motivos: " + "; ".join(motivos) + "\n"
        else:
            res += "  Motivos: constantes vitales dentro de rangos normales\n"
        res += "-"*50 + "\n"

        if "fiebre" in paciente.sintomas_efectivos and "fiebre" not in paciente.sintomas:
            res += "• Fiebre detectada automáticamente según la temperatura registrada.\n"

        if desconocidos:
            res += "• Síntomas no reconocidos: " + ", ".join(formatear_nombre(s) for s in desconocidos) + "\n"

        if not diagnosticos:
            res += "No se hallaron coincidencias específicas de enfermedades en Prolog.\n"
        else:
            res += "DIAGNÓSTICOS PRESUNTIVOS (de mayor a menor probabilidad):\n"
            for d in diagnosticos:
                res += (
                    f" • {formatear_nombre(d['enfermedad'])} — {d['porcentaje']} %"
                    f" (derivar a: {formatear_nombre(d['especialidad'])})\n"
                )

        if especialidad_automatica:
            res += "-"*50 + "\n"
            res += f"DERIVACIÓN AUTOMÁTICA: {formatear_nombre(especialidad_automatica)}\n"

        res += "\n(Pulsa «¿Por qué?» para ver la justificación completa.)\n"

        self.txt_resultados.insert(tk.END, res)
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

    def mostrar_por_que(self):
        """Abre una ventana con la justificación del último análisis."""
        if self.explicacion_actual is None:
            messagebox.showwarning("Sin evaluación", "Primero evalúa un paciente en Prolog.")
            return

        ventana = tk.Toplevel(self.root)
        ventana.title("¿Por qué? — Justificación del análisis")
        ventana.geometry("760x520")
        ventana.transient(self.root)

        frame = ttk.Frame(ventana)
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        texto = tk.Text(frame, font=("Consolas", 10), wrap="word")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=texto.yview)
        texto.configure(yscrollcommand=scrollbar.set)
        texto.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        texto.insert(tk.END, self.texto_por_que())
        texto.config(state="disabled")

        ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(pady=(0, 8))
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

        frame_acciones = ttk.Frame(self.tab_analitica)
        frame_acciones.pack(fill="x", padx=10, pady=(2, 0))
        acciones = [
            ("Exportar", "#2e7d32", self.exportar),
            ("Eliminar paciente", "#c62828", self.eliminar_paciente),
            ("Cargar datos de ejemplo", "#6a1b9a", self.cargar_datos_ejemplo),
        ]
        for texto, color, comando in acciones:
            tk.Button(frame_acciones, text=texto, bg=color, fg="white", activebackground=color,
                      activeforeground="white", font=("Arial", 10, "bold"), cursor="hand2",
                      command=comando).pack(side="left", padx=(0, 6))
        ttk.Label(frame_acciones, text="Doble clic en una fila: ver su historial",
                  foreground="#555555").pack(side="right")

        frame_tabla = ttk.LabelFrame(self.tab_analitica, text="Dataset de Pacientes (Pandas DataFrame)")
        frame_tabla.pack(fill="both", expand=True, padx=10, pady=5)

        # columna visible -> (columna del DataFrame, ancho)
        self.columnas_tabla = {
            "ID": ("ID", 55),
            "Fecha": ("Fecha", 110),
            "Nombre": ("Nombre", 110),
            "Edad": ("Edad", 45),
            "Sat. O2": ("Sat. O2 (%)", 60),
            "Presión": ("P. Sistólica", 60),
            "Temp (°C)": ("Temp (°C)", 65),
            "FC": ("FC (lpm)", 45),
            "FR": ("FR (rpm)", 45),
            "Triaje": ("Triaje", 120),
            "Síntomas": ("Síntomas", 160),
        }
        columnas = tuple(self.columnas_tabla)
        self.tabla_df = ttk.Treeview(frame_tabla, columns=columnas, show="headings")

        for col, (_, ancho) in self.columnas_tabla.items():
            self.tabla_df.heading(col, text=col)
            self.tabla_df.column(col, width=ancho, minwidth=40, anchor="center")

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
        total_p = len(self.lista_pacientes)
        prom_edad = AnalizadorSalud.calcular_promedio_edad(self.lista_pacientes)
        tot_sintomas = AnalizadorSalud.contar_total_sintomas(self.lista_pacientes)
        pacientes_fiebre = AnalizadorSalud.obtener_pacientes_fiebre(self.lista_pacientes)

        self.lbl_total_pacientes.config(text=f"Total Pacientes Atendidos: {total_p}")
        self.lbl_promedio_edad.config(text=f"Promedio de Edad (NumPy): {prom_edad:.1f} años")
        self.lbl_total_sintomas.config(text=f"Total Síntomas Acumulados (reduce): {tot_sintomas}")
        self.lbl_fiebre.config(text=f"Pacientes con Fiebre >=38°C (filter): {len(pacientes_fiebre)}")

        df = AnalizadorSalud.generar_dataframe_pacientes(self.lista_pacientes)

        for item in self.tabla_df.get_children():
            self.tabla_df.delete(item)

        for _, fila in df.iterrows():
            valores = {col_df: fila[col_df] for col_df, _ in self.columnas_tabla.values()}
            valores["Síntomas"] = self.sintomas_para_mostrar(fila["Síntomas"])
            self.tabla_df.insert(
                "", tk.END,
                iid=fila["ID"],
                values=tuple(valores.values()),
                tags=(fila["Triaje"],),
            )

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

    def mostrar_historial_seleccionado(self, _evento=None):
        p = self.paciente_seleccionado()
        if p is None:
            return
        ventana = tk.Toplevel(self.root)
        ventana.title(f"Historial — {p.id_persona}")
        ventana.geometry("640x380")
        ventana.transient(self.root)
        texto = tk.Text(ventana, font=("Consolas", 10), wrap="word")
        texto.pack(fill="both", expand=True, padx=8, pady=8)
        texto.insert("1.0", self.texto_historial(p))
        if p.triaje:
            texto.tag_configure("nivel", background=p.triaje.color_fondo, font=("Consolas", 10, "bold"))
            inicio = texto.search("TRIAJE:", "1.0")
            texto.tag_add("nivel", inicio, f"{inicio} lineend")
        texto.config(state="disabled")
        ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(pady=(0, 8))

    @staticmethod
    def sintomas_para_mostrar(celda: str) -> str:
        """Síntomas de la celda con su nombre visible ("dolor_cabeza" -> "Dolor de cabeza")."""
        if celda == "Ninguno":
            return celda
        return ", ".join(formatear_nombre(s) for s in celda.split(", "))

    def build_tab_especialidades(self):
        frame_arbol = ttk.LabelFrame(self.tab_especialidades, text="Especialidades y Pacientes Derivados")
        frame_arbol.pack(fill="both", expand=True, padx=10, pady=5)

        columnas = ("ID", "Edad", "Triaje")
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
        for esp in self.especialidades + sorted(en_historial - set(self.especialidades)):
            derivados = list(filter(lambda p: esp in p.derivaciones, self.lista_pacientes))
            etiqueta = "paciente" if len(derivados) == 1 else "pacientes"

            nodo_padre = self.arbol_especialidades.insert(
                "", tk.END,
                text=f"{self.nombre_especialidad(esp, nombres_guardados)} ({len(derivados)} {etiqueta})",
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
    if app.inicializado:  # si Prolog no cargó, la ventana ya se destruyó
        root.mainloop()
