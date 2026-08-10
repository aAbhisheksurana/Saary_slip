"""Dialogs for employee management."""

import logging
from decimal import Decimal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QSpinBox,
    QPushButton,
    QMessageBox,
    QScrollArea,
    QWidget,
)
from PyQt6.QtCore import Qt

logger = logging.getLogger(__name__)


class AddEmployeeDialog(QDialog):
    """Dialog to add a new employee or freelancer."""

    def __init__(self, parent=None, firm_id=None, default_type: str = "Employee"):
        """Initialize add employee dialog."""
        super().__init__(parent)
        self.firm_id = firm_id
        self.default_type = default_type
        self.is_non_employee = str(default_type).lower() not in ("employee", "intern")

        title_text = "Add Freelancer / Supplier" if self.is_non_employee else "Add Employee"
        self.setWindowTitle(title_text)
        self.setGeometry(100, 100, 520, 680)
        self.init_ui()

    def init_ui(self):
        """Initialize dialog UI."""
        main_layout = QVBoxLayout(self)

        # Scroll Area for clean scrollable form
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)

        # Firm Name Banner at top
        if self.firm_id:
            try:
                from app.services import FirmService
                firm = FirmService.get_firm(self.firm_id)
                if firm:
                    firm_banner = QLabel(f"🏢 <b>Firm / Company:</b> {firm.name}")
                    firm_banner.setStyleSheet("font-size: 13px; font-weight: bold; background-color: #e3f2fd; color: #0d47a1; border: 1px solid #90caf9; border-radius: 4px; padding: 6px 10px; margin-bottom: 8px;")
                    layout.addWidget(firm_banner)
            except Exception as e:
                logger.error(f"Error loading firm name for banner: {e}")

        # Name
        layout.addWidget(QLabel("Name *"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        # Designation
        layout.addWidget(QLabel("Designation / Profession *"))
        self.designation_input = QLineEdit()
        layout.addWidget(self.designation_input)

        # Employee Type or Category
        if self.is_non_employee:
            layout.addWidget(QLabel("Category / Type (e.g. Freelancer, Landlord, Supplier)"))
            self.type_input = QLineEdit(self.default_type or "Freelancer")
            self.type_input.setPlaceholderText("e.g. Freelancer, Landlord, Supplier, Consultant")
            layout.addWidget(self.type_input)
        else:
            layout.addWidget(QLabel("Type"))
            self.type_combo = QComboBox()
            self.type_combo.addItems(["Employee", "Intern"])
            self.type_combo.setCurrentText(self.default_type if self.default_type in ("Employee", "Intern") else "Employee")
            layout.addWidget(self.type_combo)

        # Base Pay / Retainer Fee / Academic Allowance
        base_pay_label_text = "Base Fee / Retainer (₹) *" if self.is_non_employee else "Base Pay (₹) *"
        self.base_pay_label = QLabel(base_pay_label_text)
        layout.addWidget(self.base_pay_label)
        self.base_pay_input = QLineEdit()
        self.base_pay_input.setText("0")
        layout.addWidget(self.base_pay_input)

        # Grade (Regular Employees only)
        self.grade_label = QLabel("Grade")
        self.grade_input = QLineEdit()
        if not self.is_non_employee:
            layout.addWidget(self.grade_label)
            layout.addWidget(self.grade_input)

        # Tax Regime (Regular Employees only)
        self.tax_regime_label = QLabel("Tax Regime Opted")
        self.tax_regime_combo = QComboBox()
        self.tax_regime_combo.addItems(["Old", "New"])
        if not self.is_non_employee:
            layout.addWidget(self.tax_regime_label)
            layout.addWidget(self.tax_regime_combo)

        # GSTIN (Non-Employees only)
        self.gstin_label = QLabel("GSTIN Number")
        self.gstin_input = QLineEdit()
        self.gstin_input.setPlaceholderText("e.g. 07AAAAA0000A1Z5")
        if self.is_non_employee:
            layout.addWidget(self.gstin_label)
            layout.addWidget(self.gstin_input)

        # State (Location)
        self.state_label = QLabel("State (Location)")
        layout.addWidget(self.state_label)
        self.state_input = QLineEdit()
        self.state_input.setPlaceholderText("e.g. Delhi, Maharashtra")
        layout.addWidget(self.state_input)

        # Address
        self.address_label = QLabel("Address")
        layout.addWidget(self.address_label)
        self.address_input = QLineEdit()
        self.address_input.setPlaceholderText("e.g. 123 Main Street, Jaipur")
        layout.addWidget(self.address_input)

        # PAN
        layout.addWidget(QLabel("PAN Number"))
        self.pan_input = QLineEdit()
        layout.addWidget(self.pan_input)

        # Bank Details Section
        layout.addWidget(QLabel("<b>Beneficiary Bank Details:</b>"))
        
        layout.addWidget(QLabel("Account Holder Name"))
        self.account_holder_name_input = QLineEdit()
        self.account_holder_name_input.setPlaceholderText("e.g. Rahul Sharma")
        layout.addWidget(self.account_holder_name_input)

        layout.addWidget(QLabel("Bank Name"))
        self.bank_name_input = QLineEdit()
        self.bank_name_input.setPlaceholderText("e.g. HDFC Bank, ICICI Bank")
        layout.addWidget(self.bank_name_input)

        layout.addWidget(QLabel("Account Number"))
        self.account_number_input = QLineEdit()
        self.account_number_input.setPlaceholderText("e.g. 5010023456789")
        layout.addWidget(self.account_number_input)

        layout.addWidget(QLabel("IFSC Code"))
        self.ifsc_code_input = QLineEdit()
        self.ifsc_code_input.setPlaceholderText("e.g. HDFC0001234")
        layout.addWidget(self.ifsc_code_input)

        # Email
        layout.addWidget(QLabel("Email"))
        self.email_input = QLineEdit()
        layout.addWidget(self.email_input)

        # Phone
        layout.addWidget(QLabel("Phone"))
        self.phone_input = QLineEdit()
        layout.addWidget(self.phone_input)

        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        main_layout.addLayout(button_layout)

        if not self.is_non_employee:
            self.type_combo.currentTextChanged.connect(self.on_employee_type_changed)
            self.on_employee_type_changed(self.type_combo.currentText())

    def on_employee_type_changed(self, text):
        """Update field labels and visibility when employee type changes."""
        if text == "Intern":
            self.base_pay_label.setText("Academic Allowance (Stipend) (₹) *")
            self.grade_label.hide()
            self.grade_input.hide()
            self.tax_regime_label.hide()
            self.tax_regime_combo.hide()
        else:
            self.base_pay_label.setText("Base Pay (₹) *")
            self.grade_label.show()
            self.grade_input.show()
            self.tax_regime_label.show()
            self.tax_regime_combo.show()

    def save(self):
        """Validate and accept dialog."""
        if not self.name_input.text() or not self.designation_input.text():
            QMessageBox.warning(
                self, "Validation", "Name and Designation are required"
            )
            return

        try:
            Decimal(self.base_pay_input.text())
        except:
            QMessageBox.warning(self, "Validation", "Base Pay must be a valid number")
            return

        self.accept()

    def get_employee_data(self):
        """Get employee data from dialog."""
        emp_type = self.type_input.text().strip() if self.is_non_employee else self.type_combo.currentText()
        if not emp_type:
            emp_type = "Freelancer" if self.is_non_employee else "Employee"

        return {
            "name": self.name_input.text(),
            "designation": self.designation_input.text(),
            "base_pay": Decimal(self.base_pay_input.text()),
            "grade": self.grade_input.text() if not self.is_non_employee else "",
            "employee_type": emp_type,
            "tax_regime": self.tax_regime_combo.currentText() if not self.is_non_employee else "Old",
            "gst_number": self.gstin_input.text() if self.is_non_employee else "",
            "state": self.state_input.text(),
            "address": self.address_input.text(),
            "pan_number": self.pan_input.text(),
            "account_holder_name": self.account_holder_name_input.text(),
            "bank_name": self.bank_name_input.text(),
            "account_number": self.account_number_input.text(),
            "ifsc_code": self.ifsc_code_input.text(),
            "email": self.email_input.text(),
            "phone": self.phone_input.text(),
        }


class EditEmployeeDialog(QDialog):
    """Dialog to edit an existing employee."""

    def __init__(self, parent=None, employee=None):
        """Initialize edit employee dialog."""
        super().__init__(parent)
        self.employee = employee

        emp_type_val = self.employee.employee_type.value if hasattr(self.employee.employee_type, 'value') else str(self.employee.employee_type)
        self.is_non_employee = str(emp_type_val).strip().lower() not in ("employee", "intern")

        self.setWindowTitle(f"Edit {'Party' if self.is_non_employee else 'Employee'} - {employee.name}")
        self.setGeometry(100, 100, 520, 680)
        self.init_ui()
        self.populate_data()

    def init_ui(self):
        """Initialize dialog UI."""
        main_layout = QVBoxLayout(self)

        # Scroll Area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        layout = QVBoxLayout(scroll_content)

        # Firm Name Banner at top
        if self.employee and getattr(self.employee, 'firm_id', None):
            try:
                from app.services import FirmService
                firm = FirmService.get_firm(self.employee.firm_id)
                if firm:
                    firm_banner = QLabel(f"🏢 <b>Firm / Company:</b> {firm.name}")
                    firm_banner.setStyleSheet("font-size: 13px; font-weight: bold; background-color: #e3f2fd; color: #0d47a1; border: 1px solid #90caf9; border-radius: 4px; padding: 6px 10px; margin-bottom: 8px;")
                    layout.addWidget(firm_banner)
            except Exception as e:
                logger.error(f"Error loading firm name for banner: {e}")

        # Name
        layout.addWidget(QLabel("Name *"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        # Designation
        layout.addWidget(QLabel("Designation / Profession *"))
        self.designation_input = QLineEdit()
        layout.addWidget(self.designation_input)

        # Employee Type or Category
        if self.is_non_employee:
            layout.addWidget(QLabel("Category / Type (e.g. Freelancer, Landlord, Supplier)"))
            self.type_input = QLineEdit()
            self.type_input.setPlaceholderText("e.g. Freelancer, Landlord, Supplier, Consultant")
            layout.addWidget(self.type_input)
        else:
            layout.addWidget(QLabel("Type"))
            self.type_combo = QComboBox()
            self.type_combo.addItems(["Employee", "Intern"])
            layout.addWidget(self.type_combo)

        # Base Pay / Retainer Fee
        base_pay_label_text = "Base Fee / Retainer (₹) *" if self.is_non_employee else "Base Pay (₹) *"
        self.base_pay_label = QLabel(base_pay_label_text)
        layout.addWidget(self.base_pay_label)
        self.base_pay_input = QLineEdit()
        layout.addWidget(self.base_pay_input)

        # Grade (Regular Employees only)
        self.grade_label = QLabel("Grade")
        self.grade_input = QLineEdit()
        if not self.is_non_employee:
            layout.addWidget(self.grade_label)
            layout.addWidget(self.grade_input)

        # Tax Regime (Regular Employees only)
        self.tax_regime_label = QLabel("Tax Regime Opted")
        self.tax_regime_combo = QComboBox()
        self.tax_regime_combo.addItems(["Old", "New"])
        if not self.is_non_employee:
            layout.addWidget(self.tax_regime_label)
            layout.addWidget(self.tax_regime_combo)

        # GSTIN (Non-Employees only)
        self.gstin_label = QLabel("GSTIN Number")
        self.gstin_input = QLineEdit()
        self.gstin_input.setPlaceholderText("e.g. 07AAAAA0000A1Z5")
        if self.is_non_employee:
            layout.addWidget(self.gstin_label)
            layout.addWidget(self.gstin_input)

        # State (Location)
        self.state_label = QLabel("State (Location)")
        layout.addWidget(self.state_label)
        self.state_input = QLineEdit()
        self.state_input.setPlaceholderText("e.g. Delhi, Maharashtra")
        layout.addWidget(self.state_input)

        # Address
        self.address_label = QLabel("Address")
        layout.addWidget(self.address_label)
        self.address_input = QLineEdit()
        self.address_input.setPlaceholderText("e.g. 123 Main Street, Jaipur")
        layout.addWidget(self.address_input)

        # PAN
        layout.addWidget(QLabel("PAN Number"))
        self.pan_input = QLineEdit()
        layout.addWidget(self.pan_input)

        # Bank Details Section
        layout.addWidget(QLabel("<b>Beneficiary Bank Details:</b>"))

        layout.addWidget(QLabel("Account Holder Name"))
        self.account_holder_name_input = QLineEdit()
        self.account_holder_name_input.setPlaceholderText("e.g. Rahul Sharma")
        layout.addWidget(self.account_holder_name_input)

        layout.addWidget(QLabel("Bank Name"))
        self.bank_name_input = QLineEdit()
        self.bank_name_input.setPlaceholderText("e.g. HDFC Bank, ICICI Bank")
        layout.addWidget(self.bank_name_input)

        layout.addWidget(QLabel("Account Number"))
        self.account_number_input = QLineEdit()
        self.account_number_input.setPlaceholderText("e.g. 5010023456789")
        layout.addWidget(self.account_number_input)

        layout.addWidget(QLabel("IFSC Code"))
        self.ifsc_code_input = QLineEdit()
        self.ifsc_code_input.setPlaceholderText("e.g. HDFC0001234")
        layout.addWidget(self.ifsc_code_input)

        # Email
        layout.addWidget(QLabel("Email"))
        self.email_input = QLineEdit()
        layout.addWidget(self.email_input)

        # Phone
        layout.addWidget(QLabel("Phone"))
        self.phone_input = QLineEdit()
        layout.addWidget(self.phone_input)

        # Status
        layout.addWidget(QLabel("Status"))
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Active", "Inactive"])
        layout.addWidget(self.status_combo)

        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        main_layout.addLayout(button_layout)

        if not self.is_non_employee:
            self.type_combo.currentTextChanged.connect(self.on_employee_type_changed)

    def on_employee_type_changed(self, text):
        """Update field labels and visibility when employee type changes."""
        if text == "Intern":
            self.base_pay_label.setText("Academic Allowance (Stipend) (₹) *")
            self.grade_label.hide()
            self.grade_input.hide()
            self.tax_regime_label.hide()
            self.tax_regime_combo.hide()
        else:
            self.base_pay_label.setText("Base Pay (₹) *")
            self.grade_label.show()
            self.grade_input.show()
            self.tax_regime_label.show()
            self.tax_regime_combo.show()

    def populate_data(self):
        """Populate dialog with employee data."""
        self.name_input.setText(self.employee.name or "")
        self.designation_input.setText(self.employee.designation or "")
        self.base_pay_input.setText(str(self.employee.base_pay))
        emp_type_val = self.employee.employee_type.value if hasattr(self.employee.employee_type, 'value') else str(self.employee.employee_type)

        if self.is_non_employee:
            self.type_input.setText(str(emp_type_val or "Freelancer"))
            self.setWindowTitle(f"Edit {emp_type_val} - {self.employee.name}")
        else:
            self.grade_input.setText(self.employee.grade or "")
            tax_regime = getattr(self.employee, 'tax_regime', 'Old')
            self.tax_regime_combo.setCurrentText(tax_regime)
            selected_type = "Intern" if str(emp_type_val).lower() == "intern" else "Employee"
            self.type_combo.setCurrentText(selected_type)
            self.on_employee_type_changed(selected_type)
            self.setWindowTitle(f"Edit Employee - {self.employee.name}")

        self.gstin_input.setText(getattr(self.employee, 'gst_number', '') or "")
        self.state_input.setText(getattr(self.employee, 'state', '') or "")
        self.address_input.setText(getattr(self.employee, 'address', '') or "")
        self.pan_input.setText(self.employee.pan_number or "")
        self.account_holder_name_input.setText(getattr(self.employee, 'account_holder_name', '') or "")
        self.bank_name_input.setText(getattr(self.employee, 'bank_name', '') or "")
        self.account_number_input.setText(getattr(self.employee, 'account_number', '') or "")
        self.ifsc_code_input.setText(getattr(self.employee, 'ifsc_code', '') or "")
        self.email_input.setText(self.employee.email or "")
        self.phone_input.setText(self.employee.phone or "")
        status = "Active" if self.employee.is_active else "Inactive"
        self.status_combo.setCurrentText(status)

    def save(self):
        """Validate and accept dialog."""
        try:
            Decimal(self.base_pay_input.text())
        except:
            QMessageBox.warning(self, "Validation", "Base Pay must be a valid number")
            return
        self.accept()

    def get_employee_data(self):
        """Get employee data from dialog."""
        emp_type = self.type_input.text().strip() if self.is_non_employee else self.type_combo.currentText()
        if not emp_type:
            emp_type = "Freelancer" if self.is_non_employee else "Employee"

        return {
            "name": self.name_input.text(),
            "designation": self.designation_input.text(),
            "base_pay": Decimal(self.base_pay_input.text()),
            "grade": self.grade_input.text() if not self.is_non_employee else "",
            "employee_type": emp_type,
            "tax_regime": self.tax_regime_combo.currentText() if not self.is_non_employee else "Old",
            "gst_number": self.gstin_input.text() if self.is_non_employee else "",
            "state": self.state_input.text(),
            "address": self.address_input.text(),
            "pan_number": self.pan_input.text(),
            "account_holder_name": self.account_holder_name_input.text(),
            "bank_name": self.bank_name_input.text(),
            "account_number": self.account_number_input.text(),
            "ifsc_code": self.ifsc_code_input.text(),
            "email": self.email_input.text(),
            "phone": self.phone_input.text(),
            "is_active": self.status_combo.currentText() == "Active",
        }
