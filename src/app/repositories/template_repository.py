"""Payslip template repository."""

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import PayslipTemplate
from app.repositories.base_repository import BaseRepository


class TemplateRepository(BaseRepository[PayslipTemplate]):
    """Repository for PayslipTemplate model."""

    def __init__(self, session: Session):
        super().__init__(session, PayslipTemplate)

    def get_by_firm(self, firm_id: int) -> List[PayslipTemplate]:
        """Get all templates for a firm."""
        return self.filter_by(firm_id=firm_id)

    def get_active_by_firm(self, firm_id: int) -> List[PayslipTemplate]:
        """Get active templates for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_active == True
        ).all()

    def get_default_by_firm(self, firm_id: int) -> Optional[PayslipTemplate]:
        """Get default template for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_default == True
        ).first()

    def set_default_template(self, firm_id: int, template_id: int) -> bool:
        """Set a template as default, unset others."""
        try:
            # Remove default from all other templates
            self.session.query(self.model).filter(
                self.model.firm_id == firm_id, self.model.is_default == True
            ).update({PayslipTemplate.is_default: False})

            # Set the specified template as default
            template = self.get_by_id(template_id)
            if template and template.firm_id == firm_id:
                template.is_default = True
                self.session.flush()
                return True
            return False
        except Exception:
            return False
