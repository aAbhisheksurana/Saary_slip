"""Allowance and Deduction type models."""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Numeric, Enum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class CalculationCategory(enum.Enum):
    """Types of calculation categories."""

    FIXED = "fixed"
    PERCENTAGE_OF_BASIC = "percentage_of_basic"
    PERCENTAGE_OF_GROSS = "percentage_of_gross"


class AllowanceType(BaseModel):
    """Represents types of allowances (HRA, DA, etc.)."""

    __tablename__ = "allowance_types"

    firm_id = Column(Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True)
    description = Column(String(500), nullable=True)

    # Calculation method
    category = Column(
        Enum(CalculationCategory), default=CalculationCategory.FIXED, nullable=False
    )

    # Default value (amount for fixed, percentage for percentage-based)
    default_value = Column(Numeric(12, 2), default=0, nullable=False)

    # Display order in payslip
    display_order = Column(Integer, default=0, nullable=False)

    # Active status
    is_active = Column(Boolean, default=True, nullable=False)
    is_taxable = Column(Boolean, default=False, nullable=False)

    # Relationships
    firm = relationship("Firm", back_populates="allowance_types")

    def __repr__(self):
        return f"<AllowanceType {self.id}: {self.name}>"


class DeductionType(BaseModel):
    """Represents types of deductions (PF, TDS, etc.)."""

    __tablename__ = "deduction_types"

    firm_id = Column(Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=True)
    description = Column(String(500), nullable=True)

    # Calculation method
    category = Column(
        Enum(CalculationCategory), default=CalculationCategory.FIXED, nullable=False
    )

    # Default value (amount for fixed, percentage for percentage-based)
    default_value = Column(Numeric(12, 2), default=0, nullable=False)

    # Display order in payslip
    display_order = Column(Integer, default=0, nullable=False)

    # Active status
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    firm = relationship("Firm", back_populates="deduction_types")

    def __repr__(self):
        return f"<DeductionType {self.id}: {self.name}>"
