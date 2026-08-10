"""Employee and Contractor model."""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Numeric, Enum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class EmployeeType(enum.Enum):
    """Types of workers and parties."""

    EMPLOYEE = "Employee"
    FREELANCER = "Freelancer"
    INTERN = "Intern"
    SUPPLIER = "Supplier"
    LANDLORD = "Landlord"
    CONTRACTOR = "Contractor"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str):
            val_lower = str(value).strip().lower()
            if val_lower in ("contractor", "freelancer"):
                return cls.FREELANCER
            elif val_lower == "supplier":
                return cls.SUPPLIER
            elif val_lower == "landlord":
                return cls.LANDLORD
            elif val_lower == "intern":
                return cls.INTERN
            elif val_lower == "employee":
                return cls.EMPLOYEE
        return cls.EMPLOYEE


class Employee(BaseModel):
    """Represents an employee, contractor, or intern."""

    __tablename__ = "employees"

    firm_id = Column(Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    designation = Column(String(255), nullable=False)
    department = Column(String(255), nullable=True)
    grade = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)

    # Tax identification
    pan_number = Column(String(20), nullable=True)
    aadhar_number = Column(String(20), nullable=True)
    gst_number = Column(String(20), nullable=True)

    # Bank details
    bank_name = Column(String(255), nullable=True)
    account_number = Column(String(50), nullable=True)
    ifsc_code = Column(String(20), nullable=True)
    account_holder_name = Column(String(255), nullable=True)

    # Employment details
    employee_type = Column(
        Enum(EmployeeType), default=EmployeeType.EMPLOYEE, nullable=False
    )
    employee_id = Column(String(50), nullable=True)  # Organization's employee ID
    joining_date = Column(String(20), nullable=True)  # Stored as date string

    # Compensation
    base_pay = Column(Numeric(12, 2), nullable=False)
    tax_regime = Column(String(20), default="Old", nullable=False)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)

    # Address
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)

    # Relationships
    firm = relationship("Firm", back_populates="employees")
    payslip_generations = relationship(
        "PayslipGeneration",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self):
        return f"<Employee {self.id}: {self.name} ({self.designation})>"
