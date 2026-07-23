from pathlib import Path
from ..base_adapter import BaseAdapter
from renpyforge.models.project import Project
from renpyforge.models.analysis import AnalysisResult
from .project_detector import ProjectDetector
from .project_scanner import ProjectScanner
from .reference_analyzer import ReferenceAnalyzer
from renpyforge.engine.capabilities import ProjectCapability
from typing import Set

class RenPyAdapter(BaseAdapter):
    def get_capabilities(self) -> Set[ProjectCapability]:
        return {
            ProjectCapability.ANALYZE_PROJECT,
            ProjectCapability.IMAGE_OPTIMIZATION,
            ProjectCapability.AUDIO_OPTIMIZATION,
            ProjectCapability.VIDEO_OPTIMIZATION,
            ProjectCapability.PROJECT_CLEANUP,
            ProjectCapability.COMPATIBILITY_CHECK,
            ProjectCapability.ANDROID_PREPARATION
        }
        
    def detect(self, path: Path) -> Project:
        detector = ProjectDetector()
        return detector.detect(path)
        
    def analyze(self, project: Project) -> AnalysisResult:
        scanner = ProjectScanner()
        proj = scanner.scan(project)
        
        analyzer = ReferenceAnalyzer()
        return analyzer.analyze(proj)
