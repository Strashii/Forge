import pytest
import shutil
from pathlib import Path

from renpyforge.models.project import Project, ProjectType
from renpyforge.models.asset import Asset, AssetCategory
from renpyforge.optimization.validators.project import ProjectIntegrityValidator
from renpyforge.optimization.executors.image import ImageOptimizer
from renpyforge.optimization.strategy.base import OptimizationStrategy

@pytest.fixture
def temp_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    yield workspace

def test_project_integrity_validator_success(temp_workspace):
    # Setup valid mock Ren'Py project
    game_dir = temp_workspace / "game"
    game_dir.mkdir()
    script = game_dir / "script.rpy"
    script.write_text("label start:\n  return\n")
    
    project = Project(root_path=temp_workspace, type=ProjectType.RENPY, confidence=100)
    assert ProjectIntegrityValidator.validate(project) is True

def test_project_integrity_validator_missing_game_dir(temp_workspace):
    # Missing game/
    project = Project(root_path=temp_workspace, type=ProjectType.RENPY, confidence=100)
    assert ProjectIntegrityValidator.validate(project) is False

def test_project_integrity_validator_missing_scripts(temp_workspace):
    # Has game/ but no .rpy
    game_dir = temp_workspace / "game"
    game_dir.mkdir()
    
    project = Project(root_path=temp_workspace, type=ProjectType.RENPY, confidence=100)
    assert ProjectIntegrityValidator.validate(project) is False

def test_unicode_and_spaces_in_path(temp_workspace):
    # Validate that ImageOptimizer (Pillow) doesn't choke on spaces/unicode in paths
    complex_dir = temp_workspace / "Juego con espacios y unicode (Español) 1.0"
    complex_dir.mkdir(parents=True, exist_ok=True)
    
    img_path = complex_dir / "imagen con espacios.png"
    
    # Create valid 1x1 png manually to test it
    import base64
    img_path.write_bytes(base64.b64decode(b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="))
    
    asset = Asset(
        path=img_path,
        relative_path="imagen con espacios.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=img_path.stat().st_size
    )
    
    optimizer = ImageOptimizer()
    result = optimizer.execute(asset, profile={"image_format": "webp", "image_quality": 80, "preset": "balanced"}, strategies=[OptimizationStrategy.WEBP])
    
    assert result.status.name in ("SUCCESS", "SKIPPED")
    if result.status.name == "SKIPPED":
        assert "larger" in result.reason_skipped.lower() or "savings" in result.reason_skipped.lower()
    
def test_corrupt_image_handling(temp_workspace):
    # Test how ImageOptimizer handles completely corrupt files (e.g. text file renamed to .png)
    corrupt_path = temp_workspace / "corrupt.png"
    corrupt_path.write_text("This is not an image at all.")
    
    asset = Asset(
        path=corrupt_path,
        relative_path="corrupt.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=corrupt_path.stat().st_size
    )
    
    optimizer = ImageOptimizer()
    result = optimizer.execute(asset, profile={"image_format": "webp", "image_quality": 80, "preset": "balanced"}, strategies=[OptimizationStrategy.WEBP])
    
    assert result.status.name == "FAILED"
    assert result.error_message != ""
