import re
from collections import Counter
from typing import List, Any
from unidecode import unidecode
from config import SYNONYMS

def normalize_text(text: str) -> str:
    """
    Normaliza el texto: elimina tildes, caracteres especiales, convierte a minúsculas
    y elimina espacios redundantes.
    """
    if text is None:
        return ""
    # Convertir a cadena de caracteres
    s = str(text)
    # Remover tildes y caracteres especiales no-ascii
    s = unidecode(s)
    # Convertir a minúsculas
    s = s.lower()
    # Reemplazar cualquier caracter que no sea alfanumérico o espacio por un espacio
    s = re.sub(r'[^a-z0-9\s_]', ' ', s)
    # Colapsar múltiples espacios en uno solo y limpiar extremos
    s = re.sub(r'\s+', ' ', s).strip()
    # Reemplazar espacios intermedios por guiones bajos para estandarización interna
    s = s.replace(" ", "_")
    return s

def map_synonym(header: str) -> str:
    """
    Recibe un encabezado normalizado (con guiones bajos) e intenta mapearlo
    a un nombre estándar definido en config.SYNONYMS.
    Si no encuentra coincidencia, retorna el encabezado normalizado original.
    """
    if not header:
        return ""
    
    # Eliminar guiones bajos para buscar en sinónimos de manera más flexible
    clean_header = header.replace("_", " ")
    
    # 1. Búsqueda exacta en sinónimos
    for standard, list_syn in SYNONYMS.items():
        if clean_header == standard:
            return standard
        for syn in list_syn:
            norm_syn = normalize_text(syn).replace("_", " ")
            if clean_header == norm_syn:
                return standard
                
    # 2. Búsqueda por subcadena o coincidencia parcial simple
    for standard, list_syn in SYNONYMS.items():
        for syn in list_syn:
            norm_syn = normalize_text(syn).replace("_", " ")
            if norm_syn in clean_header or clean_header in norm_syn:
                return standard
                
    return header

def infer_column_type(values: List[Any]) -> str:
    """
    Infiere el tipo de dato predominante en una columna de datos.
    Retorna uno de: 'numero', 'fecha', 'porcentaje', 'moneda', 'texto', 'vacio'
    """
    if not values:
        return "texto"
        
    types = []
    
    # Expresiones regulares para inferencia
    re_numeric = re.compile(r'^[-+]?[0-9]*[.,]?[0-9]+$')
    re_date = re.compile(r'^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}$')
    re_percentage = re.compile(r'^[-+]?[0-9]*[.,]?[0-9]+\s*%$')
    # Soporta $, €, £ y variaciones al inicio o final
    re_currency = re.compile(r'^[\$\€\£\¥\s]*[-+]?[0-9.,\s]+|[-+]?[0-9.,\s]+[\$\€\£\¥\s]*$')
    
    for val in values:
        if val is None:
            continue
        s_val = str(val).strip()
        if s_val == "" or s_val.lower() in ["none", "null", "nan", "n/a", "-"]:
            continue
            
        # Limpiar espacios antes del chequeo de regex
        s_val_clean = s_val.replace(" ", "")
        
        if re_numeric.match(s_val_clean):
            types.append("numero")
        elif re_date.match(s_val):
            types.append("fecha")
        elif re_percentage.match(s_val):
            types.append("porcentaje")
        elif re_currency.match(s_val) and any(c in s_val for c in ['$', '€', '£', '¥', 'USD', 'EUR']):
            types.append("moneda")
        else:
            types.append("texto")
            
    if not types:
        return "vacio"
        
    # Obtener el tipo más común
    counter = Counter(types)
    most_common_type, _ = counter.most_common(1)[0]
    return most_common_type
