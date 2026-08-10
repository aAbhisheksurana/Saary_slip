"""Service layer for firm operations."""

import logging
from typing import List, Optional
from pathlib import Path
from shutil import copy2
from PIL import Image

from app.db import get_session, session_scope
from app.models import Firm
from app.repositories import FirmRepository
from app.config import Config

logger = logging.getLogger(__name__)


class FirmService:
    """Business logic for firm operations."""

    @staticmethod
    def create_firm(
        name: str,
        address: str = None,
        city: str = None,
        state: str = None,
        postal_code: str = None,
        phone: str = None,
        email: str = None,
        pan_number: str = None,
        gst_number: str = None,
        **kwargs,
    ) -> Optional[Firm]:
        """
        Create a new firm.

        Args:
            name: Firm name (must be unique)
            address: Firm address
            city: City
            state: State
            postal_code: Postal code
            phone: Phone number
            email: Email address
            pan_number: PAN number
            gst_number: GST number
            **kwargs: Additional fields

        Returns:
            Created Firm object or None if failed
        """
        try:
            with session_scope() as session:
                repo = FirmRepository(session)

                # Check if firm already exists
                if repo.get_by_name(name):
                    logger.warning(f"Firm with name '{name}' already exists")
                    return None

                firm = repo.create(
                    name=name,
                    address=address,
                    city=city,
                    state=state,
                    postal_code=postal_code,
                    phone=phone,
                    email=email,
                    pan_number=pan_number,
                    gst_number=gst_number,
                    **kwargs,
                )
                repo.save()
                firm_id = firm.id
                firm_name = firm.name
                logger.info(f"Firm '{firm_name}' created with ID {firm_id}")

            # Return newly fetched firm outside of session
            return FirmService.get_firm(firm_id)
        except Exception as e:
            logger.error(f"Error creating firm: {e}")
            return None

    @staticmethod
    def get_firm(firm_id: int) -> Optional[Firm]:
        """Get a firm by ID."""
        try:
            with session_scope() as session:
                repo = FirmRepository(session)
                return repo.get_by_id(firm_id)
        except Exception as e:
            logger.error(f"Error fetching firm: {e}")
            return None

    @staticmethod
    def get_all_firms() -> List[Firm]:
        """Get all firms."""
        try:
            with session_scope() as session:
                repo = FirmRepository(session)
                return repo.get_all()
        except Exception as e:
            logger.error(f"Error fetching firms: {e}")
            return []

    @staticmethod
    def update_firm(firm_id: int, **kwargs) -> Optional[Firm]:
        """Update a firm."""
        try:
            with session_scope() as session:
                repo = FirmRepository(session)
                firm = repo.update(firm_id, **kwargs)
                repo.save()
                logger.info(f"Firm {firm_id} updated")
                return firm
        except Exception as e:
            logger.error(f"Error updating firm: {e}")
            return None

    @staticmethod
    def upload_logo(firm_id: int, logo_path: str) -> bool:
        """
        Upload firm logo.

        Args:
            firm_id: Firm ID
            logo_path: Path to logo file

        Returns:
            True if successful, False otherwise
        """
        try:
            source_path = Path(logo_path)
            if not source_path.exists():
                logger.error(f"Logo file not found: {logo_path}")
                return False

            # Check file size
            file_size_mb = source_path.stat().st_size / (1024 * 1024)
            if file_size_mb > Config.MAX_LOGO_SIZE_MB:
                logger.error(f"Logo file too large: {file_size_mb}MB")
                return False

            # Validate image
            try:
                img = Image.open(source_path)
                img.verify()
            except Exception as e:
                logger.error(f"Invalid image file: {e}")
                return False

            # Copy to logos directory
            dest_path = Config.LOGOS_DIR / f"firm_{firm_id}.png"
            copy2(source_path, dest_path)

            # Update firm with logo path
            with session_scope() as session:
                repo = FirmRepository(session)
                firm = repo.update(firm_id, logo_path=str(dest_path))
                repo.save()

            logger.info(f"Logo uploaded for firm {firm_id}")
            return True

        except Exception as e:
            logger.error(f"Error uploading logo: {e}")
            return False

    @staticmethod
    def delete_firm(firm_id: int) -> bool:
        """
        Delete a firm and all associated data.

        Args:
            firm_id: Firm ID

        Returns:
            True if successful, False otherwise
        """
        try:
            with session_scope() as session:
                repo = FirmRepository(session)
                firm = repo.get_by_id(firm_id)

                if not firm:
                    logger.warning(f"Firm {firm_id} not found")
                    return False

                # Delete logo if exists
                if firm.logo_path:
                    logo_path = Path(firm.logo_path)
                    if logo_path.exists():
                        logo_path.unlink()

                # Delete firm (cascade will delete all related data)
                repo.delete(firm_id)
                repo.save()
                logger.info(f"Firm {firm_id} deleted")
                return True

        except Exception as e:
            logger.error(f"Error deleting firm: {e}")
            return False
