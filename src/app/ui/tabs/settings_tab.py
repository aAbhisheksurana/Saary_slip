"""Settings tab."""

import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
)
from PyQt6.QtCore import Qt

from app.config import Config
from app.services import FirmService

logger = logging.getLogger(__name__)


class SettingsTab(QWidget):
    """Tab for application settings."""

    def __init__(self):
        """Initialize the Settings tab."""
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()

        # Title
        title = QLabel("Settings & Configuration")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)

        # Create tabs
        settings_tabs = QTabWidget()

        # Application Settings Tab
        app_tab = self.create_app_settings()
        settings_tabs.addTab(app_tab, "Application")

        # Paths Tab
        paths_tab = self.create_paths_settings()
        settings_tabs.addTab(paths_tab, "Paths")

        # About Tab
        about_tab = self.create_about()
        settings_tabs.addTab(about_tab, "About")

        layout.addWidget(settings_tabs)
        self.setLayout(layout)

    def create_app_settings(self):
        """Create application settings panel."""
        widget = QWidget()
        layout = QVBoxLayout()

        # Application Title
        layout.addWidget(QLabel("Application Information"))
        layout.addWidget(
            QLabel(f"<b>Application:</b> {Config.APP_TITLE}")
        )
        layout.addWidget(
            QLabel(f"<b>Version:</b> {Config.APP_VERSION}")
        )
        layout.addWidget(
            QLabel(f"<b>Author:</b> {Config.APP_AUTHOR}")
        )

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Database Information"))

        db_info_layout = QHBoxLayout()
        db_info_layout.addWidget(QLabel("Database Path:"))
        self.db_path_label = QLineEdit()
        self.db_path_label.setText(str(Config.DATABASE_PATH))
        self.db_path_label.setReadOnly(True)
        db_info_layout.addWidget(self.db_path_label)
        layout.addLayout(db_info_layout)

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Firm Information"))

        # Get firm count
        try:
            firms = FirmService.get_all_firms()
            firm_count = len(firms)
            layout.addWidget(
                QLabel(f"<b>Total Firms:</b> {firm_count}")
            )
        except Exception as e:
            logger.error(f"Error getting firm count: {e}")

        # Theme / Appearance Selection
        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Appearance / Theme Settings"))
        
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("App Theme Mode:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("System Default 💻", "system")
        self.theme_combo.addItem("Light Mode ☀️", "light")
        self.theme_combo.addItem("Dark Mode 🌙", "dark")

        from app.utils.theme_manager import ThemeManager
        saved_theme = ThemeManager.get_saved_theme()
        idx = self.theme_combo.findData(saved_theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)

        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        theme_layout.addWidget(self.theme_combo)
        layout.addLayout(theme_layout)

        layout.addStretch()

        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)

        widget.setLayout(layout)
        return widget

    def create_paths_settings(self):
        """Create paths settings panel."""
        widget = QWidget()
        layout = QVBoxLayout()

        layout.addWidget(QLabel("File Paths Configuration"))

        # Data Directory
        data_layout = QHBoxLayout()
        data_layout.addWidget(QLabel("Data Directory:"))
        self.data_path_label = QLineEdit()
        self.data_path_label.setText(str(Config.DATA_DIR))
        self.data_path_label.setReadOnly(True)
        data_layout.addWidget(self.data_path_label)
        data_btn = QPushButton("Open")
        data_btn.clicked.connect(self.open_data_directory)
        data_layout.addWidget(data_btn)
        layout.addLayout(data_layout)

        # Logos Directory
        logos_layout = QHBoxLayout()
        logos_layout.addWidget(QLabel("Logos Directory:"))
        self.logos_path_label = QLineEdit()
        self.logos_path_label.setText(str(Config.LOGOS_DIR))
        self.logos_path_label.setReadOnly(True)
        logos_layout.addWidget(self.logos_path_label)
        logos_btn = QPushButton("Open")
        logos_btn.clicked.connect(self.open_logos_directory)
        logos_layout.addWidget(logos_btn)
        layout.addLayout(logos_layout)

        # PDF Output Directory
        pdf_layout = QHBoxLayout()
        pdf_layout.addWidget(QLabel("PDF Output Directory:"))
        self.pdf_path_label = QLineEdit()
        self.pdf_path_label.setText(str(Config.PDF_OUTPUT_DIR))
        self.pdf_path_label.setReadOnly(True)
        pdf_layout.addWidget(self.pdf_path_label)
        pdf_btn = QPushButton("Open")
        pdf_btn.clicked.connect(self.open_pdf_directory)
        pdf_layout.addWidget(pdf_btn)
        layout.addLayout(pdf_layout)

        # Logs Directory
        logs_layout = QHBoxLayout()
        logs_layout.addWidget(QLabel("Logs Directory:"))
        logs_path = Config.BASE_DIR / "logs"
        self.logs_path_label = QLineEdit()
        self.logs_path_label.setText(str(logs_path))
        self.logs_path_label.setReadOnly(True)
        logs_layout.addWidget(self.logs_path_label)
        logs_btn = QPushButton("Open")
        logs_btn.clicked.connect(
            lambda: self.open_directory(str(logs_path))
        )
        logs_layout.addWidget(logs_btn)
        layout.addLayout(logs_layout)

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("PDF Configuration"))
        layout.addWidget(
            QLabel(f"<b>Page Size:</b> A4 ({Config.PAGE_WIDTH/72:.1f}\" x {Config.PAGE_HEIGHT/72:.1f}\")")
        )
        layout.addWidget(
            QLabel(f"<b>Margin:</b> {Config.MARGIN/72:.2f}\"")
        )
        layout.addWidget(
            QLabel(f"<b>Default Font:</b> {Config.DEFAULT_FONT}")
        )

        layout.addStretch()

        layout.addWidget(QLabel(""))
        clear_btn = QPushButton("Clear Generated PDFs")
        clear_btn.setStyleSheet("background-color: #ff9800; color: white; padding: 5px;")
        clear_btn.clicked.connect(self.clear_pdfs)
        layout.addWidget(clear_btn)

        widget.setLayout(layout)
        return widget

    def create_about(self):
        """Create about panel."""
        widget = QWidget()
        layout = QVBoxLayout()

        layout.addWidget(QLabel("About Salary Slip Generator"))
        layout.addWidget(QLabel(""))
        layout.addWidget(
            QLabel(
                "<b>Salary Slip Generator</b><br>"
                "A desktop application for generating customized salary payslips<br>"
                "for multiple firms and employees."
            )
        )

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("<b>Features:</b>"))
        features = [
            "• Multi-firm support with unique names",
            "• Employee/contractor/intern management",
            "• Logo upload with validation",
            "• Auto and manual payslip calculation modes",
            "• PDF generation with professional formatting",
            "• Amount to words conversion (Indian system)",
            "• Cross-platform support (Windows, macOS, Linux)",
            "• SQLite database with relationships",
            "• Comprehensive error handling and logging",
        ]
        for feature in features:
            layout.addWidget(QLabel(feature))

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("<b>Technology Stack:</b>"))
        layout.addWidget(QLabel("• PyQt6 - User Interface"))
        layout.addWidget(QLabel("• SQLAlchemy - ORM"))
        layout.addWidget(QLabel("• SQLite - Database"))
        layout.addWidget(QLabel("• ReportLab - PDF Generation"))

        layout.addWidget(QLabel(""))
        layout.addWidget(
            QLabel(
                f"<b>Version:</b> {Config.APP_VERSION}<br>"
                f"<b>Author:</b> {Config.APP_AUTHOR}"
            )
        )

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    def save_settings(self):
        """Save settings."""
        QMessageBox.information(
            self, "Settings", "Settings saved successfully"
        )

    def open_data_directory(self):
        """Open data directory."""
        self.open_directory(str(Config.DATA_DIR))

    def open_logos_directory(self):
        """Open logos directory."""
        self.open_directory(str(Config.LOGOS_DIR))

    def open_pdf_directory(self):
        """Open PDF output directory."""
        self.open_directory(str(Config.PDF_OUTPUT_DIR))

    @staticmethod
    def open_directory(path):
        """Open a directory in file explorer."""
        try:
            import subprocess
            import platform

            path_obj = Path(path)
            if not path_obj.exists():
                path_obj.mkdir(parents=True, exist_ok=True)

            if platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", path])
            elif platform.system() == "Windows":
                subprocess.Popen(["explorer", path])
            else:  # Linux
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            logger.error(f"Error opening directory: {e}")
            QMessageBox.critical(
                None, "Error", f"Could not open directory: {e}"
            )

    def clear_pdfs(self):
        """Clear generated PDFs."""
        reply = QMessageBox.question(
            self,
            "Confirm Clear",
            "Are you sure you want to delete all generated payslip PDFs?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                import shutil

                if Config.PDF_OUTPUT_DIR.exists():
                    shutil.rmtree(Config.PDF_OUTPUT_DIR)
                    Config.PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                    QMessageBox.information(
                        self, "Success", "All PDFs cleared successfully"
                    )
                    logger.info("All PDFs cleared")
            except Exception as e:
                logger.error(f"Error clearing PDFs: {e}")
                QMessageBox.critical(self, "Error", f"Error clearing PDFs: {e}")

    def on_theme_changed(self):
        """Handle theme dropdown change."""
        theme_data = self.theme_combo.currentData()
        from app.utils.theme_manager import ThemeManager
        ThemeManager.apply_theme(theme_data)
