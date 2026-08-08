"""Batch Print dialog for generating merged payslips."""

import os
import sys
import subprocess
import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QCheckBox,
    QSpinBox,
    QLabel,
    QMessageBox,
    QWidget,
)
from PyQt6.QtCore import Qt

from app.services import EmployeeService, PayslipService
from app.db import session_scope
from app.repositories import PayslipRepository
from app.config import Config

logger = logging.getLogger(__name__)


class BatchPrintDialog(QDialog):
    """Dialog for setting up batch printing."""

    def __init__(self, firm_id: int, month: int, year: int, parent=None):
        super().__init__(parent)
        self.firm_id = firm_id
        self.month = month
        self.year = year
        self.payslips_data = []  # List of dicts with info
        
        self.setWindowTitle(f"Batch Print Queue - {month:02d}/{year}")
        self.resize(700, 500)
        self.init_ui()
        self.load_data()

    def init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()
        
        # Info label
        info = QLabel(f"Select payslips to print and set the number of copies.\nThey will be printed 2 per A4 page automatically.")
        info.setStyleSheet("color: #666; font-size: 14px; margin-bottom: 10px;")
        layout.addWidget(info)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["Select", "Employee", "Designation", "Net Pay", "Copies"]
        )
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        # Buttons
        btn_layout = QHBoxLayout()
        
        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.clicked.connect(self.select_all)
        
        self.deselect_all_btn = QPushButton("Deselect All")
        self.deselect_all_btn.clicked.connect(self.deselect_all)
        
        self.generate_btn = QPushButton("🖨️ Generate Print File")
        self.generate_btn.setStyleSheet("background-color: #2196F3; color: white; padding: 8px; font-weight: bold;")
        self.generate_btn.clicked.connect(self.generate_batch)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.select_all_btn)
        btn_layout.addWidget(self.deselect_all_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.generate_btn)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def load_data(self):
        """Load generated payslips for the firm/month/year."""
        try:
            with session_scope() as session:
                repo = PayslipRepository(session)
                payslips = repo.get_payslips_by_month_year(self.firm_id, self.month, self.year)
                
                # Only keep ones that have been generated
                valid_payslips = [p for p in payslips if p.is_generated]
                
                self.table.setRowCount(len(valid_payslips))
                
                for row, payslip in enumerate(valid_payslips):
                    employee = EmployeeService.get_employee(payslip.employee_id)
                    emp_name = employee.name if employee else "Unknown"
                    emp_desig = employee.designation if employee else "Unknown"
                    
                    # Store id for later
                    self.payslips_data.append(payslip.id)
                    
                    # Checkbox
                    cb = QCheckBox()
                    cb.setChecked(True)
                    cb_widget = QWidget()
                    cb_layout = QHBoxLayout(cb_widget)
                    cb_layout.addWidget(cb)
                    cb_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    cb_layout.setContentsMargins(0, 0, 0, 0)
                    self.table.setCellWidget(row, 0, cb_widget)
                    
                    # Details
                    self.table.setItem(row, 1, QTableWidgetItem(emp_name))
                    self.table.setItem(row, 2, QTableWidgetItem(emp_desig))
                    self.table.setItem(row, 3, QTableWidgetItem(f"₹ {payslip.net_pay}"))
                    
                    # Copies
                    spin = QSpinBox()
                    spin.setMinimum(1)
                    spin.setMaximum(10)
                    spin.setValue(1)
                    self.table.setCellWidget(row, 4, spin)
                    
        except Exception as e:
            logger.error(f"Error loading payslips for batch print: {e}")
            QMessageBox.critical(self, "Error", f"Could not load payslips: {e}")

    def select_all(self):
        for row in range(self.table.rowCount()):
            widget = self.table.cellWidget(row, 0)
            if widget:
                cb = widget.layout().itemAt(0).widget()
                cb.setChecked(True)

    def deselect_all(self):
        for row in range(self.table.rowCount()):
            widget = self.table.cellWidget(row, 0)
            if widget:
                cb = widget.layout().itemAt(0).widget()
                cb.setChecked(False)

    def generate_batch(self):
        selected_ids = []
        for row in range(self.table.rowCount()):
            widget = self.table.cellWidget(row, 0)
            if widget:
                cb = widget.layout().itemAt(0).widget()
                if cb.isChecked():
                    payslip_id = self.payslips_data[row]
                    spin = self.table.cellWidget(row, 4)
                    copies = spin.value() if spin else 1
                    
                    # Add ID multiple times if copies > 1
                    for _ in range(copies):
                        selected_ids.append(payslip_id)
                        
        if not selected_ids:
            QMessageBox.warning(self, "No Selection", "Please select at least one payslip to print.")
            return
            
        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("Generating...")
        
        # Determine output path
        output_dir = Config.PDF_OUTPUT_DIR / str(self.year) / f"{self.month:02d}"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"Batch_Print_{self.month:02d}_{self.year}.pdf"
        
        try:
            success = PayslipService.generate_batch_pdf(selected_ids, str(output_path))
            if success:
                QMessageBox.information(self, "Success", "Batch Print PDF generated successfully!")
                self.open_pdf(str(output_path))
                self.accept()
            else:
                QMessageBox.critical(self, "Error", "Failed to generate Batch Print PDF.")
        except Exception as e:
            logger.error(f"Exception during batch print: {e}")
            QMessageBox.critical(self, "Error", f"Error generating file: {e}")
        finally:
            self.generate_btn.setEnabled(True)
            self.generate_btn.setText("🖨️ Generate Print File")
            
    def open_pdf(self, path):
        if not path or not os.path.exists(path):
            return
        try:
            if sys.platform == 'win32':
                os.startfile(path)
            elif sys.platform == 'darwin':
                subprocess.call(['open', path])
            else:
                subprocess.call(['xdg-open', path])
        except Exception as e:
            logger.error(f"Could not open batch PDF: {e}")
