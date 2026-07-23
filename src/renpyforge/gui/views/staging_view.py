from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer

class StagingView(QWidget):
    def __init__(self):
        super().__init__()
        self._message_index = 0
        self._is_running = False
        self._messages = [
            "Copying files into the isolated workspace...",
            "Checking staging integrity...",
            "Preparing files for optimization...",
            "Keeping the source project untouched...",
        ]
        self._message_timer = QTimer(self)
        self._message_timer.setInterval(4000)
        self._message_timer.timeout.connect(self._rotate_message)
        self._build_ui()
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        
        self.lbl_title = QLabel("Creating Safe Workspace")
        self.lbl_title.setProperty("class", "title")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_title)
        
        self.lbl_subtitle = QLabel("🔒 Forge is working on an isolated copy.")
        self.lbl_subtitle.setProperty("class", "subtitle")
        self.lbl_subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_subtitle)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 0) # Indeterminate
        self.progress.setFixedWidth(400)
        layout.addWidget(self.progress, alignment=Qt.AlignCenter)
        
        self.lbl_status = QLabel("Copying files...")
        self.lbl_status.setProperty("class", "subtitle")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_status)

    def start(self):
        self._is_running = True
        self._message_index = 0
        self.lbl_title.setText("Creating Safe Workspace")
        self.lbl_title.setProperty("class", "title")
        self.lbl_subtitle.setText("🔒 Forge is working on an isolated copy.")
        self.lbl_status.setText(self._messages[0])
        self.progress.show()
        if not self._message_timer.isActive():
            self._message_timer.start()

    def finish(self):
        self._is_running = False
        self._message_timer.stop()
        
    def set_status(self, text: str):
        self.lbl_status.setText(text)
        
    def show_error(self, error: str):
        self.finish()
        self.lbl_title.setText("Failed to Create Workspace")
        self.lbl_title.setProperty("class", "danger")
        self.lbl_subtitle.setText(error)
        self.progress.hide()

    def hideEvent(self, event):
        self.finish()
        super().hideEvent(event)

    def _rotate_message(self):
        if not self._is_running:
            self._message_timer.stop()
            return
        self._message_index = (self._message_index + 1) % len(self._messages)
        self.lbl_status.setText(self._messages[self._message_index])
