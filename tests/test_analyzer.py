from pathlib import Path

from renpyforge.adapters.renpy.project_detector import ProjectDetector
from renpyforge.adapters.renpy.project_scanner import ProjectScanner
from renpyforge.adapters.renpy.reference_analyzer import ReferenceAnalyzer
from renpyforge.models.asset import Confidence, OptimizationSafety

def test_dynamic_references():
    path = Path("tests/fixtures/dynamic_references")
    detector = ProjectDetector()
    project = detector.detect(path)
    assert project is not None
    
    scanner = ProjectScanner()
    project = scanner.scan(project)
    
    analyzer = ReferenceAnalyzer()
    result = analyzer.analyze(project)
    
    assert len(result.assets) > 1
    
    img = next(a for a in result.assets if a.relative_path.endswith("scene_01.png"))
    assert img.confidence == Confidence.MEDIUM
    assert img.optimization_safety == OptimizationSafety.REQUIRES_REVIEW
    assert any("Requires review due to dynamic or unverified references" in w.message for w in result.warnings)

def test_auto_discovery():
    path = Path("tests/fixtures/auto_discovery")
    detector = ProjectDetector()
    project = detector.detect(path)
    assert project is not None
    
    scanner = ProjectScanner()
    project = scanner.scan(project)
    
    analyzer = ReferenceAnalyzer()
    result = analyzer.analyze(project)
    
    bg = next(a for a in result.assets if a.relative_path.endswith("bg_school.png"))
    btn = next(a for a in result.assets if a.relative_path.endswith("button.png"))
    
    assert bg.confidence == Confidence.HIGH
    assert bg.optimization_safety == OptimizationSafety.SAFE_TO_OPTIMIZE
    
    assert btn.confidence == Confidence.MEDIUM
    assert btn.optimization_safety == OptimizationSafety.REQUIRES_REVIEW
