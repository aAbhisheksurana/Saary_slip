"""Entry point for Salary Slip Generator application."""

import sys
import logging
from pathlib import Path

# Add src directory and bundle directory to path for imports
src_dir = Path(__file__).parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

if getattr(sys, 'frozen', False):
    meipass = Path(getattr(sys, '_MEIPASS', src_dir))
    if str(meipass) not in sys.path:
        sys.path.insert(0, str(meipass))
    if str(meipass / "src") not in sys.path:
        sys.path.insert(0, str(meipass / "src"))

from app.config import Config
from app.db import init_db
from app.utils.logger import configure_logging

logger = logging.getLogger(__name__)

def handle_uncaught_exception(exctype, value, tb):
    import traceback
    err_str = "".join(traceback.format_exception(exctype, value, tb))
    logger.critical(f"Uncaught Exception:\n{err_str}")
    try:
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.critical(None, "Application Error", f"An unexpected error occurred:\n\n{value}")
    except Exception:
        pass

sys.excepthook = handle_uncaught_exception

import time

def main():
    """Initialize and run the application."""
    try:
        # Configure logging
        configure_logging()
        logger.info("Starting Salary Slip Generator...")

        # Import PyQt6 components
        from PyQt6.QtWidgets import QApplication
        from app.ui.splash_screen import SplashScreen
        from app.ui.main_window import MainWindow

        # Create PyQt application
        qt_app = QApplication(sys.argv)
        qt_app.setApplicationName(Config.APP_TITLE)
        qt_app.setApplicationVersion(Config.APP_VERSION)

        # 1. Show Splash Screen with Askin Softech logo
        splash = SplashScreen()
        splash.show()
        qt_app.processEvents()

        splash.set_progress(25, "Initializing Database...")
        logger.info(f"Initializing database at {Config.DATABASE_PATH}")
        engine = init_db(Config.DATABASE_URI)
        logger.info("Database initialized successfully")
        qt_app.processEvents()

        splash.set_progress(60, "Loading Firms & Employees...")
        qt_app.processEvents()

        splash.set_progress(85, "Creating Main Dashboard...")
        logger.info("Creating main window...")
        main_window = MainWindow()
        qt_app.processEvents()

        splash.set_progress(100, "Developed by Askin Softech - Ready!")
        qt_app.processEvents()

        # Hide splash and show main window
        main_window.show()
        splash.finish(main_window)

        logger.info("Application started successfully")

        # Run application event loop
        sys.exit(qt_app.exec())

    except ImportError as e:
        print(f"Error: Required dependencies not installed. {e}")
        print("Please run: pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
