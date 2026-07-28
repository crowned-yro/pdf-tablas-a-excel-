from __future__ import annotations

import os
import sys
import argparse
import queue
import threading
import config
from logger import setup_logger

class ExtractionEngine:
    """
    Motor que coordina el flujo completo de lectura, clasificación y escritura a Excel.
    """
    def __init__(self, input_dir: str, output_file: str, threshold: float, log_callback=None, progress_callback=None):
        self.input_dir = input_dir
        self.output_file = output_file
        self.threshold = threshold
        self.log_callback = log_callback
        self.progress_callback = progress_callback

    def execute(self) -> tuple[bool, str]:
        # 1. Aplicar la configuración dinámica
        config.SIMILARITY_THRESHOLD = self.threshold
        
        # 2. Configurar logger con callback para GUI (o consola)
        logger = setup_logger(os.path.dirname(self.output_file), self.log_callback)
        
        logger.info("=========================================")
        logger.info("INICIANDO PROCESO DE EXTRACCIÓN DE TABLAS")
        logger.info(f"Carpeta de Entrada: {self.input_dir}")
        logger.info(f"Archivo de Salida:  {self.output_file}")
        logger.info(f"Umbral de Similitud: {self.threshold}%")
        logger.info("=========================================")

        # Validaciones de entrada
        if not os.path.exists(self.input_dir):
            msg = f"La carpeta de entrada '{self.input_dir}' no existe."
            logger.error(msg)
            return False, msg

        pdf_files = [
            os.path.join(self.input_dir, f)
            for f in os.listdir(self.input_dir)
            if f.lower().endswith('.pdf')
        ]
        total_files = len(pdf_files)

        if total_files == 0:
            msg = f"No se encontraron archivos PDF (.pdf) en '{self.input_dir}'."
            logger.warning(msg)
            return False, msg

        logger.info(f"Se detectaron {total_files} archivo(s) PDF para procesar.")

        # 3. Cargar módulos del núcleo e instanciar OCR
        from table_classifier import TableClassifier
        from pdf_reader import extract_tables_from_file_visual
        from excel_manager import create_consolidated_excel
        from img2table.ocr import RapidOCR

        logger.info("Inicializando modelo de inteligencia artificial de lectura (OCR)...")
        try:
            ocr_engine = RapidOCR()
        except Exception as e:
            logger.error(f"No se pudo cargar el motor RapidOCR: {e}")
            return False, f"Fallo al iniciar el motor de OCR: {e}"

        classifier = TableClassifier()
        all_tables = []

        # 4. Procesar archivos
        for idx, pdf_path in enumerate(pdf_files, 1):
            file_name = os.path.basename(pdf_path)
            
            # Informar progreso a la GUI
            if self.progress_callback:
                self.progress_callback(idx, total_files, file_name)

            try:
                tables = extract_tables_from_file_visual(pdf_path, ocr_engine)
                for table in tables:
                    # Clasifica e infiere tipos (se guardan internamente en el objeto table)
                    classifier.classify(table)
                    all_tables.append(table)
            except Exception as e:
                logger.error(f"Error inesperado al procesar '{file_name}': {e}", exc_info=True)

        # 5. Guardar en Excel
        if all_tables:
            logger.info(f"Proceso de lectura concluido. Total tablas extraídas: {len(all_tables)}")
            create_consolidated_excel(all_tables, classifier, self.output_file)
            
            # Obtener resumen estadístico de las estructuras creadas/usadas
            unique_sheets = set()
            for t in all_tables:
                sheet_name, _ = classifier.classify(t)
                unique_sheets.add(sheet_name)
                
            stats_msg = (
                f"Archivos procesados: {total_files}\n"
                f"Tablas encontradas:  {len(all_tables)}\n"
                f"Hojas creadas en Excel: {len(unique_sheets)}"
            )
            logger.info(f"Resumen de Ejecución:\n{stats_msg}")
            logger.info("PROCESO CONCLUIDO CON ÉXITO.")
            return True, stats_msg
        else:
            msg = "No se encontraron tablas estructuradas válidas en los archivos procesados."
            logger.warning(msg)
            return False, msg


