"""Dialogs for firm management with multiple bank accounts support."""

import logging
import os
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QScrollArea,
    QWidget,
    QGroupBox,
    QFormLayout,
    QMessageBox,
    QFileDialog,
)
from PyQt6.QtCore import Qt

logger = logging.getLogger(__name__)


class BankAccountCardWidget(QGroupBox):
    """Widget representing a single bank account form within Firm Dialog."""

    def __init__(self, index=1, parent=None, on_remove=None):
        super().__init__(parent)
        self.setTitle(f"Bank Account #{index}")
        self.on_remove = on_remove
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #CCCCCC;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        layout = QFormLayout(self)
        layout.setContentsMargins(10, 15, 10, 10)

        self.bank_name_input = QLineEdit()
        self.bank_name_input.setPlaceholderText("e.g. HDFC Bank")
        layout.addRow("Bank Name:", self.bank_name_input)

        self.account_number_input = QLineEdit()
        self.account_number_input.setPlaceholderText("e.g. 50100012345678")
        layout.addRow("Account Number:", self.account_number_input)

        self.ifsc_input = QLineEdit()
        self.ifsc_input.setPlaceholderText("e.g. HDFC0001234")
        layout.addRow("IFSC Code:", self.ifsc_input)

        self.branch_input = QLineEdit()
        self.branch_input.setPlaceholderText("e.g. Connaught Place, New Delhi")
        layout.addRow("Branch Name:", self.branch_input)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        remove_btn = QPushButton("🗑️ Remove Bank")
        remove_btn.setStyleSheet("color: #D32F2F; border: 1px solid #D32F2F; border-radius: 4px; padding: 4px 10px; font-weight: normal;")
        remove_btn.clicked.connect(self.remove_self)
        btn_layout.addWidget(remove_btn)
        layout.addRow(btn_layout)

    def remove_self(self):
        if self.on_remove:
            self.on_remove(self)

    def get_data(self) -> dict:
        return {
            "bank_name": self.bank_name_input.text().strip(),
            "account_number": self.account_number_input.text().strip(),
            "ifsc": self.ifsc_input.text().strip(),
            "branch": self.branch_input.text().strip(),
        }

    def set_data(self, data: dict):
        if isinstance(data, dict):
            self.bank_name_input.setText(data.get("bank_name", "") or "")
            self.account_number_input.setText(data.get("account_number", "") or "")
            self.ifsc_input.setText(data.get("ifsc", "") or "")
            self.branch_input.setText(data.get("branch", "") or "")


