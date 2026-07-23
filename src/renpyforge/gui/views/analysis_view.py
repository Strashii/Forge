from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer

class AnalysisView(QWidget):
    def __init__(self):
        super().__init__()
        self._message_index = 0
        self._is_running = False
        self._messages = [
            "🔗 Checking which files are referenced by Ren'Py...",
            "🖼️ Finding image assets...",
            "🛡️ Identifying assets that need protection...",
            "📦 Measuring project size...",
        ]
        self._message_timer = QTimer(self)
        self._message_timer.setInterval(4000)
        self._message_timer.timeout.connect(self._rotate_message)
        self._build_ui()
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        
        self.lbl_status = QLabel("Analyzing your game...")
        self.lbl_status.setProperty("class", "title")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_status)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0) # Indeterminate initially
        self.progress.setFixedWidth(300)
        layout.addWidget(self.progress, alignment=Qt.AlignCenter)
        
        self.lbl_detail = QLabel("Finding assets...")
        self.lbl_detail.setProperty("class", "subtitle")
        self.lbl_detail.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_detail)

        self.lbl_safety = QLabel("🛡️ Your original project is safe.")
        self.lbl_safety.setProperty("class", "subtitle")
        self.lbl_safety.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_safety)

    def start(self):
        self._is_running = True
        self._message_index = 0
        self.lbl_status.setText("Understanding Your Project")
        self.lbl_status.setProperty("class", "title")
        self.lbl_detail.setText(self._messages[0])
        self.lbl_safety.setText("🛡️ Your original project is safe.")
        self.progress.show()
        if not self._message_timer.isActive():
            self._message_timer.start()

    def finish(self):
        self._is_running = False
        self._message_timer.stop()
        
    def set_status(self, text: str):
        self.lbl_detail.setText(text)
        
    def show_error(self, error: str):
        self.finish()
        self.lbl_status.setText("Analysis Failed")
        self.lbl_status.setProperty("class", "danger")
        self.lbl_detail.setText(error)
        self.progress.hide()

    def hideEvent(self, event):
        self.finish()
        super().hideEvent(event)

    def _rotate_message(self):
        if not self._is_running:
            self._message_timer.stop()
            return
        self._message_index = (self._message_index + 1) % len(self._messages)
        self.lbl_detail.setText(self._messages[self._message_index])
