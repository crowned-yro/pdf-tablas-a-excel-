import os
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from typing import List
from models import ExtractedTable
from logger import get_logger

logger = get_logger()

def create_consolidated_excel(tables: List[ExtractedTable], classifier, output_path: str):
    """
    Consolida las tablas clasificadas en un único archivo Excel con formato premium.
    Cada grupo de estructura se guarda en una pestaña individual.
    """
    if not tables:
        logger.warning("No se encontraron tablas procesadas para consolidar en Excel.")
        return

    logger.info(f"Consolidando {len(tables)} tablas en el archivo Excel final...")

    # 1. Agrupar tablas por hoja según la asignación del clasificador
    tables_by_sheet = {}
    for table in tables:
        # Clasificar para asegurar que tenemos la hoja correcta
        sheet_name, _ = classifier.classify(table)
        if sheet_name not in tables_by_sheet:
            tables_by_sheet[sheet_name] = []
        tables_by_sheet[sheet_name].append(table)

    try:
        # Asegurar directorio de salida
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Escribir el Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            for sheet_name, table_list in sorted(tables_by_sheet.items()):
                # Obtener las columnas globales (unión) de esta hoja desde el clasificador
                sheet_columns = classifier.get_structure_columns(sheet_name)
                
                # Listado para acumular las filas alineadas
                all_rows = []
                for table in table_list:
                    for row_data in table.datos:
                        # Fila base con metadatos de trazabilidad
                        row_dict = {
                            "Archivo_Origen": table.archivo_nombre,
                            "Pagina_PDF": table.pagina,
                            "Tabla_Indice": table.tabla_index
                        }
                        
                        # Rellenar con los valores reales mapeados por columna normalizada
                        for col_idx, norm_header in enumerate(table.encabezados_normalizados):
                            if col_idx < len(row_data):
                                val = row_data[col_idx]
                                row_dict[norm_header] = val
                        
                        # Garantizar que existan todas las columnas de la hoja (relleno vacío si no existen en esta tabla)
                        for col in sheet_columns:
                            if col not in row_dict:
                                row_dict[col] = ""
                                
                        all_rows.append(row_dict)
                
                # Estructurar columnas finales: Metadatos primero, seguidos de las columnas dinámicas
                final_columns = ["Archivo_Origen", "Pagina_PDF", "Tabla_Indice"] + sheet_columns
                df = pd.DataFrame(all_rows, columns=final_columns)
                
                # Estandarizar visualmente los nombres de las columnas para el Excel
                pretty_columns = []
                for col in final_columns:
                    if col in ["Archivo_Origen", "Pagina_PDF", "Tabla_Indice"]:
                        pretty_columns.append(col.replace("_", " "))
                    else:
                        # Reemplazar guiones bajos y capitalizar primera letra de cada palabra
                        pretty_columns.append(col.replace("_", " ").title())
                
                df.columns = pretty_columns
                
                # Escribir hoja en Excel
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                # Obtener la hoja para aplicar diseño premium
                worksheet = writer.sheets[sheet_name]
                _apply_premium_styles(worksheet)
                
        logger.info(f"Consolidación exitosa. Archivo Excel guardado en: {output_path}")
        
    except Exception as e:
        logger.error(f"Error al escribir en Excel '{output_path}': {e}", exc_info=True)

def _apply_premium_styles(ws):
    """
    Aplica una plantilla de diseño moderno y legible a la hoja de cálculo.
    """
    # Paleta de colores premium (Azul Marino / Gris Claro)
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Segoe UI", size=10)
    
    # Bordes finos y discretos
    thin_border = Border(
        left=Side(style='thin', color='E0E0E0'),
        right=Side(style='thin', color='E0E0E0'),
        top=Side(style='thin', color='E0E0E0'),
        bottom=Side(style='thin', color='E0E0E0')
    )
    
    # Estructura de alineación
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center")
    right_align = Alignment(horizontal="right", vertical="center")

    # 1. Asegurar visualización de líneas de cuadrícula
    if ws.views.sheetView:
        ws.views.sheetView[0].showGridLines = True
    else:
        ws.sheet_view.showGridLines = True
        
    # 2. Congelar cabecera superior
    ws.freeze_panes = "A2"
    
    # 3. Estilo de cabeceras (Fila 1)
    ws.row_dimensions[1].height = 26
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center_align
        cell.border = thin_border
        
    # 4. Estilo de celdas de datos (Fila 2 en adelante)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
        for cell in row:
            cell.font = cell_font
            cell.border = thin_border
            
            val = cell.value
            header = ws.cell(row=1, column=cell.column).value or ""
            if isinstance(val, (int, float)):
                cell.alignment = right_align
            elif "pagina" in header.lower() or "tabla" in header.lower():
                cell.alignment = center_align
            else:
                cell.alignment = left_align

    # 5. Ajuste automático del ancho de columnas con límites
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        
        for cell in col:
            val_str = str(cell.value or '')
            # En caso de celdas con saltos de línea
            for line in val_str.split('\n'):
                if len(line) > max_len:
                    max_len = len(line)
                    
        # Ancho óptimo entre 12 y 45 caracteres para evitar deformaciones
        adjusted_width = min(max(max_len + 4, 12), 45)
        ws.column_dimensions[col_letter].width = adjusted_width
