from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QScrollArea, QGridLayout
from PySide6.QtCore import Qt, Signal
from renpyforge.engine.plan import OptimizationPlan
from renpyforge.models.analysis import AnalysisResult
from renpyforge.optimization.models import OptimizationEstimate

class PlanView(QWidget):
    stage_requested = Signal()
    cancel_requested = Signal()
    
    def __init__(self):
        super().__init__()
        self.plan = None
        self._build_ui()
        
    def _build_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(60, 40, 60, 40)
        self.layout.setSpacing(20)
        
        self.lbl_title = QLabel("Your Optimization Plan")
        self.lbl_title.setProperty("class", "title")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.lbl_title)
        
        # Stats summary
        self.stats_frame = QFrame()
        self.stats_frame.setProperty("class", "card")
        stats_layout = QGridLayout(self.stats_frame)
        
        self.lbl_size = QLabel()
        self.lbl_size.setProperty("class", "card_title")
        stats_layout.addWidget(self.lbl_size, 0, 0)
        
        self.lbl_est_final = QLabel()
        self.lbl_est_final.setProperty("class", "card_title")
        stats_layout.addWidget(self.lbl_est_final, 1, 0)
        
        self.lbl_est_savings = QLabel()
        self.lbl_est_savings.setProperty("class", "card_title")
        self.lbl_est_savings.setStyleSheet("color: #A6E3A1;") # Green
        stats_layout.addWidget(self.lbl_est_savings, 2, 0)
        
        self.layout.addWidget(self.stats_frame)
        
        # Details
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")
        
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        self.details_layout = QVBoxLayout(content)
        self.details_layout.setSpacing(15)
        self.details_layout.setAlignment(Qt.AlignTop)
        scroll.setWidget(content)
        self.layout.addWidget(scroll)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(20)
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setFixedSize(150, 45)
        self.btn_cancel.clicked.connect(self.cancel_requested.emit)
        btn_layout.addWidget(self.btn_cancel)
        
        self.btn_stage = QPushButton("Create Safe Workspace")
        self.btn_stage.setProperty("class", "primary")
        self.btn_stage.setFixedSize(250, 45)
        self.btn_stage.clicked.connect(self.stage_requested.emit)
        btn_layout.addWidget(self.btn_stage)
        
        btn_layout.addStretch()
        self.layout.addLayout(btn_layout)
        
    def _format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
        
    def _add_category_card(self, title, desc, style_class=""):
        card = QFrame()
        card.setProperty("class", "card")
        card_layout = QVBoxLayout(card)
        
        lbl_title = QLabel(title)
        lbl_title.setProperty("class", "card_title")
        if style_class:
            lbl_title.setProperty("class", f"card_title {style_class}")
            
        lbl_desc = QLabel(desc)
        lbl_desc.setProperty("class", "card_desc")
        
        card_layout.addWidget(lbl_title)
        card_layout.addWidget(lbl_desc)
        self.details_layout.addWidget(card)

    def set_plan(self, plan: OptimizationPlan, analysis: AnalysisResult, estimate: OptimizationEstimate):
        self.plan = plan
        
        # Clear details
        while self.details_layout.count():
            item = self.details_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        self.lbl_size.setText(f"Project size: {self._format_size(estimate.current_size_bytes)}")
        self.lbl_est_final.setText(f"Estimated final size: ~{self._format_size(estimate.estimated_final_size_min)} – {self._format_size(estimate.estimated_final_size_max)}")
        self.lbl_est_savings.setText(f"Estimated savings: ~{self._format_size(estimate.estimated_savings_min)} – {self._format_size(estimate.estimated_savings_max)}")
        
        # Images to optimize
        if estimate.image_savings_min > 0 or estimate.image_savings_max > 0:
            self._add_category_card(
                "🖼 Images", 
                f"Estimated savings: ~{self._format_size(estimate.image_savings_min)} - {self._format_size(estimate.image_savings_max)}",
                "success"
            )
            
        # Audio to optimize
        if estimate.audio_savings_min > 0 or estimate.audio_savings_max > 0:
            self._add_category_card(
                "🎵 Audio", 
                f"Estimated savings: ~{self._format_size(estimate.audio_savings_min)} - {self._format_size(estimate.audio_savings_max)}",
                "success"
            )
            
        # Already optimized (We estimate this via assets_skipped)
        if estimate.assets_skipped > 0:
            self._add_category_card(
                "↻ Protected & Skipped", 
                f"{estimate.assets_skipped} files\nForge will leave these untouched (already optimized or savings too small).",
                "info"
            )
            
        # Needs review (Placeholder)
        # self._add_category_card("⚠ Requires review", "17 files\nDynamic references detected.", "warning")
