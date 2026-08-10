"""Dialogs for payslip management."""

import logging
from decimal import Decimal
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QSpinBox,
    QComboBox,
)
from PyQt6.QtCore import Qt

from app.services import FirmService, EmployeeService
from app.services.calculation_engine import CalculationEngine
from app.repositories import AllowanceTypeRepository, DeductionTypeRepository
from app.db import get_session

logger = logging.getLogger(__name__)


class ManualPayslipDialog(QDialog):
    """Dialog to manually enter allowances and deductions."""

    def __init__(self, parent=None, firm_id=None, employee_id=None, employee_name=None, basic_pay=None):
        """Initialize manual payslip dialog."""
        super().__init__(parent)
        self.firm_id = firm_id
        self.employee_id = employee_id
        self.basic_pay = Decimal(str(basic_pay)) if basic_pay else Decimal(0)
        self.employee = EmployeeService.get_employee(self.employee_id) if self.employee_id else None
        self.firm = FirmService.get_firm(self.firm_id) if self.firm_id else None
        
        emp_type_val = getattr(self.employee, 'employee_type', '')
        if hasattr(emp_type_val, 'value'):
            emp_type_val = emp_type_val.value
        emp_type_str = str(emp_type_val).strip().lower()
        self.is_freelancer = emp_type_str in ("freelancer", "contractor")
        self.is_intern = emp_type_str == "intern"

        self.setWindowTitle(f"Payment Entry - {employee_name}" if self.is_freelancer else f"Manual Payslip Entry - {employee_name}")
        self.setGeometry(100, 100, 750, 650)
        self.init_ui()
        self.load_allowances_deductions()

    def init_ui(self):
        """Initialize dialog UI."""
        layout = QVBoxLayout()

        # Basic Pay / Fee / Academic Allowance Display
        basic_layout = QHBoxLayout()
        if self.is_freelancer:
            basic_label_text = "Base Fee / Retainer (₹):"
        elif self.is_intern:
            basic_label_text = "Academic Allowance (Stipend) (₹):"
        else:
            basic_label_text = "Basic Pay (₹):"

        basic_layout.addWidget(QLabel(basic_label_text))
        self.basic_pay_label = QLineEdit()
        self.basic_pay_label.setText(f"{self.basic_pay:.2f}")
        self.basic_pay_label.setReadOnly(False)
        self.basic_pay_label.textChanged.connect(self.on_basic_pay_changed)
        basic_layout.addWidget(self.basic_pay_label)
        basic_layout.addStretch()
        layout.addLayout(basic_layout)

        # Freelancer GST & TDS Section
        if self.is_freelancer:
            freelancer_layout = QHBoxLayout()
            freelancer_layout.addWidget(QLabel("GST Rate (%):"))
            self.gst_rate_input = QLineEdit("18")
            self.gst_rate_input.setFixedWidth(60)
            freelancer_layout.addWidget(self.gst_rate_input)

            freelancer_layout.addWidget(QLabel("GST Mode:"))
            self.gst_mode_combo = QComboBox()
            self.gst_mode_combo.addItems(["Auto (State-wise)", "CGST + SGST", "IGST", "No GST"])
            freelancer_layout.addWidget(self.gst_mode_combo)

            freelancer_layout.addWidget(QLabel("TDS Rate (%):"))
            self.tds_rate_input = QLineEdit("10")
            self.tds_rate_input.setFixedWidth(60)
            freelancer_layout.addWidget(self.tds_rate_input)

            recalc_btn = QPushButton("⚡ Calculate Tax")
            recalc_btn.clicked.connect(self.recalculate_freelancer_taxes)
            freelancer_layout.addWidget(recalc_btn)
            freelancer_layout.addStretch()
            layout.addLayout(freelancer_layout)

            # Auto trigger on input changes
            self.gst_rate_input.textChanged.connect(self.recalculate_freelancer_taxes)
            self.tds_rate_input.textChanged.connect(self.recalculate_freelancer_taxes)
            self.gst_mode_combo.currentIndexChanged.connect(self.recalculate_freelancer_taxes)

        layout.addWidget(QLabel(""))
        allow_label_text = "Tax / Income Particulars (Allowances/GST):" if self.is_freelancer else "Income Details (Allowances):"
        layout.addWidget(QLabel(allow_label_text))

        # Allowances Table
        self.allowances_table = QTableWidget()
        self.allowances_table.setColumnCount(2)
        self.allowances_table.setHorizontalHeaderLabels(["Allowance", "Amount (₹)"])
        layout.addWidget(self.allowances_table)

        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Deductions:"))

        # Deductions Table
        self.deductions_table = QTableWidget()
        self.deductions_table.setColumnCount(2)
        self.deductions_table.setHorizontalHeaderLabels(["Deduction", "Amount (₹)"])
        layout.addWidget(self.deductions_table)

        # Attendance / Working Days Section (Optional)
        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Attendance / Working Days (Optional):"))
        workdays_layout = QHBoxLayout()
        workdays_layout.addWidget(QLabel("Total Working Days:"))
        self.total_working_days_input = QLineEdit()
        self.total_working_days_input.setPlaceholderText("e.g. 30 (Optional)")
        workdays_layout.addWidget(self.total_working_days_input)

        workdays_layout.addWidget(QLabel("Days Worked:"))
        self.days_worked_input = QLineEdit()
        self.days_worked_input.setPlaceholderText("e.g. 26 (Optional)")
        workdays_layout.addWidget(self.days_worked_input)
        layout.addLayout(workdays_layout)

        # Advance Management
        layout.addWidget(QLabel(""))
        layout.addWidget(QLabel("Advance Management:"))
        advance_layout = QHBoxLayout()
        
        advance_layout.addWidget(QLabel("Prev. Advance (₹):"))
        self.prev_advance_input = QLineEdit("0")
        advance_layout.addWidget(self.prev_advance_input)
        
        advance_layout.addWidget(QLabel("Current Advance (₹):"))
        self.curr_advance_input = QLineEdit("0")
        advance_layout.addWidget(self.curr_advance_input)
        
        advance_layout.addWidget(QLabel("Advance Deduction (₹):"))
        self.adv_deduction_input = QLineEdit("0")
        advance_layout.addWidget(self.adv_deduction_input)
        
        advance_layout.addWidget(QLabel("Balance (₹):"))
        self.adv_balance_label = QLineEdit("0")
        self.adv_balance_label.setReadOnly(True)
        advance_layout.addWidget(self.adv_balance_label)
        
        layout.addLayout(advance_layout)

        # Summary
        layout.addWidget(QLabel(""))
        summary_layout = QHBoxLayout()
        summary_layout.addWidget(QLabel("Total Allowances (₹):"))
        self.total_allowances_label = QLineEdit()
        self.total_allowances_label.setReadOnly(True)
        self.total_allowances_label.setStyleSheet("font-weight: bold;")
        summary_layout.addWidget(self.total_allowances_label)

        summary_layout.addWidget(QLabel("Total Deductions (₹):"))
        self.total_deductions_label = QLineEdit()
        self.total_deductions_label.setReadOnly(True)
        self.total_deductions_label.setStyleSheet("font-weight: bold;")
        summary_layout.addWidget(self.total_deductions_label)

        summary_layout.addWidget(QLabel("Net Pay (₹):"))
        self.net_pay_label = QLineEdit()
        self.net_pay_label.setReadOnly(True)
        self.net_pay_label.setStyleSheet("background-color: #d4edda; color: #155724; font-weight: bold; font-size: 13px; border: 1px solid #c3e6cb; border-radius: 3px; padding: 2px 5px;")
        summary_layout.addWidget(self.net_pay_label)
        layout.addLayout(summary_layout)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Calculate & Save")
        save_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)

        self.setLayout(layout)

        # Connect table changes to auto-calculate
        self.allowances_table.itemChanged.connect(self.calculate_totals)
        self.deductions_table.itemChanged.connect(self.calculate_totals)
        self.prev_advance_input.textChanged.connect(self.calculate_totals)
        self.curr_advance_input.textChanged.connect(self.calculate_totals)
        self.adv_deduction_input.textChanged.connect(self.calculate_totals)

    def load_allowances_deductions(self):
        """Load allowances and deductions from database."""
        try:
            from app.services.payslip_service import PayslipService
            import json
            
            session = get_session()
            allowance_repo = AllowanceTypeRepository(session)
            deduction_repo = DeductionTypeRepository(session)

            allowances = allowance_repo.get_active_by_firm(self.firm_id)
            deductions = deduction_repo.get_active_by_firm(self.firm_id)

            latest_payslip = PayslipService.get_latest_payslip_by_employee(self.firm_id, self.employee_id)
            prev_allowances = {}
            prev_deductions = {}
            if latest_payslip:
                if latest_payslip.allowances_json:
                    try:
                        data = latest_payslip.allowances_json
                        if isinstance(data, str):
                            data = json.loads(data)
                        if isinstance(data, str):
                            data = json.loads(data)
                        if isinstance(data, dict):
                            prev_allowances = data
                    except:
                        pass
                if latest_payslip.deductions_json:
                    try:
                        data = latest_payslip.deductions_json
                        if isinstance(data, str):
                            data = json.loads(data)
                        if isinstance(data, str):
                            data = json.loads(data)
                        if isinstance(data, dict):
                            prev_deductions = data
                    except:
                        pass
                
                # Auto-fill previous advance balance
                prev_adv_balance = getattr(latest_payslip, "advance_balance", 0)
                if prev_adv_balance:
                    self.prev_advance_input.setText(str(prev_adv_balance))

            emp_type_val = getattr(self.employee, 'employee_type', '')
            if hasattr(emp_type_val, 'value'):
                emp_type_val = emp_type_val.value
            is_intern = str(emp_type_val).strip().lower() == "intern"

            # If no allowances configured, use defaults from sample
            if not allowances:
                allowance_names = [
                    "Transport Allowance",
                    "Medical Allowance",
                    "Special Allowance",
                    "Children Education Allowance",
                    "Reimbursements",
                    "Bonus",
                    "Other Allowance",
                ] if is_intern else [
                    "HRA",
                    "Transport Allowance",
                    "Medical Allowance",
                    "Special Allowance",
                    "Children Education Allowance",
                    "Reimbursements",
                    "Bonus",
                    "Other Allowance",
                ]
                self.allowances_table.setRowCount(len(allowance_names))
                for row, name in enumerate(allowance_names):
                    self.allowances_table.setItem(
                        row, 0, QTableWidgetItem(name)
                    )
                    amount_val = prev_allowances.get(name, "0")
                    amount_item = QTableWidgetItem(str(amount_val))
                    self.allowances_table.setItem(row, 1, amount_item)
            else:
                # Load allowances from database
                db_allow_names = []
                for allow in allowances:
                    allow_name = allow.name
                    if is_intern and allow_name in ("HRA", "Academic Allowance"):
                        continue
                    db_allow_names.append(allow_name)

                if "Other Allowance" not in db_allow_names and "Other" not in db_allow_names:
                    db_allow_names.append("Other Allowance")

                self.allowances_table.setRowCount(len(db_allow_names))
                for row, name in enumerate(db_allow_names):
                    self.allowances_table.setItem(
                        row, 0, QTableWidgetItem(name)
                    )
                    amount_val = prev_allowances.get(name, "0")
                    amount_item = QTableWidgetItem(str(amount_val))
                    self.allowances_table.setItem(row, 1, amount_item)

            # If no deductions configured, use defaults from sample
            if not deductions:
                deduction_names = ["TDS", "Leaves", "", ""]
                self.deductions_table.setRowCount(len(deduction_names))
                for row, name in enumerate(deduction_names):
                    self.deductions_table.setItem(
                        row, 0, QTableWidgetItem(name)
                    )
                    default_amount = "" if not name else "0"
                    amount_val = prev_deductions.get(name, default_amount) if name else default_amount
                    amount_item = QTableWidgetItem(str(amount_val))
                    self.deductions_table.setItem(row, 1, amount_item)
            else:
                # Load deductions from database
                self.deductions_table.setRowCount(len(deductions))
                for row, deduct in enumerate(deductions):
                    self.deductions_table.setItem(
                        row, 0, QTableWidgetItem(deduct.name)
                    )
                    amount_val = prev_deductions.get(deduct.name, str(deduct.default_value))
                    amount_item = QTableWidgetItem(str(amount_val))
                    self.deductions_table.setItem(row, 1, amount_item)

            # Calculate initial totals
            if self.is_freelancer:
                self.recalculate_freelancer_taxes()
            else:
                self.calculate_totals()

        except Exception as e:
            logger.error(f"Error loading allowances/deductions: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load data: {e}")

    def recalculate_freelancer_taxes(self):
        """Recalculate GST (CGST+SGST or IGST) and TDS for Freelancers."""
        if not self.is_freelancer:
            return

        try:
            self.allowances_table.blockSignals(True)
            self.deductions_table.blockSignals(True)

            try:
                gst_rate = Decimal(self.gst_rate_input.text() or "0")
            except:
                gst_rate = Decimal(0)

            try:
                tds_rate = Decimal(self.tds_rate_input.text() or "0")
            except:
                tds_rate = Decimal(0)

            combo_text = self.gst_mode_combo.currentText()
            if "CGST" in combo_text:
                gst_override = "CGST + SGST"
            elif "IGST" in combo_text:
                gst_override = "IGST"
            elif "No GST" in combo_text:
                gst_override = "No GST"
            else:
                gst_override = "Auto"

            firm_state = getattr(self.firm, "state", "") if self.firm else ""
            emp_state = getattr(self.employee, "state", "") if self.employee else ""

            allowances, deductions = CalculationEngine.calculate_freelancer_taxes(
                self.basic_pay,
                gst_rate,
                tds_rate,
                firm_state=firm_state,
                freelancer_state=emp_state,
                gst_mode_override=gst_override,
            )

            # Update Allowances Table with GST
            self.allowances_table.setRowCount(len(allowances))
            for row, (name, amt) in enumerate(allowances.items()):
                self.allowances_table.setItem(row, 0, QTableWidgetItem(name))
                self.allowances_table.setItem(row, 1, QTableWidgetItem(f"{amt:.2f}"))

            # Update Deductions Table with TDS
            self.deductions_table.setRowCount(len(deductions))
            for row, (name, amt) in enumerate(deductions.items()):
                self.deductions_table.setItem(row, 0, QTableWidgetItem(name))
                self.deductions_table.setItem(row, 1, QTableWidgetItem(f"{amt:.2f}"))

        except Exception as e:
            logger.error(f"Error recalculating freelancer taxes: {e}")
        finally:
            self.allowances_table.blockSignals(False)
            self.deductions_table.blockSignals(False)
            self.calculate_totals()

    def calculate_totals(self):
        """Calculate and display totals."""
        try:
            # Calculate allowances total
            total_allowances = Decimal(0)
            for row in range(self.allowances_table.rowCount()):
                item = self.allowances_table.item(row, 1)
                if item and item.text():
                    try:
                        total_allowances += Decimal(item.text())
                    except:
                        pass

            # Calculate deductions total
            total_deductions = Decimal(0)
            for row in range(self.deductions_table.rowCount()):
                item = self.deductions_table.item(row, 1)
                if item and item.text():
                    try:
                        total_deductions += Decimal(item.text())
                    except:
                        pass

            # Calculate Advance Balance
            try:
                prev_adv = Decimal(self.prev_advance_input.text() or "0")
                curr_adv = Decimal(self.curr_advance_input.text() or "0")
                adv_ded = Decimal(self.adv_deduction_input.text() or "0")
            except:
                prev_adv = curr_adv = adv_ded = Decimal(0)
            
            adv_balance = prev_adv + curr_adv - adv_ded
            self.adv_balance_label.setText(f"{adv_balance:,.2f}")

            # Calculate net pay
            gross_pay = self.basic_pay + total_allowances
            # Advance deduction is also subtracted from net pay
            net_pay = gross_pay - total_deductions - adv_ded

            # Update labels
            self.total_allowances_label.setText(f"{total_allowances:,.2f}")
            self.total_deductions_label.setText(f"{total_deductions:,.2f}")
            self.net_pay_label.setText(f"{net_pay:,.2f}")

        except Exception as e:
            logger.error(f"Error calculating totals: {e}")

    def on_basic_pay_changed(self, text):
        """Handle changes to basic pay / retainer fee."""
        try:
            cleaned = str(text).replace(",", "").replace("₹", "").strip()
            if cleaned:
                val = Decimal(cleaned)
                if val >= 0:
                    self.basic_pay = val
        except Exception:
            pass

        if self.is_freelancer:
            self.recalculate_freelancer_taxes()
        else:
            self.calculate_totals()

    def save(self):
        """Validate and accept dialog."""
        # Validate all amounts are numbers
        try:
            cleaned_pay = str(self.basic_pay_label.text()).replace(",", "").replace("₹", "").strip()
            self.basic_pay = Decimal(cleaned_pay or "0")

            for row in range(self.allowances_table.rowCount()):
                item = self.allowances_table.item(row, 1)
                if item:
                    Decimal(item.text() or "0")

            for row in range(self.deductions_table.rowCount()):
                item = self.deductions_table.item(row, 1)
                if item:
                    Decimal(item.text() or "0")

            # Validate advances
            Decimal(self.prev_advance_input.text() or "0")
            Decimal(self.curr_advance_input.text() or "0")
            Decimal(self.adv_deduction_input.text() or "0")

            # Update Employee's Base Pay in DB so it's persisted for future payslips
            if self.employee_id:
                EmployeeService.update_employee(self.employee_id, base_pay=self.basic_pay)

            self.accept()
        except Exception as e:
            logger.error(f"Validation error in payslip dialog: {e}")
            QMessageBox.warning(
                self, "Validation", "All amounts must be valid numbers"
            )

    def get_data(self):
        """Get entered allowances and deductions."""
        allowances = {}
        deductions = {}

        # Get allowances
        for row in range(self.allowances_table.rowCount()):
            name_item = self.allowances_table.item(row, 0)
            amount_item = self.allowances_table.item(row, 1)
            if name_item and amount_item:
                name = name_item.text()
                amount = Decimal(amount_item.text() or "0")
                if amount > 0:
                    allowances[name] = amount

        # Get deductions
        for row in range(self.deductions_table.rowCount()):
            name_item = self.deductions_table.item(row, 0)
            amount_item = self.deductions_table.item(row, 1)
            if name_item and amount_item:
                name = name_item.text()
                amount = Decimal(amount_item.text() or "0")
                if amount > 0:
                    deductions[name] = amount

        # Get advance data
        adv_data = {
            "previous_advance": Decimal(self.prev_advance_input.text() or "0"),
            "current_advance": Decimal(self.curr_advance_input.text() or "0"),
            "advance_deduction": Decimal(self.adv_deduction_input.text() or "0"),
            "advance_balance": Decimal(self.adv_balance_label.text().replace(',', '') or "0"),
            "basic_pay": self.basic_pay,
            "total_working_days": self.total_working_days_input.text().strip(),
            "days_worked": self.days_worked_input.text().strip(),
        }

        return allowances, deductions, adv_data
