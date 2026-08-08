"""Dialog for manual payment advice entry and calculations."""

import logging
from decimal import Decimal
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QCheckBox,
    QGroupBox,
    QFormLayout,
    QMessageBox,
    QDateEdit,
    QTextEdit,
)
import calendar
from PyQt6.QtCore import Qt, QDate

logger = logging.getLogger(__name__)


class ManualPaymentAdviceDialog(QDialog):
    """Dialog for manual payment advice adjustment and generation."""

    def __init__(self, party, firm, month: int, year: int, parent=None):
        super().__init__(parent)
        self.party = party
        self.firm = firm
        self.month = month
        self.year = year
        self.result_data = None

        party_type = getattr(party, 'employee_type', 'Freelancer')
        party_type_str = party_type.value if hasattr(party_type, 'value') else str(party_type)
        self.setWindowTitle(f"Generate Payment Advice - {party.name} ({party_type_str})")
        self.resize(550, 680)

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)

        # Header Info
        header_box = QGroupBox("Party & Period Information")
        h_layout = QFormLayout(header_box)
        h_layout.addRow("Party Name:", QLabel(f"<b>{self.party.name}</b>"))
        h_layout.addRow("Designation / Profession:", QLabel(self.party.designation or "N/A"))
        
        party_type = getattr(self.party, 'employee_type', 'Freelancer')
        party_type_str = party_type.value if hasattr(party_type, 'value') else str(party_type)
        h_layout.addRow("Category / Type:", QLabel(party_type_str))

        gstin = getattr(self.party, 'gst_number', '') or ""
        pan = self.party.pan_number or ""
        h_layout.addRow("GSTIN / PAN:", QLabel(f"GSTIN: {gstin or 'N/A'} | PAN: {pan or 'N/A'}"))
        month_name_str = calendar.month_name[self.month]
        h_layout.addRow("Period:", QLabel(f"<b>{month_name_str} {self.year}</b>"))
        main_layout.addWidget(header_box)

        # Financial Inputs Box
        fin_box = QGroupBox("Invoice & Tax Details")
        f_layout = QFormLayout(fin_box)

        # Base Amount / Rent / Retainer Fee
        base_label = "Rent Amount (₹):" if party_type_str.lower() == "landlord" else "Base Fee / Retainer (₹):"
        self.base_fee_input = QLineEdit()
        self.base_fee_input.setText(str(self.party.base_pay or 0))
        self.base_fee_input.textChanged.connect(self.calculate_totals)
        f_layout.addRow(base_label, self.base_fee_input)

        # Invoice Number & Address
        self.invoice_no_input = QLineEdit()
        self.invoice_no_input.setPlaceholderText("e.g. INV/2026/001")
        f_layout.addRow("Invoice Number:", self.invoice_no_input)

        party_addr = getattr(self.party, 'address', '') or ""
        self.address_input = QLineEdit(party_addr)
        self.address_input.setPlaceholderText("e.g. 123 Main Street, Jaipur")
        f_layout.addRow("Party Address:", self.address_input)

        # Invoice Period & Invoice For
        self.invoice_period_input = QLineEdit()
        self.invoice_period_input.setPlaceholderText("e.g. 01-Aug to 31-Aug")
        f_layout.addRow("Invoice Period:", self.invoice_period_input)

        default_for = "Rent" if party_type_str.lower() == "landlord" else (self.party.designation or "Web Development")
        self.invoice_for_input = QLineEdit(default_for)
        self.invoice_for_input.setPlaceholderText("e.g. Web Development / Rent / Retainer")
        f_layout.addRow("Invoice For:", self.invoice_for_input)

        # GST Inputs
        self.gst_cb = QCheckBox("Apply GST")
        self.gst_cb.setChecked(bool(gstin))
        self.gst_cb.toggled.connect(self.calculate_totals)
        f_layout.addRow("GST Applicable:", self.gst_cb)

        self.gst_rate_combo = QComboBox()
        self.gst_rate_combo.addItems(["18%", "12%", "5%", "0%"])
        self.gst_rate_combo.setCurrentText("18%")
        self.gst_rate_combo.currentTextChanged.connect(self.calculate_totals)
        f_layout.addRow("GST Rate:", self.gst_rate_combo)

        self.gst_mode_combo = QComboBox()
        self.gst_mode_combo.addItems(["CGST + SGST (Intra-State)", "IGST (Inter-State)"])

        party_state = (getattr(self.party, 'state', '') or '').strip().lower()
        firm_state = (getattr(self.firm, 'state', '') or '').strip().lower()
        if party_state and firm_state and party_state != firm_state:
            self.gst_mode_combo.setCurrentText("IGST (Inter-State)")
        else:
            self.gst_mode_combo.setCurrentText("CGST + SGST (Intra-State)")

        self.gst_mode_combo.currentTextChanged.connect(self.calculate_totals)
        f_layout.addRow("GST Type:", self.gst_mode_combo)

        # TDS Inputs
        self.tds_cb = QCheckBox("Deduct TDS")
        self.tds_cb.setChecked(True)
        self.tds_cb.toggled.connect(self.calculate_totals)
        f_layout.addRow("TDS Deduction:", self.tds_cb)

        default_tds_rate = "10.0"
        if party_type_str.lower() in ("supplier", "contractor"):
            default_tds_rate = "2.0"

        self.tds_rate_input = QLineEdit(default_tds_rate)
        self.tds_rate_input.textChanged.connect(self.calculate_totals)
        f_layout.addRow("TDS Rate (%):", self.tds_rate_input)

        # Additions & Deductions
        self.reimbursement_input = QLineEdit("0")
        self.reimbursement_input.textChanged.connect(self.calculate_totals)
        f_layout.addRow("Reimbursements (₹):", self.reimbursement_input)

        self.reimbursement_desc_input = QLineEdit()
        self.reimbursement_desc_input.setPlaceholderText("e.g. Travel & Food Expenses")
        f_layout.addRow("Reimbursement Details:", self.reimbursement_desc_input)

        self.advance_input = QLineEdit("0")
        self.advance_input.textChanged.connect(self.calculate_totals)
        f_layout.addRow("Advances (₹):", self.advance_input)

        self.advance_desc_input = QLineEdit()
        self.advance_desc_input.setPlaceholderText("e.g. Advance paid on 01-Aug")
        f_layout.addRow("Advance Details:", self.advance_desc_input)

        main_layout.addWidget(fin_box)

        # Bank & Transaction Details Box
        bank_box = QGroupBox("Firm Paying Bank & Payment Details")
        b_layout = QFormLayout(bank_box)

        self.firm_bank_combo = QComboBox()
        firm_banks = getattr(self.firm, 'bank_details', []) or []
        if isinstance(firm_banks, dict):
            firm_banks = [firm_banks]

        added_banks = 0
        if isinstance(firm_banks, list):
            for b in firm_banks:
                if isinstance(b, dict) and b.get("bank_name"):
                    b_name = b.get("bank_name", "")
                    ac_no = b.get("account_number", "")
                    label = f"{b_name} (A/C: {ac_no})" if ac_no else b_name
                    self.firm_bank_combo.addItem(label, b)
                    added_banks += 1

        if added_banks == 0:
            self.firm_bank_combo.addItem("Cash / Default Account", {})

        b_layout.addRow("Paid From Bank:", self.firm_bank_combo)

        self.payment_mode_combo = QComboBox()
        self.payment_mode_combo.addItems(["NEFT", "RTGS", "IMPS", "UPI", "Cheque", "Cash"])
        b_layout.addRow("Payment Mode:", self.payment_mode_combo)

        self.payment_date = QDateEdit(QDate.currentDate())
        self.payment_date.setCalendarPopup(True)
        b_layout.addRow("Payment Date:", self.payment_date)

        self.declaration_input = QTextEdit()
        self.declaration_input.setMaximumHeight(65)
        self.declaration_input.setPlainText(
            "We hereby declare that the particulars given above are true and correct. "
            "The payment has been processed towards full and final settlement of the specified invoice/service."
        )
        b_layout.addRow("Declaration:", self.declaration_input)

        main_layout.addWidget(bank_box)

        # Summary Live Preview
        summary_box = QGroupBox("Payment Summary Preview")
        s_layout = QFormLayout(summary_box)
        self.lbl_base_calc = QLabel("₹ 0.00")
        self.lbl_gst_calc = QLabel("₹ 0.00")
        self.lbl_tds_calc = QLabel("₹ 0.00")
        self.lbl_net_calc = QLabel("<b>₹ 0.00</b>")
        self.lbl_net_calc.setStyleSheet("font-size: 14px; color: #2E7D32;")

        s_layout.addRow("Taxable Value:", self.lbl_base_calc)
        s_layout.addRow("GST Amount:", self.lbl_gst_calc)
        s_layout.addRow("TDS Deducted:", self.lbl_tds_calc)
        s_layout.addRow("Net Amount Payable:", self.lbl_net_calc)

        main_layout.addWidget(summary_box)

        # Action Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Generate Payment Advice PDF")
        save_btn.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px;")
        save_btn.clicked.connect(self.on_accept)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        main_layout.addLayout(btn_layout)

        # Connect calculation signals
        self.base_fee_input.textChanged.connect(self.calculate_totals)
        self.gst_cb.toggled.connect(self.calculate_totals)
        self.gst_rate_combo.currentIndexChanged.connect(self.calculate_totals)
        self.gst_mode_combo.currentIndexChanged.connect(self.calculate_totals)
        self.tds_cb.toggled.connect(self.calculate_totals)

        # Initial trigger
        self.calculate_totals()

    def calculate_totals(self):
        """Perform real-time GST and TDS calculations."""
        try:
            base_fee = Decimal(self.base_fee_input.text() or "0")
            reimbursement = Decimal(self.reimbursement_input.text() or "0")
            advance_amt = Decimal(self.advance_input.text() or "0")

            gst_amount = Decimal("0")
            taxable_val = base_fee

            if self.gst_cb.isChecked():
                rate_str = self.gst_rate_combo.currentText().replace("%", "")
                gst_rate = Decimal(rate_str) / Decimal("100")
                gst_amount = (base_fee * gst_rate).quantize(Decimal("0.01"))

            sub_total_a = taxable_val + gst_amount
            sub_total_b = sub_total_a + reimbursement

            tds_amount = Decimal("0")
            if self.tds_cb.isChecked():
                tds_rate = Decimal(self.tds_rate_input.text() or "0") / Decimal("100")
                tds_amount = (taxable_val * tds_rate).quantize(Decimal("0.01"))

            net_pay = sub_total_b - tds_amount - advance_amt

            self.lbl_base_calc.setText(f"₹ {taxable_val:,.2f}")
            self.lbl_gst_calc.setText(f"₹ {gst_amount:,.2f}  (Sub Total A: ₹ {sub_total_a:,.2f})")
            self.lbl_tds_calc.setText(f"₹ {tds_amount:,.2f}")
            self.lbl_net_calc.setText(f"<b>₹ {net_pay:,.2f}</b>")

        except Exception as e:
            logger.debug(f"Calculation preview update error: {e}")

    def on_accept(self):
        """Validate and package output data."""
        try:
            base_fee = Decimal(self.base_fee_input.text() or "0")
            reimbursement = Decimal(self.reimbursement_input.text() or "0")
            advance_amt = Decimal(self.advance_input.text() or "0")

            gst_amount = Decimal("0")
            taxable_val = base_fee
            gst_rate_val = Decimal("0")

            if self.gst_cb.isChecked():
                rate_str = self.gst_rate_combo.currentText().replace("%", "")
                gst_rate_val = Decimal(rate_str)
                gst_rate = gst_rate_val / Decimal("100")
                gst_amount = (base_fee * gst_rate).quantize(Decimal("0.01"))

            sub_total_a = taxable_val + gst_amount
            sub_total_b = sub_total_a + reimbursement

            tds_amount = Decimal("0")
            tds_rate_val = Decimal("0")
            if self.tds_cb.isChecked():
                tds_rate_val = Decimal(self.tds_rate_input.text() or "0")
                tds_amount = (taxable_val * (tds_rate_val / Decimal("100"))).quantize(Decimal("0.01"))

            net_pay = sub_total_b - tds_amount - advance_amt

            # CGST / SGST vs IGST from dropdown selection
            is_interstate = "IGST" in self.gst_mode_combo.currentText()

            if is_interstate:
                cgst = Decimal("0")
                sgst = Decimal("0")
                igst = gst_amount
            else:
                cgst = (gst_amount / Decimal("2")).quantize(Decimal("0.01"))
                sgst = gst_amount - cgst
                igst = Decimal("0")

            # Selected Bank
            selected_bank = self.firm_bank_combo.currentData() or {}

            self.result_data = {
                "base_fee": base_fee,
                "invoice_number": self.invoice_no_input.text().strip(),
                "party_address": self.address_input.text().strip(),
                "invoice_period": self.invoice_period_input.text().strip(),
                "invoice_for": self.invoice_for_input.text().strip(),
                "taxable_value": taxable_val,
                "gst_rate": gst_rate_val,
                "gst_amount": gst_amount,
                "cgst": cgst,
                "sgst": sgst,
                "igst": igst,
                "sub_total_a": sub_total_a,
                "reimbursements": reimbursement,
                "reimbursement_desc": self.reimbursement_desc_input.text().strip(),
                "sub_total_b": sub_total_b,
                "tds_section": "",
                "tds_rate": tds_rate_val,
                "tds_amount": tds_amount,
                "advances": advance_amt,
                "advance_desc": self.advance_desc_input.text().strip(),
                "net_pay": net_pay,
                "firm_bank": selected_bank,
                "payment_mode": self.payment_mode_combo.currentText(),
                "payment_date": self.payment_date.date().toString("dd-MM-yyyy"),
                "declaration": self.declaration_input.toPlainText().strip(),
            }

            self.accept()

        except Exception as e:
            logger.error(f"Error preparing payment advice data: {e}")
            QMessageBox.warning(self, "Validation Error", f"Please check your input values: {e}")
