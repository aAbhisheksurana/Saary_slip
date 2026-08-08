"""Payslip generation repository."""

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import PayslipGeneration, PayslipLineItem
from app.repositories.base_repository import BaseRepository


class PayslipRepository(BaseRepository[PayslipGeneration]):
    """Repository for PayslipGeneration model."""

    def __init__(self, session: Session):
        super().__init__(session, PayslipGeneration)

    def get_by_firm_and_employee(
        self, firm_id: int, employee_id: int
    ) -> List[PayslipGeneration]:
        """Get all payslips for an employee in a firm."""
        return self.filter_by(firm_id=firm_id, employee_id=employee_id)

    def get_by_month_year(
        self, firm_id: int, employee_id: int, month: int, year: int
    ) -> Optional[PayslipGeneration]:
        """Get payslip for specific month and year."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id,
            self.model.employee_id == employee_id,
            self.model.month == month,
            self.model.year == year,
        ).first()

    def get_latest_payslip(
        self, firm_id: int, employee_id: int
    ) -> Optional[PayslipGeneration]:
        """Get the latest payslip for an employee that has actual data."""
        from app.models.payslip import CalculationMode
        
        payslips = self.session.query(self.model).filter(
            self.model.firm_id == firm_id,
            self.model.employee_id == employee_id,
            self.model.calculation_mode == CalculationMode.MANUAL
        ).order_by(
            self.model.year.desc(),
            self.model.month.desc()
        ).all()
        
        for payslip in payslips:
            if payslip.allowances_json and payslip.allowances_json != '{}' and payslip.allowances_json != '"{}"':
                return payslip
            if payslip.deductions_json and payslip.deductions_json != '{}' and payslip.deductions_json != '"{}"':
                return payslip
                
        # Fallback to the absolute latest if no payslip with data exists
        if payslips:
            return payslips[0]
        return None

    def get_firm_payslips(self, firm_id: int) -> List[PayslipGeneration]:
        """Get all payslips for a firm."""
        return self.filter_by(firm_id=firm_id)

    def get_generated_payslips(self, firm_id: int) -> List[PayslipGeneration]:
        """Get all generated payslips for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_generated == True
        ).all()

    def get_pending_payslips(self, firm_id: int) -> List[PayslipGeneration]:
        """Get all pending (not yet generated) payslips for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_generated == False
        ).all()

    def get_payslips_by_month_year(
        self, firm_id: int, month: int, year: int
    ) -> List[PayslipGeneration]:
        """Get all payslips for a specific month and year."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id,
            self.model.month == month,
            self.model.year == year,
        ).all()

    def count_by_firm(self, firm_id: int) -> int:
        """Count payslips for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id
        ).count()


class PayslipLineItemRepository(BaseRepository[PayslipLineItem]):
    """Repository for PayslipLineItem model."""

    def __init__(self, session: Session):
        super().__init__(session, PayslipLineItem)

    def get_by_payslip(self, payslip_id: int) -> List[PayslipLineItem]:
        """Get all line items for a payslip."""
        return self.filter_by(payslip_generation_id=payslip_id)

    def get_allowances(self, payslip_id: int) -> List[PayslipLineItem]:
        """Get all allowances for a payslip."""
        return self.session.query(self.model).filter(
            self.model.payslip_generation_id == payslip_id,
            self.model.item_type == "allowance",
        ).order_by(self.model.display_order).all()

    def get_deductions(self, payslip_id: int) -> List[PayslipLineItem]:
        """Get all deductions for a payslip."""
        return self.session.query(self.model).filter(
            self.model.payslip_generation_id == payslip_id,
            self.model.item_type == "deduction",
        ).order_by(self.model.display_order).all()
