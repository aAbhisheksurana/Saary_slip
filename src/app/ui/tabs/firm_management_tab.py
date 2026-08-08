"""Firm Management tab for managing company/firm details."""

import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QMessageBox,
    QLabel,
)
from PyQt6.QtCore import Qt

from app.services import FirmService
from app.ui.dialogs.firm_dialog import AddFirmDialog, EditFirmDialog

logger = logging.getLogger(__name__)


class FirmManagementTab(QWidget):
    """Tab for managing firms."""

    def __init__(self):
        """Initialize the Firm Management tab."""
        super().__init__()
        self.init_ui()
        self.refresh_firms()

    def init_ui(self):
        """Initialize user interface."""
        layout = QVBoxLayout()

        # Title
        title = QLabel("Firm Management")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)

        # Buttons
        button_layout = QHBoxLayout()

        add_btn = QPushButton("Add Firm")
        add_btn.clicked.connect(self.add_firm)
        button_layout.addWidget(add_btn)

        edit_btn = QPushButton("Edit Firm")
        edit_btn.clicked.connect(self.edit_firm)
        button_layout.addWidget(edit_btn)

        delete_btn = QPushButton("Delete Firm")
        delete_btn.clicked.connect(self.delete_firm)
        button_layout.addWidget(delete_btn)

        upload_logo_btn = QPushButton("Upload Logo")
        upload_logo_btn.clicked.connect(self.upload_logo)
        button_layout.addWidget(upload_logo_btn)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh_firms)
        button_layout.addWidget(refresh_btn)

        layout.addLayout(button_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "City", "PAN", "GST", "Phone"]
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
        """Refresh the firms table."""
        try:
            firms = FirmService.get_all_firms()
            self.table.setRowCount(len(firms))

            for row, firm in enumerate(firms):
                self.table.setItem(row, 0, QTableWidgetItem(str(firm.id)))
                self.table.setItem(row, 1, QTableWidgetItem(firm.name))
                self.table.setItem(row, 2, QTableWidgetItem(firm.city or ""))
                self.table.setItem(
                    row, 3, QTableWidgetItem(firm.pan_number or "")
                )
                self.table.setItem(
                    row, 4, QTableWidgetItem(firm.gst_number or "")
                )
                self.table.setItem(row, 5, QTableWidgetItem(firm.phone or ""))

            self.table.resizeColumnsToContents()
            logger.info(f"Refreshed {len(firms)} firms")

        except Exception as e:
            logger.error(f"Error refreshing firms: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load firms: {e}")

    def add_firm(self):
        """Add a new firm."""
        dialog = AddFirmDialog(self)
        if dialog.exec():
            firm_data = dialog.get_firm_data()
            logo_path = firm_data.pop("logo_path", None)
            firm = FirmService.create_firm(**firm_data)
            if firm:
                if logo_path:
                    FirmService.upload_logo(firm.id, logo_path)
                QMessageBox.information(
                    self, "Success", f"Firm '{firm.name}' created successfully"
                )
                self.refresh_firms()
            else:
                QMessageBox.critical(
                    self, "Error", "Failed to create firm"
                )

    def edit_firm(self):
        """Edit selected firm."""
        if not self.table.selectedItems():
            QMessageBox.warning(self, "Warning", "Please select a firm")
            return

        firm_id = int(self.table.item(self.table.currentRow(), 0).text())
        firm = FirmService.get_firm(firm_id)

        if not firm:
            QMessageBox.critical(self, "Error", "Firm not found")
            return

        dialog = EditFirmDialog(self, firm)
        if dialog.exec():
            firm_data = dialog.get_firm_data()
            logo_path = firm_data.pop("logo_path", None)
            updated = FirmService.update_firm(firm_id, **firm_data)
            if updated:
                if logo_path:
                    FirmService.upload_logo(firm_id, logo_path)
                QMessageBox.information(
                    self, "Success", "Firm updated successfully"
                )
                self.refresh_firms()
            else:
                QMessageBox.critical(
                    self, "Error", "Failed to update firm"
                )

    def delete_firm(self):
        """Delete selected firm."""
        if not self.table.selectedItems():
            QMessageBox.warning(self, "Warning", "Please select a firm")
            return

        firm_id = int(self.table.item(self.table.currentRow(), 0).text())
        firm_name = self.table.item(self.table.currentRow(), 1).text()

        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete firm '{firm_name}'?\n\n"
            "This will also delete all associated employees and payslips.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            if FirmService.delete_firm(firm_id):
                QMessageBox.information(
                    self, "Success", "Firm deleted successfully"
                )
                self.refresh_firms()
            else:
                QMessageBox.critical(self, "Error", "Failed to delete firm")

    def upload_logo(self):
        """Upload logo for selected firm."""
        if not self.table.selectedItems():
            QMessageBox.warning(self, "Warning", "Please select a firm")
            return

        firm_id = int(self.table.item(self.table.currentRow(), 0).text())

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Firm Logo",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp);;All Files (*)",
        )

        if file_path:
            if FirmService.upload_logo(firm_id, file_path):
                QMessageBox.information(
                    self, "Success", "Logo uploaded successfully"
                )
                self.refresh_firms()
            else:
                QMessageBox.critical(
                    self, "Error", "Failed to upload logo"
                )
