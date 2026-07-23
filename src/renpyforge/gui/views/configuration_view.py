from typing import Dict, Any
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame, QPushButton, QScrollArea
from PySide6.QtCore import Qt, Signal

class ConfigCard(QFrame):
    clicked = Signal(dict)
    
    def __init__(self, title: str, description: str, profile_data: Dict[str, Any]):
        super().__init__()
        self.profile_data = profile_data
        self.setProperty("class", "intent_card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(120)
        
        layout = QVBoxLayout(self)
        
        lbl_title = QLabel(title)
        lbl_title.setProperty("class", "card_title")
        layout.addWidget(lbl_title)
        
        lbl_desc = QLabel(description)
        lbl_desc.setProperty("class", "card_desc")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)
        
        layout.addStretch()
        
    def mousePressEvent(self, event):
        self.clicked.emit(self.profile_data)

class ConfigurationView(QWidget):
    profile_selected = Signal(dict)
    
    def __init__(self):
        super().__init__()
        self._build_ui()
        
    def _build_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(60, 40, 60, 40)
        self.layout.setSpacing(20)
        
        title = QLabel("How aggressive should Forge be?")
        title.setProperty("class", "title")
        title.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(title)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        self.cards_layout = QVBoxLayout(content)
        self.cards_layout.setSpacing(15)
        self.cards_layout.setAlignment(Qt.AlignTop)
        
        # Profile options
        c1 = ConfigCard(
            "Preserve", 
            "Keep quality as the priority.\nForge will only optimize files where the expected savings are meaningful.",
            {"preset": "preserve", "image_format": "original", "image_quality": 95}
        )
        c2 = ConfigCard(
            "Balanced", 
            "A balanced reduction in size and quality.\nRecommended for most projects.",
            {"preset": "balanced", "image_format": "webp", "image_quality": 85}
        )
        c3 = ConfigCard(
            "Maximum Reduction", 
            "Prioritize the smallest possible size.\nSome quality loss may occur.",
            {"preset": "maximum", "image_format": "webp", "image_quality": 70}
        )
        
        c1.clicked.connect(self.profile_selected.emit)
        c2.clicked.connect(self.profile_selected.emit)
        c3.clicked.connect(self.profile_selected.emit)
        
        self.cards_layout.addWidget(c1)
        self.cards_layout.addWidget(c2)
        self.cards_layout.addWidget(c3)
        
        scroll.setWidget(content)
        self.layout.addWidget(scroll)