class PDFExtractorGUI:
    """
    Interfaz gráfica en Tkinter para el extractor de tablas PDF.
    """
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Extractor y Clasificador Inteligente de Tablas PDF")
        self.root.geometry("850x650")
        self.root.minsize(750, 550)
        self.root.configure(bg="#F3F4F6")

        self.log_queue = queue.Queue()
        self.is_processing = False

        # Variables enlazadas
        self.input_dir_var = tk.StringVar(value=config.DEFAULT_INPUT_DIR)
        self.output_file_var = tk.StringVar(value=os.path.join(config.DEFAULT_OUTPUT_DIR, "Resultado.xlsx"))
        self.threshold_var = tk.DoubleVar(value=config.SIMILARITY_THRESHOLD)

        # Inicialización del layout
        self._create_layout()

        # Iniciar ciclo de escucha para logs en segundo plano
        self.root.after(100, self._check_log_queue)

    def _create_layout(self):
        # 1. Header Banner
        header_frame = tk.Frame(self.root, bg="#1F4E78", height=70)
        header_frame.pack(fill=tk.X, side=tk.TOP)
        header_frame.pack_propagate(False)

        header_lbl = tk.Label(
            header_frame, 
            text="Extractor y Clasificador de Tablas PDF", 
            font=("Segoe UI", 16, "bold"), 
            fg="white", 
            bg="#1F4E78"
        )
        header_lbl.pack(pady=10, padx=20, side=tk.LEFT)

        version_lbl = tk.Label(
            header_frame,
            text="v1.0.0 (SOLID Architecture)",
            font=("Segoe UI", 9, "italic"),
            fg="#B0C4DE",
            bg="#1F4E78"
        )
        version_lbl.pack(pady=15, padx=20, side=tk.RIGHT)

        # Contenedor Principal con márgenes
        main_container = tk.Frame(self.root, bg="#F3F4F6")
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # 2. Configuración Frame
        config_frame = tk.LabelFrame(
            main_container, 
            text=" Configuración del Proceso ", 
            font=("Segoe UI", 10, "bold"), 
            bg="#F3F4F6", 
            fg="#1F4E78",
            padx=15, 
            pady=10
        )
        config_frame.pack(fill=tk.X, pady=(0, 10))

        # Fila 1: Carpeta de Entrada
        lbl_in = tk.Label(config_frame, text="Carpeta de PDFs:", bg="#F3F4F6", font=("Segoe UI", 9))
        lbl_in.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        entry_in = ttk.Entry(config_frame, textvariable=self.input_dir_var, width=65)
        entry_in.grid(row=0, column=1, padx=10, pady=5, sticky=tk.EW)
        
        self.btn_browse_in = tk.Button(
            config_frame, 
            text="Examinar...", 
            command=self._browse_input_dir,
            bg="#E5E7EB", 
            relief=tk.GROOVE, 
            font=("Segoe UI", 9)
        )
        self.btn_browse_in.grid(row=0, column=2, pady=5, sticky=tk.E)

        # Fila 2: Archivo de Salida
        lbl_out = tk.Label(config_frame, text="Excel de Salida:", bg="#F3F4F6", font=("Segoe UI", 9))
        lbl_out.grid(row=1, column=0, sticky=tk.W, pady=5)
        
        entry_out = ttk.Entry(config_frame, textvariable=self.output_file_var, width=65)
        entry_out.grid(row=1, column=1, padx=10, pady=5, sticky=tk.EW)
        
        self.btn_browse_out = tk.Button(
            config_frame, 
            text="Guardar como...", 
            command=self._browse_output_file,
            bg="#E5E7EB", 
            relief=tk.GROOVE, 
            font=("Segoe UI", 9)
        )
        self.btn_browse_out.grid(row=1, column=2, pady=5, sticky=tk.E)

        # Fila 3: Similitud
        lbl_thresh = tk.Label(config_frame, text="Tolerancia Similitud:", bg="#F3F4F6", font=("Segoe UI", 9))
        lbl_thresh.grid(row=2, column=0, sticky=tk.W, pady=5)
        
        slider_frame = tk.Frame(config_frame, bg="#F3F4F6")
        slider_frame.grid(row=2, column=1, padx=10, pady=5, sticky=tk.W)

        self.threshold_scale = ttk.Scale(
            slider_frame, 
            from_=50.0, 
            to=100.0, 
            variable=self.threshold_var,
            orient=tk.HORIZONTAL, 
            length=250,
            command=self._update_threshold_lbl
        )
        self.threshold_scale.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_threshold_val = tk.Label(
            slider_frame, 
            text=f"{self.threshold_var.get():.1f}%", 
            bg="#F3F4F6", 
            font=("Segoe UI", 9, "bold"), 
            fg="#1F4E78"
        )
        self.lbl_threshold_val.pack(side=tk.LEFT)

        # Ajustar estiramiento de columnas de configuración
        config_frame.columnconfigure(1, weight=1)

        # 3. Progreso Frame
        progress_frame = tk.Frame(main_container, bg="#F3F4F6")
        progress_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        self.progress_lbl = tk.Label(
            progress_frame, 
            text="Listo para iniciar el procesamiento.", 
            font=("Segoe UI", 9, "italic"), 
            bg="#F3F4F6", 
            anchor=tk.W
        )
        self.progress_lbl.pack(fill=tk.X, pady=(0, 3))

        self.progress_bar = ttk.Progressbar(progress_frame, orient=tk.HORIZONTAL, mode='determinate')
        self.progress_bar.pack(fill=tk.X)

        # 5. Botones Control Inferiores (Empaquetados primero en la parte inferior)
        btn_frame = tk.Frame(main_container, bg="#F3F4F6")
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(10, 0))

        self.btn_start = tk.Button(
            btn_frame, 
            text="Iniciar Extracción", 
            font=("Segoe UI", 10, "bold"), 
            bg="#1F4E78", 
            fg="white",
            activebackground="#153654", 
            activeforeground="white",
            relief=tk.RAISED,
            padx=20, 
            pady=6,
            command=self._start_processing
        )

        self.btn_start.pack(side=tk.LEFT)

        self.btn_open_folder = tk.Button(
            btn_frame, 
            text="Ver Carpeta de Salida", 
            font=("Segoe UI", 10), 
            bg="#E5E7EB", 
            relief=tk.GROOVE,
            padx=15, 
            pady=6,
            command=self._open_output_folder
        )
        self.btn_open_folder.pack(side=tk.LEFT, padx=15)

        btn_exit = tk.Button(
            btn_frame, 
            text="Salir", 
            font=("Segoe UI", 10), 
            bg="#EF4444", 
            fg="white", 
            activebackground="#DC2626", 
            activeforeground="white",
            relief=tk.RAISED,
            padx=20, 
            pady=6,
            command=self.root.quit
        )
        btn_exit.pack(side=tk.RIGHT)

        # 4. Consola Log Frame
        log_label = tk.Label(
            main_container, 
            text="Registro de Eventos (Logs en Tiempo Real):", 
            font=("Segoe UI", 9, "bold"), 
            bg="#F3F4F6", 
            fg="#4B5563"
        )
        log_label.pack(side=tk.TOP, anchor=tk.W, pady=(0, 3))

        log_container = tk.Frame(main_container, bg="black")
        log_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.log_text = tk.Text(
            log_container, 
            bg="#1E1E1E", 
            fg="#D4D4D4", 
            font=("Consolas", 9), 
            wrap=tk.WORD, 
            relief=tk.FLAT
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        scrollbar = ttk.Scrollbar(log_container, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)


    def _update_threshold_lbl(self, val):
        self.lbl_threshold_val.config(text=f"{float(val):.1f}%")

    def _browse_input_dir(self):
        dir_selected = filedialog.askdirectory(initialdir=self.input_dir_var.get())
        if dir_selected:
            self.input_dir_var.set(dir_selected)

    def _browse_output_file(self):
        file_selected = filedialog.asksaveasfilename(
            initialdir=os.path.dirname(self.output_file_var.get()),
            initialfile=os.path.basename(self.output_file_var.get()),
            defaultextension=".xlsx",
            filetypes=[("Archivos de Excel", "*.xlsx")]
        )
        if file_selected:
            self.output_file_var.set(file_selected)

    def _open_output_folder(self):
        folder = os.path.dirname(self.output_file_var.get())
        if os.path.exists(folder):
            import subprocess
            subprocess.Popen(["xdg-open", folder])
        else:
            messagebox.showerror("Error", f"La carpeta '{folder}' no existe aún.")

    def _check_log_queue(self):
        """
        Lee periódicamente de la cola de logs y actualiza la consola en la interfaz de forma segura.
        """
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self.log_text.insert(tk.END, msg + "\n")
                self.log_text.see(tk.END)
        except queue.Empty:
            pass
        self.root.after(100, self._check_log_queue)

    def _update_progress(self, current, total, file_name):
        percentage = (current / total) * 100
        self.progress_bar["value"] = percentage
        self.progress_lbl.config(text=f"Procesando {current} de {total} PDFs: '{file_name}'...")

    def _start_processing(self):
        if self.is_processing:
            return

        input_dir = self.input_dir_var.get().strip()
        output_file = self.output_file_var.get().strip()
        threshold = self.threshold_var.get()

        if not input_dir or not output_file:
            messagebox.showerror("Error de Configuración", "Por favor define la carpeta de PDFs y el archivo Excel de salida.")
            return

        # Desactivar controles
        self.is_processing = True
        self.btn_start.config(state=tk.DISABLED)
        self.btn_browse_in.config(state=tk.DISABLED)
        self.btn_browse_out.config(state=tk.DISABLED)
        self.threshold_scale.config(state=tk.DISABLED)
        self.log_text.delete("1.0", tk.END)
        self.progress_bar["value"] = 0

        # Crear y arrancar el hilo de trabajo
        worker = threading.Thread(
            target=self._worker_thread,
            args=(input_dir, output_file, threshold),
            daemon=True
        )
        worker.start()

    def _worker_thread(self, input_dir, output_file, threshold):
        def log_cb(msg):
            self.log_queue.put(msg)

        def prog_cb(current, total, file_name):
            self.root.after(0, lambda: self._update_progress(current, total, file_name))

        engine = ExtractionEngine(input_dir, output_file, threshold, log_cb, prog_cb)
        success, message = engine.execute()

        self.root.after(0, lambda: self._process_finished(success, message, output_file))

    def _process_finished(self, success, message, output_file):
        # Reactivar controles
        self.is_processing = False
        self.btn_start.config(state=tk.NORMAL)
        self.btn_browse_in.config(state=tk.NORMAL)
        self.btn_browse_out.config(state=tk.NORMAL)
        self.threshold_scale.config(state=tk.NORMAL)

        if success:
            self.progress_lbl.config(text="Proceso completado exitosamente.")
            open_excel = messagebox.askyesno(
                "Extracción Finalizada",
                f"El proceso concluyó correctamente.\n\n{message}\n\n¿Deseas abrir el archivo consolidado Excel ahora?"
            )
            if open_excel:
                try:
                    import subprocess
                    subprocess.Popen(["xdg-open", output_file])
                except Exception as e:
                    messagebox.showerror("Error", f"No se pudo abrir el archivo Excel: {e}")
        else:
            self.progress_lbl.config(text="Ocurrió un inconveniente durante el procesamiento.")
            messagebox.showwarning("Proceso Incompleto", f"No se consolidaron datos:\n{message}")


def run_cli(input_dir, output_file, threshold):
    """
    Función de ejecución en línea de comandos (CLI) sin GUI.
    """
    engine = ExtractionEngine(input_dir, output_file, threshold)
    success, msg = engine.execute()
    if success:
        print(f"\n[ÉXITO] {msg}")
        sys.exit(0)
    else:
        print(f"\n[FALLO] {msg}")
        sys.exit(1)


if __name__ == "__main__":
    # Soporte para argumentos de terminal
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="Consolidador Inteligente de Tablas PDF (Modo CLI)")
        parser.add_argument("--input", default=config.DEFAULT_INPUT_DIR, help="Carpeta con archivos PDF de entrada")
        parser.add_argument("--output", default=os.path.join(config.DEFAULT_OUTPUT_DIR, "Resultado.xlsx"), help="Ruta del Excel consolidado")
        parser.add_argument("--threshold", type=float, default=config.SIMILARITY_THRESHOLD, help="Umbral de similitud difusa (50.0 - 100.0)")
        args = parser.parse_args()
        
        run_cli(args.input, args.output, args.threshold)
    else:
        # Lanzar la GUI
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        root = tk.Tk()
        app = PDFExtractorGUI(root)
        root.mainloop()
