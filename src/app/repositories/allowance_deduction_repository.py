"""Allowance and deduction type repositories."""

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models import AllowanceType, DeductionType
from app.repositories.base_repository import BaseRepository


class AllowanceTypeRepository(BaseRepository[AllowanceType]):
    """Repository for AllowanceType model."""

    def __init__(self, session: Session):
        super().__init__(session, AllowanceType)

    def get_by_firm(self, firm_id: int) -> List[AllowanceType]:
        """Get all allowance types for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id
        ).order_by(self.model.display_order).all()

    def get_active_by_firm(self, firm_id: int) -> List[AllowanceType]:
        """Get active allowance types for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_active == True
        ).order_by(self.model.display_order).all()

    def get_by_code(self, firm_id: int, code: str) -> Optional[AllowanceType]:
        """Get allowance type by code."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.code == code
        ).first()


class DeductionTypeRepository(BaseRepository[DeductionType]):
    """Repository for DeductionType model."""

    def __init__(self, session: Session):
        super().__init__(session, DeductionType)

    def get_by_firm(self, firm_id: int) -> List[DeductionType]:
        """Get all deduction types for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id
        ).order_by(self.model.display_order).all()

    def get_active_by_firm(self, firm_id: int) -> List[DeductionType]:
        """Get active deduction types for a firm."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.is_active == True
        ).order_by(self.model.display_order).all()

    def get_by_code(self, firm_id: int, code: str) -> Optional[DeductionType]:
        """Get deduction type by code."""
        return self.session.query(self.model).filter(
            self.model.firm_id == firm_id, self.model.code == code
        ).first()
