"""Splash Screen displayed when the application initializes."""

import time
from pathlib import Path
from PyQt6.QtWidgets import (
    QSplashScreen,
    QVBoxLayout,
    QLabel,
    QProgressBar,
    QWidget,
    QFrame,
)
from PyQt6.QtGui import QPixmap, QFont, QColor, QPainter, QBrush, QPen
from PyQt6.QtCore import Qt, QSize

from app.config import Config


class SplashScreen(QSplashScreen):
    """Custom animated splash screen with Askin Softech logo and loading progress bar."""

    def __init__(self, logo_path: Path = None):
        super().__init__()
        self.logo_path = logo_path or Config.SPLASH_LOGO_PATH
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(480, 360)

        # Center on screen
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Main background card
        self.card = QFrame(self)
        self.card.setStyleSheet("""
            QFrame {
                background-color: #FFFFFF;
                border: 2px solid #E0E0E0;
                border-radius: 16px;
            }
        """)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(24, 28, 24, 20)
        card_layout.setSpacing(10)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 1. Askin Softech Logo
        self.logo_label = QLabel()
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_label.setStyleSheet("border: none;")

        if self.logo_path.exists():
            pixmap = QPixmap(str(self.logo_path))
            scaled_pixmap = pixmap.scaled(
                160, 160,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.logo_label.setPixmap(scaled_pixmap)
        else:
            self.logo_label.setText("ASKIN SOFTECH")
            self.logo_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #1A237E; border: none;")

        card_layout.addWidget(self.logo_label)

        # 2. Main App Title
        app_title = QLabel(Config.APP_TITLE)
        app_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_title.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: bold;
                color: #1A237E;
                border: none;
            }
        """)
        card_layout.addWidget(app_title)

        # 3. Developed By Label (Branding)
        dev_label = QLabel("Developed by Askin Softech")
        dev_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dev_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                font-weight: 600;
                color: #2E7D32;
                border: none;
            }
        """)
        card_layout.addWidget(dev_label)

        card_layout.addSpacing(10)

        # 4. Status message
        self.status_label = QLabel("Initializing application...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                font-size: 11px;
                color: #666666;
                border: none;
            }
        """)
        card_layout.addWidget(self.status_label)

        # 5. Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(10)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #E0E0E0;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2E7D32, stop:1 #1A237E);
                border-radius: 4px;
            }
        """)
        card_layout.addWidget(self.progress_bar)

        # 6. Version Footer
        footer_label = QLabel(f"Version {Config.APP_VERSION} | All Rights Reserved © Askin Softech")
        footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer_label.setStyleSheet("""
            QLabel {
                font-size: 10px;
                color: #999999;
                border: none;
            }
        """)
        card_layout.addWidget(footer_label)

        layout.addWidget(self.card)

    def set_progress(self, value: int, message: str = None):
        """Update progress bar percentage and status message."""
        self.progress_bar.setValue(value)
        if message:
            self.status_label.setText(message)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
