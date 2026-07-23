from pathlib import Path
from .base_adapter import BaseAdapter
from renpyforge.models.project import Project, ProjectType
from renpyforge.models.analysis import AnalysisResult
from renpyforge.engine.capabilities import ProjectCapability
from typing import Set

class GenericAdapter(BaseAdapter):
    def get_capabilities(self) -> Set[ProjectCapability]:
        return {ProjectCapability.ANALYZE_PROJECT}
        
    def detect(self, path: Path) -> Project:
        return Project(root_path=path, type=ProjectType.GENERIC, confidence=100)
        
    def analyze(self, project: Project) -> AnalysisResult:
        return AnalysisResult(
            project=project,
            assets=[],
            references=[],
            warnings=[],
            statistics={
                "safe_to_optimize": 0,
                "requires_review": 0,
                "unsafe_to_modify": 0,
                "do_not_delete": 0
            }
        )
