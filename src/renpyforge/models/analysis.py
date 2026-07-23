from dataclasses import dataclass, field
from typing import List, Dict, Any

from renpyforge.models.project import Project
from renpyforge.models.asset import Asset
from renpyforge.models.reference import Reference

@dataclass
class Warning:
    asset: Asset
    message: str
    severity: str = "WARNING"

@dataclass
class AnalysisResult:
    project: Project
    assets: List[Asset]
    references: List[Reference]
    warnings: List[Warning] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)
    is_safe_to_proceed: bool = True
    reference_graph: Any = None
