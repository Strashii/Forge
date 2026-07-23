from abc import ABC, abstractmethod
from pathlib import Path
from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.project import Project
from renpyforge.engine.capabilities import ProjectCapability
from typing import Set

class BaseAdapter(ABC):
    @abstractmethod
    def get_capabilities(self) -> Set[ProjectCapability]:
        """Return a set of capabilities supported by this adapter."""
        pass

    @abstractmethod
    def detect(self, path: Path) -> Project:
        """Analyze the path and return a Project object if supported, else None."""
        pass

    @abstractmethod
    def analyze(self, project: Project) -> AnalysisResult:
        """Perform a deep analysis on the detected project."""
        pass
