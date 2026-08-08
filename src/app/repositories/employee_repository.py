"""Employee repository."""

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import Employee, EmployeeType
from app.repositories.base_repository import BaseRepository


class EmployeeRepository(BaseRepository[Employee]):
    """Repository for Employee model."""

    def __init__(self, session: Session):
        super().__init__(session, Employee)

    def get_by_firm(self, firm_id: int) -> List[Employee]:
        """Get all employees of a firm."""
        return self.filter_by(firm_id=firm_id)

    def get_active_by_firm(self, firm_id: int) -> List[Employee]:
        """Get active employees of a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_active == True
        ).all()

    def get_by_pan(self, pan_number: str) -> Optional[Employee]:
        """Get employee by PAN number."""
        return self.filter_by_first(pan_number=pan_number)

    def get_by_employee_id(self, firm_id: int, employee_id: str) -> Optional[Employee]:
        """Get employee by organization's employee ID within a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.employee_id == employee_id
        ).first()

    def get_by_type(self, firm_id: int, employee_type: EmployeeType) -> List[Employee]:
        """Get employees of a specific type."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.employee_type == employee_type
        ).all()

    def count_by_firm(self, firm_id: int) -> int:
        """Count employees in a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id
        ).count()

    def deactivate(self, employee_id: int) -> Optional[Employee]:
        """Deactivate an employee."""
        return self.update(employee_id, is_active=False)

    def activate(self, employee_id: int) -> Optional[Employee]:
        """Activate an employee."""
        return self.update(employee_id, is_active=True)
