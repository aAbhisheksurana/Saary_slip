"""Base model mixins and parent class."""

from datetime import datetime
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.orm import declarative_mixin
from app.db.session import Base


@declarative_mixin
class TimestampMixin:
    """Mixin to add created_at and updated_at timestamps to models."""

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


@declarative_mixin
class IdMixin:
    """Mixin to add an auto-incrementing id primary key."""

    id = Column(Integer, primary_key=True, autoincrement=True)


class BaseModel(Base, IdMixin, TimestampMixin):
    """Base model class for all database models."""

    __abstract__ = True
