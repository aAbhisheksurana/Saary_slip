import sys
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base application configuration."""

    # Paths
    if getattr(sys, 'frozen', False):
        # Running inside PyInstaller bundle (.exe)
        BASE_DIR = Path(sys.executable).parent
        BUNDLE_DIR = Path(getattr(sys, '_MEIPASS', BASE_DIR))
    else:
        BASE_DIR = Path(__file__).parent.parent.parent
        BUNDLE_DIR = BASE_DIR

    DATA_DIR = BASE_DIR / "data"
    DATABASE_PATH = DATA_DIR / "salary_slip.db"
    PDF_OUTPUT_DIR = DATA_DIR / "generated_payslips"
    LOGOS_DIR = DATA_DIR / "logos"
    SPLASH_LOGO_PATH = LOGOS_DIR / "askin_softech_logo.png"

    # Ensure directories exist
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LOGOS_DIR.mkdir(parents=True, exist_ok=True)

    if not SPLASH_LOGO_PATH.exists() and (BUNDLE_DIR / "data" / "logos" / "askin_softech_logo.png").exists():
        SPLASH_LOGO_PATH = BUNDLE_DIR / "data" / "logos" / "askin_softech_logo.png"

    # Database
    DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Application metadata
    APP_TITLE = "Salary Slip Generator"
    APP_VERSION = "1.0.0"
    APP_AUTHOR = "Kirtimaan"

    # Window geometry
    WINDOW_WIDTH = 1200
    WINDOW_HEIGHT = 800
    WINDOW_MIN_WIDTH = 900
    WINDOW_MIN_HEIGHT = 600

    # PDF configuration
    DEFAULT_FONT = "Helvetica"
    DEFAULT_FONT_SIZE = 10
    DEFAULT_FONT_BOLD = "Helvetica-Bold"
    PAGE_HEIGHT = 11 * 72  # 11 inches in points
    PAGE_WIDTH = 8.5 * 72  # 8.5 inches in points (letter size)
    MARGIN = 0.5 * 72  # 0.5 inch margin

    # Date format
    DATE_FORMAT = "%d-%m-%Y"
    MONTH_YEAR_FORMAT = "%B %Y"

    # Locale
    CURRENCY_SYMBOL = "₹"
    LOCALE = "en_IN"

    # Debug and testing modes
    DEBUG = os.getenv("DEBUG", "False").lower() in {"1", "true", "yes"}
    TESTING = os.getenv("TESTING", "False").lower() in {"1", "true", "yes"}

    # File size limits
    MAX_LOGO_SIZE_MB = 5

    # Default calculation mode for new payslips
    DEFAULT_CALCULATION_MODE = "manual"  # or "auto"
