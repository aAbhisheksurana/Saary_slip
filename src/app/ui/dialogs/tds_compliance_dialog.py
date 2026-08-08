"""TDS & Salary Compliance Sheet Selection & Export Dialog."""

import logging
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QRadioButton,
    QButtonGroup,
    QCheckBox,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QGroupBox,
    QFrame,
)
from PyQt6.QtCore import Qt

from app.db import session_scope
from app.repositories import FirmRepository, EmployeeRepository
from app.services.tds_compliance_service import TDSComplianceService

logger = logging.getLogger(__name__)


class TDSComplianceDialog(QDialog):
    """Dialog for filtering and downloading Month-wise & Employee-wise Salary & TDS Compliance sheets."""

    def __init__(self, parent=None, firm_id: int = None):
        super().__init__(parent)
        self.firm_id = firm_id
        self.setWindowTitle("Download Salary & TDS Compliance Sheet")
        self.resize(620, 720)
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Title / Description Header
        header_lbl = QLabel("Salary & TDS Compliance Sheet Generator")
        header_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #1A237E;")
        sub_lbl = QLabel("Generate Month-wise or Employee-wise salary compliance sheets (Monthly, Quarterly, Yearly).")
        sub_lbl.setStyleSheet("font-size: 11px; color: #555555;")
        main_layout.addWidget(header_lbl)
        main_layout.addWidget(sub_lbl)
        main_layout.addSpacing(6)

        # 1. Firm Selection & Worker Category
        firm_box = QGroupBox("Firm & Category Selection")
        firm_layout = QHBoxLayout(firm_box)
        firm_layout.addWidget(QLabel("Select Firm:"))
        self.firm_combo = QComboBox()
        self.firm_combo.currentIndexChanged.connect(self.on_firm_changed)
        firm_layout.addWidget(self.firm_combo)

        firm_layout.addSpacing(20)
        firm_layout.addWidget(QLabel("Category:"))
        self.worker_type_combo = QComboBox()
        self.worker_type_combo.addItem("Regular Employees", "employee")
        self.worker_type_combo.addItem("Freelancers / Professionals", "freelancer")
        self.worker_type_combo.currentIndexChanged.connect(self.on_firm_changed)
        firm_layout.addWidget(self.worker_type_combo)

        main_layout.addWidget(firm_box)

        # 2. Date Range Filter Options (Monthly, Quarterly, Yearly, Custom)
        filter_box = QGroupBox("Period Filter")
        filter_layout = QVBoxLayout(filter_box)

        self.btn_group = QButtonGroup(self)

        cur_year = datetime.now().year

        # Monthly Option
        monthly_layout = QHBoxLayout()
        self.rb_monthly = QRadioButton("Monthly")
        self.rb_monthly.setChecked(True)
        self.btn_group.addButton(self.rb_monthly)

        self.month_combo = QComboBox()
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        for idx, m_name in enumerate(months, 1):
            self.month_combo.addItem(m_name, idx)
        self.month_combo.setCurrentIndex(datetime.now().month - 1)

        self.year_combo = QComboBox()
        for y in range(cur_year + 1, cur_year - 5, -1):
            self.year_combo.addItem(str(y), y)

        monthly_layout.addWidget(self.rb_monthly)
        monthly_layout.addWidget(self.month_combo)
        monthly_layout.addWidget(self.year_combo)
        filter_layout.addLayout(monthly_layout)

        # Quarterly Option
        quarterly_layout = QHBoxLayout()
        self.rb_quarterly = QRadioButton("Quarterly")
        self.btn_group.addButton(self.rb_quarterly)

        self.quarter_combo = QComboBox()
        self.quarter_combo.addItem("Q1 (Apr - Jun)", 1)
        self.quarter_combo.addItem("Q2 (Jul - Sep)", 2)
        self.quarter_combo.addItem("Q3 (Oct - Dec)", 3)
        self.quarter_combo.addItem("Q4 (Jan - Mar)", 4)

        self.q_fy_combo = QComboBox()
        for y in range(cur_year + 1, cur_year - 5, -1):
            self.q_fy_combo.addItem(f"FY {y-1}-{y}", y - 1)

        quarterly_layout.addWidget(self.rb_quarterly)
        quarterly_layout.addWidget(self.quarter_combo)
        quarterly_layout.addWidget(self.q_fy_combo)
        filter_layout.addLayout(quarterly_layout)

        # Yearly (FY) Option
        fy_layout = QHBoxLayout()
        self.rb_fy = QRadioButton("Yearly (Financial Year: Apr - Mar)")
        self.btn_group.addButton(self.rb_fy)

        self.fy_combo = QComboBox()
        for y in range(cur_year + 1, cur_year - 5, -1):
            self.fy_combo.addItem(f"FY {y-1}-{y} (Apr {y-1} - Mar {y})", y - 1)
        fy_layout.addWidget(self.rb_fy)
        fy_layout.addWidget(self.fy_combo)
        filter_layout.addLayout(fy_layout)

        # Custom Range Option
        custom_layout = QHBoxLayout()
        self.rb_custom = QRadioButton("Custom Month Range")
        self.btn_group.addButton(self.rb_custom)

        self.start_m_combo = QComboBox()
        self.end_m_combo = QComboBox()
        for idx, m_name in enumerate(months, 1):
            self.start_m_combo.addItem(m_name, idx)
            self.end_m_combo.addItem(m_name, idx)
        self.start_m_combo.setCurrentIndex(3)  # April
        self.end_m_combo.setCurrentIndex(2)  # March

        self.start_y_combo = QComboBox()
        self.end_y_combo = QComboBox()
        for y in range(cur_year + 1, cur_year - 5, -1):
            self.start_y_combo.addItem(str(y), y)
            self.end_y_combo.addItem(str(y), y)

        custom_layout.addWidget(self.rb_custom)
        custom_layout.addWidget(QLabel("From:"))
        custom_layout.addWidget(self.start_m_combo)
        custom_layout.addWidget(self.start_y_combo)
        custom_layout.addWidget(QLabel("To:"))
        custom_layout.addWidget(self.end_m_combo)
        custom_layout.addWidget(self.end_y_combo)
        filter_layout.addLayout(custom_layout)

        main_layout.addWidget(filter_box)

        # 3. Report Layout Selection (Month-wise vs Employee-wise)
        layout_box = QGroupBox("Report Layout / View Type")
        layout_sel_h = QHBoxLayout(layout_box)

        self.layout_group = QButtonGroup(self)
        self.rb_type_monthwise = QRadioButton("Month-Wise Sheet (Employees in Columns, Tabs per Month)")
        self.rb_type_monthwise.setChecked(True)
        self.rb_type_employeewise = QRadioButton("Employee-Wise Sheet (Months in Columns, Tabs per Employee)")

        self.layout_group.addButton(self.rb_type_monthwise)
        self.layout_group.addButton(self.rb_type_employeewise)

        layout_sel_h.addWidget(self.rb_type_monthwise)
        layout_sel_h.addWidget(self.rb_type_employeewise)

        main_layout.addWidget(layout_box)

        # 4. Employee Selection List
        emp_box = QGroupBox("Select Employees")
        emp_layout = QVBoxLayout(emp_box)

        top_emp_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search employee by name...")
        self.search_input.textChanged.connect(self.filter_employees_list)

        self.select_all_cb = QCheckBox("Select All")
        self.select_all_cb.setChecked(True)
        self.select_all_cb.stateChanged.connect(self.toggle_select_all)

        top_emp_layout.addWidget(self.search_input)
        top_emp_layout.addWidget(self.select_all_cb)
        emp_layout.addLayout(top_emp_layout)

        self.emp_list = QListWidget()
        emp_layout.addWidget(self.emp_list)

        main_layout.addWidget(emp_box)

        # 5. Action Buttons
        btn_layout = QHBoxLayout()

        self.btn_pdf = QPushButton("📄 Download PDF Report")
        self.btn_pdf.setStyleSheet("font-weight: bold; background-color: #1A237E; color: white; padding: 8px 16px;")
        self.btn_pdf.clicked.connect(self.generate_pdf)

        self.btn_excel = QPushButton("📊 Export to Excel (.xlsx)")
        self.btn_excel.setStyleSheet("font-weight: bold; background-color: #2E7D32; color: white; padding: 8px 16px;")
        self.btn_excel.clicked.connect(self.export_excel)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_pdf)
        btn_layout.addWidget(self.btn_excel)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_cancel)

        main_layout.addLayout(btn_layout)

        # Populate firms & employees
        self.load_firms()

    def load_firms(self):
        try:
            self.firm_combo.clear()
            with session_scope() as session:
                firm_repo = FirmRepository(session)
                firms = firm_repo.get_all()
                selected_idx = 0
                for idx, firm in enumerate(firms):
                    self.firm_combo.addItem(firm.name, firm.id)
                    if self.firm_id and firm.id == self.firm_id:
                        selected_idx = idx
                if firms:
                    self.firm_combo.setCurrentIndex(selected_idx)
        except Exception as e:
            logger.error(f"Error loading firms in TDS dialog: {e}", exc_info=True)

    def on_firm_changed(self):
        try:
            current_firm_id = self.firm_combo.currentData()
            if not current_firm_id:
                return
            self.load_employees(current_firm_id)
        except Exception as e:
            logger.error(f"Error in on_firm_changed: {e}", exc_info=True)

    def load_employees(self, firm_id: int):
        try:
            self.emp_list.clear()
            selected_cat = self.worker_type_combo.currentData() if hasattr(self, 'worker_type_combo') else "employee"
            is_freelancer_cat = (selected_cat == "freelancer")

            with session_scope() as session:
                emp_repo = EmployeeRepository(session)
                all_employees = emp_repo.get_by_firm(firm_id)
                for emp in all_employees:
                    emp_type = emp.employee_type.value if hasattr(emp.employee_type, 'value') else str(emp.employee_type)
                    is_f = str(emp_type).strip().lower() in ("freelancer", "contractor", "supplier", "landlord")
                    
                    if is_freelancer_cat and not is_f:
                        continue
                    if not is_freelancer_cat and is_f:
                        continue

                    desig = getattr(emp, 'designation', 'N/A') or 'N/A'
                    pan = getattr(emp, 'pan_number', 'N/A') or 'N/A'
                    gst = getattr(emp, 'gst_number', '') or ''
                    extra_info = f"GSTIN: {gst}" if (is_freelancer_cat and gst) else f"PAN: {pan}"
                    item_text = f"{emp.name} ({desig}) - {extra_info}"
                    item = QListWidgetItem(item_text)
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Checked)
                    item.setData(Qt.ItemDataRole.UserRole, emp.id)
                    self.emp_list.addItem(item)
        except Exception as e:
            logger.error(f"Error loading employees in TDS dialog: {e}", exc_info=True)

    def filter_employees_list(self, text: str):
        query = text.lower().strip()
        for i in range(self.emp_list.count()):
            item = self.emp_list.item(i)
            item.setHidden(query not in item.text().lower())

    def toggle_select_all(self, state: int):
        is_checked = (state == Qt.CheckState.Checked.value or state == 2)
        for i in range(self.emp_list.count()):
            item = self.emp_list.item(i)
            if not item.isHidden():
                item.setCheckState(Qt.CheckState.Checked if is_checked else Qt.CheckState.Unchecked)

    def get_selected_employee_ids(self) -> list[int]:
        selected_ids = []
        for i in range(self.emp_list.count()):
            item = self.emp_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                emp_id = item.data(Qt.ItemDataRole.UserRole)
                if emp_id:
                    selected_ids.append(emp_id)
        return selected_ids

    def get_date_filter_params(self):
        firm_id = self.firm_combo.currentData()
        report_type = "monthwise" if self.rb_type_monthwise.isChecked() else "employeewise"
        is_freelancer = (self.worker_type_combo.currentData() == "freelancer")

        if self.rb_monthly.isChecked():
            date_mode = "monthly"
            m = self.month_combo.currentData()
            y = self.year_combo.currentData()
            return {
                "firm_id": firm_id,
                "date_mode": date_mode,
                "month": m,
                "year": y,
                "report_type": report_type,
                "is_freelancer": is_freelancer,
            }
        elif self.rb_quarterly.isChecked():
            date_mode = "quarterly"
            q = self.quarter_combo.currentData()
            fy_start = self.q_fy_combo.currentData()
            return {
                "firm_id": firm_id,
                "date_mode": date_mode,
                "quarter": q,
                "fy_start_year": fy_start,
                "report_type": report_type,
                "is_freelancer": is_freelancer,
            }
        elif self.rb_fy.isChecked():
            date_mode = "yearly"
            fy_start_year = self.fy_combo.currentData()
            return {
                "firm_id": firm_id,
                "date_mode": date_mode,
                "fy_start_year": fy_start_year,
                "report_type": report_type,
                "is_freelancer": is_freelancer,
            }
        else:
            date_mode = "custom"
            sm = self.start_m_combo.currentData()
            sy = self.start_y_combo.currentData()
            em = self.end_m_combo.currentData()
            ey = self.end_y_combo.currentData()
            return {
                "firm_id": firm_id,
                "date_mode": date_mode,
                "start_month": sm,
                "start_year": sy,
                "end_month": em,
                "end_year": ey,
                "report_type": report_type,
                "is_freelancer": is_freelancer,
            }

    def generate_pdf(self):
        selected_emp_ids = self.get_selected_employee_ids()
        if not selected_emp_ids:
            QMessageBox.warning(self, "Selection Required", "Please select at least one employee.")
            return

        params = self.get_date_filter_params()
        default_filename = f"Salary_Compliance_{params['report_type']}_{params['date_mode']}.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Compliance PDF", default_filename, "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        out_path = Path(file_path)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        success = TDSComplianceService.generate_pdf_report(
            firm_id=params["firm_id"],
            employee_ids=selected_emp_ids,
            output_path=out_path,
            **{k: v for k, v in params.items() if k != "firm_id"}
        )

        if success:
            QMessageBox.information(self, "Success", f"Compliance PDF generated successfully:\n{out_path}")
            self.accept()
        else:
            QMessageBox.critical(self, "Error", "Failed to generate Compliance PDF. Please check logs.")

    def export_excel(self):
        selected_emp_ids = self.get_selected_employee_ids()
        if not selected_emp_ids:
            QMessageBox.warning(self, "Selection Required", "Please select at least one employee.")
            return

        params = self.get_date_filter_params()
        default_filename = f"Salary_Compliance_{params['report_type']}_{params['date_mode']}.xlsx"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Compliance Excel", default_filename, "Excel Files (*.xlsx)"
        )
        if not file_path:
            return

        out_path = Path(file_path)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
        success = TDSComplianceService.export_excel_report(
            firm_id=params["firm_id"],
            employee_ids=selected_emp_ids,
            output_path=out_path,
            **{k: v for k, v in params.items() if k != "firm_id"}
        )

        if success:
            QMessageBox.information(self, "Success", f"Compliance Excel exported successfully:\n{out_path}")
            self.accept()
        else:
            QMessageBox.critical(self, "Error", "Failed to export Compliance Excel. Please check logs.")
