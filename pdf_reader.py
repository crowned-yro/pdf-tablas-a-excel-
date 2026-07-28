import os
import fitz  # PyMuPDF
import pandas as pd
from PIL import Image as PILImage
from typing import List, Optional
from img2table.document import Image as Img2TableImage
from img2table.ocr import RapidOCR

from models import ExtractedTable
from logger import get_logger
from utils import normalize_text, map_synonym
import config

logger = get_logger()

def extract_tables_from_file_visual(pdf_path: str, ocr_engine: Optional[RapidOCR] = None) -> List[ExtractedTable]:
    """
    Abre un archivo PDF, convierte cada página en una imagen de alta resolución (300 DPI) usando PyMuPDF,
    y extrae las tablas usando img2table y RapidOCR.
    Guarda los recortes de imagen de las tablas detectadas en la carpeta de salida para auditoría.
    """
    extracted_tables = []
    file_name = os.path.basename(pdf_path)
    pdf_base_name = os.path.splitext(file_name)[0]

    # Inicializar RapidOCR si no se provee uno (por ejemplo en tests unitarios)
    if ocr_engine is None:
        logger.info("Inicializando motor RapidOCR...")
        ocr_engine = RapidOCR()

    try:
        # Abrir el PDF usando PyMuPDF
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        logger.info(f"Abriendo visualmente '{file_name}' ({total_pages} páginas)...")

        for page_index, page in enumerate(doc, 1):
            # 1. Renderizar la página a una imagen PNG temporal
            page_image_path = os.path.join(config.EXTRACTED_IMAGES_DIR, f"{pdf_base_name}_pag_{page_index}_temp.png")
            
            try:
                # Renderizado de alta resolución
                pix = page.get_pixmap(dpi=config.DPI)
                pix.save(page_image_path)
            except Exception as e:
                logger.error(f"No se pudo renderizar la página {page_index} de '{file_name}': {e}")
                continue

            # 2. Cargar en img2table y extraer tablas
            try:
                img_doc = Img2TableImage(src=page_image_path)
                tables = img_doc.extract_tables(
                    ocr=ocr_engine,
                    implicit_rows=True,
                    implicit_columns=True,
                    borderless_tables=True,
                    min_confidence=config.OCR_MIN_CONFIDENCE
                )
            except Exception as e:
                logger.error(f"Error en extracción img2table en '{file_name}' (Pág. {page_index}): {e}")
                tables = []
                
            if not tables:
                # Eliminar la página temporal si no hay tablas
                if os.path.exists(page_image_path):
                    os.remove(page_image_path)
                continue

            # 3. Procesar las tablas encontradas
            logger.info(f"Pág. {page_index}: Se detectaron {len(tables)} tablas visualmente.")

            # Cargar imagen con PIL para poder recortar las tablas
            pil_img = PILImage.open(page_image_path)
            try:
                for table_index, table in enumerate(tables, 1):
                    df = table.df
                    if df is None or df.empty:
                        continue

                    # Recortar la tabla de la imagen de la página original
                    try:
                        bbox = table.bbox
                        table_crop = pil_img.crop((bbox.x1, bbox.y1, bbox.x2, bbox.y2))
                        crop_filename = f"{pdf_base_name}_pag_{page_index}_tab_{table_index}.png"
                        crop_path = os.path.join(config.EXTRACTED_IMAGES_DIR, crop_filename)
                        table_crop.save(crop_path)
                        logger.debug(f"Imagen de control de tabla guardada en: {crop_path}")
                    except Exception as e:
                        logger.warning(f"No se pudo guardar recorte de tabla {table_index} en pág. {page_index}: {e}")

                    raw_rows = df.values.tolist()

                    has_string_cols = all(isinstance(c, str) and not str(c).isdigit() for c in df.columns)

                    if has_string_cols:
                        headers = [str(c).strip() for c in df.columns]
                        data_rows = raw_rows
                    else:
                        if len(raw_rows) >= 1:
                            headers = [str(cell).strip() if cell is not None and not pd.isna(cell) else f"columna_{i+1}" for i, cell in enumerate(raw_rows[0])]
                            data_rows = raw_rows[1:]
                        else:
                            headers = [f"columna_{i+1}" for i in range(df.shape[1])]
                            data_rows = []

                    cleaned_data_rows = []
                    for row in data_rows:
                        cleaned_row = []
                        for cell in row:
                            if cell is None or pd.isna(cell):
                                cleaned_row.append("")
                            else:
                                cleaned_row.append(str(cell).strip())
                        if any(cell != "" for cell in cleaned_row):
                            cleaned_data_rows.append(cleaned_row)

                    normalized_headers = []
                    for h in headers:
                        norm = normalize_text(h)
                        if not norm:
                            norm = "columna"
                        mapped = map_synonym(norm)
                        normalized_headers.append(mapped)

                    table_obj = ExtractedTable(
                        archivo_ruta=pdf_path,
                        archivo_nombre=file_name,
                        pagina=page_index,
                        tabla_index=table_index,
                        encabezados_originales=headers,
                        encabezados_normalizados=normalized_headers,
                        datos=cleaned_data_rows
                    )

                    extracted_tables.append(table_obj)
            finally:
                pil_img.close()
                if os.path.exists(page_image_path):
                    os.remove(page_image_path)

        doc.close()
        logger.info(f"Finalizado visualmente '{file_name}': {len(extracted_tables)} tabla(s) extraída(s).")
        
    except Exception as e:
        logger.error(f"Error procesando visualmente '{file_name}': {e}", exc_info=True)

    return extracted_tables
