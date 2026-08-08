"""Employee Management tab."""

import logging
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QComboBox,
    QLabel,
    QMessageBox,
)
from PyQt6.QtCore import Qt

from app.services import EmployeeService, FirmService
from app.ui.dialogs.employee_dialog import AddEmployeeDialog, EditEmployeeDialog

logger = logging.getLogger(__name__)


class EmployeeManagementTab(QWidget):
    """Tab for managing employees."""

    def __init__(self):
        """Initialize the Employee Management tab."""
        super().__init__()
        self.init_ui()
        self.refresh_firms()

    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()

        # Title
        title = QLabel("Employee Management")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)

        # Firm selector
        selector_layout = QHBoxLayout()
        selector_layout.addWidget(QLabel("Select Firm:"))
        self.firm_combo = QComboBox()
        self.firm_combo.currentIndexChanged.connect(self.on_firm_changed)
        selector_layout.addWidget(self.firm_combo)
        selector_layout.addStretch()
        layout.addLayout(selector_layout)

        # Buttons
        button_layout = QHBoxLayout()

        add_btn = QPushButton("Add Employee")
        add_btn.clicked.connect(self.add_employee)
        button_layout.addWidget(add_btn)

        edit_btn = QPushButton("Edit Employee")
        edit_btn.clicked.connect(self.edit_employee)
        button_layout.addWidget(edit_btn)

        delete_btn = QPushButton("Delete Employee")
        delete_btn.clicked.connect(self.delete_employee)
        button_layout.addWidget(delete_btn)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_employees)
        button_layout.addWidget(refresh_btn)

        layout.addLayout(button_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "Designation", "Base Pay", "PAN", "Type", "Status"]
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        layout.addWidget(self.table)

        self.setLayout(layout)

    def refresh_firms(self):
        """Refresh firms in combo box."""
        try:
            firms = FirmService.get_all_firms()
            self.firm_combo.clear()
            self.firm_combo.addItem("-- Select a firm --", None)

            for firm in firms:
                self.firm_combo.addItem(firm.name, firm.id)

            if len(firms) > 0:
                self.firm_combo.setCurrentIndex(1)
            else:
                self.refresh_employees()

        except Exception as e:
            logger.error(f"Error refreshing firms: {e}")

    def on_firm_changed(self):
        """Handle firm selection change."""
        self.refresh_employees()

    def refresh_employees(self):
        """Refresh the employees table."""
        try:
            firm_id = self.firm_combo.currentData()
            if not firm_id:
                self.table.setRowCount(0)
                return

            employees = EmployeeService.get_regular_employees_by_firm(firm_id)
            self.table.setRowCount(len(employees))

            for row, emp in enumerate(employees):
                self.table.setItem(row, 0, QTableWidgetItem(str(emp.id)))
                self.table.setItem(row, 1, QTableWidgetItem(emp.name))
                self.table.setItem(row, 2, QTableWidgetItem(emp.designation or ""))
                self.table.setItem(
                    row, 3, QTableWidgetItem(f"₹{emp.base_pay:,.2f}")
                )
                self.table.setItem(row, 4, QTableWidgetItem(emp.pan_number or ""))
                emp_type_val = emp.employee_type.value if hasattr(emp.employee_type, 'value') else str(emp.employee_type)
                if str(emp_type_val).lower() == "intern":
                    display_type = "Intern"
                else:
                    display_type = "Employee"
                self.table.setItem(
                    row, 5, QTableWidgetItem(display_type)
                )
                status = "Active" if emp.is_active else "Inactive"
                self.table.setItem(row, 6, QTableWidgetItem(status))

            self.table.resizeColumnsToContents()
            logger.info(f"Refreshed {len(employees)} employees")

        except Exception as e:
            logger.error(f"Error refreshing employees: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load employees: {e}")

    def add_employee(self):
        """Add a new employee."""
        firm_id = self.firm_combo.currentData()
        if not firm_id:
            QMessageBox.warning(self, "Warning", "Please select a firm first")
            return

        dialog = AddEmployeeDialog(self, firm_id, default_type="Employee")
        if dialog.exec():
            emp_data = dialog.get_employee_data()
            emp = EmployeeService.create_employee(firm_id=firm_id, **emp_data)
            if emp:
                QMessageBox.information(
                    self, "Success", f"Employee '{emp.name}' created successfully"
                )
                self.refresh_employees()
            else:
                QMessageBox.critical(
                    self, "Error", "Failed to create employee"
                )

    def edit_employee(self):
        """Edit selected employee."""
        if not self.table.selectedItems():
            QMessageBox.warning(self, "Warning", "Please select an employee")
            return

        emp_id = int(self.table.item(self.table.currentRow(), 0).text())
        emp = EmployeeService.get_employee(emp_id)

        if not emp:
            QMessageBox.critical(self, "Error", "Employee not found")
            return

        dialog = EditEmployeeDialog(self, emp)
        if dialog.exec():
            emp_data = dialog.get_employee_data()
            updated = EmployeeService.update_employee(emp_id, **emp_data)
            if updated:
                QMessageBox.information(
                    self, "Success", "Employee updated successfully"
                )
                self.refresh_employees()
            else:
                QMessageBox.critical(
                    self, "Error", "Failed to update employee"
                )

    def delete_employee(self):
        """Delete selected employee."""
        if not self.table.selectedItems():
            QMessageBox.warning(self, "Warning", "Please select an employee")
            return

        emp_id = int(self.table.item(self.table.currentRow(), 0).text())
        emp_name = self.table.item(self.table.currentRow(), 1).text()

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete employee '{emp_name}'?\n\n"
            "This will also delete all associated payslips.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            if EmployeeService.delete_employee(emp_id):
                QMessageBox.information(
                    self, "Success", "Employee deleted successfully"
                )
                self.refresh_employees()
            else:
                QMessageBox.critical(self, "Error", "Failed to delete employee")
