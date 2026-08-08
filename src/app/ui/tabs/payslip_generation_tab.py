"""Payslip Generation tab."""

import logging
from decimal import Decimal
from datetime import datetime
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
    QCheckBox,
    QProgressDialog,
)
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtCore import Qt, QDate, QUrl

from app.services import FirmService, EmployeeService, PayslipService
from app.ui.dialogs.batch_print_dialog import BatchPrintDialog

logger = logging.getLogger(__name__)


class PayslipGenerationTab(QWidget):
    """Tab for generating payslips."""

    def __init__(self):
        """Initialize the Payslip Generation tab."""
        super().__init__()
        self.init_ui()
        self.refresh_firms()

    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()

        # Title
        title = QLabel("Payslip Generation")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)

        # Firm selector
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

        # Calculation mode
        calc_layout = QHBoxLayout()
        calc_layout.addWidget(QLabel("Calculation Mode:"))
        self.calc_mode_combo = QComboBox()
        self.calc_mode_combo.addItems(["manual", "auto"])
        calc_layout.addWidget(self.calc_mode_combo)
        calc_layout.addStretch()
        layout.addLayout(calc_layout)

        # Employee selection
        layout.addWidget(QLabel("Select Employees:"))
        self.employee_list = QListWidget()
        self.employee_list.setSelectionMode(
            QListWidget.SelectionMode.MultiSelection
        )
        layout.addWidget(self.employee_list)

        gen_layout = QHBoxLayout()
        gen_btn = QPushButton("Generate Payslips")
        gen_btn.setStyleSheet("background-color: #4CAF50; color: white; padding: 5px;")
        gen_btn.clicked.connect(self.generate_payslips)
        
        batch_print_btn = QPushButton("🖨️ Print Batch")
        batch_print_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 5px;")
        batch_print_btn.clicked.connect(self.open_batch_print)
        
        tds_sheet_btn = QPushButton("📊 TDS Compliance Sheet")
        tds_sheet_btn.setStyleSheet("background-color: #673AB7; color: white; padding: 5px; font-weight: bold;")
        tds_sheet_btn.clicked.connect(self.open_tds_compliance_dialog)

        gen_layout.addWidget(gen_btn)
        gen_layout.addWidget(batch_print_btn)
        gen_layout.addWidget(tds_sheet_btn)
        gen_layout.addStretch()
        layout.addLayout(gen_layout)

        # Results
        layout.addWidget(QLabel("Generated Payslips:"))
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(4)
        self.results_table.setHorizontalHeaderLabels(
            ["Employee", "Month", "Status", "Action"]
        )
        layout.addWidget(self.results_table)

        self.setLayout(layout)

    def open_batch_print(self):
        """Open the batch print dialog."""
        firm_id = self.firm_combo.currentData()
        if not firm_id:
            QMessageBox.warning(self, "Selection Required", "Please select a firm.")
            return
            
        month = self.month_spin.value()
        year = self.year_spin.value()
        
        dialog = BatchPrintDialog(firm_id, month, year, self)
        dialog.exec()

    def open_tds_compliance_dialog(self):
        """Open the TDS Compliance dialog."""
        try:
            firm_id = self.firm_combo.currentData()
            from app.ui.dialogs.tds_compliance_dialog import TDSComplianceDialog
            dialog = TDSComplianceDialog(self, firm_id=firm_id)
            dialog.exec()
        except Exception as e:
            logger.error(f"Error opening TDS Compliance Dialog: {e}", exc_info=True)
            QMessageBox.critical(self, "Error", f"Failed to open TDS Compliance dialog: {e}")

    def refresh_firms(self):
        """Refresh firms in combo box."""
        try:
            firms = FirmService.get_all_firms()
            self.firm_combo.clear()
            self.firm_combo.addItem("-- Select a firm --", None)

            for firm in firms:
                self.firm_combo.addItem(firm.name, firm.id)

        except Exception as e:
            logger.error(f"Error refreshing firms: {e}")

    def on_firm_changed(self):
        """Handle firm selection change."""
        self.refresh_employees()

    def refresh_employees(self):
        """Refresh the employees list."""
        try:
            firm_id = self.firm_combo.currentData()
            self.employee_list.clear()

            if not firm_id:
                return

            employees = EmployeeService.get_regular_employees_by_firm(firm_id)
            active_employees = [e for e in employees if getattr(e, 'is_active', True)]

            for emp in active_employees:
                item = QListWidgetItem(f"{emp.name} ({emp.designation})")
                item.setData(Qt.ItemDataRole.UserRole, emp.id)
                self.employee_list.addItem(item)

            logger.info(f"Refreshed {len(active_employees)} regular employees")

        except Exception as e:
            logger.error(f"Error refreshing employees: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load employees: {e}")

    def generate_payslips(self):
        """Generate payslips for selected employees."""
        firm_id = self.firm_combo.currentData()
        if not firm_id:
            QMessageBox.warning(self, "Warning", "Please select a firm")
            return

        selected_items = self.employee_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(
                self, "Warning", "Please select at least one employee"
            )
            return

        month = self.month_spin.value()
        year = self.year_spin.value()
        calc_mode = self.calc_mode_combo.currentText()

        employee_ids = [item.data(Qt.ItemDataRole.UserRole) for item in selected_items]

        # Progress dialog only for auto mode
        progress = None
        if calc_mode == "auto":
            progress = QProgressDialog(
                "Generating payslips...", None, 0, len(employee_ids), self
            )
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setMinimumDuration(0)
            progress.show()

        self.results_table.setRowCount(len(employee_ids))
        success_count = 0

        try:
            from PyQt6.QtWidgets import QApplication
            for idx, emp_id in enumerate(employee_ids):
                QApplication.processEvents()
                employee = EmployeeService.get_employee(emp_id)
                if not employee:
                    continue

                # Check existing payslip
                existing_id = PayslipService.check_payslip_exists(firm_id, emp_id, month, year)
                if existing_id:
                    reply = QMessageBox.question(
                        self,
                        "Payslip Exists",
                        f"A payslip already exists for {employee.name} for {year}-{month:02d}.\nDo you want to rewrite it?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    )
                    if reply == QMessageBox.StandardButton.Yes:
                        pass # Defer deletion until after dialog confirmation
                    else:
                        # User cancelled
                        row = idx
                        self.results_table.setItem(row, 0, QTableWidgetItem(employee.name))
                        self.results_table.setItem(row, 1, QTableWidgetItem(f"{year}-{month:02d}"))
                        self.results_table.setItem(row, 2, QTableWidgetItem("User Cancelled"))
                        self.results_table.setItem(row, 3, QTableWidgetItem("-"))
                        # Make sure to update progress even if skipped
                        if progress:
                            progress.setValue(idx)
                        continue

                # For manual mode, show dialog to enter amounts
                allowances = None
                deductions = None
                if calc_mode == "manual":
                    from app.ui.dialogs.payslip_dialog import ManualPayslipDialog

                    dialog = ManualPayslipDialog(
                        self, firm_id, emp_id, employee.name, employee.base_pay
                    )
                    if not dialog.exec():
                        # User cancelled
                        continue

                    allowances, deductions, adv_data = dialog.get_data()
                else:
                    adv_data = None

                # Update progress
                if progress:
                    progress.setValue(idx)

                # Delete existing payslip if we are rewriting
                if existing_id:
                    PayslipService.delete_payslip(existing_id)

                # Create payslip
                chosen_basic_pay = adv_data.get("basic_pay", employee.base_pay) if adv_data else employee.base_pay
                payslip = PayslipService.create_payslip(
                    firm_id=firm_id,
                    employee_id=emp_id,
                    month=month,
                    year=year,
                    basic_pay=chosen_basic_pay,
                    calculation_mode=calc_mode,
                    allowances=allowances,
                    deductions=deductions,
                    adv_data=adv_data,
                )

                if payslip:
                    # Generate PDF
                    pdf_success = PayslipService.generate_pdf(payslip.id)

                    # Display result
                    row = idx
                    self.results_table.setItem(
                        row, 0, QTableWidgetItem(employee.name)
                    )
                    self.results_table.setItem(
                        row, 1, QTableWidgetItem(f"{year}-{month:02d}")
                    )

                    if pdf_success:
                        # Refetch payslip to get the generated_pdf_path which was updated during generate_pdf
                        updated_payslip = PayslipService.get_payslip(payslip.id)
                        path = updated_payslip.generated_pdf_path if updated_payslip else "Generated"
                        self.results_table.setItem(row, 2, QTableWidgetItem("✓ Success"))
                        
                        view_btn = QPushButton("View PDF")
                        view_btn.clicked.connect(lambda checked, p=path: self.open_pdf(p))
                        self.results_table.setCellWidget(row, 3, view_btn)
                        
                        success_count += 1
                        
                        # Auto-open the PDF
                        self.open_pdf(path)
                    else:
                        self.results_table.setItem(
                            row, 2, QTableWidgetItem("✗ PDF Error")
                        )
                        self.results_table.setItem(
                            row, 3, QTableWidgetItem("-")
                        )
                else:
                    row = idx
                    self.results_table.setItem(
                        row, 0, QTableWidgetItem(employee.name)
                    )
                    self.results_table.setItem(
                        row, 1, QTableWidgetItem(f"{year}-{month:02d}")
                    )
                    self.results_table.setItem(
                        row, 2, QTableWidgetItem("✗ Error")
                    )
                    self.results_table.setItem(
                        row, 3, QTableWidgetItem("-")
                    )

        except Exception as e:
            logger.error(f"Error generating payslips: {e}")
            QMessageBox.critical(self, "Error", f"Error: {e}")
        finally:
            if progress:
                progress.setValue(len(employee_ids))

        self.results_table.resizeColumnsToContents()
        QMessageBox.information(
            self,
            "Generation Complete",
            f"Successfully generated {success_count} payslips",
        )

    def open_pdf(self, path):
        """Open PDF file using system default viewer."""
        import os
        import sys
        import subprocess
        
        if not path or path == "Generated" or not os.path.exists(path):
            logger.warning(f"Cannot open PDF, invalid path: {path}")
            return
            
        try:
            if sys.platform == 'win32':
                os.startfile(path)
            elif sys.platform == 'darwin':
                subprocess.call(['open', path])
            else:
                subprocess.call(['xdg-open', path])
        except Exception as e:
            logger.error(f"Could not open PDF automatically: {e}")
