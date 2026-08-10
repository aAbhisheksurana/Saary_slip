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

        # Set app icon for taskbar & titlebar
        from PyQt6.QtGui import QIcon
        base_dir = Path(__file__).parent.parent
        icon_path = base_dir / "app_icon.png"
        if not icon_path.exists():
            icon_path = base_dir / "data" / "app_icon.png"

        if icon_path.exists():
            app_icon = QIcon(str(icon_path))
            qt_app.setWindowIcon(app_icon)

        # Apply saved user theme preference (Dark Mode / Light Mode / System)
        from app.utils.theme_manager import ThemeManager
        ThemeManager.apply_theme()

        # Windows AppUserModelID for taskbar icon grouping
        if sys.platform == 'win32':
            import ctypes
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AskinSoftech.SalarySlipGenerator.1.0")
            except Exception:
                pass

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
        logger.error(f"ImportError during startup: {e}")
        try:
            from PyQt6.QtWidgets import QApplication, QMessageBox
            if not QApplication.instance():
                app = QApplication(sys.argv)
            QMessageBox.critical(None, "Dependency Error", f"Required dependencies not installed:\n\n{e}\n\nPlease run Setup.bat to install required packages.")
        except Exception:
            print(f"Error: Required dependencies not installed. {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Fatal error during main execution: {e}")
        try:
            from PyQt6.QtWidgets import QApplication, QMessageBox
            if not QApplication.instance():
                app = QApplication(sys.argv)
            QMessageBox.critical(None, "Fatal Startup Error", f"Failed to launch Salary Slip Generator:\n\n{e}\n\nPlease check logs for details or run Setup.bat.")
        except Exception:
            print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
