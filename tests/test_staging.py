import os
import shutil
import pytest
from pathlib import Path
from unittest.mock import patch

from renpyforge.adapters.renpy.project_detector import ProjectDetector
from renpyforge.adapters.renpy.project_scanner import ProjectScanner
from renpyforge.adapters.renpy.reference_analyzer import ReferenceAnalyzer

from renpyforge.models.staging import StagingConfig
from renpyforge.staging.manager import StagingManager

@pytest.fixture
def original_analysis():
    path = Path("tests/fixtures/auto_discovery")
    detector = ProjectDetector()
    project = detector.detect(path)
    
    scanner = ProjectScanner()
    project = scanner.scan(project)
    
    analyzer = ReferenceAnalyzer()
    return analyzer.analyze(project)

def test_staging_success(tmp_path, original_analysis):
    workspace = tmp_path / "staging_workspace"
    config = StagingConfig(
        source_path=original_analysis.project.root_path,
        workspace_path=workspace
    )
    
    manager = StagingManager()
    result = manager.create_staging(config, original_analysis)
    
    assert result.is_valid
    assert result.manifest_path.exists()
    assert result.project_path.exists()
    assert result.integrity_report.valid

@patch("shutil.disk_usage")
def test_staging_no_space(mock_disk_usage, tmp_path, original_analysis):
    # Mock disk usage to return 0 free space
    class UsageResult:
        free = 0
    mock_disk_usage.return_value = UsageResult()
    
    workspace = tmp_path / "staging_workspace_nospace"
    config = StagingConfig(
        source_path=original_analysis.project.root_path,
        workspace_path=workspace
    )
    
    manager = StagingManager()
    result = manager.create_staging(config, original_analysis)
    
    assert not result.is_valid
    assert "Not enough disk space" in result.error_message
    assert not workspace.exists() # Should not be created or should be cleaned up

@patch("renpyforge.staging.manager.StagingManager._compare_analysis")
def test_staging_integrity_failure_cleanup(mock_compare, tmp_path, original_analysis):
    # Mock the compare to fail
    from renpyforge.models.staging import IntegrityReport
    mock_compare.return_value = IntegrityReport(
        valid=False,
        physical_integrity_valid=False,
        semantic_integrity_valid=False,
        assets_missing=1
    )
    
    workspace = tmp_path / "staging_workspace_failure"
    config = StagingConfig(
        source_path=original_analysis.project.root_path,
        workspace_path=workspace
    )
    
    manager = StagingManager()
    result = manager.create_staging(config, original_analysis)
    
    assert not result.is_valid
    assert "Integrity check failed" in result.error_message
    assert result.integrity_report.valid is False
    
    # Workspace should be deleted due to cleanup
    assert not workspace.exists()
