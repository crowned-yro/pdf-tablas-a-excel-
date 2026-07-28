import logging
import os
import sys

class GUIHandler(logging.Handler):
    """
    Handler de log para redirigir los mensajes en tiempo real a la interfaz gráfica.
    """
    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def emit(self, record):
        try:
            log_entry = self.format(record)
            if self.callback:
                self.callback(log_entry)
        except Exception:
            self.handleError(record)

_logger = None

def setup_logger(output_dir=None, gui_callback=None):
    """
    Configura el logger del sistema escribiendo a un archivo físico y
    opcionalmente enlazando una función callback para actualizar la GUI.
    """
    global _logger
    
    # Evitar inicializaciones redundantes si ya existe
    if _logger is not None:
        if gui_callback:
            # Reemplazar handler de GUI anterior si existiera
            _logger.handlers = [h for h in _logger.handlers if not isinstance(h, GUIHandler)]
            gui_handler = GUIHandler(gui_callback)
            gui_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', '%H:%M:%S'))
            _logger.addHandler(gui_handler)
        return _logger

    if output_dir is None:
        from config import DEFAULT_OUTPUT_DIR
        output_dir = DEFAULT_OUTPUT_DIR

    os.makedirs(output_dir, exist_ok=True)
    log_file = os.path.join(output_dir, "process_log.txt")

    # Crear logger raíz del proyecto
    _logger = logging.getLogger("PDFTableExtractor")
    _logger.setLevel(logging.INFO)
    _logger.handlers.clear()

    # Formato completo para el archivo
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s', '%Y-%m-%d %H:%M:%S')
    # Formato más corto para consola y GUI
    short_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', '%H:%M:%S')

    # 1. Handler para archivo físico (limpia archivo existente cada ejecución con mode='w')
    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setFormatter(file_formatter)
    file_handler.setLevel(logging.DEBUG)
    _logger.addHandler(file_handler)

    # 2. Handler para consola (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(short_formatter)
    console_handler.setLevel(logging.INFO)
    _logger.addHandler(console_handler)

    # 3. Handler para GUI
    if gui_callback:
        gui_handler = GUIHandler(gui_callback)
        gui_handler.setFormatter(short_formatter)
        gui_handler.setLevel(logging.INFO)
        _logger.addHandler(gui_handler)

    return _logger

def get_logger():
    """
    Obtiene la instancia global del logger. Si no está configurado,
    lo inicializa con valores por defecto.
    """
    global _logger
    if _logger is None:
        return setup_logger()
    return _logger