class AddFirmDialog(QDialog):
    """Dialog to add a new firm."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Firm")
        self.resize(540, 720)
        self.logo_path = None
        self.bank_widgets = []
        self.init_ui()
        self.add_bank_account() # Add initial default bank account box

    def init_ui(self):
        """Initialize dialog UI."""
        main_layout = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)

        # Name
        layout.addWidget(QLabel("Firm Name *"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        # Address
        layout.addWidget(QLabel("Address"))
        self.address_input = QTextEdit()
        self.address_input.setFixedHeight(70)
        layout.addWidget(self.address_input)

        # City
        layout.addWidget(QLabel("City"))
        self.city_input = QLineEdit()
        layout.addWidget(self.city_input)

        # State
        layout.addWidget(QLabel("State"))
        self.state_input = QLineEdit()
        layout.addWidget(self.state_input)

        # Postal Code
        layout.addWidget(QLabel("Postal Code"))
        self.postal_code_input = QLineEdit()
        layout.addWidget(self.postal_code_input)

        # Phone
        layout.addWidget(QLabel("Phone"))
        self.phone_input = QLineEdit()
        layout.addWidget(self.phone_input)

        # Email
        layout.addWidget(QLabel("Email"))
        self.email_input = QLineEdit()
        layout.addWidget(self.email_input)

        # Website
        layout.addWidget(QLabel("Website (Optional)"))
        self.website_input = QLineEdit()
        self.website_input.setPlaceholderText("e.g. www.example.com")
        layout.addWidget(self.website_input)

        # HR Contact
        layout.addWidget(QLabel("HR Contact (Optional)"))
        self.hr_contact_input = QLineEdit()
        self.hr_contact_input.setPlaceholderText("e.g. +91 9876543210")
        layout.addWidget(self.hr_contact_input)

        # Accounts Dept Contact
        layout.addWidget(QLabel("Accounts Dept. Contact (Optional)"))
        self.accounts_contact_input = QLineEdit()
        self.accounts_contact_input.setPlaceholderText("e.g. +91 9876543211")
        layout.addWidget(self.accounts_contact_input)

        # PAN
        layout.addWidget(QLabel("PAN Number"))
        self.pan_input = QLineEdit()
        layout.addWidget(self.pan_input)

        # GST
        layout.addWidget(QLabel("GST Number"))
        self.gst_input = QLineEdit()
        layout.addWidget(self.gst_input)

        # Bank Details Section
        bank_header_layout = QHBoxLayout()
        bank_header_layout.addWidget(QLabel("<b>Firm Bank Accounts</b>"))
        add_bank_btn = QPushButton("➕ Add Bank Account")
        add_bank_btn.setStyleSheet("background-color: #1976D2; color: white; padding: 4px 8px; font-weight: bold;")
        add_bank_btn.clicked.connect(self.add_bank_account)
        bank_header_layout.addWidget(add_bank_btn)
        layout.addLayout(bank_header_layout)

        self.banks_container = QWidget()
        self.banks_layout = QVBoxLayout(self.banks_container)
        self.banks_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.banks_container)

        # Logo
        layout.addWidget(QLabel("Firm Logo (Optional)"))
        logo_layout = QHBoxLayout()
        self.logo_path_label = QLabel("No file selected")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_logo)
        logo_layout.addWidget(self.logo_path_label)
        logo_layout.addWidget(browse_btn)
        layout.addLayout(logo_layout)

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        main_layout.addLayout(button_layout)

    def add_bank_account(self, data=None):
        """Add a new bank account entry card to the dialog."""
        idx = len(self.bank_widgets) + 1
        bw = BankAccountCardWidget(index=idx, on_remove=self.remove_bank_account)
        if isinstance(data, dict):
            bw.set_data(data)
        self.bank_widgets.append(bw)
        self.banks_layout.addWidget(bw)

    def remove_bank_account(self, bw):
        """Remove a bank account entry card."""
        if len(self.bank_widgets) <= 1:
            QMessageBox.information(self, "Notice", "At least one bank account entry box should remain.")
            return
        self.banks_layout.removeWidget(bw)
        bw.deleteLater()
        self.bank_widgets.remove(bw)
        for idx, item in enumerate(self.bank_widgets):
            item.setTitle(f"Bank Account #{idx + 1}")

    def save(self):
        """Validate and accept dialog."""
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Validation", "Firm name is required")
            return
        self.accept()

    def browse_logo(self):
        """Open file dialog to select logo."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Firm Logo", "", "Image Files (*.png *.jpg *.jpeg *.bmp);;All Files (*)"
        )
        if file_path:
            self.logo_path = file_path
            self.logo_path_label.setText(os.path.basename(file_path))

    def get_firm_data(self):
        """Get firm data from dialog."""
        bank_list = []
        for bw in self.bank_widgets:
            d = bw.get_data()
            if any(d.values()):
                bank_list.append(d)

        return {
            "name": self.name_input.text().strip(),
            "address": self.address_input.toPlainText().strip(),
            "city": self.city_input.text().strip(),
            "state": self.state_input.text().strip(),
            "postal_code": self.postal_code_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip(),
            "website": self.website_input.text().strip(),
            "hr_contact": self.hr_contact_input.text().strip(),
            "accounts_contact": self.accounts_contact_input.text().strip(),
            "pan_number": self.pan_input.text().strip(),
            "gst_number": self.gst_input.text().strip(),
            "bank_details": bank_list,
            "logo_path": getattr(self, "logo_path", None),
        }


