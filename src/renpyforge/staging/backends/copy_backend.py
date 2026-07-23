import shutil
from pathlib import Path

from renpyforge.staging.backends.base import StagingBackend
from renpyforge.models.staging import StagingConfig

class CopyBackend(StagingBackend):
    def stage(self, config: StagingConfig, project_dir_name: str) -> Path:
        dest = config.workspace_path / project_dir_name
        
        # If the workspace path itself does not exist, it should be created by the manager.
        # Here we just copy the tree.
        shutil.copytree(config.source_path, dest, dirs_exist_ok=True)
        
        return dest
