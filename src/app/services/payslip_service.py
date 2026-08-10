"""Service layer for payslip operations."""

import logging
from typing import List, Optional, Dict, Any
from decimal import Decimal
from pathlib import Path
from datetime import datetime
import json

from app.db import get_session, session_scope
from app.models import PayslipGeneration, PayslipLineItem, CalculationMode
from app.repositories import PayslipRepository, PayslipLineItemRepository
from app.repositories import AllowanceTypeRepository, DeductionTypeRepository
from app.services.calculation_engine import CalculationEngine
from app.services.pdf_generator import PDFGenerator
from app.services.firm_service import FirmService
from app.services.employee_service import EmployeeService
from app.config import Config

logger = logging.getLogger(__name__)


class PayslipService:
    """Business logic for payslip operations."""

    @staticmethod
    def create_payslip(
        firm_id: int,
        employee_id: int,
        month: int,
        year: int,
        basic_pay: Decimal,
        calculation_mode: str = "manual",
        allowances: Optional[Dict[str, Decimal]] = None,
        deductions: Optional[Dict[str, Decimal]] = None,
        adv_data: Optional[Dict[str, Decimal]] = None,
    ) -> Optional[PayslipGeneration]:
        """
        Create a new payslip.

        Args:
            firm_id: Firm ID
            employee_id: Employee ID
            month: Month (1-12)
            year: Year
            basic_pay: Basic salary
            calculation_mode: 'manual' or 'auto'
            allowances: Dict of allowance names to amounts (for manual mode)
            deductions: Dict of deduction names to amounts (for manual mode)

        Returns:
            Created PayslipGeneration object
        """
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)

                # Check if payslip already exists for this month/year
                existing = repo.get_by_month_year(firm_id, employee_id, month, year)
                if existing:
                    logger.warning(
                        f"Payslip already exists for {year}-{month:02d}"
                    )
                    return None

                basic_pay = Decimal(str(basic_pay))

                # Calculate amounts based on mode
                if calculation_mode == "auto":
                    allowances, deductions = PayslipService._calculate_auto(
                        firm_id, basic_pay, session, employee_id=employee_id
                    )
                else:
                    allowances = allowances or {}
                    deductions = deductions or {}

                # Calculate totals
                gross_pay = basic_pay + sum(Decimal(str(a)) for a in allowances.values())
                
                # If adv_data provided, advance_deduction is already added to deductions in dialog? 
                # Wait, we need to explicitly add advance_deduction to deductions list if it's > 0
                if adv_data and adv_data.get("advance_deduction", 0) > 0:
                    adv_ded = Decimal(str(adv_data["advance_deduction"]))
                    deductions["Advance Deduction"] = adv_ded
                
                total_deductions = sum(Decimal(str(d)) for d in deductions.values())
                net_pay = gross_pay - total_deductions

                prev_adv = adv_data.get("previous_advance", 0) if adv_data else 0
                curr_adv = adv_data.get("current_advance", 0) if adv_data else 0
                adv_ded = adv_data.get("advance_deduction", 0) if adv_data else 0
                adv_bal = adv_data.get("advance_balance", 0) if adv_data else 0
                tot_wd = str(adv_data.get("total_working_days", "")).strip() if adv_data else ""
                days_w = str(adv_data.get("days_worked", "")).strip() if adv_data else ""

                payslip = repo.create(
                    firm_id=firm_id,
                    employee_id=employee_id,
                    month=month,
                    year=year,
                    basic_pay=basic_pay,
                    gross_pay=gross_pay,
                    total_deductions=total_deductions,
                    net_pay=net_pay,
                    calculation_mode=CalculationMode(calculation_mode),
                    allowances_json=json.dumps({k: str(v) for k, v in allowances.items()}),
                    deductions_json=json.dumps({k: str(v) for k, v in deductions.items()}),
                    previous_advance=prev_adv,
                    current_advance=curr_adv,
                    advance_deduction=adv_ded,
                    advance_balance=adv_bal,
                    total_working_days=tot_wd,
                    days_worked=days_w,
                )

                # Create line items
                line_item_repo = PayslipLineItemRepository(session)
                order = 0
                for name, amount in allowances.items():
                    line_item_repo.create(
                        payslip_generation_id=payslip.id,
                        item_type="allowance",
                        item_name=name,
                        amount=Decimal(str(amount)),
                        display_order=order,
                    )
                    order += 1

                for name, amount in deductions.items():
                    line_item_repo.create(
                        payslip_generation_id=payslip.id,
                        item_type="deduction",
                        item_name=name,
                        amount=Decimal(str(amount)),
                        display_order=order,
                    )
                    order += 1

                repo.save()
                payslip_id = payslip.id
                logger.info(f"Payslip created for employee {employee_id}")

            # Return newly fetched payslip outside of session
            return PayslipService.get_payslip(payslip_id)

        except Exception as e:
            logger.error(f"Error creating payslip: {e}")
            return None

    @staticmethod
    def get_payslip_data_for_pdf(payslip_id: int) -> Optional[tuple[Dict, Dict, Dict]]:
        """
        Fetch data dictionaries required for PDF generation.
        Returns: (firm_data, employee_data, payslip_data) or None if error.
        """
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                payslip = repo.get_by_id(payslip_id)

                if not payslip:
                    logger.error(f"Payslip {payslip_id} not found")
                    return None

                firm = FirmService.get_firm(payslip.firm_id)
                employee = EmployeeService.get_employee(payslip.employee_id)

                if not firm or not employee:
                    logger.error("Firm or employee not found")
                    return None

                line_item_repo = PayslipLineItemRepository(session)
                allowance_items = line_item_repo.get_allowances(payslip_id)
                deduction_items = line_item_repo.get_deductions(payslip_id)

                allowances = {item.item_name: item.amount for item in allowance_items}
                deductions = {item.item_name: item.amount for item in deduction_items}

                payslip_data = {
                    "month_year": datetime(payslip.year, payslip.month, 1).strftime("%B %Y"),
                    "basic_pay": float(payslip.basic_pay),
                    "gross_pay": float(payslip.gross_pay),
                    "total_deductions": float(payslip.total_deductions),
                    "net_pay": payslip.net_pay,
                    "net_pay_words": CalculationEngine.convert_to_words(payslip.net_pay),
                    "gross_pay_words": CalculationEngine.convert_to_words(payslip.gross_pay),
                    "total_deductions_words": CalculationEngine.convert_to_words(payslip.total_deductions),
                    "allowances": allowances,
                    "deductions": deductions,
                    "previous_advance": float(getattr(payslip, "previous_advance", 0)),
                    "current_advance": float(getattr(payslip, "current_advance", 0)),
                    "advance_deduction": float(getattr(payslip, "advance_deduction", 0)),
                    "advance_balance": float(getattr(payslip, "advance_balance", 0)),
                    "total_working_days": getattr(payslip, "total_working_days", "") or "",
                    "days_worked": getattr(payslip, "days_worked", "") or "",
                }

                firm_data = {
                    "name": firm.name,
                    "logo_path": firm.logo_path,
                    "address": firm.address,
                    "state": getattr(firm, "state", None),
                    "phone": firm.phone,
                    "email": firm.email,
                    "website": getattr(firm, "website", None),
                    "hr_contact": getattr(firm, "hr_contact", None),
                    "accounts_contact": getattr(firm, "accounts_contact", None),
                    "pan_number": firm.pan_number,
                    "gst_number": firm.gst_number,
                    "payslip_footer_text": firm.payslip_footer_text,
                }

                employee_data = {
                    "name": employee.name,
                    "designation": employee.designation,
                    "grade": employee.grade,
                    "pan_number": employee.pan_number,
                    "gst_number": getattr(employee, "gst_number", None),
                    "state": getattr(employee, "state", None),
                    "address": getattr(employee, "address", None),
                    "bank_name": getattr(employee, "bank_name", None),
                    "account_number": getattr(employee, "account_number", None),
                    "ifsc_code": getattr(employee, "ifsc_code", None),
                    "account_holder_name": getattr(employee, "account_holder_name", None),
                    "employee_type": employee.employee_type.value if hasattr(employee.employee_type, 'value') else str(employee.employee_type),
                    "tax_regime": getattr(employee, "tax_regime", "Old"),
                }

                return firm_data, employee_data, payslip_data
        except Exception as e:
            logger.error(f"Error fetching data for PDF: {e}")
            return None

    @staticmethod
    def generate_pdf(payslip_id: int) -> bool:
        """
        Generate PDF for a payslip.

        Args:
            payslip_id: Payslip ID

        Returns:
            True if successful, False otherwise
        """
        try:
            data = PayslipService.get_payslip_data_for_pdf(payslip_id)
            if not data:
                return False
            
            firm_data, employee_data, payslip_data = data

            with session_scope() as session:
                repo = PayslipRepository(session)
                payslip = repo.get_by_id(payslip_id)
                employee = EmployeeService.get_employee(payslip.employee_id)

                # Generate PDF
                generator = PDFGenerator(Config)
                output_dir = (
                    Config.PDF_OUTPUT_DIR
                    / str(payslip.year)
                    / f"{payslip.month:02d}"
                )
                output_path = (
                    output_dir
                    / f"payslip_{employee.id}_{payslip.year}_{payslip.month:02d}.pdf"
                )

                success = generator.generate_payslip(
                    firm_data, employee_data, payslip_data, output_path
                )

                if success:
                    # Update payslip record
                    payslip.generated_pdf_path = str(output_path)
                    payslip.generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    payslip.is_generated = True
                    repo.save()
                    logger.info(f"PDF generated for payslip {payslip_id}")
                    return True
                else:
                    return False

        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return False

    @staticmethod
    def generate_batch_pdf(payslip_ids: list[int], output_path: str) -> bool:
        """
        Generate a batch print PDF for multiple payslips.
        
        Args:
            payslip_ids: Flat list of payslip IDs to print (can contain duplicates for multiple copies)
            output_path: Where to save the combined PDF
        """
        try:
            from pathlib import Path
            payslips_list = []
            
            for pid in payslip_ids:
                data = PayslipService.get_payslip_data_for_pdf(pid)
                if data:
                    firm_data, employee_data, payslip_data = data
                    payslips_list.append({
                        "firm_data": firm_data,
                        "employee_data": employee_data,
                        "payslip_data": payslip_data
                    })
                    
            if not payslips_list:
                logger.error("No valid payslip data found for batch printing.")
                return False
                
            generator = PDFGenerator(Config)
            return generator.generate_batch_print_pdf(payslips_list, Path(output_path))
            
        except Exception as e:
            logger.error(f"Error generating batch PDF: {e}")
            return False

    @staticmethod
    def _calculate_auto(
        firm_id: int, basic_pay: Decimal, session, employee_id: Optional[int] = None
    ) -> tuple[Dict[str, Decimal], Dict[str, Decimal]]:
        """Calculate allowances and deductions using auto mode."""
        if employee_id:
            from app.models import Employee, Firm
            employee = session.query(Employee).get(employee_id)
            if employee:
                emp_type_val = getattr(employee, 'employee_type', '')
                if hasattr(emp_type_val, 'value'):
                    emp_type_val = emp_type_val.value
                if str(emp_type_val).strip().lower() in ("freelancer", "contractor"):
                    firm = session.query(Firm).get(firm_id)
                    firm_state = getattr(firm, 'state', '') if firm else ''
                    emp_state = getattr(employee, 'state', '')
                    return CalculationEngine.calculate_freelancer_taxes(
                        basic_pay,
                        gst_rate=Decimal(18),
                        tds_rate=Decimal(10),
                        firm_state=firm_state,
                        freelancer_state=emp_state,
                        gst_mode_override="Auto"
                    )

        allowance_repo = AllowanceTypeRepository(session)
        deduction_repo = DeductionTypeRepository(session)

        allowance_types = allowance_repo.get_active_by_firm(firm_id)
        deduction_types = deduction_repo.get_active_by_firm(firm_id)

        # Convert models to dicts for calculation engine
        allowance_rules = [
            {
                "name": a.name,
                "category": a.category.value,
                "default_value": a.default_value,
            }
            for a in allowance_types
        ]

        deduction_rules = [
            {
                "name": d.name,
                "category": d.category.value,
                "default_value": d.default_value,
            }
            for d in deduction_types
        ]

        allowances = CalculationEngine.calculate_allowances(basic_pay, allowance_rules)
        total_allowances = sum(allowances.values())
        deductions = CalculationEngine.calculate_deductions(
            basic_pay, total_allowances, deduction_rules
        )

        return allowances, deductions

    @staticmethod
    def get_payslip(payslip_id: int) -> Optional[PayslipGeneration]:
        """Get a payslip by ID."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                return repo.get_by_id(payslip_id)
        except Exception as e:
            logger.error(f"Error fetching payslip: {e}")
            return None

    @staticmethod
    def get_latest_payslip_by_employee(firm_id: int, employee_id: int) -> Optional[PayslipGeneration]:
        """Get the latest payslip for an employee."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                return repo.get_latest_payslip(firm_id, employee_id)
        except Exception as e:
            logger.error(f"Error fetching latest payslip: {e}")
            return None

    @staticmethod
    def check_payslip_exists(firm_id: int, employee_id: int, month: int, year: int) -> Optional[int]:
        """Check if a payslip exists and return its ID."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                existing = repo.get_by_month_year(firm_id, employee_id, month, year)
                if existing:
                    return existing.id
                return None
        except Exception as e:
            logger.error(f"Error checking payslip existence: {e}")
            return None

    @staticmethod
    def get_payslips_by_employee(
        firm_id: int, employee_id: int
    ) -> List[PayslipGeneration]:
        """Get all payslips for an employee."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                return repo.get_by_firm_and_employee(firm_id, employee_id)
        except Exception as e:
            logger.error(f"Error fetching payslips: {e}")
            return []

    @staticmethod
    def delete_payslip(payslip_id: int) -> bool:
        """Delete a payslip."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                payslip = repo.get_by_id(payslip_id)

                if payslip and payslip.generated_pdf_path:
                    pdf_path = Path(payslip.generated_pdf_path)
                    if pdf_path.exists():
                        pdf_path.unlink()

                deleted = repo.delete(payslip_id)
                repo.save()
                logger.info(f"Payslip {payslip_id} deleted")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting payslip: {e}")
            return False
