from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer

class OptimizationView(QWidget):
    def __init__(self):
        super().__init__()
        self._message_index = 0
        self._is_running = False
        self._messages = [
            "🔍 Checking project references...",
            "🛡️ Your original project is untouched.",
            "🖼️ Optimizing compatible image assets...",
            "🎵 Optimizing audio assets...",
            "🖼️ Preserving assets that require their original format...",
            "🧠 Forge found a safer optimization strategy...",
            "✨ Almost there — validating the optimized project...",
        ]
        self._message_timer = QTimer(self)
        self._message_timer.setInterval(4000)
        self._message_timer.timeout.connect(self._rotate_message)
        self._build_ui()
        
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(14)
        
        self.lbl_title = QLabel("Optimizing your game")
        self.lbl_title.setProperty("class", "title")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_title)

        self.lbl_activity = QLabel(self._messages[0])
        self.lbl_activity.setProperty("class", "subtitle")
        self.lbl_activity.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_activity)
        
        self.lbl_progress = QLabel("0 / 0 assets")
        self.lbl_progress.setProperty("class", "subtitle")
        self.lbl_progress.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_progress)
        
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setFixedWidth(400)
        layout.addWidget(self.progress, alignment=Qt.AlignCenter)

        self.lbl_current_file_title = QLabel("Current task")
        self.lbl_current_file_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #CAD3F5; margin-top: 8px;")
        self.lbl_current_file_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_current_file_title)

        self.lbl_current_file = QLabel("Waiting for first asset...")
        self.lbl_current_file.setProperty("class", "subtitle")
        self.lbl_current_file.setAlignment(Qt.AlignCenter)
        self.lbl_current_file.setWordWrap(True)
        self.lbl_current_file.setFixedWidth(520)
        layout.addWidget(self.lbl_current_file, alignment=Qt.AlignCenter)
        
        self.lbl_savings = QLabel("Saved so far\n0 B")
        self.lbl_savings.setStyleSheet("font-size: 18px; font-weight: bold; color: #A6E3A1; margin-top: 10px;")
        self.lbl_savings.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_savings)

        self.lbl_breakdown = QLabel(self._format_breakdown())
        self.lbl_breakdown.setProperty("class", "subtitle")
        self.lbl_breakdown.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_breakdown)

        self.lbl_safety = QLabel("🛡️ Your original project remains untouched.")
        self.lbl_safety.setProperty("class", "subtitle")
        self.lbl_safety.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_safety)

    def start(self):
        self._is_running = True
        self._message_index = 0
        self.lbl_title.setText("Optimizing your game")
        self.lbl_title.setProperty("class", "title")
        self.lbl_activity.setText(self._messages[0])
        self.lbl_progress.setText("0 / 0 assets")
        self.progress.setValue(0)
        self.lbl_current_file.setText("Waiting for first asset...")
        self.lbl_savings.setText("Saved so far\n0 B")
        self.lbl_savings.setStyleSheet("font-size: 18px; font-weight: bold; color: #A6E3A1; margin-top: 10px;")
        self.lbl_breakdown.setText(self._format_breakdown())
        self.lbl_safety.setText("🛡️ Your original project remains untouched.")
        if not self._message_timer.isActive():
            self._message_timer.start()

    def finish(self):
        self._is_running = False
        self._message_timer.stop()
        
    def update_progress(self, progress):
        if not self._is_running:
            self.start()
        self.lbl_progress.setText(f"{progress.processed:,} / {progress.total:,} assets")
        self.progress.setValue(int(progress.percentage_complete))
        self.lbl_current_file.setText(progress.current_file or "Preparing next asset...")
        self.lbl_savings.setText(f"Saved so far\n{self._format_size(progress.bytes_saved)}")
        self.lbl_breakdown.setText(self._format_breakdown(progress))
        
    def show_error(self, error: str):
        self.finish()
        self.lbl_title.setText("Optimization Failed")
        self.lbl_title.setProperty("class", "danger")
        self.lbl_savings.setText(error)
        self.lbl_savings.setStyleSheet("color: #ED8796;")

    def set_cancelling(self):
        self._is_running = False
        self._message_timer.stop()
        self.lbl_activity.setText("Stopping after the current asset...")
        self.lbl_safety.setText("🛡️ Forge is cancelling safely. Your original project remains untouched.")

    def hideEvent(self, event):
        self.finish()
        super().hideEvent(event)

    def _rotate_message(self):
        if not self._is_running:
            self._message_timer.stop()
            return
        self._message_index = (self._message_index + 1) % len(self._messages)
        self.lbl_activity.setText(self._messages[self._message_index])

    def _format_breakdown(self, progress=None) -> str:
        optimized = progress.optimized if progress else 0
        preserved = progress.preserved if progress else 0
        already_processed = progress.already_processed if progress else 0
        no_meaningful_savings = progress.no_meaningful_savings if progress else 0
        skipped_larger = progress.skipped_larger if progress else 0
        requires_review = progress.requires_review if progress else 0
        failed = progress.failed if progress else 0

        return (
            f"🔄 {optimized:,} optimized\n"
            f"🛡️ {preserved:,} preserved\n"
            f"⏭️ {already_processed:,} already processed\n"
            f"📉 {no_meaningful_savings + skipped_larger:,} no meaningful savings\n"
            f"⚠️ {requires_review:,} requiring review\n"
            f"❌ {failed:,} failed"
        )

    def _format_size(self, bytes_value: int) -> str:
        units = ["B", "KB", "MB", "GB", "TB"]
        value = float(bytes_value)
        for unit in units:
            if value < 1024 or unit == units[-1]:
                if unit == "B":
                    return f"{int(value)} {unit}"
                return f"{value:.2f} {unit}"
            value /= 1024
