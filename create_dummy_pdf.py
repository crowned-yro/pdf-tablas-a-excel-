import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_pdfs():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(base_dir, "input_pdf")
    os.makedirs(input_dir, exist_ok=True)
    
    # 1. Crear factura.pdf
    pdf_path_1 = os.path.join(input_dir, "factura.pdf")
    doc1 = SimpleDocTemplate(pdf_path_1, pagesize=letter)
    story1 = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1F4E78'),
        spaceAfter=12
    )
    
    story1.append(Paragraph("Factura de Compra - Suministros", title_style))
    story1.append(Spacer(1, 10))
    story1.append(Paragraph("Detalle de los elementos adquiridos para el proyecto:", styles['Normal']))
    story1.append(Spacer(1, 15))
    
    # Tabla con líneas
    data1 = [
        ["Código", "Descripción", "Cantidad", "Unidad", "Precio"],
        ["PER-01", "Perno Hexagonal 1/2 pulgada", "150", "Uds", "1.50"],
        ["TUE-02", "Tuerca galvanizada 1/2", "300", "Uds", "0.75"],
        ["ARA-03", "Arandela plana acero", "500", "Uds", "0.20"],
    ]
    
    t1 = Table(data1)
    t1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E78')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F2F2F2')),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#D3D3D3')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
    ]))
    
    story1.append(t1)
    doc1.build(story1)
    print("Creado factura.pdf")

    # 2. Crear actividades.pdf
    pdf_path_2 = os.path.join(input_dir, "actividades.pdf")
    doc2 = SimpleDocTemplate(pdf_path_2, pagesize=letter)
    story2 = []
    
    story2.append(Paragraph("Cronograma de Actividades del Proyecto", title_style))
    story2.append(Spacer(1, 10))
    story2.append(Paragraph("Registro de actividades asignadas y fechas limite:", styles['Normal']))
    story2.append(Spacer(1, 15))
    
    data2 = [
        ["Item", "Actividad", "Responsable", "Fecha"],
        ["1", "Excavacion de cimientos", "Carlos Gomez", "2026-07-12"],
        ["2", "Vaciado de concreto", "Ana Martinez", "2026-07-15"],
        ["3", "Instalacion electrica", "Pedro Ruiz", "2026-07-20"],
    ]
    
    t2 = Table(data2)
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2C3E50')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#BDC3C7')),
    ]))
    story2.append(t2)
    doc2.build(story2)
    print("Creado actividades.pdf")

if __name__ == "__main__":
    create_pdfs()
