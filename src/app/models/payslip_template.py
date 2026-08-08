"""Payslip template model for customizable layouts."""

from sqlalchemy import Column, String, Integer, ForeignKey, Boolean, JSON, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class PayslipTemplate(BaseModel):
    """Customizable payslip template for a firm."""

    __tablename__ = "payslip_templates"

    firm_id = Column(Integer, ForeignKey("firms.id", ondelete="CASCADE"), nullable=False)
    template_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)

    # Layout configuration (JSON format for field positions)
    layout_config = Column(JSON, nullable=True)

    # Display settings
    show_logo = Column(Boolean, default=True, nullable=False)
    show_bank_details = Column(Boolean, default=True, nullable=False)
    show_company_details = Column(Boolean, default=True, nullable=False)
    custom_header_text = Column(Text, nullable=True)
    custom_footer_text = Column(Text, nullable=True)

    # Template metadata
    is_default = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    firm = relationship("Firm", back_populates="payslip_templates")

    def __repr__(self):
        return f"<PayslipTemplate {self.id}: {self.template_name}>"
