from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional
from enum import Enum

from renpyforge.models.asset import Asset

class ProjectType(Enum):
    RENPY = "Ren'Py"
    UNITY = "Unity"
    GODOT = "Godot"
    RPGMAKER = "RPG Maker"
    GENERIC = "Generic"

@dataclass
class Project:
    root_path: Path
    type: ProjectType
    confidence: int
    game_path: Optional[Path] = None
    assets: List[Asset] = field(default_factory=list)
