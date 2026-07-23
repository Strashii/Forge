import pytest
from pathlib import Path
from PIL import Image

from renpyforge.models.asset import Asset, AssetCategory
from renpyforge.optimization.executors.image import ImageOptimizer
from renpyforge.optimization.validators.image import ImageValidator
from renpyforge.optimization.models import OptimizationOperationResult, OperationStatus, WorthwhileScore
from renpyforge.engine.plan import OptimizationPlan
from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.project import Project, ProjectType
from renpyforge.models.staging import StagingConfig, StagingResult
from renpyforge.optimization.engine import OptimizationCancelled, OptimizationEngine
from renpyforge.optimization.estimator import OptimizationEstimator

def test_image_optimizer_png_to_webp(tmp_path):
    img_path = tmp_path / "test.png"
    img = Image.new('RGB', (100, 100), color = 'red')
    img.save(img_path)
    
    asset = Asset(
        path=img_path,
        relative_path="test.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=img_path.stat().st_size
    )
    
    optimizer = ImageOptimizer()
    profile = {"image_format": "webp", "image_quality": 10}
    
    result = optimizer.execute(asset, profile)
    
    # It might skip if it increases file size, but usually 100x100 solid color 
    # compresses well. If it skipped, that's also valid logic, but let's just check status.
    assert result.status in (OperationStatus.SUCCESS, OperationStatus.SKIPPED)

def test_image_optimizer_alpha_handling(tmp_path):
    img_path = tmp_path / "alpha.png"
    img = Image.new('RGBA', (100, 100), color = (255, 0, 0, 128))
    img.save(img_path)
    
    asset = Asset(
        path=img_path,
        relative_path="alpha.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=img_path.stat().st_size
    )
    
    optimizer = ImageOptimizer()
    profile = {"image_format": "jpg", "image_quality": 80}
    
    result = optimizer.execute(asset, profile)
    
    assert result.status in (OperationStatus.SUCCESS, OperationStatus.SKIPPED)
    assert result.asset_path.suffix == ".png" # Should fallback to PNG due to alpha

def test_image_validator(tmp_path):
    img_path = tmp_path / "valid.png"
    img = Image.new('RGB', (10, 10))
    img.save(img_path)
    
    asset = Asset(path=img_path, relative_path="valid.png", category=AssetCategory.IMAGE, format="png", size_bytes=100)
    
    validator = ImageValidator()
    assert validator.validate(asset, img_path) == True
    
    bad_path = tmp_path / "bad.png"
    bad_path.write_text("not an image")
    assert validator.validate(asset, bad_path) == False

def test_optimization_estimator(tmp_path):
    img_path = tmp_path / "test.png"
    img = Image.new('RGB', (100, 100), color = 'blue')
    img.save(img_path)
    
    asset1 = Asset(path=img_path, relative_path="test.png", category=AssetCategory.IMAGE, format="png", size_bytes=img_path.stat().st_size)
    asset2 = Asset(path=img_path, relative_path="test2.png", category=AssetCategory.IMAGE, format="png", size_bytes=img_path.stat().st_size)
    
    analysis = AnalysisResult(
        project=None,
        assets=[asset1, asset2],
        references=[],
        warnings=[]
    )
    
    plan = OptimizationPlan(
        project_name="Test",
        intent={"type": "reduce_size"},
        profile={"image_format": "webp", "image_quality": 80},
        operations=[],
        current_size_bytes=asset1.size_bytes * 2
    )
    
    estimator = OptimizationEstimator()
    estimate = estimator.estimate(plan, analysis)
    
    assert estimate.total_assets == 2
    assert estimate.estimated_savings_max >= 0
    assert estimate.worthwhile_score in (WorthwhileScore.HIGH, WorthwhileScore.MODERATE, WorthwhileScore.LOW)

def test_optimization_engine_cancels_between_assets(monkeypatch, tmp_path):
    source_path = tmp_path / "source"
    staged_path = tmp_path / "staged"
    source_path.mkdir()
    staged_path.mkdir()

    asset_paths = []
    assets = []
    for index in range(2):
        asset_path = staged_path / f"asset_{index}.png"
        asset_path.write_bytes(b"image-data")
        asset_paths.append(asset_path)
        assets.append(Asset(
            path=asset_path,
            relative_path=f"asset_{index}.png",
            category=AssetCategory.IMAGE,
            format="png",
            size_bytes=100
        ))

    class FakeGraph:
        def is_safe_to_convert(self, path):
            return True

        def get_rewrite_operations(self, path, suffix):
            return []

    analysis = AnalysisResult(
        project=Project(root_path=staged_path, type=ProjectType.RENPY, confidence=100),
        assets=assets,
        references=[],
        reference_graph=FakeGraph()
    )

    class FakeAdapter:
        def analyze(self, project):
            return analysis

    monkeypatch.setattr(
        "renpyforge.optimization.engine.AdapterFactory.get_adapter_for",
        lambda path: (FakeAdapter(), analysis.project)
    )
    monkeypatch.setattr(
        "renpyforge.optimization.engine.FingerprintGenerator.generate",
        lambda path: f"hash-{Path(path).name}"
    )

    class FakeHistoryManager:
        def __init__(self, project_path):
            self.history = {}

        def get_entry(self, relative_path):
            return None

        def add_entry(self, relative_path, data):
            self.history[relative_path] = data

        def save(self):
            pass

    monkeypatch.setattr("renpyforge.optimization.engine.HistoryManager", FakeHistoryManager)

    engine = OptimizationEngine()

    def fake_execute(asset, profile, strategies=None):
        return OptimizationOperationResult(
            asset_path=asset.path,
            status=OperationStatus.SUCCESS,
            original_size_bytes=100,
            final_size_bytes=60,
            duration_ms=1,
            strategy_used="WEBP" if not strategies else strategies[0].name
        )

    engine.image_executor.execute = fake_execute
    engine.image_validator.validate = lambda asset, result_path: True

    plan = OptimizationPlan(
        project_name="Test",
        intent={"type": "reduce_size"},
        profile={"image_format": "original", "image_quality": 80},
        operations=[],
        current_size_bytes=200
    )
    staging = StagingResult(
        config=StagingConfig(source_path=source_path, workspace_path=tmp_path / "workspace"),
        is_valid=True,
        project_path=staged_path
    )

    cancel_checks = {"count": 0}

    def should_cancel():
        cancel_checks["count"] += 1
        return cancel_checks["count"] > 1

    with pytest.raises(OptimizationCancelled) as cancelled:
        engine.optimize(plan, staging, cancel_requested=should_cancel)

    result = cancelled.value.result
    assert result.integrity_status == "CANCELLED"
    assert result.files_processed == 1
    assert result.files_optimized == 1
    assert result.bytes_saved == 40
