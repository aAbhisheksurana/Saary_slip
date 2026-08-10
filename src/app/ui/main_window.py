"""Main application window."""

import logging
from PyQt6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QMenuBar,
    QMenu,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

from app.config import Config

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window with tabbed interface."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()
        self.setWindowTitle(f"{Config.APP_TITLE} v{Config.APP_VERSION}")
        self.setGeometry(100, 100, Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT)
        self.setMinimumSize(Config.WINDOW_MIN_WIDTH, Config.WINDOW_MIN_HEIGHT)

        # Create central widget with tabs
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)

        self.tabs = QTabWidget()

        # Create tabs (stubs for now)
        self._create_tabs()

        layout.addWidget(self.tabs)
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        # Create menu bar
        self._create_menu_bar()

        # Create status bar
        self.statusBar().showMessage("Ready")

        logger.info("Main window initialized")

    def _create_tabs(self):
        """Create application tabs."""
        try:
            from app.ui.tabs.firm_management_tab import FirmManagementTab
            from app.ui.tabs.employee_management_tab import EmployeeManagementTab
            from app.ui.tabs.freelancer_supplier_tab import FreelancerSupplierTab
            from app.ui.tabs.payslip_generation_tab import PayslipGenerationTab
            from app.ui.tabs.payment_advice_tab import PaymentAdviceTab
            from app.ui.tabs.settings_tab import SettingsTab

            firm_tab = FirmManagementTab()
            employee_tab = EmployeeManagementTab()
            freelancer_tab = FreelancerSupplierTab()
            payslip_tab = PayslipGenerationTab()
            payment_advice_tab = PaymentAdviceTab()
            settings_tab = SettingsTab()

            logger.info("All tabs loaded successfully")

        except ImportError as e:
            logger.error(f"Error loading tabs: {e}")
            from PyQt6.QtWidgets import QLabel

            firm_tab = QLabel("Error loading Firm Management")
            firm_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            employee_tab = QLabel("Error loading Employee Management")
            employee_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            freelancer_tab = QLabel("Error loading Freelancers & Suppliers")
            freelancer_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            payslip_tab = QLabel("Error loading Payslip Generation")
            payslip_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            payment_advice_tab = QLabel("Error loading Payment Details")
            payment_advice_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            settings_tab = QLabel("Error loading Settings")
            settings_tab.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Add tabs
        self.tabs.addTab(firm_tab, "Firm Management")
        self.tabs.addTab(employee_tab, "Employee Management")
        self.tabs.addTab(freelancer_tab, "Freelancers & Suppliers")
        self.tabs.addTab(payslip_tab, "Payslip Generation")
        self.tabs.addTab(payment_advice_tab, "Payment Details")
        self.tabs.addTab(settings_tab, "Settings")
        
        # Connect tab change signal to refresh data
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _on_tab_changed(self, index):
        """Refresh tab data when switched to it."""
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        current_tab = self.tabs.widget(index)
        # Call refresh_firms if the tab has it
        if hasattr(current_tab, "refresh_firms"):
            current_tab.refresh_firms()
        # Call refresh_employees if the tab has it
        if hasattr(current_tab, "refresh_employees"):
            current_tab.refresh_employees()
        # Call refresh_freelancers if the tab has it
        if hasattr(current_tab, "refresh_freelancers"):
            current_tab.refresh_freelancers()
        # Call refresh_parties if the tab has it
        if hasattr(current_tab, "refresh_parties"):
            current_tab.refresh_parties()


    def _create_menu_bar(self):
        """Create application menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")
        exit_action = file_menu.addAction("Exit")
        exit_action.triggered.connect(self.close)

        # View Menu (Theme Switcher)
        view_menu = menubar.addMenu("View")
        theme_menu = view_menu.addMenu("🎨 Appearance / Theme")

        light_action = theme_menu.addAction("☀️ Light Mode")
        light_action.triggered.connect(lambda: self._set_theme("light"))

        dark_action = theme_menu.addAction("🌙 Dark Mode")
        dark_action.triggered.connect(lambda: self._set_theme("dark"))

        system_action = theme_menu.addAction("💻 System Default")
        system_action.triggered.connect(lambda: self._set_theme("system"))

        # Reports menu
        reports_menu = menubar.addMenu("Reports")
        tds_action = reports_menu.addAction("📊 TDS Compliance Sheet...")
        tds_action.triggered.connect(self._open_tds_dialog)

        # Help menu
        help_menu = menubar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self._show_about)

    def _set_theme(self, theme_name: str):
        """Switch application theme live."""
        from app.utils.theme_manager import ThemeManager
        ThemeManager.apply_theme(theme_name)
        mode_label = "Dark Mode 🌙" if theme_name == "dark" else ("Light Mode ☀️" if theme_name == "light" else "System Default 💻")
        self.statusBar().showMessage(f"Theme switched to {mode_label}", 3000)

    def _open_tds_dialog(self):
        """Open TDS Compliance dialog."""
        try:
            from app.ui.dialogs.tds_compliance_dialog import TDSComplianceDialog
            dialog = TDSComplianceDialog(self)
            dialog.exec()
        except Exception as e:
            logger.error(f"Error opening TDS Compliance Dialog: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Failed to open TDS Compliance sheet: {e}")

    def _show_about(self):
        """Show about dialog."""
        QMessageBox.information(
            self,
            "About",
            f"{Config.APP_TITLE}\nVersion {Config.APP_VERSION}\n\n"
            f"A desktop application for generating customized salary payslips.",
        )
