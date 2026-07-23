from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer

class DetectionView(QWidget):
    def __init__(self):
        super().__init__()
        self._build_ui()
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        
        self.lbl_status = QLabel("Looking at your project...")
        self.lbl_status.setProperty("class", "title")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_status)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0) # Indeterminate
        self.progress.setFixedWidth(300)
        layout.addWidget(self.progress, alignment=Qt.AlignCenter)
        
        self.lbl_detail = QLabel("Detecting project type...")
        self.lbl_detail.setProperty("class", "subtitle")
        self.lbl_detail.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_detail)

    def set_status(self, text: str):
        self.lbl_detail.setText(text)
        
    def show_error(self, error: str):
        self.lbl_status.setText("Detection Failed")
        self.lbl_status.setProperty("class", "danger")
        self.lbl_detail.setText(error)
        self.progress.hide()
