"""Service layer for employee operations."""

import logging
from typing import List, Optional
from decimal import Decimal

from app.db import get_session, session_scope
from app.models import Employee, EmployeeType
from app.repositories import EmployeeRepository

logger = logging.getLogger(__name__)


class EmployeeService:
    """Business logic for employee operations."""

    @staticmethod
    def parse_employee_type(val) -> EmployeeType:
        """Safely parse employee type string or Enum."""
        if isinstance(val, EmployeeType):
            return val
        if not val:
            return EmployeeType.EMPLOYEE
        v = str(val).strip().lower()
        if v in ("freelancer", "contractor"):
            return EmployeeType.FREELANCER
        elif v == "supplier":
            return EmployeeType.SUPPLIER
        elif v == "landlord":
            return EmployeeType.LANDLORD
        elif v == "intern":
            return EmployeeType.INTERN
        return EmployeeType.EMPLOYEE

    @staticmethod
    def create_employee(
        firm_id: int,
        name: str,
        designation: str,
        base_pay: Decimal,
        employee_type: str = "Employee",
        **kwargs,
    ) -> Optional[Employee]:
        """
        Create a new employee.

        Args:
            firm_id: Firm ID
            name: Employee name
            designation: Designation/job title
            base_pay: Base salary
            employee_type: Type ('Employee', 'Freelancer', 'Supplier', 'Landlord', 'Intern')
            **kwargs: Additional fields

        Returns:
            Created Employee object or None if failed
        """
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                emp_type = EmployeeService.parse_employee_type(employee_type)

                employee = repo.create(
                    firm_id=firm_id,
                    name=name,
                    designation=designation,
                    base_pay=Decimal(str(base_pay)),
                    employee_type=emp_type,
                    **kwargs,
                )
                repo.save()
                emp_id = employee.id
                logger.info(f"Employee/Party '{name}' created with ID {emp_id}")

            # Return newly fetched employee outside of session
            return EmployeeService.get_employee(emp_id)

        except Exception as e:
            logger.error(f"Error creating employee: {e}")
            return None

    @staticmethod
    def get_employee(employee_id: int) -> Optional[Employee]:
        """Get an employee by ID."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                return repo.get_by_id(employee_id)
        except Exception as e:
            logger.error(f"Error fetching employee: {e}")
            return None

    @staticmethod
    def get_employees_by_firm(firm_id: int) -> List[Employee]:
        """Get all employees of a firm."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                return repo.get_by_firm(firm_id)
        except Exception as e:
            logger.error(f"Error fetching employees: {e}")
            return []

    @staticmethod
    def get_regular_employees_by_firm(firm_id: int) -> List[Employee]:
        """Get all non-freelancer/regular employees of a firm."""
        try:
            all_emps = EmployeeService.get_employees_by_firm(firm_id)
            non_emp_types = ("freelancer", "contractor", "supplier", "landlord")
            return [
                emp for emp in all_emps
                if (emp.employee_type.value if hasattr(emp.employee_type, 'value') else str(emp.employee_type)).strip().lower() not in non_emp_types
            ]
        except Exception as e:
            logger.error(f"Error fetching regular employees: {e}")
            return []

    @staticmethod
    def get_freelancers_by_firm(firm_id: int) -> List[Employee]:
        """Get all freelancers/suppliers/landlords of a firm."""
        try:
            all_emps = EmployeeService.get_employees_by_firm(firm_id)
            non_emp_types = ("freelancer", "contractor", "supplier", "landlord")
            return [
                emp for emp in all_emps
                if (emp.employee_type.value if hasattr(emp.employee_type, 'value') else str(emp.employee_type)).strip().lower() in non_emp_types
            ]
        except Exception as e:
            logger.error(f"Error fetching freelancers/suppliers: {e}")
            return []

    @staticmethod
    def get_active_employees_by_firm(firm_id: int) -> List[Employee]:
        """Get all active employees of a firm."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                return repo.get_active_by_firm(firm_id)
        except Exception as e:
            logger.error(f"Error fetching active employees: {e}")
            return []

    @staticmethod
    def update_employee(employee_id: int, **kwargs) -> Optional[Employee]:
        """Update an employee."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)

                # Validate employee type if provided
                if "employee_type" in kwargs:
                    kwargs["employee_type"] = EmployeeService.parse_employee_type(kwargs["employee_type"])

                # Convert base_pay to Decimal if provided
                if "base_pay" in kwargs:
                    kwargs["base_pay"] = Decimal(str(kwargs["base_pay"]))

                employee = repo.update(employee_id, **kwargs)
                repo.save()
                logger.info(f"Employee {employee_id} updated")
                return employee

        except Exception as e:
            logger.error(f"Error updating employee: {e}")
            return None

    @staticmethod
    def deactivate_employee(employee_id: int) -> Optional[Employee]:
        """Deactivate an employee."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                employee = repo.deactivate(employee_id)
                repo.save()
                logger.info(f"Employee {employee_id} deactivated")
                return employee
        except Exception as e:
            logger.error(f"Error deactivating employee: {e}")
            return None

    @staticmethod
    def activate_employee(employee_id: int) -> Optional[Employee]:
        """Activate an employee."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                employee = repo.activate(employee_id)
                repo.save()
                logger.info(f"Employee {employee_id} activated")
                return employee
        except Exception as e:
            logger.error(f"Error activating employee: {e}")
            return None

    @staticmethod
    def delete_employee(employee_id: int) -> bool:
        """Delete an employee and all associated payslips."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                deleted = repo.delete(employee_id)
                repo.save()
                logger.info(f"Employee {employee_id} deleted")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting employee: {e}")
            return False

    @staticmethod
    def get_employee_count(firm_id: int) -> int:
        """Get count of employees in a firm."""
        try:
            with session_scope() as session:
                repo = EmployeeRepository(session)
                return repo.count_by_firm(firm_id)
        except Exception as e:
            logger.error(f"Error counting employees: {e}")
            return 0
