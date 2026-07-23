from pathlib import Path
from typing import Optional

from renpyforge.models.project import Project, ProjectType

class ProjectDetector:
    def __init__(self, max_depth: int = 10):
        self.max_depth = max_depth

    def detect(self, path: Path) -> Optional[Project]:
        current_path = path.resolve()
        if not current_path.exists():
            return None
        
        if current_path.is_file():
            current_path = current_path.parent
            
        # Search upwards
        for _ in range(self.max_depth):
            game_dir = current_path / "game"
            if game_dir.is_dir():
                confidence = self._calculate_confidence(current_path, game_dir)
                if confidence >= 50:
                    return Project(
                        root_path=current_path,
                        type=ProjectType.RENPY,
                        confidence=confidence,
                        game_path=game_dir
                    )
            
            parent = current_path.parent
            if parent == current_path:  # Reached root
                break
            current_path = parent
            
        return None

    def _calculate_confidence(self, root_dir: Path, game_dir: Path) -> int:
        score = 0
        
        if game_dir.is_dir():
            score += 40
            
        if (game_dir / "script.rpy").is_file():
            score += 30
            
        if (game_dir / "options.rpy").is_file():
            score += 20
            
        if (root_dir / "renpy").is_dir():
            score += 10
            
        return score
