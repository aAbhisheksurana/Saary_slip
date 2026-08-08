"""Repositories package."""

from app.repositories.base_repository import BaseRepository
from app.repositories.firm_repository import FirmRepository
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.payslip_repository import PayslipRepository, PayslipLineItemRepository
from app.repositories.allowance_deduction_repository import (
    AllowanceTypeRepository,
    DeductionTypeRepository,
)
from app.repositories.template_repository import TemplateRepository

__all__ = [
    "BaseRepository",
    "FirmRepository",
    "EmployeeRepository",
    "PayslipRepository",
    "PayslipLineItemRepository",
    "AllowanceTypeRepository",
    "DeductionTypeRepository",
    "TemplateRepository",
]
