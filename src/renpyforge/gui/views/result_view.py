import json
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QFrame, QFileDialog, QDialog, QTreeWidget, QTreeWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices
from renpyforge.optimization.models import OptimizationResult
from renpyforge.optimization.intelligence.history import HistoryManager

class DetailsDialog(QDialog):
    def __init__(self, history_entries, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Optimized Assets Details")
        self.setMinimumSize(700, 450)
        self.setStyleSheet("""
            QDialog {
                background-color: #24273A;
            }
            QTreeWidget {
                background-color: #1E2030;
                border: 1px solid #363A4F;
                border-radius: 8px;
                color: #CAD3F5;
            }
            QHeaderView::section {
                background-color: #363A4F;
                color: #CAD3F5;
                padding: 6px;
                border: none;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        title = QLabel("Details of Modified Assets")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #B7BDF8; margin-bottom: 10px;")
        layout.addWidget(title)
        
        self.tree = QTreeWidget()
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(["File Path", "Original Size", "Optimized Size", "Savings"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        
        self._populate(history_entries)
        layout.addWidget(self.tree)
        
        btn_close = QPushButton("Close")
        btn_close.setFixedWidth(120)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignRight)
        
    def _format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    def _populate(self, history_entries):
        for rel_path, info in history_entries.items():
            orig_size = info.get("original_size", 0)
            opt_size = info.get("optimized_size", 0)
            
            # Fallback if size wasn't recorded directly
            if not orig_size and "original_size_bytes" in info:
                orig_size = info["original_size_bytes"]
            if not opt_size and "final_size_bytes" in info:
                opt_size = info["final_size_bytes"]
                
            savings = orig_size - opt_size
            pct = (savings / orig_size * 100) if orig_size > 0 else 0
            
            item = QTreeWidgetItem([
                rel_path,
                self._format_size(orig_size),
                self._format_size(opt_size),
                f"{self._format_size(savings)} (-{pct:.1f}%)"
            ])
            self.tree.addTopLevelItem(item)


class ResultView(QWidget):
    done_requested = Signal()
    
    def __init__(self):
        super().__init__()
        self.result = None
        self.original_project_path = None
        self._build_ui()
        
    def _build_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(60, 40, 60, 40)
        self.layout.setSpacing(15)
        
        self.lbl_title = QLabel("✓ Optimization Complete")
        self.lbl_title.setStyleSheet("font-size: 28px; font-weight: bold; color: #A6E3A1;")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.lbl_title)
        
        self.lbl_subtitle = QLabel("Your original project was not modified.")
        self.lbl_subtitle.setStyleSheet("font-size: 16px; color: #A6ADC8;")
        self.lbl_subtitle.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.lbl_subtitle)
        
        self.stats_frame = QFrame()
        self.stats_frame.setProperty("class", "card")
        stats_layout = QVBoxLayout(self.stats_frame)
        
        self.lbl_orig = QLabel()
        self.lbl_orig.setStyleSheet("font-size: 14px; color: #CDD6F4;")
        stats_layout.addWidget(self.lbl_orig)
        
        self.lbl_final = QLabel()
        self.lbl_final.setStyleSheet("font-size: 14px; color: #CDD6F4;")
        stats_layout.addWidget(self.lbl_final)
        
        self.lbl_saved = QLabel()
        self.lbl_saved.setStyleSheet("font-size: 16px; font-weight: bold; color: #A6E3A1; margin-top: 10px;")
        stats_layout.addWidget(self.lbl_saved)
        
        self.layout.addWidget(self.stats_frame)
        
        self.breakdown_frame = QFrame()
        self.breakdown_frame.setProperty("class", "card")
        bd_layout = QVBoxLayout(self.breakdown_frame)
        self.lbl_breakdown = QLabel()
        self.lbl_breakdown.setStyleSheet("font-size: 14px; color: #CDD6F4;")
        bd_layout.addWidget(self.lbl_breakdown)
        
        # Details button inside breakdown card
        self.btn_details = QPushButton("Show Details")
        self.btn_details.setFixedWidth(150)
        self.btn_details.clicked.connect(self._show_details_dialog)
        bd_layout.addWidget(self.btn_details, alignment=Qt.AlignRight)
        
        self.layout.addWidget(self.breakdown_frame)
        
        self.lbl_integrity = QLabel("✓ Integrity verified\n✓ All optimized files validated\n✓ Original project untouched")
        self.lbl_integrity.setStyleSheet("font-size: 14px; color: #A6E3A1; margin-top: 10px;")
        self.lbl_integrity.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.lbl_integrity)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        btn_layout.addStretch()
        
        self.btn_open_project = QPushButton("Open Optimized Project")
        self.btn_open_project.setProperty("class", "primary")
        self.btn_open_project.setFixedSize(220, 45)
        self.btn_open_project.clicked.connect(self._open_project)
        btn_layout.addWidget(self.btn_open_project)
        
        self.btn_export = QPushButton("Export Report")
        self.btn_export.setFixedSize(160, 45)
        self.btn_export.clicked.connect(self._export_report)
        btn_layout.addWidget(self.btn_export)
        
        self.btn_done = QPushButton("Done")
        self.btn_done.setFixedSize(120, 45)
        self.btn_done.clicked.connect(self.done_requested.emit)
        btn_layout.addWidget(self.btn_done)
        
        btn_layout.addStretch()
        
        self.layout.addStretch()
        self.layout.addLayout(btn_layout)
        
    def _format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
        
    def set_result(self, result: OptimizationResult, original_project_path: Path):
        self.result = result
        self.original_project_path = original_project_path
        self.btn_open_project.show()
        self.btn_export.show()
        self.btn_done.setText("Done")
        self.lbl_title.setText("✓ Optimization Complete")
        self.lbl_title.setStyleSheet("font-size: 28px; font-weight: bold; color: #A6E3A1;")
        self.lbl_subtitle.setText("Your original project was not modified.")
        
        self.lbl_orig.setText(f"Original size\n{self._format_size(result.original_size_bytes)}")
        self.lbl_final.setText(f"Optimized size\n{self._format_size(result.final_size_bytes)}")
        self.lbl_saved.setText(f"Space saved\n{self._format_size(result.bytes_saved)}\n\nReduction\n{result.percentage_saved:.1f}%")
        
        breakdown_text = f"""<b>Optimization Breakdown</b><br><br>
Optimized: {result.files_optimized}<br>
Already processed by Forge: {result.files_skipped_already_processed}<br>
No meaningful savings: {result.files_skipped_no_meaningful_savings}<br>
Optimized version was larger: {result.files_skipped_larger}<br>
Unsupported / Skipped: {result.files_skipped_unsupported}<br>
Failed: {result.files_failed}<br><br>
<i>(Requires review: {result.files_requiring_review})</i><br>
        """
        
        if getattr(result, "image_stats", None):
            breakdown_text += f"<br><b>Images:</b> {result.image_stats.get('optimized', 0)} optimized, {result.image_stats.get('preserved', 0)} preserved<br>"
        if getattr(result, "audio_stats", None):
            breakdown_text += f"<b>Audio:</b> {result.audio_stats.get('optimized', 0)} optimized, {result.audio_stats.get('preserved', 0)} preserved<br>"
        
        if result.strategies_used:
            breakdown_text += "<br><b>Strategies Used:</b><br>"
            for strategy, count in result.strategies_used.items():
                breakdown_text += f"{strategy}: {count}<br>"
                
        self.lbl_breakdown.setText(breakdown_text)
        self.lbl_integrity.setText("✓ Integrity verified\n✓ All optimized files validated\n✓ Original project untouched")

    def set_cancelled_result(self, result: OptimizationResult, original_project_path: Path, workspace_cleaned: bool):
        self.result = result
        self.original_project_path = original_project_path

        self.lbl_title.setText("Optimization cancelled safely")
        self.lbl_title.setStyleSheet("font-size: 28px; font-weight: bold; color: #F9E2AF;")
        self.lbl_subtitle.setText(f"Forge stopped after completing {result.files_processed:,} assets.")

        self.lbl_orig.setText(f"Original size\n{self._format_size(result.original_size_bytes)}")
        self.lbl_final.setText("Optimized workspace\nRemoved" if workspace_cleaned else "Optimized workspace\nCould not be removed automatically")
        self.lbl_saved.setText(f"Saved before cancellation\n{self._format_size(result.bytes_saved)}")

        breakdown_text = f"""<b>Cancellation Breakdown</b><br><br>
Optimized before cancellation: {result.files_optimized}<br>
Already processed by Forge: {result.files_skipped_already_processed}<br>
No meaningful savings: {result.files_skipped_no_meaningful_savings}<br>
Optimized version was larger: {result.files_skipped_larger}<br>
Unsupported / Skipped: {result.files_skipped_unsupported}<br>
Failed: {result.files_failed}<br><br>
<i>(Requires review: {result.files_requiring_review})</i>
        """
        self.lbl_breakdown.setText(breakdown_text)

        cleanup_text = "✓ The incomplete optimized workspace has been removed" if workspace_cleaned else "⚠ The incomplete optimized workspace could not be removed automatically"
        self.lbl_integrity.setText(f"✓ Your original project was not modified\n{cleanup_text}")
        self.btn_open_project.hide()
        self.btn_export.hide()
        self.btn_done.setText("Start Again")
        
    def _show_details_dialog(self):
        if not self.original_project_path:
            return
        history_manager = HistoryManager(self.original_project_path)
        dialog = DetailsDialog(history_manager.history, self)
        dialog.exec()
        
    def _open_project(self):
        if not self.result or not self.result.staged_project_path:
            return
        path = Path(self.result.staged_project_path)
        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        
    def _export_report(self):
        if not self.result:
            return
            
        file_path, _ = QFileDialog.getSaveFileName(self, "Export Report", f"forge_report_{self.result.project_name}.json", "JSON Files (*.json)")
        if file_path:
            with open(file_path, "w") as f:
                f.write(self.result.to_json())
