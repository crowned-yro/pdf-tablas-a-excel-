from typing import Tuple, List
from rapidfuzz import fuzz
from models import ExtractedTable
from logger import get_logger
import config
from utils import infer_column_type

logger = get_logger()

class TableClassifier:
    """
    Clasificador inteligente de tablas. Se encarga de generar firmas estructurales,
    compararlas usando similitud exacta y difusa, y mapearlas a hojas de Excel.
    """
    def __init__(self):
        # Cargar catálogo histórico de estructuras conocidas
        self.known_structures = config.load_known_structures()
        
    def _generate_signature(self, table: ExtractedTable) -> str:
        """
        Genera una firma de texto única para la tabla basada en sus columnas normalizadas.
        El ordenamiento alfabético garantiza que el orden de las columnas en el PDF
        no afecte la clasificación.
        """
        sorted_headers = sorted(table.encabezados_normalizados)
        return "|".join(sorted_headers)

    def get_structure_columns(self, sheet_name: str) -> List[str]:
        """
        Retorna la unión de columnas registradas para una hoja de Excel en particular.
        """
        columns = []
        for signature, info in self.known_structures.items():
            if info["hoja"] == sheet_name:
                for col in info["columnas"]:
                    if col not in columns:
                        columns.append(col)
        return columns

    def classify(self, table: ExtractedTable) -> Tuple[str, bool]:
        """
        Clasifica la tabla dentro del catálogo conocido o crea una entrada nueva.
        Retorna una tupla (nombre_hoja, es_nueva_estructura).
        """
        # 1. Inferir tipo de datos predominante por columna
        num_cols = len(table.encabezados_normalizados)
        col_types = []
        for col_idx in range(num_cols):
            col_values = []
            for row in table.datos:
                if col_idx < len(row):
                    col_values.append(row[col_idx])
            col_types.append(infer_column_type(col_values))
        table.columnas_tipos = col_types

        # 2. Obtener la firma de la tabla
        signature = self._generate_signature(table)
        table.firma = signature

        # 3. Intento 1: Coincidencia exacta de firma en catálogo
        if signature in self.known_structures:
            struct_info = self.known_structures[signature]
            sheet_name = struct_info["hoja"]
            self._update_columns_union(signature, table.encabezados_normalizados)
            return sheet_name, False

        # 4. Intento 2: Coincidencia difusa (Fuzzy Match) usando RapidFuzz
        best_match_sig = None
        best_score = 0.0
        
        # Convertir delimitadores a espacios para análisis de tokens libres
        current_text = signature.replace("|", " ")
        
        for known_sig, info in self.known_structures.items():
            known_text = known_sig.replace("|", " ")
            # token_sort_ratio es inmune a permutaciones del orden de palabras
            score = fuzz.token_sort_ratio(current_text, known_text)
            
            # Penalización suave si el número de columnas difiere significativamente
            known_cols_count = len(info["columnas"])
            diff_cols = abs(num_cols - known_cols_count)
            if diff_cols > 0:
                # Penalizar un 5% por cada columna de diferencia
                score *= (1.0 - (0.05 * min(diff_cols, 4)))

            if score > best_score:
                best_score = score
                best_match_sig = known_sig

        # Validar si supera el umbral configurado
        if best_match_sig and best_score >= config.SIMILARITY_THRESHOLD:
            struct_info = self.known_structures[best_match_sig]
            sheet_name = struct_info["hoja"]
            logger.info(
                f"Coincidencia difusa encontrada para '{table.archivo_nombre}' (Pág. {table.pagina}): "
                f"'{signature}' se parece a '{best_match_sig}' con {best_score:.1f}% de similitud. "
                f"Asignando a la hoja {sheet_name}."
            )
            
            # Registrar la nueva firma directamente asociada a la hoja existente para búsquedas exactas futuras
            self.known_structures[signature] = {
                "hoja": sheet_name,
                "columnas": self._merge_columns(struct_info["columnas"], table.encabezados_normalizados)
            }
            config.save_known_structures(self.known_structures)
            return sheet_name, False

        # 5. Crear una nueva estructura si no hay coincidencia
        # Obtener el número de hojas únicas creadas hasta ahora
        unique_sheets = {info["hoja"] for info in self.known_structures.values()}
        new_sheet_idx = len(unique_sheets) + 1
        sheet_name = f"Hoja_{new_sheet_idx:03d}"
        
        self.known_structures[signature] = {
            "hoja": sheet_name,
            "columnas": table.encabezados_normalizados
        }
        config.save_known_structures(self.known_structures)
        logger.info(f"Nueva estructura detectada para '{table.archivo_nombre}' (Pág. {table.pagina}). Asignada a {sheet_name}.")
        return sheet_name, True

    def _update_columns_union(self, signature: str, new_cols: List[str]):
        """
        Actualiza el listado de columnas de la estructura para incluir nuevas columnas encontradas
        (unión que respeta el orden original).
        """
        struct_info = self.known_structures[signature]
        merged = self._merge_columns(struct_info["columnas"], new_cols)
        if len(merged) > len(struct_info["columnas"]):
            struct_info["columnas"] = merged
            config.save_known_structures(self.known_structures)

    def _merge_columns(self, existing_cols: List[str], new_cols: List[str]) -> List[str]:
        """
        Fusiona dos listas de columnas preservando el orden y evitando duplicados.
        """
        merged = list(existing_cols)
        for col in new_cols:
            if col not in merged:
                merged.append(col)
        return merged
