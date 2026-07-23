from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict

@dataclass
class StagingConfig:
    source_path: Path
    workspace_path: Path # E.g. ~/.cache/renpyforge/staging/MyGame-xxxx
    backend: str = "copy"

@dataclass
class IntegrityReport:
    valid: bool
    physical_integrity_valid: bool
    semantic_integrity_valid: bool
    
    files_missing: int = 0
    files_added: int = 0
    files_modified: int = 0
    
    assets_missing: int = 0
    assets_added: int = 0
    
    references_differences: int = 0
    warnings_differences: int = 0

@dataclass
class StagingResult:
    config: StagingConfig
    is_valid: bool
    project_path: Optional[Path] = None  # The actual game project inside the workspace
    manifest_path: Optional[Path] = None
    integrity_report: Optional[IntegrityReport] = None
    error_message: Optional[str] = None
