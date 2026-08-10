"""Payslip generation and line item models."""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, Numeric, JSON, Enum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class CalculationMode(enum.Enum):
    """Calculation mode for payslip generation."""

    MANUAL = "manual"
    AUTO = "auto"


class PayslipGeneration(BaseModel):
    """Record of generated payslips."""

    __tablename__ = "payslip_generations"

    firm_id = Column(Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(
        Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    payslip_template_id = Column(
        Integer, ForeignKey("payslip_templates.id"), nullable=True
    )

    # Date information
    month = Column(Integer, nullable=False)  # 1-12
    year = Column(Integer, nullable=False)

    # Amounts
    basic_pay = Column(Numeric(12, 2), nullable=False)
    gross_pay = Column(Numeric(12, 2), nullable=False)  # Basic + allowances
    total_deductions = Column(Numeric(12, 2), nullable=False)
    net_pay = Column(Numeric(12, 2), nullable=False)

    # Advance Management
    previous_advance = Column(Numeric(12, 2), default=0)
    current_advance = Column(Numeric(12, 2), default=0)
    advance_deduction = Column(Numeric(12, 2), default=0)
    advance_balance = Column(Numeric(12, 2), default=0)

    # Attendance / Working days
    total_working_days = Column(String(20), nullable=True)
    days_worked = Column(String(20), nullable=True)

    # Calculation mode
    calculation_mode = Column(
        Enum(CalculationMode), default=CalculationMode.MANUAL, nullable=False
    )

    # Store allowances and deductions as JSON for quick access
    allowances_json = Column(JSON, nullable=True)
    deductions_json = Column(JSON, nullable=True)

    # Generated file
    generated_pdf_path = Column(String(500), nullable=True)
    generated_at = Column(String(20), nullable=True)

    # Status
    is_generated = Column(Boolean, default=False, nullable=False)

    # Relationships
    firm = relationship("Firm", back_populates="payslip_generations")
    employee = relationship("Employee", back_populates="payslip_generations")
    payslip_template = relationship("PayslipTemplate")
    line_items = relationship(
        "PayslipLineItem",
        back_populates="payslip_generation",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self):
        return f"<PayslipGeneration {self.id}: {self.year}-{self.month:02d}>"


class PayslipLineItem(BaseModel):
    """Individual line items (allowances/deductions) in a payslip."""

    __tablename__ = "payslip_line_items"

    payslip_generation_id = Column(
        Integer,
        ForeignKey("payslip_generations.id", ondelete="CASCADE"),
        nullable=False,
    )

    item_type = Column(String(50), nullable=False)  # "allowance" or "deduction"
    item_name = Column(String(255), nullable=False)
    item_code = Column(String(50), nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)
    is_taxable = Column(Boolean, default=False, nullable=False)

    # Display order
    display_order = Column(Integer, default=0, nullable=False)

    # Relationships
    payslip_generation = relationship(
        "PayslipGeneration", back_populates="line_items"
    )

    def __repr__(self):
        return f"<PayslipLineItem {self.id}: {self.item_name} ({self.item_type})>"
