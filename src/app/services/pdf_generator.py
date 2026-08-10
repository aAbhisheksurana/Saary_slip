"""PDF generation for payslips using ReportLab Platypus."""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from typing import Dict, Any
from decimal import Decimal
import logging
from PIL import Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)


def format_indian_currency(amount) -> str:
    """
    Format a number into Indian currency format (e.g. 100000 -> 1,00,000, 2300 -> 2,300).
    """
    try:
        val = int(round(float(amount)))
        is_negative = val < 0
        val = abs(val)
        
        s = str(val)
        if len(s) <= 3:
            res = s
        else:
            last_three = s[-3:]
            remaining = s[:-3]
            pairs = []
            while len(remaining) > 2:
                pairs.append(remaining[-2:])
                remaining = remaining[:-2]
            if remaining:
                pairs.append(remaining)
            pairs.reverse()
            res = ",".join(pairs) + "," + last_three
            
        if is_negative:
            res = "-" + res
        return res
    except Exception:
        return str(amount)


class PDFGenerator:
    """Generates payslip PDFs using ReportLab Platypus."""

    def __init__(self, config=None):
        """
        Initialize PDF generator.

        Args:
            config: Configuration object with PDF settings
        """
        self.config = config
        self.pagesize = A4
        self.width, self.height = self.pagesize
        self.margin = 0.5 * inch
        
        # Register custom fonts
        font_path = Path(__file__).parent.parent.parent / "assets" / "fonts" / "ArialRoundedMTBold.ttf"
        font_registered = False
        if font_path.exists():
            try:
                pdfmetrics.registerFont(TTFont('ArialRoundedMTBold', str(font_path)))
                font_registered = True
            except Exception as e:
                logger.error(f"Failed to register custom font at {font_path}: {e}")
        else:
            logger.warning(f"Custom font not found at {font_path}")
            
        gothic_font_path = Path(__file__).parent.parent.parent / "assets" / "fonts" / "CenturyGothic.ttf"
        gothic_font_registered = False
        if gothic_font_path.exists():
            try:
                pdfmetrics.registerFont(TTFont('CenturyGothic', str(gothic_font_path)))
                gothic_font_registered = True
            except Exception as e:
                logger.error(f"Failed to register CenturyGothic font at {gothic_font_path}: {e}")
        else:
            logger.warning(f"CenturyGothic font not found at {gothic_font_path}")
        
        # We will use standard fonts for platypus
        self.styles = getSampleStyleSheet()
        self.center_style = ParagraphStyle(
            'Center',
            parent=self.styles['Normal'],
            alignment=1, # TA_CENTER
            fontName='CenturyGothic' if gothic_font_registered else 'Helvetica',
            fontSize=10,
            spaceAfter=2,
            spaceBefore=2
        )
        self.center_bold_style = ParagraphStyle(
            'CenterBold',
            parent=self.center_style,
            fontName='Helvetica-Bold',
        )
        self.firm_name_style = ParagraphStyle(
            'FirmName',
            parent=self.styles['Heading2'],
            alignment=1,
            fontName='ArialRoundedMTBold' if font_registered else 'Helvetica-Bold',
            fontSize=16,
            spaceAfter=4,
            textColor=colors.black
        )
        self.firm_address_style = ParagraphStyle(
            'FirmAddress',
            parent=self.center_style,
            fontName='ArialRoundedMTBold' if font_registered else 'Helvetica',
        )
        self.normal_style = ParagraphStyle(
            'NormalStyle',
            parent=self.styles['Normal'],
            fontName='CenturyGothic' if gothic_font_registered else 'Helvetica',
            fontSize=9
        )
        self.bold_style = ParagraphStyle(
            'BoldStyle',
            parent=self.normal_style,
            fontName='Helvetica-Bold'
        )
        self.right_style = ParagraphStyle(
            'RightStyle',
            parent=self.normal_style,
            alignment=2 # TA_RIGHT
        )
        self.right_bold_style = ParagraphStyle(
            'RightBoldStyle',
            parent=self.right_style,
            fontName='Helvetica-Bold'
        )

        # Compact Styles for 2-up printing
        self.center_style_compact = ParagraphStyle(
            'CenterCompact',
            parent=self.styles['Normal'],
            alignment=1,
            fontName='CenturyGothic' if gothic_font_registered else 'Helvetica',
            fontSize=9,
            spaceAfter=1,
            spaceBefore=1
        )
        self.center_bold_style_compact = ParagraphStyle(
            'CenterBoldCompact',
            parent=self.center_style_compact,
            fontName='Helvetica-Bold',
        )
        self.firm_name_style_compact = ParagraphStyle(
            'FirmNameCompact',
            parent=self.styles['Heading2'],
            alignment=1,
            fontName='ArialRoundedMTBold' if font_registered else 'Helvetica-Bold',
            fontSize=13,
            spaceAfter=2,
            textColor=colors.black
        )
        self.firm_address_style_compact = ParagraphStyle(
            'FirmAddressCompact',
            parent=self.center_style_compact,
            fontName='ArialRoundedMTBold' if font_registered else 'Helvetica',
            fontSize=9,
        )
        self.normal_style_compact = ParagraphStyle(
            'NormalStyleCompact',
            parent=self.styles['Normal'],
            fontName='CenturyGothic' if gothic_font_registered else 'Helvetica',
            fontSize=8.5
        )
        self.bold_style_compact = ParagraphStyle(
            'BoldStyleCompact',
            parent=self.normal_style_compact,
            fontName='Helvetica-Bold'
        )
        self.right_style_compact = ParagraphStyle(
            'RightStyleCompact',
            parent=self.normal_style_compact,
            alignment=2
        )
        self.right_bold_style_compact = ParagraphStyle(
            'RightBoldStyleCompact',
            parent=self.right_style_compact,
            fontName='Helvetica-Bold'
        )

    def generate_payslip(
        self,
        firm_data: Dict[str, Any],
        employee_data: Dict[str, Any],
        payslip_data: Dict[str, Any],
        output_path: Path,
    ) -> bool:
        """
        Generate a payslip PDF.

        Args:
            firm_data: Firm details dict
            employee_data: Employee details dict
            payslip_data: Payslip data including amounts and line items
            output_path: Path where PDF should be saved

        Returns:
            True if successful, False otherwise
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=self.pagesize,
                rightMargin=self.margin,
                leftMargin=self.margin,
                topMargin=self.margin,
                bottomMargin=self.margin,
            )
            
            elements = self.get_payslip_elements(firm_data, employee_data, payslip_data, compact=False)
            
            doc.build(elements)
            logger.info(f"Payslip generated successfully at {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error generating payslip PDF: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_payslip_elements(
        self,
        firm_data: Dict[str, Any],
        employee_data: Dict[str, Any],
        payslip_data: Dict[str, Any],
        compact: bool = False,
    ) -> list:
        """
        Get ReportLab elements for a single payslip.
        """
        # Select styles and dimensions based on compact flag
        if compact:
            s_center = self.center_style_compact
            s_center_bold = self.center_bold_style_compact
            s_firm_name = self.firm_name_style_compact
            s_firm_address = self.firm_address_style_compact
            s_normal = self.normal_style_compact
            s_bold = self.bold_style_compact
            s_right = self.right_style_compact
            s_right_bold = self.right_bold_style_compact
            logo_height = 0.52 * inch
            pad1, pad2, pad3, pad4, pad5, pad6 = 6, 5, 4, 4, 4, 6
            sig_breaks = "<br/><br/><br/>"
            adv_breaks = "<br/><br/>"
        else:
            s_center = self.center_style
            s_center_bold = self.center_bold_style
            s_firm_name = self.firm_name_style
            s_firm_address = self.firm_address_style
            s_normal = self.normal_style
            s_bold = self.bold_style
            s_right = self.right_style
            s_right_bold = self.right_bold_style
            logo_height = 0.6 * inch
            pad1, pad2, pad3, pad4, pad5, pad6 = 8, 6, 4, 4, 4, 8
            sig_breaks = "<br/><br/><br/><br/>"
            adv_breaks = "<br/><br/>"

        elements = []
        
        margin = 10 if compact else self.margin
        avail_width = self.width - 2 * margin
        
        # --- TABLE 1: HEADER (Firm Details & Logo) ---
        firm_text = []
        firm_name = firm_data.get("name", "")
        # We add an underline tag to firm name to match the style closely
        firm_text.append(Paragraph(f"<u>{firm_name}</u>", s_firm_name))
        
        if firm_data.get("address"):
            firm_text.append(Paragraph(firm_data["address"], s_firm_address))

        # Contact & Department info in Table format
        contact_pairs = []
        if firm_data.get("phone"):
            contact_pairs.append(("Contact", firm_data["phone"]))
        if firm_data.get("website"):
            contact_pairs.append(("Website", firm_data["website"]))
        if firm_data.get("hr_contact"):
            contact_pairs.append(("HR Contact", firm_data["hr_contact"]))
        if firm_data.get("accounts_contact"):
            contact_pairs.append(("Accounts Dept", firm_data["accounts_contact"]))

        if contact_pairs:
            firm_text.append(Spacer(1, 4))
            table_data = []
            row = []
            for label, val in contact_pairs:
                p = Paragraph(f"<b>{label}:</b> {val}", s_center)
                row.append(p)
                if len(row) == 2:
                    table_data.append(row)
                    row = []
            if row:
                row.append(Paragraph("", s_center))
                table_data.append(row)

            sub_width = avail_width * 0.75 - 16
            contact_table = Table(table_data, colWidths=[sub_width * 0.5, sub_width * 0.5])
            contact_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ]))
            firm_text.append(contact_table)
        
        # Right cell: Logo and "(R) ASKIN SOFTECH"
        logo_elem = []
        if firm_data.get("logo_path") and Path(firm_data["logo_path"]).exists():
            try:
                img = RLImage(firm_data["logo_path"])
                # scale image down
                aspect = img.imageWidth / float(img.imageHeight)
                img.drawHeight = logo_height
                img.drawWidth = img.drawHeight * aspect
                logo_elem.append(img)
            except Exception as e:
                logger.warning(f"Could not load logo for platypus: {e}")
        
        # Even if logo fails, we can add the right side text if needed, 
        # but we'll just put the logo element
        
        t1_data = [[firm_text, logo_elem]]
        t1_widths = [avail_width * 0.75, avail_width * 0.25]
        t1 = Table(t1_data, colWidths=t1_widths)
        t1.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad1),
            ('TOPPADDING', (0, 0), (-1, -1), pad1),
        ]))
        elements.append(t1)
        
        # --- TABLE 2: PAYSLIP / PAYMENT ADVICE TITLE ---
        month_year = payslip_data.get("month_year", "")
        emp_type_str = str(employee_data.get("employee_type", "")).strip().lower()
        is_freelancer = emp_type_str in ("freelancer", "contractor")
        is_intern = emp_type_str == "intern"

        if is_freelancer:
            title_text = f"Payment Advice for the month of {month_year}"
            right_sub_text = "Category: Freelancer"
        elif is_intern:
            title_text = f"Stipend Slip for the month of {month_year}"
            right_sub_text = "Category: Intern"
        else:
            title_text = f"Pay Slip for the month of {month_year}"
            tax_regime = employee_data.get("tax_regime", "Old")
            right_sub_text = f"Tax regime Opted: {tax_regime}"

        title_p = Paragraph(title_text, s_center_bold)
        tax_regime_p = Paragraph(right_sub_text, s_normal)

        t2 = Table([[title_p, tax_regime_p]], colWidths=[avail_width * 0.65, avail_width * 0.35])
        t2.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad2),
            ('TOPPADDING', (0, 0), (-1, -1), pad2),
        ]))
        elements.append(t2)

        # --- TABLE 3: EMPLOYEE DETAILS ---
        name_label = "Name of Professional:" if is_freelancer else "Name of Employee:"
        name_p = Paragraph(employee_data.get("name", ""), s_center)
        desig_p = Paragraph(employee_data.get("designation", ""), s_center)
        pan_p = Paragraph(employee_data.get("pan_number", ""), s_center)

        gstin_val = employee_data.get("gst_number") or firm_data.get("gst_number") or ""
        right_label = "GSTIN / PAN:" if is_freelancer and gstin_val else "Grade:"
        right_val_p = Paragraph(gstin_val if is_freelancer and gstin_val else (employee_data.get("grade", "") or ""), s_center)

        t3_data = [
            [Paragraph(name_label, s_normal), name_p, Paragraph("PAN:", s_normal), pan_p],
            [Paragraph("Designation:", s_normal), desig_p, Paragraph(right_label, s_normal), right_val_p],
        ]

        total_wd = str(payslip_data.get("total_working_days", "") or "").strip()
        days_w = str(payslip_data.get("days_worked", "") or "").strip()

        if total_wd or days_w:
            t3_data.append([
                Paragraph("Total Working Days:", s_normal),
                Paragraph(total_wd if total_wd else "-", s_center),
                Paragraph("Days Worked:", s_normal),
                Paragraph(days_w if days_w else "-", s_center)
            ])

        t3_widths = [avail_width * 0.25, avail_width * 0.25, avail_width * 0.25, avail_width * 0.25]
        t3 = Table(t3_data, colWidths=t3_widths)
        t3.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad3),
            ('TOPPADDING', (0, 0), (-1, -1), pad3),
        ]))
        elements.append(t3)
        
        # --- TABLE 4: INCOME / DEDUCTIONS HEADERS ---
        t4_data = [
            [Paragraph("Income Details (All in INR) :", s_normal), Paragraph("Deductions (All in INR) :", s_normal)]
        ]
        t4_widths = [avail_width * 0.5, avail_width * 0.5]
        t4 = Table(t4_data, colWidths=t4_widths)
        t4.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad4),
            ('TOPPADDING', (0, 0), (-1, -1), pad4),
        ]))
        elements.append(t4)
        
        # --- TABLE 5: SALARY PARTICULARS ---
        allowances = payslip_data.get("allowances", {})
        deductions = payslip_data.get("deductions", {})
        
        base_item_name = "Academic Allowance" if is_intern else ("Base Fee" if is_freelancer else "Basic Pay")
        filtered_allowances = {k: v for k, v in allowances.items() if k not in (base_item_name, "HRA")}

        # Prepend main stipend/base pay item to the Earnings column
        allowance_items = [(base_item_name, payslip_data.get("basic_pay", 0))] + list(filtered_allowances.items())
        deduction_items = list(deductions.items())
        max_rows = max(len(allowance_items), len(deduction_items), 5) # Minimum 5 rows to make it look like a table
        
        t5_data = [
            [Paragraph("Particulars", s_center), Paragraph("Amount", s_center), 
             Paragraph("Particulars", s_center), Paragraph("Amount", s_center)]
        ]
        
        for i in range(max_rows):
            a_name = allowance_items[i][0] if i < len(allowance_items) else ""
            a_amt = format_indian_currency(allowance_items[i][1]) if i < len(allowance_items) else ""
            
            d_name = deduction_items[i][0] if i < len(deduction_items) else ""
            d_amt = format_indian_currency(deduction_items[i][1]) if i < len(deduction_items) else ""
            
            t5_data.append([
                Paragraph(a_name, s_normal), 
                Paragraph(a_amt, s_right), 
                Paragraph(d_name, s_normal), 
                Paragraph(d_amt, s_right)
            ])
            
        # Totals
        gross_pay = payslip_data.get("gross_pay", 0)
        total_deductions = payslip_data.get("total_deductions", 0)
        
        t5_data.append([
            Paragraph("Total", s_right_bold),
            Paragraph(format_indian_currency(gross_pay), s_right_bold),
            Paragraph("Total", s_right_bold),
            Paragraph(format_indian_currency(total_deductions), s_right_bold)
        ])
        
        # Net Payable
        net_pay = payslip_data.get("net_pay", 0)
        net_pay_text = f"Net Payable : {format_indian_currency(net_pay)}"
        t5_data.append([
            Paragraph(net_pay_text, s_center_bold),
            "", "", ""
        ])
        
        t5_widths = [avail_width * 0.35, avail_width * 0.15, avail_width * 0.35, avail_width * 0.15]
        t5 = Table(t5_data, colWidths=t5_widths)
        
        t5_style_refined = TableStyle([
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            # vertical lines
            ('LINEBEFORE', (1, 0), (1, -2), 1, colors.black),
            ('LINEBEFORE', (2, 0), (2, -2), 1, colors.black),
            ('LINEBEFORE', (3, 0), (3, -2), 1, colors.black),
            # horizontal lines
            ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
            ('LINEABOVE', (0, -2), (-1, -2), 1, colors.black),
            ('LINEABOVE', (0, -1), (-1, -1), 1, colors.black),
            ('SPAN', (0, -1), (3, -1)),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad5),
            ('TOPPADDING', (0, 0), (-1, -1), pad5),
        ])
        
        t5.setStyle(t5_style_refined)
        elements.append(t5)
        
        # --- TABLE 6: FOOTER ---
        gross_pay_words = payslip_data.get("gross_pay_words", "")
        total_deductions_words = payslip_data.get("total_deductions_words", "")
        net_pay_words = payslip_data.get("net_pay_words", "")
        
        words_text = (
            f"Gross Payable (in words): {gross_pay_words}<br/>"
            f"Total Deduction (in words): {total_deductions_words}<br/>"
            f"Net Payable (in words): {net_pay_words}"
        )
        
        adv_ded = payslip_data.get("advance_deduction", 0)
        adv_bal = payslip_data.get("advance_balance", 0)
        if adv_ded > 0 or adv_bal > 0 or payslip_data.get("previous_advance", 0) > 0:
            words_text += f"{adv_breaks}Advance {format_indian_currency(adv_ded)} Deduction Balance {format_indian_currency(adv_bal)}"
        words_p = Paragraph(words_text, s_normal)
        
        sign_text = f"For {firm_name}{sig_breaks}Proprietor"
        sign_p = Paragraph(sign_text, s_center)
        
        t6_data = [[words_p, sign_p]]
        t6_widths = [avail_width * 0.6, avail_width * 0.4]
        t6 = Table(t6_data, colWidths=t6_widths)
        t6.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), pad6),
            ('TOPPADDING', (0, 0), (-1, -1), pad6),
        ]))
        elements.append(t6)

        return elements

    def generate_batch_print_pdf(
        self,
        payslips_list: list,
        output_path: Path,
    ) -> bool:
        """
        Generate a batched PDF with 2 payslips per page.
        
        Args:
            payslips_list: List of dicts containing firm_data, employee_data, payslip_data
            output_path: Output PDF path
        """
        try:
            from reportlab.platypus import PageBreak, HRFlowable
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            margin_x = 10
            margin_y = 15
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=self.pagesize,
                rightMargin=margin_x,
                leftMargin=margin_x,
                topMargin=margin_y,
                bottomMargin=margin_y,
            )
            
            elements = []
            
            for i in range(0, len(payslips_list), 2):
                # Top payslip
                data1 = payslips_list[i]
                elements.extend(self.get_payslip_elements(
                    data1["firm_data"], data1["employee_data"], data1["payslip_data"], compact=True
                ))
                
                # Bottom payslip (if exists)
                if i + 1 < len(payslips_list):
                    # Add cut line spacer
                    elements.append(Spacer(1, 12))
                    elements.append(HRFlowable(width="100%", thickness=1, lineCap='round', color=colors.gray, dash=[2, 4]))
                    elements.append(Spacer(1, 12))
                    
                    data2 = payslips_list[i+1]
                    elements.extend(self.get_payslip_elements(
                        data2["firm_data"], data2["employee_data"], data2["payslip_data"], compact=True
                    ))
                
                # Add page break after every pair
                elements.append(PageBreak())
                
            doc.build(elements)
            return True
        except Exception as e:
            logger.error(f"Error generating batch PDF: {e}")
            import traceback
            traceback.print_exc()
            return False

    def generate_payment_advice(
        self,
        firm_data: Dict[str, Any],
        party_data: Dict[str, Any],
        payment_data: Dict[str, Any],
        output_path: Path,
    ) -> bool:
        """
        Generate a Payment Advice PDF for a Freelancer, Supplier, or Landlord.

        Args:
            firm_data: Firm details dict (includes bank_details)
            party_data: Non-employee party details dict
            payment_data: Calculated fees, GST, TDS, Bank and UTR details
            output_path: Output PDF path

        Returns:
            True if successful, False otherwise
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=self.pagesize,
                rightMargin=self.margin,
                leftMargin=self.margin,
                topMargin=self.margin,
                bottomMargin=self.margin,
            )
            elements = self.get_payment_advice_elements(firm_data, party_data, payment_data)
            doc.build(elements)
            logger.info(f"Payment Advice PDF generated successfully at {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error generating payment advice PDF: {e}")
            import traceback
            traceback.print_exc()
            return False

    def get_payment_advice_elements(
        self,
        firm_data: Dict[str, Any],
        party_data: Dict[str, Any],
        payment_data: Dict[str, Any],
    ) -> list:
        """
        Get ReportLab elements for a Payment Advice document.
        """
        from app.services.calculation_engine import CalculationEngine

        s_center = self.center_style
        s_center_bold = self.center_bold_style
        s_firm_name = self.firm_name_style
        s_firm_address = self.firm_address_style
        s_normal = self.normal_style
        s_bold = self.bold_style
        s_right = self.right_style
        s_right_bold = self.right_bold_style
        logo_height = 0.6 * inch

        elements = []
        avail_width = self.width - 2 * self.margin

        # --- TABLE 1: HEADER (Firm Details & Logo) ---
        firm_text = []
        firm_name = firm_data.get("name", "")
        firm_text.append(Paragraph(f"<u>{firm_name}</u>", s_firm_name))

        if firm_data.get("address"):
            firm_text.append(Paragraph(firm_data["address"], s_firm_address))

        contact_pairs = []
        if firm_data.get("phone"):
            contact_pairs.append(("Contact", firm_data["phone"]))
        if firm_data.get("email"):
            contact_pairs.append(("Email", firm_data["email"]))
        if firm_data.get("gst_number"):
            contact_pairs.append(("Firm GSTIN", firm_data["gst_number"]))
        if firm_data.get("pan_number"):
            contact_pairs.append(("Firm PAN", firm_data["pan_number"]))

        if contact_pairs:
            firm_text.append(Spacer(1, 4))
            table_data = []
            row = []
            for label, val in contact_pairs:
                row.append(Paragraph(f"<b>{label}:</b> {val}", s_center))
                if len(row) == 2:
                    table_data.append(row)
                    row = []
            if row:
                row.append(Paragraph("", s_center))
                table_data.append(row)

            sub_width = avail_width * 0.75 - 16
            contact_table = Table(table_data, colWidths=[sub_width * 0.5, sub_width * 0.5])
            contact_table.setStyle(TableStyle([
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            firm_text.append(contact_table)

        logo_elem = []
        if firm_data.get("logo_path") and Path(firm_data["logo_path"]).exists():
            try:
                img = RLImage(firm_data["logo_path"])
                aspect = img.imageWidth / float(img.imageHeight)
                img.drawHeight = logo_height
                img.drawWidth = img.drawHeight * aspect
                logo_elem.append(img)
            except Exception as e:
                logger.warning(f"Could not load logo: {e}")

        t1_data = [[firm_text, logo_elem]]
        t1 = Table(t1_data, colWidths=[avail_width * 0.75, avail_width * 0.25])
        t1.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (1, 0), (1, 0), 'CENTER'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(t1)

        # --- TABLE 2: TITLE BAR ---
        month_year = payment_data.get("month_year", "")
        title_p = Paragraph(f"PAYMENT ADVICE VOUCHER - {month_year.upper()}", s_center_bold)
        party_type = party_data.get("employee_type", "Freelancer")
        party_type_str = party_type.value if hasattr(party_type, 'value') else str(party_type)
        cat_p = Paragraph(f"Category: <b>{party_type_str}</b>", s_right)

        t2 = Table([[title_p, cat_p]], colWidths=[avail_width * 0.65, avail_width * 0.35])
        t2.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(t2)

        # --- TABLE 3: PARTY & INVOICE DETAILS BOX ---
        party_name = party_data.get("name", "")
        designation = party_data.get("designation", "")
        pan = party_data.get("pan_number", "") or "N/A"
        gstin = party_data.get("gst_number", "") or "N/A"
        state = party_data.get("state", "") or "N/A"

        party_address = payment_data.get("party_address", "") or party_data.get("address", "") or "N/A"
        invoice_no = payment_data.get("invoice_number", "") or "N/A"

        inv_period = (payment_data.get("invoice_period", "") or "").strip() or month_year
        inv_for = (payment_data.get("invoice_for", "") or "").strip() or designation or "Professional Services"

        t3_data = [
            [
                Paragraph(f"<b>Paid To (Party Name):</b> {party_name}", s_normal),
                Paragraph(f"<b>Profession / Service:</b> {designation or 'N/A'}", s_normal)
            ],
            [
                Paragraph(f"<b>Address:</b> {party_address}", s_normal),
                Paragraph(f"<b>State / Location:</b> {state}", s_normal)
            ],
            [
                Paragraph(f"<b>Party PAN:</b> {pan} | <b>GSTIN:</b> {gstin}", s_normal),
                Paragraph(f"<b>Invoice No.:</b> {invoice_no}", s_normal)
            ],
            [
                Paragraph(f"<b>Invoice Period :</b> {inv_period}", s_normal),
                Paragraph(f"<b>Invoice For :</b> {inv_for}", s_normal)
            ]
        ]
        t3 = Table(t3_data, colWidths=[avail_width * 0.55, avail_width * 0.45])
        t3.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor("#FAFAFA")),
        ]))
        elements.append(t3)

        # --- TABLE 4: FINANCIAL PARTICULARS TABLE ---
        t4_data = [
            [Paragraph("Particulars", s_bold), Paragraph("Amount (in INR)", s_right_bold)]
        ]

        taxable_val = Decimal(str(payment_data.get("taxable_value", 0)))
        cgst = Decimal(str(payment_data.get("cgst", 0)))
        sgst = Decimal(str(payment_data.get("sgst", 0)))
        igst = Decimal(str(payment_data.get("igst", 0)))
        gst_amt = Decimal(str(payment_data.get("gst_amount", 0)))
        gst_rate = Decimal(str(payment_data.get("gst_rate", 0)))

        sub_total_a = Decimal(str(payment_data.get("sub_total_a", taxable_val + gst_amt)))

        reimbursements = Decimal(str(payment_data.get("reimbursements", 0)))
        reimbursement_desc = payment_data.get("reimbursement_desc", "")

        sub_total_b = Decimal(str(payment_data.get("sub_total_b", sub_total_a + reimbursements)))

        tds_amt = Decimal(str(payment_data.get("tds_amount", 0)))
        tds_rate = Decimal(str(payment_data.get("tds_rate", 0)))
        tds_sec = payment_data.get("tds_section", "194J")

        advances = Decimal(str(payment_data.get("advances", 0)))
        advance_desc = payment_data.get("advance_desc", "")

        net_pay = Decimal(str(payment_data.get("net_pay", 0)))

        # 1. Basic Amount
        base_desc = "Rent Amount" if party_type_str.lower() == "landlord" else "Basic Amount"
        t4_data.append([Paragraph(base_desc, s_normal), Paragraph(format_indian_currency(taxable_val), s_right)])

        # 2. Add: GST Breakdown (Explicit CGST/SGST or IGST rows)
        if igst > 0:
            t4_data.append([Paragraph(f"Add: IGST ({gst_rate:.0f}%)", s_normal), Paragraph(format_indian_currency(igst), s_right)])
        elif cgst > 0 or sgst > 0:
            half_rate = gst_rate / Decimal("2")
            t4_data.append([Paragraph(f"Add: CGST ({half_rate:.1f}%)", s_normal), Paragraph(format_indian_currency(cgst), s_right)])
            t4_data.append([Paragraph(f"Add: SGST ({half_rate:.1f}%)", s_normal), Paragraph(format_indian_currency(sgst), s_right)])
        elif gst_amt > 0:
            t4_data.append([Paragraph(f"Add: GST ({gst_rate:.0f}%)", s_normal), Paragraph(format_indian_currency(gst_amt), s_right)])

        # Sub Total A
        t4_data.append([Paragraph("<b>Sub Total A</b>", s_right_bold), Paragraph(f"<b>{format_indian_currency(sub_total_a)}</b>", s_right_bold)])

        # 3. Add: Reimbursement of Expenses
        reimb_label = "Add:<br/>Reimbursement of Expenses"
        if reimbursement_desc:
            reimb_label += f"<br/><i>(Details : {reimbursement_desc})</i>"
        else:
            reimb_label += "<br/><i>(Details : ____)</i>"

        reimb_val_str = format_indian_currency(reimbursements) if reimbursements > 0 else "-"
        t4_data.append([Paragraph(reimb_label, s_normal), Paragraph(reimb_val_str, s_right)])

        # Sub Total B
        t4_data.append([Paragraph("<b>Sub Total B</b>", s_right_bold), Paragraph(f"<b>{format_indian_currency(sub_total_b)}</b>", s_right_bold)])

        # 4. Less: TDS
        tds_label = f"Less:<br/>TDS<br/><i>(Details : TDS deducted @ {tds_rate:.1f}% on Basic Amount)</i>"
        tds_val_str = f"-{format_indian_currency(tds_amt)}" if tds_amt > 0 else "-"
        t4_data.append([Paragraph(tds_label, s_normal), Paragraph(tds_val_str, s_right)])

        # 5. Advances
        adv_label = "Advances"
        if advance_desc:
            adv_label += f"<br/><i>(Details of Advances: {advance_desc})</i>"
        else:
            adv_label += "<br/><i>(Details of Advances: ____)</i>"

        adv_val_str = f"-{format_indian_currency(advances)}" if advances > 0 else "-"
        t4_data.append([Paragraph(adv_label, s_normal), Paragraph(adv_val_str, s_right)])

        # Net Amount Payable
        t4_data.append([Paragraph("<b>Net Amount Payable</b>", s_right_bold), Paragraph(f"<b>{format_indian_currency(net_pay)}</b>", s_right_bold)])

        t4 = Table(t4_data, colWidths=[avail_width * 0.7, avail_width * 0.3])
        t4.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('LINEBELOW', (0, 0), (-1, 0), 1.5, colors.black),
            ('LINEABOVE', (0, -1), (-1, -1), 1.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(t4)

        # --- TABLE 5: PAYMENT & BANK TRANSFER DETAILS (PLACED NICHE / BELOW PARTICULARS) ---
        payment_mode = payment_data.get("payment_mode", "NEFT")
        utr_no = (payment_data.get("utr_number", "") or "").strip()
        payment_date = payment_data.get("payment_date", "") or datetime.now().strftime("%d-%m-%Y")

        firm_bank = payment_data.get("firm_bank", {}) or {}
        bank_name = (firm_bank.get("bank_name", "") or "").strip()
        ac_no = (firm_bank.get("account_number", "") or "").strip()
        ifsc = (firm_bank.get("ifsc", "") or "").strip()

        if bank_name:
            details_list = []
            if ac_no:
                details_list.append(f"A/C: {ac_no}")
            if ifsc:
                details_list.append(f"IFSC: {ifsc}")
            firm_bank_str = f"{bank_name} ({', '.join(details_list)})" if details_list else bank_name
        else:
            firm_bank_str = "-"

        p_acc_holder = (party_data.get("account_holder_name", "") or "").strip()
        p_bank_name = (party_data.get("bank_name", "") or "").strip()
        p_ac_no = (party_data.get("account_number", "") or "").strip()
        p_ifsc = (party_data.get("ifsc_code", "") or "").strip()

        if p_acc_holder or p_bank_name or p_ac_no:
            p_details = []
            if p_ac_no:
                p_details.append(f"A/C: {p_ac_no}")
            if p_ifsc:
                p_details.append(f"IFSC: {p_ifsc}")
            
            header_title = f"{p_acc_holder} - {p_bank_name}" if (p_acc_holder and p_bank_name) else (p_acc_holder or p_bank_name)
            party_bank_str = f"{header_title} ({', '.join(p_details)})" if p_details else header_title
        else:
            party_bank_str = "-"

        t5_data = [
            [Paragraph("<b>PAYMENT & BANK TRANSFER DETAILS</b>", s_center_bold), Paragraph("", s_normal)],
            [
                Paragraph(f"<b>Payment Mode:</b> {payment_mode}", s_normal),
                Paragraph(f"<b>Payment Date:</b> {payment_date}", s_normal)
            ],
            [
                Paragraph(f"<b>Paid From (Firm Bank):</b> {firm_bank_str}", s_normal),
                Paragraph(f"<b>Beneficiary (Party Bank):</b> {party_bank_str}", s_normal)
            ],
        ]
        t5 = Table(t5_data, colWidths=[avail_width * 0.5, avail_width * 0.5])
        t5.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('SPAN', (0, 0), (1, 0)),
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#F0F0F0")),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(t5)

        # --- TABLE 6: DECLARATION & SIGNATURES ---
        words_text = CalculationEngine.convert_to_words(Decimal(str(net_pay)))
        declaration_text = payment_data.get("declaration", "").strip()
        if not declaration_text:
            declaration_text = (
                "We hereby declare that the particulars given above are true and correct. "
                "The payment has been processed towards full and final settlement of the specified invoice/service."
            )

        dec_html = f"<b>Net Amount in Words:</b> {words_text}<br/><br/><b>Declaration:</b><br/>{declaration_text}"
        dec_p = Paragraph(dec_html, s_normal)

        rec_sign_html = "<b>Receiver's Signature</b><br/><br/><br/><br/>(Name & Designation)"
        firm_sign_html = f"For <b>{firm_name}</b><br/><br/><br/><br/>(Authorized Signatory)"

        t6_data = [
            [dec_p, Paragraph("", s_normal)],
            [Paragraph(rec_sign_html, s_normal), Paragraph(firm_sign_html, s_right)]
        ]
        t6 = Table(t6_data, colWidths=[avail_width * 0.5, avail_width * 0.5])
        t6.setStyle(TableStyle([
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('SPAN', (0, 0), (1, 0)),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(t6)

        return elements

