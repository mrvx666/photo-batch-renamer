"""Project-wide visual tokens for the native PySide6 interface."""


def application_stylesheet() -> str:
    """Return the native, light Fluent-inspired application stylesheet."""
    return """
        QMainWindow, QWidget#appRoot { background: #F5F7FA; color: #1F2937; font-family: \"Microsoft YaHei UI\"; }
        QFrame#surfaceCard { background: #FFFFFF; border: 1px solid #E4E9F0; border-radius: 14px; }
        QFrame#floatingActions { background: #FFFFFF; border: 1px solid #D9E2F0; border-radius: 12px; }
        QFrame#floatingClearAction { background: rgba(255, 255, 255, 235); border: 1px solid #D9E2F0; border-radius: 10px; }
        QLabel#surfaceTitle { color: #172033; font-size: 15px; font-weight: 700; }
        QLabel#formatHint, QLabel#statusHint { color: #667085; }
        QLineEdit, QPlainTextEdit, QSpinBox { background: #FFFFFF; border: 1px solid #D6DCE5; border-radius: 8px; padding: 6px 9px; selection-background-color: #DCEBFF; }
        QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus { border: 2px solid #3B82F6; }
        QRadioButton { spacing: 8px; padding: 4px 0; color: #344054; }
        QRadioButton::indicator { width: 18px; height: 18px; }
        QRadioButton::indicator:unchecked { border: 1px solid #B8C2D0; border-radius: 9px; background: #FFFFFF; }
        QRadioButton::indicator:checked { border: 5px solid #2563EB; border-radius: 9px; background: #FFFFFF; }
        QPushButton#primaryActionButton { background: #2563EB; color: #FFFFFF; border: 1px solid #2563EB; border-radius: 9px; font-size: 16px; font-weight: 700; padding: 0 24px; }
        QPushButton#primaryActionButton:hover { background: #1D4ED8; border-color: #1D4ED8; }
        QPushButton#primaryActionButton:disabled { background: #AFC8F8; border-color: #AFC8F8; }
        QPushButton#secondaryActionButton { background: #FFFFFF; color: #344054; border: 1px solid #CBD5E1; border-radius: 8px; padding: 0 16px; }
        QPushButton#secondaryActionButton:hover { background: #F1F5F9; border-color: #94A3B8; }
        QPushButton#secondaryActionButton:disabled { color: #98A2B3; background: #F8FAFC; border-color: #E2E8F0; }
        QPushButton#clearActionButton { background: #FFFFFF; color: #475467; border: 1px solid #CBD5E1; border-radius: 7px; font-size: 14px; font-weight: 600; padding: 0 14px; }
        QPushButton#clearActionButton:hover { background: #FEF2F2; color: #B42318; border-color: #FCA5A5; }
        QProgressBar { border: 1px solid #D6DCE5; border-radius: 6px; background: #F8FAFC; text-align: center; }
        QProgressBar::chunk { background: #3B82F6; border-radius: 5px; }
        QScrollArea#cardsScrollArea, QWidget#cardsGridHost { background: #FFFFFF; border: none; }
        QFrame#photoCard { background: #FFFFFF; border: 1px solid #EDF1F5; border-radius: 12px; }
        QFrame#photoCard:hover { border-color: #B8D4FF; }
        QLabel#numberBadge { background: #EEF4FF; color: #2563EB; border-radius: 7px; padding: 4px 8px; font-weight: 700; }
        QPushButton#removePhotoButton { background: transparent; color: #667085; border: 1px solid #D6DCE5; border-radius: 6px; font-weight: 700; }
        QPushButton#removePhotoButton:hover { background: #FEF2F2; color: #DC2626; border-color: #FCA5A5; }
        QLabel#previewArea { background: #FBFCFE; color: #98A2B3; border: 1px dashed #DCE3EC; border-radius: 9px; }
        QLineEdit#filenameLabel[readOnly="true"] { background: #FFFFFF; color: #667085; border-color: #E4E9F0; font-size: 12px; }
        QLabel#filenameLabel { color: #475467; font-size: 12px; }
    """