class EditFirmDialog(QDialog):
    """Dialog to edit an existing firm."""

    def __init__(self, parent=None, firm=None):
        super().__init__(parent)
        self.firm = firm
        self.setWindowTitle(f"Edit Firm - {firm.name}")
        self.resize(540, 720)
        self.logo_path = None
        self.bank_widgets = []
        self.init_ui()
        self.populate_data()

    def init_ui(self):
        """Initialize dialog UI."""
        main_layout = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget = QWidget()
        layout = QVBoxLayout(content_widget)

        # Name
        layout.addWidget(QLabel("Firm Name *"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)

        # Address
        layout.addWidget(QLabel("Address"))
        self.address_input = QTextEdit()
        self.address_input.setFixedHeight(70)
        layout.addWidget(self.address_input)

        # City
        layout.addWidget(QLabel("City"))
        self.city_input = QLineEdit()
        layout.addWidget(self.city_input)

        # State
        layout.addWidget(QLabel("State"))
        self.state_input = QLineEdit()
        layout.addWidget(self.state_input)

        # Postal Code
        layout.addWidget(QLabel("Postal Code"))
        self.postal_code_input = QLineEdit()
        layout.addWidget(self.postal_code_input)

        # Phone
        layout.addWidget(QLabel("Phone"))
        self.phone_input = QLineEdit()
        layout.addWidget(self.phone_input)

        # Email
        layout.addWidget(QLabel("Email"))
        self.email_input = QLineEdit()
        layout.addWidget(self.email_input)

        # Website
        layout.addWidget(QLabel("Website (Optional)"))
        self.website_input = QLineEdit()
        self.website_input.setPlaceholderText("e.g. www.example.com")
        layout.addWidget(self.website_input)

        # HR Contact
        layout.addWidget(QLabel("HR Contact (Optional)"))
        self.hr_contact_input = QLineEdit()
        self.hr_contact_input.setPlaceholderText("e.g. +91 9876543210")
        layout.addWidget(self.hr_contact_input)

        # Accounts Dept Contact
        layout.addWidget(QLabel("Accounts Dept. Contact (Optional)"))
        self.accounts_contact_input = QLineEdit()
        self.accounts_contact_input.setPlaceholderText("e.g. +91 9876543211")
        layout.addWidget(self.accounts_contact_input)

        # PAN
        layout.addWidget(QLabel("PAN Number"))
        self.pan_input = QLineEdit()
        layout.addWidget(self.pan_input)

        # GST
        layout.addWidget(QLabel("GST Number"))
        self.gst_input = QLineEdit()
        layout.addWidget(self.gst_input)

        # Bank Details Section
        bank_header_layout = QHBoxLayout()
        bank_header_layout.addWidget(QLabel("<b>Firm Bank Accounts</b>"))
        add_bank_btn = QPushButton("➕ Add Bank Account")
        add_bank_btn.setStyleSheet("background-color: #1976D2; color: white; padding: 4px 8px; font-weight: bold;")
        add_bank_btn.clicked.connect(self.add_bank_account)
        bank_header_layout.addWidget(add_bank_btn)
        layout.addLayout(bank_header_layout)

        self.banks_container = QWidget()
        self.banks_layout = QVBoxLayout(self.banks_container)
        self.banks_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.banks_container)

        # Logo
        layout.addWidget(QLabel("Firm Logo (Optional)"))
        logo_layout = QHBoxLayout()
        self.logo_path_label = QLabel("No file selected")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_logo)
        logo_layout.addWidget(self.logo_path_label)
        logo_layout.addWidget(browse_btn)
        layout.addLayout(logo_layout)

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        main_layout.addLayout(button_layout)

    def add_bank_account(self, data=None):
        """Add a new bank account entry card to the dialog."""
        idx = len(self.bank_widgets) + 1
        bw = BankAccountCardWidget(index=idx, on_remove=self.remove_bank_account)
        if isinstance(data, dict):
            bw.set_data(data)
        self.bank_widgets.append(bw)
        self.banks_layout.addWidget(bw)

    def remove_bank_account(self, bw):
        """Remove a bank account entry card."""
        if len(self.bank_widgets) <= 1:
            QMessageBox.information(self, "Notice", "At least one bank account entry box should remain.")
            return
        self.banks_layout.removeWidget(bw)
        bw.deleteLater()
        self.bank_widgets.remove(bw)
        for idx, item in enumerate(self.bank_widgets):
            item.setTitle(f"Bank Account #{idx + 1}")

    def browse_logo(self):
        """Open file dialog to select logo."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Firm Logo", "", "Image Files (*.png *.jpg *.jpeg *.bmp);;All Files (*)"
        )
        if file_path:
            self.logo_path = file_path
            self.logo_path_label.setText(os.path.basename(file_path))

    def populate_data(self):
        """Populate dialog with firm data."""
        self.name_input.setText(self.firm.name or "")
        self.address_input.setPlainText(self.firm.address or "")
        self.city_input.setText(self.firm.city or "")
        self.state_input.setText(self.firm.state or "")
        self.postal_code_input.setText(self.firm.postal_code or "")
        self.phone_input.setText(self.firm.phone or "")
        self.email_input.setText(self.firm.email or "")
        self.website_input.setText(getattr(self.firm, "website", "") or "")
        self.hr_contact_input.setText(getattr(self.firm, "hr_contact", "") or "")
        self.accounts_contact_input.setText(getattr(self.firm, "accounts_contact", "") or "")
        self.pan_input.setText(self.firm.pan_number or "")
        self.gst_input.setText(self.firm.gst_number or "")

        # Populate Bank Accounts
        bank_details = getattr(self.firm, "bank_details", []) or []
        if isinstance(bank_details, dict):
            bank_details = [bank_details]

        self.bank_widgets.clear()
        while self.banks_layout.count():
            item = self.banks_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if isinstance(bank_details, list) and len(bank_details) > 0:
            for b in bank_details:
                self.add_bank_account(data=b)
        else:
            self.add_bank_account()

        if self.firm.logo_path:
            self.logo_path_label.setText(os.path.basename(self.firm.logo_path))

    def get_firm_data(self):
        """Get firm data from dialog."""
        bank_list = []
        for bw in self.bank_widgets:
            d = bw.get_data()
            if any(d.values()):
                bank_list.append(d)

        return {
            "name": self.name_input.text().strip(),
            "address": self.address_input.toPlainText().strip(),
            "city": self.city_input.text().strip(),
            "state": self.state_input.text().strip(),
            "postal_code": self.postal_code_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "email": self.email_input.text().strip(),
            "website": self.website_input.text().strip(),
            "hr_contact": self.hr_contact_input.text().strip(),
            "accounts_contact": self.accounts_contact_input.text().strip(),
            "pan_number": self.pan_input.text().strip(),
            "gst_number": self.gst_input.text().strip(),
            "bank_details": bank_list,
            "logo_path": getattr(self, "logo_path", None),
        }
