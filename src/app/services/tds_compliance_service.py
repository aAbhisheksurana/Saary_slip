"""TDS Compliance Service for generating month-wise & employee-wise Compliance reports (PDF & Excel)."""

import logging
from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal
from pathlib import Path
from datetime import datetime
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from app.db import session_scope
from app.repositories import FirmRepository, EmployeeRepository, PayslipRepository, PayslipLineItemRepository
from app.services.pdf_generator import format_indian_currency

logger = logging.getLogger(__name__)


class TDSComplianceService:
    """Business logic and generator for TDS Compliance & Salary Summary reports."""

    @staticmethod
    def get_month_list(
        date_mode: str,
        fy_start_year: int = 2026,
        month: int = 4,
        year: int = 2026,
        quarter: int = 1,
        start_month: int = 4,
        start_year: int = 2026,
        end_month: int = 3,
        end_year: int = 2027,
    ) -> List[Tuple[int, int]]:
        """
        Generate list of (month, year) tuples based on filter mode.
        Financial Year starts in April (Month 4).
        """
        months_list = []
        if date_mode in ("fy", "yearly"):
            for m in range(4, 13):
                months_list.append((m, fy_start_year))
            for m in range(1, 4):
                months_list.append((m, fy_start_year + 1))
        elif date_mode == "quarterly":
            if quarter == 1:
                q_months, q_year = [4, 5, 6], fy_start_year
            elif quarter == 2:
                q_months, q_year = [7, 8, 9], fy_start_year
            elif quarter == 3:
                q_months, q_year = [10, 11, 12], fy_start_year
            else:  # Q4
                q_months, q_year = [1, 2, 3], fy_start_year + 1
            for m in q_months:
                months_list.append((m, q_year))
        elif date_mode == "monthly":
            months_list.append((month, year))
        elif date_mode == "custom":
            cur_y, cur_m = start_year, start_month
            while (cur_y < end_year) or (cur_y == end_year and cur_m <= end_month):
                months_list.append((cur_m, cur_y))
                cur_m += 1
                if cur_m > 12:
                    cur_m = 1
                    cur_y += 1
        return months_list

    @staticmethod
    def get_employee_compliance_data(
        firm_id: int,
        employee_id: int,
        months_list: List[Tuple[int, int]],
    ) -> Dict[str, Any]:
        """
        Extract structured TDS compliance rows for a single employee.
        """
        with session_scope() as session:
            emp_repo = EmployeeRepository(session)
            employee = emp_repo.get_by_id(employee_id)
            if not employee:
                return {}

            emp_type = employee.employee_type.value if hasattr(employee.employee_type, 'value') else str(employee.employee_type)
            is_f = str(emp_type).strip().lower() in ("freelancer", "contractor", "supplier", "landlord")

            emp_info = {
                "id": employee.id,
                "name": employee.name,
                "designation": employee.designation or "",
                "pan_number": employee.pan_number or "",
                "grade": employee.grade or "",
                "tax_regime": getattr(employee, "tax_regime", "Old"),
                "gst_number": getattr(employee, "gst_number", "") or "N/A",
                "state": getattr(employee, "state", "") or "N/A",
                "is_freelancer": is_f,
            }

            payslip_repo = PayslipRepository(session)
            line_item_repo = PayslipLineItemRepository(session)

            monthly_payslips = {}
            all_allowance_names = set()
            all_deduction_names = set()

            for m, y in months_list:
                ps = payslip_repo.get_by_month_year(firm_id, employee_id, m, y)
                if ps:
                    allowance_items = line_item_repo.get_allowances(ps.id)
                    deduction_items = line_item_repo.get_deductions(ps.id)
                    allowances = {item.item_name: float(item.amount) for item in allowance_items}
                    deductions = {item.item_name: float(item.amount) for item in deduction_items}

                    for k in allowances.keys():
                        all_allowance_names.add(k)
                    for k in deductions.keys():
                        all_deduction_names.add(k)

                    adv_ded = float(getattr(ps, "advance_deduction", 0) or 0)
                    leave_ded = 0.0
                    tds_ded = 0.0

                    for k, v in deductions.items():
                        uk = k.upper()
                        if "ADVANCE" in uk and adv_ded == 0:
                            adv_ded = v
                        elif "LEAVE" in uk or "ABSENT" in uk:
                            leave_ded += v
                        elif "TDS" in uk or "TAX DEDUCTED" in uk:
                            tds_ded += v

                    basic = float(ps.basic_pay)
                    net_basic = basic - adv_ded - leave_ded
                    gross_tot = net_basic + sum(allowances.values())

                    monthly_payslips[(m, y)] = {
                        "basic": basic,
                        "basic_pay": basic,
                        "advance_deduction": adv_ded,
                        "leaves_deduction": leave_ded,
                        "net_basic": net_basic,
                        "gross_total": gross_tot,
                        "tds": tds_ded,
                        "salary_payable": gross_tot - tds_ded,
                        "gross_pay": float(ps.gross_pay),
                        "total_deductions": float(ps.total_deductions),
                        "net_pay": float(ps.net_pay),
                        "allowances": allowances,
                        "deductions": deductions,
                    }
                else:
                    monthly_payslips[(m, y)] = None

            allowance_list = sorted(list(all_allowance_names))

            return {
                "employee": emp_info,
                "months": months_list,
                "payslips": monthly_payslips,
                "allowance_names": allowance_list,
            }

    @staticmethod
    def get_company_compliance_data(
        firm_id: int,
        employee_ids: List[int],
        months_list: List[Tuple[int, int]],
    ) -> Dict[str, Any]:
        """
        Extract company-wide monthly salary breakdown across all selected employees.
        """
        with session_scope() as session:
            emp_repo = EmployeeRepository(session)
            employees = []
            for emp_id in employee_ids:
                emp = emp_repo.get_by_id(emp_id)
                if emp:
                    emp_type = emp.employee_type.value if hasattr(emp.employee_type, 'value') else str(emp.employee_type)
                    is_f = str(emp_type).strip().lower() in ("freelancer", "contractor", "supplier", "landlord")
                    employees.append({
                        "id": emp.id,
                        "name": emp.name,
                        "designation": emp.designation or "",
                        "pan_number": emp.pan_number or "",
                        "gst_number": getattr(emp, "gst_number", "") or "N/A",
                        "state": getattr(emp, "state", "") or "N/A",
                        "is_freelancer": is_f,
                    })

            payslip_repo = PayslipRepository(session)
            line_item_repo = PayslipLineItemRepository(session)

            data_by_month = {}
            all_allowance_names = set()

            for m, y in months_list:
                month_data = {}
                for emp in employees:
                    emp_id = emp["id"]
                    ps = payslip_repo.get_by_month_year(firm_id, emp_id, m, y)
                    if ps:
                        allowance_items = line_item_repo.get_allowances(ps.id)
                        deduction_items = line_item_repo.get_deductions(ps.id)
                        allowances = {item.item_name: float(item.amount) for item in allowance_items}
                        deductions = {item.item_name: float(item.amount) for item in deduction_items}

                        for k in allowances.keys():
                            all_allowance_names.add(k)

                        adv_ded = float(getattr(ps, "advance_deduction", 0) or 0)
                        leave_ded = 0.0
                        tds_ded = 0.0

                        for k, v in deductions.items():
                            uk = k.upper()
                            if "ADVANCE" in uk and adv_ded == 0:
                                adv_ded = v
                            elif "LEAVE" in uk or "ABSENT" in uk:
                                leave_ded += v
                            elif "TDS" in uk or "TAX DEDUCTED" in uk:
                                tds_ded += v

                        basic = float(ps.basic_pay)
                        net_basic = basic - adv_ded - leave_ded
                        gross_tot = net_basic + sum(allowances.values())

                        month_data[emp_id] = {
                            "basic": basic,
                            "advance_deduction": adv_ded,
                            "leaves_deduction": leave_ded,
                            "net_basic": net_basic,
                            "allowances": allowances,
                            "gross_total": gross_tot,
                            "tds": tds_ded,
                            "salary_payable": gross_tot - tds_ded,
                            "net_pay": float(ps.net_pay),
                        }
                    else:
                        month_data[emp_id] = None

                data_by_month[(m, y)] = month_data

            return {
                "employees": employees,
                "months": months_list,
                "data_by_month": data_by_month,
                "allowance_names": sorted(list(all_allowance_names)),
            }

    @staticmethod
    def generate_pdf_report(
        firm_id: int,
        employee_ids: List[int],
        output_path: Path,
        date_mode: str = "fy",
        fy_start_year: int = 2026,
        month: int = 4,
        year: int = 2026,
        quarter: int = 1,
        start_month: int = 4,
        start_year: int = 2026,
        end_month: int = 3,
        end_year: int = 2027,
        report_type: str = "monthwise",
        is_freelancer: bool = False,
    ) -> bool:
        """
        Generate landscape A4 PDF containing TDS / Monthwise compliance sheets.
        """
        try:
            with session_scope() as session:
                firm_repo = FirmRepository(session)
                firm = firm_repo.get_by_id(firm_id)
                if not firm:
                    logger.error(f"Firm {firm_id} not found")
                    return False
                firm_name = firm.name

            months_list = TDSComplianceService.get_month_list(
                date_mode, fy_start_year, month, year, quarter, start_month, start_year, end_month, end_year
            )

            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=landscape(A4),
                rightMargin=20,
                leftMargin=20,
                topMargin=20,
                bottomMargin=20,
            )

            page_width, page_height = landscape(A4)
            avail_width = page_width - 40

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'TDSHeaderTitle', parent=styles['Heading1'], alignment=1, fontName='Helvetica-Bold', fontSize=13, textColor=colors.HexColor('#1A237E'), spaceAfter=2
            )
            subtitle_style = ParagraphStyle(
                'TDSSubTitle', parent=styles['Normal'], alignment=1, fontName='Helvetica', fontSize=9, textColor=colors.HexColor('#37474F'), spaceAfter=4
            )
            cell_normal = ParagraphStyle('TDSCellNormal', parent=styles['Normal'], fontName='Helvetica', fontSize=7, alignment=0)
            cell_bold = ParagraphStyle('TDSCellBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7, alignment=0)
            cell_right = ParagraphStyle('TDSCellRight', parent=styles['Normal'], fontName='Helvetica', fontSize=7, alignment=2)
            cell_right_bold = ParagraphStyle('TDSCellRightBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7, alignment=2)
            cell_hdr_bold = ParagraphStyle('TDSHdrBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7, alignment=0, textColor=colors.white)
            cell_hdr_center = ParagraphStyle('TDSHdrCenter', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=7, alignment=1, textColor=colors.white)

            lbl_title_mw = "MONTH-WISE FREELANCER TDS COMPLIANCE SHEET" if is_freelancer else "MONTH-WISE SALARY COMPLIANCE SHEET"
            lbl_title_ew = "FREELANCER TDS COMPLIANCE SHEET" if is_freelancer else "TDS COMPLIANCE SHEET"
            lbl_particulars = "Particulars/Freelancer Name" if is_freelancer else "Particulars/Employee Name"
            lbl_tot_all = "Total for all Freelancers" if is_freelancer else "Total for all Employees"
            lbl_basic = "Base Fee / Retainer " if is_freelancer else "Basic "
            lbl_net_basic = "Equal: Net Base Fee" if is_freelancer else "Equal: Net Basic"
            lbl_gross = "Gross Invoice Amount" if is_freelancer else "Gross Total"
            lbl_tds = "Less: TDS Deducted" if is_freelancer else "Less: TDS for the month"
            lbl_payable = "Equal : Amount Payable" if is_freelancer else "Equal : Salary Payable"

            elements = []

            if report_type == "monthwise":
                comp_data = TDSComplianceService.get_company_compliance_data(firm_id, employee_ids, months_list)
                employees = comp_data["employees"]
                allowance_names = comp_data["allowance_names"]
                data_by_month = comp_data["data_by_month"]

                if not employees:
                    logger.error("No employees found for report")
                    return False

                for page_idx, (m, y) in enumerate(months_list):
                    if page_idx > 0:
                        elements.append(PageBreak())

                    m_title = datetime(y, m, 1).strftime('%B %Y')
                    elements.append(Paragraph(f"{lbl_title_mw}", title_style))
                    elements.append(Paragraph(f"<b>Firm:</b> {firm_name} &nbsp;|&nbsp; <b>Month:</b> {m_title}", subtitle_style))
                    elements.append(Spacer(1, 4))

                    col_headers = [Paragraph(f"<b>{lbl_particulars}</b>", cell_hdr_bold)]
                    for emp in employees:
                        col_headers.append(Paragraph(f"<b>{emp['name']}</b>", cell_hdr_center))
                    col_headers.append(Paragraph(f"<b>{lbl_tot_all}</b>", cell_hdr_center))

                    num_cols = len(col_headers)
                    particular_col_w = 160
                    rem_width = avail_width - particular_col_w
                    emp_col_w = max(60, rem_width / (num_cols - 1))
                    col_widths = [particular_col_w] + [emp_col_w] * (num_cols - 1)

                    m_payslips = data_by_month.get((m, y), {})
                    table_rows = [col_headers]

                    def build_mw_row(label: str, fn_val, is_bold=False, is_indent=False):
                        lbl_text = f"&nbsp;&nbsp;• {label}" if is_indent else (f"<b>{label}</b>" if is_bold else label)
                        st = cell_bold if is_bold else cell_normal
                        rst = cell_right_bold if is_bold else cell_right
                        row = [Paragraph(lbl_text, st)]
                        row_vals = []
                        for emp in employees:
                            emp_p = m_payslips.get(emp["id"])
                            if emp_p is None:
                                row.append(Paragraph("", rst))
                            else:
                                v = fn_val(emp_p)
                                row_vals.append(v)
                                row.append(Paragraph(format_indian_currency(v), rst))

                        tot_val = sum(row_vals) if row_vals else 0.0
                        row.append(Paragraph(format_indian_currency(tot_val), rst))
                        return row

                    table_rows.append(build_mw_row(lbl_basic, lambda p: p["basic"]))
                    table_rows.append(build_mw_row("Less: Advance Deduction", lambda p: p["advance_deduction"]))
                    table_rows.append(build_mw_row("Less: Leaves Deduction", lambda p: p["leaves_deduction"]))
                    table_rows.append(build_mw_row(lbl_net_basic, lambda p: p["net_basic"], is_bold=True))

                    for a_name in allowance_names:
                        table_rows.append(build_mw_row(a_name, lambda p, name=a_name: p["allowances"].get(name, 0.0), is_indent=True))

                    table_rows.append(build_mw_row(lbl_gross, lambda p: p["gross_total"], is_bold=True))
                    table_rows.append(build_mw_row(lbl_tds, lambda p: p["tds"]))
                    table_rows.append(build_mw_row(lbl_payable, lambda p: p["salary_payable"], is_bold=True))

                    t_report = Table(table_rows, colWidths=col_widths)
                    t_style = [
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#90A4AE')),
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1A237E')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                    ]
                    for col_i in range(len(col_headers)):
                        t_style.append(('TEXTCOLOR', (col_i, 0), (col_i, 0), colors.white))

                    row_idx = 0
                    for r in table_rows:
                        txt = str(r[0].text) if hasattr(r[0], 'text') else ""
                        if lbl_net_basic in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#E8F5E9')))
                        elif lbl_gross in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#E1F5FE')))
                        elif lbl_payable in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#FFF9C4')))
                        row_idx += 1

                    t_report.setStyle(TableStyle(t_style))
                    elements.append(t_report)

            else:
                for idx, emp_id in enumerate(employee_ids):
                    data = TDSComplianceService.get_employee_compliance_data(firm_id, emp_id, months_list)
                    if not data or not data.get("employee"):
                        continue

                    emp = data["employee"]
                    payslips = data["payslips"]
                    allowance_names = data["allowance_names"]

                    if idx > 0:
                        elements.append(PageBreak())

                    elements.append(Paragraph(f"{lbl_title_ew}", title_style))
                    period_str = f"Period ({len(months_list)} Months)"
                    elements.append(Paragraph(f"<b>Firm:</b> {firm_name} &nbsp;|&nbsp; <b>Period:</b> {period_str}", subtitle_style))
                    elements.append(Spacer(1, 4))

                    if is_freelancer or emp.get("is_freelancer"):
                        emp_meta_text = (
                            f"<b>Freelancer Name:</b> {emp['name']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>Service/Designation:</b> {emp['designation']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>PAN:</b> {emp['pan_number']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>GSTIN:</b> {emp.get('gst_number', 'N/A')} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>State:</b> {emp.get('state', 'N/A')}"
                        )
                    else:
                        emp_meta_text = (
                            f"<b>Employee Name:</b> {emp['name']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>Designation:</b> {emp['designation']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>PAN:</b> {emp['pan_number']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>Grade:</b> {emp['grade']} &nbsp;&nbsp;&nbsp;&nbsp; "
                            f"<b>Tax Regime:</b> {emp['tax_regime']}"
                        )

                    t_meta = Table([[Paragraph(emp_meta_text, cell_normal)]], colWidths=[avail_width])
                    t_meta.setStyle(TableStyle([
                        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#1A237E')),
                        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#E8EAF6')),
                        ('TOPPADDING', (0, 0), (-1, -1), 4),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                        ('LEFTPADDING', (0, 0), (-1, -1), 6),
                    ]))
                    elements.append(t_meta)
                    elements.append(Spacer(1, 6))

                    col_headers = [Paragraph("<b>Particulars</b>", cell_hdr_bold)]
                    for m, y in months_list:
                        m_name = datetime(y, m, 1).strftime("%b %y")
                        col_headers.append(Paragraph(f"<b>{m_name}</b>", cell_hdr_center))
                    col_headers.append(Paragraph("<b>Total (YTD)</b>", cell_hdr_center))

                    num_cols = len(col_headers)
                    particular_col_w = 150
                    rem_width = avail_width - particular_col_w
                    month_col_w = rem_width / (num_cols - 1)
                    col_widths = [particular_col_w] + [month_col_w] * (num_cols - 1)

                    table_rows = [col_headers]

                    def build_row(label: str, fn_get_val, is_bold: bool = False, is_indent: bool = False):
                        lbl_style = cell_bold if is_bold else cell_normal
                        lbl_text = f"&nbsp;&nbsp;&nbsp;&nbsp;• {label}" if is_indent else (f"<b>{label}</b>" if is_bold else label)
                        row = [Paragraph(lbl_text, lbl_style)]
                        row_vals = []
                        for m, y in months_list:
                            ps = payslips.get((m, y))
                            if ps is None:
                                row.append(Paragraph("", cell_right))
                            else:
                                val = fn_get_val(ps)
                                row_vals.append(val)
                                fmt = format_indian_currency(val)
                                st = cell_right_bold if is_bold else cell_right
                                row.append(Paragraph(fmt, st))

                        tot_val = sum(row_vals) if row_vals else 0.0
                        tot_fmt = format_indian_currency(tot_val) if row_vals else ""
                        st = cell_right_bold if is_bold else cell_right
                        row.append(Paragraph(tot_fmt, st))
                        return row

                    table_rows.append(build_row(lbl_basic, lambda ps: ps["basic"]))
                    table_rows.append(build_row("Less: Advance Deduction", lambda ps: ps["advance_deduction"]))
                    table_rows.append(build_row("Less: Leaves Deduction", lambda ps: ps["leaves_deduction"]))
                    table_rows.append(build_row(lbl_net_basic, lambda ps: ps["net_basic"], is_bold=True))

                    for a_name in allowance_names:
                        table_rows.append(build_row(a_name, lambda ps, name=a_name: ps["allowances"].get(name, 0.0), is_indent=True))

                    table_rows.append(build_row(lbl_gross, lambda ps: ps["gross_total"], is_bold=True))
                    table_rows.append(build_row(lbl_tds, lambda ps: ps["tds"]))
                    table_rows.append(build_row(lbl_payable, lambda ps: ps["salary_payable"], is_bold=True))

                    t_report = Table(table_rows, colWidths=col_widths)
                    t_style = [
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#90A4AE')),
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1A237E')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                    ]
                    for col_idx in range(len(col_headers)):
                        t_style.append(('TEXTCOLOR', (col_idx, 0), (col_idx, 0), colors.white))

                    row_idx = 0
                    for r in table_rows:
                        txt = str(r[0].text) if hasattr(r[0], 'text') else ""
                        if lbl_net_basic in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#E8F5E9')))
                        elif lbl_gross in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#E1F5FE')))
                        elif lbl_payable in txt:
                            t_style.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#FFF9C4')))
                        row_idx += 1

                    t_report.setStyle(TableStyle(t_style))
                    elements.append(t_report)

            doc.build(elements)
            logger.info(f"PDF report generated successfully at {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error generating PDF report: {e}")
            import traceback
            traceback.print_exc()
            return False

    @staticmethod
    def export_excel_report(
        firm_id: int,
        employee_ids: List[int],
        output_path: Path,
        date_mode: str = "fy",
        fy_start_year: int = 2026,
        month: int = 4,
        year: int = 2026,
        quarter: int = 1,
        start_month: int = 4,
        start_year: int = 2026,
        end_month: int = 3,
        end_year: int = 2027,
        report_type: str = "monthwise",
        is_freelancer: bool = False,
    ) -> bool:
        """
        Export TDS Compliance report as Excel workbook.
        - Month-wise: Worksheets per Month (Columns = Employees, Last Col = Total for all Employees)
        - Employee-wise: Worksheets per Employee (Columns = Months, Last Col = Total YTD)
        """
        try:
            with session_scope() as session:
                firm_repo = FirmRepository(session)
                firm = firm_repo.get_by_id(firm_id)
                if not firm:
                    logger.error(f"Firm {firm_id} not found")
                    return False
                firm_name = firm.name

            months_list = TDSComplianceService.get_month_list(
                date_mode, fy_start_year, month, year, quarter, start_month, start_year, end_month, end_year
            )

            wb = openpyxl.Workbook()
            default_sheet = wb.active

            font_header = Font(name="Calibri", size=14, bold=True, color="1A237E")
            font_sub = Font(name="Calibri", size=10, italic=True, color="37474F")
            font_emp_bold = Font(name="Calibri", size=10, bold=True, color="000000")
            font_table_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
            font_cell = Font(name="Calibri", size=10)
            font_cell_bold = Font(name="Calibri", size=10, bold=True)

            fill_hdr = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
            fill_emp = PatternFill(start_color="E8EAF6", end_color="E8EAF6", fill_type="solid")
            fill_net_basic = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")
            fill_gross = PatternFill(start_color="E1F5FE", end_color="E1F5FE", fill_type="solid")
            fill_payable = PatternFill(start_color="FFF9C4", end_color="FFF9C4", fill_type="solid")

            thin_border = Border(
                left=Side(style='thin', color='B0BEC5'),
                right=Side(style='thin', color='B0BEC5'),
                top=Side(style='thin', color='B0BEC5'),
                bottom=Side(style='thin', color='B0BEC5')
            )

            lbl_title_mw = "MONTH-WISE FREELANCER TDS COMPLIANCE SHEET" if is_freelancer else "MONTH-WISE SALARY COMPLIANCE SHEET"
            lbl_title_ew = "FREELANCER TDS COMPLIANCE SHEET" if is_freelancer else "TDS COMPLIANCE SHEET"
            lbl_particulars = "Particulars/Freelancer Name" if is_freelancer else "Particulars/Employee Name"
            lbl_tot_all = "Total for all Freelancers" if is_freelancer else "Total for all Employees"
            lbl_basic = "Base Fee / Retainer " if is_freelancer else "Basic "
            lbl_net_basic = "Equal: Net Base Fee" if is_freelancer else "Equal: Net Basic"
            lbl_gross = "Gross Invoice Amount" if is_freelancer else "Gross Total"
            lbl_tds = "Less: TDS Deducted" if is_freelancer else "Less: TDS for the month"
            lbl_payable = "Equal : Amount Payable" if is_freelancer else "Equal : Salary Payable"

            created_sheets = 0

            if report_type == "monthwise":
                comp_data = TDSComplianceService.get_company_compliance_data(firm_id, employee_ids, months_list)
                employees = comp_data["employees"]
                allowance_names = comp_data["allowance_names"]
                data_by_month = comp_data["data_by_month"]

                if not employees:
                    logger.error("No employees selected for Monthwise report")
                    return False

                period_totals = {
                    "basic": {emp["id"]: 0.0 for emp in employees},
                    "advance": {emp["id"]: 0.0 for emp in employees},
                    "leaves": {emp["id"]: 0.0 for emp in employees},
                    "net_basic": {emp["id"]: 0.0 for emp in employees},
                    "allowances": {a_name: {emp["id"]: 0.0 for emp in employees} for a_name in allowance_names},
                    "gross_total": {emp["id"]: 0.0 for emp in employees},
                    "tds": {emp["id"]: 0.0 for emp in employees},
                    "salary_payable": {emp["id"]: 0.0 for emp in employees},
                }

                emp_last_col_letter = get_column_letter(len(employees) + 1)

                for m, y in months_list:
                    sheet_title = datetime(y, m, 1).strftime('%b %Y')
                    ws = wb.create_sheet(title=sheet_title)
                    created_sheets += 1

                    num_cols = len(employees) + 2
                    last_col_letter = get_column_letter(num_cols)

                    ws.merge_cells(f"A1:{last_col_letter}1")
                    ws["A1"] = f"{lbl_title_mw} - {sheet_title.upper()}"
                    ws["A1"].font = font_header
                    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

                    ws.merge_cells(f"A2:{last_col_letter}2")
                    ws["A2"] = f"Firm: {firm_name}  |  Month: {sheet_title}"
                    ws["A2"].font = font_sub
                    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

                    headers = [lbl_particulars] + [emp["name"] for emp in employees] + [lbl_tot_all]
                    ws.append([])  # row 3 blank
                    ws.append(headers)  # row 4

                    for col_i, h_text in enumerate(headers, 1):
                        cell = ws.cell(row=4, column=col_i)
                        cell.font = font_table_hdr
                        cell.fill = fill_hdr
                        cell.alignment = Alignment(horizontal="center" if col_i > 1 else "left", vertical="center")
                        cell.border = thin_border

                    cur_row = 5
                    m_payslips = data_by_month.get((m, y), {})

                    # Helper to write plain data row (Basic, Advance, Leaves, Allowances, TDS)
                    def write_mw_data_row(label: str, field_key: str, is_allowance: bool = False, allow_name: str = None, is_bold: bool = False):
                        nonlocal cur_row
                        row_data = [f"    • {label}" if is_allowance else label]

                        for c_idx, emp in enumerate(employees, 2):
                            emp_id = emp["id"]
                            emp_p = m_payslips.get(emp_id)
                            if emp_p is None:
                                row_data.append(0.0)
                            else:
                                if is_allowance and allow_name:
                                    val = emp_p["allowances"].get(allow_name, 0.0)
                                    period_totals["allowances"][allow_name][emp_id] += val
                                else:
                                    val = emp_p.get(field_key, 0.0)
                                    if field_key in period_totals:
                                        period_totals[field_key][emp_id] += val
                                row_data.append(val)

                        row_data.append(f"=SUM(B{cur_row}:{emp_last_col_letter}{cur_row})")
                        ws.append(row_data)

                        for col_i in range(1, len(row_data) + 1):
                            cell = ws.cell(row=cur_row, column=col_i)
                            cell.font = font_cell_bold if is_bold else font_cell
                            cell.border = thin_border
                            if col_i > 1:
                                cell.number_format = '#,##0.00'
                                cell.alignment = Alignment(horizontal="right", vertical="center")
                            else:
                                cell.alignment = Alignment(horizontal="left", vertical="center")

                        cur_row += 1

                    # 1. Basic (Row 5)
                    row_basic_idx = cur_row
                    write_mw_data_row(lbl_basic, "basic")

                    # 2. Less Advance (Row 6)
                    row_adv_idx = cur_row
                    write_mw_data_row("Less: Advance Deduction", "advance_deduction")

                    # 3. Less Leaves (Row 7)
                    row_leaves_idx = cur_row
                    write_mw_data_row("Less: Leaves Deduction", "leaves_deduction")

                    # 4. Equal: Net Basic (Row 8)
                    row_net_basic_idx = cur_row
                    row_net_basic = [lbl_net_basic]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        row_net_basic.append(f"={col_l}{row_basic_idx}-{col_l}{row_adv_idx}-{col_l}{row_leaves_idx}")
                    row_net_basic.append(f"=SUM(B{row_net_basic_idx}:{emp_last_col_letter}{row_net_basic_idx})")
                    ws.append(row_net_basic)

                    for col_i in range(1, len(row_net_basic) + 1):
                        cell = ws.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_net_basic
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    # 5. Allowances
                    allowance_start_row = cur_row
                    for a_name in allowance_names:
                        write_mw_data_row(a_name, "", is_allowance=True, allow_name=a_name)
                    allowance_end_row = cur_row - 1

                    # 6. Gross Total
                    row_gross_idx = cur_row
                    row_gross = [lbl_gross]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        if allowance_end_row >= allowance_start_row:
                            row_gross.append(f"=SUM({col_l}{row_net_basic_idx}:{col_l}{allowance_end_row})")
                        else:
                            row_gross.append(f"={col_l}{row_net_basic_idx}")
                    row_gross.append(f"=SUM(B{row_gross_idx}:{emp_last_col_letter}{row_gross_idx})")
                    ws.append(row_gross)

                    for col_i in range(1, len(row_gross) + 1):
                        cell = ws.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_gross
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    # 7. Less TDS for the month
                    row_tds_idx = cur_row
                    write_mw_data_row(lbl_tds, "tds")

                    # 8. Equal: Salary Payable
                    row_payable_idx = cur_row
                    row_payable = [lbl_payable]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        row_payable.append(f"={col_l}{row_gross_idx}-{col_l}{row_tds_idx}")
                    row_payable.append(f"=SUM(B{row_payable_idx}:{emp_last_col_letter}{row_payable_idx})")
                    ws.append(row_payable)

                    for col_i in range(1, len(row_payable) + 1):
                        cell = ws.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_payable
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    for col in ws.columns:
                        max_len = max(len(str(c.value or '')) for c in col)
                        col_letter = get_column_letter(col[0].column)
                        ws.column_dimensions[col_letter].width = max(max_len + 3, 15)

                # Summary Sheet Tab if multi-month (Quarterly / Yearly)
                if len(months_list) > 1:
                    summary_title = "Quaterly" if date_mode == "quarterly" else "Yearly Total"
                    ws_sum = wb.create_sheet(title=summary_title)
                    created_sheets += 1

                    num_cols = len(employees) + 2
                    last_col_letter = get_column_letter(num_cols)

                    ws_sum.merge_cells(f"A1:{last_col_letter}1")
                    ws_sum["A1"] = f"{lbl_title_mw} - {summary_title.upper()}"
                    ws_sum["A1"].font = font_header
                    ws_sum["A1"].alignment = Alignment(horizontal="center", vertical="center")

                    ws_sum.merge_cells(f"A2:{last_col_letter}2")
                    ws_sum["A2"] = f"Firm: {firm_name}  |  Total Period ({len(months_list)} Months)"
                    ws_sum["A2"].font = font_sub
                    ws_sum["A2"].alignment = Alignment(horizontal="center", vertical="center")

                    headers = [lbl_particulars] + [emp["name"] for emp in employees] + [lbl_tot_all]
                    ws_sum.append([])
                    ws_sum.append(headers)

                    for col_i, h_text in enumerate(headers, 1):
                        cell = ws_sum.cell(row=4, column=col_i)
                        cell.font = font_table_hdr
                        cell.fill = fill_hdr
                        cell.alignment = Alignment(horizontal="center" if col_i > 1 else "left", vertical="center")
                        cell.border = thin_border

                    cur_row = 5

                    def write_sum_data_row(label: str, val_dict: dict, is_bold=False, is_indent=False):
                        nonlocal cur_row
                        row_data = [f"    • {label}" if is_indent else label]
                        for emp in employees:
                            row_data.append(val_dict.get(emp["id"], 0.0))

                        row_data.append(f"=SUM(B{cur_row}:{emp_last_col_letter}{cur_row})")
                        ws_sum.append(row_data)

                        for col_i in range(1, len(row_data) + 1):
                            cell = ws_sum.cell(row=cur_row, column=col_i)
                            cell.font = font_cell_bold if is_bold else font_cell
                            cell.border = thin_border
                            if col_i > 1:
                                cell.number_format = '#,##0.00'
                                cell.alignment = Alignment(horizontal="right", vertical="center")
                            else:
                                cell.alignment = Alignment(horizontal="left", vertical="center")
                        cur_row += 1

                    row_basic_idx = cur_row
                    write_sum_data_row(lbl_basic, period_totals["basic"])

                    row_adv_idx = cur_row
                    write_sum_data_row("Less: Advance Deduction", period_totals["advance"])

                    row_leaves_idx = cur_row
                    write_sum_data_row("Less: Leaves Deduction", period_totals["leaves"])

                    # Net Basic formula
                    row_net_basic_idx = cur_row
                    row_net_basic = [lbl_net_basic]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        row_net_basic.append(f"={col_l}{row_basic_idx}-{col_l}{row_adv_idx}-{col_l}{row_leaves_idx}")
                    row_net_basic.append(f"=SUM(B{row_net_basic_idx}:{emp_last_col_letter}{row_net_basic_idx})")
                    ws_sum.append(row_net_basic)

                    for col_i in range(1, len(row_net_basic) + 1):
                        cell = ws_sum.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_net_basic
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    allowance_start_row = cur_row
                    for a_name in allowance_names:
                        write_sum_data_row(a_name, period_totals["allowances"][a_name], is_indent=True)
                    allowance_end_row = cur_row - 1

                    # Gross Total formula
                    row_gross_idx = cur_row
                    row_gross = [lbl_gross]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        if allowance_end_row >= allowance_start_row:
                            row_gross.append(f"=SUM({col_l}{row_net_basic_idx}:{col_l}{allowance_end_row})")
                        else:
                            row_gross.append(f"={col_l}{row_net_basic_idx}")
                    row_gross.append(f"=SUM(B{row_gross_idx}:{emp_last_col_letter}{row_gross_idx})")
                    ws_sum.append(row_gross)

                    for col_i in range(1, len(row_gross) + 1):
                        cell = ws_sum.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_gross
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    row_tds_idx = cur_row
                    write_sum_data_row(lbl_tds, period_totals["tds"])

                    # Salary Payable formula
                    row_payable_idx = cur_row
                    row_payable = [lbl_payable]
                    for c_idx, emp in enumerate(employees, 2):
                        col_l = get_column_letter(c_idx)
                        row_payable.append(f"={col_l}{row_gross_idx}-{col_l}{row_tds_idx}")
                    row_payable.append(f"=SUM(B{row_payable_idx}:{emp_last_col_letter}{row_payable_idx})")
                    ws_sum.append(row_payable)

                    for col_i in range(1, len(row_payable) + 1):
                        cell = ws_sum.cell(row=cur_row, column=col_i)
                        cell.font = font_cell_bold
                        cell.fill = fill_payable
                        cell.border = thin_border
                        if col_i > 1:
                            cell.number_format = '#,##0.00'
                            cell.alignment = Alignment(horizontal="right", vertical="center")
                        else:
                            cell.alignment = Alignment(horizontal="left", vertical="center")
                    cur_row += 1

                    for col in ws_sum.columns:
                        max_len = max(len(str(c.value or '')) for c in col)
                        col_letter = get_column_letter(col[0].column)
                        ws_sum.column_dimensions[col_letter].width = max(max_len + 3, 15)

            else:
                period_str = f"Period ({len(months_list)} Months)"
                for emp_id in employee_ids:
                    data = TDSComplianceService.get_employee_compliance_data(firm_id, emp_id, months_list)
                    if not data or not data.get("employee"):
                        continue

                    emp = data["employee"]
                    payslips = data["payslips"]
                    allowance_names = data["allowance_names"]

                    raw_title = emp["name"]
                    clean_title = "".join(c for c in raw_title if c.isalnum() or c in (' ', '_', '-')).strip()[:30]
                    if not clean_title:
                        clean_title = f"Emp_{emp['id']}"

                    sheet_name = clean_title
                    counter = 1
                    while sheet_name in wb.sheetnames:
                        sheet_name = f"{clean_title[:27]}_{counter}"
                        counter += 1

                    ws = wb.create_sheet(title=sheet_name)
                    created_sheets += 1

                    ws.merge_cells("A1:N1")
                    ws["A1"] = lbl_title_ew
                    ws["A1"].font = font_header
                    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

                    ws.merge_cells("A2:N2")
                    ws["A2"] = f"Firm: {firm_name}  |  Period: {period_str}"
                    ws["A2"].font = font_sub
                    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

                    ws.merge_cells("A4:N4")
                    if is_freelancer or emp.get("is_freelancer"):
                        ws["A4"] = f"Freelancer Name: {emp['name']}    |    Service/Designation: {emp['designation']}    |    PAN: {emp['pan_number']}    |    GSTIN: {emp.get('gst_number', 'N/A')}    |    State: {emp.get('state', 'N/A')}"
                    else:
                        ws["A4"] = f"Employee Name: {emp['name']}    |    Designation: {emp['designation']}    |    PAN: {emp['pan_number']}    |    Grade: {emp['grade']}    |    Tax Regime: {emp['tax_regime']}"
                    ws["A4"].font = font_emp_bold
                    ws["A4"].fill = fill_emp
                    ws["A4"].alignment = Alignment(horizontal="left", vertical="center")

                    headers = ["Particulars"]
                    for m, y in months_list:
                        headers.append(datetime(y, m, 1).strftime("%b %Y"))
                    headers.append("Total (YTD)")

                    ws.append([])
                    ws.append(headers)

                    for col_num, h_text in enumerate(headers, 1):
                        cell = ws.cell(row=6, column=col_num)
                        cell.font = font_table_hdr
                        cell.fill = fill_hdr
                        cell.alignment = Alignment(horizontal="center" if col_num > 1 else "left", vertical="center")
                        cell.border = thin_border

                    current_row = 7

                    def get_tds(ps):
                        d = ps.get("deductions", {})
                        for k, v in d.items():
                            if "TDS" in k.upper() or "TAX DEDUCTED" in k.upper():
                                return v
                        return 0.0

                    def get_other_deductions(ps):
                        d = ps.get("deductions", {})
                        tot = 0.0
                        for k, v in d.items():
                            if "TDS" not in k.upper() and "TAX DEDUCTED" not in k.upper():
                                tot += v
                        return tot

                    def write_excel_row(label: str, fn_get_val, is_bold=False, is_indent=False, fill_bg=None):
                        nonlocal current_row
                        lbl_text = f"    • {label}" if is_indent else label
                        row_data = [lbl_text]
                        row_vals = []

                        for m, y in months_list:
                            ps = payslips.get((m, y))
                            if ps is None:
                                row_data.append("")
                            else:
                                val = fn_get_val(ps)
                                row_vals.append(val)
                                row_data.append(val)

                        if row_vals:
                            row_data.append(sum(row_vals))
                        else:
                            row_data.append("")

                        ws.append(row_data)

                        for col_num in range(1, len(row_data) + 1):
                            cell = ws.cell(row=current_row, column=col_num)
                            cell.font = font_cell_bold if is_bold else font_cell
                            cell.border = thin_border
                            if fill_bg:
                                cell.fill = fill_bg

                            if col_num > 1 and isinstance(cell.value, (int, float)):
                                cell.number_format = '#,##0.00'
                                cell.alignment = Alignment(horizontal="right", vertical="center")
                            elif col_num == 1:
                                cell.alignment = Alignment(horizontal="left", vertical="center")

                        current_row += 1

                    write_excel_row(lbl_basic, lambda ps: ps["basic"])
                    write_excel_row("Less: Advance Deduction", lambda ps: ps["advance_deduction"])
                    write_excel_row("Less: Leaves Deduction", lambda ps: ps["leaves_deduction"])
                    write_excel_row(lbl_net_basic, lambda ps: ps["net_basic"], is_bold=True, fill_bg=fill_net_basic)

                    for a_name in allowance_names:
                        write_excel_row(a_name, lambda ps, name=a_name: ps["allowances"].get(name, 0.0), is_indent=True)

                    write_excel_row(lbl_gross, lambda ps: ps["gross_total"], is_bold=True, fill_bg=fill_gross)
                    write_excel_row(lbl_tds, lambda ps: ps["tds"])
                    write_excel_row(lbl_payable, lambda ps: ps["salary_payable"], is_bold=True, fill_bg=fill_payable)

                    for col in ws.columns:
                        max_len = 0
                        col_letter = get_column_letter(col[0].column)
                        for cell in col:
                            if cell.value:
                                max_len = max(max_len, len(str(cell.value)))
                        ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

            if created_sheets > 0 and "Sheet" in wb.sheetnames:
                wb.remove(default_sheet)

            wb.save(output_path)
            logger.info(f"Excel report exported successfully to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error exporting Excel report: {e}")
            import traceback
            traceback.print_exc()
            return False
