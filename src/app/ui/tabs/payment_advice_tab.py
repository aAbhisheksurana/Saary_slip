"""Payment Advice / Payment Details Tab for Non-Employee Payments."""

import logging
from decimal import Decimal
from datetime import datetime
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QComboBox,
    QLabel,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
)
import calendar
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtCore import Qt, QDate, QUrl

from app.services import FirmService, EmployeeService
from app.services.pdf_generator import PDFGenerator
from app.ui.dialogs.payment_advice_dialog import ManualPaymentAdviceDialog

logger = logging.getLogger(__name__)


class PaymentAdviceTab(QWidget):
    """Tab for generating Payment Advice vouchers for Freelancers, Suppliers & Landlords."""

    def __init__(self):
        super().__init__()
        self.pdf_generator = PDFGenerator()
        self.init_ui()
        self.refresh_firms()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        title = QLabel("Payment Details & Advice Generation")
        title.setStyleSheet("font-weight: bold; font-size: 15px; color: #1E88E5;")
        layout.addWidget(title)

        # Subtitle
        sub = QLabel("Generate Payment Advice vouchers for Freelancers, Suppliers, Landlords & Contractors with GST, TDS & Bank UTR details.")
        sub.setStyleSheet("color: #555555; margin-bottom: 5px;")
        layout.addWidget(sub)

        # Firm Selector
        firm_layout = QHBoxLayout()
        firm_layout.addWidget(QLabel("Select Firm:"))
        self.firm_combo = QComboBox()
        self.firm_combo.currentIndexChanged.connect(self.on_firm_changed)
        firm_layout.addWidget(self.firm_combo)
        firm_layout.addStretch()
        layout.addLayout(firm_layout)

        # Month and Year
        date_layout = QHBoxLayout()
        date_layout.addWidget(QLabel("Month:"))
        self.month_spin = QSpinBox()
        self.month_spin.setMinimum(1)
        self.month_spin.setMaximum(12)
        self.month_spin.setValue(datetime.now().month)
        date_layout.addWidget(self.month_spin)

        date_layout.addWidget(QLabel("Year:"))
        self.year_spin = QSpinBox()
        self.year_spin.setMinimum(2000)
        self.year_spin.setMaximum(2100)
        self.year_spin.setValue(datetime.now().year)
        date_layout.addWidget(self.year_spin)
        date_layout.addStretch()
        layout.addLayout(date_layout)

        # Non-Employee Parties list
        layout.addWidget(QLabel("Select Party (Freelancer / Supplier / Landlord):"))
        self.party_list = QListWidget()
        layout.addWidget(self.party_list)

        # Action Buttons
        gen_layout = QHBoxLayout()
        gen_btn = QPushButton("📄 Generate Payment Advice Voucher")
        gen_btn.setStyleSheet("background-color: #2E7D32; color: white; padding: 7px; font-weight: bold;")
        gen_btn.clicked.connect(self.generate_payment_advice)

        refresh_btn = QPushButton("🔄 Refresh Parties")
        refresh_btn.clicked.connect(self.refresh_parties)

        gen_layout.addWidget(gen_btn)
        gen_layout.addWidget(refresh_btn)
        gen_layout.addStretch()
        layout.addLayout(gen_layout)

        # Results Table
        layout.addWidget(QLabel("Generated Payment Advices:"))
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(4)
        self.results_table.setHorizontalHeaderLabels(
            ["Party Name", "Category", "Net Payable", "Action"]
        )
        layout.addWidget(self.results_table)

    def refresh_firms(self):
        """Refresh firms dropdown."""
        try:
            firms = FirmService.get_all_firms()
            self.firm_combo.clear()
            self.firm_combo.addItem("-- Select a firm --", None)
            for firm in firms:
                self.firm_combo.addItem(firm.name, firm.id)
        except Exception as e:
            logger.error(f"Error refreshing firms in PaymentAdviceTab: {e}")

    def on_firm_changed(self):
        """Handle firm selection change."""
        self.refresh_parties()

    def refresh_parties(self):
        """Refresh the non-employee list for selected firm."""
        try:
            firm_id = self.firm_combo.currentData()
            self.party_list.clear()

            if not firm_id:
                return

            parties = EmployeeService.get_freelancers_by_firm(firm_id)
            active_parties = [p for p in parties if getattr(p, 'is_active', True)]

            for party in active_parties:
                p_type = getattr(party, 'employee_type', 'Freelancer')
                p_type_str = p_type.value if hasattr(p_type, 'value') else str(p_type)
                item = QListWidgetItem(f"{party.name} ({p_type_str} - {party.designation or 'N/A'})")
                item.setData(Qt.ItemDataRole.UserRole, party.id)
                self.party_list.addItem(item)

            logger.info(f"Refreshed {len(active_parties)} non-employee parties in PaymentAdviceTab")

        except Exception as e:
            logger.error(f"Error refreshing non-employee parties: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load parties: {e}")

    def generate_payment_advice(self):
        """Open dialog and generate PDF Payment Advice for selected party."""
        firm_id = self.firm_combo.currentData()
        if not firm_id:
            QMessageBox.warning(self, "Selection Required", "Please select a firm.")
            return

        selected_items = self.party_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Selection Required", "Please select a party from the list.")
            return

        party_id = selected_items[0].data(Qt.ItemDataRole.UserRole)
        party = EmployeeService.get_employee(party_id)
        firm = FirmService.get_firm(firm_id)

        if not party or not firm:
            QMessageBox.critical(self, "Error", "Failed to load party or firm details.")
            return

        month = self.month_spin.value()
        year = self.year_spin.value()

        # Open Entry Dialog
        dialog = ManualPaymentAdviceDialog(party, firm, month, year, self)
        if dialog.exec() == ManualPaymentAdviceDialog.DialogCode.Accepted and dialog.result_data:
            payment_info = dialog.result_data

            # Prepare data dictionaries
            month_str = calendar.month_name[month]
            month_year = f"{month_str} {year}"
            payment_info["month_year"] = month_year

            firm_data = {
                "name": firm.name,
                "address": firm.address,
                "city": firm.city,
                "state": firm.state,
                "phone": firm.phone,
                "email": firm.email,
                "gst_number": firm.gst_number,
                "pan_number": firm.pan_number,
                "logo_path": firm.logo_path,
                "bank_details": getattr(firm, 'bank_details', {}),
            }

            p_type = getattr(party, 'employee_type', 'Freelancer')
            party_data = {
                "name": party.name,
                "designation": party.designation,
                "employee_type": p_type,
                "pan_number": party.pan_number,
                "gst_number": getattr(party, 'gst_number', ''),
                "address": getattr(party, 'address', ''),
                "state": getattr(party, 'state', ''),
                "bank_name": getattr(party, 'bank_name', ''),
                "account_number": getattr(party, 'account_number', ''),
                "ifsc_code": getattr(party, 'ifsc_code', ''),
            }

            # File path
            safe_party_name = "".join(c for c in party.name if c.isalnum() or c in (' ', '_')).rstrip()
            safe_firm_name = "".join(c for c in firm.name if c.isalnum() or c in (' ', '_')).rstrip()
            file_name = f"Payment_Advice_{safe_party_name}_{month_str}_{year}.pdf"
            output_path = Path("output") / safe_firm_name / f"{year}_{month:02d}" / file_name

            success = self.pdf_generator.generate_payment_advice(firm_data, party_data, payment_info, output_path)

            if success:
                self.add_result_row(party.name, str(p_type.value if hasattr(p_type, 'value') else p_type), payment_info["net_pay"], output_path)
                QMessageBox.information(
                    self, "Success", f"Payment Advice voucher generated successfully!\nSaved to:\n{output_path}"
                )
            else:
                QMessageBox.critical(self, "Error", "Failed to generate Payment Advice PDF.")

    def add_result_row(self, party_name: str, category: str, net_pay: Decimal, file_path: Path):
        """Add row to result table with Open button."""
        row = self.results_table.rowCount()
        self.results_table.insertRow(row)

        self.results_table.setItem(row, 0, QTableWidgetItem(party_name))
        self.results_table.setItem(row, 1, QTableWidgetItem(category))
        self.results_table.setItem(row, 2, QTableWidgetItem(f"₹ {net_pay:,.2f}"))

        open_btn = QPushButton("📂 Open PDF")
        open_btn.setStyleSheet("background-color: #1976D2; color: white;")
        open_btn.clicked.connect(lambda _, path=file_path: self.open_pdf(path))
        self.results_table.setCellWidget(row, 3, open_btn)

    def open_pdf(self, file_path: Path):
        """Open generated PDF in system default viewer."""
        if file_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(file_path.absolute())))
        else:
            QMessageBox.warning(self, "File Not Found", f"PDF file not found at {file_path}")
