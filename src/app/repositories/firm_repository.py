"""Firm repository."""

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import Firm
from app.repositories.base_repository import BaseRepository


class FirmRepository(BaseRepository[Firm]):
    """Repository for Firm model."""

    def __init__(self, session: Session):
        super().__init__(session, Firm)

    def get_by_name(self, name: str) -> Optional[Firm]:
        """Get a firm by name."""
        return self.filter_by_first(name=name)

    def get_active_firms(self) -> List[Firm]:
        """Get all active firms (all firms are considered active currently)."""
        return self.get_all()

    def get_firm_with_employees(self, firm_id: int) -> Optional[Firm]:
        """Get a firm with its employees loaded."""
        firm = self.get_by_id(firm_id)
        if firm:
            self.session.refresh(firm)
        return firm

    def delete_with_cascade(self, firm_id: int) -> bool:
        """Delete a firm and all its related data (employees, payslips, etc)."""
        return self.delete(firm_id)
