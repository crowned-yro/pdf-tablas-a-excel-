from dataclasses import dataclass, field
from typing import List, Any

@dataclass
class ExtractedTable:
    """
    Representa una tabla estructurada extraída de un archivo PDF.
    """
    archivo_ruta: str
    archivo_nombre: str
    pagina: int
    tabla_index: int  # Índice de la tabla en esa página (1-based)
    encabezados_originales: List[str]
    encabezados_normalizados: List[str]
    datos: List[List[Any]]  # Filas de datos excluyendo los encabezados
    firma: str = ""  # Identificador único de estructura (ordenado)
    columnas_tipos: List[str] = field(default_factory=list)  # Tipos de datos por columna
