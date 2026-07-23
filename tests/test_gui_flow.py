import pytest
from pathlib import Path
from PySide6.QtCore import Qt

from renpyforge.gui.main_window import MainWindow
from renpyforge.engine.intents import OptimizationIntent
from renpyforge.models.analysis import AnalysisResult
from renpyforge.engine.plan import OptimizationPlan
from renpyforge.models.staging import StagingResult, StagingConfig, IntegrityReport
from renpyforge.optimization.models import OptimizationResult

# For GUI testing without a display
pytestmark = pytest.mark.skip("Requires X11 / display server. Run manually via pytest or xvfb.")

def test_gui_state_machine(qtbot, monkeypatch, tmp_path):
    # Mock all the workers to just emit success immediately
    import renpyforge.gui.main_window as mw
    
    class MockDetectionWorker:
        def __init__(self, path, parent=None):
            self.path = path
        def start(self):
            class DummyAdapter:
                def get_capabilities(self):
                    from renpyforge.models.project import ProjectCapability
                    return [ProjectCapability("ANDROID_OPTIMIZATION", "Test", True)]
            class DummyProject:
                pass
            mw.MainWindow._on_detection_success(mw_instance, DummyAdapter(), DummyProject())

    class MockPlanWorker:
        def __init__(self, adapter, project, intent, parent=None):
            self.profile = None
        def start(self):
            plan = OptimizationPlan(project_name="Test", intent=OptimizationIntent.ANDROID_DISTRIBUTION.value, profile={})
            analysis = AnalysisResult(project_path=Path("/tmp"), type="renpy", assets=[], references=[])
            
            from renpyforge.optimization.models import OptimizationEstimate, WorthwhileScore
            estimate = OptimizationEstimate(
                current_size_bytes=1000,
                estimated_final_size_min=500,
                estimated_final_size_max=600,
                estimated_savings_min=400,
                estimated_savings_max=500,
                estimated_time_sec_min=1.0,
                estimated_time_sec_max=2.0,
                total_assets=10,
                assets_worth_optimizing=5,
                assets_skipped=5,
                worthwhile_score=WorthwhileScore.HIGH
            )
            mw_instance._on_plan_finished(plan, analysis, estimate)
            
    class MockStagingWorker:
        def __init__(self, config, analysis, parent=None):
            self.config = config
        def start(self):
            result = StagingResult(
                config=self.config,
                is_valid=True,
                project_path=Path("/tmp/staged"),
                integrity_report=IntegrityReport(True, True, True)
            )
            mw_instance._on_staging_success(result)
            
    class MockOptimizationWorker:
        def __init__(self, plan, staging, parent=None):
            pass
        def start(self):
            result = OptimizationResult(
                project_name="Test",
                intent=OptimizationIntent.ANDROID_DISTRIBUTION.value,
                profile={},
                original_size_bytes=1000,
                final_size_bytes=500,
                bytes_saved=500,
                percentage_saved=50.0,
                files_processed=10,
                files_optimized=5,
                files_failed=0,
                files_requiring_review=0,
                duration_seconds=1.0,
                integrity_status="PASS"
            )
            mw_instance._on_optimization_finished(result)

    monkeypatch.setattr(mw, "DetectionWorker", MockDetectionWorker)
    monkeypatch.setattr(mw, "PlanWorker", MockPlanWorker)
    monkeypatch.setattr(mw, "StagingWorker", MockStagingWorker)
    monkeypatch.setattr(mw, "OptimizationWorker", MockOptimizationWorker)

    mw_instance = MainWindow()
    qtbot.addWidget(mw_instance)
    
    # 1. Start at Welcome
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.welcome_view
    
    # 2. Select Project
    mw_instance._start_detection(Path("/tmp"))
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.intent_view
    
    # 3. Select Intent
    mw_instance._on_intent_selected(OptimizationIntent.ANDROID_DISTRIBUTION)
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.config_view
    
    # 4. Select Profile
    mw_instance._start_analysis({"preset": "balanced"})
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.plan_view
    
    # 5. Create Workspace
    mw_instance._start_staging()
    # It will automatically flow to Optimization and then Result because our mocks don't wait
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.result_view
    
    # 6. Done
    mw_instance._on_done()
    assert mw_instance.stacked_widget.currentWidget() == mw_instance.welcome_view
