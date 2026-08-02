import os
import qrcode
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from config.db_config import DatabaseConnection

class PDFInvoiceEngine:
    @staticmethod
    def compile_pdf_invoice(invoice_number, output_dir="invoices"):
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        # Fetch operational schema records
        sale = DatabaseConnection.execute_query("SELECT * FROM sales WHERE invoice_number = %s", (invoice_number,))[0]
        customer = DatabaseConnection.execute_query("SELECT * FROM customers WHERE id = %s", (sale['customer_id'],))[0]
        items = DatabaseConnection.execute_query(
            """SELECT si.*, p.name, p.hsn_code FROM sale_items si 
               JOIN products p ON si.product_id = p.id WHERE si.sale_id = %s""", (sale['id'],)
        )
        company = DatabaseConnection.execute_query("SELECT * FROM company WHERE id = 1")[0]

        pdf_filename = os.path.join(output_dir, f"{invoice_number}.pdf")
        doc = SimpleDocTemplate(pdf_filename, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        story = []

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=22, textColor=colors.HexColor('#1A365D'))
        body_style = ParagraphStyle('DocBody', parent=styles['Normal'], fontName='Helvetica', fontSize=10, leading=14)
        bold_body = ParagraphStyle('DocBodyBold', parent=body_style, fontName='Helvetica-Bold')

        # Generate structural layouts via dynamic tables
        header_data = [
            [Paragraph(f"<b>{company['name']}</b><br/>{company['address']}<br/>GSTIN: {company['gstin']}<br/>Phone: {company['phone'] or 'N/A'}<br/>Email: {company['email']}", body_style),
             Paragraph("TAX INVOICE", title_style)]
        ]
        header_table = Table(header_data, colWidths=[350, 200])
        header_table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('ALIGN', (1,0), (1,0), 'RIGHT')]))
        story.append(header_table)
        story.append(Spacer(1, 15))

        # Metadata Layout Grid
        meta_data = [
            [Paragraph(f"<b>Bill To:</b><br/>{customer['name']}<br/>Phone: {customer['phone_number']}<br/>GSTIN: {customer['gst_number'] or 'N/A'}", body_style),
             Paragraph(f"<b>Invoice No:</b> {sale['invoice_number']}<br/><b>Date:</b> {sale['sale_date'].strftime('%Y-%m-%d %H:%M')}<br/><b>Payment Mode:</b> {sale['payment_mode']}", body_style)]
        ]
        meta_table = Table(meta_data, colWidths=[275, 275])
        meta_table.setStyle(TableStyle([('BOX', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')), ('PADDING', (0,0), (-1,-1), 8), ('VALIGN', (0,0), (-1,-1), 'TOP')]))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        # Line Items Grid Table Headers
        table_content = [["Item Description", "HSN", "Qty", "Rate", "Total"]]
        for i in items:
            line_subtotal = i['quantity'] * float(i['rate'])
            table_content.append([
                i['name'], i['hsn_code'] or '', str(i['quantity']), f"{i['rate']:.2f}", f"{line_subtotal:.2f}"
            ])

        # Financial Summary Rows appended
        gst_pct = float(items[0]['gst_percentage']) if items else 18.0
        cgst_lbl = f"CGST ({gst_pct/2.0:.1f}%):"
        sgst_lbl = f"SGST ({gst_pct/2.0:.1f}%):"
        cgst_val = float(sale['total_gst']) / 2.0
        sgst_val = float(sale['total_gst']) / 2.0

        table_content.append(["", "", "", "Sub-Total:", f"{sale['sub_total']:.2f}"])
        table_content.append(["", "", "", cgst_lbl, f"{cgst_val:.2f}"])
        table_content.append(["", "", "", sgst_lbl, f"{sgst_val:.2f}"])
        table_content.append(["", "", "", "Total GST:", f"{sale['total_gst']:.2f}"])
        table_content.append(["", "", "", "Discount:", f"{sale['discount_amount']:.2f}"])
        table_content.append(["", "", "", "Grand Total:", f"{sale['grand_total']:.2f}"])

        item_table = Table(table_content, colWidths=[260, 60, 50, 80, 102])
        item_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1A365D')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,0), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-7), 0.5, colors.HexColor('#E2E8F0')),
            ('FONTNAME', (0,-6), (-1,-1), 'Helvetica-Bold'),
            ('ALIGN', (-2,-6), (-1,-1), 'RIGHT'),
            ('PADDING', (0,0), (-1,-1), 6),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#F1F5F9'))
        ]))
        story.append(item_table)
        story.append(Spacer(1, 15))

        # Center aligned "Thank You, Visit Again!" banner
        thank_you_style = ParagraphStyle('ThankYou', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=12, leading=16, alignment=1, textColor=colors.HexColor('#10B981'))
        story.append(Paragraph("Thank You, Visit Again!", thank_you_style))
        story.append(Spacer(1, 15))

        # Dynamic Execution Signature Section & Decorative Legal Footnote Elements
        qr_path = os.path.join(output_dir, f"{invoice_number}_qr.png")
        qr_img = qrcode.make(f"Invoice:{sale['invoice_number']}|Total:{sale['grand_total']:.2f}|GSTIN:{company['gstin']}")
        qr_img.save(qr_path)

        footer_elements = [
            [RLImage(qr_path, width=70, height=70),
             Paragraph(f"<font size='8' color='#64748B'>{company['footer_note']}</font>", body_style),
             Paragraph("For, <b>" + company['name'] + "</b><br/><br/><br/><br/>Authorized Signatory", ParagraphStyle('RightText', parent=bold_body, alignment=2))]
        ]
        footer_table = Table(footer_elements, colWidths=[80, 260, 210])
        footer_table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'BOTTOM')]))
        story.append(footer_table)

        doc.build(story)
        
        # Cleanup temporary QR image file assets contextually
        if os.path.exists(qr_path):
            os.remove(qr_path)
            
        return pdf_filename