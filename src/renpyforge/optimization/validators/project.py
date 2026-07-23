from pathlib import Path
from renpyforge.models.project import Project

class ProjectIntegrityValidator:
    @staticmethod
    def validate(project: Project) -> bool:
        """
        Validates that the optimized project is fundamentally intact.
        This acts as the final gate.
        """
        if not project or not project.root_path.exists():
            return False
            
        # For Ren'Py projects, verify the game/ directory exists
        game_dir = project.root_path / "game"
        if not game_dir.exists() or not game_dir.is_dir():
            return False
            
        # Verify that there is at least one .rpy script in the project (Ren'Py needs scripts to run)
        scripts = list(project.root_path.rglob("*.rpy"))
        if not scripts:
            return False
            
        return True
