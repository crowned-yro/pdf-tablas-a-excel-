# Lector PDF - Extractor Inteligente de Tablas

Herramienta con interfaz gráfica (Tkinter) y modo CLI para extraer tablas de archivos PDF usando OCR, clasificarlas automáticamente y consolidarlas en un archivo Excel.

## Características

- Lee archivos PDF y extrae tablas usando OCR (RapidOCR + img2table)
- Clasifica tablas por estructura de columnas con coincidencia exacta y difusa (RapidFuzz)
- Normaliza encabezados (sinónimos, tildes, mayúsculas)
- Genera un archivo Excel consolidado con formato profesional
- Interfaz gráfica y modo terminal
- Persistencia de estructuras conocidas entre ejecuciones

## Requisitos

- Python 3.10 o superior
- Tkinter (para la interfaz gráfica, `sudo pacman -S tk` en Arch/Omarchy)

## Instalación y uso rápido

```bash
# 1. Clonar el repositorio
git clone <repo-url>
cd LectorPDF

# 2. Crear entorno virtual
python -m venv .venv

# 3. Activar el entorno virtual
#    Linux/macOS:
source .venv/bin/activate
#    Windows (PowerShell):
# .venv\Scripts\Activate.ps1
#    Windows (cmd):
# .venv\Scripts\activate.bat

# 4. Instalar dependencias
pip install -r requirements.txt

# 5. Ejecutar la interfaz gráfica
python main.py
```

Si aparece un error de `libtk8.6.so` en Linux, instalá Tkinter con el gestor de paquetes:

```bash
# Arch Linux / Omarchy
sudo pacman -S tk
# Ubuntu / Debian
# sudo apt install python3-tk
```

## Uso

### Interfaz gráfica

```bash
source .venv/bin/activate
python main.py
```

### Línea de comandos

```bash
source .venv/bin/activate
python main.py --input carpeta_pdfs --output resultado.xlsx --threshold 85
```

Argumentos:
- `--input` — Carpeta con los archivos PDF (por defecto: `input_pdf/`)
- `--output` — Ruta del archivo Excel de salida (por defecto: `output/Resultado.xlsx`)
- `--threshold` — Umbral de similitud para clasificación difusa, de 50.0 a 100.0 (por defecto: 85.0)

### Generar PDFs de prueba

```bash
source .venv/bin/activate
python create_dummy_pdf.py
```

## Estructura del proyecto

```
LectorPDF/
├── main.py                 # Punto de entrada (GUI + CLI)
├── config.py               # Configuración y sinónimos
├── pdf_reader.py           # Extracción de tablas desde PDF
├── excel_manager.py        # Generación de Excel con formato
├── table_classifier.py     # Clasificación de tablas por estructura
├── models.py               # Modelo de datos (ExtractedTable)
├── utils.py                # Normalización y utilidades
├── logger.py               # Sistema de logging
├── create_dummy_pdf.py     # Script para generar PDFs de prueba
├── input_pdf/              # Carpeta para colocar los PDFs a procesar
├── output/                 # Resultados (Excel, imágenes, logs)
├── leeme papi.txt          # Notas originales
├── .venv/                  # Entorno virtual (no incluido en git)
└── .gitignore
```

## Notas

- Los PDFs se procesan página por página renderizándolos a imágenes a 300 DPI para el análisis visual
- Las tablas extraídas se guardan como imágenes de recorte en `output/extracted_images/` para auditoría
- Las estructuras de tablas conocidas se persisten en `output/known_structures.json`
- El proyecto fue migrado de Windows a Linux — los paths absolutos de Windows fueron reemplazados por rutas relativas

## Créditos

Proyecto original de [FEVIAK](https://github.com/feviak-wq).
