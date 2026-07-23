from typing import List, Any
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QPushButton, QScrollArea
from PySide6.QtCore import Qt, Signal
from renpyforge.models.project import Project
from renpyforge.engine.intents import OptimizationIntent, IntentType
from renpyforge.engine.capabilities import ProjectCapability

class IntentCard(QFrame):
    clicked = Signal(OptimizationIntent)
    
    def __init__(self, title: str, description: str, intent: OptimizationIntent):
        super().__init__()
        self.intent = intent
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
        self.clicked.emit(self.intent)

class IntentView(QWidget):
    intent_selected = Signal(OptimizationIntent)
    
    def __init__(self):
        super().__init__()
        self._build_ui()
        
    def _build_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(60, 40, 60, 40)
        self.layout.setSpacing(20)
        
        self.lbl_project_info = QLabel()
        self.lbl_project_info.setProperty("class", "subtitle")
        self.lbl_project_info.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.lbl_project_info)
        
        title = QLabel("What would you like to do?")
        title.setProperty("class", "title")
        title.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(title)
        
        # Scroll area for intents in case there are many
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        self.intents_layout = QVBoxLayout(content)
        self.intents_layout.setSpacing(15)
        self.intents_layout.setAlignment(Qt.AlignTop)
        
        scroll.setWidget(content)
        self.layout.addWidget(scroll)
        
    def set_project(self, project: Project, capabilities: List[ProjectCapability]):
        self.lbl_project_info.setText(f"Project detected: {project.type.value} - {project.root_path.name}")
        
        # Clear existing
        while self.intents_layout.count():
            item = self.intents_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        # Generate cards
        for cap in capabilities:
            if cap == ProjectCapability.ANDROID_PREPARATION:
                card = IntentCard("📱 Prepare for Android", "Make your game smaller and ready for Android.", OptimizationIntent(type=IntentType.PREPARE_ANDROID))
            elif cap == ProjectCapability.IMAGE_OPTIMIZATION:
                card = IntentCard("📦 Reduce Project Size", "Reduce media size while preserving quality.", OptimizationIntent(type=IntentType.REDUCE_SIZE))
            elif cap == ProjectCapability.ANALYZE_PROJECT:
                card = IntentCard("🔍 Analyze Project", "See what is taking space without changing files.", OptimizationIntent(type=IntentType.ANALYZE_ONLY))
            else:
                card = IntentCard(cap.value.replace("_", " ").title(), "Perform this capability on your project.", OptimizationIntent(type=IntentType.CUSTOM))
                
            card.clicked.connect(self.intent_selected.emit)
            self.intents_layout.addWidget(card)
