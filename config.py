import os
import json

# Directorios de la aplicación
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INPUT_DIR = os.path.join(BASE_DIR, "input_pdf")
DEFAULT_OUTPUT_DIR = os.path.join(BASE_DIR, "output")
EXTRACTED_IMAGES_DIR = os.path.join(DEFAULT_OUTPUT_DIR, "extracted_images")

# Asegurar que existan los directorios
os.makedirs(DEFAULT_INPUT_DIR, exist_ok=True)
os.makedirs(DEFAULT_OUTPUT_DIR, exist_ok=True)
os.makedirs(EXTRACTED_IMAGES_DIR, exist_ok=True)

# Parámetros del motor de extracción visual e imagen
DPI = 300
OCR_MIN_CONFIDENCE = 50

# Archivo de persistencia de estructuras conocidas
KNOWN_STRUCTURES_FILE = os.path.join(DEFAULT_OUTPUT_DIR, "known_structures.json")

# Umbral de similitud para RapidFuzz (0 a 100)
SIMILARITY_THRESHOLD = 85.0

# Mapeo de sinónimos a nombres normalizados estándar
SYNONYMS = {
    "codigo": ["cod", "cód", "codigo", "código", "ref", "referencia", "part number", "nro parte", "id", "item nro", "ítem nro"],
    "descripcion": ["descripción", "descripcion", "detalle", "concepto", "articulo", "artículo", "producto", "elemento", "actividad"],
    "cantidad": ["cant", "cantidad", "cant.", "unidades", "uds", "q", "volumen", "nro"],
    "unidad": ["unid", "unidad", "unidades", "u.m.", "um", "medida", "presentacion", "presentación"],
    "precio": ["p.u.", "precio", "valor", "costo", "unitario", "precios", "precio unitario", "p. unitario", "valor unitario"],
    "total": ["importe", "total", "monto", "subtotal", "valor total", "neto", "total neto"],
    "fecha": ["fec", "fecha", "date", "f. entrega", "plazo", "vencimiento"],
    "responsable": ["responsable", "encargado", "autor", "usuario", "ejecutor", "quien"],
    "observacion": ["observacion", "observación", "observaciones", "notas", "comentarios", "glosa"]
}

def load_known_structures():
    """
    Carga el catálogo de estructuras previamente guardadas.
    Retorna un diccionario de la forma: {firma_ordenada: {"hoja": "Hoja_00X", "columnas": [...]}}
    """
    if os.path.exists(KNOWN_STRUCTURES_FILE):
        try:
            with open(KNOWN_STRUCTURES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_known_structures(structures):
    """
    Guarda el catálogo de estructuras en formato JSON.
    """
    try:
        with open(KNOWN_STRUCTURES_FILE, "w", encoding="utf-8") as f:
            json.dump(structures, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error al guardar estructuras conocidas: {e}")
