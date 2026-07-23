from pathlib import Path
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QVBoxLayout, QWidget, QSystemTrayIcon, QDialog, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt, QEvent

from renpyforge.gui.views.welcome_view import WelcomeView
from renpyforge.gui.views.detection_view import DetectionView
from renpyforge.gui.views.intent_view import IntentView
from renpyforge.gui.views.configuration_view import ConfigurationView
from renpyforge.gui.views.analysis_view import AnalysisView
from renpyforge.gui.views.plan_view import PlanView
from renpyforge.gui.views.staging_view import StagingView
from renpyforge.gui.views.optimization_view import OptimizationView
from renpyforge.gui.views.result_view import ResultView

from renpyforge.gui.theme import GLOBAL_STYLE

from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.staging import StagingResult, StagingConfig
from renpyforge.engine.plan import OptimizationPlan
from renpyforge.application.services import DetectionWorker, PlanWorker, StagingWorker, OptimizationWorker
from PySide6.QtWidgets import QMessageBox

class MainWindow(QMainWindow):
    def __init__(self, initial_path: str = None):
        super().__init__()
        
        self.setWindowTitle("Forge")
        self.setMinimumSize(900, 650)
        self.setStyleSheet(GLOBAL_STYLE)
        self._active_operation = None
        self._cancel_requested = False
        self._close_after_cancel = False
        self._force_close = False
        self._last_optimization_progress = None
        self._staging_result = None
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # Menu Bar
        menu_bar = self.menuBar()
        help_menu = menu_bar.addMenu("Help")
        about_action = help_menu.addAction("About Forge")
        about_action.triggered.connect(self._show_about_dialog)

        self.stacked_widget = QStackedWidget()
        self.layout.addWidget(self.stacked_widget)
        
        self.welcome_view = WelcomeView()
        self.detection_view = DetectionView()
        self.intent_view = IntentView()
        self.config_view = ConfigurationView()
        self.analysis_view = AnalysisView()
        self.plan_view = PlanView()
        self.staging_view = StagingView()
        self.optimization_view = OptimizationView()
        self.result_view = ResultView()
        self.tray_icon = QSystemTrayIcon(self.windowIcon(), self)
        self.tray_icon.setToolTip("Forge")
        self.tray_icon.activated.connect(self._restore_from_tray)
        
        self.stacked_widget.addWidget(self.welcome_view)
        self.stacked_widget.addWidget(self.detection_view)
        self.stacked_widget.addWidget(self.intent_view)
        self.stacked_widget.addWidget(self.config_view)
        self.stacked_widget.addWidget(self.analysis_view)
        self.stacked_widget.addWidget(self.plan_view)
        self.stacked_widget.addWidget(self.staging_view)
        self.stacked_widget.addWidget(self.optimization_view)
        self.stacked_widget.addWidget(self.result_view)
        
        self._connect_signals()
        
        if initial_path:
            self._start_detection(Path(initial_path))
        else:
            self.stacked_widget.setCurrentWidget(self.welcome_view)
            
    def load_new_project_path(self, path_str: str):
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized | Qt.WindowActive)
        self.activateWindow()
        self.raise_()
        self._start_detection(Path(path_str))
            
    def _connect_signals(self):
        # View transitions
        self.welcome_view.project_selected.connect(self._start_detection)
        self.intent_view.intent_selected.connect(self._on_intent_selected)
        self.config_view.profile_selected.connect(self._start_analysis)
        self.plan_view.stage_requested.connect(self._start_staging)
        self.plan_view.cancel_requested.connect(self._cancel_to_welcome)
        self.result_view.done_requested.connect(self._on_done)
        
    def _start_detection(self, path: Path):
        self.stacked_widget.setCurrentWidget(self.detection_view)
        self.detection_view.set_status("Detecting project type...")
        self.detection_worker = DetectionWorker(path, parent=self)
        self.detection_worker.finished_success.connect(self._on_detection_success)
        self.detection_worker.finished_error.connect(self._on_detection_failed)
        self.detection_worker.start()
        
    def _on_detection_success(self, adapter, project):
        self._current_adapter = adapter
        self._current_project = project
        self.intent_view.set_project(project, adapter.get_capabilities())
        self.stacked_widget.setCurrentWidget(self.intent_view)
        
    def _on_detection_failed(self, error: str):
        self._show_error("Detection Failed", "Could not detect a valid game project at the specified path.", error)
        self.stacked_widget.setCurrentWidget(self.welcome_view)
        
    def _on_intent_selected(self, intent):
        self._current_intent = intent
        self.stacked_widget.setCurrentWidget(self.config_view)
        
    def _start_analysis(self, profile):
        self._current_intent.profile = profile # We simulate passing it, wait, intent is an Enum but we use dictionary for plan building.
        self._current_profile = profile
        
        self.stacked_widget.setCurrentWidget(self.analysis_view)
        self.analysis_view.start()
        self._set_active_operation("analysis")
        
        self.plan_worker = PlanWorker(self._current_adapter, self._current_project, self._current_intent, parent=self)
        # We need to inject the profile into the worker. PlanWorker uses OptimizationPlanBuilder.
        self.plan_worker.profile = self._current_profile # dynamic attribute
        
        self.plan_worker.progress.connect(self.analysis_view.set_status)
        self.plan_worker.finished_success.connect(self._on_plan_finished)
        self.plan_worker.finished_cancelled.connect(self._on_analysis_cancelled)
        self.plan_worker.finished_error.connect(self._on_analysis_failed)
        self.plan_worker.start()
        
    def _on_analysis_failed(self, error: str):
        self._clear_active_operation()
        self.analysis_view.finish()
        self._show_error("Analysis Failed", "An error occurred while analyzing the project.", error)
        self.stacked_widget.setCurrentWidget(self.welcome_view)

    def _on_analysis_cancelled(self):
        self.analysis_view.finish()
        self._finish_cancelled_operation()
        
    def _on_plan_finished(self, plan: OptimizationPlan, analysis_result: AnalysisResult, estimate):
        self._current_plan = plan
        self._current_plan.profile = self._current_profile # Ensure profile is set
        self._current_analysis = analysis_result
        self._current_estimate = estimate
        self._clear_active_operation()
        self.analysis_view.finish()
        self.plan_view.set_plan(plan, analysis_result, estimate)
        self.stacked_widget.setCurrentWidget(self.plan_view)
        
    def _cancel_to_welcome(self):
        self.stacked_widget.setCurrentWidget(self.welcome_view)
        
    def _start_staging(self):
        self.stacked_widget.setCurrentWidget(self.staging_view)
        self.staging_view.start()
        self._set_active_operation("staging")
        
        workspace_path = Path.home() / ".cache" / "renpyforge" / "staging" / f"{self._current_plan.project_name}-renpyforge"
        config = StagingConfig(
            source_path=self._current_project.root_path,
            workspace_path=workspace_path,
            backend="copy"
        )
        
        self.staging_worker = StagingWorker(config, self._current_analysis, parent=self)
        self.staging_worker.progress.connect(self.staging_view.set_status)
        self.staging_worker.finished_success.connect(self._on_staging_success)
        self.staging_worker.finished_cancelled.connect(self._on_staging_cancelled)
        self.staging_worker.finished_error.connect(self._on_staging_failed)
        self.staging_worker.start()
        
    def _on_staging_success(self, staging_result: StagingResult):
        self._clear_active_operation()
        self.staging_view.finish()
        self._start_optimization(staging_result)

    def _on_staging_cancelled(self, result):
        self.staging_view.finish()
        self._finish_cancelled_operation()
        
    def _on_staging_failed(self, error: str, result: StagingResult):
        self._clear_active_operation()
        self.staging_view.finish()
        details = error
        if result and result.error_message:
            details = result.error_message
        self._show_error("Workspace Creation Failed", "Could not create the safe workspace. Ensure you have enough disk space.", details)
        self.stacked_widget.setCurrentWidget(self.plan_view)
        
    def _start_optimization(self, staging_result: StagingResult):
        self._staging_result = staging_result
        self._last_optimization_progress = None
        self.stacked_widget.setCurrentWidget(self.optimization_view)
        self.optimization_view.start()
        self._set_active_operation("optimization")
        self.optimization_worker = OptimizationWorker(self._current_plan, staging_result, parent=self)
        self.optimization_worker.progress.connect(self._on_optimization_progress)
        self.optimization_worker.finished_success.connect(self._on_optimization_finished)
        self.optimization_worker.finished_cancelled.connect(self._on_optimization_cancelled)
        self.optimization_worker.finished_error.connect(self._on_optimization_failed)
        self.optimization_worker.start()
        
    def _on_optimization_failed(self, error: str):
        self._clear_active_operation()
        self.optimization_view.finish()
        self._show_error("Optimization Failed", "An error occurred during the optimization process.", error)
        self.stacked_widget.setCurrentWidget(self.plan_view)

    def _on_optimization_progress(self, progress):
        self._last_optimization_progress = progress
        self.optimization_view.update_progress(progress)
        
    def _show_error(self, title: str, text: str, technical_details: str = ""):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Critical)
        msg.setWindowTitle(title)
        msg.setText(text)
        if technical_details:
            msg.setDetailedText(technical_details)
        msg.exec()
        
    def _show_about_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("About Forge")
        dialog.setFixedSize(350, 200)
        
        layout = QVBoxLayout(dialog)
        layout.setAlignment(Qt.AlignCenter)
        
        lbl_title = QLabel("<b>Forge v1.0</b>")
        lbl_title.setStyleSheet("font-size: 18px;")
        lbl_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_title)
        
        lbl_desc = QLabel("Make your game smaller. Without breaking it.")
        lbl_desc.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_desc)
        
        layout.addSpacing(10)
        
        lbl_author = QLabel("Created by <b>Strashii</b>")
        lbl_author.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_author)
        
        lbl_meta = QLabel("Linux-first • KDE-friendly • Open Source<br>License: MIT")
        lbl_meta.setStyleSheet("color: #888888; font-size: 11px;")
        lbl_meta.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_meta)
        
        layout.addStretch()
        
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        
        dialog.exec()
        
    def _on_optimization_finished(self, result):
        self._clear_active_operation()
        self.optimization_view.finish()
        self._show_tray_message(
            "Forge optimization complete",
            f"Your project was optimized successfully.\n{self._format_size(result.bytes_saved)} saved · Integrity {result.integrity_status}",
            QSystemTrayIcon.Information
        )
        self.result_view.set_result(result, self._current_project.root_path)
        self.stacked_widget.setCurrentWidget(self.result_view)

    def _on_optimization_cancelled(self, result, workspace_cleaned: bool):
        should_close = self._close_after_cancel
        self._clear_active_operation()
        self.optimization_view.finish()
        self.result_view.set_cancelled_result(result, self._current_project.root_path, workspace_cleaned)
        self.stacked_widget.setCurrentWidget(self.result_view)
        self._show_tray_message(
            "Forge optimization cancelled",
            "Forge stopped safely and cleaned the incomplete workspace.",
            QSystemTrayIcon.Information
        )
        if should_close:
            self._force_close = True
            self.close()
        
    def _on_done(self):
        self.stacked_widget.setCurrentWidget(self.welcome_view)

    def closeEvent(self, event):
        if self._force_close or not self._active_operation:
            event.accept()
            return

        event.ignore()
        if self._confirm_cancel_active_operation():
            self._close_after_cancel = True
            self._request_active_cancel()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and self.isMinimized() and self._active_operation:
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.hide()
                self._show_tray_message(
                    "Forge is still working",
                    self._tray_progress_text(),
                    QSystemTrayIcon.Information
                )

    def _confirm_cancel_active_operation(self):
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Warning)
        dialog.setWindowTitle("Forge is still working")
        dialog.setText(self._operation_dialog_title())
        dialog.setInformativeText(self._operation_dialog_body())

        keep_working = dialog.addButton("Keep Working", QMessageBox.AcceptRole)
        cancel_operation = dialog.addButton("Cancel Operation", QMessageBox.DestructiveRole)
        dialog.setDefaultButton(keep_working)
        dialog.exec()
        return dialog.clickedButton() == cancel_operation

    def _operation_dialog_title(self):
        if self._active_operation == "optimization":
            return "Wait a second!"
        if self._active_operation == "staging":
            return "Forge is preparing your Safe Workspace."
        return "Forge is still understanding your project."

    def _operation_dialog_body(self):
        if self._active_operation == "optimization":
            return (
                "Forge is currently optimizing your project.\n\n"
                f"{self._optimization_progress_text()}\n\n"
                "Closing the application now may leave the optimized workspace incomplete.\n"
                "Your original project will remain untouched.\n\n"
                "Recommended: Let Forge finish or cancel the operation safely."
            )
        if self._active_operation == "staging":
            return (
                "Your original project is safe, but the workspace copy is not finished yet.\n\n"
                "Canceling will clean the incomplete workspace before Forge closes."
            )
        return "Closing now will cancel the analysis. No files have been modified."

    def _request_active_cancel(self):
        if self._cancel_requested:
            return
        self._cancel_requested = True

        if self._active_operation == "analysis" and hasattr(self, "plan_worker"):
            self.analysis_view.set_status("Cancelling analysis safely...")
            self.plan_worker.requestInterruption()
            return
        if self._active_operation == "staging" and hasattr(self, "staging_worker"):
            self.staging_view.set_status("Cancelling after the current staging step...")
            self.staging_worker.request_cancel()
            return
        if self._active_operation == "optimization" and hasattr(self, "optimization_worker"):
            self.optimization_view.set_cancelling()
            self.optimization_worker.request_cancel()

    def _finish_cancelled_operation(self):
        should_close = self._close_after_cancel
        self._clear_active_operation()
        if should_close:
            self._force_close = True
            self.close()
        else:
            self.stacked_widget.setCurrentWidget(self.welcome_view)

    def _set_active_operation(self, operation: str):
        self._active_operation = operation
        self._cancel_requested = False
        self._close_after_cancel = False

    def _clear_active_operation(self):
        self._active_operation = None
        self._cancel_requested = False
        self._close_after_cancel = False

    def _optimization_progress_text(self):
        progress = self._last_optimization_progress
        if not progress:
            return "Preparing optimization progress..."
        return (
            f"{progress.processed:,} / {progress.total:,} assets processed\n"
            f"{self._format_size(progress.bytes_saved)} saved so far"
        )

    def _tray_progress_text(self):
        if self._active_operation == "optimization":
            return f"Optimizing project...\n{self._optimization_progress_text()}"
        if self._active_operation == "staging":
            return "Preparing the safe workspace..."
        return "Understanding your project..."

    def _restore_from_tray(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.showNormal()
            self.activateWindow()
            self.raise_()

    def _show_tray_message(self, title: str, body: str, icon=QSystemTrayIcon.Information):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        if not self.tray_icon.isVisible():
            self.tray_icon.show()
        self.tray_icon.setToolTip(f"Forge\n{body}")
        self.tray_icon.showMessage(title, body, icon, 6000)

    def _format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
