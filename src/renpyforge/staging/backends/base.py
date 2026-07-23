import abc
from pathlib import Path
from renpyforge.models.staging import StagingConfig

class StagingBackend(abc.ABC):
    @abc.abstractmethod
    def stage(self, config: StagingConfig, project_dir_name: str) -> Path:
        """
        Stages the project according to config.
        Returns the path to the staged project directory inside the workspace.
        """
        pass
