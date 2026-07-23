from pathlib import Path
import shutil
from PySide6.QtCore import QThread, Signal

from renpyforge.adapters import AdapterFactory
from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.project import Project
from renpyforge.engine.intents import OptimizationIntent
from renpyforge.engine.plan import OptimizationPlan

from renpyforge.models.staging import StagingConfig, StagingResult
from renpyforge.staging.manager import StagingManager

class DetectionWorker(QThread):
    finished_success = Signal(object, object) # Adapter, Project
    finished_error = Signal(str)

    def __init__(self, path: Path, parent=None):
        super().__init__(parent)
        self.path = path

    def run(self):
        try:
            adapter, project = AdapterFactory.get_adapter_for(self.path)
            if project:
                self.finished_success.emit(adapter, project)
            else:
                self.finished_error.emit("Could not detect any project structure.")
        except Exception as e:
            self.finished_error.emit(f"Detection failed: {str(e)}")


class AnalysisWorker(QThread):
    progress = Signal(str)
    finished_success = Signal(object) # AnalysisResult
    finished_error = Signal(str)

    def __init__(self, adapter, project: Project, parent=None):
        super().__init__(parent)
        self.adapter = adapter
        self.project = project

    def run(self):
        try:
            self.progress.emit(f"Analyzing {self.project.type.value} project...")
            result = self.adapter.analyze(self.project)
            self.finished_success.emit(result)
        except Exception as e:
            self.finished_error.emit(f"An error occurred during analysis: {str(e)}")

class PlanWorker(QThread):
    progress = Signal(str)
    finished_success = Signal(object, object, object) # OptimizationPlan, AnalysisResult, OptimizationEstimate
    finished_cancelled = Signal()
    finished_error = Signal(str)

    def __init__(self, adapter, project: Project, intent: OptimizationIntent, parent=None):
        super().__init__(parent)
        self.adapter = adapter
        self.project = project
        self.intent = intent
        self.profile = None

    def run(self):
        try:
            from renpyforge.engine.plan_builder import OptimizationPlanBuilder
            from renpyforge.optimization.estimator import OptimizationEstimator
            
            self.progress.emit(f"Analyzing {self.project.type.value} project...")
            analysis_result = self.adapter.analyze(self.project)
            if self.isInterruptionRequested():
                self.finished_cancelled.emit()
                return
            
            self.progress.emit("Building optimization plan...")
            plan = OptimizationPlanBuilder.build_plan(self.intent, analysis_result)
            if self.profile:
                plan.profile = self.profile
            if self.isInterruptionRequested():
                self.finished_cancelled.emit()
                return
            
            self.progress.emit("Estimating optimization impact (this might take a moment)...")
            estimator = OptimizationEstimator()
            estimate = estimator.estimate(plan, analysis_result)
            if self.isInterruptionRequested():
                self.finished_cancelled.emit()
                return
            
            self.finished_success.emit(plan, analysis_result, estimate)
        except Exception as e:
            self.finished_error.emit(f"Failed to generate plan: {str(e)}")

class StagingWorker(QThread):
    progress = Signal(str)
    finished_success = Signal(object)
    finished_cancelled = Signal(object)
    finished_error = Signal(str, object) # Error message and StagingResult (for integrity report)

    def __init__(self, config: StagingConfig, original_analysis: AnalysisResult, parent=None):
        super().__init__(parent)
        self.config = config
        self.original_analysis = original_analysis

    def request_cancel(self):
        self.requestInterruption()

    def run(self):
        try:
            self.progress.emit("Creating safe workspace...")
            manager = StagingManager()
            result = manager.create_staging(self.config, self.original_analysis)

            if self.isInterruptionRequested():
                manager.cleanup(self.config.workspace_path)
                self.finished_cancelled.emit(result)
                return
            
            if result.is_valid:
                self.finished_success.emit(result)
            else:
                self.finished_error.emit(result.error_message, result)
        except Exception as e:
            self.finished_error.emit(f"Staging failed: {str(e)}", None)

class OptimizationWorker(QThread):
    progress = Signal(object) # OptimizationProgress
    finished_success = Signal(object) # OptimizationResult
    finished_cancelled = Signal(object, bool) # OptimizationResult, workspace_cleaned
    finished_error = Signal(str)
    
    def __init__(self, plan, staging_result, parent=None):
        super().__init__(parent)
        self.plan = plan
        self.staging_result = staging_result

    def request_cancel(self):
        self.requestInterruption()
        
    def run(self):
        try:
            from renpyforge.optimization.engine import OptimizationCancelled, OptimizationEngine
            engine = OptimizationEngine()
            
            def on_progress(progress):
                self.progress.emit(progress)

            def should_cancel():
                return self.isInterruptionRequested()
                
            result = engine.optimize(self.plan, self.staging_result, on_progress, should_cancel)
            self.finished_success.emit(result)
        except OptimizationCancelled as e:
            workspace_cleaned = self._cleanup_workspace()
            self.finished_cancelled.emit(e.result, workspace_cleaned)
        except Exception as e:
            self.finished_error.emit(f"Optimization failed: {str(e)}")

    def _cleanup_workspace(self):
        workspace_path = self.staging_result.config.workspace_path
        try:
            if workspace_path.exists():
                shutil.rmtree(workspace_path)
            return True
        except Exception:
            return False
