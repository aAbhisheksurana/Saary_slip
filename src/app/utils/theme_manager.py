"""Theme manager for handling Light Mode and Dark Mode."""

import logging
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QSettings

logger = logging.getLogger(__name__)

DARK_THEME_QSS = """
QMainWindow, QDialog, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
}
QTabWidget::pane {
    border: 1px solid #45475a;
    background-color: #1e1e2e;
}
QTabBar::tab {
    background: #313244;
    color: #cdd6f4;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #45475a;
    color: #89b4fa;
    font-weight: bold;
}
QLineEdit, QSpinBox, QComboBox, QTextEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #585b70;
    border-radius: 4px;
    padding: 4px;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #89b4fa;
}
QTableWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    gridline-color: #45475a;
    border: 1px solid #45475a;
}
QHeaderView::section {
    background-color: #313244;
    color: #cdd6f4;
    padding: 5px;
    border: 1px solid #45475a;
    font-weight: bold;
}
QGroupBox {
    border: 1px solid #45475a;
    border-radius: 6px;
    margin-top: 6px;
    padding-top: 10px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    color: #89b4fa;
}
QListWidget {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
}
QListWidget::item:selected {
    background-color: #45475a;
    color: #89b4fa;
}
"""

LIGHT_THEME_QSS = """
QMainWindow, QDialog, QWidget {
    background-color: #f8f9fa;
    color: #212529;
}
QTabWidget::pane {
    border: 1px solid #dee2e6;
    background-color: #ffffff;
}
QTabBar::tab {
    background: #e9ecef;
    color: #495057;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #1976D2;
    font-weight: bold;
}
QLineEdit, QSpinBox, QComboBox, QTextEdit {
    background-color: #ffffff;
    color: #212529;
    border: 1px solid #ced4da;
    border-radius: 4px;
    padding: 4px;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #1976D2;
}
QTableWidget {
    background-color: #ffffff;
    color: #212529;
    gridline-color: #dee2e6;
    border: 1px solid #dee2e6;
}
QHeaderView::section {
    background-color: #f1f3f5;
    color: #212529;
    padding: 5px;
    border: 1px solid #dee2e6;
    font-weight: bold;
}
QGroupBox {
    border: 1px solid #ced4da;
    border-radius: 6px;
    margin-top: 6px;
    padding-top: 10px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    color: #1976D2;
}
QListWidget {
    background-color: #ffffff;
    color: #212529;
    border: 1px solid #ced4da;
    border-radius: 4px;
}
QListWidget::item:selected {
    background-color: #e3f2fd;
    color: #0d47a1;
}
"""

class ThemeManager:
    """Manager for applying and persisting application themes."""

    SETTINGS_KEY = "user_theme_preference"

    @staticmethod
    def get_saved_theme() -> str:
        """Get saved theme preference ('light', 'dark', or 'system')."""
        settings = QSettings("AskinSoftech", "SalarySlipGenerator")
        return settings.value(ThemeManager.SETTINGS_KEY, "system")

    @staticmethod
    def save_theme(theme_name: str):
        """Save theme preference ('light', 'dark', or 'system')."""
        settings = QSettings("AskinSoftech", "SalarySlipGenerator")
        settings.setValue(ThemeManager.SETTINGS_KEY, theme_name)

    @staticmethod
    def apply_theme(theme_name: str = None):
        """Apply theme stylesheet to current QApplication instance."""
        app = QApplication.instance()
        if not app:
            return

        if theme_name is None:
            theme_name = ThemeManager.get_saved_theme()

        theme_name = str(theme_name).lower()

        if theme_name == "dark":
            app.setStyleSheet(DARK_THEME_QSS)
            logger.info("Applied Dark Theme")
        elif theme_name == "light":
            app.setStyleSheet(LIGHT_THEME_QSS)
            logger.info("Applied Light Theme")
        else:
            # System default
            app.setStyleSheet("")
            logger.info("Applied System Default Theme")

        ThemeManager.save_theme(theme_name)
