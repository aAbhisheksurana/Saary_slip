"""Base repository class for common CRUD operations."""

from typing import TypeVar, Generic, List, Optional, Type
from sqlalchemy.orm import Session
from app.models.base import BaseModel

T = TypeVar("T", bound=BaseModel)


class BaseRepository(Generic[T]):
    """Base repository providing common CRUD operations."""

    def __init__(self, session: Session, model: Type[T]):
        """Initialize repository with session and model class."""
        self.session = session
        self.model = model

    def create(self, **kwargs) -> T:
        """Create and save a new record."""
        instance = self.model(**kwargs)
        self.session.add(instance)
        self.session.flush()
        return instance

    def get_by_id(self, id: int) -> Optional[T]:
        """Get a record by ID."""
        return self.session.query(self.model).filter(self.model.id == id).first()

    def get_all(self) -> List[T]:
        """Get all records."""
        return self.session.query(self.model).all()

    def filter_by(self, **kwargs) -> List[T]:
        """Filter records by multiple criteria."""
        return self.session.query(self.model).filter_by(**kwargs).all()

    def filter_by_first(self, **kwargs) -> Optional[T]:
        """Filter and return first matching record."""
        return self.session.query(self.model).filter_by(**kwargs).first()

    def update(self, id: int, **kwargs) -> Optional[T]:
        """Update a record by ID."""
        instance = self.get_by_id(id)
        if instance:
            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)
            self.session.flush()
        return instance

    def delete(self, id: int) -> bool:
        """Delete a record by ID."""
        instance = self.get_by_id(id)
        if instance:
            self.session.delete(instance)
            self.session.flush()
            return True
        return False

    def delete_all(self) -> int:
        """Delete all records (use with caution)."""
        count = self.session.query(self.model).delete()
        self.session.flush()
        return count

    def count(self) -> int:
        """Count total records."""
        return self.session.query(self.model).count()

    def exists(self, id: int) -> bool:
        """Check if a record exists."""
        return self.session.query(self.model).filter(self.model.id == id).first() is not None

    def save(self) -> None:
        """Commit changes to database."""
        self.session.commit()

    def refresh(self, instance: T) -> None:
        """Refresh instance from database."""
        self.session.refresh(instance)
