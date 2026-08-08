"""Firm (Company) model."""

from sqlalchemy import Column, String, Text, Numeric, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Firm(BaseModel):
    """Represents a company/firm for which payslips are generated."""

    __tablename__ = "firms"

    name = Column(String(255), nullable=False, unique=True)
    logo_path = Column(String(500), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(100), default="India", nullable=False)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)
    hr_contact = Column(String(100), nullable=True)
    accounts_contact = Column(String(100), nullable=True)

    # Tax and registration details
    pan_number = Column(String(20), nullable=True)
    gst_number = Column(String(20), nullable=True)
    cin_number = Column(String(30), nullable=True)  # Corporate Identity Number
    company_registration_number = Column(String(50), nullable=True)

    # Bank details (stored as JSON)
    bank_details = Column(JSON, nullable=True)

    # Custom footer text for payslips
    payslip_footer_text = Column(Text, nullable=True)

    # Relationships
    employees = relationship(
        "Employee",
        back_populates="firm",
        cascade="all, delete-orphan",
        lazy="select",
    )
    allowance_types = relationship(
        "AllowanceType",
        back_populates="firm",
        cascade="all, delete-orphan",
        lazy="select",
    )
    deduction_types = relationship(
        "DeductionType",
        back_populates="firm",
        cascade="all, delete-orphan",
        lazy="select",
    )
    payslip_templates = relationship(
        "PayslipTemplate",
        back_populates="firm",
        cascade="all, delete-orphan",
        lazy="select",
    )
    payslip_generations = relationship(
        "PayslipGeneration",
        back_populates="firm",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self):
        return f"<Firm {self.id}: {self.name}>"
