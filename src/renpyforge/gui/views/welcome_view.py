from pathlib import Path
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog, QFrame
from PySide6.QtCore import Qt, Signal

class WelcomeView(QWidget):
    project_selected = Signal(Path)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)

        title = QLabel("Forge")
        title.setProperty("class", "title")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Make your game smaller.\nWithout breaking it.")
        subtitle.setProperty("class", "subtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        # Drop Zone
        self.drop_frame = QFrame()
        self.drop_frame.setProperty("class", "card")
        self.drop_frame.setFixedSize(400, 250)
        drop_layout = QVBoxLayout(self.drop_frame)
        drop_layout.setAlignment(Qt.AlignCenter)
        drop_layout.setSpacing(15)

        lbl_drop = QLabel("Drop your game folder here")
        lbl_drop.setAlignment(Qt.AlignCenter)
        lbl_drop.setStyleSheet("font-size: 16px; font-weight: bold;")
        drop_layout.addWidget(lbl_drop)
        
        lbl_or = QLabel("or")
        lbl_or.setAlignment(Qt.AlignCenter)
        lbl_or.setProperty("class", "subtitle")
        drop_layout.addWidget(lbl_or)
        
        btn_select = QPushButton("Select Game Folder")
        btn_select.setProperty("class", "primary")
        btn_select.setFixedWidth(200)
        btn_select.clicked.connect(self._select_folder)
        drop_layout.addWidget(btn_select, alignment=Qt.AlignCenter)

        layout.addWidget(self.drop_frame, alignment=Qt.AlignCenter)

        lbl_safe = QLabel("Your original files will never be modified.")
        lbl_safe.setProperty("class", "subtitle")
        lbl_safe.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_safe)

        layout.addStretch()

        lbl_footer = QLabel("Forge v1.0 • Created by Strashii")
        lbl_footer.setStyleSheet("font-size: 12px; color: #888888; margin-bottom: 10px;")
        lbl_footer.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_footer)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = Path(urls[0].toLocalFile())
            if path.is_dir():
                self.project_selected.emit(path)

    def _select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Project Folder")
        if folder:
            self.project_selected.emit(Path(folder))
